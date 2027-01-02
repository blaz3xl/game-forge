"""
Skin, hide, cloth, worn leather, bark: what is seen from near is PAINTED, and not worked out by a formula, which comes out as drawn stripes. The thing itself says to the painter where everything goes:

    forge.py clay ID out/thing.glb            its clay without light, one picture for each region of thing.json: things/ID/clay/REGION.png
    forge.py paint ID REGION                  the painter paints OVER it: same canvas, same outline, same pose, the tones of the sheet
    over.lay(f, 'out/thing.glb', 'forge/things/ID')        code only lays it back (f: a finish.Finish of its pictures)

thing.json:  "over": {"body":  {"what": "the bare body of a lean old fisherman: pores, blotches, veins", "views": ["front", "back", "side"]},
                      "hand":  {"what": "one left hand, turned four times", "pieces": ["hand_l"], "views": [0, 90, 180, 270], "upright": ["hand_l", "middle_01_l"], "mirror": true}}
what      what is seen, in the painter's words, and its matter
views     front, side, back, other, or degrees, or [degrees, degrees upwards]. All that is to be painted has to be seen straight in one of them
pieces    the beginnings of the names of those that are shown; all of them if unsaid. box: [x, y, z, x, y, z] in metres shows only what lies in it
upright   two places in metres, or two bones: the picture is turned until the first stands over the second
mirror    what is painted of one side (x > 0) is laid on the other one too
"""
import json
import math
from pathlib import Path

import numpy as np

from . import dense, rays, view
from .finish import step

GROUND, HIGH = 107 / 255, 1024


def _turn(top, low):
    """The turn that puts the line from low to top upright, its face as near to the front as it can be."""
    up = dense.unit(np.asarray(top, float) - low); side = np.cross(up, [0, 0, 1.]); side = dense.unit(side if np.linalg.norm(side) > .05 else [1., 0, 0]); return np.stack([side, up, np.cross(side, up)])


def _shown(net, how):
    """The triangles of one net that a region shows."""
    ok = np.ones(len(net.f), bool)
    if how.get('pieces') and not net.name.startswith(tuple(how['pieces'])): ok[:] = False
    if how.get('box'): b = np.array(how['box'], float); c = net.v[net.f].mean(1); ok &= ((c >= b[:3]) & (c <= b[3:])).all(1)
    return ok


def _cut(nets, how):
    out = []
    for n in nets:
        ok = _shown(n, how)
        if ok.any(): out.append(view.Net(n.name, n.v, n.n, n.f[ok], n.uv, n.tone, n.pictures, n.rough, n.metal, n.cut, n.double))
    return out


def clay(at, what, regions=None, only=(), colour=False, bones=None, shade=.35):
    """
    Draws the pictures that are painted over, in the folder clay/ of a thing, and writes clay/views.json, which says where each view lies. what: its .glb, or pieces. regions: as in thing.json, where they are read if unsaid.
    colour: with the paint it has already, where it is good, and not as clay. bones: a rig, when what is given has none and `upright` names some.
    """
    from . import sheet
    at = Path(at); told = regions or json.loads((at / 'thing.json').read_text(encoding='utf-8')).get('over') or {}; nets = view.nets(what); (at / 'clay').mkdir(parents=True, exist_ok=True); file = at / 'clay' / 'views.json'; known = json.loads(file.read_text(encoding='utf-8')) if file.exists() else {}; made = []
    if not told: raise SystemExit(f'{at / "thing.json"}: nothing is said in "over": which regions are to be painted, and what each one shows')
    for name, how in told.items():
        if only and name not in only: continue
        some = _cut(nets, how)
        if not some: raise SystemExit(f'clay {name}: nothing of it is there; the pieces are ' + ', '.join(n.name for n in nets))
        R, mid = np.eye(3), np.zeros(3)
        if how.get('upright'):
            if any(isinstance(x, str) for x in how['upright']) and bones is None:
                from .rig import Rig
                bones = Rig(what)
            a, b = (np.array(bones.at(x) if isinstance(x, str) else x, float) for x in how['upright']); R, mid = _turn(a, b), b
        flat = [view.Net(n.name, (n.v - mid) @ R.T, n.n @ R.T, n.f, n.uv, n.tone, n.pictures, n.rough, n.metal, n.cut, n.double) for n in some]; used = np.concatenate([n.v[np.unique(n.f)] for n in flat]); rows = []
        for v in how.get('views', ['front', 'side', 'back']): yaw, pitch = (*v, 0)[:2] if isinstance(v, (list, tuple)) else ({'front': 0, 'three': 35, 'side': 90, 'back': 180, 'other': -90}[v] if isinstance(v, str) else v, 0); x, y, _ = rays.eye(yaw, pitch); a, b = used @ x, used @ y; rows.append([yaw, pitch, [float(a.min()), float(b.min()), float(a.max()), float(b.max())]])
        wide, tall = sum(f[2] - f[0] for *_, f in rows), max(f[3] - f[1] for *_, f in rows); gap = .06 * tall; whole = wide + gap * (len(rows) + 1); aspect = next((a for a in (1., 1.5) if whole / (tall * 1.08) <= a), 1.5); W, H = int(HIGH * aspect), HIGH; k = min(W / whole, H / (tall * 1.08)); im = np.full((H, W, 3), GROUND); x = (W - whole * k) / 2 + gap * k; out = []
        for yaw, pitch, f in rows:
            w, h = int(round((f[2] - f[0]) * k)), int(round((f[3] - f[1]) * k)); y = (H - h) // 2; x0 = int(round(x)); m = 3; pic = view.draw(flat, yaw, pitch, h + 2 * m, [f[0] - m / k, f[1] - m / k, f[0] + (w + m) / k, f[1] + (h + m) / k], not colour, (GROUND,) * 3, 2, shade); im[max(0, y - m):y - m + pic.shape[0], x0 - m:x0 - m + pic.shape[1]] = pic[max(0, m - y):][:H - max(0, y - m), :W - x0 + m]
            out.append({'yaw': yaw, 'pitch': pitch, 'frame': f, 'k': k, 'at': [x0, y], 'turn': R.tolist(), 'mid': mid.tolist()}); x += (f[2] - f[0] + gap) * k
        sheet.drawn(view.image(im), at / 'clay' / f'{name}.png', at / 'sheets' / f'{name}.png'); known[name] = {'size': [W, H], 'views': out, **{x: how[x] for x in ('pieces', 'box', 'mirror') if how.get(x)}}; made.append(name); print(f'  clay {name}: {len(out)} views, {1 / k * 1000:.2f} mm a dot')
    file.write_text(json.dumps(known, indent=1) + '\n', encoding='utf-8'); return made


# ---------------------------------------------------------------- what came back is laid on the thing

def _pool(a, n):
    h, w = a.shape[:2]; return a[:h // n * n, :w // n * n].reshape(h // n, n, w // n, n, *a.shape[2:]).mean((1, 3))


def _wide(a, h, w):
    """A small picture made large again, softly."""
    y, x = (np.clip((np.arange(n) + .5) * m / n - .5, 0, m - 1) for n, m in ((h, a.shape[0]), (w, a.shape[1]))); i, j = y.astype(int), x.astype(int); u, v = (y - i), (x - j); i2, j2 = np.minimum(i + 1, a.shape[0] - 1), np.minimum(j + 1, a.shape[1] - 1); ex = (slice(None),) + (None,) * (a.ndim - 1); r = a[i] * (1 - u[ex]) + a[i2] * u[ex]; ex = (None, slice(None)) + (None,) * (a.ndim - 2); return r[:, j] * (1 - v[ex]) + r[:, j2] * v[ex]


def _soft(a, r):
    from .finish import soft
    return soft(np.asarray(a, np.float32), r) if r >= .5 else np.asarray(a, np.float32)


def filled(im, m):
    """A picture whose ground is filled from what lies beside it, from near to far: a dot read a little beyond the outline is still the thing."""
    m = m.astype(np.float32); steps = [(im * m[..., None], m)]
    while min(steps[-1][1].shape) > 2: a, k = steps[-1]; a, k = (np.pad(x, [(0, s % 2) for s in x.shape[:2]] + [(0, 0)] * (x.ndim - 2), mode='edge') for x in (a, k)); steps.append((_pool(a, 2), _pool(k, 2)))
    a, k = steps[-1]; out = a / np.maximum(k, 1e-6)[..., None] if k.min() > 1e-6 else np.broadcast_to(a.sum((0, 1)) / max(k.sum(), 1e-6), a.shape)
    for a, k in reversed(steps[:-1]): big = _wide(out, *k.shape); s = np.clip(k * 4, 0, 1)[..., None]; out = a / np.maximum(k, 1e-6)[..., None] * s + big * (1 - s)
    return out


def bled(a, on, dots=8):
    """
    What lies beyond a border of the picture takes the value of the border, and the whole rest of the sheet that of what lies nearest: seen from afar a picture is shrunk, and the wide faces of a model for afar cut across the
    corners of its pieces, so what lies between them is read too.
    """
    a, have = np.array(a, np.float32), on.copy()
    for _ in range(dots):
        s, n = np.zeros_like(a), np.zeros(on.shape, np.float32); ex = (...,) + (None,) * (a.ndim - 2)
        for x, y in ((0, 1), (0, -1), (1, 0), (-1, 0)): k = np.roll(have, (x, y), (0, 1)); n += k; s += np.roll(a, (x, y), (0, 1)) * k[ex]
        new = ~have & (n > 0); a[new] = s[new] / n[new][(...,) + (None,) * (a.ndim - 2)]; have |= new
    if have.all() or not have.any(): return a
    far = filled(a.reshape(*on.shape, -1), have).reshape(a.shape); a[~have] = far[~have]; return a


def shaped(im, wide, high, like=None):
    """
    A painter may give back a canvas of another proportion than it was sent. It is cut to that of the order, wide : high, and never stretched: where the outline lies as in `like`, the picture that was sent, or round its middle.
    """
    w, h = im.size; a, b = (h * wide / high, h) if w * high > h * wide else (w, w * high / wide); a, b = min(w, round(a)), min(h, round(b)); x, y = (w - a) / 2, (h - b) / 2
    if like is not None and Path(like).exists() and max(w - a, h - b) > 4:
        from PIL import Image
        got, want = (body(np.asarray(z.convert('RGB'), np.float32) / 255) for z in (im, Image.open(like)))
        if got.any() and want.any():
            (x, y), k = ([np.interp(.5, np.cumsum(s) / s.sum(), np.arange(len(s)) + .5) for s in (m.sum(0), m.sum(1))] for m in (got, want)); x, y = x - k[0] * a / want.shape[1], y - k[1] * b / want.shape[0]
    x, y = round(min(max(x, 0), w - a)), round(min(max(y, 0), h - b)); return im if (a, b) == (w, h) else im.crop((x, y, x + a, y + b))


def body(im):
    """What in a painted picture is no ground: what differs from its border, joined to nothing that is border."""
    edge = np.concatenate([im[:4].reshape(-1, 3), im[-4:].reshape(-1, 3), im[:, :4].reshape(-1, 3), im[:, -4:].reshape(-1, 3)]); g = np.median(edge, 0); off = np.abs(im - g).max(2); hard = max(.035, 3 * float(np.median(np.abs(edge - g).max(1)))); near = off < hard; out = np.zeros(near.shape, bool); out[[0, -1]] = near[[0, -1]]; out[:, [0, -1]] |= near[:, [0, -1]]
    while True:                                                 # the ground spreads from the border as far as it is ground
        n = out.sum()
        for ax in (0, 1):
            for back in (False, True):
                a, b = (np.flip(x, ax) if back else x for x in (out, near)); idx = np.arange(a.shape[ax]).reshape((-1, 1) if ax == 0 else (1, -1)); wall = np.maximum.accumulate(np.where(~b, idx, -1), ax); last = np.maximum.accumulate(np.where(a, idx, -1), ax); a |= b & (last > wall)
        if out.sum() == n: return ~out


def lies(paint, want, rounds=60):
    """
    Where each dot of the clay is found in the painting: (right, down), in dots, for every dot. First the two outlines are brought to the same place and size, then what is left is drawn softly over, as far as the outline asks.
    Gives also how alike they were and are (1: the same).
    """
    n = max(1, round(want.shape[0] / 340))
    if n > 1: a, b = (_pool(np.pad(z, [(0, -s % n) for s in z.shape]), n) for z in (paint, want)); dx, dy, before, after = lies(a, b, rounds); return tuple((_wide(z, *(s * n for s in z.shape)) * n).astype(np.float32)[:want.shape[0], :want.shape[1]] for z in (dx, dy)) + (before, after)
    h, w = want.shape; y, x = np.mgrid[:h, :w].astype(np.float32); same = lambda a: float(np.minimum(a, want).sum() / max(np.maximum(a, want).sum(), 1)); before = same(paint); ends = lambda a: [np.interp([.01, .99], np.cumsum(s) / max(s.sum(), 1e-9), np.arange(len(s))) for s in (a.sum(0), a.sum(1))]
    (p0, p1), (q0, q1) = ends(paint); (a0, a1), (b0, b1) = ends(want); sx, sy = (float(np.clip((p1 - p0) / max(a1 - a0, 1), .85, 1.18)), float(np.clip((q1 - q0) / max(b1 - b0, 1), .85, 1.18))); dx, dy = (p0 + p1) / 2 + (x - (a0 + a1) / 2) * sx - x, (q0 + q1) / 2 + (y - (b0 + b1) / 2) * sy - y; P, Q = _soft(paint, 3), _soft(want, 3); gy, gx = np.gradient(P); at = lambda a: _read(a[..., None], x + dx, y + dy)[..., 0]
    for k in range(rounds):
        o = at(P) - Q; u, v = at(gx), at(gy); l = u * u + v * v + o * o + 1e-4; r = 14 if k < rounds / 2 else 7; m = (np.abs(o) > .02).astype(np.float32); near = _soft(m, r) + .15; dx, dy = dx - _soft(o * u / l, r) / near, dy - _soft(o * v / l, r) / near
        if k % 10 == 9: dx, dy = _soft(dx, 3), _soft(dy, 3)
    return dx, dy, before, same(at(paint.astype(np.float32)))


def _read(a, x, y):
    h, w = a.shape[:2]; i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); u, v = (x - i)[..., None].astype(np.float32), (y - j)[..., None].astype(np.float32); at = lambda i, j: a[np.clip(j, 0, h - 1), np.clip(i, 0, w - 1)]; return (at(i, j) * (1 - u) + at(i + 1, j) * u) * (1 - v) + (at(i, j + 1) * (1 - u) + at(i + 1, j + 1) * u) * v


def _views(at, nets, regions, pictures, say):
    """Each painted view: its colours, tone and detail apart, and how a dot of the thing finds itself in it."""
    from PIL import Image
    at = Path(at); told = json.loads((at / 'clay' / 'views.json').read_text(encoding='utf-8'))
    for name, r in told.items():
        if regions and name not in regions: continue
        f = Path((pictures or {}).get(name) or at / 'sheets' / f'{name}.png')
        if not f.exists(): say(f'  over {name}: not painted yet'); continue
        W, H = r['size']; im = np.asarray(shaped(Image.open(f).convert('RGB'), W, H, at / 'clay' / f'{name}.png'), np.float32) / 255
        some = _cut(nets, r); V = np.concatenate([n.v for n in some]); N = np.cumsum([0] + [len(n.v) for n in some]); T = np.concatenate([n.f + N[i] for i, n in enumerate(some)]); sx, sy = im.shape[1] / W, im.shape[0] / H; m = body(im)
        for o in r['views']:
            pad = .03 * (o['frame'][3] - o['frame'][1]) * o['k']; x0, x1 = (int(round(v)) for v in ((o['at'][0] - pad) * sx, (o['at'][0] + (o['frame'][2] - o['frame'][0]) * o['k'] + pad) * sx)); x0, x1 = max(0, x0), min(im.shape[1], x1); part, mask = im[:, x0:x1], m[:, x0:x1]; yield name, r, o, part, mask, V, T, (sx, sy, x0)


def lay(f, what, at, regions=None, pictures=None, relief=.0005, sharp=.006, much=1., pieces=None, say=print):
    """
    Lays what was painted over the clay on the pictures of a thing. f: a finish.Finish of them (dense.bake, with or without a dense model). what, at: the same that clay() was given. pictures: {region: file}, if they are not
    in the sheets of the thing. relief: metres between the light and the dark of the fine detail, 0 for none: dark lies deep. sharp: metres; what is larger is tone, and is mixed widely between two views; what is
    smaller is detail, and comes from ONE of them. pieces: only on those.
    Gives how well each dot was seen, 0 to 1 (also in f.seen); what nobody saw takes the tone of what lies beside it on the thing. Lay matter() first, this over it, and dust and dirt after it.
    """
    nets = view.nets(what); on = f.of(pieces); p, n = f.place[on].astype(float), f.way[on].astype(float); got = []; D = _dots(f, nets, on); own = D[0]; smooth = _smooth(f, nets, on, D)
    for name, r, o, im, mask, V, T, (sx, sy, x0) in _views(at, nets, regions, pictures, say):
        R, mid = np.array(o['turn']), np.array(o['mid']); right, up, back = rays.eye(o['yaw'], o['pitch']); fr, k = o['frame'], o['k']; h, w = im.shape[:2]; put = lambda q: np.stack([((q @ right - fr[0]) * k + o['at'][0]) * sx - x0 - .5, ((fr[3] - q @ up) * k + o['at'][1]) * sy - .5], 1)
        q = (V - mid) @ R.T; fine = 2; who, _, deep = rays.front(put(q)[T] * fine + .5, (q @ back)[T], w * fine, h * fine); want = _pool((who >= 0).astype(np.float32), fine); dx, dy, before, after = lies(mask.astype(np.float32), want); say(f"  over {name} {o['yaw']:g}: outlines {before * 100:.0f} % alike, {after * 100:.0f} % once it lies on the clay" + ('' if after > .93 else '. LOOK at it: that is another shape, have it painted again'))
        core = _soft(mask, 2) > .98; rich = filled(im, core).astype(np.float32); mm = k * sy; low = filled(_soft(rich * core[..., None], sharp * mm) / np.maximum(_soft(core, sharp * mm), 1e-3)[..., None], _soft(core, sharp * mm) > .05).astype(np.float32); high = rich - low; grey = _soft(np.log(np.maximum(rich @ np.array([.3, .59, .11], np.float32), .02)) - np.log(np.maximum(low @ np.array([.3, .59, .11], np.float32), .02)), 1); busy = _soft(np.abs(high).mean(2), sharp * mm / 2); busy = busy / max(float(busy[core].mean()) if core.any() else 1, 1e-4); gy, gx = np.gradient(grey * relief); slope = np.stack([gx, gy], 2) * mm
        for flip in ((1, -1) if r.get('mirror') else (1,)):
            F = np.array([flip, 1., 1.]); a, b = (p * F - mid) @ R.T, (n * F) @ R.T; s = (smooth * F) @ R.T; xy = put(a); ok = (p[:, 0] * flip >= -1e-4) if r.get('mirror') else np.ones(len(p), bool)
            if r.get('pieces') and flip == 1: ok &= np.array([x.name.startswith(tuple(r['pieces'])) for x in nets] + [False])[own]
            if r.get('box'): B = np.array(r['box'], float); c = p * F; ok &= ((c >= B[:3] - .002) & (c <= B[3:] + .002)).all(1)
            face = s @ back; ok &= (face > .12) & (xy[:, 0] > 1) & (xy[:, 1] > 1) & (xy[:, 0] < w - 2) & (xy[:, 1] < h - 2); i = np.flatnonzero(ok)
            if not len(i): continue
            z = (a[i] @ back); X, Y = xy[i, 0], xy[i, 1]; slack = .0025 + 1.5 / mm * np.sqrt(1 - np.minimum(face[i], 1) ** 2) / np.maximum(face[i], .12); free = np.zeros(len(i), np.float32)
            for ex, ey in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5)): d = deep[np.clip(np.rint((Y + ey) * fine + .5).astype(int), 0, h * fine - 1), np.clip(np.rint((X + ex) * fine + .5).astype(int), 0, w * fine - 1)]; free += (d <= z + slack) & (d > z - .03)
            see = face[i].astype(np.float32) ** 3 * step(.55, 1., free / 5); m = see > .003; i, X, Y, see = i[m], X[m], Y[m], see[m]; X, Y = X + _read(dx[..., None], X, Y)[:, 0], Y + _read(dy[..., None], X, Y)[:, 0]; g = _read(slope, X, Y); world = ((right * g[:, :1] - up * g[:, 1:]) @ R) * F
            got.append((name, i, _read(low, X, Y), _read(high, X, Y), see, see * (.75 + .25 * np.clip(_read(busy[..., None], X, Y)[:, 0], 0, 3)), world.astype(np.float32)))
    f.seen = np.zeros_like(f.rough)
    if not got: say('  over: nothing was laid, for nothing is painted'); return f.seen
    gain = _gains(got, len(p)); low, slopes, high = (np.zeros((len(p), 3), np.float32) for _ in range(3)); wide, best, near = (np.zeros(len(p), np.float32) for _ in range(3))
    for _, i, *_, see, keen, _w in got: np.maximum.at(best, i, see); near[i] = np.maximum(near[i], keen)
    sure = np.zeros(len(p), np.float32)
    for (_, i, l, d, see, keen, g), t in zip(got, gain): a = see ** 2; low[i] += l * t * a[:, None]; wide[i] += a; b = (keen / np.maximum(near[i], 1e-6)) ** 16; high[i] += d * t * b[:, None]; slopes[i] += g * b[:, None]; sure[i] += b
    low /= np.maximum(wide, 1e-6)[:, None]; high /= np.maximum(sure, 1e-6)[:, None]; slopes /= np.maximum(sure, 1e-6)[:, None]; known = step(.03, .16, best); low = beside(p, own, low, known); k = known[:, None] * much; f.colour[on] = np.clip(f.colour[on] * (1 - much) + (low + high * known[:, None]) * much, 0, 1)
    if relief: f.lean[on] = _leant(f, nets, on, -slopes * k, D)
    f.seen[on] = best ** (1 / 3); say(f'  over: {(known > .5).mean() * 100:.0f} % of it was painted, the rest takes the tone of what lies beside it'); return f.seen


def _gains(got, n):
    """One tone for all: what each view is multiplied by, so that two that see the same place say the same of it."""
    k = len(got); A, B = [np.eye(k) * .05], [np.zeros((k, 3))]; full = np.full(n, -1)
    for a in range(k):
        full[:] = -1; full[got[a][1]] = np.arange(len(got[a][1]))
        for b in range(a):
            j = full[got[b][1]]; m = (j >= 0) & (got[b][4] > .04); m[m] &= got[a][4][j[m]] > .04
            if m.sum() < 200: continue
            r = np.zeros(k); r[a], r[b] = 1, -1; A.append(r[None]); B.append(np.median(np.log(np.maximum(got[b][2][m], .02)) - np.log(np.maximum(got[a][2][j[m]], .02)), 0)[None])
    return np.exp(np.clip(np.linalg.lstsq(np.concatenate(A), np.concatenate(B), rcond=None)[0], -.5, .5)).astype(np.float32)


def beside(p, own, tone, known):
    """Where nobody looked: the tone of what lies nearest to it on the same piece, from near to far, in space and not in the picture. own: the piece of each place."""
    _, piece = np.unique(own, return_inverse=True); piece = piece.ravel(); out, have = tone * known[:, None], known.copy(); size_ = float(np.ptp(p, axis=0).max()) or 1.; low = p.min(0); g = np.random.default_rng(3); wide = .004
    while wide < size_ * 2 and (have < .999).any():
        todo = have < .999; s, c = np.zeros((len(p), 3)), np.zeros(len(p))
        for _ in range(4): q = np.floor((p - low) / wide + g.random(3)).astype(np.int64); _, at = np.unique((((q[:, 0] << 16 | q[:, 1]) << 16 | q[:, 2]) << 12) | piece, return_inverse=True); at = at.ravel(); c += np.bincount(at, known)[at]; s += np.stack([np.bincount(at, known * tone[:, j])[at] for j in range(3)], 1)
        m = todo & (c > 1); k = (1 - have[m])[:, None] * np.minimum(1, c[m] / 20)[:, None]; out[m] += s[m] / c[m][:, None] * k; have[m] += k[:, 0]; wide *= 1.6
    left = have < .999
    if left.any() and known.any(): out[left] += (tone * known[:, None]).sum(0) / known.sum() * (1 - have[left])[:, None]                                          # a piece that nobody saw at all
    return out.astype(np.float32)


def _dots(f, nets, on):
    """For each dot of a Finish: its net, its triangle and the shares of its corners."""
    size_ = f.n; who, tri, s = np.full(size_ * size_, -1, np.int16), np.zeros(size_ * size_, np.int64), np.zeros((size_ * size_, 3), np.float32); mine = {v['name'] for v in f.names.values()}
    for i, n in enumerate(nets):
        if n.name not in mine: continue                          # it stands in the way, and has a picture of its own
        if n.uv is None: raise SystemExit(f'over: {n.name!r} has no place in the picture: dense.unfold() first')
        for t, x, y, w in rays.dots((n.uv[n.f] * [1, -1] + [0, 1]) * size_ - .5, size_, size_): at = y * size_ + x; who[at], tri[at], s[at] = i, t, w
    at = np.flatnonzero(on.ravel()); miss = np.flatnonzero(who[at] < 0)
    if len(miss) and len(miss) < len(at):                        # the border that bake() filled: each dot there is the copy of one on the thing
        key = np.ascontiguousarray(f.place[on]).view('V12').ravel(); good = np.flatnonzero(who[at] >= 0); _, one, back = np.unique(key[np.r_[good, miss]], return_index=True, return_inverse=True); src = one[back.ravel()[len(good):]]; ok = src < len(good); a, b = at[miss[ok]], at[good[src[ok]]]; who[a], tri[a], s[a] = who[b], tri[b], s[b]
    return who[at], tri[at], s[at], who[at] >= 0


def _smooth(f, nets, on, D):
    """The direction of the light model at each dot: how straight a view sees it is not asked of its wrinkles."""
    who, tri, s, ok = D; out = f.way[on].astype(np.float32)
    for i, n in enumerate(nets): m = ok & (who == i); out[m] = dense.unit((n.n[n.f[tri[m]]] * s[m][..., None]).sum(1))
    return out


def frames(f, nets, on, D=None):
    """The axes of the picture at each dot: towards u, towards v, outwards, as dense.bake() has them; and which dots have them."""
    who, tri, s, ok = D or _dots(f, nets, on); T, B, N = (np.zeros((len(who), 3), np.float32) for _ in range(3))
    for i, n in enumerate(nets):
        m = np.flatnonzero(ok & (who == i))
        if not len(m): continue
        q = dense.Piece(n.name, n.v, n.f); q.uv = n.uv[n.f] * [1, -1] + [0, 1]; c = n.n[n.f]; t, b = dense._tangents(q, c); w = s[m][..., None]; T[m], B[m], N[m] = (t[tri[m]] * w).sum(1), (b[tri[m]] * w).sum(1), dense.unit((c[tri[m]] * w).sum(1))
    return T, B, N, ok


def _leant(f, nets, on, push, D=None):
    """The relief picture once the skin leans by `push` more (in the axes of the thing)."""
    T, B, N, ok = frames(f, nets, on, D); l = f.lean[on].copy(); d = np.stack([(push * T).sum(1), (push * B).sum(1)], 1); l[ok, :2] += (d * np.maximum(l[:, 2:], .2))[ok]; return l / np.maximum(np.linalg.norm(l, axis=1, keepdims=True), 1e-9)
