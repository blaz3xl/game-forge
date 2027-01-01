"""
Bending a clip of the bank to the one who wears it. A bank's people are young, sound and ready to fight; an old man, a clerk, a queen stand
otherwise. Nothing is invented: the clip goes on moving, and a few numbers say how this body does it. And a hand brought to where a gesture
needs it, because a light is for seeing by and is held above the eyes, not before the belly.
"""
import math

from .mat import between, euler, inverse, qmul, slerp, split, times, trs, turnv
from .shape import add, clamp, dot, ease, mix, mul, size, sub, unit

FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky', 'little')
ID = (0., 0., 0., 1.)


def back(q): return (-q[0], -q[1], -q[2], q[3])


def spin(axis, deg):
    a = math.radians(deg) / 2
    return (*mul(unit(axis), math.sin(a)), math.cos(a))


def turn(q, v): return turnv(trs(q=q), v)


class Body:
    """One moment of a clip that can be changed bone by bone: every bone's own turn and place, and where that puts it in the world."""
    def __init__(self, rig, clip, t):
        self.rig, n = rig, len(rig.names)
        w = rig.world(clip, t)
        self.Q = []
        for i, p in enumerate(rig.parent):
            q = split(w[i])[1]
            self.Q.append(qmul(back(split(w[p])[1]), q) if p >= 0 else q)
        self.T = [tuple(times(inverse(w[p]), w[i])[12:15]) if p >= 0 else tuple(w[i][12:15]) for i, p in enumerate(rig.parent)]
        self.S = [split(m)[2] for m in w]
        self.at = [tuple(m[12:15]) for m in w]
        self.way = [split(m)[1] for m in w]

    def again(self):
        for i, p in enumerate(self.rig.parent):
            if p < 0: self.way[i], self.at[i] = self.Q[i], self.T[i]
            else:
                self.way[i] = qmul(self.way[p], self.Q[i])
                self.at[i] = add(self.at[p], turn(self.way[p], tuple(x * s for x, s in zip(self.T[i], self.S[p]))))

    def set(self, i, q):
        """This bone looks that way in the world; what hangs from it goes along."""
        p = self.rig.parent[i]
        self.Q[i] = qmul(back(self.way[p]), q) if p >= 0 else q
        self.again()

    def limb(self, a, b, c, goal, pole):
        """Two bones that bring their end to a place, the middle joint towards pole. Gives how far it stays short."""
        S, E, H = self.at[a], self.at[b], self.at[c]
        u, l = size(sub(E, S)), size(sub(H, E)); line = sub(goal, S); far = clamp(size(line), abs(u - l) * 1.02, (u + l) * .998); d = unit(line)
        x = (u * u - l * l + far * far) / (2 * far); pole = sub(pole, mul(d, dot(pole, d)))
        e = add(add(S, mul(d, x)), mul(unit(pole), math.sqrt(max(0., u * u - x * x)))); h = add(S, mul(d, far))
        self.set(a, qmul(between(unit(sub(E, S)), unit(sub(e, S))), self.way[a]))
        self.set(b, qmul(between(unit(sub(self.at[c], self.at[b])), unit(sub(h, self.at[b]))), self.way[b]))
        return size(sub(goal, self.at[c]))


def _hangs(rig, i, top):
    while i >= 0:
        if i == top: return True
        i = rig.parent[i]
    return False


def _finger_line(rig, hand, kind):
    """The joints of one finger, from the palm to its tip."""
    return sorted((i for i, n in enumerate(rig.names) if kind in n.lower() and _hangs(rig, i, hand)), key=lambda i: len(rig._line(i)))


def _relaxed(rig, hand):
    """Fingers that do nothing: each a little more bent than the one before, the thumb beside them. From the pose the bank rests in, palms down."""
    rest = rig.world(); way, out = {i: split(m)[1] for i, m in enumerate(rest)}, {}
    now = {hand: way[hand]}
    more = {'index': 0., 'middle': 3., 'ring': 6., 'pinky': 9., 'little': 9.}
    for i in range(len(rig.names)):
        if i == hand or not _hangs(rig, i, hand): continue
        p, name = rig.parent[i], rig.names[i].lower()
        if p not in now: continue
        kind = next((f for f in FINGERS if f in name), None); deep = 0; j = p
        while j != hand: deep += 1; j = rig.parent[j]
        kids = rig.children(i)
        d = sub(rest[kids[0]][12:15], rest[i][12:15]) if kids else sub(rest[i][12:15], rest[p][12:15])
        axis = (d[2], 0., -d[0])                             # across the finger and the way the palm looks: it bends towards the palm
        deg = 0. if not kind or size(axis) < 1e-6 else 6. if kind == 'thumb' else (9. + more[kind], 18. + more[kind], 13.)[min(2, deep)]
        # What the joint before it has turned goes along with it.
        carried = qmul(now[p], back(way[p]))
        now[i] = qmul(qmul(carried, spin(axis, deg) if deg else ID), way[i])
        if kind == 'thumb' and deep == 0 and len(fore := _finger_line(rig, hand, 'index')) > 1 and len(own := _finger_line(rig, hand, 'thumb')) > 1:
            # Laid beside the forefinger: as the bank rests it, it stands off like a hook.
            at = rest[i][12:15]; have, want = unit(sub(rest[own[-1]][12:15], at)), unit(sub(rest[fore[1]][12:15], at)); far = math.degrees(math.acos(clamp(dot(have, want), -1., 1.)))
            now[i] = qmul(slerp(ID, between(have, want), clamp(1 - 15. / max(1e-6, far))), now[i])
        out[i] = qmul(back(now[p]), now[i])
    return out


def _side(body, l, r):
    """To the left of the one who stands there, along the ground."""
    d = sub(body.at[l], body.at[r]); return unit((d[0], 0., d[2]))


def _write(rig, clip, name, frames, stamp, places=()):
    """Puts the changed moments into the clip: only the bones that really differ, and the hips' place."""
    old = [Body(rig, clip, t) for t in stamp]; keep = list(rig.clips[clip]); out = []
    chained = {i for c in rig.chains for i in c['ids']}
    for i in range(len(rig.names)):
        if i in chained: continue
        if any(abs(dot4(a.Q[i], b.Q[i])) < 1 - 1e-7 for a, b in zip(old, frames)):
            vs = [b.Q[i] for b in frames]
            for k in range(1, len(vs)):
                if dot4(vs[k - 1], vs[k]) < 0: vs[k] = tuple(-x for x in vs[k])
            keep = [t for t in keep if not (t[0] == i and t[1] == 'rotation')]; out.append((i, 'rotation', stamp, vs, 'LINEAR'))
        if i in places:
            keep = [t for t in keep if not (t[0] == i and t[1] == 'translation')]; out.append((i, 'translation', stamp, [mul(b.T[i], 1 / rig.k[i]) for b in frames], 'LINEAR'))
    rig.clips[name or clip] = keep + out
    return rig


def dot4(a, b): return sum(x * y for x, y in zip(a, b))


def _row(rows, t):
    if t <= rows[0][0]: return rows[0][1]
    for (a, x), (b, y) in zip(rows, rows[1:]):
        if t <= b: return x + (y - x) * ease((t - a) / max(1e-9, b - a))
    return rows[-1][1]


def bend(rig, clip, name=None, feet=1., stagger=1., toes=0., stand=0., shoulders=0., arms=0., elbows=0., lean=0., head=0., rest='', swing=.35, apart=0., weight='', tip=5., fps=30):
    """
    The same clip, worn by another body. All numbers at 0 (feet and stagger at 1) change nothing.
      feet       how far apart the feet are, beside the clip: .5 = half. Fighters stand wide; people who wait stand under their own hips
      stagger    the same from front to back: .4 brings the forward foot back
      toes       degrees each foot is turned inwards
      stand      0 to 1: how much of the bend of the knees goes (1: the straighter leg nearly stretched)
      shoulders  degrees they drop
      arms       degrees the upper arms come in towards the body; below 0 they open away from it (they stop before they enter it, if the body is as wide as the bank's)
      elbows     0 to 1: how much straighter the arms hang
      lean       degrees the back bows forwards, spread over the spine; the face goes on looking where it looked. head = degrees it lifts
      rest       'l', 'r' or 'lr': this arm does nothing. It hangs, its fingers half open, and keeps 'swing' of what the clip did with it.
                 apart = degrees it hangs farther out, over a coat or a wide skirt
      weight     'l' or 'r': the leg that carries. The hips go over that foot and tip by 'tip' degrees, the back leans the other way, the other
                 knee is loose and its foot a little ahead and turned out. For clips that stand, not for those that walk
    """
    parts = {k: rig.role(k) for k in ('hips', 'neck', 'head')}
    for s in 'lr': parts.update({f'{k}_{s}': rig.role(k, s) for k in ('arm', 'fore', 'hand', 'thigh', 'shin', 'foot')})
    spine = [i for i in rig._line(rig.parent[parts['neck']]) if i != parts['hips'] and _hangs(rig, i, parts['hips'])]
    end = rig.length(clip); n = max(1, round(end * fps)); stamp = [end * k / n for k in range(n + 1)]
    frames = [Body(rig, clip, t) for t in stamp]; hips = parts['hips']
    up = [0., 0., 0.]
    legs = [(parts[f'thigh_{s}'], parts[f'shin_{s}'], parts[f'foot_{s}'], 1 if s == 'l' else -1) for s in 'lr']
    moves_legs = feet != 1 or stagger != 1 or stand or toes
    goals = []
    for b in frames:
        side = _side(b, legs[0][0], legs[1][0]); ahead = (-side[2], 0., side[0]); c = mix(b.at[legs[0][0]], b.at[legs[1][0]], .5); row = []
        for a, m, f, s in legs:
            d = sub(b.at[f], c); x, z = dot(d, side), dot(d, ahead)
            row.append(add(add((c[0], b.at[f][1], c[2]), mul(side, x * feet)), mul(ahead, z * stagger)))
        goals.append((side, ahead, row))
    rise = 0.
    if stand:
        # As high as the legs allow at every moment of the clip, so that the hips keep their own movement.
        room = []
        for b, (_, _, row) in zip(frames, goals):
            for (a, m, f, _), g in zip(legs, row):
                L = .995 * (size(sub(b.at[m], b.at[a])) + size(sub(b.at[f], b.at[m]))); d = sub(g, b.at[a])
                room.append(g[1] + math.sqrt(max(0., L * L - d[0] * d[0] - d[2] * d[2])) - b.at[a][1])
        rise = max(0., min(room)) * stand
    means = {}
    for s in rest:
        for k in ('arm', 'fore'):
            i, first, total = parts[f'{k}_{s}'], frames[0].way[parts[f'{k}_{s}']], [0.] * 4
            for b in frames:
                q = b.way[i]; sign = 1 if dot4(first, q) >= 0 else -1; total = [x + sign * y for x, y in zip(total, q)]
            L = math.sqrt(dot4(total, total)); means[i] = tuple(x / L for x in total)
    still = rig.world(); own = lambda i: split(still[i])[1]
    loose = {s: _relaxed(rig, parts[f'hand_{s}']) for s in rest}
    for b, (side, ahead, row) in zip(frames, goals):
        soles = [b.way[f] for _, _, f, _ in legs]; face = b.way[parts['head']]
        was = {s: [b.way[parts[f'{k}_{s}']] for k in ('arm', 'fore')] for s in 'lr'}
        if rise:
            p = rig.parent[hips]; b.T[hips] = add(b.T[hips], turn(back(b.way[p]), (0., rise, 0.)) if p >= 0 else (0., rise, 0.)); b.again()
        if moves_legs:
            for (a, m, f, s), g, sole in zip(legs, row, soles):
                knee = sub(b.at[m], mix(b.at[a], b.at[f], .5)); b.limb(a, m, f, g, add(mul(unit(knee) if size(knee) > 1e-4 else ahead, 1.), mul(ahead, .25)))
                b.set(f, qmul(spin((0, 1, 0), -toes * s), sole))
        if lean:
            for i in spine: b.set(i, qmul(spin(side, lean / len(spine)), b.way[i]))
        if lean or head: b.set(parts['head'], qmul(spin(side, -head), face))
        for s in 'lr':
            k = 1 if s == 'l' else -1; a, m, h = (parts[f'{x}_{s}'] for x in ('arm', 'fore', 'hand'))
            if shoulders:
                c = rig.parent[a]
                if c not in spine: keep = b.way[a]; b.set(c, qmul(spin(ahead, -shoulders * k), b.way[c])); b.set(a, keep)
            if s in rest:
                q = split(trs(q=between((1., 0., 0.), side)))[1]
                down = lambda out, front: unit(add(add(mul(side, out * k), (0., -1., 0.)), mul(ahead, front)))
                for i, j, way in ((a, m, down(.13 + math.tan(math.radians(apart)), .02)), (m, h, down(.05 + math.tan(math.radians(apart)) * .7, .20))):
                    free = qmul(qmul(between(turn(q, unit(sub(still[j][12:15], still[i][12:15]))), way), q), own(i))
                    d = qmul(b.way[i] if i == a else was[s][1], back(means[i]))
                    if d[3] < 0: d = tuple(-x for x in d)
                    b.set(i, qmul(slerp(ID, d, swing), free))
                b.Q[h] = rig.q[h]
                for i, r in loose[s].items(): b.Q[i] = r
                b.again(); continue
            if arms:
                d = unit(sub(b.at[m], b.at[a])); wide = math.degrees(math.atan2(dot(d, side) * k, max(1e-6, -d[1])))
                b.set(a, qmul(spin(ahead, -k * clamp(arms, -90., max(0., wide - 3.))), b.way[a]))
            if elbows:
                u, f = unit(sub(b.at[m], b.at[a])), unit(sub(b.at[h], b.at[m])); b.set(m, qmul(slerp(ID, between(f, u), elbows), b.way[m]))
    if weight: _carry(frames, hips, spine, parts, weight, tip)
    return _write(rig, clip, name, frames, stamp, (hips,) if rise or weight else ())


def _carry(frames, hips, spine, parts, s, tip, over=.72):
    """The weight on one leg, as anybody waits who is not about to fight."""
    k, o = (1, 'r') if s == 'l' else (-1, 'l'); foot = lambda b, x: b.at[parts[f'foot_{x}']]; low = [min(foot(b, x)[1] for b in frames) for x in 'lr']
    if any(foot(b, x)[1] - y > .05 for b in frames for x, y in zip('lr', low)): raise SystemExit("bend: weight is for clips that stand; in this one a foot leaves the ground")
    room, kept = [], []
    def shift(b, d):
        p = b.rig.parent[hips]; b.T[hips] = add(b.T[hips], turn(back(b.way[p]), d) if p >= 0 else d); b.again()
    for b in frames:
        side = _side(b, parts['thigh_l'], parts['thigh_r']); ahead = (-side[2], 0., side[0])
        face, arms = b.way[parts['head']], {x: b.way[parts[f'arm_{x}']] for x in 'lr'}; row = {x: (foot(b, x), b.way[parts[f'foot_{x}']]) for x in 'lr'}
        row[o] = (add(row[o][0], add(mul(side, -.015 * k), mul(ahead, .055))), qmul(spin((0, 1, 0), -20. * k), row[o][1]))
        mid = mix(b.at[parts['thigh_l']], b.at[parts['thigh_r']], .5); want = mix(row[o][0], row[s][0], over)
        shift(b, mul(side, clamp(dot(sub(want, mid), side), -.09, .09)))
        b.set(hips, qmul(spin(ahead, tip * k), b.way[hips]))
        for i in spine: b.set(i, qmul(spin(ahead, -1.6 * tip * k / len(spine)), b.way[i]))
        b.set(parts['head'], qmul(spin(ahead, -.4 * tip * k), face))
        for x in 'lr': b.set(parts[f'arm_{x}'], arms[x])
        kept.append((side, ahead, row))
        for x, most in ((s, .994), (o, .985)):
            a, m, f = (parts[f'{j}_{x}'] for j in ('thigh', 'shin', 'foot')); L = most * (size(sub(b.at[m], b.at[a])) + size(sub(b.at[f], b.at[m]))); d = sub(row[x][0], b.at[a])
            room.append(row[x][0][1] + math.sqrt(max(0., L * L - d[0] * d[0] - d[2] * d[2])) - b.at[a][1])
    up = (0., min(room), 0.)                                     # the same for the whole clip: breathing stays
    for b, (side, ahead, row) in zip(frames, kept):
        shift(b, up)
        for x in 'lr':
            a, m, f = (parts[f'{j}_{x}'] for j in ('thigh', 'shin', 'foot')); b.limb(a, m, f, row[x][0], add(ahead, mul(side, .18 * (1 if x == 'l' else -1) * (x == o)))); b.set(f, row[x][1])


def landmarks(rig, w):
    """Heights one measures a gesture by, at a moment: the crown, the eyes, the shoulder's joint, the chest's middle. For people."""
    i, top = rig.role('head'), rig.bind[rig.role('head')][13]
    m = times(w[i], inverse(rig.bind[i])); p = rig.bind[i][12:15]
    spot = lambda y, z: add(turnv(m, add(p, (0., y * top, z * top))), m[12:15])
    sh = [w[rig.role('arm', s)][12:15] for s in 'lr']; hp = w[rig.role('hips')][12:15]; neck = mix(*sh, .5)
    return {'crown': spot(.125, 0.), 'eyes': spot(.045, .05), 'shoulder': neck, 'chest': mix(neck, hp, .35), 'hips': hp}


def reach(rig, clip, hand='r', at=(.15, .14, .27), of='eyes', when=None, name=None, shrug=14., elbow=(.45, -.75, -.1), wrist=50., grip=None, fps=30):
    """
    Brings a hand where the gesture needs it, and back. at = metres from that landmark of the body (crown, eyes, shoulder, chest): out to the
    hand's own side, up, and ahead. when = [(second, 0 to 1), ...]: how much of it at each moment; without it, always. The shoulder rises with
    the arm. The hand goes on looking the way it looked in the clip, as far as its wrist can turn (wrist = degrees, 0: as the forearm
    carries it); grip = the axis, in the hand's own bone, of what it holds: brought level, so that a lantern hangs from the fist and does
    not lie across it. Gives how far the hand stays from there at the worst: more than 2 cm means that the arm is too short for it.
    """
    a, m, h = (rig.role(k, hand) for k in ('arm', 'fore', 'hand')); k = 1 if hand == 'l' else -1; c = rig.parent[a]
    end = rig.length(clip); n = max(1, round(end * fps)); stamp = [end * j / n for j in range(n + 1)]
    frames, worst = [Body(rig, clip, t) for t in stamp], 0.
    for b, t in zip(frames, stamp):
        share = 1. if when is None else _row(when, t)
        if share <= 1e-4: continue
        side = _side(b, rig.role('arm', 'l'), rig.role('arm', 'r')); ahead = (-side[2], 0., side[0])
        place = landmarks(rig, rig.world(clip, t))[of]
        goal = add(place, add(add(mul(side, at[0] * k), (0., at[1], 0.)), mul(ahead, at[2])))
        high = clamp((goal[1] - b.at[a][1]) / .35)
        was = b.way[h]
        if shrug and high and c >= 0: b.set(c, qmul(spin(ahead, shrug * high * share * k), b.way[c]))
        goal = mix(b.at[h], goal, share)
        bent = sub(b.at[m], mix(b.at[a], b.at[h], .5)); own = unit(bent) if size(bent) > 1e-3 else mul(ahead, -1)
        pole = mix(own, unit(add(add(mul(side, elbow[0] * k), (0., elbow[1], 0.)), mul(ahead, elbow[2]))), share)
        short = b.limb(a, m, h, goal, pole)
        if share > .99: worst = max(worst, short)
        if wrist:
            d = qmul(was, back(b.way[h])); d = tuple(-x for x in d) if d[3] < 0 else d; deg = math.degrees(2 * math.acos(clamp(d[3], -1., 1.)))
            b.set(h, qmul(slerp(ID, d, min(1., wrist / max(1e-6, deg))), b.way[h]))
        if grip:
            g = unit(turn(b.way[h], grip)); flat = (g[0], 0., g[2])
            if size(flat) > .05: b.set(h, qmul(slerp(ID, between(g, unit(flat)), share), b.way[h]))
    _write(rig, clip, name, frames, stamp)
    return worst
