"""The place of the first page: a lighthouse on its rock, at the hour when the lamp is lit."""
import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from forge import look
from forge.shape import Noise, Part, blob, box, lathe, loft, plate, shade, tube

STONE, WALL, RED, ROOF, LIT, PINE, WOOD, SAND = '#6b6660', '#efe3c8', '#b8512f', '#2f5560', '#ffd583', '#37513a', '#6f4a33', '#c9a873'


def parts():
    rock = blob('rock', [('ball', (0, -.4, 0), (4.6, 1.7, 3.4)), ('ball', (-3.2, -.5, .6), (2.3, 1.15, 2.)), ('ball', (3.6, -.7, .2), (2.5, 1.1, 2.1)), ('ball', (1.1, .4, -.6), (2.5, 1.15, 1.9)), ('ball', (-6.3, -.6, .9), (.9, .72, .8)), ('ball', (7.2, -.6, .7), (.7, .6, .7))], .23, .5, STONE).rough_up(.16, .55, 3)
    rock.crease = 24
    out = [rock]
    y, r0 = 1.25, lambda t: 1.18 - .42 * t + .10 * (1 - t) ** 6
    for i in range(6): out.append(loft(f'tower_{i}', [{'y': y + 1.02 * (i + k), 'x': 1.1, 'z': -.6, 'w': r0((i + k) / 6), 'd': r0((i + k) / 6)} for k in (0, .5, 1)], 36, 2, tone=RED if i % 2 else WALL))
    at = lambda p, h: p.move(1.1, y + h, -.6)
    out += [at(lathe('gallery', [(0, 0), (.80, 0), (1.14, .16), (1.16, .30), (0, .30)], 36, STONE), 6.1), at(lathe('lamp_room', [(0, 0), (.60, 0), (.60, .98), (0, .98)], 12, LIT).set(glow=1.), 6.4), at(lathe('dome', [(0, 0), (.84, 0), (.84, .10), (.62, .38), (.26, .62), (.09, .72), (.09, .96), (0, 1.0)], 30, ROOF), 7.36)]
    for i in range(14):
        a = math.tau * i / 14
        out.append(at(tube(f'rail_{i}', [(math.cos(a) * 1.08, 0, math.sin(a) * 1.08), (math.cos(a) * 1.08, .44, math.sin(a) * 1.08)], .026, 6, 1, tone=WOOD), 6.4))
        if i % 2: out.append(at(tube(f'bar_{i}', [(math.cos(a) * .61, 0, math.sin(a) * .61), (math.cos(a) * .61, .98, math.sin(a) * .61)], .034, 6, 1, tone=ROOF), 6.4))
    out.append(at(tube('rail', [(math.cos(math.tau * i / 28) * 1.08, .44, math.sin(math.tau * i / 28) * 1.08) for i in range(29)], .034, 6, 1, tone=WOOD), 6.4))
    for h, a in ((1.6, .35), (3.5, -.2), (4.9, .5)): out.append(at(box(f'window_{h}', .26, .46, .14, (0, 0, 0), .05, LIT).set(glow=.9).turn(0, math.degrees(a), 0).move(math.sin(a) * r0(h / 6.1) * .97, h, math.cos(a) * r0(h / 6.1) * .97), 0))
    # the keeper's house, its door, its chimney
    hx, hz, hy = -1.75, -.15, .95
    out += [box('house', 2.5, 1.35, 1.7, (hx, hy + .67, hz), .07, WALL), box('door', .48, .86, .10, (hx + .55, hy + .43, hz + .86), .03, RED), box('step', .8, .16, .5, (hx + .55, hy - .02, hz + 1.08), .05, STONE), box('chimney', .36, .9, .36, (hx - .75, hy + 2.05, hz - .1), .05, STONE)]
    roof = plate('roof', [(-1.15, 0), (1.15, 0), (0, 1.02)], 2.86, .05, ROOF).turn(0, 90, 0).move(hx, hy + 1.30, hz); out.append(roof)
    for x in (-.72, -.02): out += [box(f'pane_{x}', .42, .46, .08, (hx + x, hy + .78, hz + .87), .03, LIT).set(glow=.9), box(f'sill_{x}', .54, .08, .16, (hx + x, hy + .50, hz + .90), .03, WOOD)]
    # a path of steps to a small pier, with a boat
    for i in range(9): out.append(box(f'path_{i}', .62, .15, .44, (hx + .62 - i * .17, .80 - i * .135, 1.35 + i * .30), .04, SAND))
    for i in range(6): out.append(box(f'plank_{i}', 1.05, .09, .30, (-2.7, -.30, 3.9 + i * .34), .03, WOOD))
    for x in (-3.15, -2.25):
        for z in (4.0, 5.5): out.append(tube(f'post_{x}_{z}', [(x, -1.1, z), (x, .22, z)], .085, 8, 1, tone=WOOD))
    out += [loft('boat', [{'y': -.72, 'x': -.9, 'z': 4.9, 'w': .30, 'd': .8, 'p': 1.7}, {'y': -.40, 'x': -.9, 'z': 4.9, 'w': .52, 'd': 1.22, 'p': 1.6}, {'y': -.16, 'x': -.9, 'z': 4.9, 'w': .60, 'd': 1.36, 'p': 1.55}], 26, 3, tone=RED), loft('boat_in', [{'y': -.17, 'x': -.9, 'z': 4.9, 'w': .50, 'd': 1.20, 'p': 1.55}, {'y': -.135, 'x': -.9, 'z': 4.9, 'w': .50, 'd': 1.20, 'p': 1.55}], 26, 1, tone='#4a3023')]
    for n, (x, z, h) in enumerate(((-3.9, .1, 1.5), (-4.5, .9, 1.1), (3.0, -.2, 1.35), (3.9, .4, 1.0), (4.6, -.1, .8))):
        g = .35 if abs(x) < 4.2 else .10
        out.append(tube(f'trunk_{n}', [(x, g - .4, z), (x + .05, g + .5 * h, z)], .07, 7, 1, tone=WOOD))
        for k in range(3): out.append(lathe(f'pine_{n}_{k}', [(0, 0), (.50 * h * (1 - .25 * k), 0), (.20 * h * (1 - .25 * k), .34 * h), (0, .52 * h)], 9, PINE).move(x + .05, g + h * (.30 + .32 * k), z).set(crease=20))
    return out


def sky(w, h, horizon):
    """Dusk in the palette of the game, with its beam and the sea under it."""
    im, top, low = Image.new('RGB', (w, h)), (38, 62, 78), (236, 168, 104)
    px = ImageDraw.Draw(im)
    for y in range(h):
        t = min(1, y / horizon) ** 1.5
        px.line([(0, y), (w, y)], tuple(round(a + (b - a) * t) for a, b in zip(top, low)) if y < horizon else tuple(round(a + (b - a) * min(1, (y - horizon) / (h - horizon))) for a, b in zip((104, 128, 124), (26, 62, 72))))
    n = Noise(5)
    for k in range(5):                                                              # long flat clouds, lit from below
        y = horizon * (.20 + .15 * k)
        for x in range(0, w, 3):
            d = n((x / w * 3.1 + k * 7.3, k * 3.7, 0)) * 34 - 9
            if d > 0: px.rectangle([x, y - d, x + 3, y + d * .28], fill=tuple(round(a + (b - a) * (k / 5)) for a, b in zip((92, 96, 112), (248, 196, 132))))
    for k in range(260):                                                            # strokes of light on the water
        y = horizon + 4 + (k / 260) ** 1.7 * (h - horizon); x = (k * 997) % w; l = 12 + 70 * (y - horizon) / (h - horizon)
        px.line([(x, y), (x + l, y)], (232, 178, 120) if k % 3 else (74, 120, 124), 1 + round(3 * (y - horizon) / (h - horizon)))
    return im


def sheet(out, w=1680, h=900):
    """One picture of the place, as a painter would have given it. Whatever is magenta is where the sky and the sea go."""
    yaw, pitch, sea, half = 18, 9, -.80, 11.6
    things = parts()
    shade(things, light=(-.6, .6, .5), dark=(.46, .42, .58), reach=.9, cell=.11, strength=.85)
    water = Part('sea', [(-60, sea, -60), (60, sea, -60), (60, sea, 60), (-60, sea, 60)], [(0, 2, 1), (0, 3, 2)], '#ff00ff').set(unlit=True)
    low = -2.9
    im = look.draw(look.of([*things, water]), yaw, pitch, h, (-half, low, half, low + 2 * half * h / w), back=(255, 0, 255), wide=w).convert('RGB')
    r, g, b = im.split()                                                            # magenta: red and blue far above green
    mask = ImageChops.subtract(ImageChops.darker(r, b), g).point(lambda x: 0 if x > 70 else 255).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.6))
    back = sky(w, h, round(h * .66))
    a_, b_ = math.radians(yaw), math.radians(pitch)
    x, y, z = 1.1, 8.1, -.6
    k = h / (2 * half * h / w)
    lx, ly = w / 2 + (x * math.cos(a_) - z * math.sin(a_)) * k, h - (y * math.cos(b_) - math.sin(b_) * (x * math.sin(a_) + z * math.cos(a_)) - low) * k
    beam = Image.new('L', back.size)
    d = ImageDraw.Draw(beam)
    d.polygon([(lx, ly - 9), (-20, ly - 150), (-20, ly + 30), (lx, ly + 9)], fill=120); d.polygon([(lx, ly - 9), (w + 20, ly + 10), (w + 20, ly + 120), (lx, ly + 9)], fill=70)
    span = Image.new('L', (w, 1)); span.putdata([max(0, round(255 * (1 - abs(x_ - lx) / (lx if x_ < lx else w - lx)) ** .8)) for x_ in range(w)])
    beam = ImageChops.multiply(beam.filter(ImageFilter.GaussianBlur(7)), span.resize((w, h)))
    back = Image.composite(Image.new('RGB', back.size, (255, 226, 160)), back, beam)
    back.paste(im, (0, 0), mask)
    halo = Image.new('L', back.size); ImageDraw.Draw(halo).ellipse([lx - 46, ly - 46, lx + 46, ly + 46], fill=150)
    back = Image.composite(Image.new('RGB', back.size, (255, 232, 170)), back, halo.filter(ImageFilter.GaussianBlur(26)))
    back.save(out)
    return out
