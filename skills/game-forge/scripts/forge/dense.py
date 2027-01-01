"""
The dense model, the light one that comes from it, and the relief that goes from the first to the second. It runs INSIDE Blender (its Python brings numpy;
Pillow and scipy are not there) and uses of it only what is dear to write: cloth that falls, thinning, unfolding, and how open each place lies to the light.

Modelled light from the start, a thing is a smooth balloon: the light finds nothing on its skin. So here it is made three times over:
  dense    with everything that is real: folds that fell, thickness, thread, cracks; hundreds of thousands of faces, and nobody counts them
  light    the same outline with a few hundred                                       -> light()
  baked    what the dense one has and the light one lacks, in pictures it wears      -> unfold(), bake(), save()

Places are those of the forge: metres, y up, the front towards +z. Blender's own upright is never used: where it has to fall, the pull goes towards -y.

    bag = emboss(fall(sack, 'thin leather', on=[load], hold=neck).finer(2), 'leather'); dense = [bag.solid(.0025), rope(...).called('cord', 'wool')]
    few = [light(bag, 1000), rope(..., fine=False).called('cord')]
    unfold(few); bake(few, dense, 'out/relief'); save('out/sack.glb', few, plain('out/relief', few))
"""
import json
import math
import os
import struct
import time
import zlib

import numpy as np

try:
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
except ImportError: bpy = None                    # the shapes, the matters, the pictures and the file work without it


def unit(a): a = np.asarray(a, float); return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
def _sum(at, what, n): return np.stack([np.bincount(at, what[:, k], n) for k in range(what.shape[1])], 1)
def _ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


SHARP = 50.                                # degrees from which an edge is an edge, for the light and for the sheet


# ---------------------------------------------------------------- a piece

class Piece:
    """Corners v (n, 3) and faces f (k, 4), of three or four corners (the fourth is then -1). A name, and the matter it is made of."""
    def __init__(self, name='', v=(), f=(), matter='', over=()):
        self.name, self.matter, self.over, self.uv, self.chart, self.seam = name, matter, tuple(over), None, None, None      # chart: a number for each face, seam: pairs of corners; where unfold() may cut
        self.v = np.asarray(v, float).reshape(-1, 3); self.f = _faces(f); self.sharp = SHARP

    def copy(self): q = Piece(self.name, self.v.copy(), self.f.copy(), self.matter, self.over); q.uv, q.chart, q.seam, q.sharp = self.uv, self.chart, self.seam, self.sharp; return q
    def called(self, name, matter=None, over=None):
        """Its name, its matter, and the pieces it lies over: thread on a flap is baked into the flap."""
        self.name = name; self.matter = self.matter if matter is None else matter; self.over = self.over if over is None else tuple(over); return self

    def add(self, *others):
        for o in others:
            self.sharp = max(self.sharp, o.sharp); f = o.f.copy(); f[f >= 0] += len(self.v); self.seam = o.seam if not len(self.v) else None if self.seam is None or o.seam is None else np.r_[self.seam, o.seam + len(self.v)]; self.v, self.f = np.r_[self.v, o.v], np.r_[self.f, f]
        self.uv = self.chart = None; return self

    def tris(self): q = self.f[self.f[:, 3] >= 0]; return np.r_[self.f[:, :3], q[:, [0, 2, 3]]]
    @property
    def count(self): return len(self.f) + int((self.f[:, 3] >= 0).sum())
    def box(self): return self.v.max(0) - self.v.min(0)

    def normals(self):
        t = self.tris(); a = np.cross(self.v[t[:, 1]] - self.v[t[:, 0]], self.v[t[:, 2]] - self.v[t[:, 0]]); return unit(_sum(t.ravel(order='F'), np.tile(a, (3, 1)), len(self.v)))

    def edges(self, once=False):
        """Pairs of corners; once: only those of a single face, in the direction that face has them. That is its rim."""
        f = self.f; three = f[:, 3] < 0; q = f[~three]; e = np.concatenate([f[:, :2], f[:, 1:3], f[three][:, [2, 0]], q[:, 2:4], q[:, [3, 0]]]); s = np.sort(e, 1)
        _, i, c = np.unique(s[:, 0].astype(np.int64) * (len(self.v) + 1) + s[:, 1], return_index=True, return_counts=True); return e[i[c == 1]] if once else e[i]

    def near(self, x):
        """The mean of each corner's neighbours, of anything that is given one for each corner."""
        x = np.asarray(x, float); e = self.edges(); a, b = e[:, 0], e[:, 1]; flat = x.reshape(len(x), -1); n = len(self.v)
        return ((_sum(a, flat[b], n) + _sum(b, flat[a], n)) / np.maximum(np.bincount(e.ravel(), minlength=n), 1)[:, None]).reshape(x.shape)

    def smooth(self, times=1, where=1., share=.5):
        """Irons it; where: 0 to 1 for each corner. For what got tangled, and before thinning."""
        w = np.broadcast_to(np.asarray(where, float), (len(self.v),))[:, None] * share
        for _ in range(times): self.v = self.v + (self.near(self.v) - self.v) * w
        return self

    def push(self, h): self.v = self.v + self.normals() * np.broadcast_to(h, (len(self.v),))[:, None]; return self
    def bends(self, soft=3):
        """How much the skin bends at each corner, in 1/metre, either way: where leather cracks and paint goes first."""
        e = self.edges(); l = np.linalg.norm(self.v[e[:, 0]] - self.v[e[:, 1]], axis=1).mean(); b = np.abs(((self.near(self.v) - self.v) * self.normals()).sum(1)) * 4 / l ** 2
        for _ in range(soft): b = self.near(b)
        return b

    def without(self, faces):
        """The same with fewer faces (a mask of those that go) and no loose corners."""
        f = self.f[~faces]; used = np.zeros(len(self.v) + 1, bool); used[f] = True; used[-1] = False; new = np.full(len(self.v) + 1, -1); new[np.flatnonzero(used)] = np.arange(used.sum()); q = Piece(self.name, self.v[used[:-1]], new[f], self.matter, self.over); q.sharp = self.sharp
        q.uv = self.uv[~faces] if self.uv is not None else None; q.chart = self.chart[~faces] if self.chart is not None else None
        if self.seam is not None: k = new[self.seam]; q.seam = k[(k >= 0).all(1)]
        return q

    def solid(self, thick, within=1., round_=4):
        """Thickness for a sheet: its inner side and the turned edge between both. within: only there has it an inner side (a mask of corners), for a closed bag whose inside is seen at the mouth alone."""
        N, n, f = self.normals(), len(self.v), self.f; keep = np.broadcast_to(np.asarray(within) > 0, (n,)); back = f[np.where(f >= 0, keep[f], True).all(1)]
        three = back[:, 3] < 0; back = np.where(three[:, None], np.c_[back[:, 2], back[:, 1], back[:, 0], back[:, 3]], back[:, ::-1]); inner = np.where(back >= 0, back + n, -1)
        e = self.edges(once=True); e = e[keep[e].all(1)]; out = Piece(self.name, np.r_[self.v, self.v - N * thick], np.r_[f, inner], self.matter, self.over)
        if len(e):
            ids = np.unique(e); new = np.full(n, 0); new[ids] = np.arange(len(ids)); way = np.zeros((n, 3)); d = unit(self.v[e[:, 1]] - self.v[e[:, 0]]); np.add.at(way, e[:, 0], d); np.add.at(way, e[:, 1], d); side = unit(np.cross(unit(way), N))[ids]
            mid = self.v[ids] - N[ids] * thick / 2; rows = [mid + N[ids] * math.cos(a) * thick / 2 + side * math.sin(a) * thick / 2 for a in np.linspace(0, math.pi, round_ + 1)[1:-1]]
            at = [ids] + [2 * n + i * len(ids) + np.arange(len(ids)) for i in range(len(rows))] + [ids + n]; a, b = new[e].T
            out.v = np.concatenate([out.v, *rows]); out.f = np.concatenate([out.f, *(np.stack([p[b], p[a], q[a], q[b]], 1) for p, q in zip(at, at[1:]))])
        return out.without(np.zeros(len(out.f), bool))

    def finer(self, times=1):
        """Each face in four, rounded (Blender's subdivision): a cloth of 13,000 corners twice over can carry cracks."""
        o = _object(self); m = o.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = times; q = _read(o, self); _drop(o); return q


def _faces(f):
    if isinstance(f, np.ndarray) and f.ndim == 2 and f.shape[1] in (3, 4): return (np.c_[f, np.full(len(f), -1)] if f.shape[1] == 3 else f).astype(np.int64)
    out = []
    for p in f: p = [int(i) for i in p if i >= 0]; out += [p + [-1]] if len(p) == 3 else [p] if len(p) == 4 else [[p[0], p[i], p[i + 1], -1] for i in range(1, len(p) - 1)]
    return np.array(out, np.int64).reshape(-1, 4)


def net(n, m, around=False, closed=False):
    """Faces of a grid of n rows and m columns; around: the last column joins the first; closed: the last row joins the first."""
    i = np.arange(n * m).reshape(n, m); i = np.c_[i, i[:, :1]] if around else i; i = np.r_[i, i[:1]] if closed else i; return np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)


# ---------------------------------------------------------------- craft: paths, cords, straps, iron, thread

def along(path, n=None, step=None, closed=False):
    """A path cut in equal steps."""
    p = np.asarray(path, float); p = np.r_[p, p[:1]] if closed else p; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1))]; n = n or max(2, int(round(s[-1] / step)) + 1)
    t = np.linspace(0, s[-1], n + 1)[:-1] if closed else np.linspace(0, s[-1], n); return np.stack([np.interp(t, s, p[:, k]) for k in range(p.shape[1])], 1)


def curve(points, n=60, closed=False):
    """A round path through a few points, in equal steps."""
    p = np.asarray(points, float); q = np.r_[p[-1:], p, p[:2]] if closed else np.r_[2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]]; t = np.linspace(0, 1, 24, endpoint=False)[:, None]
    a, b, c, d = (q[i:len(q) - 3 + i, None] for i in range(4)); r = (.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)).reshape(-1, p.shape[1]); return along(r if closed else np.r_[r, p[-1:]], n, closed=closed)


def soft(path, times=2, closed=False):
    p = np.array(path, float)
    for _ in range(times): q = (np.roll(p, 1, 0) + 2 * p + np.roll(p, -1, 0)) / 4; p = q if closed else np.r_[p[:1], q[1:-1], p[-1:]]
    return p


def _way(p, closed=False): return unit(np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else unit(np.gradient(p, axis=0))
def _frame(p, closed=False):
    """Two directions across a path that do not spin round it."""
    t = _way(p, closed); a = np.cross(t[0], [0, 1., 0]); a = a if np.linalg.norm(a) > .1 else np.cross(t[0], [0, 0, 1.]); n = [unit(a)]
    for i in range(1, len(p)): n.append(unit(n[-1] - t[i] * (n[-1] @ t[i])))
    n = np.array(n)
    if closed:                                      # what is left of the twist is shared out
        e = unit(n[-1] - t[0] * (n[-1] @ t[0])); w = (math.atan2(np.cross(e, n[0]) @ t[0], e @ n[0]) * np.arange(len(p)) / len(p))[:, None]; n = n * np.cos(w) + np.cross(t, n) * np.sin(w)
    return t, n, np.cross(t, n)


def tube(path, r, sides=8, closed=False, cap=True):
    """Round along a path; r is one number, or one for each place."""
    p = np.asarray(path, float); t, n, b = _frame(p, closed); a = np.arange(sides) * math.tau / sides; r = np.broadcast_to(np.asarray(r, float), (len(p),))[:, None, None]
    q = Piece(v=p[:, None] + r * (n[:, None] * np.cos(a)[None, :, None] + b[:, None] * np.sin(a)[None, :, None]), f=net(len(p), sides, True, closed)); k = (len(p) - 1) * sides
    q.sharp = 80. if sides in (5, 6, 7) else SHARP; i = np.arange(len(p)) * sides; q.seam = np.stack([i[:-1], i[1:]], 1)
    if closed: q.seam = np.r_[q.seam, [[i[-1], 0]], np.stack([np.arange(sides), np.roll(np.arange(sides), -1)], 1)]
    elif cap: q.f = np.r_[q.f, _faces([range(sides)[::-1], range(k, k + sides)])]; e = np.stack([np.arange(sides), np.roll(np.arange(sides), -1)], 1); q.seam = np.r_[q.seam, e, e + k]
    return q


def lathe(profile, sides=48, at=(0, 0, 0), axis=(0, 1, 0)):
    """Turned: (radius, height along the axis) from one end to the other; a radius of 0 closes it."""
    y = unit(axis); x = unit(np.cross(y, [0, 0, 1.] if abs(y[2]) < .9 else [1., 0, 0])); z = np.cross(x, y); a = np.arange(sides) * math.tau / sides; p = np.asarray(profile, float); p[:, 0] = np.maximum(p[:, 0], 1e-6)
    f = net(len(p), sides, True); f = f[:, ::-1] if p[-1, 1] > p[0, 1] else f; return Piece(v=np.asarray(at, float) + y * p[:, None, 1:2] + p[:, None, :1] * (x * np.cos(a)[None, :, None] + z * np.sin(a)[None, :, None]), f=f)


def rope(path, r, fine=True, sides=5, step=.03):
    """A cord laid of three strands. The light one is a plain tube with a corner each `step` metres: its strands are baked."""
    if not fine: return tube(along(path, step=step), r * 1.1, sides)
    p = along(path, step=r * .45); _, n, b = _frame(p); w = np.arange(len(p)) * .45 / 7 * math.tau; out = Piece()
    for k in range(3): c = (w + k * math.tau / 3)[:, None]; out.add(tube(p + (n * np.cos(c) + b * np.sin(c)) * r * .5, r * .56, 7))
    return out


def knot(at, way, r, fine=True, fray=.014, seed=0):
    """The end of a cord: knotted, and frayed below the knot."""
    c, w = np.asarray(at, float), unit(way); a = np.cross(w, [0, 0, 1.]); a = unit(a if np.linalg.norm(a) > .1 else np.cross(w, [1., 0, 0])); d = np.cross(w, a); g = np.random.default_rng(seed)
    if not fine: return tube(np.array([c - w * 1.3 * r, c, c + w * 1.4 * r, c + w * (1.4 * r + fray)]), np.array([.9, 1.9, 1.1, .9]) * r, 5)
    t = np.linspace(0, math.tau, 140, endpoint=False)[:, None]; out = tube(c + r * .5 * ((np.sin(t) + 2 * np.sin(2 * t)) * a + (np.cos(t) - 2 * np.cos(2 * t)) * d - 1.5 * np.sin(3 * t) * w), r * .92, 10, closed=True)
    for _ in range(26):
        u = g.uniform(0, math.tau); o = a * math.cos(u) + d * math.sin(u); s = c + w * r + o * g.uniform(.1, .8) * r; l = fray * g.uniform(.5, 1.1); o = o * g.uniform(.1, .45) * l
        out.add(tube(curve([s, s + w * l * .5 + o * .4, s + w * l + o + a * g.uniform(-.002, .002)], 7), np.linspace(r * .17, r * .05, 7), 4))
    return out


def stations(grid, many, tries=160):
    """Which rows of a grid (rows, columns, 3), or places of a path (n, 3), a light one should keep, so that straight pieces between them stray least from it: close where it bends, far apart where it is
    straight. Columns: stations(grid.swapaxes(0, 1), many). Gives their numbers."""
    g = np.asarray(grid, float); g = g.reshape(len(g), -1, 3); at = np.unique(np.linspace(0, len(g) - 1, min(len(g), tries)).round().astype(int)); q = g[at]; n = len(q); many = min(many, n); cost = np.full((n, n), np.inf)
    for i in range(n - 1):
        cost[i, i + 1] = 0
        for j in range(i + 2, n): d = q[j] - q[i]; w = q[i + 1:j] - q[i]; t = np.clip((w * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-18), 0, 1); cost[i, j] = ((w - t[..., None] * d) ** 2).sum(-1).max() ** 2
    best, back = cost[0].copy(), []
    for _ in range(many - 2): all_ = best[:, None] + cost; back.append(all_.argmin(0)); best = all_.min(0)
    k = [n - 1]
    for b in reversed(back): k.append(int(b[k[-1]]))
    return np.unique(at[[0] + k])


def slab(grid, out, thick, rim=.5, closed=False):
    """Leather from a grid of places (rows, columns, 3) and their outward directions: both sides, and an edge worn thin (rim: how much is left of it there)."""
    g, o = np.asarray(grid, float), np.asarray(out, float); n, m = g.shape[:2]; h = np.broadcast_to(np.asarray(thick, float), (n,))[:, None, None] / 2; lift = np.ones(m); lift[[0, -1]] = rim if m > 2 else 1
    q = Piece(v=np.concatenate([g + o * h * lift[:, None], (g - o * h * lift[:, None])[:, ::-1]], 1), f=net(n, 2 * m, True, closed)); j = np.arange(m - 1); k = (n - 1) * 2 * m
    if not closed: q.f = np.r_[q.f, np.stack([j + 1, j, 2 * m - 1 - j, 2 * m - 2 - j], 1), np.stack([j, j + 1, 2 * m - 2 - j, 2 * m - 1 - j], 1) + k]
    t = q.tris(); a = q.v[t]; vol = (a[:, 0] * np.cross(a[:, 1], a[:, 2])).sum()
    if vol < 0: q.f = q.f[:, ::-1]
    q.seam = np.zeros((0, 2), int); return q


def strap(path, out, wide, thick, fine=True, tips=(0, 0), closed=False, across=None, cup=0., cuts=0):
    """
    A strip along a path, its outer side looking towards `out` (one direction for each place). tips: how long the rounded end is, at each end, in metres; cup: how
    much its edges bend down; cuts: in how many places the sheet may cut a long one across, to lay it better. Dense it has a corner each 1.6 mm; light only where the path has one: give it a path of few places.
    """
    p, o = np.asarray(path, float), np.broadcast_to(np.asarray(out, float), np.shape(path)).copy(); w = np.broadcast_to(np.asarray(wide, float), (len(p),))
    if fine:
        q = np.c_[p, o, w]; q = along(q, step=.0016, closed=closed); p, o, w = q[:, :3], q[:, 3:6], q[:, 6]
    t = _way(p, closed); o = unit(o - t * (o * t).sum(1, keepdims=True)); b = np.cross(t, o); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    for d, tip in ((s, tips[0]), (s[-1] - s, tips[1])):
        if tip: w = w * np.sqrt(np.clip(1 - np.clip(1 - d / tip, 0, 1) ** 2, .06, 1))
    x = np.linspace(-1, 1, across or (15 if fine else 2)); return slab(p[:, None] + b[:, None] * (x * w[:, None] / 2)[..., None] - o[:, None] * (cup * x ** 2)[None, :, None], np.repeat(o[:, None], len(x), 1), thick, .5 if fine else 1, closed) if not cuts else _cut(slab(p[:, None] + b[:, None] * (x * w[:, None] / 2)[..., None] - o[:, None] * (cup * x ** 2)[None, :, None], np.repeat(o[:, None], len(x), 1), thick, .5 if fine else 1, closed), len(p), 2 * len(x), s, cuts)


def _cut(q, rows, k, s, cuts):
    for c in range(1, cuts + 1): i = int(np.abs(s - s[-1] * c / (cuts + 1)).argmin()) * k; q.seam = np.r_[q.seam, np.stack([np.arange(k), np.roll(np.arange(k), -1)], 1) + i]
    return q


def buckle(at, across, up, wide, high, r, fine=True):
    """An iron frame round a strap, and its tongue. across and up lie in the plane of the strap."""
    x, y = unit(across), unit(up); z = np.cross(x, y); m = np.stack([x, y, z]); f = lambda v: np.sign(v) * np.abs(v) ** .32; a, b = wide / 2, high / 2; put = lambda q: np.asarray(at, float) + np.asarray(q, float) @ m
    if fine: t = (np.arange(64) + .5) * math.tau / 64; p = along(np.stack([f(np.cos(t)) * a, f(np.sin(t)) * b, 0 * t], 1), 72, closed=True)
    else: k = .22 * min(wide, high); p = np.array([(a, -b + k, 0), (a, b - k, 0), (a - k, b, 0), (-a + k, b, 0), (-a, b - k, 0), (-a, -b + k, 0), (-a + k, -b, 0), (a - k, -b, 0)])
    out = tube(put(p), r, 12 if fine else 4, closed=True); q = curve([(0, -b - r * .2, r * 1.5), (0, -high * .2, r * 1.9), (0, high * .25, r * 1.5), (0, b + r * .8, r * 1.5)], 24 if fine else 3); out.add(tube(put(q), np.linspace(r * .85, r * .6, len(q)), 9 if fine else 4))
    return out.add(tube(put([(-r * 1.5, -b, 0), (r * 1.5, -b, 0)]), r * 1.5, 14)) if fine else out


def stitches(path, out, gap=.006, long=.0042, thick=.0006, across=False, stray=.25, seed=0):
    """A seam: each stitch comes out, goes over and sinks again. across: they go over the line (a patch, a wound) instead of along it. Lay the path on the cloth."""
    g = np.random.default_rng(seed); q = along(np.c_[np.asarray(path, float), np.broadcast_to(np.asarray(out, float), np.shape(path))], step=gap); q = (q[1:] + q[:-1]) / 2 if len(q) > 2 else q; c, n = q[:, :3], unit(q[:, 3:]); k = len(c); t = _way(c) if k > 1 else unit(np.cross(n, [0, 1., .1]))
    d = np.cross(t, n) if across else t; d = unit(d + g.uniform(-stray, stray, (k, 3)) * .6); d = unit(d - n * (d * n).sum(1, keepdims=True)); b = np.cross(n, d); l = long * g.uniform(1 - stray, 1 + stray, k) / 2
    w = np.linspace(-1, 1, 9); a = np.arange(6) * math.tau / 6; mid = c[:, None] + d[:, None] * (w * l[:, None])[..., None] + n[:, None] * (thick * (.9 - 1.9 * np.abs(w) ** 5))[None, :, None]; r = thick * np.sqrt(np.clip(1 - (np.abs(w) * .93) ** 6, .1, 1))
    v = mid[:, :, None] + (b[:, None, None] * np.cos(a)[:, None] + n[:, None, None] * np.sin(a)[:, None]) * r[:, None, None]; f = net(9, 6, True); return Piece(v=v, f=(f[None] + np.arange(k)[:, None, None] * 54).reshape(-1, 4))


def cross_stitch(grid, out, thick=.0006, gap=.0055, seed=0):
    """The square with its cross that sews the end of a strap: on a grid of places (rows, columns, 3) of that end."""
    g, o = np.asarray(grid, float), np.asarray(out, float); n, m = g.shape[:2]; c = [(.14, .1), (.86, .1), (.86, .9), (.14, .9)]; q = Piece(); s = np.linspace(0, 1, 9)
    for i, (a, b) in enumerate(((0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3))):
        u = np.rint((c[a][0] + (c[b][0] - c[a][0]) * s) * (m - 1)).astype(int); v = np.rint((c[a][1] + (c[b][1] - c[a][1]) * s) * (n - 1)).astype(int); q.add(stitches(g[v, u], o[v, u], gap, gap * .8, thick, seed=seed + i))
    return q


class Skin:
    """The surface of a finished piece, to lay things on it."""
    def __init__(self, piece): self.t = piece.tris(); self.v = piece.v; self.tree = BVHTree.FromPolygons(self.v.tolist(), self.t.tolist())
    def hit(self, a, way): q, n, _, _ = self.tree.ray_cast(Vector(a), Vector(unit(way))); return None if q is None else (np.array(q), np.array(n) * (1 if np.dot(n, way) < 0 else -1))
    def near(self, a): q, n, _, _ = self.tree.find_nearest(Vector(a)); return np.array(q), np.array(n)
    def front(self, x, y, far=9.): return self.hit((x, y, far), (0, 0, -1))
    def back(self, x, y, far=9.): return self.hit((x, y, -far), (0, 0, 1))
    def lay(self, path, off=0.):
        """A path laid on it, `off` metres outside, and the outward directions there."""
        q = [self.near(p) for p in np.asarray(path, float)]; return np.array([a + n * off for a, n in q]), np.array([n for _, n in q])


def patch(skin, at, across, wide, high, n=40, off=.0012, ragged=.0012, seed=0):
    """A patch that lies on a skin: the grid and its outward directions, for slab(); rim_of() of it is where its stitches go."""
    c, o = skin.near(at); x = unit(np.asarray(across, float) - o * np.dot(across, o)); y = np.cross(o, x); u, v = np.meshgrid(np.linspace(-.5, .5, n), np.linspace(-.5, .5, n)); e = noise(np.stack([u * 20 + seed * 7, v * 20, 0 * u], -1).reshape(-1, 3), 1., 2).reshape(n, n) * ragged * 2
    p = c + x * (u * wide + e * (np.abs(u) > .49))[..., None] + y * (v * high + e * (np.abs(v) > .49))[..., None]; got = [skin.hit(q + o * .05, -o) or skin.near(q) for q in p.reshape(-1, 3)]; g = np.array([q + o * off for q, _ in got]).reshape(n, n, 3); d = np.array([m for _, m in got]).reshape(n, n, 3)
    for _ in range(3): d[1:-1, 1:-1] = unit(d[:-2, 1:-1] + d[2:, 1:-1] + d[1:-1, :-2] + d[1:-1, 2:] + d[1:-1, 1:-1])
    return g, d
def pressed(grid, along=40, deeper=0., across=10, where=1.):
    """A cloth that has fallen, as a grid (rows from below upwards, columns round it, 3): creases that run ACROSS are ironed out, folds that run from above to below stay, and are made `deeper` times
    deeper. For the belt that a load leaves round a sack. where: how much of it each row takes (0 to 1). Ask swaps or your eyes afterwards: folds made much deeper touch each other."""
    g = np.asarray(grid, float); w = np.broadcast_to(np.asarray(where, float).reshape(-1, 1, 1) if np.ndim(where) else where, (len(g), 1, 1)); out = g + (np.stack([soft(g[:, j], along) for j in range(g.shape[1])], 1) - g) * w
    return out + (out - np.stack([soft(r, across, True) for r in out])) * deeper * w


def rim_of(grid): g = np.asarray(grid); return np.concatenate([g[0], g[1:, -1], g[-1, ::-1][1:], g[::-1, 0][1:]])


def dangle(path, on=(), r=.002, heavy=1., steps=260):
    """A cord that hangs from its first place and lies on what is below (on: Skins). For one cord this is quicker than Blender's cloth."""
    p = np.array(path, float); q = p.copy(); l = np.linalg.norm(np.diff(p, axis=0), axis=1)
    for _ in range(steps):
        v = (p - q) * .97; q = p.copy(); p[1:] += v[1:] - [0, 6e-6 * heavy, 0]
        for _ in range(4):
            for o in (0, 1):
                i = np.arange(o, len(p) - 1, 2); d = p[i + 1] - p[i]; k = np.linalg.norm(d, axis=1); w = np.where(i == 0, 1., .5); e = d * ((k - l[i]) / np.maximum(k, 1e-9))[:, None]; p[i] += e * (1 - w)[:, None]; p[i + 1] -= e * w[:, None]
            p[1:-1] += ((p[:-2] + p[2:]) / 2 - p[1:-1]) * .08
        for s in on:
            for i in range(1, len(p)):
                a, n, _, far = s.tree.find_nearest(Vector(p[i]), .05)
                if a is not None and (Vector(p[i]) - a).dot(n) < r: p[i] += np.array(n) * (r - (Vector(p[i]) - a).dot(n)); q[i] = q[i] * .3 + p[i] * .7
    return p


# ---------------------------------------------------------------- grown shapes: how far each place is from the skin, negative inside

def ball(c, r): return lambda p: np.linalg.norm(p - np.asarray(c, float), axis=1) - r
def limb(a, b, ra, rb=None):
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; rb = ra if rb is None else rb
    def f(p): t = np.clip((p - a) @ d / max(d @ d, 1e-12), 0, 1); return np.linalg.norm(p - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)
    return f
def block(c, half, round_=.0): h = np.asarray(half, float) - round_; return lambda p: (lambda q: np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - round_)(np.abs(p - np.asarray(c, float)) - h)
def union(*fields): return lambda p: np.min([f(p) for f in fields], axis=0)
def cut(field, *others): return lambda p: np.max([field(p), *(-f(p) for f in others)], axis=0)
def melt(k, *fields):
    """Joined as flesh is, over k metres."""
    def f(p):
        d = fields[0](p)
        for g in fields[1:]: e = g(p); h = np.clip(.5 + .5 * (e - d) / k, 0, 1); d = e * (1 - h) + d * h - k * h * (1 - h)
        return d
    return f


def grow(field, low, high, cell=.004, name='', matter=''):
    """The skin of a field inside a box, as an even net of four-cornered faces `cell` metres wide. Blender brings openvdb, which makes it."""
    import openvdb
    low, high = np.asarray(low, float), np.asarray(high, float); n = np.ceil((high - low) / cell).astype(int) + 1; ax = [low[k] + np.arange(n[k]) * cell for k in range(3)]; d = np.empty(n, np.float32)
    for i, x in enumerate(ax[0]): y, z = np.meshgrid(ax[1], ax[2], indexing='ij'); d[i] = field(np.stack([np.full(y.size, x), y.ravel(), z.ravel()], 1)).reshape(n[1], n[2])
    if min(d[[0, -1]].min(), d[:, [0, -1]].min(), d[:, :, [0, -1]].min()) < 0: print('  LOOK grow: the shape goes out of its box and is cut there')
    g = openvdb.FloatGrid(float(4 * cell)); g.copyFromArray(np.clip(d, -4 * cell, 4 * cell)); v, f = g.convertToQuads(0.)
    if not len(f): raise SystemExit('grow: there is nothing in that box')
    return Piece(name, v * cell + low, f.astype(np.int64), matter)


# ---------------------------------------------------------------- what it is made of: heights in metres for many places at once

_R = np.random.default_rng(11); _WAY = unit(_R.normal(size=(256, 3))).astype(np.float32); _MIX = _R.permutation(256).astype(np.int32); _SITE = (_R.random((256, 3)) * .84 - .42).astype(np.float32)
def _hash(i): return _MIX[(_MIX[(_MIX[i[:, 0] & 255] + i[:, 1]) & 255] + i[:, 2]) & 255]
def _in_parts(f, p, many=40000):
    p = np.asarray(p, np.float32); r = [f(p[i:i + many]) for i in range(0, max(1, len(p)), many)]; return np.concatenate(r) if not isinstance(r[0], tuple) else tuple(np.concatenate(x) for x in zip(*r))


def noise(p, cell, octaves=1, seed=0):
    """Soft chance, about -.6 to .6: hills `cell` metres apart, with finer ones on them."""
    def f(p):
        out = np.zeros(len(p), np.float32)
        for o in range(octaves):
            q = p * (2 ** o / cell) + np.float32([seed * 3.71 + o * 17.3, seed * 1.93 + o * 5.1, seed * 7.37 + o * 11.7]); i = np.floor(q); t = (q - i).astype(np.float32); i = i.astype(np.int32); w = t * t * t * (t * (t * 6 - 15) + 10)
            for c in range(8): e = np.int32([c & 1, c >> 1 & 1, c >> 2 & 1]); g = _WAY[_hash(i + e)]; d = t - e; s = np.where(e, w, 1 - w); out += (g * d).sum(1) * s[:, 0] * s[:, 1] * s[:, 2] * .5 ** o
        return out
    return _in_parts(f, p)


def cells(p, cell, seed=0):
    """Distance to the nearest and to the second nearest of points strewn `cell` metres apart, in cells: their difference is 0 on the lines between."""
    def f(p):
        q = p / np.float32(cell) + np.float32([seed * 2.3, seed * 5.9, seed * 4.1]); b = np.floor(q - .5).astype(np.int32); one = np.full(len(p), 9., np.float32); two = one.copy()
        for c in range(8): i = b + np.int32([c & 1, c >> 1 & 1, c >> 2 & 1]); d = np.linalg.norm(i + .5 + _SITE[_hash(i)] - q, axis=1); two = np.where(d < one, one, np.minimum(two, d)); one = np.minimum(one, d)
        return one, two
    return _in_parts(f, p)


def _lines(p, cell, wide, stray, seed):
    """Cracks: lines that wander, open and close. Straight from cells they are even, and read as the scales of a lizard."""
    w = np.stack([noise(p, cell * .9, 2, seed + k) for k in range(3)], 1) * cell * stray; a, b = cells(p + w, cell, seed); open_ = _ease(noise(p, cell * 2.2, 1, seed + 5) * 2.2 + .45); return np.clip(1 - (b - a) / wide, 0, 1) ** 1.5 * open_


def _seen(cell, fine, a):
    """What is finer than the dots of the picture is no relief but sand: it is left out. fine: how wide a dot is, in metres (True: the finest)."""
    k = 1. if fine is True else float(_ease((cell / fine - 1.6) / 2)); return a() * k if k > .01 else 0.


def lumps(p, cell=.02, deep=.001, octaves=2, seed=0): return noise(p, cell, octaves, seed) * deep * 1.6


def leather(p, n=None, bent=None, fine=False, seed=0):
    """Shallow lumps; cracks in some places, most where it has been bent. Fine: its pores and hair lines."""
    if fine:
        def pores(): a, b = cells(p, .0019, seed); return -np.clip(1 - (b - a) / .42, 0, 1) * .000055
        def hair_lines(): a, b = cells(p + (noise(p, .005, 1, seed)[:, None] * .004), .0056, seed + 3); return -np.clip(1 - (b - a) / .22, 0, 1) * .00011
        return _seen(.0019, fine, pores) + hair_lines() + noise(p, .0045, 2, seed) * .00016
    where = noise(p, .050, 2, seed + 2) * 1.5 - .12 + (0 if bent is None else np.clip(np.asarray(bent) / 90 - .25, 0, .8)); where = _ease(where * 2.6); h = noise(p, .016, 3, seed) * .00075; k = where > .02
    if k.any(): q = np.asarray(p)[k]; h[k] -= where[k] * (_lines(q, .017, .085, 1.1, seed) * .00085 + _lines(q, .0075, .11, 1.2, seed + 9) * .00035)
    return h


def iron(p, n=None, bent=None, fine=False, seed=0):
    """Dents of the hammer. Fine: rust that has eaten small pits."""
    if fine: return _seen(.0016, fine, lambda: -_ease(noise(p, .0016, 2, seed) * 3 - .2) * .00012 * _ease(noise(p, .02, 1, seed + 4) * 2 + .6)) + noise(p, .0035, 1, seed) * .00010
    return np.minimum(cells(p, .010, seed)[0], .8) ** 2 * .00045 + noise(p, .004, 2, seed) * .00022


def wool(p, n=None, bent=None, fine=False, seed=0):
    """Felted: knots and hollows. Fine: short hairs that lie every way."""
    if fine: return _seen(.0011, fine, lambda: np.abs(noise(p + np.stack([noise(p, .004, 1, seed + k) for k in range(3)], 1) * .003, .0011, 2, seed)) * .00042) + np.abs(noise(p, .0030, 2, seed)) * .0004
    return noise(p, .0065, 3, seed) * .0013 + noise(p, .022, 1, seed + 1) * .0010


def _weave(p, n, pitch):
    """Threads over and under, on the side of the three that each place looks at most."""
    k = np.argmax(np.abs(n), 1); u = np.where(k == 0, p[:, 2], p[:, 0]); v = np.where(k == 1, p[:, 2], p[:, 1]); a, b = np.sin(u * math.pi / pitch), np.sin(v * math.pi / pitch); over = np.sign(a * b); return np.where(over > 0, np.abs(a) ** .5 * (.6 + .4 * np.abs(b)), np.abs(b) ** .5 * (.6 + .4 * np.abs(a)))


def oilcloth(p, n=None, bent=None, fine=False, seed=0):
    """Waxed canvas: it keeps soft dents, and breaks where it has been folded. Fine: the thread under the wax."""
    if fine: return _seen(.0022, fine, lambda: _weave(p + np.stack([noise(p, .012, 1, seed + k) for k in range(3)], 1) * .0012, n, .0011) * .00010) + noise(p, .0035, 2, seed) * .00016
    where = _ease((0 if bent is None else np.clip(np.asarray(bent) / 70 - .3, 0, 1)) + noise(p, .06, 1, seed) * 1.2 - .1); return noise(p, .030, 2, seed) * .0011 - where * _lines(p, .020, .06, 1.3, seed) * .0005
def linen(p, n=None, bent=None, fine=False, seed=0):
    if fine: return _seen(.0020, fine, lambda: _weave(p + np.stack([noise(p, .010, 1, seed + k) for k in range(3)], 1) * .0016, n, .0010) * .00013) + noise(p, .0030, 2, seed) * .00014
    return noise(p, .018, 2, seed) * .0006


def wood(p, n=None, bent=None, fine=False, seed=0, along=(0, 1, 0)):
    """Year rings that the weather has washed out, cracks along the fibre. Give `along` by functools.partial when it does not stand."""
    a = unit(along); p = np.asarray(p, float); h = (p @ a)[:, None]; q = p - h * a * .93; r = np.linalg.norm(p - h * a, axis=1) + noise(q, .035, 2, seed) * .012
    if fine: return _seen(.0011, fine, lambda: noise(p - h * a * .97, .0011, 2, seed) * .00028) + noise(p - h * a * .96, .0028, 1, seed) * .00022
    return -np.abs(np.sin(r * math.pi / .0062)) ** 3 * .0005 - np.clip(1 - np.abs(noise(q, .018, 1, seed + 3)) / .035, 0, 1) * _ease(noise(q, .05, 1, seed + 6) * 3) * .0014


MATTER = {'leather': leather, 'iron': iron, 'wool': wool, 'oilcloth': oilcloth, 'linen': linen, 'wood': wood}
ROUGH = {'leather': (.62, 0.), 'iron': (.48, 1.), 'wool': (.95, 0.), 'oilcloth': (.55, 0.), 'linen': (.9, 0.), 'wood': (.8, 0.)}          # roughness, metal


def emboss(piece, matter=None, strength=1., seed=0):
    """Gives a dense piece the relief of its matter: what a net of a millimetre can carry. What is finer goes straight into the picture, in bake()."""
    m = matter or piece.matter; f = MATTER[m] if isinstance(m, str) else m; n = piece.normals(); h = f(piece.v, n, piece.bends(), False, seed); piece.v = piece.v + n * (h * strength)[:, None]; piece.matter = m if isinstance(m, str) else piece.matter; return piece


# ---------------------------------------------------------------- in Blender

def _object(piece, name=''):
    m = bpy.data.meshes.new(name or piece.name or 'piece'); m.vertices.add(len(piece.v)); m.vertices.foreach_set('co', piece.v.astype(np.float32).ravel()); k = (piece.f >= 0).sum(1); m.loops.add(int(k.sum())); m.loops.foreach_set('vertex_index', piece.f[piece.f >= 0].astype(np.int32))
    m.polygons.add(len(piece.f)); m.polygons.foreach_set('loop_start', (np.cumsum(k) - k).astype(np.int32)); m.update(calc_edges=True); m.polygons.foreach_set('use_smooth', np.ones(len(piece.f), bool)); o = bpy.data.objects.new(m.name, m); bpy.context.scene.collection.objects.link(o); return o


def _places(o):
    d = bpy.context.evaluated_depsgraph_get(); m = o.evaluated_get(d).data; v = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', v); return v.reshape(-1, 3).astype(float)


def _read(o, like):
    """What an object has become after its modifiers, as a piece."""
    d = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(d); m = e.to_mesh(); v = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', v); i = np.empty(len(m.loops), np.int32); m.loops.foreach_get('vertex_index', i); k = np.empty(len(m.polygons), np.int32); m.polygons.foreach_get('loop_total', k); s = np.cumsum(k) - k; e.to_mesh_clear()
    f = np.concatenate([np.c_[i[s[k == 3]], i[s[k == 3] + 1], i[s[k == 3] + 2], np.full((k == 3).sum(), -1)]] + ([np.stack([i[s[k == 4] + q] for q in range(4)], 1)] if (k == 4).any() else []) + [_faces([i[a:a + b] for a, b in zip(s[k > 4], k[k > 4])])]); return Piece(like.name, v.reshape(-1, 3), f, like.matter, like.over)


def _drop(*objects):
    for o in objects: m = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(m)


def closed(piece, fine=6):
    """
    A body that cloth can fall on. An open one (a bag with its mouth open) throws the cloth out on the wrong side, so it is given the skin that shuts it
    (its convex hull, remeshed). What is closed already comes back as it is.
    """
    import bmesh
    if not len(piece.edges(once=True)): return piece
    b = bmesh.new(); [b.verts.new(p) for p in piece.v]; bmesh.ops.convex_hull(b, input=b.verts); bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS'); m = bpy.data.meshes.new('hull'); b.to_mesh(m); b.free(); o = bpy.data.objects.new('hull', m); bpy.context.scene.collection.objects.link(o)
    r = o.modifiers.new('r', 'REMESH'); r.mode = 'SMOOTH'; r.octree_depth = fine; q = _read(o, piece); _drop(o); return q


def wall(at, out, size=1., thick=.1):
    """A flat board whose face is at `at` and looks towards `out`: the back against which a bag hangs, the ground."""
    o = unit(out); x = unit(np.cross(o, [0, 1., 0] if abs(o[1]) < .9 else [1., 0, 0])); y = np.cross(o, x); c = np.asarray(at, float); v = [c + x * a * size / 2 + y * b * size / 2 - o * d for d in (thick, 0) for b in (-1, 1) for a in (-1, 1)]; return Piece('wall', v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6)])


BIG = 10.                                  # cloth is simulated ten times larger: Blender's is made for things as large as a person
# mass, stretch, bending. See fall() for which of them were tried.
CLOTHS = {'linen': (.25, 40, 1.2), 'wool': (.4, 40, 6.), 'oilcloth': (.3, 45, 5.), 'thin leather': (.4, 60, 11.), 'thick leather': (.9, 60, 60.)}


def fall(piece, cloth='oilcloth', on=(), frames=80, hold=None, to=None, comes=(), until=None, tight=None, loose=0., flat=None, sew=None, pull=1., folds=True, friction=8., quality=7):
    """
    Lets a sheet fall on what stands below it, and gives it back as it lies. Nothing may begin in the air that has to end draped: lay it over first, roughly; pin what is sewn or bound.

    cloth   a name of CLOTHS, or (mass, stretch, bending)
    on      the pieces it falls on; those that are open are closed first
    comes   [(piece, (x, y, z))]: bodies that arrive from that far away while the first `until` frames run: the load that is let down into a sack
    hold    how firmly each corner is held, 0 to 1 (an array, or {corner: share}): 1 is nailed, .3 is an edge bound with leather
    to      where the held corners go meanwhile (places for all): a neck that is drawn together
    tight   (array or {corner: share}, how much): bands that shrink, .08 for a strap that bites; the creases run out from them by themselves
    loose   how much larger than its place the rest is cut: .02 to .045 gives creases
    flat    the places of the flat pattern, when it was cut flat; sew: pairs of corners that the thread pulls together
    folds   whether it feels itself; a flap does not need it, and is then quicker

    Tried, in fact: thin leather on a sack of 30 cm (1.2 was a shirt, 25 a board, 11 leather) and thick leather on its flap; oilcloth on a pack of 28 cm. Linen and wool only as a
    square of 36 cm that falls on a ball of 16, where all five hang differently; sew and flat on two squares of 20 cm round a ball: the free seams closed. Nothing larger than 45 cm.
    """
    begun = time.time(); sc = bpy.context.scene; was = sc.gravity.copy(), sc.use_gravity, sc.frame_start, sc.frame_end, sc.frame_current; mass, stretch, bend = CLOTHS[cloth] if isinstance(cloth, str) else cloth; half = until or frames // 2; n = len(piece.v); sc.frame_start, sc.frame_end = 1, frames; sc.use_gravity = True; sc.gravity = (0, -9.81 * pull, 0)
    o = _object(piece); o.data.vertices.foreach_set('co', (piece.v * BIG).astype(np.float32).ravel()); made = [o]
    if sew is not None: k = len(o.data.edges); o.data.edges.add(len(sew)); o.data.edges.foreach_set('vertices', np.r_[np.array([e.vertices[:] for e in o.data.edges[:k]]).ravel(), np.asarray(sew, int).ravel()].astype(np.int32))
    def group(name, w):
        g = o.vertex_groups.new(name=name); w = np.array([w.get(i, 0.) for i in range(n)]) if isinstance(w, dict) else np.asarray(w, float)
        for x in np.unique(w[w > 0]): g.add([int(i) for i in np.flatnonzero(w == x)], float(x), 'REPLACE')
        return name
    def key(name, places): k = o.shape_key_add(name=name); k.data.foreach_set('co', (np.asarray(places) * BIG).astype(np.float32).ravel()); return k
    if to is not None or flat is not None: o.shape_key_add(name='as it is')
    if to is not None: k = key('to', to); k.value = 0; k.keyframe_insert('value', frame=1); k.value = 1; k.keyframe_insert('value', frame=half)
    c = o.modifiers.new('cloth', 'CLOTH'); s = c.settings; s.quality = quality; s.mass = mass; s.tension_stiffness = s.compression_stiffness = stretch; s.shear_stiffness = stretch / 4; s.bending_stiffness = bend; s.air_damping = 1; s.tension_damping = s.compression_damping = s.shear_damping = 5; s.bending_damping = .5
    if flat is not None: k = key('flat', flat); k.value = 0; s.rest_shape_key = k
    if sew is not None: s.use_sewing_springs = True; s.sewing_force_max = 20
    if hold is not None: s.vertex_group_mass = group('hold', hold); s.pin_stiffness = 10
    if tight is not None: s.vertex_group_shrink = group('tight', tight[0]); s.shrink_max = tight[1]
    s.shrink_min = -loose
    q = c.collision_settings; q.use_collision = True; q.collision_quality = 4; q.distance_min = .012; q.use_self_collision = folds; q.self_distance_min = .010; q.self_friction = 5
    for p, far in [(p, None) for p in on] + list(comes):
        p = closed(p); w = _object(p); w.data.vertices.foreach_set('co', (p.v * BIG).astype(np.float32).ravel()); w.data.update(); made.append(w); w.modifiers.new('solid', 'COLLISION'); w.collision.thickness_outer = .012; w.collision.thickness_inner = .1; w.collision.cloth_friction = friction
        if far is not None: w.location = [x * BIG for x in far]; w.keyframe_insert('location', frame=1); w.location = (0, 0, 0); w.keyframe_insert('location', frame=half)
    c.point_cache.frame_start, c.point_cache.frame_end = 1, frames
    for i in range(1, frames + 1): sc.frame_set(i)
    out = piece.copy(); out.v = _places(o) / BIG; _drop(*made); sc.gravity, sc.use_gravity, sc.frame_start, sc.frame_end = was[:4]; sc.frame_set(was[4]); open_ = '' if sew is None else '; its seams stay open %.1f mm at the most' % (np.linalg.norm(out.v[np.asarray(sew)[:, 0]] - out.v[np.asarray(sew)[:, 1]], axis=1).max() * 1000)
    print(f'  fall {piece.name or "sheet"}: ' + ' x '.join(f'{x * 100:.1f}' for x in out.box()) + f' cm, it was ' + ' x '.join(f'{x * 100:.1f}' for x in piece.box()) + f'; {n} corners, {frames} frames, {time.time() - begun:.0f} s{open_}', flush=True)
    if not np.isfinite(out.v).all() or (out.box() > 2.5 * piece.box().max()).any(): print('  LOOK fall: it flew apart or fell past what should hold it')
    return out


def sight(piece, others=(), rays=48):
    """From each face, what share of the directions before it is open. 0: nobody can ever see it."""
    t = piece.tris(); a = piece.v[t]; c = a.mean(1); n = unit(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])); all_ = Piece().add(piece, *others); tree = BVHTree.FromPolygons(all_.v.tolist(), all_.tris().tolist()); i = np.arange(rays) + .5; z = i / rays; r = np.sqrt(1 - z * z); g = i * 2.39996; d = np.stack([r * np.cos(g), r * np.sin(g), z], 1)
    x = unit(np.cross(n, np.where(np.abs(n[:, 1:2]) < .9, [[0, 1., 0]], [[1., 0, 0]]))); y = np.cross(n, x); out = np.array([sum(tree.ray_cast(Vector(p), Vector(q))[0] is None for q in d @ np.stack([X, Y, N])) / rays for p, X, Y, N in zip(c + n * 2e-4, x, y, n)]); three = piece.f[:, 3] < 0
    w = np.zeros(len(piece.f)); w[:] = out[:len(piece.f)]; w[~three] = np.maximum(w[~three], out[len(piece.f):]); return w


def swaps(few, dense, rows=320, edge=2):
    """Where another piece comes through: what share of each piece, seen from twelve sides, shows something else in the light ones than in the dense ones. A hole counts too: there a face is seen from behind, and only in the light one. Borders are
    not asked: `edge` rays on each side, and a ray goes every size / rows, so what is narrower than about four of them, a cord or a hook, is not judged, and is said. Said aloud: every hole, and another piece when it fills a lump of more than 3 in a thousand."""
    base = {d.name: d.name if any(p.name == d.name for p in few) else next((p.name for p in few if p.name in d.over), d.name) for d in dense}; names = sorted({*base.values(), *(p.name for p in few)}); v = np.concatenate([p.v for p in few]); mid = (v.min(0) + v.max(0)) / 2; r = np.linalg.norm(v - mid, axis=1).max() * 1.02; total, bad, lump = np.zeros(len(names)), np.zeros(len(names)), np.zeros(len(names), int); rays, where = [], {}
    for group, name in ((few, lambda p: p.name), (dense, lambda p: base[p.name])): all_ = Piece().add(*group); t = all_.tris(); rays.append((BVHTree.FromPolygons(all_.v.tolist(), t.tolist()), np.concatenate([np.full(len(p.v), names.index(name(p))) for p in group])[t[:, 0]]))
    for tilt in (-15, 12, 40):
        for yaw in (20, 110, 200, 290):
            a, e = math.radians(yaw), math.radians(tilt); w_ = np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)]); x = np.array([math.cos(a), 0, -math.sin(a)]); y = np.cross(w_, x); g = np.linspace(-r, r, rows); U, V = np.meshgrid(g, g); o = (mid + w_ * r * 2 + U.ravel()[:, None] * x + V.ravel()[:, None] * y).tolist(); d = Vector(-w_); seen, turned = [], []
            for t, who in reversed(rays): q = [t.ray_cast(p, d) for p in o]; h = [x[2] for x in q]; hit = [x[3] or 0 for x in q]; behind = np.array([x[1] is not None and x[1].dot(d) > .05 for x in q]).reshape(rows, rows); turned.append(behind); seen.append(np.array([-1 if i is None else who[i] for i in h]).reshape(rows, rows))
            f, l = seen; hole = turned[1] & ~turned[0]; same = f >= 0
            for s in range(1, edge + 1):
                for ax in (0, 1): same &= (np.roll(f, s, ax) == f) & (np.roll(f, -s, ax) == f)
            for i in range(len(names)): m = same & (f == i); w = m & (l >= 0) & ((l != i) | hole); total[i] += m.sum(); bad[i] += w.sum(); c = w & np.roll(w, 1, 0) & np.roll(w, -1, 0) & np.roll(w, 1, 1) & np.roll(w, -1, 1); lump[i] += c.sum(); [where.setdefault(i, []).append((np.array(o[j]) - w_ * hit[j], 'a face from behind: a hole' if hole.flat[j] else names[l.flat[j]])) for j in np.flatnonzero(c)]
    out = {n: float(b / t) for n, b, t in zip(names, bad, total) if t >= 200}; thin_ = [n for n, t in zip(names, total) if t < 200]
    print(f'  swaps, a ray every {2000 * r / rows:.1f} mm: ' + ', '.join(f'{n} {x * 100:.2f} %' for n, x in out.items()) + ' shows another piece than the dense one; ' + (', '.join(f'LOOK {n}: {k} rays of it in lumps (a hole, or something that comes through), at ' + ' '.join(f'{x:.3f}' for x in np.median([a for a, _ in where[names.index(n)]], 0)) + ': there one sees ' + ', '.join(sorted({b for _, b in where[names.index(n)]})) for n, k, t in zip(names, lump, total) if n in out and k and (k > .003 * t or any('behind' in b for _, b in where[names.index(n)]))) or 'nowhere in a lump') + (f'; too thin to be judged: {", ".join(thin_)}' if thin_ else '')); return out


def light(piece, faces, keep=None, near=(), unseen=True, lift=0., iron=3, hide=None, even=2):
    """
    The same outline with few faces. Its small relief is ironed out first (iron: how often), for that goes into the picture.
    keep    0 to 1 for each corner: where faces are to stay (a joint, a hand; not the rim of a sheet, which comes out jagged); near: the pieces round it, and with unseen=True the faces that nobody can see behind them go
    hide    a mask of corners that go in any case; lift: metres outwards, for what lies over another piece: with few faces the one below would come through
    even    how often its corners are spread more evenly over the dense skin afterwards: a long straight piece in an outline is what the eye finds
    """
    p = piece.copy(); w = np.zeros(len(p.v)) if keep is None else np.asarray(keep, float).copy()
    if hide is not None: gone = np.where(p.f >= 0, np.asarray(hide)[p.f], True).all(1); q = p.v; p = p.without(gone); used = np.zeros(len(q), bool); f = piece.f[~gone]; used[f[f >= 0]] = True; w = w[used]
    p.smooth(iron)
    def thin(p, w, n):
        o = _object(p); o.modifiers.new('t', 'TRIANGULATE'); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1., n / p.count)
        if w.any():                                          # its weight says how freely a place is thinned, and then the whole does not come out as asked: so it is asked again
            g = o.vertex_groups.new(name='thin'); q = np.rint((1 - .8 * np.clip(w, 0, 1)) * 20) / 20; [g.add([int(i) for i in np.flatnonzero(q == x)], float(x), 'REPLACE') for x in np.unique(q)]; d.vertex_group = 'thin'; low, high = 0., min(1., n / p.count)
            for _ in range(9):
                d.ratio = (low + high) / 2; many = _read(o, p).count
                if abs(many - n) < n * .01: break
                low, high = (d.ratio, high) if many < n else (low, d.ratio)
        r = _read(o, p); _drop(o); return r
    if unseen and p.count > faces * 6:
        few = thin(p, w, faces * 6); s = sight(few, near) == 0
        if s.any():                                          # what of the dense one lies nearest to a hidden face is hidden
            tree = BVHTree.FromPolygons(few.v.tolist(), few.tris().tolist()); c = p.v[np.where(p.f >= 0, p.f, p.f[:, :1])].mean(1); gone = np.array([s[tree.find_nearest(Vector(x))[2]] for x in c]) if (few.f[:, 3] < 0).all() else np.zeros(len(c), bool); u = np.zeros(len(p.v), bool); f = p.f[~gone]; u[f[f >= 0]] = True; p = p.without(gone); w = w[u]; print(f'  light {piece.name}: {gone.mean() * 100:.0f} % of it is never seen and goes')
    out = thin(p, w, faces); tree = BVHTree.FromPolygons(p.v.tolist(), p.tris().tolist()) if even else None; rim = np.unique(out.edges(once=True)); free = np.ones(len(out.v)); free[rim] = 0
    for _ in range(even): n = out.normals(); d = out.near(out.v) - out.v; d -= n * (d * n).sum(1, keepdims=True); out.v = np.array([tree.find_nearest(Vector(x))[0] for x in out.v + d * .5 * free[:, None]]) * free[:, None] + out.v * (1 - free[:, None])
    return out.push(lift) if lift else out


# ---------------------------------------------------------------- one sheet for all, and what is baked on it

def corner_normals(piece, sharp=None):
    """For each corner of each triangle: the direction of the light there, smooth over what is round, broken at edges."""
    t = piece.tris(); a = piece.v[t]; raw = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); n = unit(raw); at = t.ravel(); face = np.repeat(np.arange(len(t)), 3); o = np.argsort(at, kind='stable'); s = np.searchsorted(at[o], np.arange(len(piece.v) + 1)); out = np.zeros((len(at), 3)); least = math.cos(math.radians(sharp or piece.sharp))
    for v in range(len(piece.v)): i = o[s[v]:s[v + 1]]; f = face[i]; out[i] = ((n[f] @ n[f].T >= least)[..., None] * raw[f][None]).sum(1)
    return unit(out).reshape(-1, 3, 3)


def _alone(objects):
    bpy.context.view_layer.update()
    for o in bpy.context.view_layer.objects:
        if o: o.select_set(False)
    for o in objects: o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def unfold(pieces, size=1024, gap=4, share=None):
    """
    Lays the light pieces flat, all in one sheet, each with as many dots as it is large (share: {name: 2.} for more of them). A piece is cut where its chart changes, at its
    seams and its sharp edges; one that has neither is cut by Blender as it can. uv: for each corner of each triangle, from 0 to 1, v upwards.
    """
    share = share or {}; objects = []; ops = bpy.ops
    for p in pieces:
        if (p.f[:, 3] >= 0).any(): f = p.f; four = f[:, 3] >= 0; p.chart = None if p.chart is None else np.r_[p.chart, p.chart[four]]; p.f = _faces(p.tris())
        o = _object(p); objects.append(o); m = o.data; m.uv_layers.new(name='uv'); _alone([o])
        if p.chart is not None or p.seam is not None:
            key = lambda e: np.sort(e, 1) @ np.array([len(p.v), 1]); i = np.empty(len(m.edges) * 2, np.int32); m.edges.foreach_get('vertices', i); mine = key(i.reshape(-1, 2)); t = p.f[:, :3]; e = key(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])); f = np.tile(np.arange(len(t)), 3); k = np.argsort(e, kind='stable'); a = p.v[t]; n = unit(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])); cut_ = []
            two = np.flatnonzero(e[k][1:] == e[k][:-1]); A, B = f[k[two]], f[k[two + 1]]; cut_.append(e[k[two]][(n[A] * n[B]).sum(1) < math.cos(math.radians(p.sharp))])
            if p.chart is not None: cut_.append(e[k[two]][np.asarray(p.chart)[A] != np.asarray(p.chart)[B]])
            if p.seam is not None and len(p.seam): cut_.append(key(p.seam))
            m.edges.foreach_set('use_seam', np.isin(mine, np.concatenate(cut_))); ops.object.mode_set(mode='EDIT'); ops.mesh.select_all(action='SELECT'); ops.uv.unwrap(method='ANGLE_BASED', margin=.001)
        else: ops.object.mode_set(mode='EDIT'); ops.mesh.select_all(action='SELECT'); ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.001)
        ops.object.mode_set(mode='OBJECT')
    def read(o): u = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers[0].data.foreach_get('uv', u); return u.reshape(-1, 3, 2).astype(float)
    _alone(objects); ops.object.mode_set(mode='EDIT'); ops.mesh.select_all(action='SELECT'); ops.uv.select_all(action='SELECT'); ops.uv.average_islands_scale(); ops.object.mode_set(mode='OBJECT')
    for p, o in zip(pieces, objects):
        if p.name in share: o.data.uv_layers[0].data.foreach_set('uv', (read(o) * share[p.name]).astype(np.float32).ravel())
    ops.object.mode_set(mode='EDIT'); ops.uv.select_all(action='SELECT'); ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=gap / size, shape_method='CONCAVE'); ops.object.mode_set(mode='OBJECT')
    used = real = 0.
    for p, o in zip(pieces, objects): p.uv = read(o); a = p.uv; b = p.v[p.f[:, :3]]; used += np.abs(np.cross(np.c_[a[:, 1] - a[:, 0], np.zeros(len(a))], np.c_[a[:, 2] - a[:, 0], np.zeros(len(a))])[:, 2]).sum() / 2; real += np.linalg.norm(np.cross(b[:, 1] - b[:, 0], b[:, 2] - b[:, 0]), axis=1).sum() / 2
    _drop(*objects); print(f'  unfold: {used * 100:.0f} % of the sheet is used, {math.sqrt(used / real) * size / 1000:.2f} dots a millimetre'); return pieces


def _tangents(p, normals):
    """The directions in which u and v grow, as every engine works them out (Blender's are those of the standard, mikktspace)."""
    o = _object(p); m = o.data; l = m.uv_layers.new(name='uv'); l.data.foreach_set('uv', p.uv.astype(np.float32).ravel()); m.normals_split_custom_set(normals.reshape(-1, 3).tolist()); m.calc_tangents(uvmap='uv'); t = np.empty(len(m.loops) * 3, np.float32); m.loops.foreach_get('tangent', t); s = np.empty(len(m.loops), np.float32); m.loops.foreach_get('bitangent_sign', s); t = t.reshape(-1, 3, 3).astype(float); _drop(o)
    return t, np.cross(normals, t) * s.reshape(-1, 3, 1)


def openness(pieces, reach=.05, rays=32):
    """How open each corner of each piece lies to the light, 0 to 1, with all of them in their places (Blender's Cycles, on the corners)."""
    sc = bpy.context.scene; hidden = [(o, o.hide_render) for o in sc.objects]; [setattr(o, 'hide_render', True) for o, _ in hidden]; objects = [_object(p) for p in pieces]; was = sc.render.engine, sc.world; sc.render.engine = 'CYCLES'; sc.cycles.samples = rays; sc.world = w = bpy.data.worlds.new('air'); w.light_settings.distance = reach; stuff = bpy.data.materials.new('clay')
    for o in objects: o.data.materials.append(stuff); o.data.color_attributes.new('open', 'FLOAT_COLOR', 'POINT'); o.data.color_attributes.active_color_index = 0
    _alone(objects); bpy.ops.object.bake(type='AO', target='VERTEX_COLORS'); out = []
    for p, o in zip(pieces, objects): c = np.empty(len(p.v) * 4, np.float32); o.data.color_attributes['open'].data.foreach_get('color', c); out.append(np.clip(p.near(c.reshape(-1, 4)[:, 0]) * .5 + c.reshape(-1, 4)[:, 0] * .5, 0, 1))
    _drop(*objects); bpy.data.materials.remove(stuff); sc.render.engine, sc.world = was; bpy.data.worlds.remove(w); [setattr(o, 'hide_render', h) for o, h in hidden]; return out


def _spots(uv, size):
    """Which triangle each dot of the sheet belongs to (-1: none), and its three shares."""
    who = np.full((size, size), -1, np.int32); w = np.zeros((size, size, 3)); q = uv * size - .5
    for i, (a, b, c) in enumerate(q):
        x0, y0 = np.maximum(np.floor(np.min([a, b, c], 0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(np.max([a, b, c], 0)).astype(int), size - 1); d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9 or x1 < x0 or y1 < y0: continue
        x, y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / d; v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / d; s = np.stack([1 - u - v, u, v], -1); ok = s.min(-1) > -1e-6; who[y[ok], x[ok]] = i; w[y[ok], x[ok]] = s[ok]
    return who, w


def bake(pieces, dense, out, size=1024, reach=.008, air=.05, grain=0., fill=8, seed=0):
    """
    What the dense pieces have, seen from the light ones, written in the folder `out`. Each light piece looks only at the dense one of its name and at those that are `over` it
    (thread, a tear, a patch); how open a place is to the light is asked of all of them together. reach: how far, in metres, the dense skin may lie from the light one.
    grain: the finest relief of each matter, which no net can carry, added here dot by dot. 0 when finish.py paints it, for that brings its own; 1 to judge the relief by itself.

    place.npy (size, size, 3) metres; way.npy the outward direction there; lean.npy the same, seen from the skin of the light piece (-1 to 1, as relief pictures want it);
    shade.npy 0 to 1, 1 open; piece.npy 0 nothing, else its number in pieces.json: the light pieces first, then the dense ones that lie over them, so that a patch has a tone of its own.
    Row 0 is the lowest. `fill` dots beyond each border are filled.
    """
    begun = time.time(); os.makedirs(out, exist_ok=True); open_ = openness(dense, air); place, way, lean = (np.zeros((size, size, 3), np.float32) for _ in range(3)); shade = np.ones((size, size), np.float32); number = np.zeros((size, size), np.int16); told = {}; lost = many = 0; above = [d for d in dense if d.over and not any(d.name == p.name for p in pieces)]
    for k, p in enumerate(pieces, 1):
        mine = [(d, a) for d, a in zip(dense, open_) if d.name == p.name or p.name in d.over]; told[str(k)] = {'name': p.name, 'matter': p.matter or next((d.matter for d, _ in mine if d.name == p.name), '')}
        if not mine: raise SystemExit(f'bake: no dense piece is called {p.name!r}, nor lies over it; there are: ' + ', '.join(d.name for d in dense))
        all_ = Piece().add(*(d for d, _ in mine)); t = all_.tris(); N = np.concatenate([d.normals() for d, _ in mine]); S = np.concatenate([a for _, a in mine]); which = np.concatenate([np.full(len(d.v), i) for i, (d, _) in enumerate(mine)]); tree = BVHTree.FromPolygons(all_.v.tolist(), t.tolist())
        who, w = _spots(p.uv, size); y, x = np.nonzero(who >= 0); f = who[y, x]; w = w[y, x]; corner = p.f[f, :3]; mix = lambda a: (a * w[..., None]).sum(1); q = mix(p.v[corner]); cage = unit(mix(p.normals()[corner])); n3 = corner_normals(p); t3, b3 = _tangents(p, n3); n, tx, bx = unit(mix(n3[f])), mix(t3[f]), mix(b3[f])
        hit = np.full(len(q), -1); spot = q.copy(); a, d = (q + cage * reach).tolist(), (-cage).tolist(); far = reach * 2.2; cast, nearest = tree.ray_cast, tree.find_nearest
        for i in range(len(a)):
            r = cast(a[i], d[i], far)
            if r[0] is None: r = nearest(q[i].tolist()); lost += 1
            spot[i] = r[0]; hit[i] = r[2]
        many += len(a); c = t[hit]; A, B, C = all_.v[c[:, 0]], all_.v[c[:, 1]], all_.v[c[:, 2]]; area = np.cross(B - A, C - A); l = np.maximum((area * area).sum(1), 1e-24); u = (np.cross(C - B, spot - B) * area).sum(1) / l; v = (np.cross(A - C, spot - C) * area).sum(1) / l; s = np.clip(np.stack([u, v, 1 - u - v], 1), 0, 1); s /= s.sum(1, keepdims=True)
        o = unit((N[c] * s[..., None]).sum(1)); o = np.where((o * n).sum(1, keepdims=True) < -.2, -o, o)
        if grain:
            e = .7 * math.sqrt(np.linalg.norm(np.cross(*(p.v[p.f[:, j]] - p.v[p.f[:, 0]] for j in (1, 2))), axis=1).sum() / 2 / max(1, len(q))); X = unit(np.cross(o, np.where(np.abs(o[:, 1:2]) < .9, [[0, 1., 0]], [[1., 0, 0]]))); Y = np.cross(o, X)
            for i, (one, _) in enumerate(mine):
                m = which[c[:, 0]] == i; h = MATTER.get(one.matter)
                if h is None or not m.any(): continue
                look = lambda q: h(q, o[m], None, e / .7, seed); z = look(spot[m]); o[m] -= (X[m] * (look(spot[m] + X[m] * e) - z)[:, None] + Y[m] * (look(spot[m] + Y[m] * e) - z)[:, None]) * grain / e
            o = unit(o)
        whose = np.array([len(pieces) + 1 + next(i for i, a in enumerate(above) if a is d) if any(a is d for a in above) else k for d, _ in mine]); place[y, x], way[y, x], shade[y, x], number[y, x] = spot, o, (S[c] * s).sum(1), whose[which[c[:, 0]]]; lean[y, x] = unit(np.stack([(o * tx).sum(1), (o * bx).sum(1), (o * n).sum(1)], 1))
    told.update({str(len(pieces) + 1 + i): {'name': d.name, 'matter': d.matter, 'over': [p.name for p in pieces if p.name in d.over]} for i, d in enumerate(above)})
    for _ in range(fill):                                       # so that no ground is seen through a border when the picture is made small
        empty = number == 0; fresh = np.zeros_like(number)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            m = np.roll(number, (dy, dx), (0, 1)); m[{1: 0, -1: -1}.get(dy, slice(0, 0))] = 0; m[:, {1: 0, -1: -1}.get(dx, slice(0, 0))] = 0; take = empty & (fresh == 0) & (m > 0)
            for z in (place, way, lean, shade): z[take] = np.roll(z, (dy, dx), (0, 1))[take]
            fresh[take] = m[take]
        number = np.where(empty, fresh, number)
    for name, a in (('place', place), ('way', way), ('lean', lean), ('shade', shade), ('piece', number)): np.save(os.path.join(out, name + '.npy'), a)
    with open(os.path.join(out, 'pieces.json'), 'w', encoding='utf-8') as h: json.dump(told, h, ensure_ascii=False, indent=1)
    print(f'  bake: {many} dots of {len(pieces)} pieces at {size}, {lost / max(1, many) * 100:.1f} % found no dense skin straight before them and took the nearest; {time.time() - begun:.0f} s', flush=True)
    if lost > .03 * many: print('  LOOK bake: too many; raise reach, or the light piece does not follow the dense one')
    return out


# ---------------------------------------------------------------- pictures and the file

def png(path, a):
    """Writes an array (rows from below, 1 or 3 channels, 0 to 1) as a picture. Pillow is not in Blender."""
    a = np.asarray(a); a = a[..., None] if a.ndim == 2 else a; b = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)[::-1]; h, w, c = b.shape; up = np.zeros_like(b); up[1:] = b[:-1]; raw = np.c_[np.full((h, 1), 2, np.uint8), (b - up).reshape(h, -1)].tobytes()
    chunk = lambda k, d: struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d))
    with open(path, 'wb') as f: f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, {1: 0, 3: 2, 4: 6}[c], 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))
    return path


def plain(out, tone=(.42, .37, .33)):
    """Pictures of the relief alone, to judge it before it is painted: one tone, the relief, and (shade, roughness, metal)."""
    r = lambda n: np.load(os.path.join(out, n + '.npy')); number = r('piece'); told = json.load(open(os.path.join(out, 'pieces.json'), encoding='utf-8')); m = np.array([(.8, 0.)] + [ROUGH.get(told[str(k)]['matter'], (.8, 0.)) for k in range(1, len(told) + 1)])[number]; at = lambda n: os.path.join(out, n + '.png')
    return {'base': png(at('base'), np.broadcast_to(np.array(tone), (*number.shape, 3))), 'normal': png(at('relief'), np.where(number[..., None] > 0, r('lean'), [0, 0, 1.]) * .5 + .5), 'orm': png(at('orm'), np.dstack([r('shade'), m]))}


def save(path, pieces, pictures=None, sharp=None, double=False):
    """One .glb: each piece by its name, true size, y up, and the pictures they all wear, when there are any: {'base', 'normal', 'orm'} (orm: red shade, green roughness, blue metal)."""
    pictures = {k: v for k, v in (pictures or {}).items() if v and os.path.exists(v)}; blob = bytearray(); doc = {'asset': {'version': '2.0', 'generator': 'game-forge'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(pieces)))}], 'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': [], 'buffers': []}
    def view(raw, target=None): blob.extend(b'\0' * (-len(blob) % 4)); doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(raw), **({'target': target} if target else {})}); blob.extend(raw); return len(doc['bufferViews']) - 1
    def put(a, kind, type_, target, ends=False): doc['accessors'].append({'bufferView': view(a.tobytes(), target), 'componentType': kind, 'count': len(a), 'type': type_, **({'min': a.min(0).tolist(), 'max': a.max(0).tolist()} if ends else {})}); return len(doc['accessors']) - 1
    for i, p in enumerate(pieces):
        t = p.tris(); n = corner_normals(p, sharp).reshape(-1, 3); rows = [t.ravel()[:, None], np.rint(n * 2048)]; uv = None
        if p.uv is not None: uv = p.uv.reshape(-1, 2) * [1, -1] + [0, 1]; rows.append(np.rint(uv * 65536))
        _, first, back = np.unique(np.concatenate(rows, 1).astype(np.int64), axis=0, return_index=True, return_inverse=True); back = back.ravel(); at = {'POSITION': put(p.v[t.ravel()[first]].astype('<f4'), 5126, 'VEC3', 34962, True), 'NORMAL': put(n[first].astype('<f4'), 5126, 'VEC3', 34962)}
        if uv is not None: at['TEXCOORD_0'] = put(uv[first].astype('<f4'), 5126, 'VEC2', 34962)
        small = len(first) < 65535; prim = {'attributes': at, 'indices': put(back.astype('<u2' if small else '<u4'), 5123 if small else 5125, 'SCALAR', 34963), 'material': 0}; doc['meshes'].append({'name': p.name, 'primitives': [prim]}); doc['nodes'].append({'name': p.name, 'mesh': i})
    mat = {'name': 'made', 'pbrMetallicRoughness': {'metallicFactor': 0., 'roughnessFactor': .8}}; pbr = mat['pbrMetallicRoughness']
    if double: mat['doubleSided'] = True
    for name, file in pictures.items():
        raw = open(file, 'rb').read(); doc.setdefault('images', []).append({'name': name, 'bufferView': view(raw), 'mimeType': 'image/png' if raw[:4] == b'\x89PNG' else 'image/webp' if raw[8:12] == b'WEBP' else 'image/jpeg'}); tex = {'source': len(doc['images']) - 1, 'sampler': 0}
        if doc['images'][-1]['mimeType'] == 'image/webp': tex['extensions'] = {'EXT_texture_webp': {'source': tex.pop('source')}}; doc['extensionsUsed'] = doc['extensionsRequired'] = ['EXT_texture_webp']
        doc.setdefault('textures', []).append(tex); k = {'index': len(doc['textures']) - 1}
        if name == 'base': pbr['baseColorTexture'] = k
        elif name == 'normal': mat['normalTexture'] = k
        elif name == 'orm': mat['occlusionTexture'] = k; pbr['metallicRoughnessTexture'] = k; pbr['metallicFactor'] = pbr['roughnessFactor'] = 1.
    if pictures: doc['samplers'] = [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}]
    doc['materials'] = [mat]; blob.extend(b'\0' * (-len(blob) % 4)); doc['buffers'].append({'byteLength': len(blob)}); j = json.dumps(doc, ensure_ascii=False, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'wb') as h: h.write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(blob)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    many = {p.name: p.count for p in pieces}; print(f'  {path}: {os.path.getsize(path)} bytes, {sum(many.values())} triangles, ' + ', '.join(f'{k} {v}' for k, v in many.items())); return path
