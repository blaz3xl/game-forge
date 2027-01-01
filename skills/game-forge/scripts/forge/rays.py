"""
Rays, nearest places and flat drawings of large nets, with numpy alone: what the dense model is asked when it is baked, thinned and compared.

    t = Tree(v, tris); far, which = t.hit(starts, ways, 1.); places, which, far = t.nearest(points)
    for which, x, y, share in dots(corners_in_dots, wide, high): ...                 # every dot that each triangle covers

Triangles are put in the order of a curve that fills space and boxed by eights; all rays go down together, a level at a time.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np

AWAY, FEW, MANY = 9e9, 4, 8                     # where empty boxes lie; triangles in the smallest box; boxes in the next larger one
HANDS = 4                                       # how many parts of the work go on at once


def _rows(a, b): return (a * b).sum(-1)


def _curve(p, low, size):
    """The number of each place along a curve that fills the box: neighbours on it are neighbours in space."""
    q = np.clip((p - low) / size * 1023, 0, 1023).astype(np.int64); out = np.zeros(len(p), np.int64)
    for k in range(3):
        x = q[:, k]
        for s, m in ((16, 0x30000FF), (8, 0x300F00F), (4, 0x30C30C3), (2, 0x9249249)): x = (x | x << s) & m
        out |= x << k
    return out


class _Much(Exception): pass


def _parts(ask, n, many):
    """Does a large question in parts, a few at once, and joins the answers. What would take too much memory is halved."""
    cuts = [(i, min(n, i + many)) for i in range(0, n, many)] or [(0, 0)]

    def work(i, j):
        try: return ask(i, j, j - i <= 16)
        except _Much: k = (i + j) // 2; return tuple(np.concatenate(x) for x in zip(work(i, k), work(k, j)))
    if len(cuts) == 1: return work(*cuts[0])
    with ThreadPoolExecutor(HANDS) as pool: got = list(pool.map(lambda c: work(*c), cuts))
    return tuple(np.concatenate(x) for x in zip(*got))


class Tree:
    """The triangles of a net, sorted so that a ray or a point asks only the few that are near it."""
    def __init__(self, v, t):
        v, t = np.asarray(v, float), np.asarray(t, np.int64)
        if not len(t): raise SystemExit('rays: there are no triangles to ask')
        a = v[t]; mid = a.mean(1); self.low = mid.min(0); self.size = max(float((mid.max(0) - self.low).max()), 1e-9); code = _curve(mid, self.low, self.size); self.order = np.argsort(code, kind='stable'); self.code = code[self.order]
        a = a[self.order]; self.a, self.b, self.c = a[:, 0], a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]; n = len(a); at = np.arange(0, n, FEW); low, high = np.minimum.reduceat(a.min(1), at), np.maximum.reduceat(a.max(1), at); self.levels = []
        while True:
            pad = 1e-9 + 1e-7 * self.size; self.levels.append((low - pad, high + pad))
            if len(low) <= MANY: break
            short = -len(low) % MANY; low = np.r_[low, np.full((short, 3), AWAY)].reshape(-1, MANY, 3); high = np.r_[high, np.full((short, 3), -AWAY)].reshape(-1, MANY, 3); low, high = low.min(1), high.max(1)
        self.levels.reverse()

    def _down(self, n, keep, all_):
        """Pairs (who asks, triangle) that are left when every box was asked. keep(who, low, high) says which boxes are worth opening."""
        who = np.repeat(np.arange(n), len(self.levels[0][0])); box = np.tile(np.arange(len(self.levels[0][0])), n)
        for k, (low, high) in enumerate(self.levels):
            if k:
                if len(who) > 150_000 and not all_: raise _Much
                who = np.repeat(who, MANY); box = (box[:, None] * MANY + np.arange(MANY)).ravel(); m = box < len(low); who, box = who[m], box[m]
            m = keep(who, low[box], high[box]); who, box = who[m], box[m]
        if len(who) > 400_000 and not all_: raise _Much
        who = np.repeat(who, FEW); t = (box[:, None] * FEW + np.arange(FEW)).ravel(); m = t < len(self.a); return who[m], t[m]

    def _straight(self, p):
        """A triangle that is near each point, if not the nearest: always down into the nearest box."""
        box = np.zeros(len(p), np.int64); i = np.arange(len(p))
        for k, (low, high) in enumerate(self.levels):
            c = box[:, None] * MANY + np.arange(MANY) if k else np.tile(np.arange(len(low)), (len(p), 1)); d = np.maximum(np.maximum(low[np.minimum(c, len(low) - 1)] - p[:, None], p[:, None] - high[np.minimum(c, len(low) - 1)]), 0); box = c[i, np.where(c < len(low), _rows(d, d), np.inf).argmin(1)]
        return box * FEW

    def hit(self, start, way, far=1e6, front=False):
        """How far along each ray (unit ways) the first triangle lies, and which: inf and -1 if there is none within `far`. front: only triangles that look at the ray."""
        start, way = np.asarray(start, float).reshape(-1, 3), np.asarray(way, float).reshape(-1, 3); way = np.broadcast_to(way, start.shape); far = np.broadcast_to(np.asarray(far, float), (len(start),))

        def work(i, j, all_):
            o, d, most = start[i:j], way[i:j], far[i:j]; back = 1 / np.where(np.abs(d) < 1e-12, 1e-12, d)

            def keep(who, low, high):
                one, two = (low - o[who]) * back[who], (high - o[who]) * back[who]; a, b = np.minimum(one, two).max(1), np.maximum(one, two).min(1); return (a <= b) & (b >= 0) & (a <= most[who])
            who, t = self._down(j - i, keep, all_); b, c, q = self.b[t], self.c[t], d[who]; h = np.cross(q, c); det = _rows(b, h); ok = det > 1e-18 if front else np.abs(det) > 1e-18
            who, t, b, c, q, h, det = (x[ok] for x in (who, t, b, c, q, h, det)); s = o[who] - self.a[t]; u = _rows(s, h) / det; r = np.cross(s, b); w = _rows(q, r) / det; z = _rows(c, r) / det; e = 1e-7
            ok = (u >= -e) & (w >= -e) & (u + w <= 1 + e) & (z >= 0) & (z <= most[who]); who, t, z = who[ok], t[ok], z[ok]
            out, which = np.full(j - i, np.inf), np.full(j - i, -1); k = np.argsort(-z, kind='stable'); out[who[k]] = z[k]; which[who[k]] = self.order[t[k]]; return out, which
        return _parts(work, len(start), 8192)

    def nearest(self, point, far=1e6):
        """The nearest place of the net to each point, its triangle, and how far it is. Beyond `far`: the point itself, -1, inf."""
        point = np.asarray(point, float).reshape(-1, 3)

        def work(i, j, all_):
            p = point[i:j]; best = np.full(len(p), float(far) ** 2)
            for guess in (np.searchsorted(self.code, _curve(p, self.low, self.size)), self._straight(p)): q = self._to(p, np.clip(guess, 0, len(self.a) - 1)) - p; best = np.minimum(best, _rows(q, q))
            best = best * (1 + 1e-9) + 1e-18

            def keep(who, low, high):
                q = p[who]; d = np.maximum(np.maximum(low - q, q - high), 0); d = _rows(d, d); m = d <= best[who]; full = m & (high[:, 0] >= low[:, 0]); e = np.maximum(np.abs(low - q), np.abs(q - high))[full]; np.minimum.at(best, who[full], _rows(e, e) * (1 + 1e-9)); return m & (d <= best[who])
            who, t = self._down(j - i, keep, all_); q = self._to(p[who], t); d = _rows(q - p[who], q - p[who]); ok = d <= far * far; who, t, q, d = who[ok], t[ok], q[ok], d[ok]
            k = np.argsort(-d, kind='stable'); out, which, l = p.copy(), np.full(j - i, -1), np.full(j - i, np.inf); out[who[k]] = q[k]; which[who[k]] = self.order[t[k]]; l[who[k]] = np.sqrt(d[k]); return out, which, l
        return _parts(work, len(point), 8192)

    def _to(self, p, t):
        """The nearest place of ONE triangle to each point."""
        a, b, c = self.a[t], self.b[t], self.c[t]; q = p - a; bb, bc, cc, qb, qc = _rows(b, b), _rows(b, c), _rows(c, c), _rows(q, b), _rows(q, c); det = bb * cc - bc * bc; det = np.where(det < 1e-30, 1., det)
        u, w = (cc * qb - bc * qc) / det, (bb * qc - bc * qb) / det; inside = (u >= 0) & (w >= 0) & (u + w <= 1) & (bb * cc - bc * bc >= 1e-30); out = b * u[:, None] + c * w[:, None]; best = np.where(inside, -1., np.inf)
        for o, e in ((0 * b, b), (0 * c, c), (b, c - b)):
            s = np.clip(_rows(q - o, e) / np.maximum(_rows(e, e), 1e-30), 0, 1); r = o + e * s[:, None]; d = _rows(q - r, q - r); m = d < best; best = np.where(m, d, best); out = np.where(m[:, None], r, out)
        return a + out


def dots(q, wide, high, many=3_000_000):
    """Every dot (its middle at whole numbers) that each flat triangle covers: (which, x, y, shares of its corners), some millions at a time. q: (n, 3, 2), in dots."""
    q = np.asarray(q, float)
    if not len(q): return
    x0, y0 = (np.maximum(np.ceil(q[..., k].min(1) - 1e-6), 0).astype(np.int64) for k in (0, 1)); x1, y1 = (np.minimum(np.floor(q[..., k].max(1) + 1e-6), m - 1).astype(np.int64) for k, m in ((0, wide), (1, high)))
    e, f = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; det = e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]; n = np.maximum(x1 - x0 + 1, 0) * np.maximum(y1 - y0 + 1, 0); n[np.abs(det) < 1e-12] = 0; live = np.flatnonzero(n); ends = np.cumsum(n[live]); i = 0
    while i < len(live):
        j = max(i + 1, int(np.searchsorted(ends, (ends[i - 1] if i else 0) + many, 'right'))); t = live[i:j]; m = n[t]; who = np.repeat(t, m); k = np.arange(m.sum()) - np.repeat(np.cumsum(m) - m, m); w = (x1 - x0 + 1)[who]; x, y = x0[who] + k % w, y0[who] + k // w
        a, b = x - q[who, 0, 0], y - q[who, 0, 1]; u = (a * f[who, 1] - b * f[who, 0]) / det[who]; v = (e[who, 0] * b - e[who, 1] * a) / det[who]; s = np.stack([1 - u - v, u, v], 1); ok = s.min(1) >= -1e-6; yield who[ok], x[ok], y[ok], s[ok]; i = j


def front(flat, depth, wide, high):
    """What is seen of triangles laid flat: for each dot the one that is nearest to the eye (-1: none), the shares of its corners, and its depth (larger is nearer)."""
    who, share, deep = np.full(wide * high, -1, np.int64), np.zeros((wide * high, 3), np.float32), np.full(wide * high, -np.inf)
    for t, x, y, s in dots(flat, wide, high):
        z = (depth[t] * s).sum(1); at = y * wide + x; ok = z > deep[at]; t, at, s, z = t[ok], at[ok], s[ok], z[ok]; k = np.argsort(z, kind='stable'); deep[at[k]] = z[k]; who[at[k]] = t[k]; share[at[k]] = s[k]
    return who.reshape(high, wide), share.reshape(high, wide, 3), deep.reshape(high, wide)


def eye(yaw, pitch=0.):
    """Right, up and towards the eye, as look.py has them: yaw 0 looks at the face, 90 at the left side."""
    a, b = np.radians(yaw), np.radians(pitch); back = np.array([np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)]); right = np.array([np.cos(a), 0., -np.sin(a)]); return right, np.cross(back, right), back


def around(n):
    """n directions spread evenly over a ball."""
    i = np.arange(n) + .5; z = 1 - 2 * i / n; r = np.sqrt(1 - z * z); a = i * 2.399963; return np.stack([r * np.cos(a), z, r * np.sin(a)], 1)


def alike(v, t, n, point, way, far=1e6, least=.35):
    """
    The nearest place of a net among the triangles that look the same way as each point does: its back is never given the skin of its front, nor a cloth its lining. n: the outward direction of each triangle;
    way: that of each point. Gives (places, triangles or -1, how far).
    """
    point, way = np.asarray(point, float).reshape(-1, 3), np.asarray(way, float).reshape(-1, 3); sides = np.array([[x, y, z] for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)], float); sides /= np.linalg.norm(sides, axis=1, keepdims=True)
    at, out, who, l = (way @ sides.T).argmax(1), point.copy(), np.full(len(point), -1), np.full(len(point), np.inf)
    for k, d in enumerate(sides):
        m, few = np.flatnonzero(at == k), np.flatnonzero(n @ d > least)
        if len(m) and len(few): q, w, z = Tree(v, t[few]).nearest(point[m], far); out[m], l[m] = q, z; who[m] = np.where(w >= 0, few[w], -1)
    return out, who, l


def shares(v, t, point):
    """What each corner of its triangle counts for in a place that lies on it."""
    a, b, c = (v[t[:, k]] for k in range(3)); n = np.cross(b - a, c - a); l = np.maximum(_rows(n, n), 1e-30); u = _rows(np.cross(c - b, point - b), n) / l; w = _rows(np.cross(a - c, point - c), n) / l; s = np.clip(np.stack([u, w, 1 - u - w], 1), 0, 1); return s / s.sum(1, keepdims=True)
