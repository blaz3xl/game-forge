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


def calm(skin, much=.88):
    """The light runs over a drawn face as over a smooth ball: nose, mouth and cheeks throw no broken shade on it."""
    from .shape import mix
    mid = (0., skin.skin((0, 0, 1))[1], skin.skin((0, 1, 0))[2]); own = skin.normals(); skin.facing_as = [unit(mix(n, unit((p[0] - mid[0], (p[1] - mid[1]) * .75, p[2] - mid[2] + .02)), much)) for n, p in zip(own, skin.v)]; return skin


def on(skin, x, y, off=.0006):
    """The place of the face that is seen from the front at x, y, lifted a little: whatever is drawn on it lies there."""
    mid = (0., skin.skin((0, 0, 1))[1], skin.skin((0, 1, 0))[2]); z = .09
    for _ in range(25): q = (x, y - mid[1], z - mid[2]); l = size(q); k = size(sub(skin.skin(mul(q, 1 / l)), mid)) / l - 1; z = max(mid[2] + .02, z + .7 * k * l * l / max(z - mid[2], .02))
    at = lambda a, b: skin.skin(unit(sub((a, b, z), mid))); p = at(x, y); n = unit(cross(sub(at(x + .002, y), p), sub(at(x, y + .002), p))); return add((x, y, z), mul(n if n[2] > 0 else mul(n, -1), off))


def drawn(skin, name, top, low, tone, off=.0006, across=18, down=6, lit=False):
    """A flat shape drawn on the face between two lines: top(u) and low(u) give (x, y), u from 0 to 1. Its own piece, its own tone; lit: it takes the shade of the game, instead of staying as it is."""
    v = []
    for j in range(down + 1):
        for i in range(across + 1): a, b = top(i / across), low(i / across); k = j / down; v.append(on(skin, a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, off))
    w = across + 1; f = [t for j in range(down) for i in range(across) for a in (j * w + i,) for t in ((a, a + w, a + w + 1), (a, a + w + 1, a + 1))]; a, b, c = (v[i] for i in f[len(f) // 2]); u, q = sub(b, a), sub(c, a)
    if u[0] * q[1] - u[1] * q[0] < 0: f = [(a, c, b) for a, b, c in f]
    return Part(name, v, f, tone).set(bones=['head'], unlit=not lit, crease=180, double=True)


def _big(skin): return skin.skin((0, 1, 0))[1] / .241                            # how much larger than a real one its head was made


def eyes(skin, iris='#4a78c8', at=(.0345, .1110), wide=.0385, tall=.0330, tilt=4., open_=1., white='#fbf7f5', dark=None, line=INK, round_=.82):
    """
    Two drawn eyes: white, iris in two tones, pupil, two lights, upper lash with its corner, lower lash. at: their middle (from the nose, from the chin); wide, tall: metres; tilt: degrees that the outer corner is higher;
    open_: 1 open, .1 shut; round_: how full the upper lid is. Measure all of it on the head sheet.
    """
    big = _big(skin); at, wide, tall = (at[0] * big, at[1] * big), wide * big, tall * big; parts = []; dark = dark or shade(iris, .48); t = math.tan(math.radians(tilt)); h = tall * open_

    def lid(u, high): x = (u - .5) * wide; return at[0] + x, at[1] + x * t + high * h * max(0., 1 - abs(2 * u - 1) ** (2.6 if round_ > .6 else 2)) ** (1 / (1 + round_))

    for s, n in ((1, 'l'), (-1, 'r')):
        put = lambda q, s=s: (q[0] * s, q[1]); up, low = lambda u: lid(u, .54), lambda u: lid(u, -.46); cx, cy, rx, ry = at[0] - wide * .02, at[1] + h * .03, wide * .335, tall * .50
        edge = lambda x: (x - at[0]) / wide + .5; inside = lambda x, y: (x, max(min(y, up(edge(x))[1]), low(edge(x))[1]))

        def disc(name, tone, kx, ky, ox=0., oy=0., off=.001, top=1., bottom=-1.):
            half = lambda u, y: (lambda a: inside(cx + ox + rx * kx * math.cos(a), cy + oy + ry * ky * (y * math.sin(a))))(math.pi * (1 - u)); parts.append(drawn(skin, f'{name}_{n}', lambda u: put(half(u, top)), lambda u: put(half(u, bottom)), tone, off, 16, 6))
        parts.append(drawn(skin, f'eye_{n}', lambda u: put(up(u)), lambda u: put(low(u)), white, .0006))
        disc('iris', iris, 1, 1, off=.0010); disc('irisdark', dark, 1, 1, off=.0013, bottom=.05); disc('pupil', line, .42, .50, off=.0016); disc('glow', mix_(iris, '#ffffff', .45), .62, .30, 0, -ry * .55, .0015)
        if open_ > .4: disc('light', '#ffffff', .27, .25, -rx * .34 * s, ry * .44, .0020); disc('lightlow', '#ffffff', .13, .12, rx * .36 * s, -ry * .42, .0020)
        thick = lambda u: tall * (.045 + .125 * math.sin(math.pi * min(1, .25 + u * .75)) ** .8) * (1 if u < .97 else .5); wing = lambda u: wide * .09 * max(0, u - .82) / .18
        parts.append(drawn(skin, f'lash_{n}', lambda u: put((up(u)[0] + wing(u), up(u)[1] + thick(u) + wing(u) * .35)), lambda u: put((up(u)[0] + wing(u) * .8, up(u)[1] - tall * .015)), line, .0024))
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
        parts.append(tube(f'lock_{len(parts):02d}', path, [width * k for k in (.35, .8, 1., 1., .85, .55, 0)], sides=8, steps=4, flat=.42, out=out, tip=True, tone=tone).set(bones=['head'], crease=100))
    wob = lambda a: r.uniform(-a, a) * loose
    for i in range(fringe): k = (i + .5) / fringe * 2 - 1; d = drop * (1 + wob(.5)) * (1 + .35 * abs(k)); lock(k * .86 + wob(.08), lambda p, w, d=d, k=k: (p[0] * .93 + wob(.012), line - d, p[2] + .006 - .010 * abs(k)), .0165 * (1 + wob(.3)), d * .8)
    for s in (1, -1):
        for i in range(sides): lon = s * (1.06 + .38 * i); d = (top - low) * (.42 + .10 * i) * (1 + wob(.3)); lock(lon, lambda p, w, d=d: (p[0] * 1.0 + wob(.01), p[1] - d, p[2] + .004), .0175 * (1 + wob(.3)), d * .75)
    for i in range(back): k = (i + .5) / back * 2 - 1; d = max(.02, (top - low) * .22 + long_ * (1 + wob(.35))); lock(math.pi + k * 1.02, lambda p, w, d=d: (p[0] * 1.02 + wob(.015), p[1] - d, p[2] - .010), .0205 * (1 + wob(.25)), d * .8)
    return parts


def lines(parts, wide=.0026, face=.0014, skip=(), tone=INK):
    """The dark line round everything: each piece a little larger, inside out. Thinner on the face; none round what is itself drawn, nor round glass."""
    return [outline(p, face if p.name.startswith(('face', 'ear')) else wide, tone) for p in parts if not (p.unlit or p.hull or p.clear or p.cut or p.double or p.name.startswith(tuple(skip) or ('\0',)))]


def mix_(a, b, k): p, q = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b)); return '#' + ''.join(f'{round(x + (y - x) * k):02x}' for x, y in zip(p, q))
def shade(tone, k, cold='#3a2a58'):
    """The same tone in the shade: darker and a little towards a cold violet, never towards grey."""
    return mix_(mix_('#000000', tone, k), cold, .22 * (1 - k))
