"""
Hair, beards, moustaches, manes, fur: hundreds of narrow locks that follow the fall and end in points, laid in layers from under to over
on a mass that gives the shape. What makes hair look like felt or moss is always one of these, and here each has its place:
  curls with gaps between them, cut out of a sheet      -> strands(): bundles of straight hairs, solid at the root, open only at the tips
  one layer, all of one length                          -> LAYERS: a dark wide one under, the body of it, a few loose thin ones over
  the same length up to its edge                        -> line=: short and thin where the hair begins, long below
  locks that stand where they were put                  -> flow: each one goes on from where it is, along the mass, and then hangs
  every card with the light of its own flat face        -> their normals are those of the mass, hardly bent across the lock
  one tone                                              -> dark at the root and in the layer under, light at the tip
"""
import math
import random

from PIL import Image, ImageDraw, ImageFilter

from .shape import Noise, Part, add, clamp, cross, dot, ease, mix, mul, rgb, size, sub, unit

# every: how far apart the roots are; off: metres over the mass; long, wide: beside the others; tint: how light; stray: how little they obey
LAYERS = (dict(every=.90, off=.0005, long=.95, wide=1.5, tint=.66, stray=.04, across=1),
          dict(every=.95, off=.0028, long=1., wide=1., tint=.88, stray=.08),
          dict(every=1.10, off=.0050, long=.95, wide=.60, tint=1., stray=.15))
KINDS, RAGGED = 8, .115                  # bundles on the picture; the share of it, at the top, where they begin hair by hair


def colours(sheet, box=None):
    """Dark, middle and light of the hair a painter painted: box = (x0, y0, x1, y1), a place of the sheet with hair and nothing else."""
    im = Image.open(sheet).convert('RGB')
    if box: im = im.crop(tuple(map(int, box)))
    if im.width * im.height > 60000: im = im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.NEAREST)      # never averaged: a single pale hair counts
    raw = im.tobytes(); px = sorted((raw[i:i + 3] for i in range(0, len(raw), 3)), key=lambda c: c[0] * .3 + c[1] * .59 + c[2] * .11)
    def band(a, b):
        some = px[int(a * len(px)):max(int(a * len(px)) + 1, int(b * len(px)))]
        return tuple(sum(c[i] for c in some) / len(some) for i in range(3))
    return band(.03, .12), band(.42, .58), band(.90, .98)


def strands(out, tones, hairs=30, split=.42, wave=.0, px=(1024, 512), seed=1):
    """
    The picture all the locks wear: KINDS bundles side by side, root above, tip below. Every bundle begins hair by hair, is then solid, and
    its hairs part towards the tip into a few points. tones = (dark, middle, light), from colours() or as '#rrggbb'. split = from which share of the length it opens;
    wave = how much the hairs wave, as a share of the bundle's width (0 to .15). Saved with the hair's colour under what is clear, so that
    no pale or dark rim appears from afar.
    """
    R, big = random.Random(seed), 3
    dark, mid, light = (tuple(c * 255 for c in rgb(t)) if isinstance(t, str) else tuple(t) for t in tones)
    W, H = px[0] * big, px[1] * big
    ground = tuple(round(x) for x in mix(dark, mid, .6))
    im, mask = Image.new('RGB', (W, H), ground), Image.new('L', (W, H))
    ink, hole = ImageDraw.Draw(im), ImageDraw.Draw(mask)
    wide = W / KINDS
    for k in range(KINDS):
        x0 = (k + .5) * wide
        groups, at = [], -.40
        while at < .39:                                         # the bundle parts into three to five points of different length
            w = R.uniform(.15, .30); w = min(w, .42 - at)
            groups.append((at, at + w, 0.)); at += w
        longest = R.randrange(len(groups))
        groups = [(a, b, 1. if i == longest else R.uniform(.66, .95)) for i, (a, b, _) in enumerate(groups)]
        phase, turns = R.uniform(0, 6.3), R.uniform(.8, 1.6)
        bow = lambda t: wave * math.sin(phase + turns * math.tau * t) * ease(t * 2)

        def line(u, tip, end, t):
            """Where a hair that begins at u goes: straight down, and from the opening on towards the point of its group."""
            f = ease((t / end - split) / (1 - split))
            return x0 + (mix((u,), (tip,), f * .94)[0] + bow(t)) * wide * .98

        def draw(u, tip, end, w, c, start=0., on=True):
            left, right = [], []
            for i in range(19):
                t = start + (end - start) * i / 18
                x, half = line(u, tip, end, t), w / 2 * (1 - clamp((t / end - .55) / .45) ** 1.6) + .35
                left.append((x - half, t * H)); right.append((x + half, t * H))
            ink.polygon(left + right[::-1], fill=tuple(round(clamp(q, 0, 255)) for q in c))
            if on: hole.polygon(left + right[::-1], fill=255)
        for a, b, end in groups:
            tip = (a + b) / 2 * .86 + R.uniform(-.03, .03)
            left = [(line(a - .012, tip, end, max(.03, end * i / 24)), max(.03, end * i / 24) * H) for i in range(25)]
            right = [(line(b + .012, tip, end, max(.03, end * i / 24)), max(.03, end * i / 24) * H) for i in range(25)]
            # What lies between the hairs is more hair, darker: never the air.
            ink.polygon(left + right[::-1], fill=tuple(round(q) for q in mix(dark, mid, .45))); hole.polygon(left + right[::-1], fill=255)
            many = max(4, round(hairs * (b - a) / .8))
            order = [(i / (many - 1), i) for i in range(many)]; R.shuffle(order)
            for n, (s, _) in enumerate(order):
                v = clamp(.12 + .80 * n / many + R.uniform(-.34, .24))
                c = mix(mix(dark, mid, .25), mid, v * 2) if v < .5 else mix(mid, light, v * 2 - 1)
                draw(a + (b - a) * s, tip + R.uniform(-.02, .02), end * R.uniform(.86, 1.), wide * R.uniform(.016, .040), c, R.uniform(0, .05))
        for _ in range(2):                                      # single hairs that leave the bundle a little
            u = R.uniform(-.36, .36)
            draw(u, clamp(u * 1.15 + R.uniform(-.05, .05), -.44, .44), R.uniform(.8, .99), wide * .024, mix(mid, light, R.random()))
    at = 0.                                                     # where it grows a lock begins hair by hair: cut straight, roots in sight look like chips
    while at < W:
        w = wide * R.uniform(.018, .040); hole.polygon([(at - w * .1, -1), (at + w * 1.1, -1), (at + w * R.uniform(.3, .7), R.uniform(.02, RAGGED) * H)], fill=0); at += w * .92
    im, mask = im.resize(px, Image.LANCZOS), mask.resize(px, Image.BOX)
    under = im.filter(ImageFilter.GaussianBlur(6))
    im = Image.composite(im, under, mask.point(lambda v: 255 if v > 40 else 0))
    im.putalpha(mask.point(lambda v: min(255, round(v * 1.2))))
    im.save(out, **({'quality': 88, 'method': 6, 'alpha_quality': 92, 'exact': True} if str(out).lower().endswith('.webp') else {}))
    return str(out)


class Mass:
    """
    What the hair lies on: the skull, a beard's volume, the neck and the shoulders under long hair; one or more pieces, and of those that go
    into each other only the outside. near(place) -> (the nearest place of its surface, the way it looks, how far out of it one is).
    """
    def __init__(self, parts, every=.005):
        self.cell, self.grid, self.spots = .014, {}, []
        each = []
        for p in parts if isinstance(parts, (list, tuple)) else [parts]:
            N, some = p.facing_as or p.normals(), []
            for a, b, c in p.f:
                A, B, C = p.v[a], p.v[b], p.v[c]
                n = max(1, math.ceil(max(size(sub(A, B)), size(sub(B, C)), size(sub(C, A))) / every))
                for i in range(n):
                    for j in range(n - i):
                        u, v = (i + 1 / 3) / n, (j + 1 / 3) / n; w = 1 - u - v
                        some.append((tuple(A[k] * u + B[k] * v + C[k] * w for k in range(3)), unit(tuple(N[a][k] * u + N[b][k] * v + N[c][k] * w for k in range(3)))))
            each.append(some)
        if len(each) > 1:
            alone = [Mass._of(some) for some in each]
            each = [[s for s in some if all(m is alone[i] or (lambda g: g is None or g[2] > -.0008)(m.near(s[0], .03)) for m in alone)] for i, some in enumerate(each)]
        for some in each: self._add(some)

    @classmethod
    def _of(cls, some):
        m = cls.__new__(cls); m.cell, m.grid, m.spots = .014, {}, []
        m._add(some)
        return m

    def _add(self, some):
        for s in some: self.grid.setdefault(tuple(math.floor(x / self.cell) for x in s[0]), []).append(s)
        self.spots += some

    def near(self, p, reach=.045):
        i, j, k = (math.floor(x / self.cell) for x in p)
        best, found = None, []
        for r in range(math.ceil(reach / self.cell) + 1):
            if best is not None and (r - 1) * self.cell > best + .005: break
            for a in range(i - r, i + r + 1):
                for b in range(j - r, j + r + 1):
                    for c in range(k - r, k + r + 1) if r in (abs(a - i), abs(b - j)) else {k - r, k + r}:
                        for s in self.grid.get((a, b, c), ()):
                            d = size(sub(s[0], p))
                            if d <= reach:
                                found.append((d, s)); best = d if best is None or d < best else best
        if best is None: return None
        q, n, total = [0.] * 3, [0.] * 3, 0.
        for d, (a, b) in found:
            if d > best + .007: continue
            w = math.exp(-(d - best) / .002); total += w
            for x in range(3): q[x] += a[x] * w; n[x] += b[x] * w
        q, n = tuple(x / total for x in q), unit(n)
        return q, n, dot(sub(p, q), n)

    def roots(self, where, every=.007, seed=1):
        """Places of the surface spread evenly, where where(place, way it looks) says so. every: metres, or a function of the place."""
        R, some = random.Random(seed), [s for s in self.spots if where(*s)]
        R.shuffle(some)
        far = every if callable(every) else lambda p: every
        grid, out, cell = {}, [], max(.002, min(far(s[0]) for s in some[:200])) if some else 1.
        for p, n in some:
            d = far(p); k = tuple(math.floor(x / cell) for x in p); r = math.ceil(d / cell)
            if any(size(sub(p, q)) < d for a in range(-r, r + 1) for b in range(-r, r + 1) for c in range(-r, r + 1) for q in grid.get((k[0] + a, k[1] + b, k[2] + c), ())): continue
            grid.setdefault(k, []).append(p); out.append((p, n))
        return out


def down(p, n): return (0., -1., 0.)


def beside(p, line):
    """How far a place is from a line of points; the line of one side serves for both."""
    best = 1e9
    for q in (p, (-p[0], p[1], p[2])):
        for a, b in zip(line, line[1:]):
            ab = sub(b, a); c = add(a, mul(ab, clamp(dot(sub(q, a), ab) / max(1e-12, dot(ab, ab)))))
            best = min(best, size(sub(q, c)))
    return best


def grow(name, mass, where, long_, picture, flow=down, line=None, short=.30, reach=.030, every=.0105, wide=.0085, layers=LAYERS, weight=.55, wave=.22, hug=.75, root=.62, steps=5, across=2, seed=1, bones=('head',), keep=None):
    """
    Hair on a mass, one Part. All in metres.
      where    (place, way it looks) -> whether hair is rooted there
      every    metres between one root and the next, or a function of the place: closer along an upper edge that no other hair covers (under a
               lip, at a parting), or the mass is seen between them
      long_    how long the locks are: a number, or a function of the root. Measure it on the sheet, at the edge, in the middle and at the end
      picture  what strands() wrote
      flow     (place, way the mass looks) -> which way it is combed there: a beard down and a little inwards, a moustache sideways and down,
               long hair away from its parting and back. It is laid flat on the mass by itself
      line     points along the edge where the hair begins (cheek, forehead; one side serves for both): there the locks are 'short' of their
               length, thin and close to the skin, and reach their whole length 'reach' further in
      weight   how soon they give in to gravity, 0 to 1; wave = how much whole groups of locks sway together; hug = how close they follow the
               mass, 0 to 1 (long hair that only falls: .3)
      keep     (place) -> place: a last word on where no lock may go (the mouth, the eyes)
    Gives about 2 * across * steps faces for each lock; fewer roots (every) for the light version, never fewer layers.
    """
    mass = mass if isinstance(mass, Mass) else Mass(mass)
    R, sway = random.Random(seed), Noise(seed + 5)
    how = long_ if callable(long_) else lambda p: long_
    v, f, uv, shade, facing = [], [], [], [], []
    far = every if callable(every) else lambda p: every
    for number, L in enumerate(layers):
        wide_ = L.get('across', across)
        near_edge = lambda p: ease(beside(p, line) / reach) if line else 1.
        gap = lambda p, L=L: far(p) * L['every'] * (.45 + .55 * near_edge(p))           # where they are short and thin there are more of them
        spots = mass.roots(where, gap, seed * 31 + number)
        for p, n in sorted(spots, key=lambda s: s[0][1]):
            k = near_edge(p)
            length = how(p) * L['long'] * (short + (1 - short) * k) * R.uniform(.82, 1.12)
            half = wide / 2 * L['wide'] * (.24 + .76 * k) * R.uniform(.8, 1.2)
            own, off = R.gauss(0, L['stray']), L['off'] * (.35 + .65 * k)
            own_steps = steps if k > .5 else max(2, steps - 2)
            bent = clamp(math.log(.007 / max(.008, length)) / math.log(1 / own_steps), 1., 2.)
            place = [(i / own_steps) ** bent for i in range(own_steps + 1)]      # short steps at the root, where they have to come out of the mass
            at, rows, going = add(p, mul(n, .55 * off if number else -.0002)), [], None      # the ragged beginning is in sight: rooted inside the mass it would be cut straight by it
            for i in range(own_steps + 1):
                t = place[i]
                rows.append((at, n))
                if i == own_steps: break
                want = unit(add(unit(flow(at, n)), (0., -weight * t, 0.))); into = dot(want, n)
                lie = ease(n[1] / .30)                               # on what looks up they lie, whatever they weigh
                # Never into the mass; but where the mass ends or draws back under them, the locks let go of it and hang.
                want = unit(sub(want, mul(n, into * (1. if into < 0 else max(lie, hug * (1 - t) * .7)))))
                side = cross(want, n); turn = own + wave * sway(mul(p, 34.)) + wave * .5 * sway(add(mul(at, 46.), (9., 0., 0.)))
                want = unit(add(want, mul(side, math.tan(clamp(turn, -1., 1.)))))
                going = unit(mix(going, want, .55)) if going else want
                before, h = n, length * (place[i + 1] - t); at = add(at, mul(going, h))
                over = off + L['stray'] * .050 * t * t * (k if line else 1.)
                got = mass.near(at)
                if got:
                    q, n, d = got
                    over += h * size(sub(n, before)) / 7                 # between two places a lock is straight, and the mass is round
                    if d < over: at = add(at, mul(n, over - d))
                    elif d < .03 and n[1] > -.35: at = add(at, mul(n, (over - d) * max(lie, hug * (1 - .7 * t))))
                if keep: at = keep(at)
            base, kind, flip, pale, tilt = len(v), R.randrange(KINDS), R.random() < .5, L['tint'] * R.uniform(.88, 1.06), R.gauss(0, .10)
            some = .26 + .34 * k; part_ = .05 + (.90 - some) * R.random()          # a lock wears part of a bundle: one point or two, not a broom
            rag = clamp(.006 / max(1e-6, length), .02, .25)                         # a few millimetres, however long the lock
            for i, (q, n) in enumerate(rows):
                t = place[i]
                along = unit(sub(rows[min(own_steps, i + 1)][0], rows[max(0, i - 1)][0]))
                face = unit(sub(n, mul(along, dot(n, along)))); side = cross(along, face)
                lit = unit((n[0], max(n[1], -.10), n[2] if abs(n[0]) + abs(n[2]) > .05 else .3))      # hanging hair is never lit as an underside: its ends would be black
                w = half * (.50 + .50 * ease(t / .14) if t < .14 else 1 - .66 * ease((t - .35) / .65))
                light = pale * mix((.9,), (root + (1 - root) * ease(t / .5),), k)[0]
                for j in range(wide_ + 1):
                    s = 1 - 2 * j / wide_
                    v.append(add(q, add(mul(side, s * w), mul(face, -.30 * w * s * s))))
                    facing.append(unit(add(add(lit, (0, .10, 0)), mul(side, s * .32 + tilt))))
                    shade.append((min(1., light),) * 3)
                    x = (kind + part_ + some * ((wide_ - j) if flip else j) / wide_) / KINDS
                    uv.append((x, .006 + .988 * (RAGGED * t / rag if t < rag else RAGGED + (1 - RAGGED) * (t - rag) / (1 - rag))))
            for i in range(own_steps):
                for j in range(wide_):
                    a, b, c, d = (base + (i + y) * (wide_ + 1) + j + x for y in (0, 1) for x in (0, 1))
                    f += [(a, c, b), (b, c, d)]
    if not f: raise SystemExit(f'{name}: no hair is rooted anywhere: does where() say yes to some place of the mass?')
    part = Part(name, v, f, '#ffffff').set(crease=85, cut=.38, rough=.62, image=str(picture), bones=list(bones))
    part.uv, part.shade, part.facing_as = [tuple(uv[i] for i in t) for t in f], shade, facing
    return part
