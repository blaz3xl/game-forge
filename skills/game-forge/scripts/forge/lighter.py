"""
Fewer faces with the same outline. Corners are taken away one by one, always where the surface loses least (quadrics: the sum of the planes that met there), many at a time as long as they do not
touch each other, so that a million faces take seconds and not an hour. A corner that goes is joined to a neighbour that STAYS WHERE IT IS: so what is left keeps its own place, its own
shares of the bones and its own places in the picture, and nothing has to be guessed again.

Where the picture is cut, where a sheet ends and where two charts meet, a corner may only run along that border, and only if the border stays where it was, in space and in the picture.
"""
import numpy as np


def _rows(a, b): return (a * b).sum(-1)
def _sum(at, what, n): return np.stack([np.bincount(at, what[:, k], n) for k in range(what.shape[1])], 1)


def wedges(f, n, cut=None, uv=None, chart=None):
    """
    The net as if it were cut open along its borders: a number for each corner of each triangle, the same one where the picture goes on without a break. cut: pairs of corners;
    uv: (k, 3, 2), cut where it jumps, and where it turns back upon itself: the middle line of a body whose left and right share one place of the picture is a border, or the nose comes out of one flat colour; chart: a number for each face, cut where it changes. Gives (numbers, which corner of the net each number is).
    """
    k = len(f); who = np.tile(np.arange(k), 3); i, j = np.repeat([0, 1, 2], k), np.repeat([1, 2, 0], k); a, b = f[who, i], f[who, j]; turned = a > b; lo, hi = np.where(turned, b, a), np.where(turned, a, b); key = lo * n + hi
    o = np.argsort(key, kind='stable'); s = key[o]; first = np.r_[True, s[1:] != s[:-1]]; start = np.flatnonzero(first); many = np.diff(np.r_[start, len(s)]); two = start[many == 2]; p, q = o[two], o[two + 1]; ok = turned[p] != turned[q]
    at = lambda e, low: who[e] * 3 + np.where(turned[e] == low, j[e], i[e])           # the place (face, corner) of the lower or the higher end of an edge
    pl, ph, ql, qh = at(p, True), at(p, False), at(q, True), at(q, False)
    if uv is not None: u = np.asarray(uv).reshape(-1, 2); ok &= (np.abs(u[pl] - u[ql]).max(1) < 1e-6) & (np.abs(u[ph] - u[qh]).max(1) < 1e-6)
    if uv is not None: u = np.asarray(uv, float); hand = np.sign((u[:, 1, 0] - u[:, 0, 0]) * (u[:, 2, 1] - u[:, 0, 1]) - (u[:, 1, 1] - u[:, 0, 1]) * (u[:, 2, 0] - u[:, 0, 0])); ok &= hand[who[p]] * hand[who[q]] >= 0
    if chart is not None: c = np.asarray(chart); ok &= c[who[p]] == c[who[q]]
    if cut is not None and len(cut): c = np.sort(np.asarray(cut, np.int64), 1); ok &= ~np.isin(key[p], c[:, 0] * n + c[:, 1])
    x, y = np.r_[pl[ok], ph[ok]], np.r_[ql[ok], qh[ok]]; name = np.arange(3 * k)
    while True:
        m = np.minimum(name[x], name[y]); new = name.copy(); np.minimum.at(new, x, m); np.minimum.at(new, y, m); new = new[new]
        if (new == name).all(): break
        name = new
    used, number = np.unique(name, return_inverse=True); return number.reshape(k, 3), f.ravel()[used]


class _Net:
    """Who is beside whom in one round."""
    def __init__(self, f, n):
        self.n = n; a = np.r_[f[:, 0], f[:, 1], f[:, 2]]; b = np.r_[f[:, 1], f[:, 2], f[:, 0]]; k = np.unique(np.r_[a * n + b, b * n + a]); self.key = k; self.a, self.b = k // n, k % n; self.start = np.searchsorted(self.a, np.arange(n + 1))
        at = f.ravel(); o = np.argsort(at, kind='stable'); self.face = o // 3; self.first = np.searchsorted(at[o], np.arange(n + 1))

    def are(self, a, b): k = a * self.n + b; i = np.minimum(np.searchsorted(self.key, k), len(self.key) - 1); return self.key[i] == k
    def spread(self, start, who): m = start[who + 1] - start[who]; r = np.repeat(np.arange(len(who)), m); return r, np.arange(m.sum()) - np.repeat(np.cumsum(m) - m, m) + np.repeat(start[who], m)
    def least(self, x): return np.minimum(x, np.minimum.reduceat(np.r_[x[self.b], np.inf], np.minimum(self.start[:-1], len(self.b)))) if len(self.b) else x


def _planes(v, f, n):
    a = v[f]; c = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); l = np.linalg.norm(c, axis=1); c = c / np.maximum(l, 1e-30)[:, None]; return _sum(f.T.ravel(), np.tile(_square(c, -_rows(c, a[:, 0])) * l[:, None] / 2, (3, 1)), n), c


def _square(c, d): x, y, z = c.T; return np.stack([x * x, x * y, x * z, x * d, y * y, y * z, y * d, z * z, z * d, d * d], 1)
def _off(q, p): x, y, z = p.T; a, b, c, d, e, f, g, h, i, j = q.T; return np.maximum(a * x * x + 2 * b * x * y + 2 * c * x * z + 2 * d * x + e * y * y + 2 * f * y * z + 2 * g * y + h * z * z + 2 * i * z + j, 0)


def collapse(v, f, many, uv=None, shares=None, cost=None, cut=None, chart=None, slip=1 / 1500, rim=8.):
    """
    v (n, 3), f (k, 3): the net; many: how many faces are wanted. uv (k, 3, 2): its places in the picture, kept; shares (n, bones): where they differ much a corner is dearer to take;
    cost (n): how much dearer each corner is than the rest (3 at a joint, 1 elsewhere); cut, chart: borders that stay, as in wedges(). slip: how far, in shares of the picture, its border may move.
    Gives (the corners that stay, the faces in their new numbers, uv, which face each of them was).
    """
    v = np.asarray(v, float); f = np.asarray(f, np.int64).copy(); n = len(v); f0 = np.arange(len(f)); cost = np.ones(n) if cost is None else np.asarray(cost, float); wf, wv = wedges(f, n, cut, uv, chart); m = len(wv); wu = None
    if uv is not None: wu = np.zeros((m, 2)); wu[wf.ravel()] = np.asarray(uv, float).reshape(-1, 2)
    zero = (f[:, 0] == f[:, 1]) | (f[:, 1] == f[:, 2]) | (f[:, 0] == f[:, 2]); f, wf, f0 = f[~zero], wf[~zero], f0[~zero]; Q, normal = _planes(v, f, n)
    if shares is not None: shares = np.asarray(shares, float)

    def border(wf, back=False):
        """The edges of the cut net that have one face: for each of its corners the one before and the one after on that border (-1: none, -2: more than one)."""
        a, b = np.r_[wf[:, 0], wf[:, 1], wf[:, 2]], np.r_[wf[:, 1], wf[:, 2], wf[:, 0]]; k = np.minimum(a, b) * m + np.maximum(a, b); _, i, c = np.unique(k, return_index=True, return_counts=True); i = i[c == 1]; a, b = a[i], b[i]
        after, before = np.full(m, -1), np.full(m, -1); after[a] = b; before[b] = a; after[np.bincount(a, minlength=m) > 1] = -2; before[np.bincount(b, minlength=m) > 1] = -2; return (before, after, a, b, i) if back else (before, after)
    _, _, a, b, i = border(wf, True); p, q = wv[a], wv[b]; e = v[q] - v[p]; side = np.cross(e, normal[i % len(f)]); l = np.linalg.norm(side, axis=1); ok = l > 1e-14; side = side[ok] / l[ok, None]; Q += _sum(np.r_[p[ok], q[ok]], np.tile(_square(side, -_rows(side, v[p[ok]])) * (_rows(e, e)[ok] * rim / 2)[:, None], (2, 1)), n)      # an upright wall on each border
    banned = np.zeros(0, np.int64); stuck = 0
    while len(f) > many and stuck < 3:
        net = _Net(f, n); before, after = border(wf); a, b = net.a, net.b; k = len(f)
        # What each corner would become: from the faces on both sides of the edge, one place in the cut net for each that it has.
        x = np.r_[wf[:, 0], wf[:, 1], wf[:, 2], wf[:, 1], wf[:, 2], wf[:, 0]]; y = np.r_[wf[:, 1], wf[:, 2], wf[:, 0], wf[:, 0], wf[:, 1], wf[:, 2]]; pair = np.unique(x * m + y); x, y = pair // m, pair % m; edge = np.searchsorted(net.key, wv[x] * n + wv[y])
        have = np.bincount(wv[np.unique(wf)], minlength=n); rim_x = (before[x] != -1) | (after[x] != -1); runs = (after[x] == y) | (before[x] == y); fine = (~rim_x | runs) & (before[x] != -2) & (after[x] != -2)
        if wu is not None or rim_x.any():
            c = np.where(after[x] == y, before[x], after[x]); ask = rim_x & runs & fine & (c >= 0)      # the border from c to y without x: how far does it slip?
            if wu is not None: s, t, r = wu[c[ask]], wu[y[ask]], wu[x[ask]]; d = t - s; z = np.clip(_rows(r - s, d) / np.maximum(_rows(d, d), 1e-18), 0, 1); fine[np.flatnonzero(ask)[np.linalg.norm(s + d * z[:, None] - r, axis=1) > slip]] = False
            fine[rim_x & runs & (c < 0)] = False
        good = np.bincount(edge, fine, len(a)); all_ = np.bincount(edge, minlength=len(a)); free = (good == all_) & (all_ == have[a])        # fewer: an edge across a seam; more: the tip of a cut
        if len(banned): free &= ~np.isin(net.key, banned)
        d = v[a] - v[b]; l2 = _rows(d, d); lost = _off(Q[a] + Q[b], v[b]) + 1e-6 * l2 * l2
        if shares is not None: w = np.abs(shares[a] - shares[b]).sum(1); lost = lost * (1 + 3 * w) + 2e-3 * w * w * l2 * l2
        lost = np.where(free, lost * cost[a], np.inf); o = np.lexsort((lost, a)); first = np.r_[True, a[o][1:] != a[o][:-1]]; o = o[first]; o = o[np.isfinite(lost[o])]
        if not len(o): break
        most = np.quantile(lost[o], .5 if k > 8 * many else .25 if k > 2 * many else .12); rank = np.full(n, np.inf); o = o[lost[o] <= most]; o = o[np.argsort(lost[o], kind='stable')]; rank[a[o]] = np.arange(len(o)); to = np.zeros(n, np.int64); to[a[o]] = b[o]
        chosen = []; open_ = rank.copy()
        for _ in range(3):                                            # those that go in the same round lie two corners apart at least
            near = net.least(net.least(open_)); c = np.flatnonzero(np.isfinite(open_) & (open_ == near)); chosen.append(c)
            if not len(c): break
            taken = np.full(n, np.inf); taken[c] = 0; taken = net.least(net.least(taken)); open_[taken == 0] = np.inf
        c = np.concatenate(chosen); c = c[np.argsort(rank[c])]; t = to[c]
        r, i = net.spread(net.start, c); beside = net.b[i]; common = np.bincount(r, net.are(beside, t[r]), len(c)); r, i = net.spread(net.first, c); face = net.face[i]; corner = f[face]; has = (corner == t[r][:, None]).any(1); both = np.bincount(r, has, len(c)); ok = common == both
        r, face, corner = r[~has], face[~has], corner[~has]; old = v[corner]; new = old.copy(); new[corner == c[r][:, None]] = v[t[r]]; A, B = (np.cross(z[:, 1] - z[:, 0], z[:, 2] - z[:, 0]) for z in (old, new)); la, lb = np.linalg.norm(A, axis=1), np.linalg.norm(B, axis=1)
        thin = lambda z, l: l / np.maximum(np.max([_rows(z[:, k] - z[:, k - 1], z[:, k] - z[:, k - 1]) for k in range(3)], 0), 1e-30); bad = (lb < 1e-16) | (_rows(A, B) < .5 * la * lb) | ((thin(new, lb) < .06) & (thin(new, lb) < thin(old, la)))
        if wu is not None:
            turn = lambda z: (z[:, 1, 0] - z[:, 0, 0]) * (z[:, 2, 1] - z[:, 0, 1]) - (z[:, 1, 1] - z[:, 0, 1]) * (z[:, 2, 0] - z[:, 0, 0]); go = _goes(x, y, c, t, wv, m); U = wu[wf[face]]; W = wu[go[wf[face]]]; p, q = turn(U), turn(W); bad |= (p * q < 0) | (np.abs(q) < 1e-14) & (np.abs(p) > 1e-14)
        ok &= np.bincount(r, bad, len(c)) == 0; banned = np.r_[banned, c[~ok] * n + t[~ok]]; c, t, both = c[ok], t[ok], both[ok]; left = np.cumsum(both); last = int(np.searchsorted(left, k - many)) + 1; c, t = c[:last], t[:last]
        if not len(c): stuck += 1; continue
        stuck = 0; go = _goes(x, y, c, t, wv, m); Q += _sum(t, Q[c], n); to_ = np.arange(n); to_[c] = t; f, wf = to_[f], go[wf]; dead = (f[:, 0] == f[:, 1]) | (f[:, 1] == f[:, 2]) | (f[:, 0] == f[:, 2]); f, wf, f0 = f[~dead], wf[~dead], f0[~dead]
        changed = np.zeros(n, bool); changed[t] = True; r, i = net.spread(net.start, t); changed[net.b[i]] = True; banned = banned[~changed[banned // n]]
    if len(f) > many * 1.02 + 4: print(f'  LOOK lighter: it stops at {len(f)} faces and {many} were asked: what is left are borders and small closed pieces')
    stay, g = np.unique(f, return_inverse=True); return stay, g.reshape(-1, 3), None if wu is None else wu[wf], f0


def _goes(x, y, c, t, wv, m):
    """For each corner of the cut net, where it goes when the corners c of the net are joined to t."""
    to = np.full(int(wv.max()) + 1, -1); to[c] = t; ok = to[wv[x]] == wv[y]; go = np.arange(m); go[x[ok]] = y[ok]; return go
