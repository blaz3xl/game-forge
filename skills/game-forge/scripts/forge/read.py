"""
The numbers that the top of a person's build.py asks for, taken off the sheets and not guessed: where the head begins and ends, its middle line, eyes, brows, mouth, the tones of skin and hair, and from the turnaround top, chin, soles and middle.
What no program knows (collar, belt, hem, boots) is read by eye on a ruled picture of the same figure, whose numbers are dots of the sheet.
"""
import numpy as np
from PIL import Image, ImageDraw

from . import cel, sheet

_hex = lambda c: '#' + ''.join(f'{int(v):02x}' for v in c)


def _front(path):
    """The first figure of a sheet, its box, and where there is something and not only ground."""
    boxes, _, im = sheet.figures(path)
    if not boxes: raise SystemExit(f'{path}: no figure is seen on it')
    a, t, b, u = boxes[0]; on = np.asarray(sheet.mask(im)[0]) > 127; alone = np.zeros_like(on); alone[t:u, a:b] = on[t:u, a:b]; return np.asarray(im, float), boxes[0], alone


def _commonest(a, where):
    """The tone of which there is most there."""
    c = a[where].astype(int) // 8; keys, back, many = np.unique(c @ (1024, 32, 1), return_inverse=True, return_counts=True); return np.median(a[where][back.ravel() == many.argmax()], axis=0)


def _top(on, box, share):
    """Where the hair begins, without the one lock that stands up: the first row with something in one stretch a sixth as wide as the head. share: how much of the figure is head."""
    a, t, b, u = box; long_ = []
    for row in on[t:t + int((u - t) * share), a:b]: edge = np.flatnonzero(np.diff(np.r_[0, row.astype(int), 0])); long_.append((edge[1::2] - edge[::2]).max(initial=0))
    return t + int(np.argmax(np.array(long_) > max(long_) / 6))


def head(path):
    """The head seen from the front, on its own sheet: a dictionary in dots of the sheet; what was not found is not in it."""
    a, box, on = _front(path); x0, y0, x1, y1 = box; top = _top(on, box, .6); wide, tall = x1 - x0, y1 - top; lum = a @ (.3, .59, .11); cols = np.arange(a.shape[1]); rows = np.arange(a.shape[0])
    mid = (x0 + x1) // 2; near = on & (abs(cols - mid) < .20 * wide) & ((rows > top + .38 * tall) & (rows < top + .72 * tall))[:, None]; skin = _commonest(a, near); own = float(skin @ (.3, .59, .11)); flesh = (abs(a - skin).max(2) < 26) & on
    for _ in range(3):                                                                              # the middle line: that of the skin under the eyes, where hair hides least
        part = flesh & (abs(cols - mid) < .32 * wide) & ((rows > top + .45 * tall) & (rows < top + .66 * tall))[:, None]; got = [(x[0] + x[-1]) / 2 for x in (np.flatnonzero(r) for r in part) if len(x) > .1 * wide]
        if got: mid = int(round(float(np.median(got))))
    half = max(2, int(.012 * wide)); line = lum[:, mid - half:mid + half + 1].min(1) < own * .62; ys = np.flatnonzero(line & (rows > top + .45 * tall) & (rows < y1 - .03 * tall)); out = {'top': top, 'mid': mid, 'skin': _hex(skin)}
    if len(ys):                                                                                     # nose, mouth, chin: below the chin the neck has no line in its middle
        groups = np.split(ys, np.flatnonzero(np.diff(ys) > 2) + 1); out['chin'] = int(groups[-1][0])
    if 'chin' not in out or out['chin'] - top < .45 * tall: out.pop('chin', None); return out
    H = out['chin'] - top; got = cel._read(a, top, out['chin'], mid, out['skin'])
    if 'wide' in got: out.update(eye=(round(mid + got['apart'] * H), round(out['chin'] - got['high'] * H)), eye_wide=round(got['wide'] * H), eye_tall=round(got['tall'] * H))
    if 'mouth' in got and got['mouth_at'] > .04: out.update(mouth=round(out['chin'] - got['mouth_at'] * H), mouth_wide=round(got['mouth'] * H))
    crown = on & (rows < top + .16 * tall)[:, None] & (rows > top + .03 * tall)[:, None]; out['hair'] = _hex(_commonest(a, crown)); return out


def figure(path, like=None):
    """The whole figure seen from the front, on the turnaround. like: the sheet of the head and what `head` said of it: the same head is looked for here, smaller, and its chin with it."""
    a, box, on = _front(path); x0, y0, x1, y1 = box; top = _top(on, box, .14); up = on[top:top + (y1 - top) // 12]; cols = np.arange(a.shape[1]); mid = int(round(np.median([cols[r].mean() for r in up if r.any()]))); out = {'top': top, 'sole': y1, 'mid': mid}
    if like and 'chin' in like[1]:
        big = Image.open(like[0]).convert('RGB'); h = like[1]; H = h['chin'] - h['top']; w = int(.36 * H); face = big.crop((h['mid'] - w, h['top'] + int(.1 * H), h['mid'] + w, h['chin'] + int(.06 * H))); best = (-9., 0, mid)
        for tall in range(int(.11 * (y1 - top)), int(.34 * (y1 - top))):
            k = tall / H; small = np.asarray(face.resize((max(4, round(face.width * k)), max(4, round(face.height * k))), Image.BOX), float); small = small - small.mean((0, 1)); n, m = small.shape[:2]
            for x in range(mid - tall // 8, mid + tall // 8 + 1, max(1, tall // 60)):
                y = top + round(.1 * tall); b = a[y:y + n, x - m // 2:x - m // 2 + m]
                if b.shape == small.shape: b = b - b.mean((0, 1)); s = float((b * small).sum() / (np.linalg.norm(b) * np.linalg.norm(small) + 1e-9)); best = max(best, (s, tall, x))
        if best[0] > .5: out.update(chin=top + best[1], mid=best[2])
    return out


def ruled(path, out, every=50):
    """The first figure twice as large, with a line every so many dots and its number: whoever reads a height off it reads it in dots of the sheet."""
    im = Image.open(path).convert('RGB'); a, t, b, u = _front(path)[1]; a, t, b, u = max(0, a - 50), max(0, t - 12), min(im.width, b + 12), min(im.height, u + 12); k = max(1, round(1600 / (u - t))); big = im.crop((a, t, b, u)).resize(((b - a) * k, (u - t) * k), Image.LANCZOS); d = ImageDraw.Draw(big, 'RGBA')
    for y in range(-(-t // 10) * 10, u, 10): strong = not y % every; d.line((0, (y - t) * k, big.width, (y - t) * k), (200, 0, 60, 170 if strong else 45)); strong and d.text((4, (y - t) * k + 1), str(y), (0, 0, 0))
    for x in range(-(-a // 10) * 10, b, 10): strong = not x % every; d.line(((x - a) * k, 0, (x - a) * k, big.height), (0, 60, 200, 170 if strong else 45)); strong and d.text(((x - a) * k + 3, 2), str(x), (0, 0, 0))
    big.save(out); return out


def person(here):
    """The lines to put at the top of build.py, and the ruled pictures for the rest. here: the folder of the thing."""
    sheets = here / 'sheets'; face, whole = sheets / 'head.png', sheets / 'turnaround.png'; lines = []; h = {}
    if not face.exists() and not whole.exists(): raise SystemExit(f'{sheets}: neither turnaround.png nor head.png is there')
    if face.exists():
        h = head(face); eye = h.get('eye'); lines += [f"CROWN, CHIN, AXIS = {h['top']}, {h.get('chin', '?')}, {h['mid']}", f"EYE, EYE_WIDE, EYE_TALL = {eye or '?'}, {h.get('eye_wide', '?')}, {h.get('eye_tall', '?')}", f"MOUTH, MOUTH_WIDE = {h.get('mouth', '?')}, {h.get('mouth_wide', '?')}", f"SKIN, HAIR = '{h['skin']}', '{h.get('hair', '?')}'"]
    if whole.exists(): f = figure(whole, (face, h) if h else None); lines.insert(0, f"TOP, SOLE, MID, CHIN_T = {f['top']}, {f['sole']}, {f['mid']}, {f.get('chin', '?')}")
    seen = [str(ruled(p, here / f'{p.stem}.ruled.png')) for p in (whole, face) if p.exists()]
    return lines + ['# by eye, on the ruled pictures (their numbers are dots of the sheet): ' + ' and '.join(seen), '# there too whatever says ?, and one look at the numbers above']
