"""
Bones and motion taken from a file of a motion bank. The skeleton is never invented: same bones, same names, same turns. What changes
is how long each bone is, so that it fits the character, and the pose in which the character is modelled round it.
"""
import math

from .glb import Glb
from .mat import ONE, apply, between, chain, euler, inverse, local, qmul, slerp, split, times, trs, turnv, world
from .shape import add, clamp, cross, dot, mix, mul, size, sub, unit

# How thick a body usually is round each bone, in metres on a person of 1.8: what decides whose flesh a vertex is.
GIRTH = [('finger', .012), ('thumb', .014), ('index', .012), ('middle', .012), ('ring', .012), ('pinky', .012), ('little', .012), ('toe', .035), ('foot', .045), ('hand', .04), ('wrist', .035),
         ('forearm', .045), ('lowerarm', .045), ('upperarm', .055), ('arm', .055), ('shoulder', .055), ('clavicle', .055), ('thigh', .085), ('upleg', .085), ('upperleg', .085), ('shin', .06), ('calf', .06),
         ('lowerleg', .06), ('leg', .06), ('neck', .06), ('head', .1), ('hip', .15), ('pelvis', .15), ('spine', .15), ('chest', .16)]

ROLES = {'hips': ('hips', 'pelvis'), 'neck': ('neck',), 'head': ('head',), 'arm': ('upperarm', 'arm'), 'fore': ('forearm', 'lowerarm'), 'hand': ('hand', 'wrist'), 'thigh': ('thigh', 'upperleg', 'upleg'), 'shin': ('shin', 'calf', 'lowerleg', 'leg'), 'foot': ('foot',), 'toe': ('toe', 'toes', 'ball', 'toebase')}


def way_out(p, u, a, b, r, most=.36):
    """How far one goes from p along u until one has left for good the capsule a-b of radius r: 0 if it is not in the way, never more than most."""
    far, ab, ap = 0., sub(b, a), sub(p, a)
    L = dot(ab, ab)
    for c in (a, b):                                            # its round ends
        d = sub(p, c); h = dot(d, u); q = h * h - dot(d, d) + r * r
        if q >= 0: far = max(far, -h + math.sqrt(q))
    if L > 1e-12:                                               # its wall, between them
        m, n = sub(u, mul(ab, dot(u, ab) / L)), sub(ap, mul(ab, dot(ap, ab) / L)); A, B, C = dot(m, m), dot(m, n), dot(n, n) - r * r
        if A > 1e-12 and B * B - A * C >= 0:
            t = (-B + math.sqrt(B * B - A * C)) / A; s = (dot(ap, ab) + t * dot(u, ab)) / L
            if 0 <= s <= 1: far = max(far, t)
    if far <= most: return far
    c = add(p, mul(u, most)); ac = sub(c, a); c = sub(ac, mul(ab, clamp(dot(ac, ab) / max(1e-12, L))))
    return most if dot(c, c) < r * r else 0.                     # outside there: it only begins farther out


def plain(name): return ''.join(c for c in name.lower() if c.isalnum())


class Rig:
    def __init__(self, path):
        self.path = path
        g = self.file = Glb(path)
        doc, nodes = g.doc, g.doc['nodes']
        if not doc.get('skins'): raise SystemExit(f'{path}: it has no skeleton')
        skin = max(doc['skins'], key=lambda s: len(s['joints']))
        up = {c: i for i, n in enumerate(nodes) for c in n.get('children', ())}
        keep, order = set(), []
        for j in skin['joints']:
            while j is not None and j not in keep:
                keep.add(j); j = up.get(j)

        def walk(i):
            if i in keep:
                order.append(i)
                for c in nodes[i].get('children', ()): walk(c)
        for i in range(len(nodes)):
            if i in keep and i not in up: walk(i)
        at = {n: i for i, n in enumerate(order)}
        self.names = [nodes[n].get('name', f'bone{n}') for n in order]
        self.parent = [at.get(up.get(n), -1) for n in order]
        rest = [split(local(nodes[n])) for n in order]
        self.t, self.q, self.s = [list(x) for x in zip(*rest)]
        self.k = [1.] * len(order)
        self.joints = [at[j] for j in skin['joints']]
        self.clips, self.notes = {}, {}        # notes: {clip: {'from': the bank's clip, 'did': [[what, how], ...]}}, what was bent on purpose
        for a in doc.get('animations', ()):
            tracks = []
            for c in a['channels']:
                n, way = c['target'].get('node'), c['target']['path']
                if n not in at or way == 'weights': continue
                smp = a['samplers'][c['sampler']]
                values, how = g.read(smp['output']), smp.get('interpolation', 'LINEAR')
                if how == 'CUBICSPLINE': values, how = values[1::3], 'LINEAR'
                tracks.append((at[n], way, g.read(smp['input']), values, how))
            name = a.get('name', f'clip{len(self.clips)}'); self.clips[name] = tracks
            if isinstance(a.get('extras'), dict) and isinstance(a['extras'].get('forge'), dict): self.notes[name] = a['extras']['forge']
        self.own = dict(self.clips)
        self.hanging = {i for i, n in enumerate(order) if isinstance(nodes[n].get('extras'), dict) and nodes[n]['extras'].get('hangs')}     # of a file made here: bones that are no body's
        self.half = []                         # [(its number, the bone below the joint, how readily it swells)]: see halves
        self.bind = self.world()
        if 'inverseBindMatrices' in skin:
            for j, m in zip(self.joints, g.read(skin['inverseBindMatrices'])): self.bind[j] = inverse(m)
        self.chains, self.told = [], {}

    # --- finding -------------------------------------------------------------------------------------------------------
    def find(self, name):
        """A bone by its name, or by any clear part of it ('hand_l', 'DEF-hand.L', 'LeftHand' are told apart from their fingers)."""
        if name in self.names: return self.names.index(name)
        want = plain(name)
        hits = [i for i in range(len(self.names)) if plain(self.names[i]).endswith(want)] or [i for i in range(len(self.names)) if want in plain(self.names[i])]
        if not hits: raise KeyError(f'no bone like {name!r}; there are: ' + ', '.join(self.names))
        return min(hits, key=lambda i: len(self.names[i]))

    def role(self, role, side='l'):
        """A bone by what it is, whatever the bank calls it: role('fore', 'r'). The roles are the keys of ROLES."""
        x = 1 if side == 'l' else -1
        for want in ROLES[role]:
            for i, n in enumerate(self.names):
                p, q = self.bind[i][12:15], plain(n)
                for cut in ('def', 'mixamorig', 'left', 'right', 'bip', 'cc'): q = q.replace(cut, '', 1) if q.startswith(cut) else q
                q = q.rstrip('0123456789')
                if len(q) > 1 and q[-1] in 'lr' and q[:-1] == want: q = q[:-1]
                if q == want and (abs(p[0]) < .01 or p[0] * x > 0): return i
        raise KeyError(f'the bank has no {role}')

    def at(self, name):
        """Where a joint is in the pose one models in."""
        return self.bind[self.find(name)][12:15]

    def children(self, i): return [c for c, p in enumerate(self.parent) if p == i]

    def length(self, clip): return max((t[2][-1] for t in self.clips[clip]), default=0.)

    # --- fitting -------------------------------------------------------------------------------------------------------
    def fit(self, size_=1., lengths=None, hips='hips'):
        """
        size_: the whole skeleton by that factor (character's height / mannequin's height). lengths: how much longer a bone is, by its
        name: {'thigh': 1.08, 'forearm': .95, 'shoulder': 1.1, 'hips>thigh': .9 (only towards that child)}. Both sides at once.
        The hips go up or down with the legs, in every clip, so that the feet stay on the ground.
        """
        other = {'shin': 'calf', 'calf': 'shin', 'forearm': 'lowerarm', 'lowerarm': 'forearm', 'foot': 'foot'}
        before = self.world()
        grow = [size_] * len(self.names)
        for key, k in (lengths or {}).items():
            bone, _, child = (plain(x) for x in key.partition('>'))
            n = 0
            if not any(bone in plain(x) for x in self.names): bone = next((b for a, b in other.items() if a in bone and any(b in plain(x) for x in self.names)), bone)          # a bank says calf, another shin
            for c, p in enumerate(self.parent):
                if p >= 0 and bone in plain(self.names[p]) and (not child or child in plain(self.names[c])): grow[c] *= k; n += 1
            if not n: raise KeyError(f'no bone like {key!r}')
        for i, k in enumerate(grow):
            self.t[i] = mul(self.t[i], k); self.k[i] *= k
        try: h = self.find(hips)
        except KeyError: h = self.find('pelvis')
        now = self.world()
        low = lambda w: min(w[j][13] for j in self.joints if size(sub(w[j][12:15], (0, 0, 0))) > 1e-6)
        top = now[h][13]
        lift = low(before) * size_ - low(now)
        if top > 1e-6 and abs(lift) > 1e-6:
            k = (top + lift) / top
            self.t[h] = mul(self.t[h], k); self.k[h] *= k
        self.bind = self.world()
        self.told = {}
        return self

    def hands(self, tall, share=.108):
        """
        Hands of a real length for a person this tall (metres): mannequins bring them a fifth too long, and that is felt as a clumsy person.
        After fit, before modelling. share = from the wrist to the tip of the middle finger; larger only when the style asks for large hands.
        """
        for side in 'lr':
            hand = self.role('hand', side); under, todo = [], [(hand, 0.)]; far = 0.
            while todo:
                j, long_ = todo.pop(); far = max(far, long_)
                for c in self.children(j): under.append(c); todo.append((c, long_ + size(sub(self.bind[c][12:15], self.bind[j][12:15]))))
            if not under: continue
            k = max(.4, (share * tall - .026) / far)                    # .026: the flesh beyond the last joint
            for c in under: self.t[c] = mul(self.t[c], k); self.k[c] *= k
        self.bind = self.world(); self.told = {}
        return self

    def stance(self, turns=None, arms=0.):
        """
        The pose in which the character is modelled, when it is not the one the bank rests in. arms = degrees the arms hang below the
        horizontal of a T (40 to 50 make better shoulders than 0). turns = {bone: (x, y, z)} in degrees about the world's axes.
        """
        turns = dict(turns or {})
        if arms:
            for n in ('upperarm', 'arm'):
                hits = [i for i in range(len(self.names)) if plain(self.names[i]).replace('left', '').replace('right', '').rstrip('lr').endswith(n) and 'fore' not in plain(self.names[i]) and 'lower' not in plain(self.names[i])]
                if hits: break
            for i in hits: turns[self.names[i]] = (0, 0, -arms if self.bind[i][12] > 0 else arms)
        for name, deg in turns.items():
            i = self.find(name)
            c = self.bind[i][12:15]
            m = chain(trs(c), trs(q=euler(*deg)), trs(mul(c, -1)))
            todo = [i]
            while todo:
                j = todo.pop()
                self.bind[j] = times(m, self.bind[j]); todo += self.children(j)
        self.told = {}
        return self

    # --- motion --------------------------------------------------------------------------------------------------------
    def world(self, clip=None, t=0.):
        T, Q, S = list(self.t), list(self.q), list(self.s)
        for i, way, times_, values, how in self.clips[clip] if clip else ():
            v = _sample(times_, values, how, t, way)
            if way == 'rotation': Q[i] = v
            elif way == 'translation': T[i] = mul(v, self.k[i])
            else: S[i] = v
        out = []
        for i, p in enumerate(self.parent):
            m = trs(T[i], Q[i], S[i])
            out.append(times(out[p], m) if p >= 0 else m)
        return out

    def palette(self, clip=None, t=0., w=None):
        w = w or self.world(clip, t)
        return [times(w[j], inverse(self.bind[j])) for j in self.joints]

    def reverse(self, clip, name):
        """The same motion backwards: putting away is drawing backwards."""
        end = self.length(clip)
        self.clips[name] = [(i, way, [end - t for t in reversed(ts)], list(reversed(vs)), how) for i, way, ts, vs, how in self.clips[clip]]
        return self

    def join(self, name, *clips):
        """Clips one after another as a single one: enter, do, leave. Each must begin where the one before ends."""
        rows, at = {}, 0.
        for c in clips:
            for i, way, ts, vs, how in self.clips[c]:
                r = rows.setdefault((i, way), [[], [], how])
                if not r[0] and at > 0: r[0].append(0.); r[1].append(vs[0])
                for t, v in zip(ts, vs):
                    if r[0] and at + t <= r[0][-1] + 1e-4: continue
                    r[0].append(at + t); r[1].append(v)
            at += self.length(c)
        self.clips[name] = [(i, way, ts, vs, how) for (i, way), (ts, vs, how) in rows.items()]
        return self

    def piece(self, clip, a, b, name):
        """Only from second a to second b of a clip."""
        out = []
        for i, way, ts, vs, how in self.clips[clip]:
            mid = [(t, v) for t, v in zip(ts, vs) if a < t < b]
            rows = [(a, _sample(ts, vs, how, a, way))] + mid + [(b, _sample(ts, vs, how, b, way))]
            out.append((i, way, [t - a for t, _ in rows], [v for _, v in rows], how))
        self.clips[name] = out
        return self

    def retime(self, clip, rows, name=None, fps=40):
        """
        The same movement with other times: rows = [(new second, second of the clip), ...]. This is where weight is made: a long wait, a strike
        as quick as it was, a rest with the weapon in the ground. Between rows the speed changes smoothly and never runs backwards.
        """
        xs, ys = [r[0] for r in rows], [r[1] for r in rows]; n = len(xs)
        d = [(ys[k + 1] - ys[k]) / (xs[k + 1] - xs[k]) for k in range(n - 1)]
        if min(xs[k + 1] - xs[k] for k in range(n - 1)) <= 0 or min(d) < 0: raise ValueError('rows must go forwards')
        m = [d[0]] + [0. if d[k - 1] * d[k] <= 0 else 2 * d[k - 1] * d[k] / (d[k - 1] + d[k]) for k in range(1, n - 1)] + [d[-1]]
        def old(t):
            k = max(0, min(n - 2, next((i for i in range(n - 1) if t <= xs[i + 1]), n - 2))); h = xs[k + 1] - xs[k]; f = max(0., min(1., (t - xs[k]) / h))
            return ys[k] * (1 + 2 * f) * (1 - f) ** 2 + h * m[k] * f * (1 - f) ** 2 + ys[k + 1] * f * f * (3 - 2 * f) + h * m[k + 1] * f * f * (f - 1)
        count = max(2, round((xs[-1] - xs[0]) * fps)); stamp = [xs[0] + (xs[-1] - xs[0]) * k / count for k in range(count + 1)]
        self.clips[name or clip] = [(i, way, [t - xs[0] for t in stamp], [_sample(ts, vs, how, old(t), way) for t in stamp], 'LINEAR') for i, way, ts, vs, how in self.clips[clip]]
        return self

    def borrow(self, bank, clip, name=None, a=0., b=None, names=None, fps=30):
        """
        A clip of another bank, for a body that already has its own bones: nothing is invented, every bone is turned as the other's was.
        Both must rest in the same pose (a T with a T). Bones are paired by where they are in it; names = {mine: theirs} when the bodies differ.
        """
        mine, other = Rig(self.path), Rig(bank)
        if clip not in other.clips: raise KeyError(f'no clip {clip!r}; there are: ' + ', '.join(other.clips))
        tall = max(mine.bind[j][13] for j in mine.joints); ratio = tall / max(other.bind[j][13] for j in other.joints)
        pair, far = {}, []
        for i in mine.joints:
            p = mine.bind[i][12:15]
            if mine.parent[i] < 0 or size(p) < 1e-3: continue
            if names is not None:
                if mine.names[i] in names: pair[i] = other.find(names[mine.names[i]])
                continue
            d, j = min((size(sub(mul(other.bind[j][12:15], ratio), p)), j) for j in other.joints)
            if d < .02 * tall: pair[i] = j
            else: far.append(mine.names[i])
        if far: raise SystemExit(f'{bank}: no bone in the same place as {", ".join(far[:6])}{"..." if len(far) > 6 else ""}: give names={{mine: theirs}}')
        turn = lambda m: split(m)[1]
        back = lambda q: (-q[0], -q[1], -q[2], q[3])
        rest = {i: qmul(back(turn(other.bind[j])), turn(mine.bind[i])) for i, j in pair.items()}
        top = min(pair, key=lambda i: len(mine._line(i)))
        b = other.length(clip) if b is None else b
        n = max(1, round((b - a) * fps)); stamp = [(b - a) * k / n for k in range(n + 1)]
        turns, ways = {i: [] for i in pair}, []
        for t in stamp:
            w, out = other.world(clip, a + t), []
            for i, p in enumerate(mine.parent):
                up = out[p] if p >= 0 else (0., 0., 0., 1.)
                q = qmul(turn(w[pair[i]]), rest[i]) if i in pair else qmul(up, mine.q[i])
                if i in pair: turns[i].append(qmul(back(up), q))
                if i == top:
                    c = mul(w[pair[i]][12:15], ratio)
                    ways.append(tuple(turnv(trs(q=back(up)), c)))
                out.append(q)
        for rows in turns.values():
            for k in range(1, len(rows)):
                if sum(x * y for x, y in zip(rows[k - 1], rows[k])) < 0: rows[k] = tuple(-x for x in rows[k])
        self.clips[name or clip] = [(i, 'rotation', stamp, rows, 'LINEAR') for i, rows in turns.items()] + [(top, 'translation', stamp, ways, 'LINEAR')]
        return self

    def _line(self, i): return [i] + (self._line(self.parent[i]) if self.parent[i] >= 0 else [])

    def bend(self, clip, name=None, **how):
        """The clip as this body does it: feet closer, shoulders down, an arm at rest... See pose.bend; `forge.py bend` shows it first."""
        from .pose import bend
        was = self._origin(clip); bend(self, clip, name, **how); self._note(was, name or clip, 'bend', how)
        return self

    def calm(self, clip='Idle', parts=(), clear=.045):
        """The way somebody waits who is not about to fight: the Idle of a bank is nearly always a fighter's stance. parts: the pieces made; each arm then hangs outside what is worn on its side (a wide skirt, a bag), its wrist `clear` metres from it. Without them only what hangs on chains is seen."""
        out = {s: self._beside(s, parts, clear) for s in 'lr'}
        self.bend(clip, feet=.45, stagger=.5, stand=.7, shoulders=4, rest='l', apart=out['l']); return self.bend(clip, rest='r', apart=out['r'])

    def _beside(self, side, parts, clear):
        """Degrees that an arm at rest has to hang outwards so that neither forearm nor hand enters what is there, as it was modelled."""
        k = 1 if side == 'l' else -1; a, b, c = (self.bind[self.role(r, side)][12:15] for r in ('arm', 'fore', 'hand')); U, F = size(sub(b, a)), size(sub(c, b)); skip = ('arm', 'hand', 'sleeve', 'finger', 'glove', 'cuff', 'band')
        there = [(p[1], p[0] * k) for q in parts if not q.hull and not q.name.startswith(skip) for p in q.v if p[0] * k > .02] + [(p[1], p[0] * k) for ch in self.chains for p in ch['points'] if p[0] * k > .02]
        for deg in range(9, 46):
            t = math.tan(math.radians(deg)); u, f = unit((.13 + t, -1., 0.)), unit((.05 + .7 * t, -1., .2)); e = (a[0] * k + u[0] * U, a[1] + u[1] * U); ok = True
            for s in (.35, .6, .85, 1.1, 1.35):
                x, y = e[0] + f[0] * F * s, e[1] + f[1] * F * s
                if max((w for h, w in there if abs(h - y) < .04), default=-1.) + clear > x: ok = False; break
            if ok: break
        return float(deg)

    def _origin(self, clip): return self.notes.get(clip) or {'from': next((n for n, c in self.own.items() if c is self.clips.get(clip)), clip), 'did': []}

    def _note(self, was, name, what, how):
        """The file remembers what was bent on purpose, so that joints can do the same to the bank's clip and compare like with like."""
        self.notes[name] = {'from': was['from'], 'did': was['did'] + [[what, how]]}

    def reach(self, clip, hand='r', at=(.15, .14, .27), of='eyes', when=None, **how):
        """Brings a hand to a place of the body, for a gesture that has to be read: see pose.reach. Gives what the arm lacks, in metres."""
        from .pose import reach
        was = self._origin(clip); short = reach(self, clip, hand, at, of, when, **how)
        self._note(was, how.get('name') or clip, 'reach', {'hand': hand, 'at': list(at), 'of': of, **({'when': [list(r) for r in when]} if when else {}), **{k: list(x) if isinstance(x, tuple) else x for k, x in how.items() if k != 'name'}})
        return short

    def grasp(self, clip, spec, at, arm=('upper_arm.L', 'forearm.L', 'hand.L'), fist=None, when=None, fps=30):
        """
        Puts the second hand on the haft where the clip left it in the air, and writes it into the clip. spec is hold.json; at = how far from the
        grip along the haft, or rows [(second, at), ...] when it slides. when = [(second, 0..1), ...] lets it go and take. fist = (clip, second):
        where to take closed fingers from. Gives the farthest that the hand stays from its place.
        """
        ids = [self.find(x) for x in arm]; hand, o = self.find(spec['hand']), ids[2]
        turn, tilt = split(chain(trs(q=euler(*spec.get('turn', (0, 0, 0))))))[1], None
        palm = spec.get('palm', (0, .08, 0)); palm2 = (-palm[0], palm[1], palm[2])
        d = turnv(trs(q=turn), (0, 1, 0)); tilt = unit((-d[0], d[1], d[2]))
        rows = lambda x, t: x if not isinstance(x, (list, tuple)) else _row(x, t)
        end = self.length(clip); n = max(2, round(end * fps)); stamp = [end * k / n for k in range(n + 1)]
        back = lambda q: (-q[0], -q[1], -q[2], q[3])
        out, worst = [[], [], []], 0.
        for t in stamp:
            w = self.world(clip, t)
            hold = chain(w[hand], trs(palm), trs(q=turn), trs(mul(spec.get('grip', (0, 0, 0)), -1)))
            goal, along = apply(hold, (0, rows(at, t), 0)), unit(turnv(hold, (0, 1, 0)))
            S, E, H = (w[i][12:15] for i in ids)
            qs = [split(w[i])[1] for i in ids]
            a, b = size(sub(E, S)), size(sub(H, E))
            now = qs[2]
            for _ in range(6):
                T = sub(goal, turnv(trs(q=now), palm2))
                line = sub(T, S); far = size(line); long_ = min(far, (a + b) * .998); u = unit(line)
                x = (a * a - b * b + long_ * long_) / (2 * long_)
                pole = add(sub(E, S), (0, -.12, 0)); pole = unit(sub(pole, mul(u, dot(pole, u))))
                e = add(add(S, mul(u, x)), mul(pole, math.sqrt(max(0., a * a - x * x)))); h = add(S, mul(u, long_))
                q1 = qmul(between(unit(sub(E, S)), unit(sub(e, S))), qs[0])
                half = qmul(between(unit(sub(E, S)), unit(sub(e, S))), qs[1])
                see = turnv(trs(q=qmul(half, back(qs[1]))), sub(H, E))
                lean = between(unit(see), unit(sub(h, e))); q2 = qmul(lean, half)
                loose = qmul(qmul(q2, back(qs[1])), qs[2])
                now = qmul(between(unit(turnv(trs(q=loose), tilt)), along), loose)
            k = 1. if when is None else rows(when, t)
            if k > .99: worst = max(worst, size(sub(add(h, turnv(trs(q=now), palm2)), goal)))
            up = split(w[self.parent[ids[0]]])[1]
            own = [qmul(back(up), qs[0]), qmul(back(qs[0]), qs[1]), qmul(back(qs[1]), qs[2])]
            new = [qmul(back(up), q1), qmul(back(q1), q2), qmul(back(q2), now)]
            for r, p, q in zip(out, own, new):
                v = slerp(p, q, k)
                if r and sum(x * y for x, y in zip(r[-1], v)) < 0: v = tuple(-x for x in v)
                r.append(v)
        keep = [t for t in self.clips[clip] if not (t[0] in ids and t[1] == 'rotation')] + [(i, 'rotation', stamp, r, 'LINEAR') for i, r in zip(ids, out)]
        if fist:
            fingers = [i for i in range(len(self.names)) if o in self._line(i)[1:]]
            tight = {i: _sample(ts, vs, how, fist[1], way) for i, way, ts, vs, how in self.clips[fist[0]] if i in fingers and way == 'rotation'}
            keep = [t for t in keep if not (t[0] in tight and t[1] == 'rotation')] + [(i, 'rotation', [0., end], [q, q], 'LINEAR') for i, q in tight.items()]
        self.clips[clip] = keep
        return worst

    def close(self, clip, radius, hand='r', spec=None, when=None, **how):
        """
        Closes the fingers round a haft of this radius, each until its flesh touches it, and the thumb from the other side: see grip.py. A dagger and a
        spear are not held with the same fist. Gives where the haft has to lie ('palm', for hold.json) and how far each finger stays from it.
        """
        from .grip import write
        return write(self, clip, radius, hand, spec, when, **how)

    def both(self, clip, spec, at, arms=(('upper_arm.R', 'forearm.R', 'hand.R'), ('upper_arm.L', 'forearm.L', 'hand.L')), tilt=None, fist=None, when=None, share=.97, fps=40):
        """
        A clip made for one hand, for a weapon held with two. The other arm rarely reaches the haft: so the first hand is drawn towards it just as
        far as is needed (smoothly, and never the weapon's own turn), and then grasp() closes the second hand. tilt = [(second, degrees), ...]
        turns the weapon in the plane of its swing, wrist and all: for a head that must land flat. Returns (the farthest drawn, the worst gap).
        """
        ids = [self.find(x) for x in arms[0]]; other = [self.find(x) for x in arms[1]]; hand = ids[2]
        rows = lambda x, t: x if not isinstance(x, (list, tuple)) else _row(x, t)
        turn = split(chain(trs(q=euler(*spec.get('turn', (0, 0, 0))))))[1]; palm, grip = spec.get('palm', (0, .08, 0)), mul(spec.get('grip', (0, 0, 0)), -1)
        end = self.length(clip); n = max(2, round(end * fps)); stamp = [end * k / n for k in range(n + 1)]
        back = lambda q: (-q[0], -q[1], -q[2], q[3])
        poses, drawn = [], []
        for t in stamp:
            w = self.world(clip, t); S, E, H = (w[i][12:15] for i in ids); L = w[other[0]][12:15]
            q = split(w[hand])[1]
            if tilt:
                a = math.radians(_row(tilt, t)) / 2; side = turnv(chain(trs(q=q), trs(q=turn)), (1, 0, 0))
                q = qmul((*mul(side, math.sin(a)), math.cos(a)), q)
                # It turns about the palm, not about the wrist: the haft stays where the fist was.
                H = add(H, sub(turnv(w[hand], palm), turnv(trs(q=q), palm)))
            hold = chain(trs(H, q), trs(palm), trs(q=turn), trs(grip)); g = apply(hold, (0, rows(at, t), 0))
            reach = share * (size(sub(w[other[1]][12:15], L)) + size(sub(w[other[2]][12:15], w[other[1]][12:15])))
            need = size(sub(g, L)); k = 1. if when is None else rows(when, t)
            drawn.append(mul(sub(L, g), max(0., need - reach) / need * k)); poses.append((w, S, E, H, q))
        for _ in range(4): drawn = [mul(add(add(drawn[max(0, i - 1)], drawn[min(n, i + 1)]), mul(d, 2)), .25) for i, d in enumerate(drawn)]
        out = [[], [], []]
        for (w, S, E, H, q), d in zip(poses, drawn):
            goal, qs = add(H, d), [split(w[i])[1] for i in ids]; H0 = w[hand][12:15]
            a, b = size(sub(E, S)), size(sub(H0, E)); line = sub(goal, S); far = max(abs(a - b) * 1.02, min(size(line), (a + b) * .998)); u = unit(line)
            x = (a * a - b * b + far * far) / (2 * far); pole = add(sub(E, S), (0, -.10, 0)); pole = unit(sub(pole, mul(u, dot(pole, u))))
            e = add(add(S, mul(u, x)), mul(pole, math.sqrt(max(0., a * a - x * x)))); h = add(S, mul(u, far))
            q1 = qmul(between(unit(sub(E, S)), unit(sub(e, S))), qs[0]); half = qmul(between(unit(sub(E, S)), unit(sub(e, S))), qs[1])
            see = turnv(trs(q=qmul(half, back(qs[1]))), sub(H0, E)); q2 = qmul(between(unit(see), unit(sub(h, e))), half)
            up = split(w[self.parent[ids[0]]])[1]
            for r, v in zip(out, (qmul(back(up), q1), qmul(back(q1), q2), qmul(back(q2), q))):
                if r and sum(x_ * y for x_, y in zip(r[-1], v)) < 0: v = tuple(-x_ for x_ in v)
                r.append(v)
        self.clips[clip] = [t for t in self.clips[clip] if not (t[0] in ids and t[1] == 'rotation')] + [(i, 'rotation', stamp, r, 'LINEAR') for i, r in zip(ids, out)]
        return max(size(d) for d in drawn), self.grasp(clip, spec, at, arms[1], fist, when, fps)

    def swing(self, clip, spec, rows, at=None, arm=('upper_arm.R', 'forearm.R', 'hand.R'), other=('upper_arm.L', 'forearm.L', 'hand.L'), plane=(1, 0, 0), fist=None, elbow=(-.5, -.35, 0), fps=60):
        """
        For a weapon that the bank has no clip for: legs, hips and back stay the clip's, the WEAPON is told its way and both arms follow it.
        rows = [(second, place of the grip, way the haft points), ...] in metres, in front of the character; its struck face goes first in the
        plane of the swing (plane = that plane's own axis: x for a blow from above). at = where along the haft the second hand holds (None: free).
        Give few rows (ready, raised, hung, passing the head, landed, rest, ready): the arc between them is round. Returns the farthest that a
        hand stays from the haft: more than 2 cm means that the arm is too short for that row.
        """
        ids = [self.find(x) for x in arm]; hand = ids[2]
        turn = split(chain(trs(q=euler(*spec.get('turn', (0, 0, 0))))))[1]; palm, grip = spec.get('palm', (0, .08, 0)), spec.get('grip', (0, 0, 0))
        back = lambda q: (-q[0], -q[1], -q[2], q[3])
        end = self.length(clip); n = max(2, round(end * fps)); stamp = [end * k / n for k in range(n + 1)]
        ts = [r[0] for r in rows]
        def smooth(vs, t):
            k = max(0, min(len(ts) - 2, next((i for i in range(len(ts) - 1) if t <= ts[i + 1]), len(ts) - 2))); h = ts[k + 1] - ts[k]; f = max(0., min(1., (t - ts[k]) / h))
            def slope(i, a):
                if i in (0, len(ts) - 1): return 0.
                p, q = (vs[i][a] - vs[i - 1][a]) / (ts[i] - ts[i - 1]), (vs[i + 1][a] - vs[i][a]) / (ts[i + 1] - ts[i])
                return 0. if p * q <= 0 else 2 * p * q / (p + q)
            return tuple(vs[k][a] * (1 + 2 * f) * (1 - f) ** 2 + h * slope(k, a) * f * (1 - f) ** 2 + vs[k + 1][a] * f * f * (3 - 2 * f) + h * slope(k + 1, a) * f * f * (f - 1) for a in range(len(vs[0])))
        # The haft's way as an angle in the plane, so that it goes round and never through the hand.
        px = unit(plane); pz = unit(cross(px, (0, 1, 0))); py = cross(pz, px)
        turns = []
        for r in rows:
            d = unit(r[2]); a = math.atan2(dot(d, pz), dot(d, py)); lean_ = math.asin(max(-1, min(1, dot(d, px))))
            if turns: a += 2 * math.pi * round((turns[-1][0] - a) / (2 * math.pi)) if abs(turns[-1][0] - a) > math.pi else 0
            turns.append((a, lean_))
        out, worst = [[], [], []], 0.
        for t in stamp:
            w = self.world(clip, t); S, E, H = (w[i][12:15] for i in ids); g = smooth([r[1] for r in rows], t); a, l = smooth(turns, t)
            d = add(mul(add(mul(py, math.cos(a)), mul(pz, math.sin(a))), math.cos(l)), mul(px, math.sin(l)))
            f = unit(sub(cross(px, d), mul(d, dot(cross(px, d), d)))); x_ = cross(d, f)
            held = split((*x_, 0., *d, 0., *f, 0., 0., 0., 0., 1.))[1]; q = qmul(held, back(turn))
            # Where the wrist is when the palm lies on the haft.
            goal = sub(add(g, turnv(trs(q=held), grip)), turnv(trs(q=q), palm)); qs = [split(w[i])[1] for i in ids]
            u_, f_ = size(sub(E, S)), size(sub(H, E)); line = sub(goal, S); far = max(abs(u_ - f_) * 1.02, min(size(line), (u_ + f_) * .999)); worst = max(worst, abs(size(line) - far)); u = unit(line)
            x = (u_ * u_ - f_ * f_ + far * far) / (2 * far); pole = add(mul(sub(E, S), .8), elbow); pole = unit(sub(pole, mul(u, dot(pole, u))))
            e = add(add(S, mul(u, x)), mul(pole, math.sqrt(max(0., u_ * u_ - x * x)))); h = add(S, mul(u, far))
            q1 = qmul(between(unit(sub(E, S)), unit(sub(e, S))), qs[0]); half = qmul(between(unit(sub(E, S)), unit(sub(e, S))), qs[1])
            see = turnv(trs(q=qmul(half, back(qs[1]))), sub(H, E)); q2 = qmul(between(unit(see), unit(sub(h, e))), half); up = split(w[self.parent[ids[0]]])[1]
            for r, v in zip(out, (qmul(back(up), q1), qmul(back(q1), q2), qmul(back(q2), q))):
                if r and sum(p * o for p, o in zip(r[-1], v)) < 0: v = tuple(-p for p in v)
                r.append(v)
        self.clips[clip] = [k for k in self.clips[clip] if not (k[0] in ids and k[1] == 'rotation')] + [(i, 'rotation', stamp, r, 'LINEAR') for i, r in zip(ids, out)]
        return max(worst, self.grasp(clip, spec, at, other, fist, None, fps)) if at is not None else worst

    # --- what hangs ----------------------------------------------------------------------------------------------------
    def hang(self, name, parent, points):
        """
        A chain for something the bank's body cannot know about: a strip of a cape, a braid, a tail of cloth. It hangs from a bone of the
        file and never touches the body's own bones. points: from where it hangs to its end, in the pose one models in.
        """
        p = self.find(parent)
        ids = []
        for k, q in enumerate(points[:-1]):
            i = len(self.names)
            m = self.bind[p][:12] + (*q, 1.)
            t, r, s = split(times(inverse(self.bind[p]), m))
            self.names.append(f'{name}_{k + 1:02d}'); self.parent.append(p)
            self.t.append(t); self.q.append((0., 0., 0., 1.)); self.s.append((1., 1., 1.)); self.k.append(1.)
            self.bind.append(m); self.joints.append(i); ids.append(i); self.hanging.add(i)
            p = i
        self.chains.append({'name': name, 'ids': ids, 'points': [tuple(q) for q in points]})
        self.told = {}
        return self

    def halves(self, swell=1.2, only=('shoulder', 'elbow', 'knee', 'ankle')):
        """
        One more bone in the middle of each joint, that turns half as far as the joint and swells a little as it bends. Skin that goes straight from one bone
        to the next loses flesh by the cosine of half the angle: a shoulder at 100 degrees is left as thin as a wrist. By way of this one it loses next to
        nothing. Call it once, before glb.write: the weights and every clip are seen to there. The bones of the bank stay as they are, so that any clip fits.
        """
        for s in 'lr':
            for word, role in (('shoulder', 'arm'), ('elbow', 'fore'), ('knee', 'shin'), ('ankle', 'foot')):
                try: low = self.role(role, s)
                except (KeyError, SystemExit, StopIteration): continue
                up = self.parent[low]
                if word not in only or up not in self.joints or any(x == low for _, x, _ in self.half): continue
                i, m = len(self.names), self.bind[up][:12] + (*self.bind[low][12:15], 1.); t, _, _ = split(times(inverse(self.bind[up]), m))
                self.names.append(f'half_{word}_{s}'); self.parent.append(up); self.t.append(t); self.q.append((0., 0., 0., 1.)); self.s.append((1., 1., 1.)); self.k.append(1.)
                self.bind.append(m); self.joints.append(i); self.hanging.add(i); self.half.append((i, low, swell))
        self.told = {}
        return self

    def _halved(self, clip):
        """The tracks of those bones in one clip."""
        own, out = {i: (ts, vs, how) for i, way, ts, vs, how in self.clips[clip] if way == 'rotation'}, []
        end = self.length(clip); n = max(1, round(end * 30)); stamp = [end * k / n for k in range(n + 1)]
        for i, low, swell in self.half:
            if low not in own: continue
            turns, wide = [], []
            for t in stamp:
                x, y, z, w = self.q[low]; q = qmul(_sample(*own[low], t, 'rotation'), (-x, -y, -z, w)); q = tuple(-c for c in q) if q[3] < 0 else q
                turns.append(slerp((0., 0., 0., 1.), q, .5)); wide.append((1 / max(.75, math.cos(math.acos(min(1., q[3])) / 2)) ** swell,) * 3)
            out += [(i, 'rotation', stamp, turns, 'LINEAR')] + ([(i, 'scale', stamp, wide, 'LINEAR')] if max(w[0] for w in wide) > 1.004 else [])
        return out

    def _by_halves(self, part, rows):
        """What two bones share at a joint hangs from the one between them: wholly in the middle of the bend, less and less towards both sides."""
        number = {j: n for n, j in enumerate(self.joints)}
        for i, low, _ in self.half:
            up = self.parent[low]; h, u, l = number[i], number[up], number[low]; at = self.bind[low][12:15]
            kid = max((c for c in self.children(low) if c not in self.hanging), key=lambda c: size(sub(self.bind[c][12:15], at)), default=None)
            before, after = unit(sub(at, self.bind[up][12:15])), unit(sub(self.bind[kid][12:15], at)) if kid is not None else None
            way = unit(add(before, after)) if after else before; wide = 1.5 * next((g for k, g in GIRTH if k in plain(self.names[low])), .06)
            for p, row in zip(part.v, rows):
                both = row.get(u, 0.) + row.get(l, 0.)
                if both < .02 or h in row: continue
                # By the place beside the joint, and never more than the two bones had: a spine's share of a shoulder stays the spine's.
                d = dot(sub(p, at), way); k = clamp(1 - abs(d) / wide); k = k * k * (3 - 2 * k); a = row.get(l, 0.) / both; k = max(k if size(sub(p, at)) < 2.2 * wide else 0., 1 - abs(2 * a - 1))
                row.pop(u, None); row.pop(l, None); row[h] = both * k
                if k < 1: x = l if d > 0 else u; row[x] = row.get(x, 0.) + both * (1 - k)
        return rows

    def sway(self, clip, stiff=.12, drag=.06, weight=9.8, wind=(0, 0, 0), keep_out=(), fps=30, loop=None, closed=None, settle=1.5, only=None):
        """
        Lets the hanging chains swing with a clip and writes it into the clip. wind blows on them: a run on the spot needs the air that
        comes against it, about (0, 0, -6). keep_out: (bone, bone, radius) capsules of the body they must not enter.
          stiff   how much a chain holds the pose it was modelled in: cloth .1, a stiff coat .3; 0 for what hangs free in the air (a
                  lantern on its ring): with more than that it would stay lying as the hand lay when it was modelled. What hangs AGAINST
                  something (a key before a coat that widens downwards) needs .3 to .5: keep_out knows the body's capsules, not the cloth, and
                  straight down is into it
          closed  beginning of the names of the strips of ONE garment that goes round the legs (a coat, a skirt), hung in their order round the
                  body. Those do not swing one by one, or two of them would part and let the knee out between them: see _round
          settle  seconds it hangs in the first pose before the clip begins, so that it does not fall in its first moments
          only    beginning of the names of the chains to do now, when they want different numbers
        """
        chains = [c for c in self.chains if not only or c['name'].startswith(only)]
        if not chains: return self
        end = self.length(clip) or 1 / fps
        loop = plain(clip).endswith('loop') if loop is None else loop
        n = max(2, round(end * fps))
        dt, sub_ = end / n, 4
        caps = [(self.find(a), self.find(b), r) for a, b, r in keep_out]
        if closed:
            ring = [c for c in chains if c['name'].startswith(closed)]
            if len(ring) < 3: raise SystemExit(f'sway: closed={closed!r} needs three strips or more; there are ' + (', '.join(c['name'] for c in chains) or 'none'))
            self._round(clip, ring, caps, n, end, loop)
            chains = [c for c in chains if c not in ring]
        frames = [self.world(clip, k * dt) for k in range(n + 1)]
        for ch in chains:
            ids, home = ch['ids'], self.parent[ch['ids'][0]]
            inv = inverse(self.bind[home])
            rest = [apply(inv, q) for q in ch['points']]
            goal = lambda w: [apply(w[home], q) for q in rest]
            now = goal(frames[0]); old = list(now)
            long_ = [size(sub(b, a)) for a, b in zip(ch['points'], ch['points'][1:])]
            turns, rounds = [], 4 if loop else 1

            def step(w0, w1, g0, g1, times_):
                """From one moment of the clip to the next, in small steps."""
                nonlocal now, old
                for s in range(times_):
                    f, h = (s + 1) / times_, dt / sub_
                    want = [mix(a, b, f) for a, b in zip(g0, g1)]
                    nxt = []
                    for i, p in enumerate(now):
                        v = mul(sub(p, old[i]), 1 - drag)
                        q = add(add(p, v), mul((wind[0], wind[1] - weight, wind[2]), h * h))
                        nxt.append(mix(q, want[i], stiff / sub_ * (1.6 if i < 2 else 1)))
                    old, now = now, nxt
                    for _ in range(3):
                        now[0] = want[0]
                        for i, L in enumerate(long_):
                            d = sub(now[i + 1], now[i]); m = size(d) or 1e-9
                            now[i + 1] = add(now[i], mul(d, L / m))
                        for a, b, rad in caps:
                            pa, pb = w1[a][12:15], w1[b][12:15]
                            ab = sub(pb, pa)
                            for i in range(1, len(now)):
                                c = add(pa, mul(ab, clamp(dot(sub(now[i], pa), ab) / max(1e-9, dot(ab, ab)))))
                                d = sub(now[i], c); m = size(d)
                                if 1e-9 < m < rad: now[i] = add(c, mul(d, rad / m))
            g = goal(frames[0]); step(frames[0], frames[0], g, g, round(settle / dt * sub_))
            old = list(now)
            for r in range(rounds):
                turns = []
                for k in range(n + 1):
                    w0, w1 = frames[max(0, k - 1)], frames[k]
                    if k or r: step(w0, w1, goal(w0), goal(w1), sub_)
                    turns.append(self._aim(ch, w1, now))
            if loop:
                blend = max(2, n // 6)
                for k in range(blend + 1):
                    f = k / blend
                    turns[n - blend + k] = [slerp(a, b, f) for a, b in zip(turns[n - blend + k], turns[0])]
            self._hung(clip, ids, [k * dt for k in range(n + 1)], turns)
        return self

    def _aim(self, ch, w, points):
        """The turns that lay a chain along these places."""
        up, qs = split(w[self.parent[ch['ids'][0]]])[1], []
        for i, j in enumerate(ch['ids']):
            rest_dir = unit(turnv(inverse(self.bind[self.parent[j]])[:12] + (0., 0., 0., 1.), sub(ch['points'][i + 1], ch['points'][i])))
            whole = qmul(between(unit(turnv(trs(q=up), rest_dir)), unit(sub(points[i + 1], points[i]))), up)
            qs.append(qmul((-up[0], -up[1], -up[2], up[3]), whole)); up = whole
        return qs

    def _hung(self, clip, ids, stamp, turns):
        out = []
        for i, j in enumerate(ids):
            row = [q[i] for q in turns]
            for k in range(1, len(row)):
                if sum(x * y for x, y in zip(row[k - 1], row[k])) < 0: row[k] = tuple(-x for x in row[k])
            out.append((j, 'rotation', stamp, row, 'LINEAR'))
        self.clips[clip] = [t for t in self.clips[clip] if t[0] not in ids] + out

    def _round(self, clip, ring, caps, n, end, loop, along=.62):
        """
        A garment closed round the legs. The strips only go outwards, each along its own way from the body's middle, as far as a leg asks for
        at the strip OR anywhere on the cloth between it and its neighbours; the neighbours go along with it, and it all comes late and softly.
        """
        if not caps: raise SystemExit('sway: a closed garment needs keep_out: the legs, as (bone, bone, radius) of thigh and shin with the cloth\'s own clearance')
        home = self.parent[ring[0]['ids'][0]]; inv = inverse(self.bind[home]); m, levels = len(ring), min(len(c['points']) for c in ring)
        rest = [[apply(inv, p) for p in c['points']] for c in ring]
        mid = mul(tuple(sum(c['points'][0][a] for c in ring) for a in range(3)), 1 / m)
        outs = []
        for c in ring:
            d = sub(c['points'][1], mid); outs.append(turnv(inv, unit((d[0], 0., d[2]))))
        # Is it a whole ring (a skirt) or open in front (a coat)? It is open where the gap between the last strip and the first is wide.
        gap = lambda a, b: size(sub(ring[a]['points'][0], ring[b]['points'][0]))
        whole = m > 3 and gap(-1, 0) < 1.8 * sum(gap(i, i + 1) for i in range(m - 1)) / (m - 1)
        beside = lambda i: [x % m for x in (i - 1, i + 1) if whole or 0 <= x < m]
        frames = [self.world(clip, end * k / n) for k in range(n + 1)]
        def near(p, a, b):
            ab = sub(b, a); return size(sub(p, add(a, mul(ab, clamp(dot(sub(p, a), ab) / max(1e-9, dot(ab, ab)))))))
        push = []
        for w in frames:
            legs = [(w[a][12:15], w[b][12:15], r) for a, b, r in caps]; rows = []
            for i in range(m):
                u = turnv(w[home], outs[i]); u = unit((u[0], 0., u[2])); row = [0.]
                for l in range(1, levels):
                    far = 0.
                    for x, f in [(i, 0.)] + [(x, f) for x in beside(i) for f in (.25, .5)]:
                        for g in (0., .5):                                       # at this height, and half way to the one above
                            p = mix(mix(rest[i][l], rest[i][l - 1], g), mix(rest[x][l], rest[x][l - 1], g), f); p = apply(w[home], p)
                            far = max(far, *(way_out(p, u, a, b, r, .36) for a, b, r in legs))
                    row.append(max(far, .55 * row[-1]))
                rows.append(row)
            for _ in range(2): rows = [[max([r[l]] + [along * rows[x][l] for x in beside(i)]) for l in range(levels)] for i, r in enumerate(rows)]
            push.append(rows)
        at = (lambda k: k % n) if loop else (lambda k: max(0, min(n, k)))
        soft = (1, 3, 5, 6, 5, 3, 1)
        long_ = [[size(sub(b, a)) for a, b in zip(c['points'], c['points'][1:])] for c in ring]

        def laid():
            """Where every strip is at every moment, its length kept."""
            out = []
            for i in range(m):
                wide = [[max(push[at(k + d)][i][min(l, levels - 1)] for d in (-3, -2, -1, 0, 1, 2, 3)) for k in range(n + 1)] for l in range(len(rest[i]))]
                rows = []
                for k, w in enumerate(frames):
                    u = turnv(w[home], outs[i]); u = unit((u[0], 0., u[2])); pts = [apply(w[home], rest[i][0])]
                    for l in range(1, len(rest[i])):
                        late = [apply(frames[at(k - d)][home], rest[i][l]) for d in range(1 + 2 * l)]
                        lag = sub(mul(tuple(sum(q[a] for q in late) for a in range(3)), 1 / len(late)), late[0]); lag = sub(lag, mul(u, min(0., dot(lag, u)))); lag = mul(lag, min(1., .16 * sum(long_[i][:l]) / (size(lag) or 1.)))      # who drops from a jump does not open it like an umbrella
                        p = add(add(late[0], lag), mul(u, sum(s * wide[l][at(k + d - 3)] for d, s in enumerate(soft)) / sum(soft)))      # late, and never towards the leg
                        pts.append(add(pts[-1], mul(unit(sub(p, pts[-1])), long_[i][l - 1])))
                    rows.append(pts)
                out.append(rows)
            return out
        for _ in range(4):
            # A strip pushed out also comes up, for its length stays: so it is asked again where it really lies.
            lie, short = laid(), 0.
            for k, w in enumerate(frames):
                legs = [(w[a][12:15], w[b][12:15], r) for a, b, r in caps]
                for i in range(m):
                    for x in beside(i):
                        if x != (i + 1) % m: continue
                        for l in range(1, levels):
                            for f in (0., .25, .5, .75):
                                p = mix(lie[i][k][l], lie[x][k][l], f); lack = max(r - near(p, a, b) for a, b, r in legs)
                                if lack > .004:
                                    short = max(short, lack)
                                    for y in (i, x): push[k][y][l] = max(push[k][y][l], min(.6, push[k][y][l] + lack * .8))
            if short < .01: break
        lie = laid()
        for i, ch in enumerate(ring):
            turns = [self._aim(ch, w, pts) for w, pts in zip(frames, lie[i])]
            if loop: turns[-1] = turns[0]
            self._hung(clip, ch['ids'], [end * k / n for k in range(n + 1)], turns)

    # --- flesh ---------------------------------------------------------------------------------------------------------
    def bones(self):
        """The stretch of flesh each bone moves: (joint number, from, to, girth)."""
        if 'bones' in self.told: return self.told['bones']
        out, hung, half = [], {i for ch in self.chains for i in ch['ids']}, {i for i, _, _ in self.half}
        axis = max(range(3), key=lambda a: sum(abs(dot(unit(self.bind[j][a * 4:a * 4 + 3]), unit(sub(self.bind[c][12:15], self.bind[j][12:15])))) for j in self.joints if j not in hung for c in self.children(j)[:1]))
        for n, j in enumerate(self.joints):
            name, p = plain(self.names[j]), self.bind[j][12:15]
            if j in half or name in ('root', 'armature') or name.startswith('ik') or 'socket' in name or 'slot' in name: continue
            if j in hung:
                ch = next(c for c in self.chains if j in c['ids'])
                out.append((n, p, ch['points'][ch['ids'].index(j) + 1], .03))
                continue
            girth = next((g for k, g in GIRTH if k in name), .06)
            kids = [c for c in self.children(j) if c in self.joints and c not in hung and c not in half]
            tall = max((size(sub(self.bind[c][12:15], p)) for c in kids), default=0)
            if not kids:
                mum = self.bind[self.parent[j]][12:15] if self.parent[j] >= 0 else p
                out.append((n, p, add(p, mul(unit(self.bind[j][axis * 4:axis * 4 + 3]), max(.02, .8 * size(sub(p, mum))))), girth))
            for c in kids:
                q = self.bind[c][12:15]
                if size(sub(q, p)) > .3 * tall: out.append((n, p, q if 'hip' not in name and 'pelvis' not in name else mix(p, q, .5), girth))
        self.told['bones'] = out
        return out

    def weights(self, part, soft=4):
        """Four bones and their shares for every vertex. part.bones narrows them down: one name moves the piece as one."""
        if part.shares and not self.half: return part.shares
        key = id(part)
        if key in self.told and self.told[key][0] is part: return self.told[key][1]          # the piece is kept beside them: a new one may be given the number of one that is gone
        if part.shares: self.told[key] = (part, _four(self._by_halves(part, [{n: x for n, x in r if x} for r in part.shares]))); return self.told[key][1]          # what was grown round the bones brings its own shares
        can = self.bones()
        if part.bones:
            wanted = [plain(b) for b in part.bones]
            can = [b for b in can if any(w == plain(self.names[self.joints[b[0]]]) or w in plain(self.names[self.joints[b[0]]]) for w in wanted)]
            if not can: raise KeyError(f'{part.name}: no bone like {part.bones}')
        else: can = [b for b in can if not any(self.joints[b[0]] in ch['ids'] for ch in self.chains)]
        rows = []
        for p in part.v:
            near = {}
            for n, a, b, girth in can:
                ab = sub(b, a)
                c = add(a, mul(ab, clamp(dot(sub(p, a), ab) / max(1e-12, dot(ab, ab)))))
                d = max(1e-4, size(sub(p, c)) / girth)
                if d < near.get(n, 1e9): near[n] = d
            least = min(near.values())
            w = {n: (least / d) ** 7 for n, d in near.items() if least / d > .3}
            total = sum(w.values())
            rows.append({n: x / total for n, x in w.items()})
        beside = part.beside()
        for _ in range(soft if len({n for n, *_ in can}) > 1 else 0):
            rows = [_blend(row, [rows[j] for j in beside[i]]) for i, row in enumerate(rows)]
        if self.half and len({n for n, *_ in can}) > 1: rows = self._by_halves(part, [dict(r) for r in rows])
        self.told[key] = (part, _four(rows)); return self.told[key][1]

    # --- writing -------------------------------------------------------------------------------------------------------
    def write(self, w, clips=None):
        base, nodes = len(w.doc['nodes']), w.doc['nodes']
        for i, name in enumerate(self.names):
            n = {'name': name, 'translation': list(self.t[i]), 'rotation': list(self.q[i]), 'scale': list(self.s[i])}
            kids = self.children(i)
            if kids: n['children'] = [c + base for c in kids]
            if i in self.hanging: n['extras'] = {'hangs': True}
            nodes.append(n)
        self.tops = [i + base for i, p in enumerate(self.parent) if p < 0]
        ibm = w.put([inverse(self.bind[j]) for j in self.joints], 'MAT4')
        w.doc.setdefault('skins', []).append({'joints': [j + base for j in self.joints], 'inverseBindMatrices': ibm, 'skeleton': self.tops[0]})
        for name in clips if clips is not None else self.clips:
            if name not in self.clips: raise KeyError(f'no clip {name!r}; there are: ' + ', '.join(self.clips))
            a, seen = {'name': name, 'channels': [], 'samplers': []}, {}
            if name in self.notes: a['extras'] = {'forge': self.notes[name]}
            for i, way, ts, vs, how in [*self.clips[name], *(self._halved(name) if self.half else ())]:
                if way == 'scale' and all(abs(x - y) < 1e-4 for v in vs for x, y in zip(v, self.s[i])): continue
                if way == 'translation': vs = [mul(v, self.k[i]) for v in vs]
                key = tuple(ts)
                if key not in seen: seen[key] = w.put(list(ts), 'SCALAR', span=True)
                a['samplers'].append({'input': seen[key], 'output': w.put(vs, 'VEC4' if way == 'rotation' else 'VEC3'), 'interpolation': how})
                a['channels'].append({'sampler': len(a['samplers']) - 1, 'target': {'node': i + base, 'path': way}})
            w.doc.setdefault('animations', []).append(a)
        return len(w.doc['skins']) - 1


def _row(rows, t):
    """A number that goes from one row to the next."""
    if t <= rows[0][0]: return rows[0][1]
    for (a, x), (b, y) in zip(rows, rows[1:]):
        if t <= b: f = (t - a) / max(1e-9, b - a); return x + (y - x) * f * f * (3 - 2 * f)
    return rows[-1][1]


def _four(rows):
    """The four largest shares of each corner, one in all: no more go into a file."""
    out = []
    for row in rows: top = sorted(row.items(), key=lambda x: -x[1])[:4]; total = sum(x for _, x in top); out.append([(n, x / total) for n, x in top] + [(0, 0.)] * (4 - len(top)))
    return out


def _blend(own, others):
    out = {n: x * .5 for n, x in own.items()}
    k = .5 / len(others) if others else 0
    for o in others:
        for n, x in o.items(): out[n] = out.get(n, 0) + x * k
    return out if others else own


def _sample(ts, vs, how, t, way):
    if t <= ts[0]: return vs[0]
    if t >= ts[-1]: return vs[-1]
    lo, hi = 0, len(ts) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if ts[m] <= t: lo = m
        else: hi = m
    if how == 'STEP': return vs[lo]
    f = (t - ts[lo]) / max(1e-9, ts[hi] - ts[lo])
    return slerp(vs[lo], vs[hi], f) if way == 'rotation' else mix(vs[lo], vs[hi], f)
