"""
The frames of `sprites` DRAWN by the painter instead of photographed off the model. The model only says the pose: the drawing comes from the accepted sheet.

    forge.py draw art/2d/hana [--thing ID] [--keys Jog=0,1,2] [--real] [--like PICTURE] [--again Jog:3 [--say "..."]]

Takes the folder that `sprites` wrote. A few frames of each movement are picked (a run whole, standing 2, a jump about 8), laid ten to a guide sheet, ordered, and painted: the first sheet alone, the others at once with the first attached, so that all show one drawing.
Each drawing is cut out, laid on the real frame it was drawn over (same size, feet on the same line, no trembling sideways) and written with the same names and the same json; a frame that has no drawing of its own shows the nearest one. The photographed frames are kept in DIR/plain.
Pillow and numpy.
"""
import json
import math
import re
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from . import layers
from .sprites import MIRROR

W, H, COLS = 1672, 941, 5                  # the guide sheet: ten places, two rows of five
TALL = 440                                 # how high a cell of the frames is on the guide, and so what is painted


# --- which frames are drawn, and for how long each is held ------------------------------------------------------------------------

def keys(name, frames, loop, speed, seconds):
    """The frames of a clip that get a drawing of their own: few, as animators draw them."""
    n, low = frames, name.lower()
    if n <= 1: return [0]
    if loop and speed: count = min(n, 10); return [round(k * n / count) for k in range(count)]
    if re.search('idle|stand|breath|rest', low): return [0, n // 2]
    if re.search('air|fall', low): return sorted({n // 4, n * 3 // 4})
    count = min(n, 3 if seconds <= 1 else 8 if loop else min(8, round(seconds * 5)))
    return [int((k + .5) * n / count) for k in range(count)]


def holds(frames, drawn, loop):
    """For each frame, which drawing is shown: the nearest in time (round the end, in a loop)."""
    far = lambda i, k: min(abs(i - k), frames - abs(i - k)) if loop else abs(i - k)
    return [min(drawn, key=lambda k: (far(i, k), k)) for i in range(frames)]


def _doing(name, loop, speed):
    low = name.lower()
    if re.search('idle|stand|breath|rest', low): return 'standing at rest, breathing: almost the same drawing each time, only the chest and the shoulders a little higher or lower', False
    if re.search('jog|run|sprint', low): return 'the consecutive instants of one run', True
    if re.search('walk', low): return 'the consecutive instants of one walk', True
    if re.search('land', low): return 'landing, the knees giving and rising again', False
    if re.search('air|fall', low): return 'high in the air', False
    if re.search('jump', low): return 'gathering and springing off', False
    return f'the movement "{name.replace("_", " ")}", instant after instant', loop


# --- the guide sheets -------------------------------------------------------------------------------------------------------------

def frames_of(data, folder):
    """The frames of a folder of sprites, by name, as pictures."""
    out, sheets = {}, {}
    for t in data['textures']:
        im = sheets.setdefault(t['image'], Image.open(folder / t['image']).convert('RGBA'))
        for f in t['frames']:
            r = f['frame']; out[f['filename']] = im.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h']))
    return out


def ground_for(pictures):
    """Green, unless the character wears it."""
    share = {'green': 0, 'magenta': 0}
    for im in pictures:
        a = np.asarray(im, int); r, g, b = (a[..., i][a[..., 3] > 127] for i in range(3))
        share['green'] += int((g - np.maximum(r, b) > 45).sum()); share['magenta'] += int((np.minimum(r, b) - g > 60).sum())
    return 'magenta' if share['green'] > share['magenta'] else 'green'


def scale_for(pictures, feet, cell):
    """How much larger than the frames the guide is drawn: a cell TALL dots high, and no figure wider than its place."""
    half = tall = 1
    for im in pictures:
        box = im.getchannel('A').getbbox()
        if box: half, tall = max(half, feet[0] - box[0], box[2] - feet[0]), max(tall, box[3] - box[1])
    return min(TALL / cell[1], (W // COLS) * .49 / half, (H // 2 - 16) / tall)


def places(n):
    """Where the feet point of each place of a sheet of n goes: (x, top of its cell). One row if they are five or fewer."""
    if n > COLS * 2: raise ValueError('ten to a sheet')
    cols = n if n <= COLS else math.ceil(n / 2); rows = 1 if n <= COLS else 2
    return [(int((j % cols + .5) * W / max(cols, COLS if n > 2 else 2)), j // cols * (H // 2) + (12 if rows == 2 else H // 4)) for j in range(n)]


def guide(pictures, feet, s, key):
    """The sheet of the movement, and each figure on it by itself: (RGBA of the whole sheet's size, where its feet point is)."""
    sheet = Image.new('RGB', (W, H), layers.KEYS[key]); alone = []
    for (cx, top), im in zip(places(len(pictures)), pictures):
        f = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        x, y = round(cx - feet[0] * s), top; one = Image.new('RGBA', (W, H)); one.paste(f, (x, y))
        sheet.paste(f, (x, y), f); alone.append((np.asarray(one), (cx, round(y + feet[1] * s))))
    return sheet, alone


# --- the order --------------------------------------------------------------------------------------------------------------------

def _numbers(a, b): return f'{a}' if a == b else f'{a} and {b}' if b == a + 1 else f'{a} to {b}'


WAY = {'right': 'turned to the right', 'left': 'turned to the left', 'down': 'facing who looks', 'up': 'seen from behind'}


def order(figures, thing, style, key, refs, say=''):
    """
    figures: [(clip, way, frame, loop, speed)] in the order of the places. refs: what each attached picture after the first is.
    """
    n = len(figures); draw = thing.get('draw') or {}; name = thing.get('name') or 'the character'
    one = n == 1; way = WAY.get(figures[0][1], f'seen {figures[0][1]}')
    runs, at = [], 0
    while at < n:
        end = at
        while end + 1 < n and figures[end + 1][0] == figures[at][0]: end += 1
        clip, _, _, loop, speed = figures[at]; words, cycle = _doing(clip, loop, speed)
        runs.append(f'{_numbers(at + 1, end + 1)}: {words}' + ('; the last leads back into the first' if cycle and end - at >= 7 else '')); at = end + 1
    laid = 'one figure' if one else f'{n} figures in {"one row" if n <= COLS else "two rows"}, all {way}'
    ordinal = ['second', 'third', 'fourth', 'fifth']
    who = ' '.join(f'THE {ordinal[i].upper()} ATTACHED PICTURE is {what}.' for i, what in enumerate(refs))
    text = [f'Use your image generation tool. Paint ONE wide picture, 16:9: {"one drawing" if one else f"{n} drawings"} of {name}, as {"an animation frame" if one else "a sheet of animation frames"}.',
            f'THE FIRST ATTACHED PICTURE IS THE MOVEMENT. It holds {laid}' + (f', {way}' if one else '') + f' ({"; ".join(runs)}), taken from a real recorded movement. '
            f'Paint your {"drawing exactly in that place" if one else f"{n} drawings exactly in those {n} places"}: same size, same height of the head, the same legs, feet, arms and hands, and the feet touching the same spots. '
            + ('' if one else 'Do not change the order, do not add or leave out a figure, do not make any larger or smaller. ') +
            'That first picture is only a rough mannequin for the POSE: take nothing else from it, neither its hair, nor its face, nor its stiff clothes.' + (f' {draw["mend"]}' if draw.get('mend') else ''),
            who + f' The drawing comes from there: every drawing shows that same {name}, drawn as a key animator of this style draws, not traced off the mannequin.',
            # what is said for the drawing is said instead: a side view has its own side for a bag or a sword, which left_right would contradict
            f'{name.upper()}: {draw["who"]}' if draw.get('who') else f'{name.upper()}: {thing.get("brief") or "as on the accepted sheet"}' + (f' {thing["left_right"]}.' if thing.get('left_right') else ''),
            'FROM DRAWING TO DRAWING the face, hair, clothes and proportions stay the same, and what is worn or carried keeps its size and its place, as tracings of one model; only what moves changes: arms against legs, and '
            f'{draw.get("later") or "hair, loose cloth, straps, bags and tails"} follow a little later than the body, rising when it falls and falling when it rises.',
            'LINE AND TONE: ' + '; '.join(str(style[k]).rstrip('.') for k in ('look', 'line', 'materials') if style.get(k)) + '. A drawing by hand, not a 3D render' + ('' if style.get('family') == 'pixel' else ', not pixel art') + '. The face is in the light.',
            f'BACKGROUND: one flat pure {key} #' + ''.join(f'{c:02X}' for c in layers.KEYS[key]) + f' everywhere, also between arms and legs; no ground, no shadow on the ground, no lines between the drawings, no numbers, no text. No {key} on {name}.']
    if say: text.append(f'LAST TIME THIS ONE CAME WRONG: {say}')
    text.append('WHAT IT IS FOR: each place is cut out and played one after another in a game, so the drawings must fit on top of one another. Give only the picture.')
    return '\n'.join(text)


# --- cutting and laying on the real frame -----------------------------------------------------------------------------------------

def _fit(painted):
    """The painted sheet at the width of the guide, never stretched."""
    h = round(painted.height * W / painted.width); full = painted.convert('RGB').resize((W, h), Image.LANCZOS)
    if h == H: return full
    out = Image.new('RGB', (W, H), full.getpixel((1, 1))); out.paste(full, (0, (H - h) // 2)); return out


def _labels(on):
    """The dots that touch, numbered from 1 (eight ways), and how many they are. Runs of each row joined to those of the row above."""
    lab = np.zeros(on.shape, np.int32); parent = [0]
    def root(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    above = []
    for y in range(on.shape[0]):
        edges = np.flatnonzero(np.diff(np.concatenate(([0], on[y].view(np.int8), [0])))); row = []
        for a, b in zip(edges[::2], edges[1::2]):
            mine = 0
            for a2, b2, i in above:
                if a2 <= b and b2 >= a:
                    i = root(i)
                    if not mine: mine = i
                    elif i != mine: parent[i] = mine
            if not mine: mine = len(parent); parent.append(mine)
            lab[y, a:b] = mine; row.append((a, b, mine))
        above = row
    roots = np.array([root(i) for i in range(len(parent))]); used, number = np.unique(roots, return_inverse=True)
    return number[lab], len(used) - 1


def _grow(mine, allowed, steps):
    """Each marked figure number spreads into the allowed dots next to it, one dot a step."""
    for _ in range(steps):
        empty = allowed & (mine < 0)
        if not empty.any(): break
        p = np.pad(mine, 1, constant_values=-1)
        for near in (p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]):
            take = empty & (mine < 0) & (near >= 0); mine[take] = near[take]
    return mine


def clean(cut, key):
    """The character wears none of the ground's colour (that is how the ground was chosen): what is left of it in narrow pockets and on the line goes."""
    a = np.array(cut).astype(int); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    much = g - np.maximum(r, b) if key == 'green' else np.minimum(r, b) - g
    a[..., 3] = (a[..., 3] * np.clip(1 - (much - 40) / 60, 0, 1)).astype(int); over = np.maximum(much - 8, 0)
    for i in ((1,) if key == 'green' else (0, 2)): a[..., i] -= over
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')


def split(cut, alone):
    """Which dot of the painted sheet belongs to which place. Returns for each place an RGBA of the sheet's size with only its figure."""
    a = np.array(cut); alpha = a[..., 3]; solid = alpha > 127
    ys, xs = np.mgrid[0:H, 0:W]
    centres = []
    for g, _ in alone:
        m = g[..., 3] > 127; centres.append((float(xs[m].mean()), float(ys[m].mean())))
    nearest = np.argmin(np.stack([(xs - x) ** 2 + ((ys - y) * .6) ** 2 for x, y in centres]), 0)
    lab, count = _labels(solid); mine = np.full((H, W), -1)
    inside = np.stack([g[..., 3] > 127 for g, _ in alone])
    sizes = np.bincount(lab.ravel(), minlength=count + 1)
    for i in range(1, count + 1):
        if sizes[i] < 25: continue                                      # a speck
        here = lab == i; over = inside[:, here].sum(1)
        shared = [j for j in range(len(alone)) if over[j] > .2 * inside[j].sum()]
        if len(shared) > 1: mine[here] = nearest[here]                  # two figures that touch: parted halfway
        else: mine[here] = int(over.argmax()) if over.max() > .2 * sizes[i] else int(np.bincount(nearest[here], minlength=len(alone)).argmax())
    mine = _grow(mine, alpha > 8, 6)                                    # the soft rim goes with its figure
    out = []
    for j in range(len(alone)):
        f = a.copy(); f[..., 3] = np.where(mine == j, alpha, 0); out.append(f)
    return out


def _box(alpha, least=2):
    on = alpha > 127; cols, rows = np.flatnonzero(on.sum(0) > least), np.flatnonzero(on.sum(1) > least)
    return (int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1) if len(cols) and len(rows) else None


def _planes(im):
    """What is compared: where there is something, and of which colour."""
    a = np.asarray(im, np.float32) / 255; al = a[..., 3]
    return np.stack([al * .6, *(al * (a[..., i] - .5) for i in range(3))])


def _match(real, painted, z):
    """How well the painted figure, z times as large, lies on the real one, and moved by how much: (score, dx)."""
    p = Image.fromarray(painted, 'RGBA'); p = p.resize((max(1, round(p.width * z)), max(1, round(p.height * z))), Image.LANCZOS)
    a = _planes(real); b = _planes(p)
    hh, ww = a.shape[1] + b.shape[1], a.shape[2] + b.shape[2]
    A = np.fft.rfft2(a, (hh, ww)); B = np.fft.rfft2(b, (hh, ww))
    cc = np.fft.irfft2((A * np.conj(B)).sum(0), (hh, ww))
    dy = (_box(np.asarray(real)[..., 3])[3] - _box(np.asarray(p)[..., 3])[3]) % hh          # the feet on the same line
    row = cc[dy]; x = int(row.argmax()); score = float(row[x]) / math.sqrt(float((a * a).sum() * (b * b).sum()) or 1.)
    return score, (x if x < a.shape[2] else x - ww)


def _window(rgba, pad=0):
    """The figure cut to its box, and where the box began."""
    box = _box(rgba[..., 3]) or (0, 0, 1, 1); x0, y0 = max(0, box[0] - pad), max(0, box[1] - pad)
    return rgba[y0:box[3] + pad, x0:box[2] + pad], (x0, y0)


def lay(figures, alone):
    """
    Lays each painted figure on its real one. One size for the whole sheet (the middle of what each asks for); then each by itself: feet on the
    real line, and sideways where it covers the real frame best. Returns [(RGBA cut to the figure, (left, top) from the feet point)], and the size taken.
    """
    halves = []
    for f, (g, _) in zip(figures, alone):
        real, _at = _window(g, 30); mine, _at2 = _window(f, 2)
        halves.append(tuple(np.asarray(Image.fromarray(x, 'RGBA').resize((max(1, x.shape[1] // 2), max(1, x.shape[0] // 2)), Image.LANCZOS)) for x in (real, mine)))
    sizes = []
    for real, mine in halves:
        best = max(np.arange(.75, 1.36, .05), key=lambda z: _match(Image.fromarray(real, 'RGBA'), mine, z)[0])
        best = max(np.arange(best - .04, best + .041, .02), key=lambda z: _match(Image.fromarray(real, 'RGBA'), mine, z)[0])
        sizes.append(float(best))
    z = float(np.median(sizes))
    out = []
    for f, (g, feet) in zip(figures, alone):
        real, (rx, ry) = _window(g, 30); mine, _ = _window(f, 2)
        _score, dx = _match(Image.fromarray(real, 'RGBA'), mine, z)
        p = Image.fromarray(mine, 'RGBA'); p = p.resize((max(1, round(p.width * z)), max(1, round(p.height * z))), Image.LANCZOS)
        top = _box(real[..., 3])[3] - _box(np.asarray(p)[..., 3])[3]
        out.append((p, (rx + dx - feet[0], ry + top - feet[1])))
    return out, z


def steady(first, other, reach=5):
    """Two drawings of somebody who stands: the second is moved the few dots that make its feet fall on those of the first."""
    (a, (ax, ay)), (b, (bx, by)) = first, other
    low = max(8, (_box(np.asarray(a)[..., 3]) or (0, 0, 1, 50))[3] // 6)                # the feet: the lowest sixth
    wide = max(a.width, b.width) + 4 * reach + abs(ax - bx) * 2
    def foot(im, x, y):
        out = Image.new('RGBA', (wide, low + 2 * reach)); out.paste(im, (x - ax + wide // 4, y - ay - (a.height - low) + reach)); return _planes(out)
    want = foot(a, ax, ay)
    _, dx, dy = min((float(np.abs(want - foot(b, bx + dx, by + dy)).sum()), dx, dy) for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1))
    return b, (bx + dx, by + dy)


# --- the atlas --------------------------------------------------------------------------------------------------------------------

def atlas(folder, data, plain, drawings, ratio):
    """
    drawings: {(clip, way, frame): (picture, (left, top) from the feet point)}; ratio: dots of the drawings for one of the frames.
    Writes one .webp a clip and the .json with the same names. Returns lines.
    """
    ways = sorted({w for _, w, _ in drawings}, key=list(plain['clips'][next(iter(plain['clips']))]['directions']).index)
    half = up = down = 1
    for im, (x, y) in drawings.values():
        box = _box(np.asarray(im)[..., 3], 0) or (0, 0, 1, 1)
        half = max(half, -(x + box[0]), x + box[2]); up = max(up, -(y + box[1])); down = max(down, y + box[3])
    half, up, down = half + 2, up + 2, down + 2; cw, ch = 2 * half, up + down
    textures, animations, clips, lines = [], {}, {}, []
    for c, told in plain['clips'].items():
        n = told['frames']; mine = {w: sorted(k for clip, way, k in drawings if clip == c and way == w) for w in ways}
        most = max(len(v) for v in mine.values()); cols = max(1, min(most, 4096 // cw)); rows = math.ceil(most / cols)
        sheet = Image.new('RGBA', (cols * cw, rows * len(ways) * ch)); cells = []; directions = {}
        for r, way in enumerate(ways):
            spot = {}
            for i, k in enumerate(mine[way]):
                x, y = (i % cols) * cw, (r * rows + i // cols) * ch; im, (dx, dy) = drawings[(c, way, k)]
                sheet.alpha_composite(im.crop((max(0, -half - dx), max(0, -up - dy), im.width, im.height)), (x + max(0, half + dx), y + max(0, up + dy))); spot[k] = (x, y)
            shown = holds(n, mine[way], told['loop']); names = []
            for i, k in enumerate(shown):
                name = f'{c}/{way}/{i:02d}'; names.append(name); foot = {'x': .5, 'y': up / ch}
                cells.append({'filename': name, 'frame': {'x': spot[k][0], 'y': spot[k][1], 'w': cw, 'h': ch}, 'rotated': False, 'trimmed': False, 'sourceSize': {'w': cw, 'h': ch}, 'spriteSourceSize': {'x': 0, 'y': 0, 'w': cw, 'h': ch}, 'anchor': foot, 'pivot': foot})
            animations[f'{c}/{way}'] = names; directions[way] = {'row': r * rows}
        for way in told['directions']:
            if way not in directions: directions[way] = {'flip': MIRROR[way]}
        file = f'{c}.webp'; sheet.save(folder / file, quality=92, alpha_quality=100, method=5)
        textures.append({'image': file, 'size': {'w': sheet.width, 'h': sheet.height}, 'scale': 1, 'frames': cells})
        shown = holds(n, mine[ways[0]], told['loop']); fps = told['fps'] or 1
        clips[c] = {**told, 'image': file, 'columns': cols, 'groundSpeed': round(told['groundSpeed'] * ratio, 1), 'directions': directions,
                    'drawings': [{'frame': k, 'held': round(shown.count(k) / fps, 3)} for k in mine[ways[0]]]}
        lines.append(f'  {folder / file}: {len(mine[ways[0]])} drawings x {len(ways)} directions for {n} frames, {sheet.width} x {sheet.height}, {(folder / file).stat().st_size // 1024} KB')
    meta = {**plain['meta'], 'cell': [cw, ch], 'feet': [half, up], 'pixelsPerMetre': round(plain['meta']['pixelsPerMetre'] * ratio, 2), 'scale': round(1 / ratio, 4),
            'mirrored': [w for w in next(iter(plain['clips'].values()))['directions'] if w not in ways], 'grey': False, 'drawn': True}
    data.write_text(json.dumps({'meta': meta, 'clips': clips, 'animations': animations, 'textures': textures}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    lines.append(f'  {data}: cells {cw} x {ch}, feet at {half},{up}, {meta["pixelsPerMetre"]} dots a metre. The game draws them meta.scale ({meta["scale"]}) as large, and turns a side round where directions say "flip"')
    return lines


# --- the whole of it --------------------------------------------------------------------------------------------------------------

def read(folder):
    """The photographed frames: kept in DIR/plain, and put there the first time. Returns the json's path, its data and the frames."""
    found = [p for p in folder.glob('*.json') if 'clips' in json.loads(p.read_text('utf-8'))]
    if len(found) != 1: raise SystemExit(f'{folder} is not a folder of sprites (it needs the one .json that sprites writes)')
    data, keep = found[0], folder / 'plain'; now = json.loads(data.read_text('utf-8'))
    if not now['meta'].get('drawn'):                                    # fresh from sprites: these are the ones to keep
        keep.mkdir(exist_ok=True)
        for t in now['textures']: shutil.copy(folder / t['image'], keep / t['image'])
        shutil.copy(data, keep / data.name)                             # the frames stay where they are until the drawn ones are written
    if not (keep / data.name).exists(): raise SystemExit(f'{keep} lost the photographed frames: run sprites again')
    plain = json.loads((keep / data.name).read_text('utf-8'))
    if plain['meta'].get('grey'): raise SystemExit('these frames are grey: run sprites again without --clay, the painter needs to tell the parts apart')
    return data, plain, frames_of(plain, keep)


def thing_of(said, forge, stem):
    """The thing the frames are of: its id, its folder, or the one whose id the file's name begins with."""
    things = forge / 'things'
    if said:
        at = Path(said); at = at if at.is_dir() else at.parent if at.is_file() else things / said
    else:
        all_ = [p.parent for p in things.glob('*/thing.json')]
        near = [p for p in all_ if stem.startswith(p.name)] or (all_ if len(all_) == 1 else [])
        if not near: raise SystemExit(f'which thing are these frames of? --thing ID (a folder of {things})')
        at = max(near, key=lambda p: len(p.name))
    if not (at / 'thing.json').exists(): raise SystemExit(f'{at}/thing.json is not there')
    return at, json.loads((at / 'thing.json').read_text('utf-8'))


def make(folder, thing='', forge='forge', asked=(), real=False, like='', sheet_='', again=(), say='', painter=True, many=6):
    """The whole road, from the folder of sprites to the drawn frames. Returns lines."""
    from . import sheet
    began = time.time(); folder, forge = Path(folder), Path(forge)
    data, plain, frames = read(folder)
    at, what = thing_of(thing, forge, data.stem)
    style = json.loads((forge / 'style.json').read_text('utf-8')) if (forge / 'style.json').exists() else {}
    accepted = Path(sheet_) if sheet_ else at / 'sheets' / 'turnaround.png'
    if not accepted.exists(): raise SystemExit(f'no accepted sheet ({accepted}): nothing is drawn without one (order {at.name} turnaround)')
    work = at / 'drawn'; work.mkdir(parents=True, exist_ok=True)
    wanted = {}
    for a in asked:
        name, _, list_ = a.partition('=')
        if name not in plain['clips']: raise SystemExit(f'there is no clip {name!r}: ' + ', '.join(plain['clips']))
        wanted[name] = sorted({int(x) for x in list_.split(',') if x.strip()})
        if not wanted[name] or wanted[name][-1] >= plain['clips'][name]['frames']: raise SystemExit(f'--keys {a}: frames go from 0 to {plain["clips"][name]["frames"] - 1}')
    ways = [w for w, d in next(iter(plain['clips'].values()))['directions'].items() if 'flip' not in d]
    side = set(next(iter(plain['clips'].values()))['directions']) == {'right', 'left'}
    if side and not real: ways = ['right']
    if side and real and len(ways) < 2: raise SystemExit('the frames have only one side: sprites --real first')
    # which frame goes in which place of which sheet: whoever runs first, and a movement never parted in two
    clips = sorted(plain['clips'], key=lambda c: not plain['clips'][c]['groundSpeed'])
    sheets = []
    for way in ways:
        row = []
        for c in clips:
            t = plain['clips'][c]; got = wanted.get(c) or keys(c, t['frames'], t['loop'], t['groundSpeed'], t['seconds'])
            for part in (got[i:i + 10] for i in range(0, len(got), 10)):
                if len(row) + len(part) > 10: sheets.append(row); row = []
                row += [(c, way, k, t['loop'], t['groundSpeed']) for k in part]
        if row: sheets.append(row)
    picture = lambda f: frames[f'{f[0]}/{f[1]}/{f[2]:02d}']
    every = [picture(f) for s in sheets for f in s]; feet, cell = plain['meta']['feet'], plain['meta']['cell']
    key, s = ground_for(every), scale_for(every, feet, cell)
    # what was painted before stays, unless its places are other ones now
    book = work / 'sheets.json'; before = json.loads(book.read_text('utf-8')) if book.exists() else {}
    now = {str(i + 1): [f'{c}/{w}/{k}' for c, w, k, *_ in row] for i, row in enumerate(sheets)}
    for i in now:
        if (work / f'sheet-{i}.png').exists() and before.get(i, now[i]) != now[i]: sheet.put_aside(work / f'sheet-{i}.png'); (work / f'sheet-{i}.png').unlink(missing_ok=True)
    book.write_text(json.dumps(now), 'utf-8')

    def one(job):
        name, figures, refs, words = job                                   # refs: [(file, what it is)]
        g, _ = guide([picture(f) for f in figures], feet, s, key); g.save(work / f'guide-{name}.png')
        text = order(figures, what, style, key, [r[1] for r in refs], words); (work / f'{name}.order.txt').write_text(text, encoding='utf-8')
        if not painter: return f'  {work / name}.order.txt: attach guide-{name}.png' + ''.join(f', {r[0]}' for r in refs) + f', save what comes as {name}.png'
        return f'  {name}: ' + sheet.paint(text, work / f'{name}.png', [work / f'guide-{name}.png', *(r[0] for r in refs)])

    known = [(accepted.resolve(), 'the accepted sheet of the character, from several sides: its face, hair, clothes, colours and line are THE truth')]
    screen = [(Path(like).resolve(), 'the accepted picture of how the character looks in the game: the same drawing')] if like else []
    first = (work / 'sheet-1.png').resolve()
    lines = []
    if not first.exists():
        lines.append(one(('sheet-1', sheets[0], screen + known, '')))
        if painter and not first.exists(): return lines
    same = [(first, 'a sheet of this same animation, already accepted: same drawing, same size, same line, same colours')] + known
    jobs = [(f'sheet-{i + 1}', row, same, '') for i, row in enumerate(sheets) if i and not (work / f'sheet-{i + 1}.png').exists()]
    for a in again:                                                        # one drawing painted by itself: CLIP:FRAME or CLIP/WAY:FRAME
        name, _, k = a.rpartition(':'); c, _, way = name.partition('/'); way = way or ways[0]
        hit = [f for row in sheets for f in row if f[0] == c and f[1] == way and str(f[2]) == k]
        if not hit: raise SystemExit(f'--again {a}: the drawings are ' + ', '.join(f'{f[0]}:{f[2]}' for row in sheets for f in row))
        jobs.append((f'again-{c}-{way}-{int(k):02d}', hit, same, say))
    if jobs:
        with ThreadPoolExecutor(many) as pool: lines += list(pool.map(one, jobs))
    missing = [f'sheet-{i + 1}' for i in range(len(sheets)) if not (work / f'sheet-{i + 1}.png').exists()]
    if missing:
        return lines + [f'  {", ".join(missing)} not painted yet: put the picture(s) in {work} and run draw again']
    # cut each painted picture and lay it on its real frames
    drawings = {}

    def place(name, figures, whole=None):
        raw = _fit(Image.open(work / f'{name}.png')); cut = layers.cut(raw, key)
        if cut is None: raise SystemExit(f'{work / name}.png did not come on {key}: delete it and run draw again')
        _, alone = guide([picture(f) for f in figures], feet, s, key)
        parts = split(clean(cut, key), alone)
        lost = [i + 1 for i, p in enumerate(parts) if (p[..., 3] > 127).sum() < .35 * (alone[i][0][..., 3] > 127).sum()]
        if lost: raise SystemExit(f'{work / name}.png: nothing like a figure in place(s) {lost}: delete it and run draw again')
        got, z = lay(parts, alone)
        for f, d in zip(figures, got): drawings[(f[0], f[1], f[2])] = d
        return z

    for i, row in enumerate(sheets):
        z = place(f'sheet-{i + 1}', row); lines.append(f'  sheet-{i + 1}: {len(row)} drawings, taken {z:.2f} times as large as painted')
    for p in sorted(work.glob('again-*.png')):
        hit = [f for row in sheets for f in row if p.stem == f'again-{f[0]}-{f[1]}-{f[2]:02d}']             # one that was set aside has another name
        if hit: place(p.stem, hit); lines.append(f'  {p.name}: in place of its drawing on the sheet')
    for c, told in plain['clips'].items():                                  # who stands does not move a foot from drawing to drawing
        if told['loop'] and not told['groundSpeed']:
            for way in ways:
                got = sorted(k for clip, w, k in drawings if clip == c and w == way)
                for k in got[1:]: drawings[(c, way, k)] = steady(drawings[(c, way, got[0])], drawings[(c, way, k)])
    lines += atlas(folder, data, plain, drawings, s)
    for t in plain['textures']: (folder / t['image']).unlink(missing_ok=True)          # they are in DIR/plain
    lines.append(f'  {len(drawings)} drawings in {time.time() - began:.0f} s; the photographed frames are in {folder / "plain"}. LOOK at them moving: a face that changes, a drawing that trembles or does not belong: --again CLIP:FRAME --say "..."')
    return lines
