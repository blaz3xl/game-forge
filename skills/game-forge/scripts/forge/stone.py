"""
Broken stone. What breaks leaves a flat face and a hard edge, so rock is made of convex blocks cut by planes; a net pushed about looks like dough.
A block is a list of faces, each a list of places seen from outside. It also does for bricks, slabs, steps, kerbs, ruined walls and blocks of ice.

    r = random.Random(4); blocks = [chip(prism(outline, -2, 1.5, top=(.2, 1, .1)), r, 6, .3) for outline in outlines]
    blocks, gone = unseen(blocks, floor=-1.9); rock = solid('rock', blocks)
"""
import math
from collections import defaultdict

from .shape import CLAY, Part, add, cross, dot, mul, size, sub, unit


def prism(outline, low, high, top=(0, 1, 0), at=None):
    """A standing block over a flat convex outline of (x, z). top is the way its upper face looks, turned about the point at, the middle if unsaid."""
    n = len(outline); at = at or (sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n)
    if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(outline, outline[1:] + outline[:1])) > 0: outline = outline[::-1]
    high_at = lambda x, z: max(high - (top[0] * (x - at[0]) + top[2] * (z - at[1])) / top[1], low + .01 * (high - low))
    lo, up = [(x, low, z) for x, z in outline], [(x, high_at(x, z), z) for x, z in outline]
    return [list(up), lo[::-1]] + [[lo[i], lo[(i + 1) % n], up[(i + 1) % n], up[i]] for i in range(n)]


def brick(wide, tall, deep, at=(0, 0, 0)):
    x, y, z = at; a, b = wide / 2, deep / 2
    return prism([(x - a, z - b), (x + a, z - b), (x + a, z + b), (x - a, z + b)], y - tall / 2, y + tall / 2)


def cut(block, way, far):
    """Keeps what lies behind the plane that looks along way at the distance far from the origin, and closes the cut."""
    out, rim = [], []
    for f in block:
        kept, off = [], [dot(way, p) - far for p in f]
        for i, p in enumerate(f):
            j = (i + 1) % len(f); a, b = off[i], off[j]
            if a <= 0: kept.append(p)
            if (a < -1e-9 and b > 1e-9) or (a > 1e-9 and b < -1e-9): q = add(p, mul(sub(f[j], p), a / (a - b))); kept.append(q); rim.append(q)
            elif abs(a) <= 1e-9: rim.append(p)
        if len(kept) > 2: out.append(kept)
    if len(rim) < 3: return out
    c = mul((sum(p[0] for p in rim), sum(p[1] for p in rim), sum(p[2] for p in rim)), 1 / len(rim))
    u = unit(cross(way, (0, 1, 0) if abs(way[1]) < .9 else (1, 0, 0))); v = cross(way, u); face = []
    for p in sorted(rim, key=lambda p: math.atan2(dot(sub(p, c), v), dot(sub(p, c), u))):
        if not face or size(sub(p, face[-1])) > 1e-4: face.append(p)
    if len(face) > 2 and size(sub(face[0], face[-1])) < 1e-4: face.pop()
    return out + [face] if len(face) > 2 else out


def chip(block, r, many, deep, up=.35):
    """Breaks off corners and edges, as frost, waves and feet do: mostly from above (up). r is a random.Random; deep, in metres, is the most that one cut takes."""
    for _ in range(many):
        every = [p for f in block for p in f]
        if len(every) < 8: break
        c = mul((sum(p[0] for p in every), sum(p[1] for p in every), sum(p[2] for p in every)), 1 / len(every)); top = max(p[1] for p in every); tall = top - min(p[1] for p in every)
        corner = r.choice([p for p in every if p[1] > top - tall * .6]); way = unit(add(unit(sub(corner, c)), (r.uniform(-.55, .55), r.uniform(-.3, .3) + up, r.uniform(-.55, .55))))
        block = cut(block, way, max(dot(way, p) for p in every) - deep * r.uniform(.25, 1.))
    return block


def _planes(block):
    out = []
    for f in block:
        n = (0., 0., 0.)
        for a, b in zip(f[1:], f[2:]): n = add(n, cross(sub(a, f[0]), sub(b, f[0])))
        if size(n) > 1e-9: n = unit(n); out.append((n, max(dot(n, p) for p in f)))
    return out


def unseen(blocks, floor=None, slack=.004):
    """
    Takes out every face that lies whole inside a neighbour, or under `floor`, where nobody looks. Returns the blocks and how many faces went. In a heap it is
    often half of them, and what stays looks the same. Of two faces that lie in one another and look the same way, one stays. A face that two neighbours hide between them stays when a point of it is in neither.
    """
    low = [tuple(min(p[i] for f in b for p in f) - slack for i in range(3)) for b in blocks]; high = [tuple(max(p[i] for f in b for p in f) + slack for i in range(3)) for b in blocks]
    cell = max((max(sub(h, l)) for l, h in zip(low, high)), default=1.) or 1.; near = defaultdict(list); planes, out, gone = [_planes(b) for b in blocks], [], 0
    span = lambda l, h: [(x, y, z) for x in range(int(l[0] // cell), int(h[0] // cell) + 1) for y in range(int(l[1] // cell), int(h[1] // cell) + 1) for z in range(int(l[2] // cell), int(h[2] // cell) + 1)]
    for i, (l, h) in enumerate(zip(low, high)):
        for k in span(l, h): near[k].append(i)
    for i, b in enumerate(blocks):
        by = [j for j in {j for k in span(low[i], high[i]) for j in near[k]} if j != i and all(low[j][k] < high[i][k] and high[j][k] > low[i][k] for k in range(3))]; keep = []
        for f in b:
            c = mul((sum(p[0] for p in f), sum(p[1] for p in f), sum(p[2] for p in f)), 1 / len(f)); rim = [q for a, e in zip(f, f[1:] + f[:1]) for q in (a, mul(add(a, e), .5))]
            way = (_planes([f]) or [((0, 0, 0), 0)])[0][0]; able = [j for j in by if j < i or not any(dot(way, n) > .999 and abs(dot(n, c) - d) <= slack for n, d in planes[j])]
            points = [c] + [add(c, mul(sub(p, c), k)) for k in (.97, .55) for p in rim]
            hidden = all((floor is not None and p[1] < floor) or any(all(dot(n, p) <= d + slack for n, d in planes[j]) for j in able) for p in points)
            gone += hidden
            if not hidden: keep.append(f)
        out.append(keep)
    return out, gone


def solid(name, blocks, crease=24, tone=CLAY):
    """One piece out of the blocks. Every face keeps its hard edge: nothing is smoothed over a break."""
    v, t = [], []
    for b in blocks:
        ids = {}
        for f in b:
            row = []
            for p in f:
                k = tuple(round(x * 1000) for x in p)
                if k not in ids: ids[k] = len(v); v.append(tuple(p))
                if not row or row[-1] != ids[k]: row.append(ids[k])
            if len(row) > 2 and row[0] == row[-1]: row.pop()
            t += [(row[0], row[i], row[i + 1]) for i in range(1, len(row) - 1)]
    return Part(name, v, t, tone).set(crease=crease)
