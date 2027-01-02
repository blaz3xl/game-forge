"""
Lays a net flat for its picture, with numpy alone. Each chart (what lies between the cuts) is opened as a skin is: first with its angles kept, then eased until it keeps its sizes as well as it can.
What folds over itself, is closed, or would stretch too much is cut in two and tried again, so that it also works where nobody said where to cut. The charts are then packed by their real outline.
"""
import heapq
import math

import numpy as np

from . import rays
from .lighter import wedges


def _rows(a, b): return (a * b).sum(-1)
def _unit(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-30)
def _cross(a, b): return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def beside(f, n):
    """Pairs of faces that share an edge: (face, face, lower corner, higher corner)."""
    who = np.tile(np.arange(len(f)), 3); a, b = np.r_[f[:, 0], f[:, 1], f[:, 2]], np.r_[f[:, 1], f[:, 2], f[:, 0]]; key = np.minimum(a, b) * n + np.maximum(a, b); o = np.argsort(key, kind='stable'); s = key[o]; i = np.flatnonzero(s[1:] == s[:-1]); return who[o[i]], who[o[i + 1]], s[i] // n, s[i] % n


def groups(n, a, b):
    """A number for each of n things: the same for those that hang together by the pairs (a, b)."""
    name = np.arange(n)
    while True:
        m = np.minimum(name[a], name[b]); new = name.copy(); np.minimum.at(new, a, m); np.minimum.at(new, b, m); new = new[new]
        if (new == name).all(): return np.unique(name, return_inverse=True)[1]
        name = new


def route(v, f, places, dear=None):
    """
    A cut through the given places, along the edges of the net, as pairs of corners for `seam`: say two or three places where nobody looks (the inner side of a sleeve, from armpit to cuff) and the
    line between them is found. dear: for each corner, how much one would rather not cut there (how well it is seen, 0 to 1).
    """
    v = np.asarray(v, float); ends = [int(np.linalg.norm(v - np.asarray(p, float), axis=1).argmin()) for p in places]; e = np.unique(np.sort(np.r_[f[:, :2], f[:, 1:], f[:, [2, 0]]], 1), axis=0); l = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1); near = [[] for _ in v]
    if dear is not None: d = np.asarray(dear, float); l = l * (.15 + (d[e[:, 0]] + d[e[:, 1]]) / 2)
    for (a, b), x in zip(e.tolist(), l.tolist()): near[a].append((b, x)); near[b].append((a, x))
    out = []
    for a, b in zip(ends, ends[1:]):
        far, back, todo = {a: 0.}, {}, [(0., a)]
        while todo:
            d, i = heapq.heappop(todo)
            if i == b: break
            if d > far[i]: continue
            for j, x in near[i]:
                if d + x < far.get(j, 1e18): far[j] = d + x; back[j] = i; heapq.heappush(todo, (d + x, j))
        if a != b and b not in back: raise SystemExit(f'route: no edge leads from {tuple(np.round(v[a], 3))} to {tuple(np.round(v[b], 3))}: they are on different pieces of the net')
        while b != a: out.append((b, back[b])); b = back[b]
    return np.array(out, np.int64).reshape(-1, 2)


def _solver(a, b, w, n, pinned):
    """Solves the net of springs (a, b, w) for the corners that are not pinned: small ones at once, large ones step by step."""
    free = np.ones(n, bool); free[pinned] = False; at = np.cumsum(free) - 1; k = int(free.sum()); rest = np.bincount(a, w, n) + np.bincount(b, w, n)
    if k <= 2500:
        M = np.zeros((k, k)); m = free[a] & free[b]; np.add.at(M, (at[a[m]], at[b[m]]), -w[m]); M = M + M.T; M[np.arange(k), np.arange(k)] = rest[free] + 1e-12 * rest.max(); back = np.linalg.inv(M); return lambda right, start: back @ right[free], free
    def times(x): y = np.zeros((n, x.shape[1])); y[free] = x; out = rest[:, None] * y; out -= np.stack([np.bincount(a, w * y[b, c], n) + np.bincount(b, w * y[a, c], n) for c in range(x.shape[1])], 1); return out[free]
    return lambda right, start: _steps(times, right[free], start[free], rest[free][:, None]), free


def _steps(times, right, x, rest, most=3000, near=1e-7):
    """Conjugate gradients."""
    r = right - times(x); z = r / rest; p = z.copy(); s = (r * z).sum(); end = near ** 2 * max((right * right / rest).sum(), 1e-300)
    for _ in range(most):
        if s <= end: break
        q = times(p); a = s / max((p * q).sum(), 1e-300); x = x + a * p; r = r - a * q; z = r / rest; new = (r * z).sum(); p = z + p * (new / s); s = new
    return x


def open_(v, f, ease=12):
    """One chart, cut open already, laid flat in metres: (u (n, 2), what is wrong with it or ''). It needs a border."""
    n = len(v); who = np.bincount(f.ravel(), minlength=n) > 0; P = v[f]; e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; l = np.linalg.norm(e1, axis=1); x = e1 / np.maximum(l, 1e-15)[:, None]; z = np.cross(e1, e2); area = np.linalg.norm(z, axis=1) / 2; y = np.cross(z / np.maximum(2 * area, 1e-30)[:, None], x); flat = np.stack([np.zeros((len(f), 2)), np.stack([l, 0 * l], 1), np.stack([_rows(e2, x), _rows(e2, y)], 1)], 1)
    if len(f) == 1 or n < 4: return flat_of(flat, f, n), ''
    a, b = np.r_[f[:, 0], f[:, 1], f[:, 2]], np.r_[f[:, 1], f[:, 2], f[:, 0]]; key = np.minimum(a, b) * n + np.maximum(a, b); _, i, c = np.unique(key, return_index=True, return_counts=True); rim = np.unique(np.r_[a[i[c == 1]], b[i[c == 1]]])
    if not len(rim): return None, 'closed'
    across = np.concatenate([_rows(P[:, k] - P[:, (k + 2) % 3], P[:, (k + 1) % 3] - P[:, (k + 2) % 3]) for k in range(3)]) / np.maximum(np.tile(2 * area, 3), 1e-15); w = np.clip(across, .02, 50) / 2       # cotangent of the angle before each edge
    # Angles first: the two ends that lie farthest apart are held.
    N = _unit(z.sum(0)) if np.linalg.norm(z.sum(0)) > .05 * np.linalg.norm(z, axis=1).sum() else None; spot = v[rim]; p = rim[np.linalg.norm(spot - spot.mean(0), axis=1).argmax()]; q = rim[np.linalg.norm(spot - v[p], axis=1).argmax()]; far = max(np.linalg.norm(v[p] - v[q]), 1e-9); start = np.zeros((n, 2))
    if N is not None: X = _unit(np.cross(N, [0, 1., 0] if abs(N[1]) < .9 else [1., 0, 0])); start = np.stack([(v - v[p]) @ X, (v - v[p]) @ np.cross(N, X)], 1)
    u = _angles(f, flat, area, n, p, q, far, start)
    if u is None: return None, 'no answer'
    got = np.abs(_cross(u[f[:, 1]] - u[f[:, 0]], u[f[:, 2]] - u[f[:, 0]])).sum() / 2; u = u * math.sqrt(area.sum() / max(got, 1e-30)); solid = area > 1e-9 * area.sum(); torn = lambda u: not (_cross(u[f[:, 1]] - u[f[:, 0]], u[f[:, 2]] - u[f[:, 0]])[solid] > 0).all()
    if torn(u): return None, 'folds'
    give, free = _solver(a, b, w, n, [p]); rest = np.concatenate([flat[:, k] - flat[:, (k + 1) % 3] for k in range(3)]); last = u
    for _ in range(ease):                                                # then sizes: each face as it is, only turned, and the corners where they agree best
        d = u[a] - u[b]; m = len(f); c_ = (w * _rows(d, rest)).reshape(3, m).sum(0); s_ = (w * _cross(rest, d)).reshape(3, m).sum(0); k = np.maximum(np.hypot(c_, s_), 1e-30); c_, s_ = np.tile(c_ / k, 3), np.tile(s_ / k, 3); t = np.stack([c_ * rest[:, 0] - s_ * rest[:, 1], s_ * rest[:, 0] + c_ * rest[:, 1]], 1) * w[:, None]
        right = np.stack([np.bincount(a, t[:, j], n) - np.bincount(b, t[:, j], n) for j in (0, 1)], 1); u = np.zeros((n, 2)); u[free] = give(right, last - last[p])
        if torn(u): u = last; break
        last = u
    size_ = _cross(u[f[:, 1]] - u[f[:, 0]], u[f[:, 2]] - u[f[:, 0]])[solid] / 2 / area[solid]; o = np.argsort(size_); c = np.cumsum(area[solid][o]); low, high = (size_[o][min(len(o) - 1, int(np.searchsorted(c, x * c[-1])))] for x in (.03, .97))
    return u, 'stretched' if high > 3.2 * low else 'over itself' if over(u, f) else ''


def _rims(f):
    """The borders of a chart as rings of corners, the longest first."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]).tolist(); have = set(map(tuple, e)); go, out = {}, []
    for a, b in e:
        if (b, a) not in have: go.setdefault(a, []).append(b)
    while go:
        first = at = next(iter(go)); ring = []
        while at in go:
            ring.append(at); to = go[at].pop()
            if not go[at]: del go[at]
            at = to
            if at == first: break
        out.append(ring)
    return sorted(out, key=len, reverse=True)


def eased(v, f, turns=60):
    """
    One chart laid flat in metres where angles alone fold: it begins as a disc with its rim on a circle, where nothing can fold, and is eased by what it costs to stretch a face and to squeeze it
    (symmetric Dirichlet), a step never longer than the first face that would turn over. Gives (u, how much was lost: 1 is nothing), or (None, 0) when it is not one sheet.
    """
    n, m = len(v), len(f); rims = _rims(f); rim = np.array(rims[0]) if rims else np.zeros(0, int)
    if len(rim) < 3 or len(set(rims[0])) < len(rim): return None, 0
    g = np.array(f.tolist() + [(a, b, n + k) for k, q in enumerate(rims[1:]) for a, b in zip(q[1:] + q[:1], q)]); N = n + len(rims) - 1; l = np.linalg.norm(v[rim] - v[np.roll(rim, 1)], axis=1); l = np.maximum(l, l.mean() * .05); t = np.cumsum(l) / l.sum() * 2 * math.pi        # the other holes are closed for now
    e = np.unique(np.sort(np.r_[g[:, :2], g[:, 1:], g[:, [2, 0]]], 1), axis=0); a, b = e.T; u = np.zeros((N, 2)); u[rim] = np.stack([np.cos(t), np.sin(t)], 1); give, free = _solver(a, b, np.ones(len(a)), N, rim); right = np.stack([np.bincount(a, np.where(free[b], 0, u[b, j]), N) + np.bincount(b, np.where(free[a], 0, u[a, j]), N) for j in (0, 1)], 1)
    if free.any(): u[free] = give(right, u)
    u = u[:n]; P = v[f]; e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; l = np.linalg.norm(e1, axis=1); l = np.maximum(l, np.median(l) * 1e-3); d = _rows(e2, e1) / l; h = np.maximum(np.linalg.norm(np.cross(e1, e2), axis=1) / l, l * .02); w = l * h / 2; whole = w.sum(); w = np.maximum(w, w.mean() * 1e-3)
    G = np.zeros((m, 3, 2)); G[:, 1, 0] = 1 / l; G[:, 1, 1] = -d / (l * h); G[:, 2, 1] = 1 / h; G[:, 0] = -G[:, 1] - G[:, 2]; GG = np.einsum('mai,mbi->mab', G, G) * w[:, None, None]; J = lambda u: np.einsum('mci,mcj->mij', u[f], G); turned = lambda u: _cross(u[f[:, 1]] - u[f[:, 0]], u[f[:, 2]] - u[f[:, 0]])
    if turned(u).sum() < 0: u = u * [1, -1]
    if not (turned(u) > 0).all(): return None, 0
    def cost(u): j = J(u); t = np.linalg.det(j); return np.inf if not (t > 0).all() else (w * (j ** 2).sum((1, 2)) * (1 + 1 / t ** 2)).sum()
    def back(x): return np.stack([np.bincount(f.ravel(), x[..., j].ravel(), n) for j in (0, 1)], 1)
    u = u * math.sqrt(whole / (turned(u).sum() / 2)); now = cost(u)
    for _ in range(turns):
        U, s, V = np.linalg.svd(J(u)); s = np.clip(s, 1e-6, 1e6); near = np.abs(s - 1) < 1e-4; q = np.where(near, 4., (s - s ** -3) / np.where(near, 1., s - 1)); W = np.einsum('mij,mj,mkj->mik', U, q, U); start = u - u.mean(0)
        rest = back(np.einsum('maa->ma', GG)[..., None] * np.einsum('mii->mi', W)[:, None]); soft = 1e-8 * rest.mean(); times = lambda x: back(np.einsum('mab,mbi,mij->maj', GG, x[f], W)) + soft * x
        way = _steps(times, back(np.einsum('mai,mji,mjk->mak', G * w[:, None, None], U @ V, W)) + soft * start, start, rest + soft, 300, 1e-2) - start; a, b = u[f[:, 1]] - u[f[:, 0]], u[f[:, 2]] - u[f[:, 0]]; c, e = way[f[:, 1]] - way[f[:, 0]], way[f[:, 2]] - way[f[:, 0]]
        C, B, D = _cross(a, b), _cross(a, e) + _cross(c, b), _cross(c, e); z = B * B - 4 * D * C; first = np.inf                                      # where along the way does the first face turn over?
        for sign in (-1, 1): k = B + sign * np.sqrt(np.maximum(z, 0)); k = np.where(np.abs(k) > 1e-300, k, 1e-300); x = -2 * C / k; x = x[(z >= 0) & (x > 0)]; first = min(first, x.min() if len(x) else np.inf)
        step = min(1., .8 * first); new = np.inf
        for _ in range(40):
            new = cost(u + step * way)
            if new < now: break
            step /= 2
        else: break
        u = u + step * way; done = now - new < 1e-4 * now; now = new
        if done: break
    return u, now / (4 * w.sum())


def flat_of(flat, f, n): u = np.zeros((n, 2)); u[f.ravel()] = flat.reshape(-1, 2); return u


def _angles(f, flat, area, n, p, q, far, start):
    """Least squares conformal maps: every face keeps its angles as well as all together can."""
    k = np.sqrt(np.maximum(area, 1e-30)) * 2; e = np.stack([flat[:, (j + 2) % 3] - flat[:, (j + 1) % 3] for j in range(3)], 1) / k[:, None, None]; m = len(f); r = np.arange(m); free = np.ones(n, bool); free[[p, q]] = False; at = np.cumsum(free) - 1; c = int(free.sum())
    if c < 1: return None
    A, B = e[..., 0], e[..., 1]; held = np.zeros((n, 2)); held[q] = (far, 0); start = start.copy()
    d = start[q] - start[p]; t = np.hypot(*d)
    if t > 1e-9: co, si = d / t; x = start - start[p]; start = np.stack([x[:, 0] * co + x[:, 1] * si, x[:, 1] * co - x[:, 0] * si], 1) * (far / t)
    if c <= 1100:
        M = np.zeros((2 * m, 2 * n))
        for j in range(3): np.add.at(M, (r, f[:, j]), A[:, j]); np.add.at(M, (r, n + f[:, j]), -B[:, j]); np.add.at(M, (m + r, f[:, j]), B[:, j]); np.add.at(M, (m + r, n + f[:, j]), A[:, j])
        use = np.r_[free, free]; right = -M @ np.r_[held[:, 0], held[:, 1]]; L = M[:, use]; G = L.T @ L; G[np.arange(2 * c), np.arange(2 * c)] += 1e-12 * np.trace(G) / (2 * c)
        try: x = np.linalg.solve(G, L.T @ right)
        except np.linalg.LinAlgError: return None
        u = held.copy(); u[free] = np.stack([x[:c], x[c:]], 1); return u if np.isfinite(u).all() else None
    def go(u): return (A * u[f, 0] - B * u[f, 1]).sum(1), (B * u[f, 0] + A * u[f, 1]).sum(1)
    def back(s, t): return np.stack([np.bincount(f.ravel(), (A * s[:, None] + B * t[:, None]).ravel(), n), np.bincount(f.ravel(), (A * t[:, None] - B * s[:, None]).ravel(), n)], 1)
    def times(x): u = np.zeros((n, 2)); u[free] = x; return back(*go(u))[free]
    rest = np.bincount(f.ravel(), (A * A + B * B).ravel(), n)[free][:, None]; x = _steps(times, -back(*go(held))[free], start[free], np.maximum(rest, 1e-30), 6000); u = held.copy(); u[free] = x; return u if np.isfinite(u).all() else None


def over(u, f, n=400):
    """Does a chart that is laid flat lie over itself anywhere?"""
    low = u.min(0); s = (n - 4) / max((u.max(0) - low).max(), 1e-12); q = (u[f] - low) * s + 2; mid = q.mean(1, keepdims=True); q = mid + (q - mid) * .98; many = np.zeros(n * n, np.int32); inside = 0
    for t, x, y, _ in rays.dots(q, n, n): many += np.bincount(y * n + x, minlength=n * n).astype(np.int32)
    return (many > 1).sum() > max(6, .002 * (many > 0).sum())


def _halves(v, f, hidden=None):
    """Two parts that hang together each, divided where the thing turns, and rather where nobody looks."""
    P = v[f]; z = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); area = np.linalg.norm(z, axis=1); N = _unit(z); mid = P.mean(1); a, b, i, j = beside(f, len(v)); near = [[] for _ in f]; size = max(np.linalg.norm(P.max((0, 1)) - P.min((0, 1))), 1e-9); step = np.linalg.norm(mid[a] - mid[b], axis=1) / size; bend = 1 - _rows(N[a], N[b]); dark = np.zeros(len(a)) if hidden is None else (hidden[a] + hidden[b]) / 2
    for x, y, s in zip(a.tolist(), b.tolist(), (step * (1 + 3 * dark) + .6 * bend).tolist()): near[x].append((y, s)); near[y].append((x, s))
    one = int((area * np.linalg.norm(mid - np.average(mid, axis=0, weights=area + 1e-30), axis=1)).argmax()); spread = lambda k: 1.5 * (1 - N @ N[k]) + np.linalg.norm(mid - mid[k], axis=1) / size; seeds = [one, int(spread(one).argmax())]; seeds[0] = int(spread(seeds[1]).argmax()); own = None
    for turn in range(5):
        ways = [N[s] for s in seeds] if own is None else [_unit((z[own == k]).sum(0)) for k in (0, 1)]; far = [[1 - float(x) for x in N @ w] for w in ways]; new = np.full(len(f), -1); todo = [(0., k, s) for k, s in enumerate(seeds)]
        while todo:
            d, k, i = heapq.heappop(todo)
            if new[i] >= 0: continue
            new[i] = k
            for j, s in near[i]:
                if new[j] < 0: heapq.heappush(todo, (d + s + (step.mean() if len(step) else 0) * 4 * far[k][j], k, j))
        new[new < 0] = 1
        if own is not None and (new == own).all(): break
        own = new; fresh = []
        for k in (0, 1):
            m = np.flatnonzero(own == k)
            if not len(m): return np.arange(len(f)) % 2
            w = _unit(z[m].sum(0)); c = np.average(mid[m], axis=0, weights=area[m] + 1e-30); fresh.append(int(m[(1 - N[m] @ w + np.linalg.norm(mid[m] - c, axis=1) / size).argmin()]))
        if fresh[0] == fresh[1]: break
        seeds = fresh
    return own


def charts(v, f, cut, hidden=None, deep=14):
    """Every chart of a piece laid flat, in metres: [(its faces, (k, 3, 2))]. cut: pairs of corners where it has to be cut. hidden (0 to 1 for each face): where nobody looks, there it is rather cut."""
    n = len(v); a, b, i, j = beside(f, n); closed = np.isin(i * n + j, np.sort(cut, 1) @ [n, 1]) if len(cut) else np.zeros(len(a), bool); name = groups(len(f), a[~closed], b[~closed]); todo = [(np.flatnonzero(name == k), 0) for k in range(name.max() + 1)]; out = []
    while todo:
        mine, down = todo.pop(); g = f[mine]; c = np.asarray(cut, np.int64).reshape(-1, 2); w, at = wedges(g, n, c); u, wrong = open_(v[at], w)
        if wrong in ('folds', 'stretched', 'over itself') and 3 < len(w) <= 8000:     # asked to be one piece: a harder way, before it is cut where nobody asked
            other, lost = eased(v[at], w)
            if other is not None and lost < (1.45 if len(c) else 1.15) and not over(other, w): u, wrong = other, ''
        if not wrong: out.append((mine, u[w])); continue
        if down >= deep or len(mine) < 3:                                       # the last way out always works: each face by itself
            for k in mine: out.append((np.array([k]), open_(v[f[k]], np.array([[0, 1, 2]]))[0][None]))
            continue
        own = _halves(v, g, None if hidden is None else np.asarray(hidden)[mine]); x, y, p, q = beside(g, n); same = own[x] == own[y]
        if len(c): same &= ~np.isin(p * n + q, np.sort(c, 1) @ [n, 1])
        part = groups(len(g), x[same], y[same])
        if part.max() == 0: part = (np.arange(len(g)) * 2 // len(g))
        todo += [(mine[part == k], down + 1) for k in range(part.max() + 1)]
    return out


def _level(u):
    """Turned so that its box is as small as can be, lying down."""
    p = u.reshape(-1, 2); best = None
    for a in np.radians(np.arange(0, 90, 3)):
        c, s = math.cos(a), math.sin(a); q = p @ np.array([[c, -s], [s, c]]); d = q.max(0) - q.min(0)
        if best is None or d[0] * d[1] < best[0] * .999: best = (d[0] * d[1], q - q.min(0), d)
    _, q, d = best
    if d[1] > d[0]: q = np.stack([d[1] - q[:, 1], q[:, 0]], 1)
    return q.reshape(u.shape)


def pack(flat, size=1024, gap=4):
    """Places charts (metres, already at the share that each deserves) in a square: their places from 0 to 1, and the dots a metre takes. What is large goes first; none touches another by `gap` dots."""
    flat = [_level(u) for u in flat]; area = sum(np.abs(_cross(u[:, 1] - u[:, 0], u[:, 2] - u[:, 0])).sum() / 2 for u in flat); cells = int(min(256, max(32, size // max(1, gap)))); big = np.argsort([-np.ptp(u.reshape(-1, 2), 0).prod() - 1e-9 * np.ptp(u.reshape(-1, 2), 0).max() for u in flat]); scale = math.sqrt(.86 / max(area, 1e-30)); widest = max(np.ptp(u.reshape(-1, 2), 0).max() for u in flat); scale = min(scale, (1 - 4 / cells) / widest)
    for _ in range(120):
        placed = _try([flat[i] for i in big], scale, cells)
        if placed: break
        scale *= .965
    else: raise SystemExit('unfold: too many small charts for a picture of this size: fewer cuts, or a larger one')
    out = [None] * len(flat)
    for i, u in zip(big, placed): out[i] = u
    return out, scale


def _try(flat, scale, cells):
    full = np.zeros((cells, cells), bool); full[[0, -1]] = True; full[:, [0, -1]] = True; taken = np.fft.rfft2(full.astype(float)); out = []
    for u in flat:
        best = None
        for turned in (False, True):
            q = u * scale * cells; q = np.stack([q[..., 1].max() - q[..., 1], q[..., 0]], -1) if turned else q; wide, high = (int(np.ceil(q[..., k].max())) + 3 for k in (0, 1))
            if wide > cells or high > cells: continue
            m = np.zeros((high, wide), bool); fine = 4
            for _, x, y, _ in rays.dots((q + 1) * fine - .5, wide * fine, high * fine): m[y // fine, x // fine] = True
            c = np.floor(q.reshape(-1, 2) + 1).astype(int); m[c[:, 1], c[:, 0]] = True; e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 0]]]) + 1; t = np.linspace(0, 1, int(min(400, np.ceil(np.abs(e[:, 1] - e[:, 0]).max() * 3) + 2)))[None, :, None]; c = np.floor(e[:, :1] * (1 - t) + e[:, 1:] * t).astype(int).reshape(-1, 2); m[c[:, 1], c[:, 0]] = True
            wider = np.zeros_like(m); p = np.pad(m, 1)
            for dy in (0, 1, 2):
                for dx in (0, 1, 2): wider |= p[dy:dy + high, dx:dx + wide]
            big = np.zeros((cells, cells)); big[:high, :wide] = wider; touch = np.fft.irfft2(taken * np.conj(np.fft.rfft2(big)), (cells, cells))[:cells - high + 1, :cells - wide + 1]; y, x = np.nonzero(touch < .5)
            if not len(y): continue
            k = (np.maximum(y + high, x + wide) * 4 + y + x).argmin(); score = max(y[k] + high, x[k] + wide) * 4 + y[k] + x[k]
            if best is None or score < best[0]: best = (score, y[k], x[k], q, m)
        if best is None: return None
        _, y, x, q, m = best; full[y:y + m.shape[0], x:x + m.shape[1]] |= m; taken = np.fft.rfft2(full.astype(float)); out.append((q + 1 + [x, y]) / cells)
    return out
