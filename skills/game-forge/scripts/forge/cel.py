"""
Anime and every drawn style: flat tones, a dark line, large painted eyes that lie ON the face, hair in thick pointed locks. Nothing is baked: the two tones of shade are worked out by the game with its own light.

    from forge import body, cel
    lm = cel.face(chin=.9, scale=1.15); skin = cel.calm(body.head(lm, tone='#f3cdb0', soft=.12))
    head = [skin, *cel.eyes(skin, iris='#3f7fd0'), *cel.brows(skin, '#2b2140'), cel.mouth(skin), *cel.hair(skin, '#3b2f63')]
    parts = body.place(rig, head, lm) + ...; parts += cel.lines(parts)

Every piece has its name (eye_l, iris_l, lash_l, lock_03...): "the eyes larger", "that lock shorter" is one number. Metres; the chin at 0, as body.head has it, until body.place() puts the head on its neck. Plain Python.
"""
import math

from . import body
from .shape import Part, add, cross, join, mul, outline, size, sub, tube, unit

INK = '#1d1622'


def face(*changes, chin=1., scale=1.):
    """Landmarks of a drawn head, for body.head(lm, soft=.12): round skull, flat places for the eyes, a small nose, hardly any lips. chin: below 1 is more pointed. scale: a larger head than a real one, 1.1 to 1.3, as drawn people have. changes: as in body.marks(), what the sheet says."""
    soft = {'socket': (0, 0, .0075), 'socket in': (0, 0, .0090), 'socket out': (.002, 0, .0055), 'under eye': (0, 0, .0035), 'brow': (0, 0, -.0050), 'brow end': (.002, 0, -.0010), 'glabella': (0, 0, -.0065), 'nasion': (0, 0, -.0005), 'bridge': (0, 0, -.0140), 'nose side': (0, 0, -.0045),
            'nose tip': (0, .004, -.0185), 'nose under': (0, .004, -.0195), 'nose tip side': (-.003, .002, -.0165), 'nostril': (-.006, .002, -.0065), 'nose foot': (-.002, 0, -.0045), 'nose base': (0, 0, -.0045), 'upper lip': (0, 0, -.0065), 'upper lip side': (0, 0, -.0045), 'mouth': (0, 0, -.0030), 'mouth side': (0, 0, -.0015),
            'lower lip': (0, 0, -.0050), 'lower lip side': (0, 0, -.0030), 'lip fold': (0, 0, .0010), 'jaw corner': (-.0095, .016, .002), 'jaw': (-.0070, .0085, 0), 'behind jaw': (-.006, .010, 0), 'jaw under side': (-.004, .004, 0), 'neck side': (-.017, .006, -.002), 'nape low': (0, .006, .004), 'chin side': (-.0065, .001, -.004), 'chin': (0, .002, -.006), 'hollow': (.002, .002, .002), 'cheekbone': (0, -.002, .001), 'cheek': (.002, 0, .002),
            'crown': (0, .006, 0), 'side top': (.003, .002, 0), 'back top': (0, .004, -.004)}
    lm = body.marks(soft, *changes, scale=scale)
    for k in ('chin', 'chin side', 'jaw', 'jaw under side'): x, y, z = lm[k]; lm[k] = (x * chin, y, z)
    return lm


def calm(skin, much=.88, front=0.):
    """The light runs over a drawn face as over a smooth ball: nose, mouth and cheeks throw no broken shade on it. front: 0 to 1, how much the whole front of the face takes the light as one flat sheet, as in cel paint: then the shade lies only under the jaw."""
    from .shape import mix
    mid = (0., skin.skin((0, 0, 1))[1], skin.skin((0, 1, 0))[2]); own = skin.normals(); skin.facing_as = [unit(mix(n, unit((p[0] - mid[0], (p[1] - mid[1]) * .75, p[2] - mid[2] + .02)), much)) for n, p in zip(own, skin.v)]
    if front: skin.facing_as = [unit(mix(n, (0., .30, .95), front * max(0., min(1., (n[2] + .25) / .35)) * max(0., min(1., (n[1] + .62) / .25)))) for n in skin.facing_as]
    return skin


def on(skin, x, y, off=.0006):
    """The place of the face that is seen from the front at x, y, lifted a little: whatever is drawn on it lies there."""
    mid = (0., skin.skin((0, 0, 1))[1], skin.skin((0, 1, 0))[2]); z = .09
    for _ in range(25): q = (x, y - mid[1], z - mid[2]); l = size(q); k = size(sub(skin.skin(mul(q, 1 / l)), mid)) / l - 1; z = max(mid[2] + .02, z + .7 * k * l * l / max(z - mid[2], .02))
    at = lambda a, b: skin.skin(unit(sub((a, b, z), mid))); p = at(x, y); n = unit(cross(sub(at(x + .002, y), p), sub(at(x, y + .002), p))); return add((x, y, z), mul(n if n[2] > 0 else mul(n, -1), off))


def drawn(skin, name, top, low, tone, off=.0006, across=18, down=6, lit=False):
    """A flat shape drawn on the face between two lines: top(u) and low(u) give (x, y), u from 0 to 1. Its own piece, its own tone; lit: it takes the shade of the game, instead of staying as it is."""
    v = []; off += .0008                                                                # clear of the flat triangles of the face
    for j in range(down + 1):
        for i in range(across + 1): a, b = top(i / across), low(i / across); k = j / down; v.append(on(skin, a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, off))
    w = across + 1; f = [t for j in range(down) for i in range(across) for a in (j * w + i,) for t in ((a, a + w, a + w + 1), (a, a + w + 1, a + 1))]; a, b, c = (v[i] for i in f[len(f) // 2]); u, q = sub(b, a), sub(c, a)
    if u[0] * q[1] - u[1] * q[0] < 0: f = [(a, c, b) for a, b, c in f]
    return Part(name, v, f, tone).set(bones=['head'], unlit=not lit, crease=180, double=True)


def _big(skin): return skin.skin((0, 1, 0))[1] / .241                            # how much larger than a real one its head was made


def eyes(skin, iris='#4a78c8', at=(.0345, .1110), wide=.0385, tall=.0330, tilt=4., open_=1., white='#fbf7f5', dark=None, line=INK, round_=.82, iris_=.335, upper=1., corner=1.):
    """
    Two drawn eyes: white, iris in two tones, pupil, two lights, upper lash with its corner, lower lash. at: their middle (from the nose, from the chin); wide, tall: metres; tilt: degrees that the outer corner is higher;
    open_: 1 open, .1 shut; round_: how full the upper lid is; iris_: how wide the iris is (.335 round, .245 narrow and tall); upper, corner: how strong the upper lash and how long its corner. Measure all of it on the head sheet.
    """
    big = _big(skin); at, wide, tall = (at[0] * big, at[1] * big), wide * big, tall * big; parts = []; dark = dark or shade(iris, .48); t = math.tan(math.radians(tilt)); h = tall * open_

    def lid(u, high): x = (u - .5) * wide; return at[0] + x, at[1] + x * t + high * h * max(0., 1 - abs(2 * u - 1) ** (2.6 if round_ > .6 else 2)) ** (1 / (1 + round_))

    for s, n in ((1, 'l'), (-1, 'r')):
        put = lambda q, s=s: (q[0] * s, q[1]); up, low = lambda u: lid(u, .54), lambda u: lid(u, -.46); cx, cy, rx, ry = at[0] - wide * .02, at[1] + h * .03, wide * iris_, tall * .50
        edge = lambda x: (x - at[0]) / wide + .5; inside = lambda x, y: (x, max(min(y, up(edge(x))[1]), low(edge(x))[1]))

        def disc(name, tone, kx, ky, ox=0., oy=0., off=.001, top=1., bottom=-1.):
            half = lambda u, y: (lambda a: inside(cx + ox + rx * kx * math.cos(a), cy + oy + ry * ky * (y * math.sin(a))))(math.pi * (1 - u)); parts.append(drawn(skin, f'{name}_{n}', lambda u: put(half(u, top)), lambda u: put(half(u, bottom)), tone, off, 12, 3))
        parts.append(drawn(skin, f'eye_{n}', lambda u: put(up(u)), lambda u: put(low(u)), white, .0006, 14, 4))
        disc('iris', iris, 1, 1, off=.0010); disc('irisdark', dark, 1, 1, off=.0013, bottom=.05); disc('pupil', line, .42, .50, off=.0016); disc('glow', mix_(iris, '#ffffff', .45), .62, .30, 0, -ry * .55, .0015)
        if open_ > .4: disc('light', '#ffffff', .27, .25, -rx * .34 * s, ry * .44, .0020); disc('lightlow', '#ffffff', .13, .12, rx * .36 * s, -ry * .42, .0020)
        thick = lambda u: upper * tall * (.045 + .125 * math.sin(math.pi * min(1, .25 + u * .75)) ** .8) * (1 if u < .97 else .5); wing = lambda u: corner * wide * .09 * max(0, u - .82) / .18
        parts.append(drawn(skin, f'lash_{n}', lambda u: put((up(u)[0] + wing(u), up(u)[1] + thick(u) + wing(u) * .35)), lambda u: put((up(u)[0] + wing(u) * .8, up(u)[1] - tall * .015)), line, .0024, 16, 2))
        parts.append(drawn(skin, f'lashlow_{n}', lambda u: put(low(.30 + .66 * u)), lambda u: put((low(.30 + .66 * u)[0], low(.30 + .66 * u)[1] - tall * .045 * math.sin(math.pi * u))), line, .0016, 14, 2))
        parts.append(drawn(skin, f'fold_{n}', lambda u: put((up(.14 + .74 * u)[0], up(.14 + .74 * u)[1] + tall * (.235 + .012))), lambda u: put((up(.14 + .74 * u)[0], up(.14 + .74 * u)[1] + tall * (.235 - .02 * math.sin(math.pi * u)))), shade(skin.tones[0], .62), .0010, 14, 1))
    return parts


def brows(skin, tone, at=(.0340, .1470), wide=.036, thick=.0042, tilt=6., bow=.0035):
    """Two drawn brows. tilt: degrees, the outer end higher; below 0, sad. Lower and steeper towards the nose: angry."""
    big = _big(skin); at, wide, thick, bow = (at[0] * big, at[1] * big), wide * big, thick * big, bow * big; t = math.tan(math.radians(tilt)); mid = lambda u: (at[0] + (u - .5) * wide, at[1] + (u - .5) * wide * t + bow * math.sin(math.pi * u)); k = lambda u: thick * (1 - u * .75) * min(1, .45 + u * 5)
    return [drawn(skin, f'brow_{n}', lambda u, s=s: (mid(u)[0] * s, mid(u)[1] + k(u) / 2), lambda u, s=s: (mid(u)[0] * s, mid(u)[1] - k(u) / 2), tone, .0016, 14, 2) for s, n in ((1, 'l'), (-1, 'r'))]


def mouth(skin, wide=.026, open_=0., smile=.0022, at=.0560, line='#7a3b3a', inside='#8e3436', tongue='#d9706c'):
    """A drawn mouth: one line, or open (0 to 1) with its tongue. Make one piece for each word it says and show them one at a time."""
    big = _big(skin); at, wide, smile = at * big, wide * big, smile * big; x = lambda u: (u - .5) * wide; y = lambda u: at + smile * (2 * abs(u - .5)) ** 2
    if open_ <= 0: return drawn(skin, 'mouth', lambda u: (x(u), y(u) + .0006), lambda u: (x(u), y(u) - .0008 * math.sin(math.pi * u) - .0001), line, .0010, 16, 1)
    d = .020 * open_; low = lambda u: y(u) - d * math.sin(math.pi * u) ** .7
    return join('mouth', drawn(skin, 'm', lambda u: (x(u), y(u)), lambda u: (x(u), low(u)), inside, .0010, 16, 5), drawn(skin, 't', lambda u: (x(.25 + u / 2), low(.25 + u / 2) + d * .42 * math.sin(math.pi * u)), lambda u: (x(.25 + u / 2), low(.25 + u / 2)), tongue, .0014, 12, 3))


def hair(skin, tone, fringe=7, sides=3, back=9, long_=.10, seed=3, lift=.014, drop=.050, loose=.35):
    """
    A cap and thick pointed locks over it: a start, to be changed lock by lock until it is that of the sheet. fringe, sides (on each), back: how many; long_: metres that the back falls below the nape (below 0, short); drop: how far the
    fringe comes down from the hairline; lift: how far the hair stands off the skull; loose: how unlike one another they are.
    """
    import random
    r = random.Random(seed); ys = [p[1] for p in skin.v]; top, low = max(ys), min(ys); mid = (0, low + (top - low) * .56, -.006); skull = lambda lat, lon, off: (lambda d: add(skin.skin(d), mul(d, off * (1 + .9 * math.exp(-((abs(math.remainder(lon, math.tau)) - 1.68) / .36) ** 2)))))(unit((math.sin(lat) * math.sin(lon), math.cos(lat), math.sin(lat) * math.cos(lon))))
    v, f, rows, cols = [], [], 12, 32; edge = lambda lon: 1.02 + .95 * (1 - math.cos(lon)) / 2 + .10 * math.sin(lon) ** 2                      # where the cap ends: high over the brow, low at the nape
    for j in range(rows + 1):
        for i in range(cols): lon = math.tau * i / cols; v.append(skull(max(1e-3, edge(lon) * j / rows), lon, lift * (.62 if j < rows else .12)))
    for j in range(rows):
        for i in range(cols): a, b = j * cols + i, j * cols + (i + 1) % cols; f += [(a, a + cols, b + cols), (a, b + cols, b)]
    parts = [Part('cap', v, f, shade(tone, .82)).set(bones=['head'], crease=180)]; out = lambda p: unit(sub(p, mid)); line = low + (top - low) * .80

    def lock(lon, end, width, fall):
        start = [skull(a * edge(lon), lon, lift * k) for a, k in ((.16, .55), (.45, .95), (.75, 1.15), (.98, 1.2))]; last = start[-1]; way = out((last[0], mid[1], last[2])); tip = end(last, way); tip = (tip[0], min(tip[1], last[1] - .85 * fall), tip[2]); fall = min(fall, .85 * (last[1] - tip[1])); mids = [add(last, add(mul((0, -1, 0), fall * k), mul(way, lift * b))) for k, b in ((.4, .45), (.75, .25))]; path = start + mids + [tip]
        parts.append(tube(f'lock_{len(parts):02d}', path, [width * k for k in (.35, .8, 1., 1., .85, .55, 0)], sides=6, steps=2, flat=.42, out=out, tip=True, tone=tone).set(bones=['head'], crease=100))
    wob = lambda a: r.uniform(-a, a) * loose
    for i in range(fringe): k = (i + .5) / fringe * 2 - 1; d = drop * (1 + wob(.5)) * (1 + .35 * abs(k)); lock(k * .86 + wob(.08), lambda p, w, d=d, k=k: (p[0] * .93 + wob(.012), line - d, p[2] + .006 - .010 * abs(k)), .0165 * (1 + wob(.3)), d * .8)
    for s in (1, -1):
        for i in range(sides): lon = s * (1.06 + .38 * i); d = (top - low) * (.42 + .10 * i) * (1 + wob(.3)); lock(lon, lambda p, w, d=d: (p[0] * 1.0 + wob(.01), p[1] - d, p[2] + .004), .0175 * (1 + wob(.3)), d * .75)
    for i in range(back): k = (i + .5) / back * 2 - 1; d = max(.02, (top - low) * .22 + long_ * (1 + wob(.35))); lock(math.pi + k * 1.02, lambda p, w, d=d: (p[0] * 1.02 + wob(.015), p[1] - d, p[2] - .010), .0205 * (1 + wob(.25)), d * .8)
    return parts


# --- by decades: what makes a drawing of the nineties, as numbers for the functions above
NINETIES = {
    'face': {'chin': (0, -.004, .002), 'chin side': (-.005, -.001, .001), 'jaw': (-.004, .002, 0), 'jaw corner': (.004, .006, 0), 'cheek side': (-.002, 0, 0), 'nose tip': (0, -.0125, .006), 'nose tip side': (0, -.0115, .001), 'nose under': (0, -.0115, .003), 'nose base': (0, -.0085, 0), 'nostril': (0, -.0100, 0), 'nose foot': (0, -.0080, 0), 'nose side': (0, -.009, 0), 'bridge': (0, -.009, .002),
             'upper lip': (0, -.0055, -.001), 'upper lip side': (0, -.0055, 0), 'mouth': (0, -.0035, 0), 'mouth side': (0, -.0035, 0), 'mouth end': (0, -.0035, 0), 'lower lip': (0, -.002, 0)},
    'eyes': dict(at=(.0385, .0975), wide=.0420, tall=.0365, tilt=9., round_=.50, iris_=.27, upper=2.1, corner=1.2), 'brows': dict(at=(.0400, .1330), wide=.050, thick=.0060, tilt=17., bow=.0030), 'mouth': dict(at=.0420, wide=.030, smile=.0030),
}
# Large angular spikes of short hair: where each grows (degrees round the head from the front to its own left, degrees down from the crown), where it ends (metres to its left, up from the chin, to the front), how wide it is, and how far it bows outwards.
SHORT = [
    (-66, 26, (-.150, .232, .045), .074, .010), (-24, 30, (-.112, .262, .092), .036, .006), (-82, 42, (-.178, .166, .030), .078, .010), (-96, 60, (-.158, .094, .012), .066, .008), (-112, 74, (-.120, .058, -.018), .058, .012), (-50, 40, (-.128, .140, .078), .060, .018),
    (-30, 42, (-.078, .124, .100), .050, .016), (-14, 40, (-.040, .116, .112), .046, .016), (3, 40, (-.008, .098, .118), .044, .016), (22, 42, (.060, .120, .108), .050, .018), (42, 46, (.092, .108, .082), .050, .018),
    (25, 16, (.062, .274, -.050), .022, .010), (-72, 74, (-.092, .088, .050), .034, .008), (72, 74, (.090, .092, .046), .034, .008), (62, 30, (.134, .196, .040), .070, .012), (82, 46, (.164, .144, .004), .076, .012), (98, 62, (.146, .088, -.016), .064, .018), (114, 74, (.118, .058, -.040), .056, .012),
    (150, 48, (.086, .138, -.186), .082, .006), (178, 42, (.000, .168, -.206), .088, .004), (-150, 48, (-.086, .138, -.186), .082, .006), (138, 70, (.070, .068, -.164), .068, .006), (-138, 70, (-.070, .068, -.164), .068, .006), (180, 70, (.000, .104, -.190), .078, .004),
    (160, 90, (.036, .020, -.126), .054, .004), (-160, 90, (-.036, .020, -.126), .054, .004), (180, 92, (.000, .030, -.142), .056, .004),
]
LOCKS = [(-84, 66, (-.078, -.030, .030), .024, .004), (84, 66, (.078, -.036, .030), .024, .004)]


def spikes(skin, tone, table=None, lift=.032, locks=True, thick=.40, full=1.45):
    """
    Short hair in large angular spikes, as drawn in the nineties: a cap, and pieces with a ridge along the middle that end in a hard point. table: rows as SHORT has them; one row is one spike, so "that one longer" is one number. locks: the two thin ones before the ears. lift: how far the mass stands off the skull; full: how broad all of them are.
    """
    big = _big(skin); ys = [p[1] for p in skin.v]; top, low = max(ys), min(ys); mid = (0, low + (top - low) * .56, -.006 * big); parts = []

    def on_(lon, lat, off): d = (math.sin(lat) * math.sin(lon), math.cos(lat), math.sin(lat) * math.cos(lon)); return add(skin.skin(d), mul(d, off))
    v, f, rows, cols = [], [], 7, 22; edge = lambda lon: .98 + .98 * (1 - math.cos(lon)) / 2 + .30 * math.sin(lon) ** 2
    for j in range(rows + 1):
        for i in range(cols): lon = math.tau * i / cols; v.append(on_(lon, max(1e-3, edge(lon) * j / rows), (.80 + .20 * math.sin(min(math.pi / 2, edge(lon) * j / rows))) * lift * big * (1. if j < rows - 2 else .8 if j < rows - 1 else .45 if j < rows else .05)))
    for j in range(rows):
        for i in range(cols): a, b = j * cols + i, j * cols + (i + 1) % cols; f += [(a, a + cols, b + cols), (a, b + cols, b)]
    parts.append(Part('cap', v, f, tone).set(bones=['head'], crease=180))
    for n, (lon, lat, tip, wide, bow) in enumerate([*(table or SHORT), *(LOCKS if locks else ())]):
        lon, lat = math.radians(lon), math.radians(lat); tip = mul(tip, big); thin = wide < .03; wide = wide * (1 if thin else full); a = on_(lon, lat * .70, lift * .30 * big); b = on_(lon, lat * .96, lift * (.5 if thin else .88) * big); far = size(sub(tip, b)); way = unit(sub(b, mid)); long_ = thin
        c = add(add(b, mul(sub(tip, b), .45)), mul(way, bow * big)); k = wide * big / 2; out = lambda p: unit(sub(p, (mid[0], min(p[1], mid[1]) if long_ else mid[1], mid[2])))
        p = tube(f'spike_{n:02d}', [a, b, c, tip], [k * .62, k, k * .60, 0], sides=4, steps=2, flat=[thick, thick, thick, thick], p=1.3, out=out, tip=True, tone=tone).set(bones=['head'], crease=34)
        p.line = [min(1., .04 + size(sub(q, tip)) / (.32 * far)) for q in p.v]; parts.append(p)
    return parts


def gleam(hair, tone, at=(0., .208), wide=.17, high=.030, teeth=5, slant=0., face=(0, 0, 1), name='gleam', lift=.0025):
    """The light on drawn hair: one band with zigzag edges, laid on whatever spikes are there, seen from `face`. at: across and height, in metres of the head; wide, high: its size; slant: how much it climbs to one side."""
    import numpy as np

    from . import rays
    v, f = [], []
    for p in hair: n = len(v); v += p.v; f += [tuple(i + n for i in t) for t in p.f]
    V, F = np.array(v), np.array(f); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; tree = rays.Tree(V, F); way = np.array(unit(face), float); side = np.cross((0, 1, 0), way); m = teeth * 4 + 1; pts, tri = [], []
    for i in range(m):
        u = i / (m - 1) * 2 - 1; saw = abs((i / 4) % 1 - .5) * 2; fade = max(0., 1 - abs(u) ** 2.2); mid = at[1] - .018 * u * u + slant * u * wide / 2; up, down = mid + high * (.15 + .55 * saw) * fade, mid - high * (.75 - .75 * saw) * fade
        for y in np.linspace(up, down, 4): start = side * (at[0] + u * wide / 2) + (0, y, 0) + way * .6; d, k = tree.hit(start, -way); pts.append(tuple(start - way * (d[0] - lift)) if k[0] >= 0 and abs(N[k[0]] @ way) > .3 else None)
    for i in range(m - 1):
        for j in range(3):
            a = i * 4 + j; q = (a, a + 1, a + 5, a + 4)
            if all(pts[x] for x in q) and max(size(sub(pts[x], pts[y])) for x in q for y in q) < .045: tri += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    used = sorted({i for t in tri for i in t}); new = {i: k for k, i in enumerate(used)}; return Part(name, [pts[i] for i in used], [tuple(new[i] for i in t) for t in tri], tone).set(bones=['head'], unlit=True, double=True, crease=180)


def head(style='modern', skin='#f0c3a2', hair_='#3a3036', iris='#4a78c8', light=None, scale=1.06, chin=None):
    """
    A whole drawn head by its decade, to be changed afterwards to what the sheet says: style 'modern' (large round eyes, soft locks) or 'nineties' (sharp chin, tall eyes under a strong lash, black wedge for a nose, large angular spikes with a
    zigzag light). light: the tone of that light. Gives its landmarks and its pieces, for body.place.
    """
    from . import body
    if style not in ('modern', 'nineties'): raise SystemExit("style: 'modern' or 'nineties'")
    old = style == 'nineties'; n = NINETIES if old else {'face': {}, 'eyes': {}, 'brows': {}, 'mouth': {}}; lm = face(n['face'], chin=chin or (.80 if old else 1.), scale=scale); f = calm(body.head(lm, tone=skin, soft=.10, across=32, down=28), .97 if old else .88, 1. if old else 0.)
    top = f.skin((0, 1, 0))[1]; on_ = lambda x: max(0., min(1., x)); f.line = [1 - (.85 if abs(p[0]) > .004 else .35) * on_((p[2] - .030) / .025) * on_((.046 - abs(p[0])) / .020) * on_((p[1] / top - .10) / .10) * on_((.75 - p[1] / top) / .10) for p in f.v]                     # no line inside the face: only the outline, and the nose in profile
    parts = [f, *body.ears(lm, tone=skin, around=12), *eyes(f, iris=iris, **n['eyes']), *brows(f, INK if old else shade(hair_, .6), **n['brows']), mouth(f, **({'line': INK} if old else {}), **n['mouth'])]; h = spikes(f, hair_) if old else hair(f, hair_); parts += h
    if old:
        L = light or mix_(hair_, '#9a8cff', .50); parts.append(nose(f))
        for i, k in enumerate((dict(at=(-.034, .205), wide=.105, high=.034, teeth=3, slant=.12), dict(at=(.072, .186), wide=.05, teeth=2, slant=-.5), dict(at=(0, .185), wide=.17, high=.036, teeth=4, face=(0, 0, -1)), dict(at=(.02, .190), wide=.12, high=.034, teeth=3, face=(1, 0, 0)), dict(at=(-.02, .190), wide=.12, high=.034, teeth=3, face=(-1, 0, 0)))): parts.append(gleam(h, L, name=f'gleam{i}', **k))
    return lm, parts


def nose(skin, tone=INK, at=(.002, .0670), high=.016, wide=.0055):
    """The nose of a drawing: its shadow alone, one small black wedge under its bridge, a little to one side."""
    big = _big(skin); x, y, h, w = at[0] * big, at[1] * big, high * big, wide * big
    return drawn(skin, 'nose_mark', lambda u: (x + w * .15 * u, y + h * (1 - u)), lambda u: (x - w * math.sin(math.pi * min(1, u * .62)) * (1 if u < .96 else .8), y + h * (1 - u) - h * .10 * u), tone, .0012, 10, 2)


def lines(parts, wide=.0026, face=.0014, skip=(), tone=INK, uneven=0.):
    """The dark line round everything: each piece a little larger, inside out. Thinner on the face; none round what is itself drawn, nor round glass. uneven: 0 one thickness, 1 as a brush leaves it, full below and on the shaded side, thin above."""
    far = lambda w: (lambda p, n: w * (1 + uneven * (-.55 * n[1] - .30 * n[0] + .25 * math.sin(p[1] * 23 + p[0] * 17)))) if uneven else w
    return [outline(p, far(face if p.name.startswith(('face', 'ear')) else wide), tone) for p in parts if not (p.unlit or p.hull or p.clear or p.cut or p.double or p.name.startswith(tuple(skip) or ('\0',)))]


def mix_(a, b, k): p, q = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b)); return '#' + ''.join(f'{round(x + (y - x) * k):02x}' for x, y in zip(p, q))
def shade(tone, k, cold='#3a2a58'):
    """The same tone in the shade: darker and a little towards a cold violet, never towards grey."""
    return mix_(mix_('#000000', tone, k), cold, .22 * (1 - k))
