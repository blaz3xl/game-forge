"""
The painted background of a 2D game: layers that move at different speeds, each ordered by itself from the painter with the accepted picture as reference, on plain magenta or green so that the hole is cut clean.

    forge.py layers art/back --from accepted.png     DIR/layers.json, a draft: write in it what each layer keeps and what it leaves out
    forge.py layers art/back --paint [NAME...]       the orders (DIR/raw/NAME.order.txt), painted, cut
    forge.py layers art/back                         cut again what is in DIR/raw (painted by hand, or painted again)

Out: DIR/NAME.webp with its hole, and layers.json says for each its size, its speed and, for the strip that is walked on, the row of its ground. Pillow and numpy.
"""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

KEYS = {'magenta': (255, 0, 255), 'green': (0, 255, 0)}
DRAFT = [
    {'name': 'sky', 'speed': .05, 'key': '', 'what': 'only the sky, with its clouds, filling the whole picture from top to bottom'},
    {'name': 'far', 'speed': .15, 'key': 'magenta', 'what': 'only what is farthest, as one band along the lower half: its horizon straight and level'},
    {'name': 'middle', 'speed': .4, 'key': 'magenta', 'what': 'only the middle distance (hills, trees), as one band along the lower half, without gaps down to the lower border'},
    {'name': 'play', 'speed': 1., 'key': 'magenta', 'level': True, 'what': 'only the ground one walks on, seen exactly from the side, filling the lower third: its upper edge one straight level line from border to border, with nothing standing on it'},
    {'name': 'front', 'speed': 1.35, 'key': 'magenta', 'soft': True, 'what': 'only a few large leaves or stones that pass in front of the player, low along the lower border, far apart from each other, slightly blurred and darker'},
]


def draft(folder, from_):
    at = Path(folder) / 'layers.json'
    if at.exists(): return f'{at} was there already: left as it is'
    at.parent.mkdir(parents=True, exist_ok=True)
    rows = [{'name': x['name'], 'speed': x['speed'], 'key': x['key'], **{k: True for k in ('level', 'soft') if x.get(k)}, 'what': x['what'], 'keep': '', 'gone': ''} for x in DRAFT]
    at.write_text(json.dumps({'from': str(Path(from_).resolve()), 'look': '', 'light': 'as in the attached picture: the same side, the same brightness, no haze of its own', 'layers': rows}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return (f'{at}: a draft. Look at the accepted picture and write, for EACH layer, what stays from it piece by piece ("keep") and what disappears ("gone": the characters, the things of the game, the other layers). '
            'A thing that stands alone (house, platform, mailbox) is no layer: sprites draws it from its .glb, or add a row with "piece": true (and "split": [names] for several on one picture, left to right).\nThen: layers DIR --paint, once each order has been read as by somebody who obeys it to the letter and a little too much.')


def order(spec, row):
    piece = row.get('piece')
    text = ['Use your image generation tool. Paint ONE picture, ' + ('the things named below, each by itself, side by side, well apart from each other.' if piece else 'as wide as you can, ONE LAYER of the background of a 2D side-scrolling game, seen exactly from the side, no perspective on what one walks upon.'),
            'The attached picture is the accepted look of the game: the same dark line, the same flat tones, the same colours, the same drawing hand, every thing at the same size as there.' + (f' {spec["look"]}' if spec.get('look') else ''),
            f'{"THE THINGS" if piece else "THIS LAYER"}: {row["what"]}.']
    if row.get('keep'): text.append(f'KEEP from the attached picture: {row["keep"]}')
    if row.get('gone'): text.append(f'LEAVE OUT, entirely: {row["gone"]}')
    text.append(f'LIGHT: {spec.get("light") or "as in the attached picture"}.')
    text.append('WHAT FOR: each is cut out and placed by itself in the game, whole, seen from the side, nothing under it and no shadow on the floor.' if piece else
                'WHAT FOR: it is laid over other layers and scrolls sideways at its own speed, repeated sideways; so nothing is cut by the left or right border and no one thing in it is so special that seeing it twice would show.')
    if row.get('key'): text.append(f'Everything that is not {"a named thing" if piece else "this layer"} is one flat pure {row["key"]} #' + ''.join(f'{c:02X}' for c in KEYS[row['key']]) + f', up to the borders: no gradient, no shade, no glow, no shadow, and no {row["key"]} inside the things. Clean hard edges.')
    if row.get('level'): text.append('The upper edge of the ground is dead level: the same height at the left border, in the middle and at the right border; no step, no slope, no hole.')
    text.append('No character, no writing, no numbers, no frame, nothing else. Give only the picture.')
    return '\n'.join(text)


def cut(im, key, soft=False):
    """The picture with a hole where the key colour is, its edge freed of that colour. soft: blurred edges, where colour and key are mixed over many dots."""
    c = np.asarray(im.convert('RGB'), float); r, g, b = c[..., 0], c[..., 1], c[..., 2]
    much = (lambda r, g, b: np.minimum(r, b) - g) if key == 'magenta' else (lambda r, g, b: g - np.maximum(r, b))
    top = np.concatenate([c[:3].reshape(-1, 3), c[:, :3].reshape(-1, 3), c[:, -3:].reshape(-1, 3)]); m = much(top[:, 0], top[:, 1], top[:, 2]); own = m[m > 150]
    if len(own) < len(m) * .15: return None                                   # the ground it was asked for is not there
    if soft:
        inside = much(r, g, b)[much(r, g, b) < 0]; low = float(np.median(inside)) if inside.size else -40.; k = float(np.median(own))
        alpha = np.clip((k - much(r, g, b)) / (k - low) * 1.12 - .06, 0, 1); a = np.maximum(alpha, .15)[..., None]
        freed = np.clip((c - (1 - a) * np.array(KEYS[key], float)) / a, 0, 255); spill = np.maximum(much(freed[..., 0], freed[..., 1], freed[..., 2]), 0)
        for i in ((0, 2) if key == 'magenta' else (1,)): freed[..., i] -= spill
        return Image.fromarray(np.dstack([freed, alpha * 255]).clip(0, 255).astype(np.uint8), 'RGBA')
    high, low = float(np.median(own)) - 25, 90. if key == 'magenta' else 130.
    alpha = np.clip((high - much(r, g, b)) / (high - low), 0, 1)
    edge = np.asarray(Image.fromarray(((alpha < .5) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))) > 0           # within three dots of the hole
    spill = np.where(edge, np.maximum(much(r, g, b), 0), 0)
    if key == 'magenta': r, b = r - spill, b - spill
    else: g = g - spill
    return Image.fromarray(np.dstack([r, g, b, alpha * 255]).clip(0, 255).astype(np.uint8), 'RGBA')


def level(im):
    """Takes the slow ups and downs out of a strip's upper edge, and says on which row it then lies. Tufts stay."""
    a = np.array(im); solid = a[..., 3] > 127; h, w = solid.shape
    edge = np.where(solid.any(0), solid.argmax(0), h).astype(float); span = max(9, w // 16) | 1
    slow = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(edge, span // 2, mode='edge'), span), 1); ground = int(np.median(slow))
    shift = np.rint(ground - slow).astype(int)
    if np.abs(shift).max() > h // 8: return im, ground, float(np.ptp(slow))          # a step or a hole: left as it is, and said
    for x in np.nonzero(shift)[0]:
        s = shift[x]; col = np.roll(a[:, x], s, 0)
        if s > 0: col[:s] = 0
        else: col[s:] = col[s - 1]
        a[:, x] = col
    return Image.fromarray(a, 'RGBA'), ground, float(np.ptp(slow))


def wrap(im):
    """The same strip, made to repeat without being turned round: its right end is laid over its left one along the seam where the two differ least. For stone, earth, brick: what shows when it is mirrored."""
    a = np.asarray(im.convert('RGBA'), float); h, w = a.shape[:2]; o = max(8, w // 8); left, right = a[:, :o], a[:, -o:]
    cost = (((left - right) * (left[..., 3:] + right[..., 3:]) / 510) ** 2).sum(2); total = cost.copy()
    for y in range(1, h): p = np.pad(total[y - 1], 1, constant_values=np.inf); total[y] += np.minimum(np.minimum(p[:-2], p[1:-1]), p[2:])
    x = int(total[-1].argmin()); out = a[:, :w - o].copy()
    for y in range(h - 1, -1, -1):
        out[y, :x] = right[y, :x]
        if y: lo = max(0, x - 1); x = lo + int(total[y - 1, lo:x + 2].argmin())
    return Image.fromarray(out.round().astype(np.uint8), 'RGBA')


def _box(im):
    """The box of what is there; a dot or two that the painter left somewhere does not count."""
    a = np.asarray(im)[..., 3] > 24; x, y = np.nonzero(a.sum(0) > 2)[0], np.nonzero(a.sum(1) > 2)[0]
    return int(x[0]), int(y[0]), int(x[-1]) + 1, int(y[-1]) + 1


def _keep(im, folder, name):
    """A painted background weighs a tenth as .webp, which every browser and 2D engine reads."""
    im.save(folder / f'{name}.webp', quality=92, alpha_quality=100, method=5); return f'{name}.webp', (folder / f'{name}.webp').stat().st_size // 1024


def _runs(alpha):
    """The things that stand apart on one picture, left to right: (from, to) in dots."""
    fill = (alpha > 127).sum(0) > 2; out, start = [], None
    for x, v in enumerate(list(fill) + [False]):
        if v and start is None: start = x
        elif not v and start is not None:
            if out and start - out[-1][1] < len(fill) * .012: out[-1][1] = x
            else: out.append([start, x])
            start = None
    return [r for r in out if r[1] - r[0] > len(fill) * .02]


def build(folder):
    """Cuts all that is in DIR/raw into layers, and says of each what to look at."""
    folder = Path(folder); spec = json.loads((folder / 'layers.json').read_text('utf-8')); lines = []
    for row in spec['layers']:
        raw = folder / 'raw' / f'{row["name"]}.png'
        if not raw.exists(): lines.append(f'  {row["name"]}: not painted yet ({raw})'); continue
        im = Image.open(raw).convert('RGBA')
        if row.get('key'):
            got = cut(im, row['key'], row.get('soft'))
            if got is None: lines.append(f'  LOOK {row["name"]}: it did not come on {row["key"]}: paint it again'); continue
            im = got
        if row.get('piece'):
            names = row.get('split') or [row['name']]; runs = _runs(np.asarray(im)[..., 3]) if row.get('split') else [[0, im.width]]
            if len(runs) != len(names): lines.append(f'  LOOK {row["name"]}: {len(names)} things were asked for and {len(runs)} stand apart'); continue
            row['pieces'] = {}
            for n, (x0, x1) in zip(names, runs):
                part = im.crop((x0, 0, x1, im.height)); part = part.crop(_box(part)); wide = row.get('wide', {}); wide = wide.get(n) if isinstance(wide, dict) else wide
                if wide and wide < part.width: part = part.resize((wide, round(part.height * wide / part.width)), Image.LANCZOS)          # no larger than it is shown
                file, kb = _keep(part, folder, n); row['pieces'][n] = {'file': file, 'size': list(part.size)}; lines.append(f'  {file} {part.width} x {part.height}, {kb} KB')
            continue
        extra = ''
        if row.get('key'):
            box = _box(im); im = im.crop((0, box[1], im.width, box[3])); row['top'] = box[1]
            if row.get('level'):
                im, row['ground'], off = level(im); extra = f', ground at row {row["ground"]} (the edge was {off:.0f} dots out of level)'
        repeat = 'wrap' if row.get('level') else 'mirror'                   # the strip one walks on is joined end to end; the others join by themselves when every second copy is flipped
        if repeat == 'wrap': im = wrap(im)
        row['file'], kb = _keep(im, folder, row['name']); row['size'], row['repeat'] = list(im.size), repeat
        lines.append(f'  {row["file"]} {im.width} x {im.height}, {kb} KB, speed {row["speed"]}{extra}')
    (folder / 'layers.json').write_text(json.dumps(spec, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return lines


def paint(folder, names=(), painter=True, many=6):
    """Writes the orders and has them painted, several at once. Without names: those that have no picture yet."""
    folder = Path(folder); spec = json.loads((folder / 'layers.json').read_text('utf-8')); raw = folder / 'raw'; raw.mkdir(parents=True, exist_ok=True)
    rows = [r for r in spec['layers'] if (r['name'] in names if names else not (raw / f'{r["name"]}.png').exists())]
    bare = [r['name'] for r in rows if not r.get('keep') and not r.get('piece')]
    if bare: raise SystemExit('say in layers.json what stays from the accepted picture ("keep") and what disappears ("gone") for: ' + ', '.join(bare))
    for r in rows: (raw / f'{r["name"]}.order.txt').write_text(order(spec, r), encoding='utf-8')
    if not painter: return [f'  {len(rows)} orders in {raw}: paint each with the accepted picture attached, save it as NAME.png beside its order, then: layers {folder}']
    from . import sheet

    def one(r): return f'  {r["name"]}: ' + sheet.paint(order(spec, r), raw / f'{r["name"]}.png', [spec['from']])
    with ThreadPoolExecutor(many) as pool: return list(pool.map(one, rows))
