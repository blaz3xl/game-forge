"""
Design sheets: writes the order for whoever paints out of the style, the thing's own file and what this game has taught; has it painted
by Codex when that is the way agreed; and measures what comes back: how many views, whether they are the same height, whether the ground
is really plain.
"""
import heapq
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, PngImagePlugin

from .painters import NO_QUOTA
from .shape import cross, size, sub, unit

GROUND = 'a perfectly flat, even {ground} background with no gradient, no floor, no cast shadow, no frame and no text, letters, numbers, arrows or signatures anywhere'
SAME = 'The attached image shows "{what}" and is the only truth: the same shape, proportions, colours, materials and details. Invent nothing that contradicts it.'
END = 'Make the picture with one call of the image tool and end there: do not copy it, open it, check it or change it, and run no commands. Answer with one word.'
BARE = 'The character wears ONLY plain, close, modest linen underwear and is barefoot: no clothes, no armour, no jewels, no bag, no weapon. Those are separate things of the game, drawn on other sheets and put over this body.'
DRESSED = 'The person underneath is the one in the attached image: same body, same height, same pose. Draw these clothes ON that person, complete, and leave head and hands as they are.'

BENDS = ('What matters is how the body really bends: the hollow of the armpit, the flank stretching in one long clean curve down to the waist, the shoulder blade that turns and slides, what gathers on the short side of a bend. '
         'No sharp crease where a body has none. Even, flat light.\n\n{style}')

HANDS = ('What matters is ANATOMY: each hand has {fingers} and not one more, the right lengths, how each joint bends, where the skin folds and where the knuckles stand out, how the thumb closes over the fingers. As an anatomy plate for artists. Even, flat light.\n\n{style}')

# What each sheet asks for. {x} is filled from the style and from the thing; a sheet with 'from' needs the approved one attached.
SHEETS = {
    'turnaround': dict(wide=True, text=(
        'Character model sheet for a {genre} video game: {brief}\n\n{style}\n\n'
        'Show the SAME character three times in one row at exactly the same scale, feet on one common invisible line and heads at one common height: '
        '1) full front, 2) exact left profile, 3) full back. Three figures and no more, in a picture of proportion 3:2, each nearly as tall as the picture. Full body, nothing cut off, empty space between figures.\n'
        'Pose in every view: standing straight and symmetrical, looking ahead, legs slightly apart, arms straight and held {arms} degrees away from the body so that armpits, waist and hands are clearly seen, fingers relaxed and slightly open, hands empty, no weapon. '
        'Orthographic, as a technical drawing: no perspective, no foreshortening, camera at chest height.\n'
        'Even, neutral light, so that colours can be copied. Every seam, buckle, strip and layer readable. {worn} {asym}')),
    'faces': dict(source='turnaround', wide=True, text=(
        '{same}\n\nDraw ONLY the head and neck of this character, {count} times in one row, same size, same front view, same light, same hair, same skin, same jewels. '
        'Expressions from left to right: {faces}.\nBetween one head and the next ONLY the eyes, eyebrows, mouth and the folds they pull may change: the skull, the hair and the outline stay identical, because they become shapes of one face.\n\n{style}')),
    'head': dict(source='turnaround', wide=True, text=(
        '{same}\n\nDraw ONLY the head and neck, three times in one row at the same large size, each as tall as the picture allows: exact front, exact left profile, exact back. Calm face, mouth closed, eyes open, looking ahead. '
        'In one thing it differs from the attached image: the neck is bare down to the collar bones, without scarf, collar, cloak, jewels or any clothing. What is worn on the head stays. Flat, even light: no shadow painted under brow, nose or chin. '
        'Orthographic, no perspective. The planes of forehead, cheek, nose, lips, jaw and chin and each main lock of hair must be clear enough to measure.\n\n{style}')),
    'pieces': dict(source='turnaround', wide=True, text=(
        '{same}\n\nDraw each piece of the outfit on its own, WITHOUT the body, laid out in a tidy grid with wide margins, each one complete and seen straight from the front, so that it can be modelled in 3D: {pieces}.\n'
        'Things with two faces (capes, coats) twice: outside and inside. Things that come in pairs once. Keep the same colours, wear and stitching as on the character.\n\n{style}')),
    'attitudes': dict(source='turnaround', wide=True, text=(
        '{same}\n\nA sheet of attitudes for a 3D modeller: six full figures of this SAME character in two rows of three, all at the same size, whole from head to feet with air between them, no weapon. '
        '1) from the front, both arms straight up over the head; 2) the same from the left side; 3) the same from behind; 4) from the front, trunk turned hard to one side, one arm across the chest; '
        '5) from behind, both arms drawn back as if rowing; 6) from the left side, trunk bent forward, arms reaching ahead.\n' + BENDS)),
    'legs': dict(source='turnaround', wide=True, text=(
        '{same}\n\nA sheet of attitudes for a 3D modeller: six full figures of this SAME character in two rows of three, all at the same size, whole from head to feet with air between them, no weapon. '
        '1) from the front, a deep lunge, one knee bent, the other leg stretched behind; 2) the same from the left side; 3) from the left side, a deep squat with the heels down; 4) the same squat from the front; '
        '5) from the left side, one knee raised as high as the belly; 6) from behind, a wide stance, trunk bent to one side with that arm hanging.\n' + BENDS)),
    'hands': dict(source='turnaround', wide=True, text=(
        '{same}\n\nA sheet for a 3D modeller that shows ONLY HANDS of this character, with a little of the forearm, cut at mid-forearm: eight pictures in two rows of four, all at the same size, whole, with air between them. All of them the RIGHT hand: '
        '1) open and relaxed, its back; 2) the same, the palm; 3) the same from the side of the thumb; 4) hanging at rest, fingers softly bent; 5) closed fist from the front, the knuckles towards us; 6) the fist from the side of the thumb, thumb closed over the fingers; '
        '7) the fist from the side of the palm; 8) fingers spread wide, palm towards us.\n' + HANDS)),
    'grip': dict(source='turnaround', wide=True, text=(
        '{same}\n\nA sheet for a 3D modeller that shows ONLY HANDS of this character, with a little of the forearm, HOLDING this: {grip}. Only the part that is held is seen and a little beyond it, the rest is cut off. Eight pictures in two rows of four, all at the same size, whole, with air between them: '
        '1) the right hand from its back; 2) from the side of the palm, fingertips closed upon the haft, thumb closed over the fingers; 3) from the side of the thumb; 4) from the side of the little finger; 5) BOTH hands on one long haft, the right one above the left, from the front; 6) the same from behind; 7) the same from the left; '
        '8) the right hand on a thicker haft, from the palm. No gap between palm and haft; all the fingers go round it.\n' + HANDS)),
    'locks': dict(source='turnaround', wide=True, text=(
        '{same}\n\nDraw ONLY the hair and beard of this character, taken apart: twelve to sixteen loose locks, each lying flat and hanging straight down on its own, root on top and tip below, none touching another: long, middle and short ones, broad and narrow. '
        'Each lock is ONE dense bundle of hairs that run side by side from the root to the tip: no background to be seen between them, no curls, no loose single hairs beside it. It narrows slowly and ends in a few fine points. '
        'Darker at the root, lighter towards the tip, all of them in the colours of this head. No head, no skin, no cap of hair.\n\n{style}')),
    'object': dict(wide=True, text=(
        'Design sheet of one object for a {genre} video game: {brief}\n\n{style}\n\n'
        'Show the SAME object in one row at exactly the same scale: 1) exact front, 2) exact side, 3) exact back, 4) three-quarter view, upright, with its working end on top, nobody holding it. {scale}\n'
        'Orthographic, no perspective. How each part is joined to the next must be understood: sockets, rivets, bindings, thicknesses.')),
    'creature': dict(wide=True, text=(
        'Creature model sheet for a {genre} video game: {brief}\n\n{style}\n\n'
        'Show the SAME creature in one row at exactly the same scale on one common ground line: 1) exact left profile, 2) full front, 3) full back, 4) seen exactly from above. '
        'Neutral standing pose with every limb apart from the others and from the body, mouth closed, wings (if any) half open in the view from above. Orthographic, no perspective. {scale}')),
    'crowd': dict(wide=True, text=(
        '{people} for a {genre} video game, all of one place and one trade but clearly different people: {brief}\n\n{style}\n\n'
        'One row, full body, same scale, front view, feet on one line, arms {arms} degrees away from the body, hands empty. They differ in age, build, face, hair, layers of clothing and one telling object each; they share cloth, dyes and wear.')),
    'place': dict(wide=True, plain=False, text=(
        'Concept picture of a place for a {genre} video game: {brief}\n\n{style}\n\nSeen {camera}. It fixes colours, light, materials, the shape of buildings and rocks, the plants and the mood; NOT the measures or the plan. '
        'No characters, no interface, no text.')),
    'kit': dict(source='place', wide=True, text=(
        '{same}\n\nDraw the building pieces of this place one by one, apart from each other, in a tidy grid with wide margins, each complete and seen straight from the front: {pieces}. Nothing overlaps.\n\n{style}')),
    'hud': dict(wide=True, plain=False, text=(
        'Full-screen picture of the interface of a {genre} video game over a dim, blurred scene of it, {screen}: {brief}\n\n{style}\n\n'
        'Every element made of the materials of the game\'s world. Show: {pieces}. Clear hierarchy: what is looked at in a fight is the largest and the brightest. Leave the middle of the screen free. No written words: plain bars, empty slots and simple symbols instead.')),
    'hudkit': dict(source='hud', wide=True, text=(
        '{same}\n\nDraw each piece of this interface on its own, straight from the front, apart from each other in a tidy grid with wide margins, without its contents, so that it can be cut out: {pieces}. '
        'Openings that will be filled by the game (bars, slots, panels) in flat pure green #00ff00.\n\n{style}')),
    'icons': dict(text=(
        '{count} icons for a {genre} video game in a grid of {grid}, all the same size with wide margins: {pieces}.\n{brief}\n\n{style}\n\n'
        'Each one thing only, seen at three quarters, large in its cell, told from the others by its outline alone, readable at 40 pixels.')),
    'effect': dict(wide=True, black=True, text=(
        'Six separate stages of one magic or combat effect for a {genre} video game, in one row, same scale, no overlap: {brief}. From left to right: gathering, first flash, full force, breaking up, embers, last trace.\n\n{style}\n\n'
        'Only light and matter, no character, no weapon. Painted shapes with torn, uneven edges; no neat rings, no lens flares, no evenly spaced rays.')),
}


# Any other view that a thing needs, by a name of its own: thing.json, "extra": {"hands": "both hands, back and palm, fingers apart"}.
EXTRA = dict(source='turnaround', wide=True, text='{same}\n\nDraw ONLY this, large, each part complete and apart from the others: {extra}.\nOrthographic, as a technical drawing, no perspective. Flat, even light, so that colours can be copied.\n\n{style}')


# The clay of a finished net, painted over region by region and laid back by over.py: thing.json, "over": {"hands": {"what": "...", ...}}.
OVER = dict(source='clay', over=True, plain=False, text="""Repaint the first attached picture. It is a guide for the textures of a {genre} video game, so the result has to lie exactly over it: the SAME canvas, the SAME shapes in the SAME places, the same size, pose, outline and crop. Do not move, turn, straighten, slim or add anything; what ends abruptly ends there too.
It shows {what}.
Its colours and materials are exactly those of the same thing in the second attached picture, when there is one; it is only for that: its pose does not count.
It must look like the real matter seen from close, as in a scan made with crossed polarised light: perfectly flat, even light from every side, NO highlights, NO cast shadows, NO dark side, no darkening towards the outline; only the true colour, with the soft darkness of deep creases. Every shape of the clay stays where it is. Not smooth, not airbrushed, no plastic.
{style}
Flat grey background (#6b6b6b). No text, no frame, nothing else.""")


def known(kind, thing):
    """How a sheet is ordered: one of those above, an extra one of this thing, or a region of its clay to be painted over. None if there is no such sheet."""
    return EXTRA if kind in (thing.get('extra') or {}) else SHEETS.get(kind) or (OVER if kind in (thing.get('over') or {}) else None)


def style_text(style):
    """The style, as one paragraph that is the same in every order: that is what makes all the sheets look like one game."""
    s = style
    bits = [f"STYLE: {s['look']}."]
    if s.get('line'): bits.append(f"Line: {s['line']}.")
    if s.get('light'): bits.append(f"Light and shadow: {s['light']}.")
    if s.get('proportions'): bits.append(f"Proportions: {s['proportions']}.")
    if s.get('materials'): bits.append(f"Materials: {s['materials']}.")
    if s.get('palette'): bits.append('Palette: ' + ', '.join(f'{k} {v}' for k, v in s['palette'].items()) + '.')
    if s.get('never'): bits.append('Never: ' + '; '.join(s['never']) + '.')
    return ' '.join(bits)


def order(kind, style, thing, learned='', end=True):
    """
    The whole text of an order. learned = what this game has taught (Memory.order); end = the last line, which only a painter that is an
    agent needs.
    """
    how = known(kind, thing)
    if not how: raise SystemExit(f'no sheet {kind!r}; there are: ' + ', '.join([*SHEETS, *(thing.get('extra') or {}), *(thing.get('over') or {})]) + f'. For any other view write it in thing.json: "extra": {{"{kind}": "what has to be seen"}}')
    lists = {k: '; '.join(f'{i}) {x}' for i, x in enumerate(v, 1)) for k, v in thing.items() if isinstance(v, list)}
    fill = {'arms': 45, 'fingers': 'four fingers and one thumb', 'grip': 'a straight haft 3 cm thick, wrapped in dark leather', 'asym': '', 'worn': BARE if thing.get('body_only') else DRESSED if thing.get('worn_by') else '', 'scale': '', 'camera': style.get('camera', 'from above at three quarters'), 'screen': '16:9', 'people': 'Six people', 'grid': '4 by 3', **thing, **lists,
            'genre': style.get('genre', ''), 'style': style_text(style), 'same': SAME.format(what=thing.get('name', 'design'))}
    if how is EXTRA: fill['extra'] = thing['extra'][kind].rstrip('. ')
    if how is OVER: fill['what'] = thing['over'][kind]['what'].rstrip('. '); fill['style'] = style_text({**style, 'light': ''})
    fill.setdefault('count', len(thing.get('faces' if kind == 'faces' else 'pieces', [])) or 3)
    if thing.get('height'): fill['scale'] = fill['scale'] or f"Its real height is {thing['height']} m" + (f" (a person of this game is {style['person']} m)." if style.get('person') else '.')
    if thing.get('left_right'): fill['asym'] = 'It is NOT symmetrical: ' + thing['left_right'] + '. Keep each thing on its own side in every view.'
    keep = 'what it is - its parts, how many they are and where each stands, its colours, its proportions - without any person who is in the picture' if kind in ('place', 'kit', 'object', 'hud') else 'who it is - face, hair, colours, clothes, what it carries, its proportions -'
    if thing.get('today') and not how.get('source'): fill['brief'] = fill.get('brief', '').rstrip('. ') + f'. The attached image is this same one as the game shows it TODAY: keep {keep} and draw it anew, better, in the style below; its crude shapes are not to be copied'
    missing = [k for k in re.findall(r'{(\w+)}', how['text']) if k not in fill]
    if missing: raise SystemExit(f"the file of {thing.get('name', 'this thing')} lacks: " + ', '.join(sorted(set(missing))))
    told = re.sub(r'\b([Aa]) {genre}', r'\1n {genre}', how['text']) if fill['genre'][:1].lower() in tuple('aeio') else how['text']
    text = re.sub(r'(?<!\.)\.\.(?!\.)', '.', told.format(**fill))
    if how.get('plain', True): text += '\n\nOn ' + GROUND.format(ground='pure black' if how.get('black') else style.get('ground', 'light grey (#c8c8c8)')) + '.'
    if learned: text += '\n\n' + learned
    if how is OVER: return text + ('\n\n' + END if end else '')
    return re.sub(r' +\n', '\n', text) + ('\nLandscape format.' if how.get('wide') else '\nSquare format.') + ('\n\n' + END if end else '')


# How many figures each sheet has to have, when that is fixed.
FIGURES = {'hands': 8, 'grip': 8, 'attitudes': 6, 'legs': 6, 'turnaround': 3, 'head': 3, 'object': 4, 'creature': 4, 'crowd': 6, 'effect': 6}


def references(forge, id_, kind):
    """The pictures that have to go with an order: the sheet it is painted from, or the body that wears these clothes."""
    thing = forge.thing(id_); need = (known(kind, thing) or {}).get('source')
    if need == 'clay': first = forge.sheet_of(forge.row(id_)); return [forge.at / 'things' / id_ / 'clay' / f'{kind}.png'] + ([first] if first else [])
    if need == 'turnaround' and forge.kind(id_) in ('place', 'hud'): need = forge.kind(id_)
    if thing.get('today') and not need: return [today(forge, id_, thing['today'])]
    if need: return [forge.at / 'things' / id_ / 'sheets' / f'{"creature" if need == "turnaround" and forge.kind(id_) == "creature" else "object" if need == "turnaround" and forge.kind(id_) == "object" else need}.png']
    return [forge.at / 'things' / thing['worn_by'] / 'sheets' / 'turnaround.png'] if kind == 'turnaround' and thing.get('worn_by') else []


def today(forge, id_, said):
    """What the game shows now, as a picture for the painter: a picture as it is, a .glb seen from the front, the side and behind."""
    p = next((x for x in (Path(said), forge.at.parent / said, forge.at / 'things' / id_ / said) if x.exists()), None)
    if not p: raise SystemExit(f'{said}, the "today" of {id_}, is not there: a picture of it in the game, or its .glb')
    if p.suffix.lower() not in ('.glb', '.gltf'): return p
    from . import look
    out = forge.at / 'things' / id_ / 'today.png'; out.parent.mkdir(parents=True, exist_ok=True); look.turnaround(look.load(p), px=640).save(out); return out


def put_aside(out):
    """The sheet that was there, and its order, stay beside the new one as <sheet>.before-N: nothing that was painted is lost by ordering again."""
    out, n = Path(out), 1
    if not out.exists(): return None
    while (old := out.with_name(f'{out.stem}.before-{n}{out.suffix}')).exists(): n += 1
    out.rename(old); said = out.with_suffix('.order.txt')
    if said.exists(): said.replace(old.with_suffix('.order.txt'))
    if out.name.endswith('.sculpt.png'): put_aside(out.with_name(out.name[:-len('sculpt.png')] + 'paint.png'))       # its colours were painted over the sculpt of before
    return old


def drawn(im, to, *over):
    """Saves a picture that others are painted over. If it is no longer the same, what was painted over the one of before is set aside (kept, and not laid on the new one)."""
    to = Path(to); same = False
    if to.exists():
        with Image.open(to) as was: same = was.size == im.size and max(b for _, b in ImageChops.difference(was.convert('RGB'), im.convert('RGB')).getextrema()) <= 8
    gone = [f for f in map(Path, over) if not same and to.exists() and f.exists() and put_aside(f)]; im.save(to)
    if gone: print('  ' + ', '.join(f.name for f in gone) + ': painted over the picture of before, set aside')


def paint(text, out, refs=(), model=None):
    """
    Has Codex paint it. It runs shut in an empty folder, read-only, without the user's configuration (which may carry wide permissions
    and paid connections) and it is told nothing but the order.
    """
    codex = shutil.which('codex')
    if not codex: return 'codex is not installed: see who else can paint (forge.py painters)'
    out = Path(out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    home, begun = Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex') / 'generated_images', time.time()
    with tempfile.TemporaryDirectory() as d:
        cmd = [codex, 'exec', '--ignore-user-config', '--skip-git-repo-check', '-C', d, '-s', 'read-only']
        if model: cmd += ['-m', model]
        for i, r in enumerate(refs):
            copy = Path(d) / f'reference-{i + 1}{Path(r).suffix}'
            shutil.copy(r, copy); cmd += ['-i', str(copy)]
        run = subprocess.run(cmd + ['-'], input=text, text=True, encoding='utf-8', errors='replace', capture_output=True, timeout=1500)
    told = run.stdout + run.stderr
    if 'usage limit' in told.lower(): return NO_QUOTA + next((x.strip() for x in told.splitlines() if 'usage limit' in x.lower()), '')
    sid = re.search(r'session id:\s*([0-9a-f-]+)', told, re.I)
    where = home / sid[1] if sid and (home / sid[1]).is_dir() else home
    made = sorted((p for p in where.rglob('*.png') if p.stat().st_mtime >= begun), key=lambda p: p.stat().st_mtime)
    if not made: return 'no picture came back: ' + told.strip()[-400:]
    part = out.with_name(f'.{out.name}.part'); shutil.copy(made[-1], part)
    old = put_aside(out); part.replace(out); out.with_suffix('.order.txt').write_text(text, encoding='utf-8')
    return f'painted: {out}' + (f' (the one before: {old.name})' if old else '')


def mask(im, ground=None, slack=26):
    """White where there is something, black where there is only ground; and the ground's colour."""
    im = im.convert('RGB')
    w, h = im.size
    if ground is None:
        px = im.load()
        rim = [px[x, y] for x in range(0, w, 7) for y in (1, h - 2)] + [px[x, y] for y in range(0, h, 7) for x in (1, w - 2)]
        ground = tuple(sorted(c[i] for c in rim)[len(rim) // 2] for i in range(3))
    bands = im.split()
    far = [b.point(lambda v, g=g: 255 if abs(v - g) > slack else 0) for b, g in zip(bands, ground)]
    from PIL import ImageChops
    m = ImageChops.lighter(ImageChops.lighter(far[0], far[1]), far[2])
    return m.filter(ImageFilter.MedianFilter(5)), ground


def figures(path, least=.12, want=None):
    """
    Finds the figures of a sheet from left to right: their boxes in pixels. want = how many there should be: a thin gap between two
    is then looked for, and a piece that hangs loose is joined to its neighbour.
    """
    im = Image.open(path).convert('RGB')
    m, ground = mask(im)
    w, h = im.size
    small = m.resize((w, max(1, h // 4)), Image.BOX)
    px = small.load()
    fill = [sum(px[x, y] > 60 for y in range(small.height)) for x in range(w)]
    runs, start = [], None
    for x, n in enumerate(fill + [0]):
        if n > 1 and start is None: start = x
        elif n <= 1 and start is not None:
            runs.append([start, x]); start = None
    joined = []
    for r in runs:
        if joined and r[0] - joined[-1][1] < w * .008: joined[-1][1] = r[1]
        else: joined.append(r)
    out = []
    full = m.load()
    for a, b in joined:
        rows = [y for y in range(h) if any(full[x, y] for x in range(a, b, 3))]
        if rows and (rows[-1] - rows[0]) > h * least: out.append((a, rows[0], b, rows[-1] + 1))
    while want and 1 < want and len(out) == want - 1:                                       # two views that share some columns (a tail of a scarf, a hand): cut where there is least of them
        a, t, b, u = wide = max(out, key=lambda o: o[2] - o[0]); mid = range(a + (b - a) * 3 // 10, a + (b - a) * 7 // 10); x = min(mid, key=lambda x: fill[x])
        if fill[x] > .35 * max(fill[a:b]): break
        out[out.index(wide):out.index(wide) + 1] = [(a, t, x, u), (x, t, b, u)]
    return out, ground, im


def in_rows(path, boxes):
    """The same figures when a sheet has them in several rows: each column cut where nothing is drawn from side to side."""
    im = Image.open(path).convert('RGB'); m, _ = mask(im); out = []
    for a, t, b, u in boxes:
        col = m.crop((a, t, b, u)).resize((1, u - t), Image.BOX).getdata(); start = None
        for y, n in enumerate([*col, 0]):
            if n > 0 and start is None: start = y
            elif n == 0 and start is not None:
                if y - start > im.height * .12: out.append((a, t + start, b, t + y))
                start = None
    return out


def measure(path, want=None):
    """What a sheet must have before anybody models from it. Returns lines and whether it passes."""
    boxes, ground, im = figures(path, want=want)
    cells = in_rows(path, boxes) if want and len(boxes) < want else []; rows = len(cells) == want and bool(want); boxes = cells if rows else boxes
    lines, fine = [f'{Path(path).name}: {im.width} x {im.height}, {len(boxes)} figures, ground #' + ''.join(f'{c:02x}' for c in ground)], True
    if want and len(boxes) != want:
        fine = False; lines.append(f'  LOOK {want} figures were asked for: they touch each other, or one is missing')
    tall = [b[3] - b[1] for b in boxes]
    if len(tall) > 1 and not rows:                                                           # in rows they are attitudes and hands: each has a height of its own
        off = (max(tall) - min(tall)) / max(tall); ok = off < .035; fine &= ok
        lines.append(f'  {"ok  " if ok else "LOOK"} heights {tall} (differ by {off:.1%}): ' + ('same scale' if ok else 'scale each view by its own height when copying measures, or paint it again'))
    px = im.load()
    rim = [px[x, y] for x in range(0, im.width, 5) for y in (2, im.height - 3)]
    worst = max(max(abs(a - b) for a, b in zip(c, ground)) for c in rim)
    ok = worst < 24; fine &= ok
    lines.append(f'  {"ok  " if ok else "LOOK"} the ground is {"plain" if ok else "not plain"} (up to {worst} of 255 away at the rim)')
    cut = [i + 1 for i, b in enumerate(boxes) if b[0] < 3 or b[1] < 3 or b[2] > im.width - 3 or b[3] > im.height - 3]
    if cut: fine = False; lines.append(f'  LOOK figures {cut} are cut by the edge')
    for i, b in enumerate(boxes): lines.append(f'  figure {i + 1}: box {b}, {b[2] - b[0]} x {b[3] - b[1]}')
    return lines, fine, boxes


def bleed(path, out, reach=48):
    """Spreads the figure's own colours over the ground round it, so that no rim of background shows once it is laid on the model."""
    im = Image.open(path).convert('RGB')
    note = PngImagePlugin.PngInfo()
    note.add_text('figures', json.dumps(figures(path)[0]))    # where each figure is: afterwards their borders are no longer to be seen
    m, _ = mask(im)
    m = m.filter(ImageFilter.MinFilter(5))
    base, seen, r = Image.composite(im, Image.new('RGB', im.size), m), m, 2
    result = base.copy()
    while r <= reach:
        soft, amount = base.filter(ImageFilter.GaussianBlur(r)), m.filter(ImageFilter.GaussianBlur(r))
        a, s = amount.load(), soft.load()
        spread, mark = Image.new('RGB', im.size), Image.new('L', im.size)
        o, k, z = spread.load(), mark.load(), seen.load()
        for y in range(im.height):
            for x in range(im.width):
                q = a[x, y]
                if q > 24 and not z[x, y]:
                    c = s[x, y]
                    o[x, y] = tuple(min(255, v * 255 // q) for v in c); k[x, y] = 255
        result.paste(spread, (0, 0), mark)
        seen = Image.composite(Image.new('L', im.size, 255), seen, mark)
        r *= 2
    result.save(out, pnginfo=note)
    return out


def cut_out(path, out, reach=24):
    """
    The sheet with its ground taken away, for feathers, torn cloth, locks of hair, leaves, chains: things whose edge no mesh can follow.
    Between two hairs the painter leaves a mixture of hair and ground. Each point is asked how far it is from the ground beside the solid
    thing next to it: that is how much of it there is, and its colour is the solid one. Otherwise the edges come out full of light specks.
    """
    im = Image.open(path).convert('RGB')
    m, ground = mask(im)
    w, h = im.size
    px = im.tobytes()
    away = bytearray(w * h)
    gr, gg, gb = ground
    for i in range(w * h): away[i] = min(255, int(math.sqrt((px[3 * i] - gr) ** 2 + (px[3 * i + 1] - gg) ** 2 + (px[3 * i + 2] - gb) ** 2)))
    seen = sorted(d for d, on in zip(away[::11], m.tobytes()[::11]) if on > 60)
    least = .72 * seen[len(seen) // 2]                       # what is as unlike the ground as the thing itself usually is: solid
    solid = Image.frombytes('L', (w, h), bytes(255 if d >= least else 0 for d in away))
    base = Image.composite(im, Image.new('RGB', im.size), solid)
    colour, got, r = base.copy(), solid, 1
    while r <= reach:
        soft, amount = base.filter(ImageFilter.GaussianBlur(r)).tobytes(), solid.filter(ImageFilter.GaussianBlur(r)).tobytes()
        have, spread, mark = got.tobytes(), bytearray(3 * w * h), bytearray(w * h)
        for i, q in enumerate(amount):
            if q > 24 and not have[i]:
                j = 3 * i
                spread[j], spread[j + 1], spread[j + 2], mark[i] = min(255, soft[j] * 255 // q), min(255, soft[j + 1] * 255 // q), min(255, soft[j + 2] * 255 // q), 255
        mark = Image.frombytes('L', (w, h), bytes(mark))
        colour.paste(Image.frombytes('RGB', (w, h), bytes(spread)), (0, 0), mark)
        got = Image.composite(Image.new('L', im.size, 255), got, mark)
        r *= 2
    c, alpha = colour.tobytes(), bytearray(w * h)
    for i, d in enumerate(away):
        if not d: continue
        full = math.sqrt((c[3 * i] - gr) ** 2 + (c[3 * i + 1] - gg) ** 2 + (c[3 * i + 2] - gb) ** 2)
        alpha[i] = min(255, int(255 * d / max(60., full)))
    colour.putalpha(Image.frombytes('L', (w, h), bytes(alpha)))
    note = PngImagePlugin.PngInfo(); note.add_text('figures', json.dumps(figures(path)[0]))
    colour.save(out, pnginfo=note)
    return out


class Warp:
    """
    Where the painter and the bones do not quite agree (a hand, a face): pairs of (place on the model, pixel on the sheet), both flat,
    and everything between them follows smoothly. warp((x, y)) -> pixel.
    """
    def __init__(self, pairs):
        self.at, n = [p for p, _ in pairs], len(pairs)
        far = max(math.dist(p, q) for p in self.at for q in self.at) or 1.
        self.far = far
        rows = [[self._bend(p, q) for q in self.at] + [1., p[0] / far, p[1] / far] for p in self.at]
        rows += [[1.] * n + [0.] * 3, [p[0] / far for p in self.at] + [0.] * 3, [p[1] / far for p in self.at] + [0.] * 3]
        from .body import _solve
        self.x, self.y = (_solve([r[:] for r in rows], [q[k] for _, q in pairs] + [0.] * 3) for k in (0, 1))

    def _bend(self, p, q):
        r = ((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) / self.far ** 2
        return r * math.log(r) if r > 1e-12 else 0.

    def __call__(self, p):
        w = [self._bend(p, q) for q in self.at] + [1., p[0] / self.far, p[1] / self.far]
        return sum(a * b for a, b in zip(w, self.x)), sum(a * b for a, b in zip(w, self.y))


class Wall:
    """
    A sheet used as paint. Say which figure is which view and how tall the thing is, and lay it on the pieces: each face takes its
    colour from the view it looks at most. What a good painter has painted convinces far more than flat colours chosen by code.
    """
    def __init__(self, path, height=1., views=('front', 'side', 'back'), boxes=None, middle=None, right=(), frames=None):
        """
        views: what each figure is, from left to right (None to skip one); 'side' faces the left edge of the picture, unless named in right.
        frames: instead of finding the figures, where they are by hand: {view: (pixel of x 0, pixel of y 0, pixels in a metre, box or None,
        the same downwards if it differs)}. For a sheet of loose pieces, or for a detail that was painted larger.
        """
        self.path, self.h, self.right, self.frames = str(path), height, right, frames
        im = Image.open(path)
        if frames: self.size_, self.views = im.size, frames; return
        if boxes is None: boxes = json.loads(im.info['figures']) if 'figures' in im.info else figures(path)[0]
        found = boxes
        self.size_ = im.size
        self.views = {}
        for i, (name, b) in enumerate(zip(views, found)):
            if name: self.views[name] = (*b, (middle or {}).get(name))

    def spot(self, view, p):
        """Where on the picture a place of the model is, from 0 to 1."""
        if self.frames:
            cx, y1, k, box, *down = self.frames[view]
            x0, y0, x1, low = box or (0, 0, *self.size_)
            side = {'front': p[0], 'back': -p[0], 'side': -p[2], 'other': p[2]}[view] * (-1 if view in self.right else 1)
            return min(max(cx + side * k, x0 + 1), x1 - 1) / self.size_[0], min(max(y1 - p[1] * (down[0] if down else k), y0 + 1), low - 1) / self.size_[1]
        x0, y0, x1, y1, mid = self.views[view]
        k = (y1 - y0) / self.h
        side = {'front': p[0], 'back': -p[0], 'side': -p[2], 'other': p[2]}[view] * (-1 if view in self.right else 1)
        cx = mid if mid is not None else (x0 + x1) / 2
        return min(max(cx + side * k, x0 + 1), x1 - 1) / self.size_[0], min(max(y1 - p[1] * k, y0 + 1), y1 - 1) / self.size_[1]

    def wind(self, part, where):
        """For what goes round something (a belt, a sleeve, a glove): where(place, number of the corner) says its pixel, instead of a view."""
        w, h = self.size_
        at = [where(p, i) for i, p in enumerate(part.v)]
        part.uv = [tuple((min(max(at[i][0], 1), w - 1) / w, min(max(at[i][1], 1), h - 1) / h) for i in t) for t in part.f]
        return part.set(image=self.path)

    def strip(self, part, box, turned=False):
        """Lays one figure of a cut-out sheet (its box) along a ribbon, from its beginning to its end."""
        n, (x0, y0, x1, y1) = part.across, box
        rows = len(part.v) // (n + 1) - 1
        return self.wind(part, lambda p, i: (x0 + (x1 - x0) * (abs((n if turned else 0) - i % (n + 1)) / n), y0 + (y1 - y0) * (i // (n + 1)) / rows))

    def lay(self, part, only=None, sideways=1., without=()):
        """
        sideways < 1 prefers front and back over the profile (a face, a chest); only = one view for the whole piece; without = views where
        something else hides it. What looks up or down is on no view of the sheet: there the picture goes on from the nearest edge, instead of being stretched into streaks.
        """
        ways = {'front': (0, 0, 1), 'back': (0, 0, -1), 'side': (1, 0, 0), 'other': (-1, 0, 0)}
        views, flat = [], []
        for t in part.f:
            p = [part.v[i] for i in t]
            n = unit(cross(sub(p[1], p[0]), sub(p[2], p[0])))

            def looks(v):
                d = abs(n[0]) if v == 'side' and 'other' not in self.views else sum(a * b for a, b in zip(n, ways[v]))
                return d * (sideways if v in ('side', 'other') else 1)
            views.append(only or max((v for v in self.views if v not in without), key=looks))
            flat.append(not only and abs(n[1]) > .72)
        far = self._edges(part, views, flat)
        lo, hi = part.box()

        def on(i):
            """Where a place that looks up or down takes its colour: as far below (or above) its edge as it is away from it, and back."""
            d, b, _, up = far[i]
            x, y, z = part.v[b]
            room = max(1e-4, (y - lo[1] if up else hi[1] - y) * .9)
            d %= 2 * room
            return x, y - (d if d < room else 2 * room - d) * (1 if up else -1), z
        part.uv = []
        for t, view, lies in zip(part.f, views, flat):
            if lies and all(i in far for i in t):
                view = far[min(t, key=lambda i: far[i][0])][2]
                part.uv.append(tuple(self.spot(view, on(i)) for i in t))
            else: part.uv.append(tuple(self.spot(view, part.v[i]) for i in t))
        return part.set(image=self.path)

    @staticmethod
    def _edges(part, views, flat):
        """For each corner of what lies flat: how far the nearest edge is, which corner of the edge, its view, and whether it looks up."""
        side, near, up = {}, {}, {}
        for t, view, lies in zip(part.f, views, flat):
            if not lies:
                for i in t: side[i] = view
                continue
            rise = cross(sub(part.v[t[1]], part.v[t[0]]), sub(part.v[t[2]], part.v[t[0]]))[1] > 0
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                near.setdefault(a, set()).add(b); near.setdefault(b, set()).add(a); up[a] = up[b] = rise
        far, todo = {}, [(0., i, i) for i in near if i in side]
        heapq.heapify(todo)
        while todo:
            d, i, b = heapq.heappop(todo)
            if i in far: continue
            far[i] = (d, b, side[b], up[i])
            for j in near[i]:
                if j not in far: heapq.heappush(todo, (d + size(sub(part.v[i], part.v[j])), j, b))
        return far


def tones(path, where):
    """
    (itself, its hollows, its edges) of one matter, read from a piece of the sheet that shows nothing else: x, y, wide, high, in dots or in shares up to 1. They are
    means of the darkest, middle and lightest parts, brought halfway back from the painter's light: the game puts its own shadows and its own sun.
    """
    im = Image.open(path).convert('RGB'); x, y, w, h = [v * k if max(where) <= 1 else v for v, k in zip(where, im.size * 2)]
    im = im.crop((int(x), int(y), max(int(x) + 2, int(x + w)), max(int(y) + 2, int(y + h)))); im.thumbnail((96, 96)); raw = im.tobytes()
    every = sorted((raw[i:i + 3] for i in range(0, len(raw), 3)), key=lambda c: c[0] * .3 + c[1] * .59 + c[2] * .11); n = len(every)
    mean = lambda a, b: [sum(c[k] for c in every[int(n * a):max(int(n * a) + 1, int(n * b))]) / max(1, max(int(n * a) + 1, int(n * b)) - int(n * a)) for k in range(3)]
    mid, low, high = mean(.35, .65), mean(.04, .16), mean(.9, .99); half = lambda c, k: [m + (v - m) * k for m, v in zip(mid, c)]
    return tuple('#' + ''.join(f'{min(255, max(0, round(v))):02x}' for v in c) for c in (mid, half(low, .75), half(high, .6)))
