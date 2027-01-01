"""
Pictures of what has been made, drawn here in plain Python: front, profile, back, in clay or in colour, beside the sheet, before and
after. Good enough to judge shape, proportion and colour borders; the last word is always the game's own picture.
"""
import copy
import io
import math
import zlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .glb import Glb, emission
from .mat import apply, chain, turnv, world
from .shape import Part, add, cross, dot, expand, mul, size, sub, unit

VIEWS = {'front': 0, 'three': 35, 'side': 90, 'back': 180, 'other': -90}


class Surface:
    """What is drawn: places, normals, colours or a picture, triangles; and the bones that move it, if it has them."""
    def __init__(self, name, p, n, c, t, uv=None, image=None, unlit=False, hull=False, glow=None, skin=None, cut=0., clear=0., double=False, matter=None):
        self.cut, self.clear, self.double = cut, clear, double       # from which share of its picture on it is solid; how much is seen through; both faces
        self.matter, self.maps = matter or {}, {}                    # what it is made of, to be compared; maps = its relief and its roughness, as pictures
        self.name, self.p, self.n, self.c, self.t, self.uv, self.image = name, p, n, c, t, uv, image
        self.unlit, self.hull, self.glow, self.skin = unlit, hull, glow, skin      # glow = the colour it gives, or None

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
        return self._at(P, N)

    def moved(self, m):
        """The whole thing where a matrix puts it: a weapon in the hand."""
        return self._at([apply(m, p) for p in self.p], [unit(turnv(m, q)) for q in self.n])

    def _at(self, p, n):
        s = copy.copy(self)
        s.p, s.n, s.skin = p, n, None
        return s


def of(parts):
    """Surfaces of pieces that are still being made."""
    out, open_ = [], {}
    for p in parts:
        e = expand(p)
        if p.image and p.image not in open_: open_[p.image] = Image.open(p.image).convert('RGBA')
        out.append(Surface(p.name, e['p'], e['n'], e['c'], e['t'], e['uv'], open_.get(p.image), p.unlit, p.hull, _shine(*(emission(p) or ((0, 0, 0), 1))), None, .5 if p.cut is True else float(p.cut), p.clear, p.double))
    return out


def _shine(c, strength=1.):
    """The colour a thing gives by itself, as the eye sees it."""
    return tuple(_srgb(x * strength) for x in c) if max(c) > 0 else None


def _source(doc, i):
    """The picture of a texture. A .webp (and others) say it inside an extension, and there is no plain one beside it."""
    t = doc['textures'][i]
    for x in ('EXT_texture_webp', 'EXT_texture_avif'):
        if x in t.get('extensions', {}): return t['extensions'][x].get('source')
    return t.get('source')


def load(path, only=None):
    """Surfaces of a finished file, each piece with its name."""
    g = Glb(path)
    doc, out, pics = g.doc, [], {}
    places = world(doc['nodes'])

    def picture(i):
        src = _source(doc, i)
        if src not in pics:
            raw, pics[src] = g.picture(src) if src is not None else None, None
            try: pics[src] = Image.open(io.BytesIO(raw)).convert('RGBA') if raw else None
            except Exception: pass
            if not pics[src]: print(f'{path}: one of its pictures cannot be opened here: what wears it is shown in its plain colour')
        return pics[src]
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
                pic, uv = picture(pbr['baseColorTexture']['index']), g.read(at['TEXCOORD_0'])
            skin = None
            if 'skin' in node and 'JOINTS_0' in at:
                skin = [tuple(zip(j, w)) for j, w in zip(g.read(at['JOINTS_0']), g.read(at['WEIGHTS_0']))]
            elif places[i] != chain(): p, n = [apply(places[i], q) for q in p], [unit(turnv(places[i], q)) for q in n]
            out.append(Surface(node.get('name', f'node{i}'), p, n, c, t, uv, pic if uv else None, 'KHR_materials_unlit' in mat.get('extensions', {}), mat.get('name') == 'line',
                               _shine(mat.get('emissiveFactor', [0, 0, 0]), mat.get('extensions', {}).get('KHR_materials_emissive_strength', {}).get('emissiveStrength', 1.)), skin,
                               mat.get('alphaCutoff', .5) if mat.get('alphaMode') == 'MASK' else 0., 1. - base[3] if mat.get('alphaMode') == 'BLEND' else 0., mat.get('doubleSided', False), _matter(g, mat)))
            if out[-1].uv or 'TEXCOORD_0' in at:
                out[-1].uv = out[-1].uv or g.read(at['TEXCOORD_0'])
                out[-1].maps = {k: picture(x['index']) for k, x in (('relief', mat.get('normalTexture')), ('map of roughness and metal', pbr.get('metallicRoughnessTexture'))) if x}
    return out


def _matter(g, mat):
    """What a thing is made of, apart from its colour: numbers, and a mark of each further picture."""
    pbr, out = mat.get('pbrMetallicRoughness', {}), {}
    out['roughness'], out['metal'] = round(pbr.get('roughnessFactor', 1.), 3), round(pbr.get('metallicFactor', 1.), 3)
    out['glow'] = (*(round(x, 3) for x in mat.get('emissiveFactor', [0, 0, 0])), mat.get('extensions', {}).get('KHR_materials_emissive_strength', {}).get('emissiveStrength', 1.))
    out['transparency'] = (mat.get('alphaMode', 'OPAQUE'), round(pbr.get('baseColorFactor', [1, 1, 1, 1])[3], 3), mat.get('alphaCutoff', .5))
    for name, t in (('relief', mat.get('normalTexture')), ('map of roughness and metal', pbr.get('metallicRoughnessTexture'))):
        src = _source(g.doc, t['index']) if t else None
        out[name] = zlib.crc32(g.picture(src) or b'') if src is not None else None
    return out


def _srgb(x):
    x = max(0., min(1., x))
    return x * 12.92 if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055


def sticks(rig, w, tone='#c9b48a', marks='#7d8ea6'):
    """A skeleton that has no body yet, as a figure of thin bones: a bank of motions is nothing else, and its clips have to be seen too."""
    out = []
    for j in rig.joints:
        p = rig.parent[j]
        if p not in rig.joints: continue
        a, b = w[p][12:15], w[j][12:15]
        d = sub(b, a); far = size(d)
        # The way from the floor to the hips is no bone, nor is a mark on the spot.
        if far < .004 or size(a) < 1e-3 and far > .3: continue
        t = unit(d); x = unit(cross(t, (0, 0, 1) if abs(t[2]) < .9 else (1, 0, 0))); y = cross(t, x)
        r, mid = min(.032, .11 * far + .002), add(a, mul(d, .22))
        v = [a, *(add(mid, mul(q, r * s)) for q, s in ((x, 1), (y, 1), (x, -1), (y, -1))), b]
        f = [(0, 1 + (k + 1) % 4, 1 + k) for k in range(4)] + [(5, 1 + k, 1 + (k + 1) % 4) for k in range(4)]
        e = expand(Part(rig.names[j], v, f, marks if rig.names[j].lower().rstrip('0123456789').endswith(('r', 'right')) else tone).set(crease=20))
        out.append(Surface(rig.names[j], e['p'], e['n'], e['c'], e['t'], double=True))
    return out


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


def draw(surfaces, yaw=0., pitch=0., px=640, frame=None, clay=False, back=(58, 54, 60), fine=2, wide=None, light=None):
    """
    A picture px high. frame = (x0, y0, x1, y1) in metres as the camera sees them; None = whatever fits. clay = one matt tone with a
    strong side light, which hides nothing. fine = how many times larger it is drawn before it is shrunk.
    light = one of LIGHTS: a place in the world instead of the lamp that goes with the camera.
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
    for s in sorted(surfaces, key=lambda s: s.clear > 0 and not clay):          # glass last: what is behind it is there already
        if clay and s.hull: continue
        thick, give = 1. if clay else 1. - s.clear, None if clay else s.glow
        pic = None if clay or not s.image else s.image.load()
        tex, (tw, th) = (s.image.load(), s.image.size) if s.image else (None, (0, 0))
        X = [(W / 2 + (p[0] * right[0] + p[1] * right[1] + p[2] * right[2] - cx) * k, H - (p[0] * up[0] + p[1] * up[1] + p[2] * up[2] - frame[1]) * k, p[0] * eye[0] + p[1] * eye[1] + p[2] * eye[2]) for p in s.p]
        L = []
        for n in s.n:
            d = n[0] * key[0] + n[1] * key[1] + n[2] * key[2]
            e = max(0., n[0] * rim[0] + n[1] * rim[1] + n[2] * rim[2])
            if clay: L.append(max(.12, .2 + .8 * max(0., d)) + .12 * e)
            elif s.unlit: L.append(1.)
            else: L.append(.5 + .62 * max(0., .5 + .5 * d))
        tint = None
        if light and not clay and not s.unlit: tint, L = [tuple(x * y for x, y in zip(c, _lit(p, n, light, s.double))) for p, n, c in zip(s.p, s.n, s.c)], [1.] * len(s.p)
        for a, b, c in s.t:
            x0, y0, z0 = X[a]; x1, y1, z1 = X[b]; x2, y2, z2 = X[c]
            area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if area >= -1e-9:
                if not (s.cut or s.double) or area < 1e-9: continue
                (b, c), (x1, y1, z1), (x2, y2, z2) = (c, b), (x2, y2, z2), (x1, y1, z1)      # the other face of something thin
                area = -area
            lo, hi = max(0, math.ceil(min(y0, y1, y2) - .5)), min(H - 1, math.floor(max(y0, y1, y2) - .5))
            le, ri = max(0, math.ceil(min(x0, x1, x2) - .5)), min(W - 1, math.floor(max(x0, x1, x2) - .5))
            if lo > hi or le > ri: continue
            la, lb, lc = L[a], L[b], L[c]
            ca, cb, cc = ((.72, .69, .65),) * 3 if clay else (tint[a], tint[b], tint[c]) if tint else (s.c[a], s.c[b], s.c[c])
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
                        if s.cut and t0[3] * m0 + t1[3] * m1 + t2[3] * m2 + t3[3] * m3 < 255 * s.cut: continue
                    if thick >= 1: deep[row + x] = z
                    l = (u * la + v * lb + w * lc) * 255
                    r_, g_, b_ = u * ca[0] + v * cb[0] + w * cc[0], u * ca[1] + v * cb[1] + w * cc[1], u * ca[2] + v * cb[2] + w * cc[2]
                    if give: gr, gg, gb = give
                    if pic:
                        r_ *= (t0[0] * m0 + t1[0] * m1 + t2[0] * m2 + t3[0] * m3) / 255
                        g_ *= (t0[1] * m0 + t1[1] * m1 + t2[1] * m2 + t3[1] * m3) / 255
                        b_ *= (t0[2] * m0 + t1[2] * m1 + t2[2] * m2 + t3[2] * m3) / 255
                    r_, g_, b_ = r_ * l, g_ * l, b_ * l
                    if give:
                        if pic: gr, gg, gb = gr * (t0[0] * m0 + t1[0] * m1 + t2[0] * m2 + t3[0] * m3) / 255, gg * (t0[1] * m0 + t1[1] * m1 + t2[1] * m2 + t3[1] * m3) / 255, gb * (t0[2] * m0 + t1[2] * m1 + t2[2] * m2 + t3[2] * m3) / 255
                        r_, g_, b_ = r_ + gr * 255, g_ + gg * 255, b_ + gb * 255
                        most = max(r_, g_, b_) / 255
                        if most > 1:                                    # too bright for the picture: a little whiter, and still of its colour
                            pale = .4 * (1 - 1 / most); r_, g_, b_ = (q / most + (255 - q / most) * pale for q in (r_, g_, b_))
                    if thick < 1:
                        o = out[x, y]; r_, g_, b_ = o[0] + (r_ - o[0]) * thick, o[1] + (g_ - o[1]) * thick, o[2] + (b_ - o[2]) * thick
                    out[x, y] = (min(255, int(r_)), min(255, int(g_)), min(255, int(b_)))
    return im.resize((max(1, W // fine), px), Image.LANCZOS) if fine > 1 else im


# Four places that every game has. sun: from where (x to the left of the character, y up, z before it) and how much of each colour; or a fire, which stands somewhere
# and weakens with distance. sky and ground: what comes from above and from below without any sun.
LIGHTS = {
    'noon': {'sun': ((.45, 1., .55), (1.05, 1., .9)), 'sky': (.3, .34, .4), 'ground': (.16, .15, .13), 'back': (126, 142, 158)},
    'against the sun': {'sun': ((-.35, .45, -1.), (1.15, .95, .7)), 'sky': (.34, .38, .46), 'ground': (.17, .16, .15), 'back': (196, 188, 170)},
    'shade': {'sun': None, 'sky': (.5, .55, .64), 'ground': (.2, .2, .2), 'back': (88, 94, 100)},
    'by a fire': {'fire': ((.9, .5, 1.2), (1.25, .68, .3)), 'sky': (.08, .1, .17), 'ground': (.07, .05, .04), 'back': (18, 20, 28)},
}


def _lit(p, n, light, double=False):
    up = .5 + .5 * n[1]; got = [a * up + b * (1 - up) for a, b in zip(light['sky'], light['ground'])]
    if light.get('fire'): at, tone = light['fire']; way = sub(at, p); far = size(way); much = 1.6 / (.6 + far * far)
    elif light['sun']: (way, tone), much = light['sun'], 1.
    else: return got
    d = dot(n, unit(way)); d = max(0., abs(d) * (1. if d > 0 else .6) if double else d) * much
    return [g + t * d for g, t in zip(got, tone)]


def lights(file, views=('front', 'back'), px=480, near=False, clip=None, at=0.):
    """One thing in four lights, and how bright it is in each. It shows paint that carries its own light, tones that burn or drown, and faces turned inwards; no cast shadows, no shine."""
    s = load(file)
    if clip:
        from .rig import Rig
        rig = Rig(file)
        if clip not in rig.clips: raise SystemExit(f'there is no clip {clip!r}: ' + ', '.join(rig.clips))
        pal = rig.palette(w=rig.world(clip, at)); s = [x.posed(pal) for x in s]
    for v in views:
        if v not in VIEWS: raise SystemExit(f'there is no view {v!r}: ' + ', '.join(VIEWS))
    frame = head(s) if near else None; rows, lines = [], []
    if near and not frame: raise SystemExit('no piece is called face, head or skull: leave --head out')
    for name, light in LIGHTS.items():
        ims = [draw(s, VIEWS[v], 0., px, frame, back=light['back'], fine=1, light=light) for v in views]
        seen = [p for im in ims for p in im.getdata() if max(abs(a - b) for a, b in zip(p, light['back'])) > 3]; n = max(1, len(seen)); shine = [.3 * r + .59 * g + .11 * b for r, g, b in seen]
        lines.append(f'  {name:<16} mean {sum(shine) / n / 2.55:3.0f} %, drowned in black {100 * sum(x < 10 for x in shine) / n:.0f} %, burnt {100 * sum(min(p) > 250 for p in seen) / n:.0f} %')
        rows.append(label(row(ims), name, 28))
    return (column([row(rows[:2]), row(rows[2:])]) if len(views) < 3 else column(rows)), ['the eyes judge, the numbers help; no cast shadows and no shine here, so look in the game too'] + lines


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
