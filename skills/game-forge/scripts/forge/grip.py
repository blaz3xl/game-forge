"""
A hand closed round something of a given thickness: each finger bends joint by joint until its flesh touches, and the thumb comes round from the other side.
A fist taken from a clip is as wide as whatever its actor held. Worked out once for each thickness and written as turns of the fingers: playing it costs nothing.
"""
import math

from .mat import apply, inverse, qmul, split, times, trs, turnv
from .pose import ID, _finger_line, back, spin
from .shape import add, clamp, cross, dot, mul, size, sub, unit

FAT = {'thumb': .0112, 'index': .0092, 'middle': .0095, 'ring': .0090, 'pinky': .0080, 'little': .0080}          # half the thickness of a finger, for a hand of .19 from the wrist to the tips
MOST = (88., 105., 72.)                                                                                          # how far a knuckle bends, from the palm to the tip
turned = lambda axis, deg: spin(axis, deg)
by = lambda q, v: turnv(trs(q=q), v)


def _gap(a, b, p, d, tall=.25):
    """How far a stretch of finger is from the middle line of the haft."""
    best = 1e9
    for k in range(7):
        x = add(a, mul(sub(b, a), k / 6)); y = sub(x, p); best = min(best, size(sub(y, mul(d, clamp(dot(y, d), -tall, tall)))))
    return best


def _apart(a, b, c, d):
    return min(size(sub(add(a, mul(sub(b, a), i / 4)), add(c, mul(sub(d, c), j / 4)))) for i in range(5) for j in range(5))


class Hand:
    def __init__(self, rig, hand):
        self.rig, self.h = rig, rig.role('hand', hand) if hand in 'lr' else rig.find(hand); inv = inverse(rig.bind[self.h])
        self.m = {i: times(inv, rig.bind[i]) for i in range(len(rig.names)) if self.h in rig._line(i)}
        self.lines = {k: q for k in FAT if len(q := _finger_line(rig, self.h, k)) > 1}
        if 'thumb' not in self.lines or len(self.lines) < 3: raise SystemExit(f'{rig.path}: this hand has no fingers of its own to close. A bank with fingers, or a hand modelled closed')
        self.at = {k: [self.m[i][12:15] for i in q] for k, q in self.lines.items()}
        four = [q for k, q in self.at.items() if k != 'thumb']
        for k, q in self.at.items():                                                                               # a bank without a bone at the tips: the last stretch goes on a little
            if len(q) < 4: q.append(add(q[-1], mul(sub(q[-1], q[-2]), .8)))
        self.long = size(mul([sum(q[0][a] for q in four) for a in range(3)], 1 / len(four))); self.k = self.long / .102
        self.along = unit([sum(q[0][a] for q in four) for a in range(3)]); row = sub(four[0][0], four[-1][0]); self.row = unit(sub(row, mul(self.along, dot(row, self.along))))
        self.palm = cross(self.along, self.row)
        if dot(self.palm, self.at['thumb'][-1]) < 0: self.palm = mul(self.palm, -1)
        self.fat = {k: x * self.k for k, x in FAT.items()}; self.flesh = .0135 * self.k                            # from the middle of the hand to the skin of the palm

    def chain(self, kind, turns):
        """The places of a finger after these turns, each about its own joint and carrying what comes after it."""
        q, p, carried = self.at[kind], self.at[kind][0], ID; out = [p]
        for k in range(len(q) - 1):
            if k < len(turns): carried = qmul(carried, turns[k])
            p = add(p, by(carried, sub(q[k + 1], q[k]))); out.append(p)
        return out


def close(rig, radius, hand='r', spec=None, slant=12.):
    """
    The fingers round a haft of this radius (metres, where it is held). Gives {'turns': {bone: its turn}, 'palm': where the haft's middle line passes, in the hand's bone,
    'line': the way it goes, 'gaps': {finger: how far its nearest flesh stays from the haft (the thumb: or from the fingers under it), in metres; below 0 it is in it}}. spec = hold.json, if the haft already has its
    place; else it is laid in the palm, a little aslant, as a hand holds a stick. Put 'palm' in hold.json: with another thickness the haft lies further from the bone.
    """
    H = Hand(rig, hand)
    if spec: d = unit(turnv(chain_turn(spec), (0, 1, 0))); p = tuple(spec.get('palm', (0, .08, 0)))
    else:
        d = add(mul(H.row, math.cos(math.radians(slant))), mul(H.along, math.sin(math.radians(slant))))
        p = add(mul(H.along, H.long * .80 + min(0., .012 * H.k - radius) * .45), mul(H.palm, H.flesh + radius))
    turns, gaps, lay = {}, {}, {}
    for kind, line in H.lines.items():
        if kind == 'thumb': continue
        q = H.at[kind]; fat = H.fat[kind]; want = radius + fat; own = unit(sub(q[1], q[0])); axis = unit(cross(own, H.palm)); done = []
        for k in range(min(3, len(q) - 1)):
            deg, best = 0., 0.
            while deg <= MOST[k]:
                now = H.chain(kind, done + [turned(axis, deg)])
                # It stops at the haft, and at the skin of the palm when the haft is thinner than the hand can close.
                if _gap(now[k], now[k + 1], p, d) < want - .0004 or (k and dot(now[k + 1], H.palm) < H.flesh + fat * .8 and dot(now[k + 1], H.along) < H.long): break
                best = deg; deg += 1.5
            done.append(turned(axis, best))
        lay[kind] = H.chain(kind, done); gaps[kind] = min(_gap(a, b, p, d) for a, b in zip(lay[kind], lay[kind][1:])) - want
        turns.update(_own(H, line, done))
    turns.update(_thumb(H, p, d, radius, lay, gaps))
    return {'turns': turns, 'palm': tuple(round(x, 4) for x in p), 'line': d, 'gaps': {k: round(x, 4) for k, x in gaps.items()}}


def chain_turn(spec):
    from .mat import euler
    return trs(q=euler(*spec.get('turn', (0, 0, 0))))


def _thumb(H, p, d, radius, lay, gaps):
    """It goes round the other way and lies on the haft, or on the fingers where they are in its way: the closest it can be without entering anything."""
    q, fat = H.at['thumb'], H.fat['thumb']; way = unit(sub(q[1], q[0])); u = unit(cross(way, H.palm)); v = unit(cross(way, u)); want = radius + fat
    # Where its tip belongs: in front of the haft, over the first two fingers if they come round that far, else on the haft itself.
    first2 = [lay[k] for k in ('index', 'middle') if k in lay] or [next(iter(lay.values()))]; mid = mul([sum(c[2][a] for c in first2) for a in range(3)], 1 / len(first2)); on = add(p, mul(d, dot(sub(mid, p), d)))
    front = unit(sub(H.palm, mul(d, dot(H.palm, d)))); front = unit(add(front, mul(H.along, -.25))); goal = add(on, mul(front, radius + fat))
    if min(_apart(goal, goal, a, b) for c in first2 for a, b in zip(c, c[1:])) < fat + H.fat['index']: goal = add(on, mul(front, radius + fat + 2 * H.fat['index']))
    others = [(a, b, H.fat[k]) for k, c in lay.items() for a, b in zip(c, c[1:])]
    def turns(x):
        a, b, c, e = x; first = qmul(turned(u, a), turned(v, b)); near = sub(add(p, mul(d, dot(sub(q[1], p), d))), q[1]); ax = cross(way, near); ax = unit(ax) if size(ax) > 1e-6 else u
        return [first, turned(ax, c), turned(ax, e)]
    def cost(x):
        c = H.chain('thumb', turns(x)); bad = 0.
        for k, (a, b) in enumerate(zip(c, c[1:])):
            if k: g = _gap(a, b, p, d) - want; bad += 40 * -g if g < 0 else .25 * g
            for e, f, t in others: g = _apart(a, b, e, f) - fat - t; bad += 30 * -g if g < 0 else 0.
            low = dot(b, H.palm) - H.flesh * .5 if k else 1.; bad += 20 * -low if low < 0 else 0.
        return bad + .8 * size(sub(c[-1], goal)) + sum((g / 60) ** 2 for g in x) * .0025          # of all the ways to get there, the one that turns least
    best = min(((a, b, c, e) for a in (-45., -15., 15., 45.) for b in (-45., -15., 15., 45.) for c in (0., 35.) for e in (0., 40.)), key=cost); now = cost(best)
    for step in (15., 7., 3., 1.5):
        moved = True
        while moved:
            moved = False
            for k, (lo, hi) in enumerate(((-65., 65.), (-65., 65.), (-8., 60.), (-5., 75.))):
                for s in (-step, step):
                    x = list(best); x[k] = clamp(x[k] + s, lo, hi); c = cost(x)
                    if c < now - 1e-7: best, now, moved = tuple(x), c, True
    c = H.chain('thumb', turns(best)); gaps['thumb'] = min([_gap(a, b, p, d) - want for a, b in zip(c[1:], c[2:])] + [_apart(a, b, e, f) - fat - t for a, b in zip(c[1:], c[2:]) for e, f, t in others])
    return _own(H, H.lines['thumb'], turns(best))


def _own(H, line, done):
    """From turns in the hand's frame to what each bone has to be set to."""
    out, carried, before = {}, ID, {}
    for i, t in zip(line, done + [ID] * len(line)):
        mum = H.rig.parent[i]; up = before.get(mum) or split(H.m[mum])[1]; carried = qmul(carried, t); now = qmul(carried, split(H.m[i])[1]); before[i] = now
        out[i] = qmul(back(up), now)
    return out


def write(rig, clip, radius, hand='r', spec=None, when=None, fps=30, slant=12.):
    """The same, put into a clip for as long as it lasts, or by when = [(second, 0..1), ...]: 0 as the clip had them, 1 closed."""
    from .rig import _row, _sample
    from .mat import slerp
    got = close(rig, radius, hand, spec, slant); end = rig.length(clip); own = {i: (ts, vs, how) for i, way, ts, vs, how in rig.clips[clip] if way == 'rotation' and i in got['turns']}
    n = max(1, round(end * fps)) if when else 1; stamp = [end * k / n for k in range(n + 1)]; out = []
    for i, q in got['turns'].items():
        row = []
        for t in stamp:
            a = _sample(*own[i], t, 'rotation') if i in own else rig.q[i]; x = slerp(a, q, _row(when, t) if when else 1.)
            row.append(tuple(-c for c in x) if row and sum(y * z for y, z in zip(row[-1], x)) < 0 else x)
        out.append((i, 'rotation', stamp, row, 'LINEAR'))
    rig.clips[clip] = [t for t in rig.clips[clip] if not (t[0] in got['turns'] and t[1] == 'rotation')] + out
    return got
