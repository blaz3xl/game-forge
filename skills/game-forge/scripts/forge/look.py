"""
Pictures of what has been made, drawn here in plain Python: front, profile, back, in clay or in colour, beside the sheet, before and
after. Good enough to judge shape, proportion and colour borders; the last word is always the game's own picture.
"""
import io
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .glb import Glb
from .mat import apply, chain, turnv, world
from .shape import cross, expand, sub, unit

VIEWS = {'front': 0, 'three': 35, 'side': 90, 'back': 180, 'other': -90}


class Surface:
    """What is drawn: places, normals, colours or a picture, triangles; and the bones that move it, if it has them."""
    def __init__(self, name, p, n, c, t, uv=None, image=None, unlit=False, hull=False, glow=0., skin=None, cut=False):
        self.cut = cut
        self.name, self.p, self.n, self.c, self.t, self.uv, self.image = name, p, n, c, t, uv, image
        self.unlit, self.hull, self.glow, self.skin = unlit, hull, glow, skin

    def posed(self, palette):
        """palette: bone number -> matrix from the resting place to where the bone is now."""
        if not self.skin: return self
        P, N = [], []
        for p, n, ws in zip(self.p, self.n, self.skin):
            x, y, z, a, b, c = 0., 0., 0., 0., 0., 0.
            for j, w in ws:
                if w <= 0: continue
                m = palette[j]
                q, r = apply(m, p), turnv(m, n)
                x += q[0] * w; y += q[1] * w; z += q[2] * w; a += r[0] * w; b += r[1] * w; c += r[2] * w
            P.append((x, y, z)); N.append(unit((a, b, c)))
        s = Surface(self.name, P, N, self.c, self.t, self.uv, self.image, self.unlit, self.hull, self.glow, None, self.cut)
        return s


def of(parts):
    """Surfaces of pieces that are still being made."""
    out, open_ = [], {}
    for p in parts:
        e = expand(p)
        if p.image and p.image not in open_: open_[p.image] = Image.open(p.image).convert('RGBA')
        out.append(Surface(p.name, e['p'], e['n'], e['c'], e['t'], e['uv'], open_.get(p.image), p.unlit, p.hull, p.glow, None, p.cut))
    return out


def load(path, only=None):
    """Surfaces of a finished file, each piece with its name."""
    g = Glb(path)
    doc, out, pics = g.doc, [], {}
    places = world(doc['nodes'])
    for i, node in enumerate(doc['nodes']):
        if 'mesh' not in node or only and not only(node.get('name', '')): continue
        for pr in doc['meshes'][node['mesh']]['primitives']:
            if pr.get('mode', 4) != 4: continue
            at = pr['attributes']
            p = g.read(at['POSITION'])
            idx = g.read(pr['indices']) if 'indices' in pr else list(range(len(p)))
            t = [tuple(idx[k:k + 3]) for k in range(0, len(idx) - 2, 3)]
            if 'NORMAL' in at: n = g.read(at['NORMAL'])
            else:
                acc = [[0., 0., 0.] for _ in p]
                for a, b, c in t:
                    m = cross(sub(p[b], p[a]), sub(p[c], p[a]))
                    for q in (a, b, c): acc[q] = [x + y for x, y in zip(acc[q], m)]
                n = [unit(x) for x in acc]
            mat = doc.get('materials', [{}])[pr['material']] if 'material' in pr else {}
            pbr = mat.get('pbrMetallicRoughness', {})
            base = pbr.get('baseColorFactor', [1, 1, 1, 1])
            c = g.read(at['COLOR_0']) if 'COLOR_0' in at else [(1, 1, 1)] * len(p)
            c = [tuple(_srgb(x * b) for x, b in zip(q[:3], base)) for q in c]
            pic, uv = None, None
            if 'baseColorTexture' in pbr and 'TEXCOORD_0' in at:
                src = doc['textures'][pbr['baseColorTexture']['index']].get('source')
                if src is not None and src not in pics:
                    raw = g.picture(src)
                    pics[src] = Image.open(io.BytesIO(raw)).convert('RGBA') if raw else None
                pic, uv = pics.get(src), g.read(at['TEXCOORD_0'])
            skin = None
            if 'skin' in node and 'JOINTS_0' in at:
                skin = [tuple(zip(j, w)) for j, w in zip(g.read(at['JOINTS_0']), g.read(at['WEIGHTS_0']))]
            elif places[i] != chain(): p, n = [apply(places[i], q) for q in p], [unit(turnv(places[i], q)) for q in n]
            out.append(Surface(node.get('name', f'node{i}'), p, n, c, t, uv, pic if uv else None, 'KHR_materials_unlit' in mat.get('extensions', {}), mat.get('name') == 'line', max(mat.get('emissiveFactor', [0])), skin, mat.get('alphaMode') == 'MASK'))
    return out


def _srgb(x):
    x = max(0., min(1., x))
    return x * 12.92 if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055


def bounds(surfaces, yaw=0., pitch=0.):
    r = _camera(yaw, pitch)
    xs, ys = [], []
    for s in surfaces:
        for p in s.p:
            xs.append(p[0] * r[0][0] + p[1] * r[0][1] + p[2] * r[0][2]); ys.append(p[0] * r[1][0] + p[1] * r[1][1] + p[2] * r[1][2])
    return min(xs), min(ys), max(xs), max(ys)


def _camera(yaw, pitch):
    """Right, up and towards the eye. yaw 0 looks at the face, 90 at the character's left profile."""
    a, b = math.radians(yaw), math.radians(pitch)
    back = (math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b))
    right = (math.cos(a), 0., -math.sin(a))
    up = cross(back, right)
    return right, up, back


def draw(surfaces, yaw=0., pitch=0., px=640, frame=None, clay=False, back=(58, 54, 60), fine=2, wide=None):
    """
    A picture px high. frame = (x0, y0, x1, y1) in metres as the camera sees them; None = whatever fits. clay = one matt tone with a
    strong side light, which hides nothing. fine = how many times larger it is drawn before it is shrunk.
    """
    right, up, eye = _camera(yaw, pitch)
    if frame is None:
        b = bounds(surfaces, yaw, pitch)
        m = .04 * max(b[2] - b[0], b[3] - b[1])
        frame = (b[0] - m, b[1] - m, b[2] + m, b[3] + m)
    k = px * fine / (frame[3] - frame[1])
    W, H = max(1, int((frame[2] - frame[0]) * k)), px * fine
    if wide: W = wide * fine
    im = Image.new('RGB', (W, H), back)
    out, deep = im.load(), [-1e9] * (W * H)
    key, rim = unit((right[0] * -.55 + up[0] * .6 + eye[0] * .6, right[1] * -.55 + up[1] * .6 + eye[1] * .6, right[2] * -.55 + up[2] * .6 + eye[2] * .6)), right
    cx = (frame[0] + frame[2]) / 2
    for s in surfaces:
        if clay and s.hull: continue
        pic = None if clay or not s.image else s.image.load()
        tex, (tw, th) = (s.image.load(), s.image.size) if s.image else (None, (0, 0))
        X = [(W / 2 + (p[0] * right[0] + p[1] * right[1] + p[2] * right[2] - cx) * k, H - (p[0] * up[0] + p[1] * up[1] + p[2] * up[2] - frame[1]) * k, p[0] * eye[0] + p[1] * eye[1] + p[2] * eye[2]) for p in s.p]
        L = []
        for n in s.n:
            d = n[0] * key[0] + n[1] * key[1] + n[2] * key[2]
            e = max(0., n[0] * rim[0] + n[1] * rim[1] + n[2] * rim[2])
            if clay: L.append(max(.12, .2 + .8 * max(0., d)) + .12 * e)
            elif s.unlit: L.append(1.)
            else: L.append(min(1.25, .5 + .62 * max(0., .5 + .5 * d) + s.glow))
        for a, b, c in s.t:
            x0, y0, z0 = X[a]; x1, y1, z1 = X[b]; x2, y2, z2 = X[c]
            area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if area >= -1e-9:
                if not s.cut or area < 1e-9: continue
                (b, c), (x1, y1, z1), (x2, y2, z2) = (c, b), (x2, y2, z2), (x1, y1, z1)      # the other face of something thin
                area = -area
            lo, hi = max(0, math.ceil(min(y0, y1, y2) - .5)), min(H - 1, math.floor(max(y0, y1, y2) - .5))
            le, ri = max(0, math.ceil(min(x0, x1, x2) - .5)), min(W - 1, math.floor(max(x0, x1, x2) - .5))
            if lo > hi or le > ri: continue
            la, lb, lc = L[a], L[b], L[c]
            ca, cb, cc = ((.72, .69, .65),) * 3 if clay else (s.c[a], s.c[b], s.c[c])
            q = 1 / area
            du, dv = (y2 - y0) * q, -(y1 - y0) * q
            for y in range(lo, hi + 1):
                py = y + .5 - y0
                pu, pv = -(x2 - x0) * py * q, (x1 - x0) * py * q
                row = y * W
                for x in range(le, ri + 1):
                    pxx = x + .5 - x0
                    v, w = pxx * du + pu, pxx * dv + pv
                    u = 1 - v - w
                    if u < -1e-6 or v < -1e-6 or w < -1e-6: continue
                    z = u * z0 + v * z1 + w * z2
                    if z <= deep[row + x]: continue
                    if s.uv and (pic or s.cut and s.image):
                        # Between four points of the picture, as a game does: seen from near it is soft and never made of squares.
                        ta, tb, tc = s.uv[a], s.uv[b], s.uv[c]
                        gx, gy = (u * ta[0] + v * tb[0] + w * tc[0]) * tw - .5, (u * ta[1] + v * tb[1] + w * tc[1]) * th - .5
                        ix, iy = math.floor(gx), math.floor(gy)
                        fx, fy = gx - ix, gy - iy
                        i0, i1, j0, j1 = min(tw - 1, max(0, ix)), min(tw - 1, max(0, ix + 1)), min(th - 1, max(0, iy)), min(th - 1, max(0, iy + 1))
                        t0, t1, t2, t3 = tex[i0, j0], tex[i1, j0], tex[i0, j1], tex[i1, j1]
                        m0, m1, m2, m3 = (1 - fx) * (1 - fy), fx * (1 - fy), (1 - fx) * fy, fx * fy
                        if s.cut and t0[3] * m0 + t1[3] * m1 + t2[3] * m2 + t3[3] * m3 < 128: continue
                    deep[row + x] = z
                    l = (u * la + v * lb + w * lc) * 255
                    r_, g_, b_ = u * ca[0] + v * cb[0] + w * cc[0], u * ca[1] + v * cb[1] + w * cc[1], u * ca[2] + v * cb[2] + w * cc[2]
                    if pic:
                        r_ *= (t0[0] * m0 + t1[0] * m1 + t2[0] * m2 + t3[0] * m3) / 255
                        g_ *= (t0[1] * m0 + t1[1] * m1 + t2[1] * m2 + t3[1] * m3) / 255
                        b_ *= (t0[2] * m0 + t1[2] * m1 + t2[2] * m2 + t3[2] * m3) / 255
                    out[x, y] = (min(255, int(r_ * l)), min(255, int(g_ * l)), min(255, int(b_ * l)))
    return im.resize((max(1, W // fine), px), Image.LANCZOS) if fine > 1 else im


def label(im, text, tall=26):
    out = Image.new('RGB', (im.width, im.height + tall), (24, 22, 26))
    out.paste(im, (0, tall))
    try: font = ImageFont.load_default(15)
    except TypeError: font = ImageFont.load_default()
    ImageDraw.Draw(out).text((8, 5), text, fill=(222, 214, 200), font=font)
    return out


def row(ims, gap=6, back=(24, 22, 26)):
    h = max(i.height for i in ims)
    out = Image.new('RGB', (sum(i.width for i in ims) + gap * (len(ims) - 1), h), back)
    x = 0
    for i in ims:
        out.paste(i, (x, (h - i.height) // 2)); x += i.width + gap
    return out


def column(ims, gap=6, back=(24, 22, 26)):
    out = Image.new('RGB', (max(i.width for i in ims), sum(i.height for i in ims) + gap * (len(ims) - 1)), back)
    y = 0
    for i in ims: out.paste(i, (0, y)); y += i.height + gap
    return out


def turnaround(surfaces, views=('front', 'side', 'back'), px=640, clay=False, frame=None, title=''):
    """The same views as the sheet, all at one scale, so that they can be laid beside it."""
    tall = frame or None
    if not tall:
        b = [bounds(surfaces, VIEWS[v]) for v in views]
        lo, hi = min(x[1] for x in b), max(x[3] for x in b)
        m = (hi - lo) * .04
        tall = (None, lo - m, None, hi + m)
    ims = []
    for v in views:
        b = bounds(surfaces, VIEWS[v])
        half = max(-b[0], b[2]) * 1.06
        f = (-half, tall[1], half, tall[3]) if tall[0] is None else tall
        ims.append(label(draw(surfaces, VIEWS[v], 0, px, f, clay), f'{title} {v}'.strip()))
    return row(ims)


def head(surfaces, names=('face', 'head', 'skull'), grow=.35):
    """A frame round the head, for the close pictures a face is judged by."""
    pts = [p for s in surfaces for p in s.p if any(s.name.startswith(n) for n in names)]
    if not pts: return None
    lo, hi = min(p[1] for p in pts), max(p[1] for p in pts)
    h, m = hi - lo, (hi - lo) * grow
    half = h / 2 + m
    return (-half, lo - m, half, hi + m)
