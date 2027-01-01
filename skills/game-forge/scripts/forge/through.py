"""
Does a body go through itself? Every clip of a finished file, moment by moment, against the real triangles:
  hands and forearms   in trunk, legs or head
  feet                 in the other leg
  what is held         in whoever holds it (not in the hand that does)
  cloth                that hangs below the waist, pierced by a leg
  what lies under      close clothes: where skin that they cover comes out through them (a thigh through linen, in a crouch). This one needs numpy
and how much flesh shoulders, elbows, seat and knees lose where they bend most. Spheres round the bones say first who may touch whom; only
those are put in place, sorted into a grid, and asked edge by edge. What was already so in the pose it was modelled in is not a fault of the
clip. Hair cut out of a picture is soft and does not count.
Nothing found on a clip that moves means something only if something was looked at: it says how much, and when a part has no faces it says
that it did NOT look.
"""
import hashlib
import json
import math
import re
from pathlib import Path

from . import look
from .mat import apply, inverse, split, times, qmul
from .rig import Rig, plain
from .shape import clamp, cross, dot, size, sub, unit

# How deep, in metres, before it is a fault; and what share of its volume a joint may lose.
# flesh: from here on it is to be looked at; collapse: from here on it is not passed. Both were set on a handful of characters: if yours shows otherwise, believe your eyes.
LIMITS = {'hand': .020, 'foot': .015, 'held': .020, 'cloth': .010, 'shows': .003, 'flesh': .35, 'collapse': .50}
WORDS = {'hand': 'hand', 'fore': 'forearm', 'arm': 'upper arm', 'leg': 'leg', 'foot': 'foot', 'trunk': 'trunk', 'head': 'head', 'cloth': 'cloth'}
BODY = ('spine', 'chest', 'neck', 'clavicle', 'shoulder', 'pelvis', 'hip', 'breast', 'root', 'jaw', 'eye', 'ear', 'twist', 'roll', 'finger', 'thumb', 'index', 'middle', 'ring', 'pinky', 'little', 'toe', 'ball', 'half', 'metacarpal', 'palm', 'heel')
SKIRTS = ('skirt', 'coat', 'cape', 'cloak', 'robe', 'tabard', 'apron', 'dress', 'kilt', 'gown', 'tunic', 'cassock')
CELL = .04


def called(g):
    k, _, s = g.partition('_')
    return g if g.startswith('limb ') else {'l': 'left ', 'r': 'right '}.get(s, '') + WORDS.get(k, g.replace('_', ' '))


# --- who is who ---------------------------------------------------------------------------------------------------------------------
def regions(rig):
    """The part of the body that each bone moves, and whether it is a person. Chains of our own, and others that no body has, hang."""
    try:
        anchor = {rig.role('hips'): 'trunk', rig.role('neck'): 'trunk', rig.role('head'): 'head'}
        for s in 'lr': anchor.update({rig.role('arm', s): f'arm_{s}', rig.role('fore', s): f'fore_{s}', rig.role('hand', s): f'hand_{s}', rig.role('thigh', s): f'leg_{s}', rig.role('shin', s): f'leg_{s}', rig.role('foot', s): f'foot_{s}'})
        person = True
    except KeyError: anchor, person = {}, False
    out = {}
    if person:
        # A bone of ours that sits alone exactly on a joint of the body is no strip of cloth: it carries the flesh of that joint.
        places = [rig.bind[j][12:15] for j in anchor]; carries = {i for i in rig.hanging if not rig.children(i) and any(size(sub(rig.bind[i][12:15], p)) < .004 for p in places)}
        for i, name in enumerate(rig.names):
            j, hangs = i, False
            while j >= 0 and j not in anchor:
                hangs |= j not in carries and (j in rig.hanging or bool(re.search(r'_\d\d$', rig.names[j])) and not any(k in plain(rig.names[j]) for k in BODY))
                j = rig.parent[j]
            out[i] = 'hung' if hangs else anchor.get(j, 'trunk')
        return out, True
    # No person: a limb is what goes on without dividing, from where several are born to its tip. Its first long bone belongs to the joint.
    deep = lambda i: 1 + max((deep(c) for c in rig.children(i)), default=0)
    below = lambda i: [i] + [x for c in rig.children(i) for x in below(c)]
    parts = lambda i: sum(deep(c) >= 3 for c in rig.children(i))
    for i in range(len(rig.names)): out[i] = 'trunk'
    for i, p in enumerate(rig.parent):
        if i in rig.hanging: out[i] = 'hung'; continue
        mine = below(i)
        if p < 0 or parts(p) < 2 or deep(i) < 3 or any(parts(x) >= 2 for x in mine): continue
        if any('head' in plain(rig.names[x]) for x in mine): out.update({x: 'head' for x in mine}); continue
        line = [i]
        while rig.children(line[-1]): line.append(max(rig.children(line[-1]), key=deep))
        at = [rig.bind[x][12:15] for x in line]; long_ = [size(sub(b, a)) for a, b in zip(at, at[1:])]; first = next((k for k, L in enumerate(long_) if L > .15 * sum(long_)), 0)
        name = f'limb {rig.names[line[-1]]}'; out.update({x: name for x in mine}); out.update({x: 'root' for x in line[:first + 1]})
    return out, False


class Body:
    """The triangles of a finished file sorted by the part of the body and by the bone that moves them."""
    def __init__(self, path):
        self.rig = rig = Rig(path)
        self.skins = [s for s in look.load(path) if s.skin and not s.hull and not s.cut]
        if not self.skins: raise SystemExit(f'{path} has bones and no body: there is nothing that could go through anything')
        where, self.person = regions(rig); joint = [where[j] for j in rig.joints]
        waist = rig.bind[rig.role('hips')][13] + .02 if self.person else -1e9
        self.v, self.w, self.t, self.of, spots = [], [], [], [], {}          # corners welded by place, so that a seam of the paint is no edge of the body
        self.cluster = {}                                                    # (part, bone) -> [corners, triangles]
        for k, s in enumerate(self.skins):
            ids, mine = [], []
            skirt = any(x in s.name.lower() for x in SKIRTS)
            for p, ws in zip(s.p, s.skin):
                key = (k, round(p[0], 5), round(p[1], 5), round(p[2], 5)); ws = tuple((j, w) for j, w in ws if w > .004)
                if key not in spots: spots[key] = len(self.v); self.v.append(p); self.w.append(ws)
                ids.append(spots[key]); share = {}
                for j, w in ws: share[joint[j]] = share.get(joint[j], 0.) + w
                mine.append(share)
            for a, b, c in s.t:
                if len({ids[a], ids[b], ids[c]}) < 3: continue
                total = {}
                for x in (a, b, c):
                    for g, w in mine[x].items(): total[g] = total.get(g, 0.) + w
                part = max(total, key=total.get)
                if (part == 'hung' or skirt and part[:3] in ('tru', 'leg')) and self.person: part = 'cloth' if sum(s.p[x][1] for x in (a, b, c)) / 3 < waist else 'trunk' if part != 'hung' else 'hung'
                n = len(self.t); self.t.append((ids[a], ids[b], ids[c])); self.of.append(k)
                bone = max(self.w[ids[a]], key=lambda x: x[1])[0] if self.w[ids[a]] else 0
                row = self.cluster.setdefault((part, bone), [set(), []]); row[0].update(self.t[n]); row[1].append(n)
        # Of a cloth with a lining only the outer face counts: a knee between the two is seen by nobody.
        rows = [r for (part, _), r in self.cluster.items() if part == 'cloth']
        if rows:
            hip = rig.bind[rig.role('hips')]
            def outer(n):
                a, b, c = (self.v[i] for i in self.t[n]); f = cross(sub(b, a), sub(c, a)); return f[0] * ((a[0] + b[0] + c[0]) / 3 - hip[12]) + f[2] * ((a[2] + b[2] + c[2]) / 3 - hip[14]) > 0
            out = [[n for n in r[1] if outer(n)] for r in rows]
            if sum(map(len, out)) > .3 * sum(len(r[1]) for r in rows):           # else its faces look inwards, all of them: a single sheet turned round
                for r, ts in zip(rows, out): r[1][:] = ts
                self.cluster = {k: r for k, r in self.cluster.items() if r[1]}
        self.parts = {}
        for (part, bone), (corners, tris) in self.cluster.items():
            at = [self.v[i] for i in corners]; c = tuple((min(p[a] for p in at) + max(p[a] for p in at)) / 2 for a in range(3))
            self.parts.setdefault(part, []).append((bone, c, max(size(sub(p, c)) for p in at), tris))
        self.tris = {g: [t for *_, ts in rows for t in ts] for g, rows in self.parts.items()}
        self.beside = {}

    def faces(self, part): return len(self.tris.get(part, ()))


class Moment:
    """Where everything is at one second. Corners are put in place only when somebody asks for them."""
    def __init__(self, body, w, held=()):
        self.body, self.w, self.pal, self.at = body, w, body.rig.palette(w=w), {}
        self.held, self.axis = held, (w[0][12], w[0][14])
        if body.person: h = w[body.rig.role('hips')]; self.axis = (h[12], h[14])

    def p(self, i):
        got = self.at.get(i)
        if got is None:
            x, y, z = self.body.v[i]; a = b = c = 0.
            for j, k in self.body.w[i]:
                m = self.pal[j]; a += k * (m[0] * x + m[4] * y + m[8] * z + m[12]); b += k * (m[1] * x + m[5] * y + m[9] * z + m[13]); c += k * (m[2] * x + m[6] * y + m[10] * z + m[14])
            got = self.at[i] = (a, b, c)
        return got

    def near(self, A, B, pad=.03):
        """The triangles of the parts A and those of the parts B whose bones come near each other."""
        ball = lambda gs: [(apply(self.pal[j], c), r * 1.08 + pad / 2, ts) for g in gs for j, c, r, ts in self.body.parts.get(g, ())]
        a, b = ball(A), ball(B); on, off = set(), set()
        for x, (p, r, _) in enumerate(a):
            for y, (q, s, _) in enumerate(b):
                if (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 < (r + s) ** 2: on.add(x); off.add(y)
        return [t for x in on for t in a[x][2]], [t for y in off for t in b[y][2]]


class Thing:
    """A weapon, a shield, a lantern: stiff, in the hand."""
    def __init__(self, file, spec, rig):
        from .judge import held
        self.file, self.name = file, Path(file).stem; self.spec, self.hand, self.hold = spec, rig.find(spec['hand']), held(rig, spec)
        self.v, self.t, spots = [], [], {}
        for s in look.load(file):
            if s.cut or s.hull: continue
            ids = []
            for p in s.p:
                key = tuple(round(x, 5) for x in p)
                if key not in spots: spots[key] = len(self.v); self.v.append(p)
                ids.append(spots[key])
            self.t += [(ids[a], ids[b], ids[c]) for a, b, c in s.t if len({ids[a], ids[b], ids[c]}) == 3]


# --- who is in whom -----------------------------------------------------------------------------------------------------------------
def _grid(tris, P):
    """Cell -> triangles that pass through it."""
    g = {}
    for n, (a, b, c) in tris.items():
        p, q, r = P(a), P(b), P(c)
        for i in range(math.floor(min(p[0], q[0], r[0]) / CELL), math.floor(max(p[0], q[0], r[0]) / CELL) + 1):
            for j in range(math.floor(min(p[1], q[1], r[1]) / CELL), math.floor(max(p[1], q[1], r[1]) / CELL) + 1):
                for k in range(math.floor(min(p[2], q[2], r[2]) / CELL), math.floor(max(p[2], q[2], r[2]) / CELL) + 1): g.setdefault((i, j, k), []).append(n)
    return g


def _pierce(o, e, a, b, c):
    """Where the edge o-e goes through the triangle, or None."""
    dx, dy, dz = e[0] - o[0], e[1] - o[1], e[2] - o[2]
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]; vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    hx, hy, hz = dy * vz - dz * vy, dz * vx - dx * vz, dx * vy - dy * vx
    det = ux * hx + uy * hy + uz * hz
    if -1e-14 < det < 1e-14: return None
    k = 1 / det; sx, sy, sz = o[0] - a[0], o[1] - a[1], o[2] - a[2]
    u = (sx * hx + sy * hy + sz * hz) * k
    if u < 0 or u > 1: return None
    qx, qy, qz = sy * uz - sz * uy, sz * ux - sx * uz, sx * uy - sy * ux
    v = (dx * qx + dy * qy + dz * qz) * k
    if v < 0 or u + v > 1: return None
    t = (vx * qx + vy * qy + vz * qz) * k
    return (o[0] + dx * t, o[1] + dy * t, o[2] + dz * t) if 0 <= t <= 1 else None


def _to(p, a, b, c):
    """From the nearest place of a triangle to p."""
    ab, ac, ap = sub(b, a), sub(c, a), sub(p, a)
    d1, d2 = dot(ab, ap), dot(ac, ap)
    if d1 <= 0 and d2 <= 0: return ap
    bp = sub(p, b); d3, d4 = dot(ab, bp), dot(ac, bp)
    if d3 >= 0 and d4 <= d3: return bp
    cp = sub(p, c); d5, d6 = dot(ab, cp), dot(ac, cp)
    if d6 >= 0 and d5 <= d6: return cp
    on = lambda q, d, t: sub(q, tuple(x * t for x in d))
    if d1 * d4 - d3 * d2 <= 0 and d1 >= 0 and d3 <= 0: return on(ap, ab, d1 / max(1e-15, d1 - d3))
    if d5 * d2 - d1 * d6 <= 0 and d2 >= 0 and d6 <= 0: return on(ap, ac, d2 / max(1e-15, d2 - d6))
    if d3 * d6 - d5 * d4 <= 0 and d4 - d3 >= 0 and d5 - d6 >= 0: return on(bp, sub(c, b), (d4 - d3) / max(1e-15, d4 - d3 + d5 - d6))
    n = cross(ab, ac); L = dot(n, n)
    return tuple(x * dot(ap, n) / L for x in n) if L > 1e-18 else ap


def _inside(p, tris, P):
    """How many times the skin goes round a place: near 1 inside, near 0 outside, even if the skin is open somewhere."""
    total, px, py, pz = 0., *p
    turn, root, at = math.atan2, math.sqrt, {}
    for t in tris:
        for i in t:
            if i not in at: x, y, z = P(i); x -= px; y -= py; z -= pz; at[i] = (x, y, z, root(x * x + y * y + z * z))
        ax, ay, az, a = at[t[0]]; bx, by, bz, b = at[t[1]]; cx, cy, cz, c = at[t[2]]
        total += turn(ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx), a * b * c + (ax * bx + ay * by + az * bz) * c + (bx * cx + by * cy + bz * cz) * a + (cx * ax + cy * ay + cz * az) * b)
    return abs(total) / (2 * math.pi)


def _pieces(links, corners, cut=()):
    """The corners in groups that hang together when the cut edges are taken away."""
    left, out = set(corners), []
    while left:
        todo = [left.pop()]; group = list(todo)
        while todo:
            i = todo.pop()
            for j in links.get(i, ()):
                if j in left and ((i, j) if i < j else (j, i)) not in cut: left.discard(j); todo.append(j); group.append(j)
        out.append(group)
    return out


def _links(tris):
    out = {}
    for t in tris:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): out.setdefault(a, set()).add(b); out.setdefault(b, set()).add(a)
    return out


def _meet(A, PA, allA, linksA, B, PB, allB, sheet, known=frozenset(), surface=None, whole=None):
    """
    A, B: {number: triangle} of what is near; PA, PB: where a corner is; allA, allB: all the triangles of both parts. sheet: B is thin cloth round the
    upright line at (x, z), and what has gone through it is out on the other side; otherwise B is a body, and what is in it is in its flesh.
    Gives (corners of A that are where they should not be, how deep, a place, edges asked).
    """
    if not A or not B: return None
    box = lambda T, P: [(min(x), max(x)) for x in zip(*(P(i) for i in {i for t in T.values() for i in t}))]
    a, b = box(A, PA), box(B, PB); both = [(max(x[0], y[0]) - .01, min(x[1], y[1]) + .01) for x, y in zip(a, b)]
    if any(lo > hi for lo, hi in both): return None
    (x0, x1), (y0, y1), (z0, z1) = both
    def hit(t, P):
        a, b, c = P(t[0]), P(t[1]), P(t[2])
        return not (a[0] < x0 and b[0] < x0 and c[0] < x0 or a[0] > x1 and b[0] > x1 and c[0] > x1 or a[1] < y0 and b[1] < y0 and c[1] < y0 or a[1] > y1 and b[1] > y1 and c[1] > y1 or a[2] < z0 and b[2] < z0 and c[2] < z0 or a[2] > z1 and b[2] > z1 and c[2] > z1)
    A, B = {n: t for n, t in A.items() if hit(t, PA)}, {n: t for n, t in B.items() if hit(t, PB)}
    if not A or not B: return None
    cut, places, touched, asked = set(), [], set(), 0
    edges = lambda T: {(i, j) if i < j else (j, i) for t in T.values() for i, j in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}
    gb, ga = _grid(B, PB), _grid(A, PA); loose, through = [], []
    for mine, P, grid, T, Q, own in ((edges(A), PA, gb, B, PB, True), (edges(B), PB, ga, A, PA, False)):
        for i, j in mine:
            p, q = P(i), P(j); asked += 1; seen = set()
            for x in range(math.floor(min(p[0], q[0]) / CELL), math.floor(max(p[0], q[0]) / CELL) + 1):
                for y in range(math.floor(min(p[1], q[1]) / CELL), math.floor(max(p[1], q[1]) / CELL) + 1):
                    for z in range(math.floor(min(p[2], q[2]) / CELL), math.floor(max(p[2], q[2]) / CELL) + 1):
                        for n in grid.get((x, y, z), ()):
                            if n in seen: continue
                            seen.add(n); t = T[n]; c = _pierce(p, q, Q(t[0]), Q(t[1]), Q(t[2]))
                            if c is None: continue
                            places.append(c)
                            f = cross(sub(Q(t[1]), Q(t[0])), sub(Q(t[2]), Q(t[0]))); f = unit(f) if size(f) > 1e-14 else (0., 0., 0.)
                            if own: cut.add((i, j)); touched.add(surface[n] if surface else 0); through.append((c, f, (i, j)))
                            loose.append((min(abs(dot(sub(p, c), f)), abs(dot(sub(q, c), f))), c, {i, j} if own else ()))
    mid = [(lo + hi) / 2 for lo, hi in both]

    def within(g, far, box_, pad):
        """The corners of a piece that are in the body. The one farthest from the cut tells for all, unless the piece came in where the part is open (a leg at the hip): then each is asked."""
        inside = lambda i, bx, by: all(lo - by <= x <= hi + by for x, (lo, hi) in zip(PA(i), bx)) and _inside(PA(i), allB, PB) > .5
        if inside(far, box_, pad): return set(g)
        here = [i for i in g if all(lo <= x <= hi for x, (lo, hi) in zip(PA(i), both))]
        if not here or not any(inside(i, both, 0.) for i in (min(here, key=lambda i: size(sub(PA(i), mid))), *here[::max(1, len(here) // 9)])): return set()      # some, spread over it: one alone may be the one that is out
        return {i for i in here[::max(1, len(here) // 60)] if inside(i, both, 0.)}
    wrong = set()
    for group in whole if whole is not None else _pieces(linksA, linksA):
        some = set(group); mine = {e for e in cut if e[0] in some}
        if not mine:
            if sheet: continue
            # Not one edge of it crosses anything: it is wholly out, or wholly in.
            wrong |= within(group, group[0], both, 0.)
            continue
        parts = _pieces(linksA, group, mine)
        if sheet:
            # Out is where the cloth's own face looks, asked at the very edges that go through it.
            for g in parts:
                g = set(g)
                if sum(dot(unit(sub(PA(i), c)), f) for c, f, e in through for i in e if i in g and PA(i) != c) > 0: wrong |= g
        else:
            for g in parts:
                wrong |= within(g, max(g, key=lambda i: min(size(sub(PA(i), c)) for c in places[:40])), b, .02)
    wrong -= known
    deep, place = 0., None
    near = {n: t for n, t in B.items() if not surface or not touched or surface[n] in touched}
    grid = _grid(near, PB) if wrong else {}
    todo = list(wrong); todo = todo[::max(1, len(todo) // 60)]
    for i in todo:
        p = PA(i); c = tuple(math.floor(x / CELL) for x in p); best, seen = 9., set()
        for r in range(6):
            if best < (r - 1) * CELL: break
            for x in range(-r, r + 1):
                for y in range(-r, r + 1):
                    for z in range(-r, r + 1) if r in (abs(x), abs(y)) else (-r, r) if r else (0,):
                        for n in grid.get((c[0] + x, c[1] + y, c[2] + z), ()):
                            if n in seen: continue
                            seen.add(n); v = _to(p, *(PB(k) for k in near[n])); d = size(v)
                            if d < best: best, who, off = d, near[n], v
        if best == 9. or best <= deep: continue
        if sheet:                                                # on the side where the cloth looks, or it is still under it
            a_, b_, c_ = (PB(k) for k in who); q = sub(p, off)
            if dot(off, cross(sub(b_, a_), sub(c_, a_))) <= 0 or math.hypot(p[0] - sheet[0], p[2] - sheet[1]) <= math.hypot(q[0] - sheet[0], q[2] - sheet[1]): continue
            if off[1] < -.35 * best: continue                    # what hangs below the hem is not through it
        deep, place = best, p
    for d, c, own in loose:                                      # grazes that cut nothing off
        if d > deep and not (own and own & known): deep, place = d, c
    return wrong, deep, place, asked


class Under:
    """What lies under close clothes: points of one piece that another one covers, each bound to the triangle over it. Where they come out through it, one sees them, however small it is: no part of the body enters another there."""
    def __init__(self, body, deep=.04):
        import numpy as np
        from . import rays
        self.np, self.rays, self.rows = np, rays, []; v = self.v = np.array(body.v, float); T = np.array(body.t); own = np.array(body.of); a = v[T]; n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)
        most = max(map(len, body.w), default=1) or 1; self.j, self.k = np.zeros((len(v), most), int), np.zeros((len(v), most))
        for i, r in enumerate(body.w):
            for c, (j, x) in enumerate(r): self.j[i, c], self.k[i, c] = j, x
        self.k /= np.maximum(self.k.sum(1, keepdims=True), 1e-9); names = [s.name for s in body.skins]
        for under in range(len(names)):
            mine = T[own == under]
            if not len(mine): continue
            p = v[mine].mean(1); way = n[own == under]                            # the middle of each face: what is seen is faces
            for over in range(len(names)):
                t = T[own == over]
                if over == under or not len(t): continue
                low, high = v[t].min((0, 1)) - deep, v[t].max((0, 1)) + deep; m = np.flatnonzero(((p > low) & (p < high)).all(1))
                if not len(m): continue
                q, w, l = rays.alike(v, t, n[own == over], p[m], way[m], deep, .5); ok = w >= 0; out = np.zeros(len(m)); out[ok] = ((p[m] - q)[ok] * n[own == over][w[ok]]).sum(1); ok &= (out < 0) & (out < -.7 * l)          # straight under it, and not beside its hem
                if ok.sum() >= 12: self.rows.append((names[under], names[over], mine[m[ok]], t[w[ok]], rays.shares(v, t[w[ok]], q[ok])))

    def ask(self, pal):
        """[(what, in what, how far out at most, how many faces, where)] in one moment."""
        np = self.np; P = np.array(pal, float).reshape(-1, 4, 4); M = np.einsum('vk,vkij->vij', self.k, P[self.j]); v = np.einsum('vi,vij->vj', np.c_[self.v, np.ones(len(self.v))], M)[:, :3]; out = []
        for what, where, mine, t, s in self.rows: p = v[mine].mean(1); a = v[t]; n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15); d = ((p - (a * s[..., None]).sum(1)) * n).sum(1); k = d > LIMITS['shows']; far = np.sort(d)[-3]; out.append((what, where, float(far), int(k.sum()), tuple(p[d.argmax()].tolist())))          # the third, for one alone is a corner of the net
        return out


# --- the whole clip -----------------------------------------------------------------------------------------------------------------
def pairs(body, things=()):
    """(what, its parts, in whom, its parts, which limit)"""
    out, all_ = [], set(body.parts)
    if body.person:
        for s, o in ('lr', 'rl'):
            for where, parts in (('trunk', ('trunk',)), ('head', ('head',)), (f'leg_{s}', (f'leg_{s}', f'foot_{s}')), (f'leg_{o}', (f'leg_{o}', f'foot_{o}'))): out.append((f'hand_{s}', (f'hand_{s}', f'fore_{s}'), where, parts, 'hand'))
            out.append((f'leg_{s}', (f'leg_{s}', f'foot_{s}'), 'cloth', ('cloth',), 'cloth'))
        out.append(('foot_l', ('foot_l',), 'foot_r', ('foot_r', 'leg_r'), 'foot')); out.append(('foot_r', ('foot_r',), 'leg_l', ('leg_l',), 'foot'))
    else:
        limbs = sorted(g for g in all_ if g.startswith('limb '))
        for i, g in enumerate(limbs):
            out.append((g, (g,), 'trunk', ('trunk',), 'hand')); out += [(g, (g,), h, (h,), 'foot') for h in limbs[i + 1:]]
    return out


def clip(body, name, things=(), fps=12, limits=None):
    """Follows one clip. Gives {'clip', 'moments', 'asked', 'faults': [{what, in, at, deep, from, to, place}], 'blind': [...], 'flesh': [...]}"""
    limits = {**LIMITS, **(limits or {})}; rig = body.rig
    if name not in rig.clips: raise SystemExit(f'there is no clip {name!r}: ' + ', '.join(rig.clips))
    end = rig.length(name); n = max(10, min(36, round(end * fps))); stamp = [end * k / n for k in range(n + 1)]; step = end / n
    todo = pairs(body, things); tri = {g: {t: body.t[t] for t in ts} for g, ts in body.tris.items()}
    some = lambda parts: {t: c for g in parts for t, c in tri.get(g, {}).items()}
    links = {}
    def linked(parts):
        if parts not in links: l = _links(some(parts).values()); links[parts] = (l, _pieces(l, l))
        return links[parts]
    rest = Moment(body, rig.bind); known = {}
    def ask(m, pair, known_):
        what, A, where, B, kind = pair; on, off = m.near(A, B)
        if not on or not off: return None
        return _meet({t: body.t[t] for t in on}, m.p, None, linked(A)[0], {t: body.t[t] for t in off}, m.p, [body.t[t] for g in B for t in body.tris.get(g, ())], kind == 'cloth' and m.axis, known_, body.of, linked(A)[1])
    rows, asked, blind, touching = {}, 0, [], 0
    for pair in todo:
        what, A, where, B, kind = pair
        if not any(body.faces(g) for g in A) or not any(body.faces(g) for g in B):
            if kind != 'cloth': blind.append(f'{called(what)} in {called(where)}')
            continue
        got = ask(rest, pair, frozenset()); known[pair[0], pair[2]] = frozenset(got[0]) if got else frozenset()
    moved = 0.; first = None; angles = {}
    joints = _joints(body); under = _under(body)
    held_by = []
    for x in things:
        own = f"hand_{'l' if rig.bind[x.hand][12] > 0 else 'r'}"; other = x.spec.get('other'); skip = {own, own.replace('hand', 'fore')}
        if other: o = f"hand_{'l' if rig.bind[rig.find(other)][12] > 0 else 'r'}"; skip |= {o, o.replace('hand', 'fore')}
        held_by.append((x, [g for g in body.parts if g not in skip and g not in ('hung', 'cloth')], _links(x.t), dict(enumerate(x.t))))
    for k, t in enumerate(stamp):
        w = rig.world(name, t); m = Moment(body, w)
        now = [q[12:15] for q in w]; first = first or now; moved = max(moved, max(size(sub(a, b)) for a, b in zip(now, first)))
        for pair in todo:
            if (pair[0], pair[2]) not in known: continue
            got = ask(m, pair, known[pair[0], pair[2]])
            if got:
                asked += got[3]
                if got[1] > limits[pair[4]]: rows.setdefault((pair[0], pair[2]), []).append((k, t, got[1], got[2]))
        for what, where, far, many, place in under.ask(m.pal) if under else ():
            if far > limits['shows']: rows.setdefault((what, where), []).append((k, t, far, place, many))
        for x, parts, lk, tx in held_by:
            hold = times(w[x.hand], x.hold); at = {}
            def P(i, at=at, hold=hold, x=x):
                if i not in at: at[i] = apply(hold, x.v[i])
                return at[i]
            a = [P(i) for i in range(len(x.v))]; lo, hi = [min(p[c] for p in a) - .02 for c in range(3)], [max(p[c] for p in a) + .02 for c in range(3)]
            for g in parts:
                near = []
                for j, c, r, ts in body.parts[g]:
                    q = apply(m.pal[j], c)
                    if all(lo[c_] - r * 1.1 <= q[c_] <= hi[c_] + r * 1.1 for c_ in range(3)): near += ts
                if not near: continue
                got = _meet(tx, P, None, lk, {t_: body.t[t_] for t_ in near}, m.p, [body.t[t_] for t_ in body.tris[g]], False, frozenset(), body.of)
                if got:
                    asked += got[3]
                    if got[1] > limits['held']: rows.setdefault((x.name, g), []).append((k, t, got[1], got[2]))
        for key, j, p in joints:
            a = _bent(rig, w, j, p)
            if a > angles.get(key, (-1, 0))[0]: angles[key] = (a, t)
    faults = []
    for (what, where), hits in rows.items():
        group = [hits[0]]
        for h in hits[1:] + [None]:
            if h and h[0] - group[-1][0] <= 2: group.append(h); continue
            worst = max(group, key=lambda x: x[2])
            faults.append({'clip': name, 'what': what, 'in': where, 'at': round(worst[1], 2), 'deep': round(worst[2], 4), 'from': round(max(0., group[0][1] - step / 2), 2), 'to': round(min(end, group[-1][1] + step / 2), 2), 'place': [round(c, 3) for c in worst[3]], **({'shows': worst[4]} if len(worst) > 4 else {})})
            group = [h]
    faults.sort(key=lambda f: -f['deep'])
    return {'clip': name, 'seconds': round(end, 2), 'moments': len(stamp), 'asked': asked, 'moved': round(moved, 3), 'faults': faults, 'blind': blind, 'under': len(under.rows) if under else None, 'flesh': _flesh(body, name, joints, angles)}


def _under(body):
    """Asked once for a file. None without numpy, or when nothing lies under anything."""
    if not hasattr(body, 'under'):
        try: body.under = Under(body)
        except ImportError: body.under = None
    return body.under


# --- the flesh ----------------------------------------------------------------------------------------------------------------------
def _joints(body):
    if not body.person: return []
    r = body.rig; out = []
    for s, side in (('l', 'left'), ('r', 'right')):
        for word, role in (('shoulder', 'arm'), ('elbow', 'fore'), ('seat', 'thigh'), ('knee', 'shin')): j = r.role(role, s); out.append((f'{side} {word}', j, r.parent[j]))
    return out


def _bent(rig, w, j, p):
    """Degrees between a bone and the one before it, beside the pose it was modelled in."""
    turn = lambda a, b: (lambda q, o: qmul((-q[0], -q[1], -q[2], q[3]), o))(split(a)[1], split(b)[1])
    a, b = turn(rig.bind[p], rig.bind[j]), turn(w[p], w[j])
    return math.degrees(2 * math.acos(clamp(abs(sum(x * y for x, y in zip(a, b))), 0., 1.)))


def _flesh(body, name, joints, angles):
    """[(joint, second, degrees, share of its volume that is left)]: the skin round each joint, closed where it was cut, before and when it bends most."""
    rig, out = body.rig, []
    if not joints: return out
    number = {j: n for n, j in enumerate(rig.joints)}
    for key, j, p in joints:
        deg, t = angles[key]; c = rig.bind[j][12:15]
        kid = max((size(sub(rig.bind[k][12:15], c)) for k in rig.children(j)), default=.2); R = clamp(.42 * kid, .05, .16)
        below = {number[i] for i in rig.joints if j in rig._line(i)}
        pieces = {}
        for part, ts in body.tris.items():
            if part in ('hung', 'cloth'): continue
            for n in ts:
                if all(size(sub(body.v[i], c)) < R for i in body.t[n]): pieces.setdefault(body.of[n], []).append(body.t[n])
        m = Moment(body, rig.world(name, t)); best = None
        for k, T in pieces.items():
            corners = {i for t_ in T for i in t_}
            if not any(.15 < sum(w for b, w in body.w[i] if b in below) < .85 for i in corners): continue        # it does not bend there
            caps = _close(T); before, after = _volume(T, caps, lambda i: body.v[i]), _volume(T, caps, m.p)
            if before > 1e-6 and (best is None or before > best[0]): best = (before, after / before)
        if best: out.append({'joint': key, 'at': round(t, 2), 'degrees': round(deg), 'left': round(best[1], 2)})
    return out


def _close(T):
    """The rims of an open piece of skin: groups of edges that are to be joined to their middle."""
    edges = {}
    for t in T:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            if (b, a) in edges: del edges[b, a]
            else: edges[a, b] = True
    links = {}
    for a, b in edges: links.setdefault(a, set()).add(b); links.setdefault(b, set()).add(a)
    group = {i: n for n, g in enumerate(_pieces(links, links)) for i in g}; out = {}
    for a, b in edges: out.setdefault(group[a], []).append((a, b))
    return list(out.values())


def _volume(T, caps, P):
    total = sum(dot(P(a), cross(P(b), P(c))) for a, b, c in T)
    for rim in caps:
        mid = tuple(sum(P(a)[k] for a, _ in rim) / len(rim) for k in range(3)); total += sum(dot(P(b), cross(P(a), mid)) for a, b in rim)
    return abs(total) / 6


# --- told and kept ------------------------------------------------------------------------------------------------------------------
def excused(f, meant):
    """The reason why this one is meant, if somebody gave one."""
    for m in meant:
        if m.get('why') and plain(m.get('what', '')) in plain(f['what']) and plain(m.get('in', '')) in plain(f['in']) and m.get('clip') in (None, '', f['clip']): return m['why']
    return None


def told(r, meant=(), limits=None):
    """Lines to read, and whether all is well."""
    limits = {**LIMITS, **(limits or {})}; fine = True
    lines = [f"{r['clip']}: {r['seconds']:.2f} s, {r['moments']} moments, {r['asked']:,} edges asked"]
    if r['moved'] < .005: lines.append('  --   nothing moves in this clip'); return lines, True
    if r['blind']:
        fine = False; lines.append('  LOOK not looked at, for the file has no faces that belong to one of both: ' + ', '.join(r['blind']) + '. This is not an "ok"')
    for f in r['faults']:
        why = excused(f, meant); fine &= bool(why)
        if 'shows' in f: lines.append(f"  {'--  ' if why else 'LOOK'} {f['what']} comes {f['deep'] * 1000:.0f} mm out through {f['in']} at {f['at']:.2f} s, {f['shows']} faces of it, from {f['from']:.2f} to {f['to']:.2f} s: " + (f'meant, {why}' if why else 'take away what that piece always covers, or give both the same shares of the bones (wear.follow)')); continue
        lines.append(f"  {'--  ' if why else 'LOOK'} the {called(f['what'])} is {f['deep'] * 100:.1f} cm in the {called(f['in'])} at {f['at']:.2f} s, from {f['from']:.2f} to {f['to']:.2f} s ({f['to'] - f['from']:.2f} s)" + (f': meant, {why}' if why else ''))
    if not r['faults'] and not r['blind']: lines.append('  ok   nothing goes through the body' + ('' if r['asked'] else ': no part came near enough to another for one edge to be asked'))
    if r.get('under', 0) is None: lines.append('  --   whether skin comes out through the clothes over it was not looked at: that needs numpy')
    for f in r['flesh']:
        lost = 1 - f['left']; why = excused({'clip': r['clip'], 'what': f['joint'], 'in': 'flesh'}, meant)
        if lost > limits['flesh']: fine &= bool(why) or lost <= limits['collapse']; lines.append(f"  {'--  ' if why else 'LOOK'} the {f['joint']} loses {lost * 100:.0f} % of its flesh, bent {f['degrees']} degrees at {f['at']:.2f} s" + (f': meant, {why}' if why else ''))
    if r['flesh']: worst = min(r['flesh'], key=lambda f: f['left']); lines.append(f"  {'ok  ' if 1 - worst['left'] <= limits['flesh'] else '--  '} flesh: the joint that loses most is the {worst['joint']}, {max(0, 1 - worst['left']) * 100:.0f} % at {worst['degrees']} degrees")
    return lines, fine


def mark(file): return hashlib.sha256(Path(file).read_bytes()).hexdigest()[:16]


def record(file): return Path(file).with_suffix('.through.json')


def keep(file, results, limits=None, held=(), meant=()):
    """Beside the file, so that the gate and page 2 know that it was asked, and of which version of it."""
    at, old = record(file), {}
    if at.exists():
        old = json.loads(at.read_text(encoding='utf-8'))
        if old.get('file') != mark(file): old = {}
    said = reasons(file); said += [m for m in meant if m not in said]                     # a reason holds for the next version of the file too
    clips = old.get('clips', {}); clips.update({r['clip']: {**r, 'held': sorted(held)} for r in results})
    at.write_text(json.dumps({'file': mark(file), 'limits': {**old.get('limits', {}), **(limits or {})}, 'meant': said, 'clips': clips}, indent=1) + '\n', encoding='utf-8')
    return at


def ask(file, clips=(), held=(), meant=(), out=None, limits=None):
    """What the command does: every clip, or those named; the answer stays beside the file, and the worst moments in a picture."""
    body, things, why = Body(file), [], []
    for h in held:
        what, _, spec = h.rpartition(':')
        if not what or not Path(what).is_file() or not Path(spec).is_file(): raise SystemExit(f'--held {h}: write FILE.glb:hold.json, both of them there')
        things.append(Thing(what, json.loads(Path(spec).read_text(encoding='utf-8')), body.rig))
    for m in meant:
        what, _, rest = m.partition(':'); where, _, reason = rest.partition(':')
        if not (what.strip() and where.strip() and reason.strip()): raise SystemExit(f'--meant {m}: write WHAT:IN:why, such as "hand l:hip:he leans on his belt". For a joint that is meant to lose flesh, IN is "flesh"')
        why.append({'what': what.strip(), 'in': where.strip(), 'why': reason.strip()})
    results = [clip(body, c, things, limits=limits) for c in clips or list(body.rig.clips)]
    if not results: raise SystemExit(f'{file} has no clips: give it the movements of the game first, in clay already')
    keep(file, results, limits, [t.name for t in things], why); why = reasons(file); lines, fine = [], True
    for r in results: l, ok = told(r, why, limits); lines += l; fine &= ok
    bad = [{**r, 'faults': [f for f in r['faults'] if not excused(f, why)]} for r in results]
    return lines, fine, picture(body, bad, out or Path(file).with_suffix('.through.png'), things)


def reasons(file):
    """What was said to be meant, kept beside the file."""
    at = record(file); return json.loads(at.read_text(encoding='utf-8')).get('meant', []) if at.exists() else []


def lacking(file, meant=(), clips=None, held=()):
    """What is still to be done before this file may be passed: clips that were not asked, and faults that nobody excused."""
    from .glb import Glb
    doc = Glb(file).doc; have = [a.get('name', '') for a in doc.get('animations', ())]
    if not doc.get('skins') or not doc.get('meshes') or not have: return []
    at = record(file); kept = json.loads(at.read_text(encoding='utf-8')) if at.exists() else {}
    meant = [*meant, *kept.get('meant', ())]
    if kept.get('file') != mark(file): return [f'{Path(file).name}: nobody asked yet whether it goes through itself' + (' (the file is newer than the answer)' if kept else '') + f': forge.py through {file}']
    out = []
    for c in clips or have:
        r = kept['clips'].get(c)
        if not r: out.append(f'{Path(file).name}, {c}: not asked whether it goes through itself: forge.py through {file} {c}'); continue
        if set(held) - set(r.get('held', ())): out.append(f'{Path(file).name}, {c}: asked without what it holds ({", ".join(sorted(set(held) - set(r.get("held", ()))))}): through --held FILE:hold.json')
        lines, fine = told({**r, 'faults': [f for f in r['faults'] if 'shows' not in f]}, meant, kept.get('limits'))          # skin through clothes is told, and holds nobody up: a shoe over an ankle does it too
        if not fine: out += [f'{Path(file).name}, {c}: {x.strip()[5:]}' for x in lines if x.startswith('  LOOK')]
    return out


def picture(body, results, out, things=(), many=4, px=430):
    """The worst moments of all, from the front and from the side, with the place marked."""
    from PIL import ImageDraw
    worst = []
    for f in sorted((f for r in results for f in r['faults']), key=lambda f: -f['deep']):
        if not any(g['what'] == f['what'] and g['in'] == f['in'] and g['clip'] == f['clip'] for g in worst): worst.append(f)
    rows = []
    for f in worst[:many]:
        w = body.rig.world(f['clip'], f['at']); s = [x.posed(body.rig.palette(w=w)) for x in look.load(body.rig.path)]
        for x in things: s += [y.moved(times(w[x.hand], x.hold)) for y in look.load(x.file)]
        ims = []
        mid = [sum(p[a] for y in s for p in y.p[::40]) / max(1, sum(len(y.p[::40]) for y in s)) for a in range(3)]
        for yaw, word in ((0., 'front') if f['place'][2] >= mid[2] - .05 else (180., 'back'), (90. if f['place'][0] >= mid[0] else -90., 'side')):
            b = look.bounds(s, yaw); m = .04 * (b[3] - b[1]); whole = (b[0] - m, b[1] - m, b[2] + m, b[3] + m); right, up, _ = look._camera(yaw, 0.); u, v = dot(f['place'], right), dot(f['place'], up)
            for frame, ring in ((whole, 20), ((u - .22, v - .22, u + .22, v + .22), 46)):
                im = look.draw(s, yaw, 0., px, frame, fine=1); k = px / (frame[3] - frame[1]); x, y = im.width / 2 + (u - (frame[0] + frame[2]) / 2) * k, px - (v - frame[1]) * k
                d = ImageDraw.Draw(im)
                for r, c in ((ring + 1, (20, 16, 18)), (ring, (255, 70, 50)), (ring - 1, (255, 70, 50))): d.ellipse((x - r, y - r, x + r, y + r), outline=c)
                ims.append(look.label(im, word if ring == 20 else f'{word}, near', 24))
        rows.append(look.label(look.row(ims), f"{f['clip']} {f['at']:.2f} s: {called(f['what'])} {f['deep'] * 100:.1f} cm in {called(f['in'])}", 28))
    if rows: look.column(rows).save(out)
    return out if rows else None
