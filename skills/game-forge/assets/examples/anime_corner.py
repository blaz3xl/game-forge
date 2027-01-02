"""
The pieces of a corner of the open air in anime: three houses with their tiles, a round tree of two tones, a bush, stones, flowers with grass, a fence, a letter box. They work as they are: COPY IT, and change what is at the top, read on YOUR sheet of the place.

    $F example corner ID         puts it in forge/things/ID/build.py
    $F build ID                  writes forge/things/ID/out/house.glb, tree.glb ... in a few seconds
    $F join forge/things/ID/out/house.glb        before it goes into the game; then assets/three/put.js puts them, all of a kind in one draw

Metres, the ground at 0, the front towards +z.
"""
import math
import random
import sys
from pathlib import Path

from forge import cel, glb
from forge.shape import Part, box, loft, plate, tube

# ---------------------------------------------------------------- WHAT CHANGES FROM ONE GAME TO ANOTHER
FOOT, WOOD, GLASS, POT, BRICK, RAIL = '#b8b0b0', '#8a5a3b', '#4fb4ea', '#c9763f', '#b06a52', '#9a5f33'      # colours of the sheet, where no shade falls
LEAF, LEAF_DARK, BARK, STONE = '#93d455', '#3f9b52', '#8a5a3b', '#b9afb0'      # two greens, far enough apart to be read from afar
BOX, PETALS, EYE, DARK = '#e23c46', ('#ffffff', '#ffe25a'), '#ffb52e', '#2b3a67'
# The houses: one row, one house, and no two alike. wide, deep, high: THE SAME footprint and door as the one it replaces; roof: its height; eaves: how far it stands out. gable False: four slopes that meet in a point; True: two, the ridge along
# the front, and a wall at each end. rows, tile: rows of tiles on each side, and how wide one is: large ones read better from afar. door: (wide, high), in the middle; windows: where they are, from it. chimney: (x, z) or None; dormer: a small
# window in the roof. wall, wood (door and shutters), tiles, under (what is seen between them): its own colours. What a row does not say is as in PLAIN.
PLAIN = dict(wide=4.0, deep=3.4, high=2.6, roof=2.0, eaves=.62, gable=False, rows=5, tile=.46, door=(1.0, 1.88), windows=(-1.28, 1.28), chimney=None, dormer=False, wall='#fff3df', wood='#9a5f33', tiles='#e0604a', under='#b8432f')
HOUSES = {
    'house': dict(),
    'house_b': dict(wide=4.6, gable=True, roof=1.9, chimney=(1.2, -.5), wall='#f6e3c0', wood='#3f7f7a', tiles='#4f86b8', under='#356490'),
    'house_c': dict(wide=3.6, deep=3.6, high=2.8, gable=True, roof=2.3, windows=(-1.18, 1.18), dormer=True, chimney=(-1.0, -.6), wall='#fbe9e2', wood='#7a4a33', tiles='#8f9f57', under='#66763a'),
}
CROWN = [(0, 3.05, 0, .92, 1), (-.85, 2.55, .1, .68, 0), (.86, 2.62, -.1, .70, 0), (-.45, 3.25, .35, .62, 1), (.52, 3.28, .25, .64, 1), (.05, 2.55, .55, .66, 0), (.1, 2.6, -.6, .68, 0), (.05, 3.7, -.05, .55, 1)]      # the crown of the tree: (x, y, z, radius, 1 the light green, 0 the dark one): light above, dark below
BUSH = [(0, .30, 0, .45, 0), (-.42, .20, .10, .30, 1), (.42, .22, .05, .32, 1), (.08, .42, .22, .28, 1)]
LINE = .024                                                      # the dark line, metres: about a dot and a half on the screen from where it is played
# ---------------------------------------------------------------- FROM HERE ON, HOW EACH ONE IS MADE

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / 'out'
OUT.mkdir(parents=True, exist_ok=True)
r = random.Random(4)
lerp = lambda a, b, t: tuple(p + (q - p) * t for p, q in zip(a, b))


def save(name, parts, line=LINE, bare=()):
    """bare: pieces too small for a line of their own, by the beginning of their names."""
    drawn = [p for p in parts if not p.name.startswith(tuple(bare) or '\0')]
    parts = parts + (cel.lines(drawn, wide=line, face=line) if line else [])
    print(f"{name}: {glb.write(str(OUT / f'{name}.glb'), parts)} faces")


def ball(name, c, s, tone, flat=.8, sides=10, n=6):
    return loft(name, [dict(x=c[0], z=c[2], y=c[1] - s * flat * math.cos(a), w=s * math.sin(a), d=s * math.sin(a)) for a in (math.pi * i / n for i in range(n + 1))], sides, 1, True, tone).set(crease=70)


# --- a house: walls, a foot of stone, posts, an arched door, windows with shutters and flowers; then its roof
def house(name, h):
    w, d, HIGH, (DOOR_WIDE, DOOR_HIGH), GABLE, WALL, DOOR = h['wide'] / 2, h['deep'] / 2, h['high'], h['door'], h['gable'], h['wall'], h['wood']
    out = [box('walls', w * 2, HIGH, d * 2, (0, HIGH / 2, 0), .02, WALL), box('foot', w * 2 + .12, .42, d * 2 + .12, (0, .21, 0), .04, FOOT), box('beam', w * 2 + .14, .14, d * 2 + .14, (0, HIGH - .05, 0), .02, WOOD)]
    out += [box(f'post_{a}{b}', .16, HIGH, .16, (a * (w - .03), HIGH / 2, b * (d - .03)), .02, WOOD) for a in (-1, 1) for b in (-1, 1)]
    q, up = DOOR_WIDE / 2, DOOR_HIGH - DOOR_WIDE / 2
    arch = [(-q, 0), (q, 0), (q, up)] + [(q * math.cos(a), up + q * math.sin(a)) for a in (math.pi * i / 8 for i in range(1, 8))] + [(-q, up)]
    out += [plate('frame', arch, .10, 0, WOOD).move(0, .16, d + .03), plate('door', [(a * .84, b * .93) for a, b in arch], .10, 0, DOOR).move(0, .18, d + .07), box('step', DOOR_WIDE + .3, .17, .5, (0, .085, d + .28), .03, FOOT), ball('knob', (q * .48, .98, d + .16), .05, DARK, 1, 7, 4)]
    out += [box(f'plank{a}', .025, up + .1, .02, (a * q, up / 2 + .24, d + .125), 0, WOOD) for a in (-.28, .28)]
    for i, x in enumerate(h['windows']):
        out += [box(f'window{i}', .72, .82, .08, (x, 1.48, d + .02), .01, WOOD), box(f'glass{i}', .56, .66, .06, (x, 1.48, d + .05), 0, GLASS), box(f'bar_v{i}', .05, .68, .04, (x, 1.48, d + .09), 0, WOOD), box(f'bar_h{i}', .58, .05, .04, (x, 1.48, d + .09), 0, WOOD), box(f'pot{i}', .86, .18, .24, (x, .94, d + .12), .03, POT)]
        out += [box(f'shutter{i}{s}', .27, .82, .07, (x + s * .50, 1.48, d + .04), .015, DOOR) for s in (-1, 1)]
        out += [ball(f'bloom{i}{j}', (x - .32 + j * .16, 1.10 + .02 * (j % 2), d + .15), .085, (BOX, PETALS[1])[j % 2], .9, 6, 3) for j in range(5)] + [ball(f'green{i}{j}', (x - .24 + j * .16, 1.04, d + .15), .09, LEAF_DARK, .7, 6, 2) for j in range(4)]
    # its roof: four slopes, or two with a wall at each end; on them rows of round tiles, each row over the one below
    ew, ed, low = w + h['eaves'], d + h['eaves'], HIGH - .08; high = low + h['roof']; corner = [(ew, low, ed), (-ew, low, ed), (-ew, low, -ed), (ew, low, -ed)]; top = lambda c: (c[0] if GABLE else 0, high, 0)
    for k in (0, 2) if GABLE else range(4):
        a, b = corner[k], corner[(k + 1) % 4]; ta, tb = top(a), top(b)
        u, v = [tuple(p - o for p, o in zip(c, a)) for c in (b, ta)]
        n = (v[1] * u[2] - v[2] * u[1], v[2] * u[0] - v[0] * u[2], v[0] * u[1] - v[1] * u[0]); m = math.copysign(math.hypot(*n), n[1]); n = tuple(c / m for c in n)
        lift = lambda p, s: tuple(c + e * s for c, e in zip(p, n))
        under, f = ([a, b, tb, ta], [(0, 1, 2), (0, 2, 3)]) if GABLE else ([a, b, ta], [(0, 1, 2)])
        out.append(Part(f'roof{k}', under, f + [t[::-1] for t in f], h['under']).set(crease=20))            # seen from both sides: with one alone the sun comes through and draws stripes on the wall
        for j in range(h['rows']):
            here, next_ = [(lerp(a, ta, t), lerp(b, tb, t)) for t in (j / h['rows'], min(.99, (j + 1.18) / h['rows']))]
            long = math.dist(*here); many = max(1, round(long / h['tile']))
            for i in range(many): out.append(seen(tube(f'tile{k}_{j}_{i}', [lift(lerp(*next_, (i + .5) / many), .02), lift(lerp(*here, (i + .5) / many), .09)], long / many / 2 * .88, sides=6, steps=1, flat=.42, out=n, tone=h['tiles']), n))
        if not GABLE: out.append(tube(f'ridge{k}', [(a[0], a[1] + .08, a[2]), (0, high + .06, 0)], .11, sides=6, steps=1, tone=h['tiles']))
    if GABLE:
        out.append(tube('ridge', [(-ew - .05, high + .05, 0), (ew + .05, high + .05, 0)], .13, sides=8, steps=1, tone=h['tiles']))
        at = low + h['roof'] * (1 - d / ed) - .03; five = [(low, d), (at, d), (high - .04, 0), (at, -d), (low, -d)]            # the wall goes up to the tiles on all four sides
        out.append(Part('gable', [(x, y, z) for x in (w, -w) for y, z in five], [(0, 2, 1), (0, 3, 2), (0, 4, 3), (5, 6, 7), (5, 7, 8), (5, 8, 9), (0, 1, 6), (0, 6, 5), (4, 8, 3), (4, 9, 8)], WALL).set(crease=20))
    else: out.append(ball('finial', (0, high + .17, 0), .17, h['under'], 1.1, 8))
    slope = lambda z: low + h['roof'] * (1 - abs(z) / ed)                                           # the height of the roof at z, in the middle of its front
    if h['chimney']:
        x, z = h['chimney']; over = high + .45; foot = slope(z) - .5; out += [box('chimney', .46, over - foot, .46, (x, (over + foot) / 2, z), .02, BRICK), box('chimney_top', .58, .14, .58, (x, over, z), .02, FOOT)]
        print(f'  {name}: its smoke comes out at [{x}, {over + .1:.2f}, {z}], measured from the middle of the house')
    if h['dormer']:
        z = ed * .46; y = slope(z); deep = z - ed * (1 - (y + 1.02 - low) / h['roof']) + .1; peak = [(-.46, 0), (.46, 0), (.46, .52), (0, 1.0), (-.46, .52)]
        out += [plate('dormer', peak, deep, 0, WALL).move(0, y - .1, z - deep / 2), box('dormer_window', .44, .46, .06, (0, y + .25, z + .02), 0, WOOD), box('dormer_glass', .34, .36, .06, (0, y + .25, z + .035), 0, GLASS)]
        out += [plate(f'dormer_roof{s}', [(0, 1.10), (0, .98), (s * .62, .34), (s * .62, .46)][::s], deep + .22, 0, h['under']).move(0, y - .1, z - deep / 2 + .06) for s in (1, -1)]
    save(name, out, LINE * .9, bare=('green', 'bloom', 'plank', 'bar_', 'dormer_glass', 'roof'))


def seen(part, n):
    """Without the faces that lie on the roof: nobody sees them, and every tile has some."""
    def up(t): a, b, c = (part.v[i] for i in t); u, v = [[q - p for p, q in zip(a, x)] for x in (b, c)]; m = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]); return sum(x * y for x, y in zip(m, n)) > -.3 * math.hypot(*m)
    keep = [i for i, t in enumerate(part.f) if up(t)]; part.tones = [part.tones[i] for i in keep]; part.f = [part.f[i] for i in keep]; return part


for name, own in HOUSES.items(): house(name, {**PLAIN, **own})

# --- what grows: round heaps of two tones, light above and dark below
tree = [tube('trunk', [(0, 0, 0), (.06, .7, 0), (-.04, 1.4, .02), (.03, 2.0, 0)], [.27, .18, .16, .13], sides=8, steps=2, tone=BARK), tube('limb', [(-.02, 1.35, 0), (-.5, 1.9, .05), (-.75, 2.3, .1)], [.11, .08, .05], sides=6, steps=1, tone=BARK), tube('limb2', [(0, 1.6, 0), (.45, 2.05, -.05), (.72, 2.35, -.1)], [.1, .07, .05], sides=6, steps=1, tone=BARK)]
save('tree', tree + [ball(f'crown{i}', (x, y, z), s, (LEAF_DARK, LEAF)[t], .8, 9, 5) for i, (x, y, z, s, t) in enumerate(CROWN)], LINE * 1.2)
save('bush', [ball(f'heap{i}', (x, y, z), s, (LEAF_DARK, LEAF)[t], .8, 8, 4) for i, (x, y, z, s, t) in enumerate(BUSH)])
# flowers and blades in one clump: no line, they are too small
clump = []
for i in range(7):
    x, z = r.uniform(-.5, .5), r.uniform(-.4, .4)
    clump += [ball(f'petal{i}', (x, .13, z), .075, PETALS[i % 3 == 0], .35, 5, 2), ball(f'eye{i}', (x, .155, z), .027, EYE, .7, 3, 2)]
for i in range(6):
    x, z = r.uniform(-.6, .6), r.uniform(-.5, .5)
    clump += [tube(f'blade{i}{s}', [(x, 0, z), (x + s * .09, .16 - abs(s) * .04, z)], [.028, 0], sides=3, steps=1, flat=.35, tip=True, tone=LEAF_DARK) for s in (-1, 0, 1)]
save('flowers', clump, 0)

# --- what stands about
save('stones', [loft('stone', [dict(y=0, w=.45, d=.36, p=2.6), dict(y=.24, w=.40, d=.33, p=2.8, x=.03), dict(y=.44, w=.18, d=.15, x=.07)], 7, 1, True, STONE).set(crease=20), loft('pebble', [dict(y=0, w=.2, d=.18, x=.5, z=.15), dict(y=.17, w=.12, d=.1, x=.5, z=.15)], 6, 1, True, STONE).set(crease=20)], LINE * .8)
pale = lambda x, h: plate(f'pale{x}', [(-.07, 0), (.07, 0), (.07, h - .08), (0, h), (-.07, h - .08)], .04, 0, WOOD).move(x, 0, .05)
save('fence', [pale(-.8 + i * .32, .82 + .03 * (i % 2)) for i in range(6)] + [box(f'rail{y}', 1.92, .09, .05, (0, y, 0), .01, RAIL) for y in (.26, .60)], LINE * .7)      # 1.92 m: set side by side
save('letterbox', [box('post', .13, .95, .13, (0, .47, 0), .02, WOOD), box('body', .36, .26, .56, (0, 1.07, 0), .02, BOX), tube('lid', [(0, 1.2, -.28), (0, 1.2, .28)], .18, sides=12, steps=1, out=(0, 1, 0), tone=BOX), box('flag_pole', .03, .36, .05, (.21, 1.28, -.08), 0, BOX), box('flag', .035, .13, .18, (.215, 1.42, -.02), 0, BOX), box('slot', .2, .035, .02, (0, 1.14, .285), 0, DARK)], LINE * .7)
