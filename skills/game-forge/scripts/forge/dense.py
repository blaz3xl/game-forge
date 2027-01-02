"""
The dense model, the light one that comes from it, and the relief that goes from the first to the second: plain Python with numpy.

Modelled light from the start, a thing is a smooth balloon: the light finds nothing on its skin. So here it is made three times over:
  dense    with everything that is real: folds, thickness, thread, cracks; hundreds of thousands of faces, and nobody counts them
  light    the same outline with a few hundred                                       -> light()
  baked    what the dense one has and the light one lacks, in pictures it wears      -> unfold(), bake(), save()

Metres, y up, the front towards +z. What need not be a net of its own (the muscles of a back, the folds of a shirt that exists already) is told as a field of heights, and bake() takes that too.

    bag = emboss(grow(melt(.02, ball(...), limb(...)), low, high, .003, 'bag', 'leather')); cord = rope(path, .004).called('cord', 'wool')
    few = [light(bag, 1000), rope(path, .004, fine=False).called('cord', 'wool')]
    unfold(few); bake(few, [bag, cord], 'out/relief', heights={'bag': furrow(path, .004, .002)}); save('out/bag.glb', few, plain('out/relief'))
"""
import json
import math
import os
import struct
import time
import zlib
from pathlib import Path

import numpy as np

from . import flat, lighter, rays


def finite(a, what):
    """Every check begins here: what is no number passes all of them, for NaN <= 0 is as false as NaN > 0."""
    if not np.isfinite(a).all(): raise SystemExit(f'{what}: {int((~np.isfinite(a)).sum())} numbers that are no numbers (NaN or endless): somewhere something was divided by nothing. No check can be believed until that is mended')
    return a


def unit(a): a = np.asarray(a, float); return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
def _sum(at, what, n): return np.stack([np.bincount(at, what[:, k], n) for k in range(what.shape[1])], 1)
def _ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


SHARP = 50.                                # degrees from which an edge is an edge, for the light and for the sheet


# ---------------------------------------------------------------- a piece

class Piece:
    """Corners v (n, 3) and faces f (k, 4), of three or four corners (the fourth is then -1). A name, and the matter it is made of."""
    def __init__(self, name='', v=(), f=(), matter='', over=()):
        self.name, self.matter, self.over, self.uv, self.chart, self.seam = name, matter, tuple(over), None, None, None      # chart: a number for each face, seam: pairs of corners; where unfold() may cut
        self.v = np.asarray(v, float).reshape(-1, 3); self.f = _faces(f); self.sharp = SHARP; self.w = None                              # w: (corners, bones), the shares of the bones when it has them already

    def copy(self): q = Piece(self.name, self.v.copy(), self.f.copy(), self.matter, self.over); q.uv, q.chart, q.seam, q.sharp, q.w = self.uv, self.chart, self.seam, self.sharp, self.w; return q
    def called(self, name, matter=None, over=None):
        """Its name, its matter, and the pieces it lies over: thread on a flap is baked into the flap."""
        self.name = name; self.matter = self.matter if matter is None else matter; self.over = self.over if over is None else tuple(over); return self

    def add(self, *others):
        for o in others:
            self.sharp = max(self.sharp, o.sharp); f = o.f.copy(); f[f >= 0] += len(self.v); self.seam = o.seam if not len(self.v) else None if self.seam is None or o.seam is None else np.r_[self.seam, o.seam + len(self.v)]; self.w = o.w if not len(self.v) else None if self.w is None or o.w is None else np.r_[self.w, o.w]; self.v, self.f = np.r_[self.v, o.v], np.r_[self.f, f]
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
        f = self.f[~faces]; used = np.zeros(len(self.v) + 1, bool); used[f] = True; used[-1] = False; new = np.full(len(self.v) + 1, -1); new[np.flatnonzero(used)] = np.arange(used.sum()); q = Piece(self.name, self.v[used[:-1]], new[f], self.matter, self.over); q.sharp = self.sharp; q.w = None if self.w is None else self.w[used[:-1]]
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

    def three(self):
        """The same with faces of three corners only."""
        four = self.f[:, 3] >= 0
        if four.any():
            if self.chart is not None: self.chart = np.r_[self.chart, np.asarray(self.chart)[four]]
            self.f = _faces(self.tris())
        return self

    def finer(self, times=1):
        """Each face in three or four, rounded as Catmull and Clark do it: a cloth of 13,000 corners twice over can carry cracks. Rims stay on their own curve."""
        q = self
        for _ in range(times):
            v, f = q.v, q.f; n, m = len(v), len(f); four = f[:, 3] >= 0; k = np.where(four, 4, 3); pad = np.where(f >= 0, f, 0); mid = (v[pad] * (f >= 0)[..., None]).sum(1) / k[:, None]; who = np.repeat(np.arange(m), 4).reshape(m, 4); nxt = np.where(four[:, None], np.roll(pad, -1, 1), np.stack([f[:, 1], f[:, 2], f[:, 0], f[:, 0]], 1)); on = f >= 0
            a, b, w = pad[on], nxt[on], who[on]; key = np.minimum(a, b) * n + np.maximum(a, b); e, at, c = np.unique(key, return_inverse=True, return_counts=True); at = at.ravel(); i, j = e // n, e % n; half = (v[i] + v[j]) / 2; rim = c == 1; edge = np.where((c == 2)[:, None], (half + _sum(at, mid[w], len(e)) / c[:, None]) / 2, half)
            val = np.maximum(np.bincount(np.r_[i, j], minlength=n), 1)[:, None]; faces = np.maximum(np.bincount(a, minlength=n), 1)[:, None]; F = _sum(a, mid[w], n) / faces; R = (_sum(i, half, n) + _sum(j, half, n)) / val; new = (F + 2 * R + (val - 3) * v) / val; on_rim = np.bincount(np.r_[i[rim], j[rim]], minlength=n); o = on_rim > 0; r_ = (_sum(i[rim], half[rim], n) + _sum(j[rim], half[rim], n)) / np.maximum(on_rim, 1)[:, None]; new[o] = np.where((on_rim == 2)[o, None], (r_[o] + v[o]) / 2, v[o])
            E = np.full((m, 4), -1); E[on] = n + at; last = np.where(four, 3, 2); before = np.where(np.arange(4) == 0, E[np.arange(m), last][:, None], np.roll(E, 1, 1)); o = Piece(q.name, np.r_[new, edge, mid], np.stack([pad[on], E[on], n + len(e) + w, before[on]], 1), q.matter, q.over); o.sharp = q.sharp
            if q.w is not None: o.w = np.r_[q.w, (q.w[i] + q.w[j]) / 2, _sum(np.repeat(np.arange(m), 4)[on.ravel()], q.w[a], m) / k[:, None]]
            q = o
        return q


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
    def __init__(self, piece): self.t = piece.tris(); self.v = piece.v; self.tree = rays.Tree(self.v, self.t); a = self.v[self.t]; self.n = unit(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]))
    def hit(self, a, way): way = unit(way); d, k = self.tree.hit(a, way); return None if k[0] < 0 else (np.asarray(a, float) + way * d[0], self.n[k[0]] * (1 if self.n[k[0]] @ way < 0 else -1))
    def near(self, a): q, k, _ = self.tree.nearest(a); return q[0], self.n[k[0]]
    def front(self, x, y, far=9.): return self.hit((x, y, far), (0, 0, -1))
    def back(self, x, y, far=9.): return self.hit((x, y, -far), (0, 0, 1))
    def lay(self, path, off=0.):
        """A path laid on it, `off` metres outside, and the outward directions there."""
        q, k, _ = self.tree.nearest(path); return q + self.n[k] * off, self.n[k]


def patch(skin, at, across, wide, high, n=40, off=.0012, ragged=.0012, seed=0):
    """A patch that lies on a skin: the grid and its outward directions, for slab(); rim_of() of it is where its stitches go."""
    c, o = skin.near(at); x = unit(np.asarray(across, float) - o * np.dot(across, o)); y = np.cross(o, x); u, v = np.meshgrid(np.linspace(-.5, .5, n), np.linspace(-.5, .5, n)); e = noise(np.stack([u * 20 + seed * 7, v * 20, 0 * u], -1).reshape(-1, 3), 1., 2).reshape(n, n) * ragged * 2
    p = c + x * (u * wide + e * (np.abs(u) > .49))[..., None] + y * (v * high + e * (np.abs(v) > .49))[..., None]; got = [skin.hit(q + o * .05, -o) or skin.near(q) for q in p.reshape(-1, 3)]; g = np.array([q + o * off for q, _ in got]).reshape(n, n, 3); d = np.array([m for _, m in got]).reshape(n, n, 3)
    for _ in range(3): d[1:-1, 1:-1] = unit(d[:-2, 1:-1] + d[2:, 1:-1] + d[1:-1, :-2] + d[1:-1, 2:] + d[1:-1, 1:-1])
    return g, d
def pressed(grid, along=40, deeper=0., across=10, where=1.):
    """A cloth as a grid (rows from below upwards, columns round it, 3): creases that run ACROSS are ironed out, folds that run from above to below stay, and are made `deeper` times
    deeper. For the belt that a load leaves round a sack. where: how much of it each row takes (0 to 1). Ask swaps or your eyes afterwards: folds made much deeper touch each other."""
    g = np.asarray(grid, float); w = np.broadcast_to(np.asarray(where, float).reshape(-1, 1, 1) if np.ndim(where) else where, (len(g), 1, 1)); out = g + (np.stack([soft(g[:, j], along) for j in range(g.shape[1])], 1) - g) * w
    return out + (out - np.stack([soft(r, across, True) for r in out])) * deeper * w


def rim_of(grid): g = np.asarray(grid); return np.concatenate([g[0], g[1:, -1], g[-1, ::-1][1:], g[::-1, 0][1:]])


def dangle(path, on=(), r=.002, heavy=1., steps=260):
    """A cord that hangs from its first place and lies on what is below (on: Skins). One cord, a strap, a chain; cloth is not let fall here, it is shaped from its sheet."""
    p = np.array(path, float); q = p.copy(); l = np.linalg.norm(np.diff(p, axis=0), axis=1)
    for _ in range(steps):
        v = (p - q) * .97; q = p.copy(); p[1:] += v[1:] - [0, 6e-6 * heavy, 0]
        for _ in range(4):
            for o in (0, 1):
                i = np.arange(o, len(p) - 1, 2); d = p[i + 1] - p[i]; k = np.linalg.norm(d, axis=1); w = np.where(i == 0, 1., .5); e = d * ((k - l[i]) / np.maximum(k, 1e-9))[:, None]; p[i] += e * (1 - w)[:, None]; p[i + 1] -= e * w[:, None]
            p[1:-1] += ((p[:-2] + p[2:]) / 2 - p[1:-1]) * .08
        for s in on:
            a, k, _ = s.tree.nearest(p[1:], .05); n = s.n[k]; h = ((p[1:] - a) * n).sum(1); i = np.flatnonzero((k >= 0) & (h < r)); p[i + 1] += n[i] * (r - h[i])[:, None]; q[i + 1] = q[i + 1] * .3 + p[i + 1] * .7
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
    """The skin of a field inside a box, as an even net of four-cornered faces `cell` metres wide: one corner in each cell that the skin goes through."""
    low, high = np.asarray(low, float), np.asarray(high, float); n = np.ceil((high - low) / cell).astype(int) + 1; ax = [low[k] + np.arange(n[k]) * cell for k in range(3)]; d = np.empty(n, np.float32)
    for i, x in enumerate(ax[0]): y, z = np.meshgrid(ax[1], ax[2], indexing='ij'); d[i] = field(np.stack([np.full(y.size, x), y.ravel(), z.ravel()], 1)).reshape(n[1], n[2])
    if min(d[[0, -1]].min(), d[:, [0, -1]].min(), d[:, :, [0, -1]].min()) < 0: print('  LOOK grow: the shape goes out of its box and is cut there')
    s = d < 0; box = [slice(None, -1), slice(1, None)]; many = np.zeros(n - 1, np.int8); corner = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]
    for a, b, c in corner: many += s[box[a], box[b], box[c]]
    at = np.argwhere((many > 0) & (many < 8))
    if not len(at): raise SystemExit('grow: there is nothing in that box')
    who = np.full(n - 1, -1, np.int32); who[tuple(at.T)] = np.arange(len(at)); value = np.stack([d[tuple((at + c).T)] for c in corner], 1).astype(float); place, hits = np.zeros((len(at), 3)), np.zeros(len(at))
    for i, p in enumerate(corner):
        for j, q in enumerate(corner):
            if i < j and sum(a != b for a, b in zip(p, q)) == 1: a, b = value[:, i], value[:, j]; m = (a < 0) != (b < 0); t = a[m] / (a[m] - b[m]); place[m] += np.array(p) + (np.array(q) - p) * t[:, None]; hits[m] += 1
    v = low + (at + place / hits[:, None]) * cell; faces = []
    for k in range(3):                                           # each edge of the grid that the skin crosses is the middle of a face
        u, w = (k + 1) % 3, (k + 2) % 3; lo, hi = ([slice(1, -1)] * 3 for _ in range(2)); lo[k], hi[k] = slice(None, -1), slice(1, None); a, b = s[tuple(lo)], s[tuple(hi)]; e = np.argwhere(a != b); inside = a[tuple(e.T)]; e[:, u] += 1; e[:, w] += 1; q = np.zeros((len(e), 4), np.int64)
        for j, (du, dw) in enumerate(((0, 0), (-1, 0), (-1, -1), (0, -1))): c = e.copy(); c[:, u] += du; c[:, w] += dw; q[:, j] = who[tuple(c.T)]
        faces.append(np.where(inside[:, None], q, q[:, ::-1]))
    f = np.concatenate(faces); return Piece(name, v, f[(f >= 0).all(1)], matter).without(np.zeros(int((f >= 0).all(1).sum()), bool))


# ---------------------------------------------------------------- folds, muscles and seams told as heights: functions of places (n, 3) that give metres outwards

def _line(p, path):
    """How far each place is from a line of places, and how far along it (0 to 1)."""
    q = np.asarray(path, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; best, at = np.full(len(p), np.inf), np.zeros(len(p))
    for a, b, x, y in zip(q, q[1:], s, s[1:]): d = b - a; t = np.clip((p - a) @ d / max(d @ d, 1e-18), 0, 1); l = np.linalg.norm(p - a - t[:, None] * d, axis=1); m = l < best; best = np.where(m, l, best); at = np.where(m, (x + t * (y - x)) / max(s[-1], 1e-9), at)
    return best, at


def ridge(path, wide, high, fade=.25, stray=0., seed=0):
    """A fold, a vein, a tendon: it stands `high` metres out along a path through places, `wide` metres to each side, and dies away over that share of its ends. stray: metres that it wanders."""
    def h(p):
        p = np.asarray(p, float); q = p if not stray else p + np.stack([noise(p, max(wide * 5, .01), 1, seed + k) for k in range(3)], 1) * stray * 1.6; d, t = _line(q, path); return high * np.exp(-(d / wide) ** 2) * (_ease(np.minimum(t, 1 - t) / fade) if fade else 1.)
    return h


def furrow(path, wide, deep, fade=.25, stray=0., seed=0): return ridge(path, wide, -deep, fade, stray, seed)
def fold(path, wide, high, fade=.25, stray=0., seed=0):
    """A fold as cloth has it: a round crest and, beside it, the two hollows from which its cloth came."""
    def h(p): a, b = ridge(path, wide, high, fade, stray, seed)(p), ridge(path, wide * 2.2, high * .45, fade, stray, seed)(p); return a * 1.45 - b
    return h


def swell(at, size, high):
    """A soft hill or, with a height below 0, a hollow. size: one radius, or three."""
    c, r = np.asarray(at, float), np.broadcast_to(np.asarray(size, float), (3,)); return lambda p: high * np.exp(-(((np.asarray(p, float) - c) / r) ** 2).sum(1) ** 1.3)


def flesh(a, b, at, turn, long_, wide, high, ahead=(0, 0, 1), side=(1, 0, 0), reach=None):
    """
    A muscle, or with a height below 0 the hollow beside it, told along a bone and round it: at: its middle from a to b (0 to 1); long_: how much of the bone it takes to each side; turn: 0 ahead, 90 outwards, -90 inwards, 180 behind; wide: degrees to
    each side. side: which way is outwards (-1, 0, 0 on the right). It has no edge: what has an edge is read as a line drawn on the skin. reach: metres from the bone where it ends, so that an arm does not mark the chest beside it.
    """
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; l = np.linalg.norm(d); d = d / l; f = np.asarray(ahead, float); o = np.asarray(side, float); o = np.array([0, 1., 0]) if abs(o @ d) > .92 else o; o = unit(o - d * (o @ d)); f = f - d * (f @ d); f = f - o * (f @ o); f = unit(f); reach = reach or .32 * l

    def h(p):
        q = np.asarray(p, float) - a; t = q @ d / l; r = q - np.outer(q @ d, d); g = (np.degrees(np.arctan2(r @ o, r @ f)) - turn + 180) % 360 - 180
        return high * np.exp(-(((t - at) / long_) ** 2) ** 1.2 - (g / wide) ** 2) * (1 - _ease((np.linalg.norm(r, axis=1) / reach - .8) / .4))
    return h


def muscles(rig, much=1., back=.7):
    """
    A grown body's own relief out of the places of its bones: a START for the one field of heights from which relief and colour both come, soft and wide everywhere. much: 0 a smooth youth, 1 somebody who works, 1.6 a fighter. Add what the sheet has
    (`heights(dense.muscles(rig), dense.ridge(...))`). back: less there, for ribs and back are where drawn lines are seen first: look at them without the relief, and at the relief alone.
    """
    from . import body
    J = lambda role, s=None: np.asarray(body.joint(rig, role, s) if s else body.joint(rig, role), float); hips, neck = J('hips'), J('neck'); L = np.linalg.norm(neck - hips); k = much * L / .52; out = []
    for s, w in (('l', 1.), ('r', -1.)):
        sh, el, ha, th, kn, an = (J(r, s) for r in ('arm', 'fore', 'hand', 'thigh', 'shin', 'foot')); S = (w, 0, 0); add = lambda a, b, *how, **more: out.append(flesh(a, b, *how[:-1], how[-1] * k, side=S, **more))
        for how in ((.12, 75, .24, 70, .0045), (.60, 0, .22, 48, .0045), (.52, 168, .24, 52, .0038), (.42, 92, .14, 26, -.0020)): add(sh, el, *how)
        for how in ((.20, 70, .22, 55, .0036), (.25, -50, .22, 55, .0030), (.30, 150, .22, 50, .0022), (.97, 100, .04, 30, .0022)): add(el, ha, *how)
        for how in ((.50, 0, .33, 34, .0036), (.80, -42, .13, 36, .0042), (.62, 55, .24, 38, .0032), (.40, 180, .28, 55, .0026), (.84, 180, .15, 24, -.0024)): add(th, kn, *how)
        for how in ((0., 0, .10, 32, .0040), (.27, -145, .17, 40, .0046), (.23, 148, .14, 36, .0042), (.88, 142, .11, 24, -.0024), (.88, -142, .11, 24, -.0024), (1., 90, .04, 24, .0026), (.97, -90, .04, 24, .0026)): add(kn, an, *how)
        up = lambda x, y, z=0.: hips + (neck - hips) * y + np.array([x * w, 0, z]) * L                                            # across and up the trunk, in shares of its length
        front, rear = .22 * L, -.20 * L; r = lambda *x: np.array(x) * L
        out += [swell(up(.16, .76) + [0, 0, front], r(.15, .10, .22), .0056 * k), swell(up(.15, .60) + [0, 0, front], r(.15, .085, .20), -.0016 * k), swell(up(.065, .38) + [0, 0, front], r(.055, .24, .20), .0022 * k), swell(up(.15, .36) + [0, 0, front], r(.07, .24, .20), -.0014 * k),
                swell(up(.18, .78) + [0, 0, rear], r(.11, .09, .20), .0038 * k * back), swell(up(.065, .30) + [0, 0, rear], r(.05, .24, .20), .0034 * k * back)]
    return heights(*out, swell(hips + (neck - hips) * .50 + [0, 0, .22 * L], np.array([.055, .36, .20]) * L, -.0018 * k), swell(hips + (neck - hips) * .48 + [0, 0, -.20 * L], np.array([.065, .42, .20]) * L, -.0030 * k * back))


def heights(*fields, only=None):
    """All of them together. only: a function of places that says where they hold, 0 to 1 (the front and not the back, the arm and not the chest)."""
    def h(p):
        out = np.sum([f(p) for f in fields], axis=0); return out if only is None else out * only(p)
    return h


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


# ---------------------------------------------------------------- the light one

def _list(x): return [x] if isinstance(x, Piece) else list(x)


def of(part, bones=None):
    """A piece of a finished model (shape.Part, or what wear.take gives) as a piece here, its seams closed again, with its places in the picture and, with the rig, its shares of the bones: to make a lighter one of it, or to bake on it."""
    v = np.array(part.v, float); _, first, back = np.unique(np.rint(v * 1e5).astype(np.int64), axis=0, return_index=True, return_inverse=True); f = back.ravel()[np.array(part.f, np.int64).reshape(-1, 3)]; p = Piece(part.name, v[first], f); p.sharp = part.crease
    if part.uv: p.uv = np.array(part.uv, float).reshape(-1, 3, 2) * [1, -1] + [0, 1]
    if bones is not None:
        rows = bones.weights(part); w = np.zeros((len(v), len(bones.joints)))
        for i, r in enumerate(rows):
            for j, x in r: w[i, j] += x
        p.w = w[first]
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); p.f = p.f[ok]; p.uv = p.uv[ok] if p.uv is not None else None; return p


def sight(piece, others=(), count=48):
    """From each face, what share of the directions before it is open. 0: nobody can ever see it."""
    t = piece.tris(); a = piece.v[t]; c = a.mean(1); n = unit(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])); all_ = Piece().add(piece, *_list(others)); tree = rays.Tree(all_.v, all_.tris()); i = np.arange(count) + .5; z = i / count; r = np.sqrt(1 - z * z); g = i * 2.39996; d = np.stack([r * np.cos(g), r * np.sin(g), z], 1)
    x = unit(np.cross(n, np.where(np.abs(n[:, 1:2]) < .9, [[0, 1., 0]], [[1., 0, 0]]))); y = np.cross(n, x); ways = (d[None, :, :1] * x[:, None] + d[None, :, 1:2] * y[:, None] + d[None, :, 2:] * n[:, None]).reshape(-1, 3); _, k = tree.hit(np.repeat(c + n * 2e-4, count, 0), ways); out = (k < 0).reshape(-1, count).mean(1); three = piece.f[:, 3] < 0
    w = np.zeros(len(piece.f)); w[:] = out[:len(piece.f)]; w[~three] = np.maximum(w[~three], out[len(piece.f):]); return w


def seen(piece, others=(), views=48, rows=320, margin=0.):
    """Which faces of a piece somebody can see from anywhere, with the others in their places: a mask. It is asked of pictures taken all round, so nothing that shows in one of them is ever lost. margin: metres round what is seen that count too."""
    all_ = Piece().add(piece, *_list(others)); t, v = all_.tris(), all_.v; k = piece.f[:, 3] >= 0; number = np.r_[np.arange(len(piece.f)), np.flatnonzero(k)]; mine = np.full(len(t), -1); n3 = len(piece.f); start = np.zeros(len(t), bool); faces = len(all_.f); four = np.flatnonzero(all_.f[:, 3] >= 0); whole = np.r_[np.arange(faces), four]; mine = np.where(whole < n3, whole, -1); out = np.zeros(n3, bool)
    mid = (v.min(0) + v.max(0)) / 2; r = np.linalg.norm(v - mid, axis=1).max() * 1.01
    for w in rays.around(views):
        right, up, back = rays.eye(math.degrees(math.atan2(w[0], w[2])), math.degrees(math.asin(np.clip(w[1], -1, 1)))); q = np.stack([(v - mid) @ right, (v - mid) @ up], 1) * (rows / 2 / r) + rows / 2; who, _, _ = rays.front(q[t], ((v - mid) @ back)[t], rows, rows); got = mine[np.unique(who[who >= 0])]; out[got[got >= 0]] = True
    l = np.linalg.norm(piece.v[piece.f[:, 0]] - piece.v[piece.f[:, 1]], axis=1).mean(); on = piece.f >= 0
    for _ in range(2 + int(min(60, margin / max(l, 1e-9)))): c = np.zeros(len(piece.v), bool); c[piece.f[out][on[out]]] = True; out = np.where(on, c[piece.f], False).any(1)
    return out


def swaps(few, dense, rows=320, edge=2):
    """
    Where another piece comes through: what share of each piece, seen from twelve sides, shows something else in the light ones than in the dense ones. A hole counts too: there a face is seen from behind, and only
    in the light one. few, dense: lists of pieces (one alone may be given without its list). Borders are not asked: `edge` dots on each side, and a dot is size / rows, so what is narrower than about four of them,
    a cord or a hook, is not judged, and is said. Said aloud: every hole, and another piece when it fills a lump of more than 3 in a thousand.
    """
    few, dense = _list(few), _list(dense); base = {d.name: d.name if any(p.name == d.name for p in few) else next((p.name for p in few if p.name in d.over), d.name) for d in dense}; names = sorted({*base.values(), *(p.name for p in few)}); v = np.concatenate([p.v for p in few]); mid = (v.min(0) + v.max(0)) / 2; r = np.linalg.norm(v - mid, axis=1).max() * 1.02
    total, bad, lump, asked, where = np.zeros(len(names)), np.zeros(len(names)), np.zeros(len(names), int), [], {}
    for group, name in ((few, lambda p: p.name), (dense, lambda p: base[p.name])): all_ = Piece().add(*group); t = all_.tris(); a = all_.v[t]; asked.append((all_.v, t, np.concatenate([np.full(len(p.v), names.index(name(p))) for p in group])[t[:, 0]], unit(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]))))
    for tilt in (-15, 12, 40):
        for yaw in (20, 110, 200, 290):
            x, y, w_ = rays.eye(yaw, tilt); pic = []
            for V, t, who, n in reversed(asked): q = np.stack([(V - mid) @ x, (V - mid) @ y], 1) * (rows / 2 / r) + rows / 2; k, _, deep = rays.front(q[t], ((V - mid) @ w_)[t], rows, rows); pic.append((np.where(k < 0, -1, who[k]), (k >= 0) & (n[k] @ w_ < -.05), deep))
            (f, was, _), (l, turned, deep) = pic; hole = turned & ~was; same = f >= 0
            for s in range(1, edge + 1):
                for ax in (0, 1): same &= (np.roll(f, s, ax) == f) & (np.roll(f, -s, ax) == f)
            for i in range(len(names)):
                m = same & (f == i); w = m & (l >= 0) & ((l != i) | hole); total[i] += m.sum(); bad[i] += w.sum(); c = w & np.roll(w, 1, 0) & np.roll(w, -1, 0) & np.roll(w, 1, 1) & np.roll(w, -1, 1); lump[i] += c.sum()
                for a, b in np.argwhere(c): where.setdefault(i, []).append((mid + x * (b - rows / 2) * 2 * r / rows + y * (a - rows / 2) * 2 * r / rows + w_ * deep[a, b], 'a face from behind: a hole' if hole[a, b] else names[l[a, b]]))
    out = {n: float(b / t) for n, b, t in zip(names, bad, total) if t >= 200}; thin_ = [n for n, t in zip(names, total) if t < 200]; loud = []
    for i, (n, k, t) in enumerate(zip(names, lump, total)):
        if n in out and k and (k > .003 * t or any('behind' in b for _, b in where[i])): loud.append(f'LOOK {n}: {k} dots of it in lumps (a hole, or something that comes through), at ' + ' '.join(f'{x:.3f}' for x in np.median([a for a, _ in where[i]], 0)) + ': there one sees ' + ', '.join(sorted({b for _, b in where[i]})))
    print(f'  swaps, a dot every {2000 * r / rows:.1f} mm: ' + ', '.join(f'{n} {x * 100:.2f} %' for n, x in out.items()) + ' shows another piece than the dense one; ' + (', '.join(loud) or 'nowhere in a lump') + (f'; too thin to be judged: {", ".join(thin_)}' if thin_ else '')); return out


def light(piece, faces, keep=None, near=(), unseen=False, lift=0., iron=3, hide=None, even=2):
    """
    The same outline with few faces. Its small relief is ironed out first (iron: how often), for that goes into the picture. Its places in a picture, its seams and its shares of the bones (w) stay as they were.
    keep    0 to 1 for each corner: where faces are to stay (a joint, a hand; not the rim of a sheet, which comes out jagged)
    unseen  True: what nobody can see from anywhere goes first, with the pieces `near` in their places. Only for what lies always as it lies now: what moves shows its inner side
    hide    a mask of corners that go in any case; lift: metres outwards, for what lies over another piece: with few faces the one below would come through
    even    how often its corners are spread more evenly over the dense skin afterwards: a long straight piece in an outline is what the eye finds. Not done to what has a picture already
    """
    finite(piece.v, piece.name or 'a piece'); p = piece.copy(); w = np.zeros(len(p.v)) if keep is None else np.asarray(keep, float); gone = np.zeros(len(p.f), bool)
    if hide is not None: gone |= np.where(p.f >= 0, np.asarray(hide)[p.f], True).all(1)
    if unseen:
        a = p.v[p.tris()]; area = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1).sum() / 2; s = seen(p, near, margin=1.5 * math.sqrt(2 * area / max(faces, 1))); gone |= ~s
        if (~s).any(): print(f'  light {piece.name}: {(~s).mean() * 100:.0f} % of it is never seen and goes')
    if gone.any(): used = np.zeros(len(p.v), bool); f = p.f[~gone]; used[f[f >= 0]] = True; w = w[used]; p = p.without(gone)
    p.three()
    if iron: p.smooth(iron)
    at, f, uv, was = lighter.collapse(p.v, p.f[:, :3], faces, p.uv, p.w, 1 + 24 * np.clip(w, 0, 1) ** 2, p.seam, p.chart); out = Piece(p.name, p.v[at], f, p.matter, p.over); out.sharp = p.sharp; out.uv = uv; out.w = None if p.w is None else p.w[at]; out.chart = None if p.chart is None else np.asarray(p.chart)[was]
    if p.seam is not None: new = np.full(len(p.v), -1); new[at] = np.arange(len(at)); out.seam = _kept(p, out, new)
    if even and uv is None:
        tree = rays.Tree(p.v, p.tris()); free = np.ones(len(out.v)); free[np.unique(out.edges(once=True))] = 0
        if out.seam is not None and len(out.seam): free[np.unique(out.seam)] = 0
        for _ in range(even): n = out.normals(); d = out.near(out.v) - out.v; d -= n * (d * n).sum(1, keepdims=True); out.v = np.where(free[:, None] > 0, tree.nearest(out.v + d * .5)[0], out.v)
    return out.push(lift) if lift else out


def _kept(p, out, new):
    """The seam of a piece after corners of it went: from each corner that stayed along the old seam to the next one."""
    near = {}
    for a, b in np.asarray(p.seam).tolist(): near.setdefault(a, set()).add(b); near.setdefault(b, set()).add(a)
    have = {tuple(e) for e in np.sort(out.edges(), 1).tolist()}; got = set()
    for a in near:
        if new[a] < 0: continue
        for b in near[a]:
            last, now = a, b
            for _ in range(len(near)):
                if new[now] >= 0 or len(near[now]) != 2: break
                last, now = now, next(x for x in near[now] if x != last)
            e = tuple(sorted((int(new[a]), int(new[now]))))
            if new[now] >= 0 and e in have: got.add(e)
    return np.array(sorted(got), np.int64).reshape(-1, 2)


# ---------------------------------------------------------------- one sheet for all, and what is baked on it

def corner_normals(piece, sharp=None):
    """For each corner of each triangle: the direction of the light there, smooth over what is round, broken at edges."""
    t = piece.tris(); a = piece.v[t]; raw = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); n = unit(raw); at = t.ravel(); face = np.repeat(np.arange(len(t)), 3); o = np.argsort(at, kind='stable'); many = np.bincount(at, minlength=len(piece.v)); first = np.cumsum(many) - many; least = math.cos(math.radians(sharp or piece.sharp)); out = np.zeros((len(at), 3))
    for i in range(0, len(at), 400_000):                          # every corner asks the faces round its place whether they go on smoothly from its own
        mine = np.arange(i, min(len(at), i + 400_000)); m = many[at[mine]]; who = np.repeat(mine, m); k = np.arange(m.sum()) - np.repeat(np.cumsum(m) - m, m) + np.repeat(first[at[mine]], m); g = face[o[k]]; ok = (n[g] * n[face[who]]).sum(1) >= least; out[mine] = _sum(who[ok] - i, raw[g[ok]], len(mine))
    return unit(out).reshape(-1, 3, 3)


def unfold(pieces, size=1024, gap=4, share=None, hidden=None):
    """
    Lays the light pieces flat, all in one sheet, each with as many dots as it is large (share: {name: 2.} for more of them). A piece is cut where its chart changes, at its seams and at its sharp edges; what
    is still closed, folds over itself or would stretch is cut again by itself, where it turns most and, with hidden=True, rather where nobody looks. Its own seams are better: flat.route() finds the line between
    two or three places that you name. uv: for each corner of each triangle, from 0 to 1, v upwards.
    """
    pieces = _list(pieces); share = share or {}; laid, whose = [], []
    for p in pieces:
        p.three(); t = p.f[:, :3]; a = finite(p.v, p.name or 'a piece')[t]; n = unit(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])); A, B, i, j = flat.beside(t, len(p.v)); cut_ = [np.zeros((0, 2), np.int64)]; m = (n[A] * n[B]).sum(1) < math.cos(math.radians(p.sharp)); cut_.append(np.stack([i[m], j[m]], 1))
        if p.chart is not None: m = np.asarray(p.chart)[A] != np.asarray(p.chart)[B]; cut_.append(np.stack([i[m], j[m]], 1))
        if p.seam is not None and len(p.seam): cut_.append(np.asarray(p.seam))
        dark = None if not hidden else 1 - np.clip(sight(p, [q for q in pieces if q is not p]) * 1.5, 0, 1); got = flat.charts(p.v, t, np.concatenate(cut_), dark); k = share.get(p.name, 1.); laid += [u * k for _, u in got]; whose += [(p, f) for f, _ in got]; p.uv = np.zeros((len(t), 3, 2))
    placed, scale = flat.pack(laid, size, gap); used = real = 0.
    for (p, f), u in zip(whose, placed): p.uv[f] = u
    for p in pieces: a, b = p.uv, p.v[p.f[:, :3]]; e, g = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]; used += np.abs(e[:, 0] * g[:, 1] - e[:, 1] * g[:, 0]).sum() / 2; real += np.linalg.norm(np.cross(b[:, 1] - b[:, 0], b[:, 2] - b[:, 0]), axis=1).sum() / 2
    print(f'  unfold: {len(laid)} charts, {used * 100:.0f} % of the sheet is used, {math.sqrt(used / real) * size / 1000:.2f} dots a millimetre'); return pieces


def _tangents(p, normals):
    """
    The directions in which u and v grow, at each corner of each triangle, as the file's standard says that every reader works them out (mikktspace): the face's own, brought square to the corner's
    direction of the light, and shared by the corners that have the same place, light, picture and hand.
    """
    t = p.f[:, :3]; a, u = p.v[t], p.uv; e, f = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]; g, h = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; det = g[:, 0] * h[:, 1] - g[:, 1] * h[:, 0]; hand = np.where(det < 0, -1., 1.); T = unit((e * h[:, 1:] - f * g[:, 1:]) * hand[:, None]); T = np.repeat(T[:, None], 3, 1); T = unit(T - normals * (T * normals).sum(-1, keepdims=True))
    way = [unit(a[:, (k + 1) % 3] - a[:, k]) for k in range(3)]; angle = np.stack([np.arccos(np.clip(-(way[k] * way[(k + 2) % 3]).sum(1), -1, 1)) for k in range(3)], 1)
    key = np.concatenate([t.reshape(-1, 1), np.rint(normals.reshape(-1, 3) * 2048), np.rint(u.reshape(-1, 2) * 65536), np.repeat(hand, 3)[:, None]], 1).astype(np.int64); _, back = np.unique(key, axis=0, return_inverse=True); back = back.ravel(); all_ = _sum(back, T.reshape(-1, 3) * angle.reshape(-1, 1), back.max() + 1)[back].reshape(-1, 3, 3); T = unit(all_ - normals * (all_ * normals).sum(-1, keepdims=True)); return T, np.cross(normals, T) * hand[:, None, None]


def openness(pieces, reach=.05, ways=48, at=None):
    """
    How open each corner of each piece lies to the light, 0 to 1, with all of them in their places: what stands over it within `reach` metres, from `ways` sides. at: other places instead, [(places, outward directions)].
    The skin is strewn with points; for each side they are put in columns, and each place asks whether the next point over it in its column is near.
    """
    pieces = _list(pieces); ask = at or [(p.v, p.normals()) for p in pieces]; P, N = np.concatenate([a for a, _ in ask]), np.concatenate([n for _, n in ask]); all_ = Piece().add(*pieces); t = all_.tris(); a = all_.v[t]; e = np.linalg.norm(a - np.roll(a, 1, 1), axis=2).max(1); cell = float(np.clip(np.median(e), reach / 40, reach / 6)); S = [all_.v]
    for k in np.unique(np.minimum(np.ceil(e / cell), 400).astype(int)):                 # large faces get points of their own, one for each cell
        m = np.minimum(np.ceil(e / cell), 400).astype(int) == k; i, j = (x.ravel() for x in np.meshgrid(np.arange(k), np.arange(k))); ok = i + j < k; s = np.stack([i[ok] + 1 / 3, j[ok] + 1 / 3], 1) / k; S.append((a[m][:, None, 0] + s[None, :, :1] * (a[m][:, None, 1] - a[m][:, None, 0]) + s[None, :, 1:] * (a[m][:, None, 2] - a[m][:, None, 0])).reshape(-1, 3))
    S = np.concatenate(S).astype(np.float32); low = np.minimum(S.min(0), P.min(0)) - cell; total, got = np.zeros(len(P)), np.zeros(len(P))
    for d in rays.around(ways):
        c = N @ d; m = np.flatnonzero(c > .15)
        if not len(m): continue
        x = unit(np.cross(d, [0, 1., 0] if abs(d[1]) < .9 else [1., 0, 0])); y = np.cross(d, x); column = lambda q: np.floor((q - low) @ np.stack([x, y], 1) / cell).astype(np.int64) @ np.array([1 << 21, 1]); deep = 4 * (np.linalg.norm(S.max(0) - low) + reach); key = column(S) * deep + (S - low) @ d; key.sort()
        q = P[m]; k = column(q) * deep + (q - low) @ d; up = cell * (1.2 + np.sqrt(1 - np.minimum(c[m], 1) ** 2) / c[m]) + 1e-4; i = np.searchsorted(key, k + up); near = (i < len(key)) & (key[np.minimum(i, len(key) - 1)] < k + np.maximum(reach, up)); total[m] += c[m]; got[m] += c[m] * ~near
    out = np.split(np.clip(got / np.maximum(total, 1e-9), 0, 1), np.cumsum([len(a) for a, _ in ask])[:-1]); return out if at else [np.clip(p.near(o) * .5 + o * .5, 0, 1) for p, o in zip(pieces, out)]


def _told(o, T, B, N):
    """A direction in the axes of the picture, so that a reader who adds those axes up gets it back: between two corners they are not quite square to each other."""
    d = (T * np.cross(B, N)).sum(1); d = np.where(np.abs(d) < .05, 1., d); l = np.stack([(o * np.cross(B, N)).sum(1) / d, (o * np.cross(N, T)).sum(1) / d, (o * np.cross(T, B)).sum(1) / d], 1); l[:, 2] = np.maximum(l[:, 2], .02); return unit(l)


def _share(what, name, *at):
    """What a word of bake() says for a piece: a function of places for all, or {name: function}."""
    f = what.get(name) if isinstance(what, dict) else what; return None if f is None else f(*at)


def bake(pieces, dense, out, size=1024, reach=.008, air=.05, grain=0., fill=8, seed=0, heights=None, bare=None):
    """
    What the dense pieces have, seen from the light ones, written in the folder `out`. Each light piece looks only at the dense one of its name and at those that are `over` it
    (thread, a tear, a patch); how open a place is to the light is asked of all of them together. reach: how far, in metres, the dense skin may lie from the light one.
    heights: {name: a function of places (n, 3) that gives metres outwards}, or one function for all: relief that no net carries. A piece that has heights needs no dense one.
    bare: the same, 0 to 1: where there is NO relief (the neck that has to meet a painted head, a border that two pieces share): there the light one's own skin stays.
    dense: None when there is none at all: the pictures of a thing that is smooth, for finish.py and over.py to paint on.
    grain: the finest relief of each matter, which no net can carry, added here dot by dot. 0 when finish.py paints it, for that brings its own; 1 to judge the relief by itself.

    place.npy (size, size, 3) metres; way.npy the outward direction there; lean.npy the same, seen from the skin of the light piece, in the axes of the picture (-1 to 1, as relief pictures want it);
    shade.npy 0 to 1, 1 open; piece.npy 0 nothing, else its number in pieces.json: the light pieces first, then the dense ones that lie over them, so that a patch has a tone of its own.
    Row 0 is the lowest. `fill` dots beyond each border are filled.
    """
    pieces, dense = _list(pieces), _list(dense or ()); begun = time.time(); os.makedirs(out, exist_ok=True); place, way, lean = (np.zeros((size, size, 3), np.float32) for _ in range(3)); shade = np.ones((size, size), np.float32); number = np.zeros((size, size), np.int16); told = {}; lost = many = 0; above = [d for d in dense if d.over and not any(d.name == p.name for p in pieces)]
    told_of = lambda p: any(d.name == p.name for d in dense); all_in = dense + [p for p in pieces if not told_of(p)]; open_ = openness(all_in, air)
    for k, p in enumerate(pieces, 1):
        if p.uv is None: raise SystemExit(f'bake: {p.name!r} has no place in the picture yet: unfold() first')
        mine = [(d, a) for d, a in zip(all_in, open_) if d is p or d.name == p.name or p.name in d.over]; has = told_of(p); told[str(k)] = {'name': p.name, 'matter': p.matter or next((d.matter for d, _ in mine if d.name == p.name), '')}; p.three()
        if dense and not has and heights is None: raise SystemExit(f'bake: no dense piece is called {p.name!r}, and it has no heights; there are: ' + ', '.join(d.name for d in dense))
        f, y, x, w = _spots(p.uv, size); corner = p.f[f, :3]; mix = lambda a: (a * w[..., None]).sum(1); q = mix(p.v[corner]); cage = unit(mix(p.normals()[corner])); n3 = corner_normals(p); t3, b3 = _tangents(p, n3); n, tx, bx = unit(mix(n3[f])), mix(t3[f]), mix(b3[f]); dot_ = math.sqrt(np.linalg.norm(np.cross(*(p.v[p.f[:, j]] - p.v[p.f[:, 0]] for j in (1, 2))), axis=1).sum() / 2 / max(1, len(q))); many += len(q)
        if has or len(mine) > 1:
            all_ = Piece().add(*(d for d, _ in mine)); t = all_.tris(); N = np.concatenate([n_ if d is not p else d.normals() for d, _ in mine for n_ in (d.normals(),)]); S = np.concatenate([a for _, a in mine]); which = np.concatenate([np.full(len(d.v), i) for i, (d, _) in enumerate(mine)]); tree = rays.Tree(all_.v, t)
            far, hit = tree.hit(q + cage * reach, -cage, reach * 2.2, front=True); spot = q + cage * (reach - np.where(np.isfinite(far), far, 0))[:, None]; m = np.flatnonzero(hit < 0); lost += len(m)
            if len(m): spot[m], hit[m], _ = tree.nearest(q[m])
            c = t[hit]; A, B, C = all_.v[c[:, 0]], all_.v[c[:, 1]], all_.v[c[:, 2]]; area = np.cross(B - A, C - A); l = np.maximum((area * area).sum(1), 1e-24); u = (np.cross(C - B, spot - B) * area).sum(1) / l; v = (np.cross(A - C, spot - C) * area).sum(1) / l; s = np.clip(np.stack([u, v, 1 - u - v], 1), 0, 1); s /= s.sum(1, keepdims=True)
            o = unit((N[c] * s[..., None]).sum(1)); o = np.where((o * n).sum(1, keepdims=True) < -.2, -o, o); own = which[c[:, 0]] == next((i for i, (d, _) in enumerate(mine) if d is p), -1); o[own] = n[own]; dark = (S[c] * s).sum(1); which = which[c[:, 0]]
        else: spot, o, dark, which = q.copy(), n.copy(), (mine[0][1][corner] * w).sum(1), np.zeros(len(q), int)
        high = heights.get(p.name) if isinstance(heights, dict) else heights
        if high is not None:
            on = np.array([d.name == p.name for d, _ in mine])[which]; h, o[on], hollow = _raised(high, spot[on], o[on], dot_); dark[on] *= hollow; spot[on] += n[on] * h[:, None]
        if grain:
            for i, (one, _) in enumerate(mine):
                m = which == i; h = MATTER.get(one.matter)
                if h is None or not m.any(): continue
                e = .7 * dot_; X, Y = _across(o[m]); look = lambda q: h(q, o[m], None, dot_, seed); z = look(spot[m]); o[m] = unit(o[m] - (X * (look(spot[m] + X * e) - z)[:, None] + Y * (look(spot[m] + Y * e) - z)[:, None]) * grain / e)
        none = _share(bare, p.name, q)
        if none is not None: none = np.clip(none, 0, 1)[:, None]; o = unit(o * (1 - none) + n * none); spot = spot * (1 - none) + q * none
        whose = np.array([len(pieces) + 1 + next(i for i, a in enumerate(above) if a is d) if any(a is d for a in above) else k for d, _ in mine]); place[y, x], way[y, x], shade[y, x], number[y, x] = spot, o, dark, whose[which]; lean[y, x] = _told(o, unit(tx), unit(bx), n)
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


def _across(n): x = unit(np.cross(n, np.where(np.abs(n[:, 1:2]) < .9, [[0, 1., 0]], [[1., 0, 0]]))); return x, np.cross(n, x)


def _raised(high, p, n, dot_, steep=1.5):
    """A field of heights on a skin: how high it is at each place, which way the raised skin looks there, and how open it is. Asked at the places themselves and not in the picture: so no border of it is seen."""
    X, Y = _across(n); e = .6 * dot_; h = np.asarray(high(p), float); a, b = ((high(p + Z * e) - high(p - Z * e)) / (2 * e) for Z in (X, Y)); k = np.minimum(1, steep / np.maximum(np.hypot(a, b), 1e-9)); o = unit(n - X * (a * k)[:, None] - Y * (b * k)[:, None]); deep = np.zeros(len(p))
    for r in (max(.002, 2 * dot_), max(.008, 5 * dot_)):
        up = np.mean([np.maximum(high(p + (X * math.cos(t) + Y * math.sin(t)) * r) - h, 0) for t in np.arange(6) * math.tau / 6], axis=0) / r; deep = np.maximum(deep, up)
    return h, o, 1 / (1 + 2.2 * deep)


def _spots(uv, size):
    """Every dot of the sheet that a triangle covers, once: (triangle, row, column, the shares of its corners)."""
    who, w = np.full(size * size, -1, np.int64), np.zeros((size * size, 3))
    for t, x, y, s in rays.dots(np.asarray(uv) * size - .5, size, size): at = y * size + x; who[at] = t; w[at] = s
    at = np.flatnonzero(who >= 0); return who[at], at // size, at % size, w[at]


# ---------------------------------------------------------------- pictures and the file

def png(path, a):
    """Writes an array (rows from below, 1 or 3 channels, 0 to 1) as a picture."""
    a = np.asarray(a); a = a[..., None] if a.ndim == 2 else a; b = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)[::-1]; h, w, c = b.shape; up = np.zeros_like(b); up[1:] = b[:-1]; raw = np.c_[np.full((h, 1), 2, np.uint8), (b - up).reshape(h, -1)].tobytes()
    chunk = lambda k, d: struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d))
    with open(path, 'wb') as f: f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, {1: 0, 3: 2, 4: 6}[c], 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))
    return path


def plain(out, tone=(.60, .56, .52)):
    """Pictures of the relief alone, to judge it before it is painted: one tone, the relief, and (shade, roughness, metal)."""
    r = lambda n: np.load(os.path.join(out, n + '.npy')); number = r('piece'); told = json.loads(Path(out, 'pieces.json').read_text(encoding='utf-8')); m = np.array([(.8, 0.)] + [ROUGH.get(told[str(k)]['matter'], (.8, 0.)) for k in range(1, len(told) + 1)])[number]; at = lambda n: os.path.join(out, n + '.png')
    return {'base': png(at('base'), np.broadcast_to(np.array(tone), (*number.shape, 3))), 'normal': png(at('relief'), np.where(number[..., None] > 0, r('lean'), [0, 0, 1.]) * .5 + .5), 'orm': png(at('orm'), np.dstack([r('shade'), m]))}


SAME = {'colour': 'base', 'worn': 'orm'}          # the names that finish.py gives to the same three pictures


def corners(p, sharp=None):
    """A piece as a file wants it, split where the light or the picture breaks: places, outward directions, places in the picture (v downwards) or None, triangles, and which corner of the piece each one was."""
    t = p.tris(); n = corner_normals(p, sharp).reshape(-1, 3); rows = [t.ravel()[:, None], np.rint(n * 2048)]; uv = None
    if p.uv is not None: uv = p.uv.reshape(-1, 2) * [1, -1] + [0, 1]; rows.append(np.rint(uv * 65536))
    _, first, back = np.unique(np.concatenate(rows, 1).astype(np.int64), axis=0, return_index=True, return_inverse=True); of = t.ravel()[first]; return p.v[of], n[first], None if uv is None else uv[first], back.reshape(-1, 3), of


def save(path, pieces, pictures=None, sharp=None, double=False):
    """One .glb: each piece by its name, true size, y up, and the pictures they all wear, when there are any: what plain() gives, or Finish.save(). A piece of its own may be given instead of a list."""
    pieces = _list(pieces); pictures = {SAME.get(k, k): v for k, v in (pictures or {}).items() if v and os.path.exists(v)}; blob = bytearray(); doc = {'asset': {'version': '2.0', 'generator': 'game-forge'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(pieces)))}], 'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': [], 'buffers': []}
    def view(raw, target=None): blob.extend(b'\0' * (-len(blob) % 4)); doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(raw), **({'target': target} if target else {})}); blob.extend(raw); return len(doc['bufferViews']) - 1
    def put(a, kind, type_, target, ends=False): doc['accessors'].append({'bufferView': view(a.tobytes(), target), 'componentType': kind, 'count': len(a), 'type': type_, **({'min': a.min(0).tolist(), 'max': a.max(0).tolist()} if ends else {})}); return len(doc['accessors']) - 1
    for i, p in enumerate(pieces):
        finite(p.v, p.name or 'a piece'); v, n, uv, back, _ = corners(p, sharp); back = back.ravel(); at = {'POSITION': put(v.astype('<f4'), 5126, 'VEC3', 34962, True), 'NORMAL': put(n.astype('<f4'), 5126, 'VEC3', 34962)}
        if uv is not None: at['TEXCOORD_0'] = put(finite(uv, p.name or 'a piece').astype('<f4'), 5126, 'VEC2', 34962)
        small = len(v) < 65535; prim = {'attributes': at, 'indices': put(back.astype('<u2' if small else '<u4'), 5123 if small else 5125, 'SCALAR', 34963), 'material': 0}; doc['meshes'].append({'name': p.name, 'primitives': [prim]}); doc['nodes'].append({'name': p.name, 'mesh': i})
    mat = {'name': 'made', 'pbrMetallicRoughness': {'metallicFactor': 0., 'roughnessFactor': .8}}; pbr = mat['pbrMetallicRoughness']
    if double: mat['doubleSided'] = True
    for name, file in pictures.items():
        raw = Path(file).read_bytes(); doc.setdefault('images', []).append({'name': name, 'bufferView': view(raw), 'mimeType': 'image/png' if raw[:4] == b'\x89PNG' else 'image/webp' if raw[8:12] == b'WEBP' else 'image/jpeg'}); tex = {'source': len(doc['images']) - 1, 'sampler': 0}
        if doc['images'][-1]['mimeType'] == 'image/webp': tex['extensions'] = {'EXT_texture_webp': {'source': tex.pop('source')}}; doc['extensionsUsed'] = doc['extensionsRequired'] = ['EXT_texture_webp']
        doc.setdefault('textures', []).append(tex); k = {'index': len(doc['textures']) - 1}
        if name == 'base': pbr['baseColorTexture'] = k
        elif name == 'normal': mat['normalTexture'] = k
        elif name == 'orm': mat['occlusionTexture'] = k; pbr['metallicRoughnessTexture'] = k; pbr['metallicFactor'] = pbr['roughnessFactor'] = 1.
    if pictures: doc['samplers'] = [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}]
    doc['materials'] = [mat]; blob.extend(b'\0' * (-len(blob) % 4)); doc['buffers'].append({'byteLength': len(blob)}); j = json.dumps(doc, ensure_ascii=False, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'wb') as h: h.write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(blob)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    many = {p.name: p.count for p in pieces}; print(f'  {path}: {os.path.getsize(path)} bytes, {sum(many.values())} triangles, ' + ', '.join(f'{k} {v}' for k, v in many.items())); return path
