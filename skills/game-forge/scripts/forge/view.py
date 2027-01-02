"""
Pictures with relief, shine and a shadow, drawn here with numpy: what look.py leaves out. A million triangles are no trouble, so the dense model can stand beside the light one that wears its relief.

    from forge import view
    view.beside('out/beside.png', [dense_pieces, 'out/light.glb', 'out/painted.glb'], clay=(True, True, False))         # one row for each, the same sides, the same light

It reads the file as its standard says and as an engine does: the picture of directions in the axes of the picture, hollows, roughness and metal. It is no engine: the last word is the game's own picture.
"""
import math

import numpy as np

from . import rays

CLAY = (.60, .57, .53)
SHADE = (.46, .40, .56)                          # what the shade of a drawn style multiplies a tone by (in light, not in paint): cold, never grey
SUN, WARM, SKY, EARTH = (-.55, .75, .62), (2.5, 2.36, 2.15), (.62, .68, .78), (.30, .27, .24)          # from where, seen by the camera; how much light


def _light(x): x = np.clip(x, 0, 1); return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
def _seen(x): x = np.clip(x, 0, 1); return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)
def _unit(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


class Net:
    """One thing to be drawn: places, directions, triangles, places in the picture (v downwards), and its pictures as arrays."""
    def __init__(self, name, v, n, f, uv=None, tone=None, pictures=None, rough=.8, metal=0., cut=0., double=False):
        self.name, self.v, self.n, self.f, self.uv = name, np.asarray(v, float), np.asarray(n, float), np.asarray(f, np.int64).reshape(-1, 3), None if uv is None else np.asarray(uv, float)
        self.tone = np.broadcast_to(np.asarray(CLAY if tone is None else tone, float), self.v.shape); self.pictures, self.rough, self.metal, self.cut, self.double = pictures or {}, rough, metal, cut, double; self.plain = False


def nets(what, line=False):
    """Whatever there is to draw, as nets: a .glb, pieces of dense.py, parts of shape.py, or a list of them. line: with the dark contour of drawn styles."""
    from . import dense, look
    from .shape import Part
    if isinstance(what, Net): return [what]
    if isinstance(what, dense.Piece): v, n, uv, f, _ = _quick(what) if what.count > 60_000 else dense.corners(what); return [Net(what.name, v, n, f, uv)]
    if isinstance(what, Part): what = look.of([what])[0]
    if isinstance(what, (list, tuple)): return [n for w in what for n in nets(w, line)]
    if not isinstance(what, look.Surface): return [n for s in look.load(str(what)) if line or not s.hull for n in nets(s)]
    s = what; full = lambda im, mode: np.asarray(im.convert(mode), np.float32) / 255; pics = {k: full(im, 'RGBA' if k == 'colour' else 'RGB') for k, im in (('colour', s.image), ('normal', s.maps.get('relief')), ('worn', s.maps.get('map of roughness and metal'))) if im}
    n = Net(s.name, s.p, s.n, s.t, s.uv, s.c, pics, s.matter.get('roughness', .8), s.matter.get('metal', 0.), s.cut, s.double); n.plain = s.unlit or s.hull; return [n]


def _quick(p): t = p.tris(); return p.v, p.normals(), p.uv, t, None


def read(pic, uv):
    """A picture at places (v downwards), between four dots, as an engine reads it."""
    h, w = pic.shape[:2]; x, y = uv[:, 0] * w - .5, uv[:, 1] * h - .5; i, j = np.floor(x).astype(int), np.floor(y).astype(int); a, b = (x - i)[:, None], (y - j)[:, None]; at = lambda i, j: pic[np.clip(j, 0, h - 1), np.clip(i, 0, w - 1)]; return (at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b


def bounds(things, yaw=0., pitch=0.):
    x, y, _ = rays.eye(yaw, pitch); p = np.concatenate([n.v for n in things]); a, b = p @ x, p @ y; return float(a.min()), float(b.min()), float(a.max()), float(b.max())


def draw(what, yaw=0., pitch=0., px=640, frame=None, clay=False, ground=(.155, .145, .16), fine=2, flat=False, sun=SUN, shadow=True, cel=False, raw=False):
    """
    An array (high, wide, 3) from 0 to 1. frame: (x0, y0, x1, y1) in metres as the camera sees them. clay: one matt tone that keeps the relief of its picture. flat: True is its colour and nothing else; a number, .35, darkens by that much what looks aside, and the hollows: what a painter is given.
    cel: as drawn styles are lit: two tones with a hard edge between them, and the dark line.
    raw: instead of the picture, what it is made from, fine times larger: (light, where something is, how near it is), for whoever draws its own hole and line (sprites.py).
    """
    things = nets(what, cel); right, up, back = rays.eye(yaw, pitch)
    if frame is None: b = bounds(things, yaw, pitch); m = .04 * max(b[2] - b[0], b[3] - b[1]); frame = (b[0] - m, b[1] - m, b[2] + m, b[3] + m)
    k = px * fine / (frame[3] - frame[1]); W, H = max(1, int(round((frame[2] - frame[0]) * px / (frame[3] - frame[1])))) * fine, px * fine; at = lambda v: np.stack([(v @ right - frame[0]) * k - .5, (frame[3] - v @ up) * k - .5], 1); V, F, own = [], [], []; n = 0
    for i, t in enumerate(things): V.append(t.v); F.append(t.f + n); own.append(np.full(len(t.f), i)); n += len(t.v)
    V, F, own = np.concatenate(V), np.concatenate(F), np.concatenate(own); q = at(V); face = (lambda a: (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0]))(q[F]); two = np.array([t.double or t.cut > 0 for t in things])[own]; live = np.flatnonzero((face < 0) | two)
    start = np.cumsum([0] + [len(t.v) for t in things]); who, s, deep = rays.front(q[F[live]], (V @ back)[F[live]], W, H); who = np.where(who >= 0, live[who], -1); holed = np.array([t.cut > 0 and 'colour' in t.pictures for t in things])
    if holed.any():                                              # where a picture has a hole, what stands behind it is seen
        y, x = np.nonzero(who >= 0); w = who[y, x]; gone = np.zeros(len(w), bool)
        for i in np.flatnonzero(holed): m = np.flatnonzero(own[w] == i); gone[m] = read(things[i].pictures['colour'], (things[i].uv[F[w[m]] - start[i]] * s[y[m], x[m]][..., None]).sum(1))[:, 3] < things[i].cut
        solid = live[~holed[own[live]]]; w2, s2, d2 = rays.front(q[F[solid]], (V @ back)[F[solid]], W, H); y, x = y[gone], x[gone]; who[y, x] = np.where(w2[y, x] >= 0, solid[w2[y, x]] if len(solid) else -1, -1); s[y, x], deep[y, x] = s2[y, x], d2[y, x]
    im = np.broadcast_to(_light(np.asarray(ground, float)) if not flat else np.asarray(ground, float), (H, W, 3)).copy(); y, x = np.nonzero(who >= 0); w, s = who[y, x], s[y, x].astype(float); first = np.cumsum([0] + [len(t.f) for t in things]); to_sun = _unit(right * sun[0] + up * sun[1] + back * sun[2]); P = (V[F[w]] * s[..., None]).sum(1); away = (1 if not cel else 4) / 1000 * (frame[3] - frame[1]); lit = _shadow(V, F[~np.array([t.cut > 0 or cel and t.plain for t in things])[own]], P + (_face(V, F)[w] * away if cel else 0), to_sun) if shadow and not flat else np.ones(len(P))
    for i, t in enumerate(things):
        m = np.flatnonzero(own[w] == i)
        if not len(m): continue
        c = t.f[w[m] - first[i]]; sh = s[m][..., None]; n = _unit((t.n[c] * sh).sum(1)); tone = (t.tone[c] * sh).sum(1); uv = None if t.uv is None else (t.uv[c] * sh).sum(1); shade, rough, metal = np.ones(len(m)), np.full(len(m), .78 if clay else t.rough), np.full(len(m), 0. if clay else t.metal)
        if uv is not None and 'colour' in t.pictures and not clay: tone = tone * read(t.pictures['colour'], uv)[:, :3]
        if clay: tone = np.broadcast_to(CLAY, tone.shape)
        if uv is not None and 'worn' in t.pictures: a = read(t.pictures['worn'], uv); shade = a[:, 0]; rough, metal = (rough, metal) if clay else (a[:, 1] * t.rough, a[:, 2] * t.metal)
        if uv is not None and 'normal' in t.pictures: n = _leant(t, c, n, read(t.pictures['normal'], uv)[:, :3] * 2 - 1)
        if flat: im[y[m], x[m]] = tone * ((1 - flat + flat * np.clip(n @ back, 0, 1)) * (shade if flat is not True else 1))[:, None] if flat is not True else tone; continue
        if t.plain or cel: k = np.ones(len(m)) if t.plain else np.where((n @ to_sun > .12) & (lit[m] > .35), 1., 0.); im[y[m], x[m]] = _light(tone) * np.where(k[:, None] > 0, 1, SHADE); continue
        n = np.where((n @ back)[:, None] < 0, n - 2 * (n @ back)[:, None] * back, n) if t.double else n; im[y[m], x[m]] = _shine(_light(tone), n, back, to_sun, lit[m], shade, rough, metal)
    if raw: return im, who >= 0, deep
    im = im.reshape(px, fine, W // fine, fine, 3).mean((1, 3)); return np.clip(im, 0, 1) if flat else _seen(im if cel else im / (1 + .18 * im))


def _leant(t, c, n, b):
    """The direction of a dot out of the picture of directions: the face's own way of u, square to the light's, and its hand."""
    a, u = t.v[c], t.uv[c]; e, f, g, h = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0], u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; det = g[:, 0] * -h[:, 1] + g[:, 1] * h[:, 0]; hand = np.where(det < 0, -1., 1.)[:, None]; T = (e * -h[:, 1:] + f * g[:, 1:]) * hand; T = _unit(T - n * (T * n).sum(1, keepdims=True)); B = np.cross(n, T) * hand; return _unit(T * b[:, :1] + B * b[:, 1:2] + n * b[:, 2:])


def _shine(c, n, eye, sun, lit, shade, rough, metal):
    """Sun with its shine, sky and ground: the common way of engines (GGX), and a plain sky to mirror."""
    d = np.clip(n @ sun, 0, 1); v = np.clip(n @ eye, .04, 1); h = _unit(eye + sun); nh = np.clip(n @ h, 0, 1); a = np.maximum(rough, .08) ** 2; f0 = .04 * (1 - metal[:, None]) + c * metal[:, None]; f = f0 + (1 - f0) * (1 - np.clip(eye @ h, 0, 1)) ** 5; D = a ** 2 / (math.pi * (nh ** 2 * (a ** 2 - 1) + 1) ** 2); k = (rough + 1) ** 2 / 8; G = 1 / ((d * (1 - k) + k) * (v * (1 - k) + k)) / 4
    warm, sky, earth = (np.array(x) for x in (WARM, SKY, EARTH)); up = (.5 + .5 * n[:, 1])[:, None]; body = c * (1 - metal[:, None]); out = (body / math.pi * 1.25 + f * np.minimum(D * G, 12)[:, None]) * warm * (d * lit)[:, None] + body * (sky * up + earth * (1 - up)) * .62 * shade[:, None]
    r = 2 * (n @ eye)[:, None] * n - eye; s = np.clip(.5 + r[:, 1] * (.5 + (1 - rough) * 1.5), 0, 1)[:, None]; return out + (f0 + (1 - f0) * (1 - v[:, None]) ** 5 * (1 - rough[:, None]) ** 2) * (sky * 1.1 * s + earth * .8 * (1 - s)) * shade[:, None]


def _face(V, F): a = V[F]; return _unit(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]))


def _shadow(V, F, P, sun, px=900):
    if not len(F): return np.ones(len(P))
    x = _unit(np.cross(sun, [0, 1., 0] if abs(sun[1]) < .95 else [1., 0, 0])); y = np.cross(sun, x); q = np.stack([V @ x, V @ y], 1); low = q.min(0); k = (px - 3) / max((q.max(0) - low).max(), 1e-9); q = (q - low) * k + 1; _, _, deep = rays.front(q[F], (V @ sun)[F], px, px); p = (np.stack([P @ x, P @ y], 1) - low) * k + 1; z = P @ sun + 2.5 / k; out = np.zeros(len(P))
    for dx in (-1.2, 0, 1.2):
        for dy in (-1.2, 0, 1.2): i, j = (np.clip(np.rint(p[:, c] + d).astype(int), 0, px - 1) for c, d in ((0, dx), (1, dy))); out += z > deep[j, i]
    return out / 9


def image(a):
    from PIL import Image
    return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))


def beside(out, things, yaws=(0, 35, 90, 180), pitch=8., px=480, clay=None, names=(), frame=None, cel=False):
    """Several things one under the other, from the same sides, in the same light and at the same size. clay: for each, whether its colour is left out."""
    from . import look
    things = [nets(t, cel) for t in things]; clay = clay or [False] * len(things); rows = []
    if frame is None: b = [bounds(t, y, pitch) for t in things for y in yaws]; m = .04 * max(x[3] - x[1] for x in b); frame = [min(x[0] for x in b) - m, min(x[1] for x in b) - m, max(x[2] for x in b) + m, max(x[3] for x in b) + m]
    for i, (t, c) in enumerate(zip(things, clay)): r = look.row([image(draw(t, y, pitch, px, frame, c, cel=cel)) for y in yaws]); rows.append(look.label(r, names[i]) if i < len(names) else r)
    im = look.column(rows); im.save(out); return out
