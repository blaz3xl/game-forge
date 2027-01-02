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
from .shape import Part, add, cross, join, leaf, mul, outline, size, sub, thin, tube, unit

INK = '#1d1622'


def face(*changes, chin=1., scale=1., wide=1.):
    """Landmarks of a drawn head, for body.head(lm, soft=.12): round skull, flat places for the eyes, a small nose, hardly any lips. chin: below 1 is more pointed. scale: a larger head than a real one, 1.1 to 1.3, as drawn people have; wide: the face from side to side, above 1 is rounder and younger. changes: as in body.marks(), what the sheet says."""
    soft = {'socket': (0, 0, .0075), 'socket in': (0, 0, .0090), 'socket out': (.002, 0, .0055), 'under eye': (0, 0, .0035), 'brow': (0, 0, -.0050), 'brow end': (.002, 0, -.0010), 'glabella': (0, 0, -.0065), 'nasion': (0, 0, -.0005), 'bridge': (0, 0, -.0140), 'nose side': (0, 0, -.0045),
            'nose tip': (0, .004, -.0185), 'nose under': (0, .004, -.0195), 'nose tip side': (-.003, .002, -.0165), 'nostril': (-.006, .002, -.0065), 'nose foot': (-.002, 0, -.0045), 'nose base': (0, 0, -.0045), 'upper lip': (0, 0, -.0065), 'upper lip side': (0, 0, -.0045), 'mouth': (0, 0, -.0030), 'mouth side': (0, 0, -.0015),
            'lower lip': (0, 0, -.0050), 'lower lip side': (0, 0, -.0030), 'lip fold': (0, 0, .0010), 'jaw corner': (-.0095, .016, .002), 'jaw': (-.0070, .0085, 0), 'behind jaw': (-.006, .010, 0), 'jaw under side': (-.004, .004, 0), 'neck side': (-.017, .006, -.002), 'nape low': (0, .006, .004), 'chin side': (-.0065, .001, -.004), 'chin': (0, .002, -.006), 'hollow': (.002, .002, .002), 'cheekbone': (0, -.002, .001), 'cheek': (.002, 0, .002),
            'crown': (0, .006, 0), 'side top': (.003, .002, 0), 'back top': (0, .004, -.004)}
    lm = body.marks(soft, *changes, scale=scale)
    for k in ('chin', 'chin side', 'jaw', 'jaw under side'): x, y, z = lm[k]; lm[k] = (x * chin, y, z)
    return {k: (x * wide, y, z) for k, (x, y, z) in lm.items()}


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
def larger(dots):
    """How much larger eyes and brows are drawn on somebody who stands so many dots high on the screen of the game, for the face to be read from there: 1 from 320 dots up, 1.3 at most."""
    return max(1., min(1.3, (320 / dots) ** .5)) if dots else 1.


def size_of(skin):
    """How much larger than a real one this head was made. eyes, brows and mouth take their measures as on a real one: divide by this what was read on the sheet."""
    return _big(skin)


def quiet(f):
    """No line inside the face: only its outline, and the nose seen from the side."""
    top = f.skin((0, 1, 0))[1]; on_ = lambda x: max(0., min(1., x)); f.line = [1 - (.97 if abs(p[0]) > .004 else .2) * on_((p[2] - .030) / .025) * on_((.046 - abs(p[0])) / .020) * on_((p[1] / top - .10) / .10) * on_((.75 - p[1] / top) / .10) for p in f.v]; return f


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
            half = lambda u, y: (lambda a: inside(cx + ox + rx * kx * math.cos(a), cy + oy + ry * ky * (y * math.sin(a))))(math.pi * (1 - u)); parts.append(drawn(skin, f'{name}_{n}', lambda u: put(half(u, top)), lambda u: put(half(u, bottom)), tone, off, 10, 2))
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


def mouth(skin, wide=.026, open_=0., smile=.0022, at=.0560, line='#7a3b3a', inside='#8e3436', tongue='#d9706c', teeth='#fbf7f5'):
    """A drawn mouth: one line that thins out at both ends, or open (0 to 1, and beyond for a laugh) with its teeth, its tongue and a line round it. smile: metres that its corners are higher. Make one piece for each word it says and show them one at a time."""
    big = _big(skin); at, wide, smile = at * big, wide * big, smile * big; x = lambda u: (u - .5) * wide; y = lambda u: at + smile * (2 * abs(u - .5)) ** 2; round_ = lambda u: math.sin(math.pi * min(1., max(0., u)))
    if open_ <= 0: return drawn(skin, 'mouth', lambda u: (x(u), y(u) + .0011 * big * round_(u) ** .6), lambda u: (x(u), y(u) - .0011 * big * round_(u) ** .6), line, .0010, 16, 1)
    d = .020 * big * open_; low = lambda u: y(u) - d * round_(u) ** .62; e = .0015 * big; away = lambda u: x(u) + (u - .5) * 2 * e
    return join('mouth', drawn(skin, 'edge', lambda u: (away(u), y(u) + e), lambda u: (away(u), low(u) - e), line, .0008, 16, 5), drawn(skin, 'm', lambda u: (x(u), y(u)), lambda u: (x(u), low(u)), inside, .0012, 16, 5), drawn(skin, 't', lambda u: (x(.2 + u * .6), low(.2 + u * .6) + d * .48 * round_(u) ** .7), lambda u: (x(.2 + u * .6), low(.2 + u * .6)), tongue, .0016, 12, 3),
                drawn(skin, 'w', lambda u: (x(.07 + u * .86), y(.07 + u * .86)), lambda u: (x(.07 + u * .86), max(low(.07 + u * .86), y(.07 + u * .86) - d * .17)), teeth, .0018, 12, 1))


def blush(skin, tone='#f29a90', at=(.050, .0640), wide=.016, high=.0060, lines_=3):
    """A few short strokes on each cheek."""
    big = _big(skin); put = lambda s, i, k: (s * (at[0] + wide * (i / max(1, lines_ - 1) - .5) + k * high * .35) * big, (at[1] + k * high / 2) * big); w = .0007 * big
    return [join(f'blush_{n}', *(drawn(skin, f'b{i}', lambda u, i=i, s=s: (put(s, i, 1 - 2 * u)[0] + w, put(s, i, 1 - 2 * u)[1]), lambda u, i=i, s=s: (put(s, i, 1 - 2 * u)[0] - w, put(s, i, 1 - 2 * u)[1]), tone, .0010, 3, 1) for i in range(lines_))).set(unlit=True, double=True, bones=['head'], crease=180) for s, n in ((1, 'l'), (-1, 'r'))]


def hair(skin, tone, fringe=7, sides=3, back=9, long_=.10, seed=3, lift=.020, drop=.050, loose=.35, wide=1.5):
    """
    A cap and thick pointed locks over it: a start, to be changed lock by lock until it is that of the sheet. fringe, sides (on each), back: how many; long_: metres that the back falls below the nape (below 0, short); drop: how far the
    fringe comes down from the hairline; lift: how far the hair stands off the skull; loose: how unlike one another they are; wide: how broad each lock is (1 thin, 1.5 thick, 2 a few great ones).
    For short or chin-long hair, `tousled` is better.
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
        parts.append(tube(f'lock_{len(parts):02d}', path, [width * wide * k for k in (.35, .8, 1., 1., .85, .55, 0)], sides=6, steps=2, flat=.42, out=out, tip=True, tone=tone).set(bones=['head'], crease=100))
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


# Short tousled hair, read on the head sheet. The round of its mass, in metres from the chin and from the middle of the head; and its locks: where each lies (degrees round the head from the front to its own left), how far down from the crown it begins to
# be seen (0: its line starts at the crown), how high its point is, how wide it is, degrees its point has gone round, metres its point stands out of the mass.
ROUND = dict(top=.262, middle=.135, low=-.060, side=.118, front=.114, back=.142, at=-.014)
TOUSLED = [
    (0, 9, .100, .086, -2, .004), (27, 10, .114, .048, 5, .006), (-29, 10, .111, .048, -5, .006), (18, 40, .116, .026, 3, .002), (-19, 40, .118, .026, -3, .002),
    (43, 12, .060, .062, 8, .003), (-43, 12, .062, .062, -8, .003), (64, 16, .070, .078, 4, .018), (-64, 16, .072, .078, -4, .018), (76, 44, .150, .066, 26, .050), (-76, 44, .150, .066, -26, .050),
    (92, 36, .050, .090, 4, .026), (-92, 36, .052, .090, -4, .026), (122, 44, .036, .094, 2, .030), (-122, 44, .038, .094, -2, .030), (152, 42, .050, .094, 2, .020), (-152, 42, .048, .094, -2, .020), (180, 30, .030, .100, 0, .010),
    (116, 42, .140, .072, 14, .046), (-116, 42, .140, .072, -14, .046), (162, 46, .128, .066, 6, .040), (-162, 46, .128, .066, -6, .040),
]
UNDER = [(84, 84, .030, .046, 4, .012), (-84, 84, .030, .046, -4, .012), (106, 80, .012, .056, 4, .014), (-106, 80, .012, .056, -4, .014), (130, 80, -.002, .056, 2, .010), (-130, 80, -.002, .056, -2, .010), (156, 80, -.012, .056, 2, .004), (-156, 80, -.012, .056, -2, .004), (180, 80, -.018, .056, 0, .002)]


def tousled(skin, tone, locks=None, under=None, round_=None, dark=None, thick=.014, cap=None):
    """
    Short or chin-long hair of a drawing: ONE clean round mass, and broad locks that lie on it and leave it in points. It is what most modern heads have; a helmet or threads is what comes out without it. locks, under: rows as TOUSLED
    and UNDER have them (one row is one lock: "that one longer" is one number; a seventh number, where along it the lock begins to narrow: .4 a spike, .9 a smooth strand with a small point); under: the ones in the shade behind, in `dark`. round_: the mass, as ROUND; cap: degrees from the crown that it is closed, (in front, behind).
    """
    R = {**ROUND, **(round_ or {})}; ys = [p[1] for p in skin.v]; top, low = max(ys), min(ys); mid = (0, low + (top - low) * .56, -.006 * _big(skin)); dark = dark or shade(tone, .66); locks, under = TOUSLED if locks is None else locks, UNDER if under is None else under; c = (0, R['middle'], R['at']); front, behind = cap or (52, 104)

    def on_(lat, lon, off):
        """A place of the mass, off metres out of it; never inside the head. And the way it looks there."""
        s, k = math.sin(lat), math.cos(lat); u, z = R['top'] - R['middle'] if k > 0 else R['middle'] - R['low'], R['front'] if math.cos(lon) > 0 else R['back']
        n = unit((s * math.sin(lon) / R['side'], k / u, s * math.cos(lon) / z)); p = add(c, (R['side'] * s * math.sin(lon), u * k, z * s * math.cos(lon))); d = sub(p, mid); far = size(d); d = mul(d, 1 / far); need = size(sub(skin.skin(d), mid)) + .007
        return add(add(mid, mul(d, max(far, need))) if p[1] > low else p, mul(n, off)), n

    def lat_of(y): u = R['top'] - R['middle'] if y > R['middle'] else R['middle'] - R['low']; return math.acos(max(-.985, min(.999, (y - R['middle']) / u)))

    def shell(name, a, b, tone, off, cols=34, rows=7):
        v, n, f = [], [], []
        for j in range(rows + 1):
            for i in range(cols): lon = math.tau * i / cols; x = a(lon) + (b(lon) - a(lon)) * j / rows; p, q = on_(max(1e-3, x), lon, off); v.append(p); n.append(q)
        for j in range(rows):
            for i in range(cols): p, q = j * cols + i, j * cols + (i + 1) % cols; f += [(p, p + cols, q + cols), (p, q + cols, q)]
        q = Part(name, v, f, tone).set(bones=['head'], crease=180); q.facing_as = n; q.line = [min(1., max(0., j - 1)) for j in range(rows + 1) for _ in range(cols)] if name == 'cap' else None; return q
    ease = lambda x: (lambda t: t * t * (3 - 2 * t))(max(0., min(1., x))); edge = lambda lon: math.radians(front + (behind - front) * ease((abs(math.remainder(lon, math.tau)) - .9) / .7))
    parts = [shell('cap', lambda lon: 0., lambda lon: min(edge(lon), math.radians(88)), tone, 0.), shell('cap_under', lambda lon: min(edge(lon), math.radians(70)), lambda lon: edge(lon), dark, -.010, rows=3).set(unlit=True)]

    def lock(name, row, tone, off, thick):
        lon, start, tip, wide, lean, flick, *more = row; lon, lean = math.radians(lon), math.radians(lean); a, b = math.radians(max(start, 3)), lat_of(tip); m, q = 6, 4; rows, looks = [], []; till = more[0] if more else .40; down_ = [j / m for j in range(m + 1)] if not more else [till * j / 6 for j in range(6)] + [till, (1 + till) / 2, 1.]; m = len(down_) - 1
        for j in range(m + 1):
            s = down_[j]; lat = a + (b - a) * s; w = wide / 2 * (min(1., .30 + s / .40 * .70) if s < till else (1 - ((s - till) / (1 - till)) ** 1.7)); p, _ = on_(lat, lon + lean * s ** 1.6, 0); r = max(.02, math.hypot(p[0] - c[0], p[2] - c[2])); line, look = [], []
            for i in range(q):
                t = 2 * i / (q - 1) - 1; p, n = on_(lat, lon + lean * s ** 1.6 + min(1.2, w / r) * t, off * min(1., s * 4 - .3) + thick * .55 * (1 - t * t) * min(1., s * 3) * (1 - s * .5)); out = unit((n[0], n[1] * .2, n[2])); e = max(0., (s - .45) / .55); line.append(add(p, mul(out, flick * e * e))); look.append(n)
            rows.append(line); looks.append(look)
        far_ = size(sub(rows[-1][0], rows[0][q // 2]))
        p = leaf(name, rows, looks, thick, tone).set(bones=['head'], crease=180); p.line = [min(1., max(0., 4 * dist / far_ - .7)) for dist in (size(sub(v, rows[0][q // 2])) for v in p.v)]; return p
    for i, row in enumerate(under): parts.append(lock(f'lock_under{i:02d}', row, dark, -.007 + .0025 * (i % 2), thick * .7).set(unlit=True))
    for i, row in enumerate(locks): parts.append(lock(f'lock_{i:02d}', row, tone, .004 + .0035 * (i % 3), thick))
    return parts


FRINGE = [(0, 16, .128, .060, -3, .002, .62), (-22, 16, .134, .056, -4, .002, .62), (23, 16, .136, .056, 4, .002, .62), (-42, 18, .104, .046, -5, .002, .60), (43, 18, .100, .046, 5, .002, .60)]


def smooth(skin, tone, long_=.020, fringe=None, round_=None, dark=None, strands=17, uneven=.008, face_=62, curl=-.012, thick=.012, locks=()):
    """
    Smooth hair that falls and ends in one line: a bob, a page's cut. long_: the height of its ends over the chin (below 0, under it); fringe: rows as FRINGE has them, [] for none; strands: into how many it parts round the head, and uneven: how
    unlike their lengths are, metres; face_: degrees from the middle of the face where it begins; curl: how far the ends go in (below 0) or out; locks: rows of TOUSLED besides, one that stands out. Hair past the shoulders: `hair(long_=)`.
    """
    R = dict(top=.258, middle=.135, low=min(-.10, long_ - .12), side=.116, front=.112, back=.136, at=-.004); R.update(round_ or {}); dark = dark or shade(tone, .70); turn = (360 - 2 * face_) / (strands - 1); wide = math.radians(turn) * (R['side'] + R['back']) / 2 * 1.9
    fall = lambda off, more, k: [(a if a <= 180 else a - 360, 50 if off else 10, long_ + more + uneven * math.sin(i * 2.4 + k), wide, 0, curl, .90) for i, a in ((i, face_ + turn * (i + off)) for i in range(strands - (off > 0)))]
    return tousled(skin, tone, [*fall(0, 0., 0), *(FRINGE if fringe is None else fringe), *locks], fall(.5, .004, 1), R, dark, thick)


def flick(skin, tone, at=(-.004, .255, .004), tall=.062, wide=.018, to=.030):
    """The one lock that stands up on its own, a crescent: where it is born, how tall, how wide, how far its point leans to its own left (below 0, to its right)."""
    x, y, z = at; k = 1 if to >= 0 else -1; path = [(0, -.012, 0), (-.30 * k, .22, .10), (-.36 * k, .50, .16), (0, .84, .20)]; path = [(x + a * tall, y + b * tall, z + c * tall) if i else (x, y + b, z) for i, (a, b, c) in enumerate(path)] + [(x + to, y + tall, z + .22 * tall)]
    return tube('flick', path, [wide * .30, wide * .46, wide * .50, wide * .30, 0], sides=6, steps=3, flat=.5, out=(0, 0, 1), tip=True, tone=tone).set(bones=['head'], crease=180)


def gleam(hair, tone, at=(0., .208), wide=.17, high=.030, teeth=5, slant=0., face=(0, 0, 1), name='gleam', lift=.0045, zigzag=1.):
    """The light on drawn hair: one band with zigzag edges, laid on whatever spikes are there, seen from `face`. at: across and height, in metres of the head; wide, high: its size; slant: how much it climbs to one side; zigzag: 1 the teeth of the nineties, 0 an even band, as today."""
    import numpy as np

    from . import rays
    v, f = [], []
    for p in hair: n = len(v); v += p.v; f += [tuple(i + n for i in t) for t in p.f]
    V, F = np.array(v), np.array(f); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; tree = rays.Tree(V, F); way = np.array(unit(face), float); side = np.cross((0, 1, 0), way); m = teeth * 4 + 1; pts, tri = [], []
    for i in range(m):
        u = i / (m - 1) * 2 - 1; saw = .5 + (abs((i / 4) % 1 - .5) * 2 - .5) * zigzag; fade = max(0., 1 - abs(u) ** 2.2); mid = at[1] - .018 * u * u + slant * u * wide / 2; up, down = mid + high * (.15 + .55 * saw) * fade, mid - high * (.75 - .75 * saw) * fade
        for y in np.linspace(up, down, 4): start = side * (at[0] + u * wide / 2) + (0, y, 0) + way * .6; d, k = tree.hit(start, -way); pts.append(tuple(start - way * (d[0] - lift)) if k[0] >= 0 and abs(N[k[0]] @ way) > .3 else None)
    for i in range(m - 1):
        for j in range(3):
            a = i * 4 + j; q = (a, a + 1, a + 5, a + 4)
            if all(pts[x] for x in q) and max(size(sub(pts[x], pts[y])) for x in q for y in q) < .045: tri += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    used = sorted({i for t in tri for i in t}); new = {i: k for k, i in enumerate(used)}; return Part(name, [pts[i] for i in used], [tuple(new[i] for i in t) for t in tri], tone).set(bones=['head'], unlit=True, double=True, crease=180)


def head(style='modern', skin='#f0c3a2', hair_='#3a3036', iris='#4a78c8', light=None, scale=1.06, chin=None, table=None):
    """
    A whole drawn head by its decade, to be changed afterwards to what the sheet says: style 'modern' (large round eyes, soft locks) or 'nineties' (sharp chin, tall eyes under a strong lash, black wedge for a nose, large angular spikes with a
    zigzag light). light: the tone of that light; table: the spikes, rows as SHORT has them. Gives its landmarks and its pieces, for body.place.
    """
    from . import body
    if style not in ('modern', 'nineties'): raise SystemExit("style: 'modern' or 'nineties'")
    old = style == 'nineties'; n = NINETIES if old else {'face': {}, 'eyes': {}, 'brows': {}, 'mouth': {}}; lm = face(n['face'], chin=chin or (.80 if old else 1.), scale=scale); f = calm(body.head(lm, tone=skin, soft=.10, across=32, down=28), .97 if old else .88, 1. if old else 0.)
    top = f.skin((0, 1, 0))[1]; on_ = lambda x: max(0., min(1., x)); f.line = [1 - (.85 if abs(p[0]) > .004 else .35) * on_((p[2] - .030) / .025) * on_((.046 - abs(p[0])) / .020) * on_((p[1] / top - .10) / .10) * on_((.75 - p[1] / top) / .10) for p in f.v]                     # no line inside the face: only the outline, and the nose in profile
    parts = [f, *body.ears(lm, tone=skin, around=12), *eyes(f, iris=iris, **n['eyes']), *brows(f, INK if old else shade(hair_, .6), **n['brows']), mouth(f, **({'line': INK} if old else {}), **n['mouth'])]; h = spikes(f, hair_, table) if old else hair(f, hair_); parts += h
    if old:
        L = light or mix_(hair_, '#9a8cff', .50); parts.append(nose(f))
        for i, k in enumerate((dict(at=(-.034, .205), wide=.105, high=.034, teeth=3, slant=.12), dict(at=(.072, .186), wide=.05, teeth=2, slant=-.5), dict(at=(0, .185), wide=.17, high=.036, teeth=4, face=(0, 0, -1)), dict(at=(.02, .190), wide=.12, high=.034, teeth=3, face=(1, 0, 0)), dict(at=(-.02, .190), wide=.12, high=.034, teeth=3, face=(-1, 0, 0)))): parts.append(gleam(h, L, name=f'gleam{i}', **k))
    return lm, parts


def button(skin, at=.0690, out=.0095, wide=.0090):
    """A small pointed nose, seen only from the side: from the front it takes the light of the face and is not there. out: how far its point stands."""
    big = _big(skin); at, out, wide = at * big, out * big, wide * big; ring = [on(skin, wide * math.cos(a) * (.8 if math.sin(a) > 0 else 1), at + wide * (1.9 if math.sin(a) > 0 else .45) * math.sin(a), -.0012) for a in (math.tau * i / 8 for i in range(8))]; tip = on(skin, 0, at, out)
    p = Part('nose', [*ring, tip], [(i, (i + 1) % 8, 8) for i in range(8)], skin.tones[0]).set(bones=['head'], crease=180); p.facing_as = [(0., .30, .95)] * 9; p.line = [0.] * 8 + [.5]; return p


def _read(a, top, chin, mid, skin):
    """What a drawn head seen from the front measures, as shares of its height from the chin to the top of its hair. a: the picture, numbers 0 to 255."""
    import numpy as np
    a = np.asarray(a, float)[..., :3]; H = chin - top; lum = a @ (.3, .59, .11); own = np.dot(rgb_(skin), (.3, .59, .11)); reach = int(.55 * H); row = lambda k: int(round(chin - k * H)); out = {}
    white = (a.min(2) > 222) & (a.max(2) - a.min(2) < 30); white[:row(.62)] = white[row(.22):] = False; white[:, :max(0, mid - int(.36 * H))] = False; white[:, mid + int(.36 * H):] = False; y, x = np.nonzero(white)
    if len(y) > 20:
        many = np.bincount(y); rows = np.flatnonzero(many > .15 * many.max()); near = (y >= rows[0]) & (y <= rows[-1]); y, x = y[near], np.abs(x[near] - mid); lo, hi = np.percentile(x, (1, 99)); low, high = np.percentile(y, (99, 1))
        out.update(wide=(hi - lo) / H, tall=(low - high) / H, apart=(hi + lo) / 2 / H, high=(chin - (low + high) / 2) / H)
    under = out.get('high', .36) - out.get('tall', .18) / 2; A, B = row(under * .74), row(under * .30); half = int(.125 * H); dark = lum[A:B, mid - half:mid + half] < own * .58;                       # drawn with a line: the shade on the skin is lighter than that
    ys, xs = np.nonzero(dark)
    if len(ys) > 5:                                                                                 # the nose may be in there too: the mouth is the widest of what is drawn
        rows = np.unique(ys); groups = np.split(rows, np.flatnonzero(np.diff(rows) > .02 * H) + 1); best = max(groups, key=lambda g: np.ptp(xs[(ys >= g[0]) & (ys <= g[-1])])); own_ = (ys >= best[0]) & (ys <= best[-1]); ys, xs = ys[own_], xs[own_]
    if len(ys) > 5: out.update(mouth=(np.percentile(xs, 99) - np.percentile(xs, 1)) / H, mouth_at=(chin - A - np.percentile(ys, 3)) / H)
    for name, k in (('cheek', under * .62), ('jaw', under * .25)):
        side = []; line = lum[max(0, row(k) - 1):row(k) + 2].mean(0); start = int(out.get('mouth', .1) * H / 2 + .02 * H)
        for s in (1, -1): d = next((d for d in range(start, reach) if 0 <= mid + s * d < len(line) and line[mid + s * d] < own * .55), None); side += [d] if d else []
        if side: out[name] = sum(side) / len(side) * 2 / H
    return out


def against(parts, sheet, top, chin, mid, skin='#f0c3a2', out=None):
    """
    The head that was made, seen from the front, beside its head sheet: which number to move and by how much. A help for the eye, never a gate. parts: the pieces of the head before body.place; top, chin, mid: in dots of the sheet, the top of the hair without
    the lock that stands up, the point of the chin, and the middle line of the face seen from the front. out: a picture of both side by side.
    """
    import numpy as np
    from PIL import Image

    from . import read, view
    its = read.head(sheet); H = its.get('chin', chin) - its['top']
    if 'chin' in its and max(abs(top - its['top']), abs(chin - its['chin']), abs(mid - its['mid'])) > .08 * H: return [f"  top, chin and middle line given as {top}, {chin}, {mid}: on this sheet they seem to be {its['top']}, {its['chin']}, {its['mid']}. First the numbers of the sheet (forge.py read ID), then the face is compared"]
    face_ = next(p for p in parts if p.name == 'face'); big = _big(face_); crown = max(p[1] for q in parts if q.name.startswith(('face', 'cap', 'lock', 'spike')) for p in q.v); px = 700; f = (-.75 * crown, -.10 * crown, .75 * crown, 1.35 * crown); k = px / (f[3] - f[1])
    im = Image.open(sheet).convert('RGB'); mine = view.image(view.draw([p for p in parts if not p.name.startswith('blush')] + lines(parts, wide=.003), 0, 0, px, f, ground=(.77, .77, .77), cel=True, shadow=False)); a = _read(np.asarray(im), top, chin, mid, skin); b = _read(np.asarray(mine), (f[3] - crown) * k, f[3] * k, mine.width // 2, skin); m = crown / big
    if out: s = crown * k / (chin - top); cut = im.crop((mid - int(.75 * (chin - top)), top - int(.35 * (chin - top)), mid + int(.75 * (chin - top)), chin + int(.1 * (chin - top)))).resize(mine.size); both = Image.new('RGB', (mine.width * 2, px)); both.paste(cut, (0, 0)); both.paste(mine, (mine.width, 0)); both.save(out)
    say = (('wide', 'width of the eye', 'eyes(wide=)', 1), ('tall', 'height of the eye', 'eyes(tall=)', 1), ('apart', 'from the nose to the eye', 'eyes(at=(THIS, ))', 1), ('high', 'from the chin to the eye', 'eyes(at=( , THIS))', 1), ('mouth', 'width of the mouth', 'mouth(wide=)', 1), ('mouth_at', 'from the chin to the mouth', 'mouth(at=)', 1), ('cheek', 'width of the face at the mouth', "face({'jaw corner': (THIS, 0, 0)})", .5), ('jaw', 'width of the chin', "face({'jaw': (THIS, 0, 0)}), or chin=", .5)); told = []
    for key, name, knob, share in say:
        if key not in a or key not in b: told.append(f'  {name}: not read, look at it'); continue
        d = (a[key] - b[key]) * m * share; told.append(f"  {name}: sheet {a[key]:.2f}, yours {b[key]:.2f}" + (f'   {knob} {d:+.4f}, or {(a[key] - b[key]) * (chin - top) * share:+.0f} dots of this sheet' if abs(a[key] - b[key]) > .012 else '   good'))
    return told


def nose(skin, tone=INK, at=(.002, .0670), high=.016, wide=.0055):
    """The nose of a drawing: its shadow alone, one small black wedge under its bridge, a little to one side."""
    big = _big(skin); x, y, h, w = at[0] * big, at[1] * big, high * big, wide * big
    return drawn(skin, 'nose_mark', lambda u: (x + w * .15 * u, y + h * (1 - u)), lambda u: (x - w * math.sin(math.pi * min(1, u * .62)) * (1 if u < .96 else .8), y + h * (1 - u) - h * .10 * u), tone, .0012, 10, 2)


def lighter(parts, faces):
    """The same person for afar: thinned until, with its dark line, it has about so many faces. Before `lines`. The head keeps more than the rest; under 6000 the drawn folds go."""
    if faces < 6000: parts[:] = [p for p in parts if not p.name.startswith(('fold_', 'toecap', 'knee_', 'strap_edge'))]
    for p in parts:
        if p.inner: p.f, p.tones, p.inner = p.f[:p.inner[0]] + p.f[p.inner[1]:], p.tones[:p.inner[0]] + p.tones[p.inner[1]:], None      # from afar nobody sees a lining
    lit = [p for p in parts if not p.unlit]; flat = sum(len(p.f) for p in parts) - sum(len(p.f) for p in lit)
    weigh = {id(p): len(p.f) * (1.8 if p.name.startswith(('head', 'face', 'lock', 'hand', 'fingers', 'dress', 'top', 'coat', 'legs', 'arm', 'trousers')) else 1.) for p in lit}; share = max(600, (faces - flat) / 1.5) / sum(weigh.values())
    for p in lit:
        if share < 1 and len(p.f) > 24 and not p.uv: thin([p], max(24, int(weigh[id(p)] * share)))
    return parts


def _half(p, share):
    """The same piece with a share of its faces, for its dark line: an outline needs few. Each corner that stays keeps what it carries."""
    q = p.copy()
    if p.line: f = [i for i, t in enumerate(p.f) if max(p.line[x] for x in t) > .02]; q.f, q.tones = [p.f[i] for i in f], [p.tones[i] for i in f]
    if p.inner: f = [i for i in range(len(p.f)) if not p.inner[0] <= i < p.inner[1]]; q.f, q.tones = [p.f[i] for i in f], [p.tones[i] for i in f]
    at = {v: i for i, v in enumerate(p.v)}; q.facing_as = None; way = p.spread or p.facing_as or p.normals()
    if len(q.f) > 60 and share < 1 and not p.spread: thin([q], int(len(q.f) * share))
    ids = [at[v] for v in q.v]; q.spread = [way[i] for i in ids]; q.shares = [p.shares[i] for i in ids] if p.shares else None; q.line = [p.line[i] for i in ids] if p.line else None; return q


def lines(parts, wide=.0026, face=.0014, skip=(), tone=INK, uneven=0., share=.5):
    """The dark line round everything: each piece a little larger, inside out. Thinner on the face; none round what is itself drawn, nor round glass. uneven: 0 one thickness, 1 as a brush leaves it, full below and on the shaded side, thin above. share: how many of the faces of each piece it takes; an outline needs no more than half."""
    far = lambda w: (lambda p, n: w * (1 + uneven * (-.55 * n[1] - .30 * n[0] + .25 * math.sin(p[1] * 23 + p[0] * 17)))) if uneven else w
    return [outline(h, far(face if p.name.startswith(('face', 'ear')) else wide), tone) for p in parts for h in [None if (p.unlit and not p.spread or p.hull or p.clear or p.cut or p.double or p.name.startswith(tuple(skip) or ('\0',))) else _half(p, share)] if h and h.f]


def rgb_(c): return [int(c[i:i + 2], 16) for i in (1, 3, 5)]
def mix_(a, b, k): p, q = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b)); return '#' + ''.join(f'{round(x + (y - x) * k):02x}' for x, y in zip(p, q))
def shade(tone, k, cold='#3a2a58'):
    """The same tone in the shade: darker and a little towards a cold violet, never towards grey."""
    return mix_(mix_('#000000', tone, k), cold, .22 * (1 - k))
