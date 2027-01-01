"""
The paint that comes out of the shape. A sheet stretched over a thing carries the painter's own light and slides where the shape differs; here nothing is
stretched: the sheet gives three or four tones, and WHERE each one goes is read from the relief that was baked (dense.py): dark and dull in the hollows,
bare and polished on the edges, dust on what looks up, dirt from the ground. That is how real things grow old, and so it is believed at once.

    from forge import finish
    f = finish.Finish('out/bake')                                                   # what dense.bake left there
    f.matter('sack', 'leather', ('#5b4029', '#241710', '#9c7850'))                   # its tone, that of the hollows, that of the edges
    f.matter('buckle', 'iron', ('#4a4a4c', '#3a2014', '#9a9a98'))
    f.climb('#3a3026', .06)                                                          # dirt from the ground up, in metres
    f.settle('#8a8272', .25)                                                         # dust on what looks up
    f.save('out/sack')                                                               # sack_colour.png, sack_normal.png, sack_worn.png (hollows, roughness, metal)

Only numpy is needed. Metres, y up. Every size here is that of the real thing: a thread is a millimetre on a giant too.
"""
import json
import struct
import zlib
from pathlib import Path
import numpy as np

F = np.float32
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
_T = np.random.default_rng(7).random((64, 64, 64)).astype(F)


def tone(c):
    return np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)], F) if isinstance(c, str) else np.asarray(c, F)


def noise(p, size_):
    """Between -1 and 1, smooth, with lumps of that size (metres). p: (n, 3)."""
    q = p / size_; i = np.floor(q); t = q - i; t = t * t * (3 - 2 * t); i = i.astype(np.int32) & 63; j = (i + 1) & 63
    (a, b, c), (d, e, g), (u, v, w) = i.T, j.T, t.T
    low = (_T[a, b, c] * (1 - u) + _T[d, b, c] * u) * (1 - v) + (_T[a, e, c] * (1 - u) + _T[d, e, c] * u) * v
    top = (_T[a, b, g] * (1 - u) + _T[d, b, g] * u) * (1 - v) + (_T[a, e, g] * (1 - u) + _T[d, e, g] * u) * v
    return (low * (1 - w) + top * w) * 2 - 1


def clouds(p, size_, many=4, half=.5):
    """The same with smaller lumps on the larger ones."""
    out, k, all_ = 0., 1., 0.
    for i in range(many): out = out + k * noise(p + i * .0173, size_ / 2 ** i); all_ += k; k *= half
    return out / all_ * 1.6


def soft(a, r):
    """Blurred by about r dots: three boxes, one after another."""
    r = max(1, int(round(r)))
    for axis in (0, 1, 0, 1, 0, 1):
        b = np.cumsum(np.pad(a, [(r + 1, r) if k == axis else (0, 0) for k in range(a.ndim)], mode='edge'), axis, dtype=np.float64); n = a.shape[axis]
        a = ((np.take(b, range(2 * r + 1, 2 * r + 1 + n), axis) - np.take(b, range(n), axis)) / (2 * r + 1)).astype(F)
    return a


def near(p, way, piece, value, wide, times=6):
    """The mean of a value over what lies within about that many metres on the same side of the same piece: in space and not in the picture, so no border of it is ever seen."""
    g = np.random.default_rng(5); out = np.zeros(len(p), np.float64); low = p.min(0) if len(p) else 0
    for _ in range(times):
        d = g.normal(size=3); c = np.floor((p - low) / wide + g.random(3)).astype(np.int64); key = (((c[:, 0] << 18 | c[:, 1]) << 18 | c[:, 2]) << 9 | piece.astype(np.int64) & 255) << 1 | (way @ d > 0); _, at = np.unique(key, return_inverse=True); at = at.ravel(); out += (np.bincount(at, value) / np.bincount(at))[at]
    return (out / times).astype(F)


def png(path, a):
    """a: (high, wide, 3) from 0 to 1, row 0 at the top."""
    a = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); h, w = a.shape[:2]; raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes()
    part = lambda k, d: struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + part(b'IDAT', zlib.compress(raw, 6)) + part(b'IEND', b''))


# What each matter does: how much its tone wanders, how dark the hollows and how bare the edges get, how dull it is (flat, in hollows, on edges) and whether it is metal.
MATTERS = {
    'leather':  dict(wander=.16, hollow=.80, edge=.60, dull=(.56, .80, .38), metal=0.),
    'oilcloth': dict(wander=.15, hollow=.80, edge=.30, dull=(.50, .78, .42), metal=0.),
    'cloth':    dict(wander=.14, hollow=.65, edge=.28, dull=(.90, .95, .84), metal=0.),
    'wool':     dict(wander=.16, hollow=.70, edge=.25, dull=(.95, .97, .90), metal=0.),
    'iron':     dict(wander=.14, hollow=.75, edge=.70, dull=(.52, .85, .28), metal=1.),
    'brass':    dict(wander=.10, hollow=.85, edge=.75, dull=(.40, .75, .22), metal=1.),
    'wood':     dict(wander=.16, hollow=.75, edge=.40, dull=(.70, .88, .50), metal=0.),
    'bone':     dict(wander=.10, hollow=.80, edge=.30, dull=(.55, .80, .40), metal=0.),
    'stone':    dict(wander=.18, hollow=.65, edge=.45, dull=(.88, .95, .78), metal=0.),
}


class Finish:
    def __init__(self, folder):
        at = Path(folder); read = lambda n: np.load(at / f'{n}.npy')
        self.place, self.way, self.lean, self.shade, self.piece = (read(n) for n in ('place', 'way', 'lean', 'shade', 'piece'))
        self.names = {int(k): v for k, v in json.loads((at / 'pieces.json').read_text(encoding='utf8')).items()}; n = self.piece.shape[0]; self.n = n
        self.on = self.piece > 0; self.colour = np.full((n, n, 3), .5, F); self.rough = np.full((n, n), .8, F); self.metal = np.zeros((n, n), F); self.high = np.zeros((n, n), F); self.dot = np.ones((n, n), F)
        d = np.linalg.norm(np.diff(self.place, axis=1, append=self.place[:, -1:]), axis=-1); same = np.diff(self.piece, axis=1, append=self.piece[:, -1:]) == 0
        for i in self.names:
            m = (self.piece == i) & same & (d > 0)
            if m.any(): self.dot[self.piece == i] = np.median(d[m])                      # metres that one dot takes
        self._bend()

    def _bend(self):
        """Hollows and edges, 0 to 1, from how the relief opens and closes: fine ones (2 mm) and broad ones (a centimetre)."""
        self.hollow, self.edge = np.zeros_like(self.rough), np.zeros_like(self.rough); mm = np.median(self.dot[self.on]) * 1000 if self.on.any() else 1.
        turn = self.turn = sum(self._along(self.lean[..., k], 1 - k) for k in (0, 1)) / self.dot; self.creases, self.rims = np.zeros_like(self.rough), np.zeros_like(self.rough)
        for wide, part in ((2., .6), (10., .7)):
            open_ = np.zeros_like(self.rough); open_[self.on] = np.clip(near(self.place[self.on], self.way[self.on], self.piece[self.on], turn[self.on], max(wide, 2 * mm) / 1000 * 1.4) * max(wide, 2 * mm) / 1000 * 1.1, -2, 2)
            self.edge += np.clip(open_, 0, 1) * part; self.hollow += np.clip(-open_, 0, 1) * part
            if wide < 5: self.rims, self.creases = np.clip(open_, 0, 1) * self.on, np.clip(-open_, 0, 1) * self.on
        self.hollow = np.clip(self.hollow + (1 - self.shade) * .8, 0, 1) * self.on; self.edge = np.clip(self.edge, 0, 1) * self.on

    def _along(self, a, axis):
        """How much a value grows from dot to dot, asked only of neighbours that are neighbours on the thing too: beyond a border of the picture another place begins."""
        gone = np.zeros(a.shape, F); many = np.zeros(a.shape, F); cut = lambda s: tuple(s if k == axis else slice(None) for k in (0, 1)); one, two = cut(slice(None, -1)), cut(slice(1, None)); ok = (self.piece[one] == self.piece[two]) & self.on[one] & (np.linalg.norm(self.place[one] - self.place[two], axis=-1) < 4 * self.dot[one]); d = np.where(ok, a[two] - a[one], 0)
        for s in (one, two): gone[s] += d; many[s] += ok
        return gone / np.maximum(many, 1)

    def of(self, pieces=None):
        """Where the pieces are whose names begin so; all of them without a name."""
        if pieces is None: return self.on
        who = (pieces,) if isinstance(pieces, str) else tuple(pieces); ids = [i for i, v in self.names.items() if v['name'].startswith(who)]
        if not ids: raise SystemExit(f'no piece begins with {who}: there are ' + ', '.join(v['name'] for v in self.names.values()))
        return np.isin(self.piece, ids)

    def mix(self, m, t, k):
        """Lays a tone over what is there, as much as k says (0 to 1, one for each dot of m)."""
        self.colour[m] += (tone(t) - self.colour[m]) * np.clip(k, 0, 1)[:, None]

    def matter(self, pieces, kind, tones, seed=0, age=1., grain=1., thread=.0012, metal=None):
        """tones: itself, its hollows, its edges. age: 0 new, 1 used, 2 very worn. thread: how wide one is, in metres.
        tones: those to PAINT (forge tones ... --light), not those read from the sheet. metal: another share of it than the matter has: .5 where the game gives metal nothing to mirror."""
        m, k = self.of(pieces), dict(MATTERS[kind]); k['metal'] = k['metal'] if metal is None else metal; p = self.place[m] + seed * .37; hollow, edge, dot_ = self.hollow[m], self.edge[m], float(np.median(self.dot[m])); base, deep, bare = map(tone, tones)
        broad, mid, fine = clouds(p, .14), clouds(p, .03), clouds(p, .006, 3); seen = lambda size_: float(np.clip(size_ / dot_ / 2 - .5, 0, 1))      # what is finer than two dots is not drawn: it would only be dirt
        self.colour[m] = base * (1 + k['wander'] * (broad + .6 * mid + .5 * fine))[:, None]; self.metal[m] = k['metal']; flat, low, bright = k['dull']
        h = np.zeros(len(p), F); rough = flat + .07 * mid + .05 * fine; touched = np.clip(edge * (.55 + .8 * np.clip(mid + .5, 0, 1)) * age, 0, 1)
        if kind in ('leather', 'oilcloth'):
            crack = np.clip(1 - np.abs(clouds(p, .011, 3)) * 8, 0, 1) * step(.0, .25, clouds(p + 9, .0075, 2)) * step(-.05, .4, clouds(p + 3, .06, 3) + edge * .8) * min(1.5, age) * seen(.0016)      # broken into short ones: whole, they close into cells and are read as veins
            pores = np.clip(1 - np.abs(noise(p, .0022)) * 3.5, 0, 1) * seen(.0022) if kind == 'leather' else 0.
            h += -.00028 * crack - .00006 * pores * grain + .00012 * fine; self.mix(m, bare if kind == 'oilcloth' else deep, crack * .35); rough = rough + .12 * crack; self.mix(m, bare, .30 * step(.15, .6, clouds(p + 7, .035, 3)) * age)
        elif kind in ('cloth', 'wool'):
            w = self.way[m]; side = np.abs(w[:, 0]) > np.abs(w[:, 2]); u = np.where(side, self.place[m][:, 2], self.place[m][:, 0]); v = np.where(np.abs(w[:, 1]) > .8, self.place[m][:, 2], self.place[m][:, 1])
            shake = .25 * mid + .15 * fine; a, b = np.sin((u / thread + shake) * np.pi), np.sin((v / thread + shake) * np.pi); weave = np.maximum(np.abs(a) * (.5 + .5 * np.sign(a * b)), np.abs(b) * (.5 - .5 * np.sign(a * b))) * seen(thread)
            fuzz = clouds(p, .0035, 3) * seen(.0016); h += .00022 * grain * weave + (.00022 if kind == 'wool' else .00008) * fuzz; self.mix(m, deep, (.30 * (1 - weave) * seen(thread) + .12 * np.clip(fuzz, 0, 1)) * grain)
        elif kind in ('iron', 'brass'):
            pits = step(.25, .7, clouds(p, .004, 3)) * seen(.002); h += .00010 * mid - .00012 * pits; rust = step(.0, 1.1, hollow * 1.1 + .55 * mid + .45 * fine + .25 * broad) * min(1.2, age) * (.6 + .4 * step(-.4, .4, clouds(p, .0025, 2))); self.metal[m] = k['metal'] - .85 * rust * k['metal'] if kind == 'iron' else k['metal'] - .5 * rust * k['metal']
            self.mix(m, deep, rust * .8); self.mix(m, deep * 1.7, rust * .5 * step(-.1, .6, fine)); rough = rough + .3 * rust + .1 * pits; hollow = hollow * .6
        elif kind in ('wood', 'bone'):
            long_ = np.ptp(self.place[m], axis=0); axis = int(np.argmax(long_)); q = self.place[m] * np.where(np.arange(3) == axis, .07, 1.).astype(F); veins = clouds(q + seed, .0045, 3); line = np.clip(1 - np.abs(veins) * 4, 0, 1)
            h += -.00022 * line * grain; self.mix(m, deep, line * (.45 if kind == 'wood' else .2)); rough = rough + .08 * line
        elif kind == 'stone': h += .0006 * mid * grain + .0003 * fine
        self.mix(m, deep, np.clip(hollow * (.75 + .5 * np.clip(broad, 0, 1)) * (.6 + .4 * age), 0, 1) * k['hollow']); self.mix(m, bare, touched * k['edge'])
        self.rough[m] = np.clip(rough + (low - flat) * hollow + (bright - flat) * touched, .12, 1); self.high[m] += h
        return self

    def skin(self, pieces, tone_, blood=(), pale=(), sun=(), hair=(), hair_tone='#2b2019', seed=0, alive=1., dull=.62):
        """
        Living skin, or a hairless hide, out of the SAME relief that its light comes from: warmer and a little darker in the hollows, lighter on what stands out, and nowhere with an edge. tone_: read from the sheet, warm; not greyed, not calmed, not
        darkened afterwards to come nearer a number. blood: [(place, radius in metres, how much)] where it is near the skin: knees, elbows, knuckles, heels, ears; pale: the same for what the sun does not see (the inner side of an arm); sun: for what it
        always sees (neck, forearms, hands); hair: the same for short sparse strokes. Face, eyes, marks and tattoos are drawing: those are painted, and laid with over.lay.
        """
        m = self.of(pieces); p = self.place[m] + seed * .41; way, piece = self.way[m], self.piece[m]; base = tone(tone_); warm = lambda *k: np.clip(base * np.array(k, F), 0, 1); dot_ = float(np.median(self.dot[m])); seen = lambda s: float(np.clip(s / dot_ / 2 - .5, 0, 1))
        round_ = lambda spots: np.clip(sum((k * np.exp(-(np.linalg.norm(self.place[m] - np.asarray(c, F), axis=1) / r) ** 2) for c, r, k in spots), np.zeros(len(p), F)), 0, 1)
        open_ = sum(np.clip(near(self.place[m], way, piece, self.turn[m], w * 1.4) * w * 1.1, -1, 1) * k for w, k in ((.012, 1.6), (.030, 2.2))); low, high = np.clip(-open_, 0, 1), np.clip(open_, 0, 1)
        broad, mid, fine, tiny = clouds(p, .11, 3), clouds(p + 3.1, .028, 3), clouds(p + 7.7, .008, 3) * seen(.004), clouds(p + 1.3, .0032, 2) * seen(.0024)
        self.colour[m] = np.clip(base * (1 + alive * (.045 * broad + .035 * mid + .03 * fine + .03 * tiny))[:, None], 0, 1); self.metal[m] = 0
        self.mix(m, warm(1.08, .82, .80), np.clip(clouds(p + 11, .045, 3), 0, 1) * .40 * alive); self.mix(m, warm(.91, .91, .86), np.clip(clouds(p + 19, .06, 3), 0, 1) * .30 * alive)
        red, white, dark = round_(blood), round_(pale), round_(sun); self.mix(m, warm(1.02, .74, .68), red * .75); self.mix(m, warm(1.13, 1.15, 1.15), white * .6); self.mix(m, warm(.84, .76, .70), dark * .55)
        self.mix(m, warm(.76, .66, .62), low * .36); self.mix(m, warm(1.10, 1.07, 1.05), high * .45)
        if len(hair): s = clouds(p * np.array([1., .33, 1.], F) + 5, .0022, 2); self.mix(m, hair_tone, np.clip((s - .32) * 3.2, 0, 1) * round_(hair) * np.clip(clouds(p + 2, .03) + .8, 0, 1) * .55 * seen(.0022))
        self.rough[m] = np.clip(dull + .06 * mid + .05 * tiny + .10 * low - .07 * high, .3, .95); self.high[m] += .00003 * tiny
        return self

    def worn(self, t, pieces=None, much=.6, rims=1., creases=1., seed=0):
        """What shows where a thing has been bent and rubbed: raw leather, rust, bare thread. It lies where the relief has creases and edges and nowhere else, short and broken. rims, creases: how much
        of each. A net of lines that the relief knows nothing of is read as veins."""
        m = self.of(pieces); p = self.place[m] + seed * .29; k = np.maximum(step(.08, .35, self.rims[m]) * rims, step(.08, .35, self.creases[m]) * creases)
        k = k * step(-.25, .30, clouds(p, .012, 3)) * step(-.45, .25, clouds(p + 5, .07, 3)) * much; self.mix(m, t, k); self.rough[m] += .1 * k
        return self

    def climb(self, t, high, pieces=None, ragged=.4, much=.8):
        """Dirt, mud or wet that comes from the ground (or from the lowest place of those pieces) up to that height, in metres."""
        m = self.of(pieces); p = self.place[m]; y = p[:, 1] - p[:, 1].min(); k = step(high, high * .25, y + high * ragged * clouds(p, .05)) * (.55 + .45 * step(-.2, .5, clouds(p, .008, 3)))
        self.mix(m, t, k * much); self.rough[m] += (.92 - self.rough[m]) * k * much; self.metal[m] *= 1 - k * much
        return self

    def settle(self, t, much=.3, pieces=None, grain=.01):
        """Dust, salt, ash or snow on what looks up, more of it in the hollows."""
        m = self.of(pieces); p = self.place[m]; k = np.clip(self.way[m][:, 1], 0, 1) ** 1.5 * step(-.5, .5, clouds(p, grain, 3) + self.hollow[m] * .8) * much
        self.mix(m, t, k); self.rough[m] += (.95 - self.rough[m]) * k; self.metal[m] *= 1 - k
        return self

    def spot(self, t, where, size_, much=.6, pieces=None, dull=None):
        """A stain round a place (metres): blood, oil, soot, a burn."""
        m = self.of(pieces); p = self.place[m]; d = np.linalg.norm(p - np.asarray(where, F), axis=1); k = step(size_, size_ * .55, d + size_ * .35 * clouds(p, size_ * .6)) * much; self.mix(m, t, k)
        if dull is not None: self.rough[m] += (dull - self.rough[m]) * k
        return self

    def thread(self, t, path, wide=.0012, pieces=None, dash=.005):
        """Stitches that are only paint, along a line of places (n, 3): where a real thread would cost too much."""
        m = self.of(pieces); p, q = self.place[m], np.asarray(path, F); best, along, done = np.full(len(p), 9., F), np.zeros(len(p), F), 0.
        for a, b in zip(q, q[1:]):
            s = b - a; l = float(np.linalg.norm(s)) or 1e-9; u = np.clip((p - a) @ s / l ** 2, 0, 1); d = np.linalg.norm(p - a - u[:, None] * s, axis=1); near = d < best; best = np.where(near, d, best); along = np.where(near, done + u * l, along); done += l
        on = step(wide * 1.2, wide * .5, best); up = np.sin(along / dash * 2 * np.pi) > -.35; self.mix(m, t, on * up * .9); self.high[m] += .0004 * on * up - .0005 * step(wide * 2.2, wide, best) * ~up
        return self

    def bleed(self, a, dots=8):
        """What is beyond the border of each piece is given the colour of the border: seen from afar the picture is shrunk, and the ground would come in."""
        a, on = a.copy(), self.on.copy()
        for _ in range(dots):
            s, n = np.zeros_like(a), np.zeros(on.shape, F)
            for x, y in ((0, 1), (0, -1), (1, 0), (-1, 0)): k = np.roll(on, (x, y), (0, 1)); n += k; s += np.roll(a, (x, y), (0, 1)) * (k[..., None] if a.ndim == 3 else k)
            new = ~on & (n > 0); a[new] = s[new] / (n[new][:, None] if a.ndim == 3 else n[new]); on |= new
        return a

    def save(self, name, strong=1.):
        """Three pictures, and where they are: colour, direction (the baked one and the grain together), and one of hollows, roughness and metal."""
        h = self.bleed(self.high, 3); gx, gy = np.gradient(h, axis=1) / self.dot, np.gradient(h, axis=0) / self.dot; l = self.lean
        n = np.stack([l[..., 0] - gx * strong, l[..., 1] - gy * strong, np.maximum(l[..., 2], .15)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); n = np.where(self.on[..., None], n, np.array([0, 0, 1], F))
        pics = {'colour': self.colour, 'normal': n * .5 + .5, 'worn': np.stack([np.clip(.25 + .75 * self.shade, 0, 1), np.clip(self.rough, .05, 1), np.clip(self.metal, 0, 1)], -1)}; out = {}
        for k, a in pics.items(): out[k] = f'{name}_{k}.png'; png(out[k], self.bleed(a)[::-1])
        return out
