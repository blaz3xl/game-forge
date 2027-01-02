"""
2D out of the finished model: its real clips drawn as frames with a hole round them. The same flow as 3D (sheets, the model in grey already moving, the paint): only this last step differs.

    forge.py sprites art/hana.glb --clips Idle,Run --views side --cell 288 --out art/2d/hana

One sheet .png per clip and ONE .json: every cell the same size, the feet on the same dot in all of them (so nothing trembles), fps, loop, the speed of the ground under the feet (move it at that speed and they do not slide),
and the frames as Phaser (load.multiatlas) and PixiJS read them. The dark line is drawn on the screen's own dots, so it is as thick as asked whatever the model's is. Pillow and numpy.
"""
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from . import look, rays, view

YAW = {'down': 0, 'down-right': -45, 'right': -90, 'up-right': -135, 'up': 180, 'up-left': 135, 'left': 90, 'down-left': 45}          # where the figure looks on the screen
SETS = {'side': ['right', 'left'], '4': ['down', 'left', 'right', 'up'], '8': list(YAW), 'front': ['down'], 'back': ['up']}
MIRROR = {'left': 'right', 'up-left': 'up-right', 'down-left': 'down-right'}
INK = (29, 22, 34)


def directions(said):
    out = []
    for w in (x.strip() for x in said.split(',') if x.strip()):
        got = SETS.get(w) or ([w] if w in YAW else None)
        if not got: raise SystemExit(f'there is no view {w!r}: ' + ', '.join([*SETS, *YAW]))
        out += [g for g in got if g not in out]
    return out


class Model:
    """The pieces of a file as arrays, with who moves each corner."""
    def __init__(self, path, only=()):
        found = look.load(path, (lambda n: n.startswith(only)) if only else None)
        self.parts = [s for s in found if not s.hull]                           # its own line is thrown away: the line is drawn afterwards, on the dots
        if not self.parts: raise SystemExit(f'{path}: nothing to draw' + (' with those names' if only else ''))
        self.nets = [view.nets(s)[0] for s in self.parts]
        self.skin = []
        for s in self.parts:
            if not s.skin: self.skin.append(None); continue
            wide = max(len(w) for w in s.skin); j = np.zeros((len(s.skin), wide), np.int64); w = np.zeros((len(s.skin), wide))
            for i, ws in enumerate(s.skin):
                for k, (a, b) in enumerate(ws): j[i, k], w[i, k] = a, b
            self.skin.append((j, w))
        self.rest = [(n.v, n.n) for n in self.nets]

    def pose(self, palette=None, shift=(0., 0., 0.)):
        """palette: (bones, 4, 4). Puts the nets where the bones are now."""
        for net, skin, (v, n) in zip(self.nets, self.skin, self.rest):
            if palette is None or skin is None: net.v, net.n = v - shift, n; continue
            j, w = skin; m = (palette[j] * w[..., None, None]).sum(1)
            net.v = np.einsum('nij,nj->ni', m[:, :3, :3], v) + m[:, :3, 3] - shift; net.n = view._unit(np.einsum('nij,nj->ni', m[:, :3, :3], n))
        return self.nets


def symmetrical(model):
    """Is the right side of it the mirror of the left? Only then may one side be drawn by turning the other round."""
    v = np.concatenate([x[0] for x in model.rest]); c = np.concatenate([n.tone for n in model.nets]); take = np.linspace(0, len(v) - 1, min(len(v), 1500)).astype(int); good = 0
    for i in take:
        m = v[i] * (-1, 1, 1); near = (np.abs(v - m) < .02).all(1)
        good += bool(near.any() and (np.abs(c[near] - c[i]).max(1) < .15).any())
    return good / len(take) > .97


def _disc(r): n = int(math.ceil(r)); return [(x, y) for y in range(-n, n + 1) for x in range(-n, n + 1) if x * x + y * y <= r * r + .25]


def _spread(a, r, low):
    """Each dot takes the greatest of those within r of it: row by row, with the width the circle has there."""
    n = int(math.floor(r + .5)); h, w = a.shape; p = np.pad(a, n, constant_values=low); wide = [p[:, n:n + w]]
    for x in range(1, n + 1): wide.append(np.maximum(wide[-1], np.maximum(p[:, n - x:n - x + w], p[:, n + x:n + x + w])))
    out = a.copy()
    for y in range(-n, n + 1):
        x = int(math.sqrt(max(0., r * r + .25 - y * y))); np.maximum(out, wide[x][n + y:n + y + h], out=out)
    return out


def shot(model, yaw, ahead, pitch, cell, frame, line, cel, clay, pixel, ink):
    """One frame: (high, wide, 4) bytes, its colour apart from its hole."""
    fine = 4 if pixel else 3; sun = (.35 * ahead, .6, .72)            # the light comes from ahead of who looks sideways: the face is never the shaded side
    light, there, deep = view.draw(model, yaw, pitch, cell, frame, clay, fine=fine, cel=cel, shadow=False, raw=True, sun=sun)
    if not cel: light = light / (1 + .18 * light)
    rgb = np.where(there[..., None], view._seen(light), 0.); dark = np.array(ink) / 255
    if line:
        near = np.where(there, deep, -1e9); r = line * fine
        outer = (_spread(there.astype(np.float32), r, 0) > 0) & ~there
        inner = there & (_spread(near, max(1., r * .55), -1e9) - near > .045) if not pixel else np.zeros_like(there)          # where one thing passes in front of another
        rgb[outer | inner] = dark; there = there | outer
    h, w = there.shape[0] // fine, there.shape[1] // fine
    cover = there.reshape(h, fine, w, fine).mean((1, 3)); colour = (rgb * there[..., None]).reshape(h, fine, w, fine, 3).mean((1, 3)) / np.maximum(cover, 1e-6)[..., None]
    if pixel: cover = (cover >= .5).astype(float)
    return (np.dstack([colour * (cover > 0)[..., None], cover]) * 255 + .5).astype(np.uint8)


_mine = None


def _begin(path, only):
    global _mine
    _mine = Model(path, only)


def _one(job):
    palette, shift, yaw, ahead, how = job
    _mine.pose(palette, shift)
    return shot(_mine.nets, yaw, ahead, *how)


def _moves(path, clips):
    """The clips asked for, as moments: {clip: (seconds, rig)}; a file with no bones has none."""
    from .glb import Glb
    if not Glb(path).doc.get('skins'):
        if clips: raise SystemExit(f'{path} has no bones, so it has no clips: leave --clips out')
        return None, []
    from .rig import Rig
    rig = Rig(path); want = clips or list(rig.clips)
    for c in want:
        if c not in rig.clips: raise SystemExit(f'there is no clip {c!r}: ' + ', '.join(rig.clips))
    return rig, want


def ground_speed(rig, clip):
    """How fast the ground goes by under its planted feet, in metres a second: moved at this speed, they do not slide."""
    L = rig.length(clip)
    if not L: return 0.
    n = 96; worlds = [rig.world(clip, L * k / n) for k in range(n)]; feet = []
    for s in 'lr':
        i = next((b for role in ('toe', 'foot') if (b := _bone(rig, role, s)) is not None), None)
        if i is not None: feet.append(np.array([w[i][12:15] for w in worlds]))
    got = []
    for p in feet:
        down = p[:, 1] < p[:, 1].min() + .035; v = (np.roll(p[:, 2], -1) - p[:, 2]) / (L / n)
        got += list(-v[down & np.roll(down, -1)])
    speed = float(np.median(got)) if got else 0.
    return speed if speed > .1 else 0.


def _asked(said):
    """Jump_Land@12/0-0.6: the clip, its own frames a second, and the part of it that is wanted, in seconds."""
    said, _, part = said.partition('/'); name, _, rate = said.partition('@')
    return name, float(rate) if rate else None, tuple(float(x) for x in part.split('-')) if part else None


def _bone(rig, role, side):
    try: i = rig.role(role, side)
    except (SystemExit, KeyError, ValueError): return None
    return i


def make(path, out, clips=(), views='side', pitch=0., cell=256, ppm=None, frames=None, fps=12., line=None, clay=False, pixel=None, only=(), mirror=None, ink=INK, style='forge/style.json', turn=None):
    """Draws the file as frames into the folder `out`. Returns lines that say what was made."""
    import time
    began = time.time(); out = Path(out); out.mkdir(parents=True, exist_ok=True)
    family = json.loads(Path(style).read_text('utf-8')).get('family', 'cel') if Path(style).exists() else 'cel'; cel = family in ('cel', 'toon', 'lowpoly') and not clay
    if pixel: cell, colours = pixel[0], (pixel[1] if len(pixel) > 1 else 24); ppm = None
    asked = [_asked(c) for c in clips]; rates = {n: r for n, r, _ in asked if r}; parts = {n: p for n, _, p in asked if p}
    model = Model(path, only); rig, want = _moves(path, [n for n, _, _ in asked]); ways = directions(views)
    if turn is None: turn = 18. if views == 'side' else 0.              # seen from the side, turned a little to who plays: the face and the eye are seen
    yaws = {d: YAW[d] + (turn if d == 'right' else -turn if d == 'left' else 0) for d in ways}
    if mirror is None: mirror = symmetrical(model)
    real = [d for d in ways if not (mirror and d in MIRROR and MIRROR[d] in ways)]
    # the moments of each clip, and where its corners are then
    takes = []
    if not want: takes.append(('still', 0., True, [(None, np.zeros(3))]))
    for c in want:
        L = rig.length(c); a, b = rig.world(c, 0), rig.world(c, L)
        loop = max(math.dist(a[j][12:15], b[j][12:15]) for j in rig.joints) < .06
        start, end = parts.get(c, (0., L)); end = min(end, L)
        if (start, end) != (0., L): loop = False
        span = end - start; n = frames or max(1, round(span * rates.get(c, fps))) + (0 if loop else 1); hips = _bone(rig, 'hips', None) if L else None
        drift = np.array(b[hips][12:15]) - np.array(a[hips][12:15]) if hips is not None and loop is False else np.zeros(3)
        moments = []
        for k in range(n):
            t = start + span * k / (n if loop else max(1, n - 1)); pal = np.array(rig.palette(w=rig.world(c, t))).reshape(-1, 4, 4).transpose(0, 2, 1)
            moments.append((pal, drift * (t / L if L else 0) * (1, 0, 1)))
        takes.append((c, span, loop, moments))
    # one box for all of them, the spot between the feet in the same place of it
    half, low, high = 0., 0., 0.
    for _, _, _, moments in takes:
        for pal, shift in moments:
            p = np.concatenate([n.v for n in model.pose(pal, shift)])
            for d in real:
                right, up, _ = rays.eye(yaws[d], pitch); x, y = p @ right, p @ up
                half, low, high = max(half, float(np.abs(x).max())), min(low, float(y.min())), max(high, float(y.max()))
    if line is None: line = 1. if pixel else round(max(1.2, cell / 140), 1) if family in ('cel', 'toon') else 0.
    margin = int(math.ceil(line)) + 1
    k = ppm or (cell - 2 * margin) / max(high - low, 1e-6)
    above, below, side = int(math.ceil(high * k)) + margin, int(math.ceil(-low * k)) + margin, int(math.ceil(half * k)) + margin
    W, H = 2 * side, above + below
    frame = (-side / k, -below / k, side / k, above / k); how = (pitch, H, frame, line, cel, clay, bool(pixel), ink)
    jobs = [(pal, shift, yaws[d], 1 if d.endswith('right') else -1, how) for _, _, _, moments in takes for d in real for pal, shift in moments]
    many = min(6, os.cpu_count() or 1, len(jobs))
    if many > 1:
        with ProcessPoolExecutor(many, initializer=_begin, initargs=(str(path), only)) as pool: shots = list(pool.map(_one, jobs))
    else:
        _begin(str(path), only); shots = [_one(j) for j in jobs]
    if pixel:                                                     # one palette for every frame of every clip
        solid = np.concatenate([s[s[..., 3] > 0][:, :3] for s in shots]); palette = Image.fromarray(solid[None], 'RGB').quantize(colours)
        shots = [np.dstack([np.asarray(Image.fromarray(s[..., :3], 'RGB').quantize(palette=palette, dither=Image.Dither.NONE).convert('RGB')) * (s[..., 3:] > 0), s[..., 3]]) for s in shots]
    textures, animations, told, lines, at = [], {}, {}, [], 0
    for c, L, loop, moments in takes:
        n = len(moments); cols = max(1, min(n, 4096 // W)); rows = math.ceil(n / cols)
        sheet = Image.new('RGBA', (cols * W, rows * len(real) * H)); cells = []
        for r, d in enumerate(real):
            names = []
            for i in range(n):
                x, y = (i % cols) * W, (r * rows + i // cols) * H; sheet.paste(Image.fromarray(shots[at], 'RGBA'), (x, y)); at += 1
                name = f'{c}/{d}/{i:02d}'; names.append(name); foot = {'x': side / W, 'y': above / H}
                cells.append({'filename': name, 'frame': {'x': x, 'y': y, 'w': W, 'h': H}, 'rotated': False, 'trimmed': False, 'sourceSize': {'w': W, 'h': H}, 'spriteSourceSize': {'x': 0, 'y': 0, 'w': W, 'h': H}, 'anchor': foot, 'pivot': foot})
            animations[f'{c}/{d}'] = names
        file = f'{c}.png'; sheet.save(out / file, optimize=True); textures.append({'image': file, 'size': {'w': sheet.width, 'h': sheet.height}, 'scale': 1, 'frames': cells})
        speed = ground_speed(rig, c) if rig and L else 0.
        told[c] = {'image': file, 'frames': n, 'fps': round(n / L, 3) if L and loop else round((n - 1) / L, 3) if L else 0, 'loop': loop, 'seconds': round(L, 3), 'columns': cols, 'groundSpeed': round(speed * k, 1),
                   'directions': {d: {'row': real.index(d) * rows} if d in real else {'flip': MIRROR[d]} for d in ways}}
        lines.append(f'  {out / file}: {n} frames x {len(real)} directions, {sheet.width} x {sheet.height}, {(out / file).stat().st_size // 1024} KB' + (f', ground {speed * k:.0f} dots/s' if speed else ''))
    name = Path(path).stem
    (out / f'{name}.json').write_text(json.dumps({'meta': {'app': 'game-forge', 'cell': [W, H], 'feet': [side, above], 'pixelsPerMetre': round(k, 2), 'line': line, 'grey': bool(clay), 'mirrored': [d for d in ways if d not in real]},
                                                 'clips': told, 'animations': animations, 'textures': textures}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    lines.append(f'  {out / (name + ".json")}: cells {W} x {H}, feet at {side},{above}, {k:.1f} dots a metre, line {line}' + (f'; {", ".join(d for d in ways if d not in real)}: turn the other side round' if len(real) < len(ways) else ('; not symmetrical: every side drawn' if len(ways) > 1 and not mirror else '')))
    lines.append(f'  {len(jobs)} frames in {time.time() - began:.1f} s. LOOK at them large and moving: a frame that trembles, a foot that slides, a line too thin')
    return lines
