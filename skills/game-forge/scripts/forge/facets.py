"""
Does it look polygonal? Nobody sees triangles: what is seen is an outline made of straight pieces, where a round thing should be round.
So the outline is taken from several sides at the size it is played, and each corner of it is asked how many dots of the screen it stands off the
curve it stands for. Under half a dot no eye finds it. A corner that is meant (the edge of a box, a blade) turns much more, and is left alone.

And there is the other half of it: a thing with a round outline and nothing on its skin is felt as polygonal too. So it is also asked how much the light finds
on each piece: folds, seams and creases (a centimetre and more) and the grain of what it is made of (less than that), in degrees that the skin leans.
"""
import math
import random
from PIL import ImageFilter
from . import look
from .shape import cross, dot, size, sub, unit

VIEWS = ((0, 0), (40, 0), (90, 0), (140, 0), (180, 0), (270, 0))
SEEN, MEANT, MOST = .6, 62., .10       # dots a corner may stand off its curve; degrees from which a corner is meant; how much of the outline may be worse


def _joined(s):
    """Corners in one place are one corner: files cut them where the paint or the light changes."""
    at, to = {}, []
    for p in s.p: to.append(at.setdefault(tuple(round(x * 2e4) for x in p), len(at)))
    place = [None] * len(at)
    for p, i in zip(s.p, to): place[i] = p
    return place, [(to[a], to[b], to[c]) for a, b, c in s.t if len({to[a], to[b], to[c]}) == 3]


def outline(s, yaw, pitch=0.):
    """The edges where what is seen ends, and what of them is not behind something else is not asked: chains of corners, in metres of the picture."""
    right, up, eye = look._camera(yaw, pitch); P, T = _joined(s); sides = {}
    for a, b, c in T:
        face = dot(cross(sub(P[b], P[a]), sub(P[c], P[a])), eye) > 0
        for e in ((a, b), (b, c), (c, a)): sides.setdefault((min(e), max(e)), []).append(face)
    flat = [(dot(p, right), dot(p, up)) for p in P]; near = {}
    for (a, b), f in sides.items():
        if len(f) == 1 or (len(f) == 2 and f[0] != f[1]): near.setdefault(a, []).append(b); near.setdefault(b, []).append(a)
    return flat, near


def corners(s, yaw, pitch, dots):
    """For each corner of the outline: how long it is there, how far off its curve it stands (both in dots) and how much it turns."""
    flat, near = outline(s, yaw, pitch)
    for i, ns in near.items():
        if len(ns) != 2: continue
        a, b, c = flat[ns[0]], flat[i], flat[ns[1]]; u, v = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1]); m, n = math.hypot(*u) * dots, math.hypot(*v) * dots
        if m < .25 or n < .25: continue
        turn = abs(math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1]))
        yield (m + n) / 2, min(m, n) * math.tan(turn / 4) / 2, math.degrees(turn), i


def ask(path, px=420, tall=None, most=MOST, top=8, only=()):
    """px: how many dots of the screen the whole thing is high when it is seen nearest in play. Lines to read, and whether it is round enough."""
    all_ = [s for s in look.load(path) if not s.hull and not s.cut and (not only or any(s.name.startswith(o) for o in only))]
    if not all_: return ['  nothing here has an outline of its own (locks of hair are cut by their picture)'], True
    low, high = min(p[1] for s in all_ for p in s.p), max(p[1] for s in all_ for p in s.p); dots = px / (tall or high - low or 1); rows = []
    for s in all_:
        long_ = bad = worst = 0.
        for yaw, pitch in VIEWS:
            for l, off, turn, _ in corners(s, yaw, pitch, dots):
                if turn > MEANT: continue
                long_ += l
                if off > SEEN: bad += l; worst = max(worst, off)
        if long_ > 20 * len(VIEWS) / 6: rows.append((bad, long_, worst, s.name, len(s.t)))
    whole, bad = sum(r[1] for r in rows) or 1., sum(r[0] for r in rows); fine = all(b <= most * l or l < .02 * whole for b, l, *_ in rows)
    lines = [f'  {"ok  " if fine else "LOOK"} {bad / whole * 100:.0f} % of its outline is seen as straight pieces at {px} dots high (at most {most * 100:.0f} % of each piece)']
    for b, l, w, name, t in sorted(rows, reverse=True)[:top]:
        if b: lines.append(f'  {"LOOK" if b / l > most else "ok  "} {name}: {b / l * 100:.0f} % of its own, the worst {w:.1f} dots off, {t} triangles')
    return lines, fine


def _places(s, n, seed=5):
    """Points spread evenly over a piece: triangle and its three shares."""
    area = [size(cross(sub(s.p[b], s.p[a]), sub(s.p[c], s.p[a]))) / 2 for a, b, c in s.t]; g = random.Random(seed)
    for i in g.choices(range(len(s.t)), area, k=n):
        u, v = g.random(), g.random(); u, v = (1 - u, 1 - v) if u + v > 1 else (u, v); yield s.t[i], (1 - u - v, u, v)


def relief(s, n=1500, fold=.01):
    """(folds, grain): how many degrees the skin of a piece leans by its relief, from a centimetre up, and below it. None without a picture of relief."""
    pic = s.maps.get('relief') if s.uv else None
    if not pic: return None
    W, H = pic.size; real = sum(size(cross(sub(s.p[b], s.p[a]), sub(s.p[c], s.p[a]))) for a, b, c in s.t)
    laid = sum(abs((s.uv[b][0] - s.uv[a][0]) * (s.uv[c][1] - s.uv[a][1]) - (s.uv[b][1] - s.uv[a][1]) * (s.uv[c][0] - s.uv[a][0])) for a, b, c in s.t) * W * H
    dot_ = math.sqrt(laid / real) if real and laid else 0                # dots of the picture in a metre
    if not dot_: return None
    soft = pic.convert('RGB').filter(ImageFilter.GaussianBlur(max(.5, fold * dot_ / 2))).load(); hard = pic.convert('RGB').load(); a_ = b_ = 0.
    for t, w in _places(s, n):
        x, y = (int(sum(s.uv[i][k] * q for i, q in zip(t, w)) % 1 * m) % m for k, m in ((0, W), (1, H))); far = [v / 127.5 - 1 for v in soft[x, y]]; near = [v / 127.5 - 1 for v in hard[x, y]]
        a_ += math.degrees(math.atan2(math.hypot(far[0], far[1]), max(.05, far[2]))); b_ += math.degrees(math.hypot(near[0] - far[0], near[1] - far[1]))
    return a_ / n, b_ / n


def _flat_fit(rows, k=4):
    """The value at the middle of the straight law that runs best through the rows ((1, x, y, z), three values): what a plain curve would have there."""
    A = [[sum(r[i] * r[j] for r, _ in rows) + (1e-3 * len(rows) * (i == j and i > 0)) for j in range(k)] + [sum(r[i] * v[c] for r, v in rows) for c in range(3)] for i in range(k)]
    for i in range(k):
        q = A[i][i]
        for j in range(i + 1, k): f = A[j][i] / q; A[j] = [x - f * y for x, y in zip(A[j], A[i])]
    out = [[0.] * 3 for _ in range(k)]
    for i in reversed(range(k)): out[i] = [(A[i][k + c] - sum(A[i][j] * out[j][c] for j in range(i + 1, k))) / A[i][i] for c in range(3)]
    return out[0]


def shaped(s, reach=.03):
    """How many degrees the skin leans by folds that are real shape and not picture: each place beside what the skin within 3 cm of it would have there if it only curved evenly, as a ball, a limb
    or a board does. What turns more than MEANT from its neighbour is an edge or the other side, not a fold."""
    P, T = _joined(s); N = [[0., 0., 0.] for _ in P]; room = 0.
    for a, b, c in T:
        k = cross(sub(P[b], P[a]), sub(P[c], P[a])); room += size(k) / 2
        for i in (a, b, c): N[i] = [x + y for x, y in zip(N[i], k)]
    N = [unit(x) if size(x) else (0., 1., 0.) for x in N]; flat = type('Flat', (), {'p': P, 't': T}); spots, cells = [], {}; n = int(min(9000, max(400, 9000 * room)))      # some twenty-five places within reach of each
    for t, w in _places(flat, n): spots.append(tuple(tuple(sum(v[i][k] * q for i, q in zip(t, w)) for k in range(3)) for v in (P, N)))
    for i, (p, _) in enumerate(spots): cells.setdefault(tuple(math.floor(x / reach) for x in p), []).append(i)
    round_ = [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)]; least = math.cos(math.radians(MEANT)); all_ = 0.; many = 0
    for p, m in spots[:1500]:
        q = tuple(math.floor(x / reach) for x in p); rows = []
        for d in round_:
            for j in cells.get((q[0] + d[0], q[1] + d[1], q[2] + d[2]), ()):
                r = sub(spots[j][0], p)
                if size(r) < reach and dot(spots[j][1], m) > least: rows.append(((1., *(x / reach for x in r)), spots[j][1]))
        if len(rows) < 10: continue
        all_ += math.degrees(math.acos(max(-1., min(1., dot(unit(_flat_fit(rows[:60])), unit(m)))))); many += 1
    return all_ / many if many > 50 else 0.


# What the light should find on a piece of each matter, in degrees (folds and seams, grain). Written from pieces that were liked beside others that were called plastic: the liked coat had 8, the other 2.
WANTED = {'cloth': (6., 3.), 'leather': (4., 3.), 'metal': (2.5, 2.), 'wood': (2.5, 3.), 'skin': (2., 3.)}


def skins(path, matters):
    """matters: {beginning of a piece's name: one of WANTED}, as written in "matter" of thing.json."""
    lines, fine = [], True
    for s in look.load(path):
        m = next((v for k, v in matters.items() if s.name.startswith(k)), None)
        if s.hull or s.cut or m not in WANTED: continue
        got, want = relief(s), WANTED[m]; real = shaped(s) if got else 0.; got = got and (math.hypot(got[0], real), got[1]); ok = bool(got) and got[0] >= want[0] and got[1] >= want[1]; fine &= ok
        lines.append(f'  {"ok  " if ok else "LOOK"} {s.name}, {m}: ' + (f'folds and seams {got[0]:.1f} ({real:.1f} of them real shape), grain {got[1]:.1f} degrees' if got else 'no picture of relief: it will look like plastic') + ('' if ok else f'; {m} that convinces has {want[0]:g} and {want[1]:g}'))
    return lines, fine


# ---- a model for afar, thinned from the near one -------------------------------------------------------------------------------------
def _wears(path):
    """The places of a file in real metres (points packed as whole numbers are metres only once the bones have placed them) and its triangles, those without a picture left out: (v, f, uv of each corner)."""
    import numpy as np
    from . import look
    from .rig import Rig
    some = [s for s in look.load(path) if s.uv and s.t and not s.hull]; V, T, U, n = [], [], [], 0
    if not some: raise SystemExit(f'{path}: nothing in it wears a picture')
    pal = np.array(Rig(path).palette()).reshape(-1, 4, 4).transpose(0, 2, 1) if any(s.skin for s in some) else None
    for s in some:
        v = np.array(s.p, float)
        if s.skin: j, w = (np.array([[x[k] for x in ws] for ws in s.skin], float) for k in (0, 1)); w /= np.maximum(w.sum(1, keepdims=True), 1e-9); m = (pal[j.astype(int)] * w[..., None, None]).sum(1); v = (m[:, :3, :3] * v[:, None]).sum(-1) + m[:, :3, 3]
        t = np.array(s.t, int); V.append(v); T.append(t + n); U.append(np.array(s.uv, float)[t]); n += len(v)
    return np.concatenate(V), np.concatenate(T), np.concatenate(U)


def strays(near, far, size=1024):
    """
    The faces of a thinned model that wear the paint of another place, a strip of somebody else's skin: each is asked at seven spots whose paint it reads, by the near model of the same picture. near, far: (places, triangles, uv of
    each corner). Gives the square centimetres of each of them, the largest first: a share of the whole says nothing, for one such face in a cheek is seen by everybody.
    """
    import numpy as np
    from . import rays
    (v, f, uv), (w, g, at) = near, far; tall = float(np.ptp(v, axis=0).max()); first, last = np.full((size * size, 3), np.inf), np.full((size * size, 3), np.inf)        # left and right may share a place: both are kept
    for t, x, y, s in rays.dots(uv * size - .5, size, size): d = y * size + x; p = (v[f[t]] * s[..., None]).sum(1); last[d] = p; new = np.isinf(first[d, 0]); first[d[new][::-1]] = p[new][::-1]
    spots = np.array([[1, 1, 1], [8, 1, 1], [1, 8, 1], [1, 1, 8], [4, 4, 1], [1, 4, 4], [4, 1, 4]], float); spots /= spots.sum(1, keepdims=True); own, u = np.einsum('sk,nkj->nsj', spots, w[g]), np.einsum('sk,nkj->nsj', spots, at) * size - .5
    off = np.full(own.shape[:2], np.inf)
    for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        q = np.clip(np.rint(u).astype(int) + [dx, dy], 0, size - 1); d = q[..., 1] * size + q[..., 0]
        for a in (first, last): z = a[d]; z = np.where(np.isinf(z), 1e9, z); off = np.minimum(off, np.linalg.norm(z - own, axis=-1))
    a = w[g]; long_ = np.max([np.linalg.norm(a[:, k] - a[:, k - 1], axis=1) for k in range(3)], 0); area = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1) / 2 * 1e4; wrong = (off > (.015 * tall + .35 * long_)[:, None]).sum(1) >= 2; return np.sort(area[wrong])[::-1]


def paint(near, far):
    """Lines to read, and whether all is well: does a model for afar wear its own paint?"""
    a, b = _wears(near), _wears(far); got = strays(a, b); tall = float((a[0].max(0) - a[0].min(0)).max()); limit = (tall / 1.8) ** 2; fine = not len(got) or got[0] <= limit       # a thumbnail on a person
    return [f'  {"ok  " if fine else "LOOK"} ' + (f'{len(got)} faces wear the paint of another place, the largest of {got[0]:.1f} cm2' if len(got) else 'every face wears its own paint') + ('' if fine else f' (at most {limit:.1f}): thin it with its seams kept, as dense.light() does, and the middle line too where left and right share one place of the picture')], fine
