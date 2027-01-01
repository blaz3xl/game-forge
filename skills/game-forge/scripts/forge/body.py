"""
A person to begin from, so that no character starts from an empty page: a head that passes through named landmarks, and a body round
the bones of the motion file. Take the landmarks from the sheet; what is not said keeps a natural adult's. A correction ("a wider jaw,
its corner lower") is one landmark moved, and nothing else changes.
"""
import math

from .rig import plain
from .shape import Part, add, blob, clamp, closed, cross, curve, dot, ease, join, loft, mix, mul, size, sub, tube, unit

# Metres for a head of .235 from chin to crown. Chin at y 0, the ears' line at z 0, the character's own left +x (mirrored by itself).
HEAD = {
    'crown': (0, .235, -.015), 'hairline': (0, .198, .070), 'forehead': (0, .168, .088), 'glabella': (0, .141, .094), 'nasion': (0, .128, .087), 'bridge': (0, .111, .099),
    'nose tip': (0, .0925, .1165), 'nose under': (0, .0855, .1135), 'nose base': (0, .080, .098), 'upper lip': (0, .0685, .1005), 'mouth': (0, .0615, .0968), 'lower lip': (0, .0545, .0990), 'lip fold': (0, .043, .0905),
    'chin': (0, .021, .095), 'chin under': (0, .001, .080), 'jaw under': (0, .010, .045), 'throat': (0, .004, .010),
    'occiput': (0, .128, -.104), 'back top': (0, .195, -.080), 'nape': (0, .055, -.074), 'nape low': (0, .012, -.052),
    'forehead side': (.045, .175, .070), 'temple': (.067, .150, .040), 'brow': (.029, .1415, .0885), 'brow end': (.053, .136, .066),
    'socket in': (.0155, .1235, .0775), 'socket': (.032, .1215, .0745), 'socket out': (.049, .1215, .0610), 'under eye': (.031, .108, .0785),
    'cheekbone': (.059, .102, .059), 'cheek': (.036, .092, .0785), 'cheek side': (.0695, .112, .028), 'ear front': (.0745, .108, .000), 'hollow': (.050, .068, .060),
    'nose side': (.0095, .108, .0895), 'nose tip side': (.0085, .0905, .1105), 'nostril': (.0165, .0860, .0945), 'nose foot': (.0140, .0790, .0935),
    'upper lip side': (.0125, .0680, .0970), 'mouth side': (.0135, .0612, .0935), 'lower lip side': (.0125, .0545, .0955), 'fold side': (.0150, .0425, .0880), 'mouth end': (.0265, .0605, .0835), 'lip corner': (.0330, .0600, .0800), 'chin side': (.0235, .015, .083),
    'jaw': (.044, .024, .053), 'jaw corner': (.0605, .042, .008), 'behind jaw': (.062, .066, -.018), 'jaw under side': (.032, .008, .025),
    'side top': (.077, .165, -.018), 'over ear': (.0775, .138, -.012), 'back side': (.062, .130, -.075), 'neck side': (.050, .014, -.026),
}
# What the art of drawing changes from a man to others: how far each landmark goes, in metres. Tendencies, not laws: the sheet decides.
WOMAN = {'jaw corner': (-.0065, .004, 0), 'jaw': (-.006, .002, 0), 'chin side': (-.006, .001, -.002), 'chin': (0, .001, -.003), 'glabella': (0, 0, -.004), 'brow': (0, .002, -.0045), 'brow end': (-.001, .002, -.002),
         'nose tip': (0, .001, -.004), 'nose under': (0, .001, -.004), 'nose tip side': (-.0015, .001, -.003), 'nostril': (-.002, 0, -.002), 'bridge': (0, 0, -.003), 'forehead': (0, 0, .001), 'cheek': (0, .001, .001), 'upper lip': (0, .0005, .0012), 'upper lip side': (0, .0005, .001), 'lower lip': (0, -.0005, .0015), 'lower lip side': (0, -.0005, .0012), 'neck side': (-.006, 0, 0), 'behind jaw': (-.004, 0, 0)}
OLD = {'hollow': (-.005, 0, -.004), 'under eye': (0, -.001, -.002), 'nose tip': (0, -.004, .003), 'upper lip': (0, 0, -.003), 'lower lip': (0, 0, -.003), 'temple': (-.004, 0, -.002), 'cheekbone': (.001, 0, .001)}
CEL = {'nose tip': (0, .002, -.006), 'nose under': (0, .001, -.007), 'nose tip side': (-.004, .001, -.007), 'nose side': (-.002, 0, -.003), 'nostril': (-.005, 0, -.006), 'nose base': (0, 0, -.003), 'socket': (.001, 0, .002), 'brow': (0, 0, -.004), 'glabella': (0, 0, -.004), 'mouth end': (-.003, 0, .002), 'upper lip': (0, 0, -.002), 'lower lip': (0, 0, -.002)}


def marks(*changes, scale=1.):
    """The landmarks after a series of changes ({name: (dx, dy, dz)}), scaled to another height of head."""
    out = dict(HEAD)
    for c in changes:
        for k, d in c.items():
            if k not in out: raise KeyError(f'no landmark {k!r}; there are: ' + ', '.join(HEAD))
            out[k] = add(out[k], d)
    return {k: mul(p, scale) for k, p in out.items()}


def _solve(a, b):
    n = len(b)
    m = [row[:] + [y] for row, y in zip(a, b)]
    for i in range(n):
        k = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[k] = m[k], m[i]
        for r in range(i + 1, n):
            f = m[r][i] / m[i][i]
            if f: m[r] = [x - f * y for x, y in zip(m[r], m[i])]
    x = [0.] * n
    for i in reversed(range(n)): x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
    return x


def head(lm=None, name='face', across=52, down=46, soft=.07, tone='#b98f74'):
    """The skin of the head, one smooth surface through every landmark, with more faces where the face is. No hair, no eyes, no ears."""
    lm = lm or marks()
    tall = lm['crown'][1] - lm['chin under'][1]
    mid = (0, lm['chin under'][1] + tall * .50, lm['occiput'][2] * .06)
    pts = [p for p in lm.values()] + [(-p[0], p[1], p[2]) for p in lm.values() if p[0] > 1e-6]
    dirs, far = [unit(sub(p, mid)) for p in pts], [size(sub(p, mid)) for p in pts]
    phi = lambda a, b: math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2 + soft * soft)
    mean = sum(far) / len(far)
    w = _solve([[phi(a, b) + (1e-4 if i == j else 0) for j, b in enumerate(dirs)] for i, a in enumerate(dirs)], [r - mean for r in far])

    def skin(d): return add(mid, mul(d, mean + sum(k * phi(d, q) for k, q in zip(w, dirs))))
    # Longitudes gather in front, latitudes between brow and chin.
    fine, heap = 400, [0.]
    for i in range(fine): heap.append(heap[-1] + 1 + 1.7 * math.exp(-((math.pi * (i + .5) / fine - 1.78) / .42) ** 2))
    lats, i = [], 0
    for j in range(1, down):
        while heap[i + 1] < heap[-1] * j / down: i += 1
        lats.append(math.pi * (i + (heap[-1] * j / down - heap[i]) / (heap[i + 1] - heap[i])) / fine)
    v = [skin((0, 1, 0))]
    for lat in lats:
        for i in range(across):
            u = i / across
            lon = math.tau * (u - .105 * math.sin(math.tau * u))     # u 0 = straight ahead
            v.append(skin((math.sin(lat) * math.sin(lon), math.cos(lat), math.sin(lat) * math.cos(lon))))
    v.append(skin((0, -1, 0)))
    f = [(0, 1 + i, 1 + (i + 1) % across) for i in range(across)]
    for j in range(down - 2):
        for i in range(across):
            a, b = 1 + j * across + i, 1 + j * across + (i + 1) % across
            f += [(a, a + across, b + across), (a, b + across, b)]
    base = 1 + (down - 2) * across
    f += [(base + i, len(v) - 1, base + (i + 1) % across) for i in range(across)]
    p = closed(Part(name, v, f, tone)).set(crease=75, bones=['head'])
    p.skin = skin                                   # skin(direction) -> the place of the surface that way: for hair that has to lie on it
    return p


def eyes(lm=None, r=.0150, open_=.55, white='#b9b0a4', iris='#5d6b70', lid='#a37b63', out=.0022, wide=1.):
    """Balls with iris and pupil, and lids over them. open_ 0..1; out = how far the ball comes out of the socket."""
    lm, parts = lm or marks(), []
    k = (lm['crown'][1] - lm['chin under'][1]) / .235
    r *= k
    x, y, z = lm['socket']
    for s, n in ((1, 'l'), (-1, 'r')):
        c = (x * s, y, z - r * .80 + out * k)
        look_ = unit((.10 * s, 0, 1))
        side = unit(cross((0, 1, 0), look_)); up = cross(look_, side)
        ball, fs, tones = [], [], []
        rings, seg = 9, 16
        for j in range(rings + 1):
            a = math.pi * .62 * j / rings
            for i in range(seg):
                b = math.tau * i / seg
                ball.append(add(c, mul(add(mul(look_, math.cos(a)), mul(add(mul(side, math.cos(b) * wide), mul(up, math.sin(b))), math.sin(a))), r)))
        for j in range(rings):
            for i in range(seg):
                a, b = j * seg + i, j * seg + (i + 1) % seg
                t = '#0e0c0d' if j < 1 else iris if j < 3 else white
                for q in ((a, a + seg, b + seg), (a, b + seg, b)): fs.append(q); tones.append(t)
        e = Part(f'eye_{n}', ball, fs); e.tones = tones
        parts.append(e.set(bones=['head'], rough=.25, crease=80))
        for top, m in ((1, 'upper'), (-1, 'lower')):
            gap = (.66 if top > 0 else .42) * open_ * 1.1
            v, f = [], []
            for skin_ in (1.13, 1.02):
                for j in range(6):
                    lat = gap + (1.45 - gap) * j / 5
                    for i in range(13):
                        lon = -1.25 + 2.5 * i / 12
                        close = (lon / 1.25) ** 2                      # both lids meet at the corners of the eye
                        q = top * (lat * (1 - close) + close * (.10 + (1.45 - .10) * j / 5)) - .05 * close * s * lon / 1.25
                        d = add(mul(look_, math.cos(q) * math.cos(lon)), add(mul(side, math.cos(q) * math.sin(lon) * wide), mul(up, math.sin(q))))
                        v.append(add(c, mul(d, r * skin_)))
            for l in range(2):
                for j in range(5):
                    for i in range(12):
                        a = l * 78 + j * 13 + i
                        f += [(a, a + 1, a + 14), (a, a + 14, a + 13)] if (l == 0) == (top > 0) else [(a, a + 14, a + 1), (a, a + 13, a + 14)]
            for i in range(12):
                a, b = i, 78 + i
                f += [(a, b, b + 1), (a, b + 1, a + 1)] if top > 0 else [(a, b + 1, b), (a, a + 1, b + 1)]
            parts.append(Part(f'lid_{m}_{n}', v, f, lid).set(bones=['head'], crease=80))
    return parts


# The ear seen from its side, u from where it grows out of the head (0) to its back (1), v from the lobe (0) to the top (1).
EAR = [(.035, .46), (.030, .62), (.115, .83), (.33, .972), (.60, .995), (.85, .885), (.985, .68), (.955, .47), (.82, .29), (.63, .15), (.47, .035), (.29, .0), (.125, .045), (.055, .17), (.050, .31)]
FOLD = [(.50, .215), (.655, .33), (.725, .47), (.70, .62), (.575, .755)]         # the inner ridge, and the two arms it ends in
ARMS = [[(.575, .755), (.47, .845), (.37, .895)], [(.575, .755), (.44, .775), (.27, .735)]]


def _off(p, line):
    best = 9.
    for a, b in zip(line, line[1:]):
        x, y = b[0] - a[0], b[1] - a[1]; t = clamp(((p[0] - a[0]) * x + (p[1] - a[1]) * y) / (x * x + y * y))
        best = min(best, math.hypot(p[0] - a[0] - x * t, p[1] - a[1] - y * t))
    return best


def _relief(u, v, k):
    """How far the skin of the ear comes out (+) or goes in (-) at a place; k = 0 in its middle, 1 at its edge."""
    hill = lambda x, y, r, r2=None: math.exp(-((u - x) / r) ** 2 - ((v - y) / (r2 or r)) ** 2)
    over = ease((v - .20) / .22)                                                   # the rolled edge fades out into the lobe
    face = ease((.24 - u) / .16) * ease((.70 - v) / .16)                           # where it goes over into the cheek there is no edge
    rolled = math.exp(-((k - .93) / .085) ** 2) * (.25 + .75 * over) * (1 - face)
    groove = -.42 * math.exp(-((k - .765) / .07) ** 2) * ease((v - .24) / .15) * ease((u - .30) / .2)
    ridge = .62 * math.exp(-(_off((u, v), FOLD) / .070) ** 2) + .36 * max(math.exp(-(_off((u, v), a) / .050) ** 2) for a in ARMS)
    bowl = -.92 * hill(.375, .43, .215, .225)
    root = .55 * math.exp(-(_off((u, v), [(.02, .60), (.16, .585), (.33, .545)]) / .055) ** 2)
    knobs = 1.05 * hill(.105, .435, .085, .085) + .55 * hill(.385, .205, .085, .055)
    return rolled + groove + ridge + bowl + root + knobs + .42 * hill(.27, .085, .17, .10)


def ears(lm=None, tall=.062, tone='#b0846a', point=0., stand=27., lean=9., sheet=None, around=34):
    """
    A pair of whole ears, each one skin: the rolled edge, the inner ridge with its two arms, the bowl, the two knobs at its mouth, and the
    lobe, which grows out of the same edge. They stand away from the skull at the back.
      tall    metres from lobe to top; on the sheet, from the base of the nose to the brow. An old ear is longer
      stand   degrees between the ear and the skull; lean = degrees its top goes back; point > 0 lengthens the tip (metres)
      sheet   (frame, box): frame = that of the profile, as a Brush has it; box = (x0, y0, x1, y1), the ear's own pixels on it. The paint then
              falls with its edge on the edge and its lobe on the lobe, although the painted ear is a little elsewhere. Without it the hair
              beside the painted ear gets on the lobe
      around  how many faces round it: 34 for a hero, 18 for the light version
    """
    lm, parts = lm or marks(), []
    k = (lm['crown'][1] - lm['chin under'][1]) / .235
    H, W, rise = tall * k, tall * k * .66, .0068 * k * tall / .062
    x, y, z = lm['ear front']
    edge = [p[:2] for p in curve([(*p, 0) for p in EAR + EAR[:1]], 8)][:-1]
    # The same distance between one and the next, whatever the steps of the drawing.
    far = [0.]
    for a, b in zip(edge, edge[1:] + edge[:1]): far.append(far[-1] + math.dist(a, b))
    def rim_at(s):
        s = s % 1 * far[-1]; i = max(j for j in range(len(edge)) if far[j] <= s + 1e-12); a, b = edge[i], edge[(i + 1) % len(edge)]; t = (s - far[i]) / max(1e-9, far[i + 1] - far[i])
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
    rim, mid = [rim_at(i / around) for i in range(around)], (.40, .46)
    # k of each ring, metres behind the front skin, how far it is drawn into the head
    front = [0, .16, .30, .43, .55, .66, .76, .85, .925, .975, 1.] if around >= 28 else [0, .25, .48, .68, .84, .94, 1.]
    rings = [(q, 0., 0.) for q in front] + [(.985, .0022 * k, 0.), (.90, .0034 * k, 0.), (.70, .0046 * k, .35), (.52, .006 * k, 1.)]
    a, b = math.radians(stand), math.radians(lean)
    for s, n in ((1, 'l'), (-1, 'r')):
        v, shade_, look_, facing = [], [], [], []
        for q, back, sunk in rings:
            for c in rim:
                u, w = mid[0] + (c[0] - mid[0]) * q, mid[1] + (c[1] - mid[1]) * q
                top = _relief(u, w, q) * rise * (1 if not back else .8) - back
                e, f = u * W, (w - .46) * H + point * k * ease((w - .72) / .26) * ease((u - .25) / .4)
                # In the head's own space: out from the skull as it goes back, the whole of it leaning.
                out = -.0015 * k + e * math.sin(a) + top * math.cos(a) + .0035 * k * ease((w - .55) / .4) * ease(u / .5)
                away = e * math.cos(a) - top * math.sin(a) * .6
                if not back: out = max(out, .0030 * k * ease((u - .04) / .14) - .0035 * k * (1 - ease((u - .04) / .14)))       # the bowl never goes into the skull
                if sunk: out += (-.006 * k - out) * sunk * .8
                up, rear = f * math.cos(b) - away * math.sin(b) * .25, away + f * math.sin(b)
                v.append(((x + out) * s, y + up, z + .004 * k - rear))
                shade_.append((1 - .40 * clamp(-_relief(u, w, q) / 1.) - .12 * (q > .7 and not back) * clamp(.5 - _relief(u, w, q)),) * 3 if not back else (.82,) * 3)
                if sheet:
                    (cx, cy, per, _, *down), (x0, y0, x1, y1) = sheet
                    px, py = x0 + (.05 + .90 * u) * (x1 - x0), y1 - (.04 + .92 * w) * (y1 - y0)
                    look_.append((v[-1][0], (cy - py) / (down[0] if down else per), (cx - px) / per)); facing.append((float(s), 0., 0.))
        f, m = [], around
        for r in range(len(rings) - 1):
            for i in range(m):
                p, q_, c, d = r * m + i, r * m + (i + 1) % m, (r + 1) * m + i, (r + 1) * m + (i + 1) % m
                if r: f.append((p, c, q_) if s < 0 else (p, q_, c))
                f.append((q_, c, d) if s < 0 else (q_, d, c))
        part = Part(f'ear_{n}', v, f, tone).set(bones=['head'], crease=180)
        part.shade = shade_
        if sheet: part.look, part.facing = look_, facing
        parts.append(part)
    return parts


def joint(rig, role, side='l'):
    """The place of a joint by what it is, whatever the bank calls it: joint(rig, 'fore', 'r')."""
    return rig.bind[rig.role(role, side)][12:15]


def finger_chains(rig, side='l'):
    """The bones of the fingers, chain by chain (thumb first if there is one)."""
    x, out = (1 if side == 'l' else -1), {}
    for i, n in enumerate(rig.names):
        p = rig.bind[i][12:15]
        key = next((k for k in ('thumb', 'index', 'middle', 'ring', 'pinky', 'little') if k in plain(n)), None)
        if key and p[0] * x > 0: out.setdefault(key, []).append(p)
    return out


def arm(rig, side='l', girth=1., skin='#b98f74', cut=None):
    a, b, c = (joint(rig, r, side) for r in ('arm', 'fore', 'hand'))
    s = 1 if side == 'l' else -1
    fw = (0, 0, 1)
    path = [add(a, (-.085 * s, -.020, 0)), add(a, (-.035 * s, .000, 0)), add(mix(a, b, .06), (.004 * s, .004, 0)), mix(a, b, .26), add(mix(a, b, .5), mul(fw, .004)), mix(a, b, .86), b, add(mix(b, c, .28), (0, .003, .002)), mix(b, c, .62), mix(b, c, .92), mix(b, c, 1.04)]
    r = [.036, .049, .053, .051, .046, .038, .0375, .043, .036, .0275, .027]
    return tube(f'arm_{side}', path, [x * girth for x in r], 14, 4, flat=[1, 1.05, 1.05, 1, 1, 1, 1, .92, .85, .75, .75], out=fw, tone=skin).set(crease=80)


def hand(rig, side='l', girth=1., skin='#b98f74', nails=None):
    """Palm and five fingers along the bank's own bones. Without finger bones in the bank: a closed, slightly bent hand."""
    c, fingers = joint(rig, 'hand', side), finger_chains(rig, side)
    fore = joint(rig, 'fore', side)
    way = unit(sub(c, fore))
    if not fingers:
        up = (0, 0, 1)
        return tube(f'hand_{side}', [add(c, mul(way, x)) for x in (0, .035, .075, .115, .15, .165)], [x * girth for x in (.028, .040, .043, .039, .030, .014)], 14, 3, flat=[.7, .55, .5, .5, .55, .5], out=cross(way, up), tone=skin).set(crease=80)
    long = [q for k, q in fingers.items() if k != 'thumb']
    knuckle = mul(add(long[0][0], long[-1][0]), .5) if len(long) > 1 else long[0][0]
    row = sub(long[0][0], long[-1][0]) if len(long) > 1 else (0, 0, .06)
    flat_ = unit(cross(way, row))
    wide = size(row) / 2 + .012
    parts = [tube('palm', [add(c, mul(way, -.012)), add(c, mul(way, .012)), mix(c, knuckle, .55), mix(c, knuckle, .92), add(knuckle, mul(way, .012))], [x * girth for x in (.0285, .031, wide * 1.02, wide * 1.06, wide * 1.0)], 16, 4, flat=[.95, .82, .46, .34, .26], p=2.6, out=flat_, tone=skin)]
    for k, q in fingers.items():
        fat = {'thumb': .0118, 'index': .0094, 'middle': .0098, 'ring': .0092}.get(k, .0082) * girth
        end = add(q[-1], mul(unit(sub(q[-1], q[-2])), .026 if k != 'thumb' else .028)) if len(q) > 1 else add(q[0], mul(way, .06))
        root = mix(q[0], c, .45 if k != 'thumb' else .55); last = q[-1] if len(q) > 1 else q[0]; way_ = unit(sub(end, last)); far = size(sub(end, last)); round_ = [add(last, mul(way_, far * x)) for x in (.55, .82, .95, 1.)]
        path = [root, *q, *round_]; swell = [1.50, 1.60, 1.10] if k == 'thumb' else [1.30, 1.24, 1.03]                          # the knuckle and the ball of the thumb are wider than the finger, and its end is round
        parts.append(tube(k, path, [fat * 1.3 if k != 'thumb' else fat * 1.5] + [fat * (swell[i] if i < 3 else .95) for i in range(len(q))] + [fat * x for x in (.92, .78, .50, .12)], 10, 3, flat=.94, out=flat_, tone=skin))
    return join(f'hand_{side}', *parts).set(crease=80)


def flesh_hand(rig, side='l', girth=1., cell=.0052, skin='#b98f74'):
    """The same hand in one skin: palm, ball of the thumb and fingers melt into each other. For hands that are seen from close by."""
    c, fingers, fore = joint(rig, 'hand', side), finger_chains(rig, side), joint(rig, 'fore', side)
    way, shapes = unit(sub(c, fore)), []
    long = [q for k, q in fingers.items() if k != 'thumb']
    row = unit(sub(long[0][0], long[-1][0]))
    for s in (-1, 1): shapes.append(('limb', add(c, add(mul(way, -.030), mul(row, .0105 * s))), add(c, add(mul(way, .012), mul(row, .013 * s))), .0190 * girth, .0165 * girth))
    for i, q in enumerate(long): shapes.append(('limb', add(add(c, mul(way, .012)), mul(row, (.016 - .0107 * i))), q[0], .0150 * girth, .0112 * girth))
    for k, q in fingers.items():
        fat = {'thumb': .0115, 'index': .0092, 'middle': .0095, 'ring': .0090}.get(k, .0080) * girth
        end = add(q[-1], mul(unit(sub(q[-1], q[-2])), .019 if k != 'thumb' else .020))
        if k == 'thumb': shapes.append(('limb', add(c, add(mul(way, .014), mul(row, .012))), q[0], .0165 * girth, .0165 * girth)); shapes.append(('limb', q[0], q[1], .0160 * girth, .0125 * girth))
        path = ([*q[1:], end] if k == 'thumb' else [*q, end])
        for i, (a, b) in enumerate(zip(path, path[1:])): shapes.append(('limb', a, b, fat * (1.06 - .07 * i), fat * (1. - .07 * i)))
    return blob(f'hand_{side}', shapes, cell, .0055, skin).set(crease=120)


def hand_sheet(part, rig, side, front, back):
    """
    Lays a painted hand on a modelled one although their fingers differ. front and back: what was read on the picture of the back of the
    hand and on that of its palm, in pixels: {'wrist': (thumb's side, little finger's side), 'index': (root, tip, half width), 'thumb': ...}.
    Gives the piece .look and .facing, for bake.Fitted.
    """
    from .sheet import Warp
    c, fingers, fore = joint(rig, 'hand', side), finger_chains(rig, side), joint(rig, 'fore', side)
    way = unit(sub(c, fore))
    long = [q for k, q in fingers.items() if k != 'thumb']
    row = sub(long[0][0], long[-1][0])
    out = unit(cross(way, row)) if side == 'l' else unit(cross(row, way))
    if dot(out, (1 if side == 'l' else -1, 0, 0)) < 0: out = mul(out, -1)      # the back of a hanging hand looks away from the body
    row = unit(sub(row, mul(way, dot(row, way))))
    plain_ = lambda p: (dot(sub(p, c), row), dot(sub(p, c), way))
    chains = {k: [*q, add(q[-1], mul(unit(sub(q[-1], q[-2])), .026))] for k, q in fingers.items()}

    def flat(p):
        """A place of the hand as if all its fingers were straight."""
        best = None
        for k, q in chains.items():
            q = q[1:] if k == 'thumb' else q
            done, a0 = 0., plain_(q[0])
            whole = sum(size(sub(b, a)) for a, b in zip(q, q[1:]))
            d2 = sub((*plain_(q[-1]), 0), (*a0, 0)); d2 = unit(d2)
            for a, b in zip(q, q[1:]):
                L = size(sub(b, a)); u = mul(sub(b, a), 1 / L)
                t = dot(sub(p, a), u)
                off = sub(sub(p, a), mul(u, t))
                far = size(off) if 0 <= t <= L else size(sub(p, a if t < 0 else b))
                if (best is None or far < best[0]) and (t > 0 or a is not q[0]):
                    side_ = dot(off, sub(row, mul(u, dot(row, u))))
                    s = done + clamp(t, 0, L * 1.3)
                    best = (far, k, (a0[0] + d2[0] * s + d2[1] * side_, a0[1] + d2[1] * s - d2[0] * side_), s, whole)
                done += L
        here = plain_(p)
        if best is None or best[0] > .0175: return here
        t = ease(best[3] / .012)
        return tuple(x + (y - x) * t for x, y in zip(here, best[2]))

    def pairs(read):
        out_ = [((.030, -.006), read['wrist'][0]), ((-.030, -.006), read['wrist'][1])]
        for k, q in chains.items():
            q = q[1:] if k == 'thumb' else q
            root, tip, half = read[k]
            a, whole = plain_(q[0]), sum(size(sub(y, x)) for x, y in zip(q, q[1:]))
            d = unit(sub((*plain_(q[-1]), 0), (*a, 0)))
            e = unit((tip[0] - root[0], tip[1] - root[1], 0))
            turn = 1 if read['index'][0][0] > read['pinky'][0][0] else -1       # which side the thumb is on in this picture
            r = {'thumb': .0115, 'index': .0092, 'middle': .0095, 'ring': .0090}.get(k, .0080)
            for t in (0., .5, 1.):
                for s in ((-1, 1) if t else (0,)):
                    m = (a[0] + d[0] * whole * t + d[1] * r * s, a[1] + d[1] * whole * t - d[0] * r * s)
                    x = (root[0] + (tip[0] - root[0]) * t, root[1] + (tip[1] - root[1]) * t)
                    out_.append((m, (x[0] - e[1] * half * s * turn, x[1] + e[0] * half * s * turn)))
        return out_
    f, b = Warp(pairs(front)), Warp(pairs(back))
    flats = [flat(p) for p in part.v]
    part.look = [(*f(q), *b(q)) for q in flats]
    part.facing = [(0., 0., clamp(dot(n, out), -1., 1.)) for n in part.normals()]
    return part


def leg(rig, side='l', girth=1., tone='#3b3530'):
    a, b, c = (joint(rig, r, side) for r in ('thigh', 'shin', 'foot'))
    s = 1 if side == 'l' else -1
    path = [add(a, (-.030 * s, .115, -.012)), add(a, (-.012 * s, .045, -.006)), add(mix(a, b, .13), (.002 * s, 0, .004)), add(mix(a, b, .5), (0, 0, .010)), add(mix(a, b, .88), (0, 0, .004)), add(b, (0, 0, .004)), add(mix(b, c, .28), (0, 0, -.014)), add(mix(b, c, .6), (0, 0, -.004)), mix(b, c, .95)]
    return tube(f'leg_{side}', path, [x * girth for x in (.050, .078, .088, .076, .056, .053, .057, .044, .034)], 16, 3, flat=[1.0, 1.05, 1.05, 1.05, 1.05, 1.08, 1.05, 1.05, 1.1], out=(0, 0, 1), tone=tone).set(crease=80)


def torso(rig, girth=1., chest=1., waist=1., hips=1., tone='#6a5f50', name='torso'):
    """From the crotch to the root of the neck, round the spine of the bank."""
    h, sh, nk = joint(rig, 'thigh'), joint(rig, 'arm'), joint(rig, 'neck')
    y0, y1 = h[1] - .055, nk[1] + .012
    tall = y1 - y0
    def z(y):
        s = sorted(((rig.bind[i][13], rig.bind[i][14]) for i, n in enumerate(rig.names) if any(k in plain(n) for k in ('spine', 'hips', 'pelvis', 'chest', 'neck'))))
        return s[0][1] if y < s[0][0] else next((a[1] + (b[1] - a[1]) * (y - a[0]) / max(1e-6, b[0] - a[0]) for a, b in zip(s, s[1:]) if y <= b[0]), s[-1][1])
    k = abs(sh[0]) / .19 * girth
    rows = [(0, .085, .07, .075, hips), (.07, .155, .095, .115, hips), (.17, .168, .098, .125, hips), (.30, .150, .094, .100, waist), (.42, .143, .096, .092, waist), (.55, .155, .108, .100, (chest + waist) / 2), (.70, .172, .120, .108, chest), (.82, .182, .112, .112, chest),
            (.90, .168, .086, .100, chest), (.950, .128, .066, .082, 1), (.985, .085, .056, .068, 1), (1.015, .060, .050, .060, 1)]
    return loft(name, [{'y': y0 + tall * t, 'z': z(y0 + tall * t) * .6, 'w': w * k * m, 'f': f * girth * (1 + (m - 1) * .7), 'b': b * girth * (1 + (m - 1) * .7), 'p': 2.3} for t, w, f, b, m in rows], 28, 3, True, tone).set(crease=80)


def neck(rig, girth=1., skin='#b98f74', lm=None):
    a, b = joint(rig, 'neck'), joint(rig, 'head')
    return loft('neck', [{'y': a[1] - .03, 'z': a[2] - .004, 'w': .072 * girth, 'd': .060 * girth}, {'y': mix(a, b, .35)[1], 'z': mix(a, b, .35)[2] - .002, 'w': .056 * girth, 'd': .056 * girth}, {'y': b[1] + .03, 'z': b[2] + .001, 'w': .052 * girth, 'd': .055 * girth}, {'y': b[1] + .06, 'z': b[2] - .004, 'w': .048 * girth, 'd': .05 * girth}], 20, 3, True, skin).set(crease=80, bones=['neck', 'head', 'spine'])


def place(rig, parts, lm=None, scale=1.):
    """Puts the pieces of a head (made with the chin at 0) on the bank's neck."""
    b = joint(rig, 'head')
    for p in parts if isinstance(parts, list) else [parts]: p.move(0, b[1] - .012 * scale, b[2] + .008)
    return parts
