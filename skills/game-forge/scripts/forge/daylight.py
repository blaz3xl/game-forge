"""
What the light of the game does to a tone, and the tone that must be painted so that in the game it is seen as on the sheet.

A tone read from a sheet is not the colour of the thing: it is colour times the painter's light, as the eye sees it. Painted as it is, the game lights it a second time and then bends it
(tone mapping), and everything comes out darker, browner and flatter than the sheet. So the light of the game is written down once, in "light" of forge/style.json:

    {"suns": [["#fff0dc", 3, [-4, 5, 6]], ["#9fb4e0", 2, [5, 4, -5]]],      colour, strength, where it comes from (x to the right of the picture, y up, z towards who looks)
     "sky": "#c6d0e6", "ground": "#5c5048", "much": 1.1,                    the light without any sun, from above and from below
     "room": "#3e4347",                                                     what shines mirrors this (the mean of the environment map); leave it out if there is none
     "mapping": "aces", "exposure": 1.1}                                    aces (that of three.js), reinhard or none

Tried beside renders of a ball in that light: dull and shine within 4 of 255, metal only roughly (within 30), for the eye goes to its highlights.

Strengths are those of three.js (DirectionalLight, HemisphereLight); any engine whose lights are counted so will do. Only plain Python. No cast shadows.

surface: 'dull' (cloth, wood, stone), 'shine' (leather, oilcloth, skin: a veil of light lies over its colour) or 'metal' (it has no colour but that of what it mirrors: without "room" it is black
wherever no sun strikes it, and then it is better painted as half a metal).
"""
import json
import math
from pathlib import Path

FIRST = {'suns': [['#ffffff', 2.5, [-3, 5, 6]]], 'sky': '#c8d0e0', 'ground': '#5a5048', 'much': 1.2, 'mapping': 'aces', 'exposure': 1.}      # a common scene, when the game has not said
MOST = .9                              # nothing that is painted throws back more than this


def line(c): return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))]
def tone(v): return '#' + ''.join(f'{round(255 * (x * 12.92 if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055)):02x}' for x in (min(1., max(0., x)) for x in v))


def mapped(v, light):
    """From light to screen, still without the curve of the screen."""
    v = [x * light.get('exposure', 1.) for x in v]; how = light.get('mapping', 'aces')
    if how == 'none': return [min(1., x) for x in v]
    if how == 'reinhard': return [x / (1 + x) for x in v]
    if how != 'aces': raise SystemExit(f'"mapping" is aces, reinhard or none, not {how!r}')
    v = [x / .6 for x in v]; a = [sum(m * x for m, x in zip(r, v)) for r in ((.59719, .35458, .04823), (.07600, .90834, .01566), (.02840, .13383, .83777))]
    a = [(x * (x + .0245786) - .000090537) / (x * (.983729 * x + .4329510) + .238081) for x in a]
    return [min(1., max(0., sum(m * x for m, x in zip(r, a)))) for r in ((1.60475, -.53108, -.07367), (-.10208, 1.10813, -.00605), (-.00327, -.07276, 1.07602))]


def falls(light, n):
    """What falls on a surface that looks towards n, as a share of what a white one throws back."""
    up = .5 + .5 * n[1]; got = [(a * up + b * (1 - up)) * light.get('much', 1.) for a, b in zip(line(light['sky']), line(light['ground']))]
    for c, much, at in light.get('suns', []):
        l = math.sqrt(sum(x * x for x in at)); d = max(0., sum(a * b for a, b in zip(at, n)) / l) * much; got = [g + d * x for g, x in zip(got, line(c))]
    return [x / math.pi for x in got]


def _ball(rings=7):
    """The directions that a round thing shows to who looks at it, each with the room it takes."""
    return [((r * math.cos(a), r * math.sin(a), math.sqrt(1 - r * r)), r) for r in ((i + .5) / rings for i in range(rings)) for a in (k * math.tau / 16 for k in range(16))]


def _veil(light):
    """What a round thing throws back as a mirror, on the mean of all that is seen of it: the suns spread over it, and the room."""
    got = line(light['room']) if light.get('room') else [0.] * 3
    for c, much, _ in light.get('suns', []): got = [g + much * x / (4 * math.pi) for g, x in zip(got, line(c))]
    return got


SURFACE = {'leather': 'shine', 'oilcloth': 'shine', 'skin': 'shine', 'iron': 'metal', 'brass': 'metal', 'metal': 'metal'}      # every other matter is dull
SHINE = .05                            # the share that leather, skin and varnish mirror


def _seen(v, light, surface, open_):
    veil, all_, much = _veil(light), [0.] * 3, 0.
    if surface not in ('dull', 'shine', 'metal'): raise SystemExit(f'a surface is dull, shine or metal, not {surface!r}')
    if surface == 'metal': return mapped([x * y for x, y in zip(v, veil)], light)
    for n, w in _ball(): got = mapped([x * y * open_ + (SHINE * z if surface == 'shine' else 0.) for x, y, z in zip(v, falls(light, n), veil)], light); all_ = [a + w * g for a, g in zip(all_, got)]; much += w
    return [a / much for a in all_]


def seen(c, light, surface='dull', open_=1.):
    """How a tone looks in the game: the mean of a round thing seen from the front. open_: how much of the light reaches it (1: no hollows)."""
    return tone(_seen(line(c), light, surface, open_))


def paint(c, light, surface='dull', open_=1.):
    """(the tone to paint, whether it can be reached) so that it is seen as c."""
    want = line(c); v = list(want)
    for _ in range(60): v = [min(MOST, max(.25 * w, x * ((w + .0002) / (g + .0002)) ** .8)) for x, w, g in zip(v, want, _seen(v, light, surface, open_))]
    return tone(v), all(abs(g - w) < .004 + .1 * w for g, w in zip(_seen(v, light, surface, open_), want))


def factor(c, light, surface='dull', open_=1.):
    """By how much the light that a tone throws back has to grow: 1 is none."""
    return sum(line(paint(c, light, surface, open_)[0])) / max(1e-4, sum(line(c)))


def read(path=None):
    """The light of a file: one of its own, or "light" of a style.json. Without one, a common scene."""
    if not path: return dict(FIRST), False
    d = json.loads(Path(path).read_text(encoding='utf8')); d = d.get('light', d if 'sky' in d else None)
    if not isinstance(d, dict) or 'sky' not in d or 'ground' not in d: raise SystemExit(f'{path} says nothing of "light": ' + __doc__.split('forge/style.json:')[1].split('Tried')[0])
    return {**FIRST, 'suns': [], **d}, True
