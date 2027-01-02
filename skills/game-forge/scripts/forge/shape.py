"""
Shapes. Every builder returns a Part: metres, y up, facing +z, so the character's own left is +x (as glTF has it).
A Part is a named piece of the finished thing: face, eye_l, lock_03, vest, cape, strip_07... Nothing is ever one lump, because a
piece with a name can be corrected, repainted, weighed on its bones and compared without touching the rest.
"""
import math
import random

TAU = math.tau
CLAY = '#b7aea2'


def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def size(a): return math.sqrt(dot(a, a))
def unit(a):
    n = size(a)
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-12 else (0., 0., 0.)
def mix(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))
def clamp(x, lo=0., hi=1.): return lo if x < lo else hi if x > hi else x
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)


def rgb(tone):
    """'#rrggbb' or three numbers 0..1, both as the eye sees them (sRGB)."""
    if isinstance(tone, str):
        t = tone.lstrip('#')
        return tuple(int(t[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple(tone)


def curve(points, steps):
    """A smooth line through the points (Catmull-Rom). A point may carry any number of values: place, radius, flatness..."""
    pts = [tuple(map(float, p)) for p in points]
    if steps < 2 or len(pts) < 2:
        return pts
    out = []
    for i in range(len(pts) - 1):
        a, b, c, d = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        for k in range(steps):
            t = k / steps
            out.append(tuple(.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
    return out + [pts[-1]]


class Part:
    def __init__(self, name, v, f, tone=CLAY):
        self.name = name
        self.v = [tuple(p) for p in v]
        self.f = [tuple(t) for t in f]
        self.tones = [tone] * len(self.f)   # one colour per face, so that a border between two colours is a clean line
        self.shade = None                   # painted light and shadow: three multipliers per vertex
        self.uv = None                      # three pairs per face, once a picture is projected on it
        self.image = None
        self.facing_as = None               # the ways its points look, one each, when a finer net of the same thing says them
        self.shares = None                  # the shares of the bones of each corner, [(joint, share) four times], when what made it says them itself (garb.py)
        self.inner = None                   # (from, to): the faces of its lining, which carry no dark line
        self.line = None                    # how strong its dark line is at each corner, 0 to 1: it thins out towards a point
        self.spread = None                  # which way each corner of its dark line goes, when that is not the way it looks (shape.leaf)
        self.bones = None                   # names (or beginnings of names) of the bones that may move it; one = rigid
        self.crease = 50                    # degrees from which an edge is seen as an edge
        self.rough, self.metal, self.glow, self.unlit, self.hull = .85, 0., 0., False, False
        self.glow_tone = None               # the colour it shines with; None = its own. glow above 1 is a flame: brighter than any paper
        self.clear = 0.                     # glass, water, a ghost: how much is seen through it, from 0 to 1
        self.cut = False                    # its picture has holes: what is clear in it is not drawn, and both faces are seen (a number: from which share on it counts as solid)
        self.normal = self.worn = None      # beside its picture, a normal map, and one of hollows (red), roughness (green) and metal (blue)
        self.double = False                 # thin cloth: both faces are seen
        self.dye = None                     # a colour (light, not sRGB) its picture is multiplied by: grey hair that is dyed

    def __len__(self): return len(self.f)

    def like(self, other):
        for k in ('image', 'bones', 'crease', 'rough', 'metal', 'glow', 'glow_tone', 'clear', 'unlit', 'hull', 'cut', 'normal', 'worn', 'double', 'dye'):
            setattr(self, k, getattr(other, k))
        return self

    def copy(self, name=None):
        p = Part(name or self.name, self.v, self.f).like(self)
        p.tones, p.shade, p.uv = list(self.tones), self.shade and list(self.shade), self.uv and list(self.uv)
        p.facing_as, p.shares, p.line, p.spread = self.facing_as, self.shares, self.line, self.spread
        return p

    def box(self):
        return tuple(min(p[i] for p in self.v) for i in range(3)), tuple(max(p[i] for p in self.v) for i in range(3))

    def set(self, **how):
        for k, x in how.items():
            if not hasattr(self, k):
                raise AttributeError(k)
            setattr(self, k, x)
        return self

    # --- placing -------------------------------------------------------------------------------------------------------
    def map(self, fn):
        self.v = [tuple(fn(p)) for p in self.v]
        return self

    def move(self, x=0., y=0., z=0.): return self.map(lambda p: (p[0] + x, p[1] + y, p[2] + z))

    def scale(self, x, y=None, z=None):
        y, z = x if y is None else y, x if z is None else z
        return self.map(lambda p: (p[0] * x, p[1] * y, p[2] * z))

    def turn(self, x=0., y=0., z=0., at=(0, 0, 0)):
        """Degrees round each axis, in the order x, y, z, about a point."""
        for axis, deg in ((0, x), (1, y), (2, z)):
            if deg:
                c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
                i, j = ((1, 2), (2, 0), (0, 1))[axis]

                def spin(p):
                    q = list(sub(p, at))
                    q[i], q[j] = q[i] * c - q[j] * s, q[i] * s + q[j] * c
                    return add(q, at)
                self.map(spin)
        return self

    def mirror(self, name=None):
        """The same piece on the other side of the body: swaps _l and _r in the name and in its bones."""
        def other(n):
            for a, b in (('_l', '_r'), ('.l', '.r'), ('Left', 'Right'), ('left', 'right')):
                if a in n: return n.replace(a, b)
                if b in n: return n.replace(b, a)
            return n
        p = self.copy(name or other(self.name))
        p.v = [(-x, y, z) for x, y, z in p.v]
        p.f = [(a, c, b) for a, b, c in p.f]
        if p.uv: p.uv = [(a, c, b) for a, b, c in p.uv]
        if p.bones: p.bones = [other(b) for b in p.bones]
        return p

    # --- sculpting -----------------------------------------------------------------------------------------------------
    def normals(self):
        out = [[0., 0., 0.] for _ in self.v]
        for a, b, c in self.f:
            n = cross(sub(self.v[b], self.v[a]), sub(self.v[c], self.v[a]))
            for i in (a, b, c):
                o = out[i]; o[0] += n[0]; o[1] += n[1]; o[2] += n[2]
        return [unit(n) for n in out]

    def beside(self):
        out = [set() for _ in self.v]
        for a, b, c in self.f:
            out[a].update((b, c)); out[b].update((a, c)); out[c].update((a, b))
        return out

    def push(self, at, r, by, both=False):
        """The thumb: moves what is within r of a point by a vector, softly. both = also on the other side of the face."""
        spots = [(at, by)] + ([((-at[0], at[1], at[2]), (-by[0], by[1], by[2]))] if both else [])

        def fn(p):
            for c, b in spots:
                k = size(sub(p, c)) / r
                if k < 1: p = add(p, mul(b, (1 - k * k) ** 2))
            return p
        return self.map(fn)

    def flatten(self, at, facing, r, amount=1., both=False):
        """The knife: brings what sticks out of a plane near a point back to the plane. Makes the planes of a jaw or a cheek."""
        for s in ((1, -1) if both else (1,)):
            c, n = (at[0] * s, at[1], at[2]), unit((facing[0] * s, facing[1], facing[2]))

            def fn(p):
                k, out = size(sub(p, c)) / r, dot(sub(p, c), n)
                return sub(p, mul(n, out * amount * (1 - k * k) ** 2)) if k < 1 and out > 0 else p
            self.map(fn)
        return self

    def smooth(self, times=1, amount=.5, where=None):
        near = self.beside()
        for _ in range(times):
            v = self.v
            self.v = [mix(p, mul((sum(v[j][0] for j in near[i]), sum(v[j][1] for j in near[i]), sum(v[j][2] for j in near[i])), 1 / len(near[i])), amount)
                      if near[i] and (where is None or where(p)) else p for i, p in enumerate(v)]
        return self

    def divide(self, where=None):
        """Four faces out of each (or only where asked, and there with a clean border)."""
        mid, v = {}, list(self.v)

        def half(a, b):
            k = (a, b) if a < b else (b, a)
            if k not in mid:
                mid[k] = len(v)
                v.append(mix(self.v[a], self.v[b], .5))
            return mid[k]
        chosen = [where is None or where(mul(add(add(self.v[a], self.v[b]), self.v[c]), 1 / 3)) for a, b, c in self.f]
        for on, (a, b, c) in zip(chosen, self.f):
            if on: half(a, b), half(b, c), half(c, a)
        f, tones = [], []
        for on, (a, b, c), tone in zip(chosen, self.f, self.tones):
            e = [mid.get((min(p, q), max(p, q))) for p, q in ((a, b), (b, c), (c, a))]
            n = sum(x is not None for x in e)
            if n == 3: new = [(a, e[0], e[2]), (e[0], b, e[1]), (e[2], e[1], c), (e[0], e[1], e[2])]
            elif n == 0: new = [(a, b, c)]
            else:
                ring = [x for p, q in zip((a, b, c), e) for x in ((p,) if q is None else (p, q))]
                start = next(i for i, x in enumerate(ring) if x not in (a, b, c))
                ring = ring[start:] + ring[:start]
                new = [(ring[0], ring[i], ring[i + 1]) for i in range(1, len(ring) - 1)]
            f += new; tones += [tone] * len(new)
        self.v, self.f, self.tones, self.shade, self.uv = v, f, tones, None, None
        return self

    def rough_up(self, height, grain=.05, seed=1):
        """Uneven as stone, hide or beaten iron: moves each vertex along its normal by a noise of that grain (metres)."""
        n, noise = self.normals(), Noise(seed)
        self.v = [add(p, mul(n[i], height * noise(mul(p, 1 / grain)))) for i, p in enumerate(self.v)]
        return self

    # --- colour --------------------------------------------------------------------------------------------------------
    def tone(self, colour, where=None):
        """Paints whole faces: where(centre, normal) says which."""
        for i, (a, b, c) in enumerate(self.f):
            if where is None: self.tones[i] = colour
            else:
                p, q, r = self.v[a], self.v[b], self.v[c]
                if where(mul(add(add(p, q), r), 1 / 3), unit(cross(sub(q, p), sub(r, p)))): self.tones[i] = colour
        return self


def thin(parts, total, weigh=None):
    """
    The light version of what was modelled at ease: takes away corners, always the one whose loss moves the surface least, from all the
    pieces at once until together they have no more than so many faces. weigh(part) -> how much more its shape matters (a face 6, a sole .3).
    Before painting or baking: what is baked afterwards lies on the lighter shape. It keeps .look and .facing of what carries them.
    """
    import heapq
    faces, near, plane_, shift, spots, owner = [], [], [], [], [], []
    for k, p in enumerate(parts):
        if p.uv: raise SystemExit(f'{p.name}: thin() goes before the painting')
        at = len(spots); shift.append(at)
        spots += p.v; owner += [k] * len(p.v)
        near += [set() for _ in p.v]; plane_ += [[0.] * 10 for _ in p.v]
        w = (weigh(p) if weigh else 1.) ** 2
        rims = {}
        for i, t in enumerate(p.f):
            t = [x + at for x in t]
            a, b, c = (spots[x] for x in t)
            n = cross(sub(b, a), sub(c, a)); s = size(n)
            j = len(faces); faces.append([k, i, *t])
            for x in t: near[x].add(j)
            if s < 1e-14: continue
            _plane(plane_, t, mul(n, 1 / s), a, s * w)
            for x, y in zip(t, t[1:] + t[:1]): rims.setdefault((min(x, y), max(x, y)), []).append((n, s))
        for (x, y), found in rims.items():
            if len(found) == 1:
                e = sub(spots[y], spots[x]); m = cross(e, found[0][0]); s = size(m)
                if s > 1e-14: _plane(plane_, (x, y), mul(m, 1 / s), spots[x], 6 * dot(e, e) * w)
    left, turn, heap = len(faces), [0] * len(spots), []

    def ring(x): return {y for j in near[x] for y in faces[j][2:]} - {x}

    def offer(x, y):
        q, r, (px, py, pz) = plane_[x], plane_[y], spots[y]
        a, b, c, d, e, f, g, h, i, j = (m + n for m, n in zip(q, r))
        lost = a * px * px + 2 * b * px * py + 2 * c * px * pz + 2 * d * px + e * py * py + 2 * f * py * pz + 2 * g * py + h * pz * pz + 2 * i * pz + j
        go = sub(spots[y], spots[x])
        heapq.heappush(heap, (lost + 1e-9 * dot(go, go), x, y, turn[x], turn[y]))
    for x in range(len(spots)):
        for y in ring(x): offer(x, y)
    while left > total and heap:
        _, x, y, tx, ty = heapq.heappop(heap)
        if tx != turn[x] or ty != turn[y] or not near[x]: continue
        both, rx = near[x] & near[y], ring(x)
        if not both or len(rx & ring(y)) != len(both): continue
        if len(rx) != len(near[x]) and len(both) != 1: continue          # a corner of the rim only runs along the rim
        moved, bad = near[x] - both, False
        for j in moved:
            t = faces[j][2:]
            old = cross(sub(spots[t[1]], spots[t[0]]), sub(spots[t[2]], spots[t[0]]))
            a, b, c = (spots[y if q == x else q] for q in t)
            new = cross(sub(b, a), sub(c, a))
            if dot(old, new) <= .25 * size(old) * size(new): bad = True; break
        if bad: continue
        for j in both:
            for q in faces[j][2:]: near[q].discard(j)
            faces[j][0] = -1
        left -= len(both)
        for j in moved:
            faces[j][2:] = [y if q == x else q for q in faces[j][2:]]
            near[y].add(j)
        near[x] = set(); turn[x] += 1; turn[y] += 1
        plane_[y] = [m + n for m, n in zip(plane_[x], plane_[y])]
        for q in ring(y): offer(q, y); offer(y, q)
    for k, p in enumerate(parts):
        mine = [t for t in faces if t[0] == k]
        used = sorted({x for t in mine for x in t[2:]})
        to = {x: i for i, x in enumerate(used)}
        tones = [p.tones[t[1]] for t in mine]
        for extra in ('look', 'facing', 'line', 'facing_as', 'spread', 'shares'):
            if isinstance(getattr(p, extra, None), (list, tuple)) and len(getattr(p, extra)) == len(p.v): setattr(p, extra, [getattr(p, extra)[x - shift[k]] for x in used])
        p.v, p.f, p.tones, p.shade = [spots[x] for x in used], [tuple(to[x] for x in t[2:]) for t in mine], tones, None
    return parts


def _plane(sums, corners, n, at, w):
    a, b, c = n; d = -dot(n, at)
    q = (a * a, a * b, a * c, a * d, b * b, b * c, b * d, c * c, c * d, d * d)
    for x in corners:
        s = sums[x]
        for i in range(10): s[i] += q[i] * w


def closed(part):
    """Turns the faces outwards."""
    c = mul((sum(p[0] for p in part.v), sum(p[1] for p in part.v), sum(p[2] for p in part.v)), 1 / max(1, len(part.v)))
    if sum(dot(sub(part.v[a], c), cross(sub(part.v[b], c), sub(part.v[d], c))) for a, b, d in part.f) < 0:
        part.f = [(a, d, b) for a, b, d in part.f]
    return part


def _skin(rows, sides, caps):
    f = []
    for r in range(rows - 1):
        for i in range(sides):
            a, b, c, d = r * sides + i, r * sides + (i + 1) % sides, (r + 1) * sides + i, (r + 1) * sides + (i + 1) % sides
            f += [(a, c, b), (b, c, d)]
    if caps:
        lo, hi = rows * sides, rows * sides + 1
        f += [(lo, i, (i + 1) % sides) for i in range(sides)] + [(hi, (rows - 1) * sides + (i + 1) % sides, (rows - 1) * sides + i) for i in range(sides)]
    return f


def _round(c, s, w, front, back, p):
    e = 2 / p
    return math.copysign(abs(c) ** e, c) * w, math.copysign(abs(s) ** e, s) * (front if s > 0 else back)


def loft(name, rings, sides=28, steps=4, caps=True, tone=CLAY):
    """
    Horizontal slices from bottom to top, joined smoothly: heads, torsos, boots, vests, hafts, blades.
    A ring is {y, w: half width, d: half depth} and may have x, z (its centre), f and b (depth to the front and to the back, when they
    differ) and p, its squareness: 1 a diamond (a blade), 2 an ellipse, 4 nearly a box.
    """
    rows = curve([(r.get('x', 0), r['y'], r.get('z', 0), r['w'], r.get('f', r.get('d', r['w'])), r.get('b', r.get('d', r['w'])), r.get('p', 2)) for r in rings], steps)
    v = []
    for x, y, z, w, fr, ba, p in rows:
        for i in range(sides):
            a = TAU * i / sides
            dx, dz = _round(math.cos(a), math.sin(a), max(w, 1e-4), max(fr, 1e-4), max(ba, 1e-4), max(p, .6))
            v.append((x + dx, y, z + dz))
    if caps: v += [rows[0][:3], rows[-1][:3]]
    return closed(Part(name, v, _skin(len(rows), sides, caps), tone))


def lathe(name, outline, sides=32, tone=CLAY, caps=True):
    """(radius, height) pairs turned round the y axis: goblets, columns, shield bosses, hammer heads. caps=False leaves both ends open: a tower that stands on something, a band, a railing."""
    return loft(name, [{'y': y, 'w': r} for r, y in outline], sides, 1, caps, tone)


def tube(name, path, r, sides=10, steps=5, flat=1., p=2., out=None, tip=False, tone=CLAY):
    """
    Something long along a line: a limb, a lock of hair, a strap, a horn, a tail, a hanging strip.
    r is the half width, one number or one per point; flat its thickness as a share of the width (a strip: .12); out the way its flat
    side looks (away from the skull, away from the body): a vector or a function of the place; tip = it ends in a point.
    """
    n = len(path)
    rs, fl = (list(q) if hasattr(q, '__len__') else [q] * n for q in (r, flat))
    if tip: rs[-1] = min(rs[-1], 1e-4)
    rows = curve([(*q, rs[i], fl[i]) for i, q in enumerate(path)], steps)
    v, keep = [], None
    for i, row in enumerate(rows):
        c = row[:3]
        t = unit(sub(rows[min(i + 1, len(rows) - 1)][:3], rows[max(i - 1, 0)][:3]))
        want = out(c) if callable(out) else out if out else keep or (0, 0, 1)
        thin = sub(want, mul(t, dot(want, t)))
        if size(thin) < 1e-6: thin = cross(t, (1, 0, 0)) if abs(t[0]) < .9 else cross(t, (0, 1, 0))
        thin = unit(thin); keep = thin
        wide = cross(thin, t)
        for k in range(sides):
            a = TAU * k / sides
            x, z = _round(math.cos(a), math.sin(a), max(row[3], 1e-4), max(row[3] * row[4], 1e-4), max(row[3] * row[4], 1e-4), p)
            v.append(add(c, add(mul(wide, x), mul(thin, z))))
    v += [rows[0][:3], rows[-1][:3]]
    return closed(Part(name, v, _skin(len(rows), sides, True), tone))


def cloth(name, fn, across=24, down=30, thick=.008, tone=CLAY, inside=None):
    """
    A cloth with two faces: fn(u, v) gives the place, u 0..1 across, v 0..1 from where it hangs to its hem.
    The outer face looks along (d/dv x d/du); inside = the colour of the lining. Swap u for 1 - u if it comes out inside out.
    """
    grid = [[tuple(fn(i / across, j / down)) for i in range(across + 1)] for j in range(down + 1)]
    w, h = across + 1, down + 1
    v = [p for row in grid for p in row]
    nrm = []
    for j in range(h):
        for i in range(w):
            du = sub(grid[j][min(i + 1, across)], grid[j][max(i - 1, 0)])
            dv = sub(grid[min(j + 1, down)][i], grid[max(j - 1, 0)][i])
            nrm.append(unit(cross(dv, du)))
    n = len(v)
    v += [sub(p, mul(q, thick)) for p, q in zip(v, nrm)]
    f, tones = [], []
    for j in range(down):
        for i in range(across):
            a, b, c, d = j * w + i, j * w + i + 1, (j + 1) * w + i, (j + 1) * w + i + 1
            f += [(a, c, b), (b, c, d)]; tones += [tone] * 2
            f += [(a + n, b + n, c + n), (b + n, d + n, c + n)]; tones += [inside or tone] * 2
    rim = [i for i in range(w)] + [j * w + across for j in range(1, h)] + [down * w + i for i in range(across - 1, -1, -1)] + [j * w for j in range(down - 1, 0, -1)]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        f += [(a, b, a + n), (b, b + n, a + n)]; tones += [tone] * 2
    p = Part(name, v, f)
    p.tones = tones
    return p


def ribbon(name, path, r, out=(0, 0, 1), across=2, steps=2, bend=.25, tone=CLAY):
    """
    One thin leaf along a line, seen from both sides: a feather, a torn strip, a leaf, a blade of grass. Its picture is a cut-out one
    (sheet.cut_out) laid on with Wall.strip. r = half width, one or one per point; bend = how much it curves across, as a share of r.
    """
    rs = list(r) if hasattr(r, '__len__') else [r] * len(path)
    rows, v = curve([(*q, x) for q, x in zip(path, rs)], steps), []
    for i, row in enumerate(rows):
        c, t = row[:3], unit(sub(rows[min(i + 1, len(rows) - 1)][:3], rows[max(i - 1, 0)][:3]))
        want = out(c) if callable(out) else out
        face = unit(sub(want, mul(t, dot(want, t))))
        side = cross(t, face)                           # with t downwards and the face to the front: to the right of the picture
        for k in range(across + 1):
            s = 1 - 2 * k / across
            v.append(add(c, add(mul(side, s * row[3]), mul(face, -bend * row[3] * s * s))))
    w, f = across + 1, []
    for j in range(len(rows) - 1):
        for i in range(across):
            a, b, c, d = j * w + i, j * w + i + 1, (j + 1) * w + i, (j + 1) * w + i + 1
            f += [(a, c, b), (b, c, d)]
    p = Part(name, v, f, tone).set(crease=85, cut=True)
    p.across = across
    return p


def _ears(pts):
    """Triangles of a flat outline, whatever its shape (counter-clockwise)."""
    left, out = list(range(len(pts))), []

    def turn(a, b, c): return (pts[b][0] - pts[a][0]) * (pts[c][1] - pts[a][1]) - (pts[b][1] - pts[a][1]) * (pts[c][0] - pts[a][0])
    guard = 0
    while len(left) > 3 and guard < 10000:
        guard += 1
        best = None
        for i in range(len(left)):
            a, b, c = left[i - 1], left[i], left[(i + 1) % len(left)]
            t = turn(a, b, c)
            if t <= 1e-14: continue
            if any(turn(a, b, q) >= 0 and turn(b, c, q) >= 0 and turn(c, a, q) >= 0 for q in left if q not in (a, b, c)): continue
            best = i
            break
        if best is None: best = 0
        out.append((left[best - 1], left[best], left[(best + 1) % len(left)]))
        left.pop(best)
    return out + [tuple(left)] if len(left) == 3 else out


def plate(name, outline, thick=.02, bevel=0., tone=CLAY):
    """A flat outline (x, y) with thickness along z and, if asked, a bevelled rim: buckles, plates, feathers, axe heads, letters."""
    pts = [tuple(map(float, p)) for p in outline]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0: pts.reverse()
    n, inner = len(pts), pts
    if bevel:
        inner = []
        for i in range(n):
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
            p, q = unit((b[1] - a[1], a[0] - b[0], 0)), unit((c[1] - b[1], b[0] - c[0], 0))
            m = unit(add(p, q)); k = bevel / max(.45, dot(m, p))
            inner.append((b[0] - m[0] * k, b[1] - m[1] * k))
    h, e = thick / 2, max(0., thick / 2 - bevel)
    v = [(x, y, e) for x, y in pts] + [(x, y, -e) for x, y in pts] + [(x, y, h) for x, y in inner] + [(x, y, -h) for x, y in inner]
    f = [(a + 2 * n, b + 2 * n, c + 2 * n) for a, b, c in _ears(inner)] + [(a + 3 * n, c + 3 * n, b + 3 * n) for a, b, c in _ears(inner)]
    for i in range(n):
        j = (i + 1) % n
        for lo, hi in ((n, 0), (0, 2 * n), (3 * n, n)):
            f += [(lo + i, lo + j, hi + j), (lo + i, hi + j, hi + i)]
    p = Part(name, v, f, tone)
    p.crease = 25
    return p


def box(name, w, h, d, at=(0, 0, 0), bevel=0., tone=CLAY):
    """A block with its edges taken off. A sharp edge catches no light, which is why unbevelled blocks look cheap."""
    b = min(bevel, w / 2, h / 2, d / 2)
    half, v, idx = (w / 2, h / 2, d / 2), [], {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for axis in range(3):
                    s = (sx, sy, sz)
                    idx[s, axis] = len(v)
                    v.append(tuple(at[i] + s[i] * (half[i] - (0 if i == axis else b)) for i in range(3)))
    f, middle = [], at

    def face(ids):
        ids = [i for k, i in enumerate(ids) if ids.index(i) == k]
        for k in range(1, len(ids) - 1):
            t = (ids[0], ids[k], ids[k + 1])
            n = cross(sub(v[t[1]], v[t[0]]), sub(v[t[2]], v[t[0]]))
            if size(n) < 1e-14: continue
            f.append(t if dot(n, sub(v[t[0]], middle)) > 0 else (t[0], t[2], t[1]))
    for axis in range(3):
        i, j = (axis + 1) % 3, (axis + 2) % 3
        for s in (-1, 1):
            def corner(a, c):
                q = [0, 0, 0]; q[axis], q[i], q[j] = s, a, c
                return tuple(q)
            face([idx[corner(a, c), axis] for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            if b and s == 1:
                for a in (-1, 1):
                    for c in (-1, 1):
                        def end(k):
                            q = [0, 0, 0]; q[axis], q[i], q[j] = k, a, c
                            return tuple(q)
                        face([idx[end(-1), i], idx[end(1), i], idx[end(1), j], idx[end(-1), j]])
    if b:
        for s in {k[0] for k in idx}: face([idx[s, 0], idx[s, 1], idx[s, 2]])
    p = Part(name, v, f, tone)
    p.crease = 25
    return p


def blob(name, shapes, cell=.02, melt=.04, tone=CLAY):
    """
    Flesh: masses that melt into each other, for bodies, muscles, muzzles, creatures and anything without edges.
    shapes: ('ball', centre, radius or three radii) · ('limb', from, to, radius, radius) · and 'cut' before either to take away.
    cell is the size of the net in metres: half of the finest thing that must be seen. melt is how far two masses run together.
    """
    todo = []
    for s in shapes:
        cut = s[0] == 'cut'
        todo.append((cut, *(s[1:] if cut else s)))

    def far(p):
        d = 1e9
        for cut, kind, *q in todo:
            if kind == 'ball':
                r = q[1] if hasattr(q[1], '__len__') else (q[1],) * 3
                x = sub(p, q[0])
                k0 = math.sqrt((x[0] / r[0]) ** 2 + (x[1] / r[1]) ** 2 + (x[2] / r[2]) ** 2)
                k1 = math.sqrt((x[0] / r[0] ** 2) ** 2 + (x[1] / r[1] ** 2) ** 2 + (x[2] / r[2] ** 2) ** 2)
                e = k0 * (k0 - 1) / k1 if k1 > 1e-9 else -min(r)
            else:
                a, b, ra, rb = q
                ab, ap = sub(b, a), sub(p, a)
                h = clamp(dot(ap, ab) / max(1e-12, dot(ab, ab)))
                e = size(sub(ap, mul(ab, h))) - (ra + (rb - ra) * h)
            if cut:
                h = max(melt - abs(d + e), 0) / melt
                d = max(d, -e) + h * h * melt * .25
            else:
                h = max(melt - abs(d - e), 0) / melt
                d = min(d, e) - h * h * melt * .25
        return d
    lo, hi = [1e9] * 3, [-1e9] * 3
    for cut, kind, *q in todo:
        if cut: continue
        ends = [(q[0], q[1] if hasattr(q[1], '__len__') else (q[1],) * 3)] if kind == 'ball' else [(q[0], (q[2],) * 3), (q[1], (q[3],) * 3)]
        for c, r in ends:
            for i in range(3): lo[i], hi[i] = min(lo[i], c[i] - r[i]), max(hi[i], c[i] + r[i])
    lo = [x - melt - 2 * cell for x in lo]
    n = [int((b + melt + 2 * cell - a) / cell) + 2 for a, b in zip(lo, hi)]
    d, B = {}, 4
    for bi in range(0, n[0], B):
        for bj in range(0, n[1], B):
            for bk in range(0, n[2], B):
                if abs(far((lo[0] + (bi + 2) * cell, lo[1] + (bj + 2) * cell, lo[2] + (bk + 2) * cell))) > cell * B * 1.5 + melt: continue
                for i in range(bi, bi + B + 1):
                    for j in range(bj, bj + B + 1):
                        for k in range(bk, bk + B + 1):
                            if (i, j, k) not in d: d[i, j, k] = far((lo[0] + i * cell, lo[1] + j * cell, lo[2] + k * cell))
    spots, v, f = {}, [], []
    corners = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]
    edges = [(p, q) for p in corners for q in corners if sum(abs(x - y) for x, y in zip(p, q)) == 1 and p < q]
    for i, j, k in list(d):
        try: val = {c: d[i + c[0], j + c[1], k + c[2]] for c in corners}
        except KeyError: continue
        hits = [mix(p, q, val[p] / (val[p] - val[q])) for p, q in edges if (val[p] < 0) != (val[q] < 0)]
        if hits:
            m = mul((sum(h[0] for h in hits), sum(h[1] for h in hits), sum(h[2] for h in hits)), 1 / len(hits))
            spots[i, j, k] = len(v)
            v.append((lo[0] + (i + m[0]) * cell, lo[1] + (j + m[1]) * cell, lo[2] + (k + m[2]) * cell))
    for (i, j, k), a in d.items():
        for axis in range(3):
            q = [i, j, k]; q[axis] += 1
            b = d.get(tuple(q))
            if b is None or (a < 0) == (b < 0): continue
            u, w = (axis + 1) % 3, (axis + 2) % 3
            ring = []
            for du, dw in ((0, 0), (-1, 0), (-1, -1), (0, -1)):
                c = [i, j, k]; c[u] += du; c[w] += dw
                ring.append(spots.get(tuple(c)))
            if None in ring: continue
            if a >= 0: ring.reverse()
            f += [(ring[0], ring[1], ring[2]), (ring[0], ring[2], ring[3])]
    return closed(Part(name, v, f, tone)).set(crease=180)


def wrap(part, name, where, off=.01, thick=.006, tone=CLAY):
    """
    A garment cut from the body itself: the faces where(centre) says, lifted off the skin by off metres (a number or a function of the
    place). It follows the body exactly, so it never sinks into it, and it takes the same weights, so it never sinks in motion either.
    """
    nrm, used, f = part.normals(), {}, []
    for t in part.f:
        c = mul(add(add(part.v[t[0]], part.v[t[1]]), part.v[t[2]]), 1 / 3)
        if where(c): f.append(tuple(used.setdefault(i, len(used)) for i in t))
    ids = sorted(used, key=used.get)
    lift = off if callable(off) else (lambda p: off)
    v = [add(part.v[i], mul(nrm[i], lift(part.v[i]))) for i in ids]
    n, edge = len(v), {}
    v += [add(part.v[i], mul(nrm[i], max(.0005, lift(part.v[i]) - thick))) for i in ids]
    for a, b, c in f:
        for e in ((a, b), (b, c), (c, a)): edge[e] = 1
    out = list(f)
    for a, b in edge:
        if (b, a) not in edge: out += [(b, a, a + n), (b, a + n, b + n)]
    p = Part(name, v, out, tone)
    p.bones = part.bones
    return p


def join(name, *parts):
    """Several pieces under one name (only pieces that will always be painted, moved and corrected together)."""
    out = Part(name, [], []).like(parts[0])
    out.shade = [] if any(p.shade for p in parts) else None
    out.uv = [] if all(p.uv for p in parts) else None
    for p in parts:
        n = len(out.v)
        out.v += p.v
        out.f += [(a + n, b + n, c + n) for a, b, c in p.f]
        out.tones += p.tones
        if out.shade is not None: out.shade += p.shade or [(1., 1., 1.)] * len(p.v)
        if out.uv is not None: out.uv += p.uv
    return out


def outline(part, width=.004, tone='#120d10'):
    """The dark contour of a drawn style: the same piece a little larger and inside out. Thinner where it meets the face. width: metres, or a function of the place and of the way it looks."""
    n = part.normals()
    if part.facing_as: n = part.facing_as
    if part.spread: n = part.spread
    far = width if callable(width) else lambda p, n: width
    p = Part(part.name + '_line', [add(q, mul(n[i], far(q, n[i]) * (part.line[i] if part.line else 1.))) for i, q in enumerate(part.v)], [(a, c, b) for i, (a, b, c) in enumerate(part.f) if not (part.inner and part.inner[0] <= i < part.inner[1])], tone)
    p.shares = part.shares; return p.set(bones=part.bones, unlit=True, hull=True, crease=180)


def leaf(name, rows, looks, thick, tone=CLAY):
    """
    Something flat with body: a lock of drawn hair, the tail of a scarf, a flap. rows: lines of places across it, from its root to its point (the last line may be one place many times); looks: which way its outer side looks at
    each of them. It is thick in the middle and sharp at both edges. Its light is that of `looks`, smooth whatever its shape; its dark line goes out from its edges.
    """
    m, q = len(rows), len(rows[0]); v, light, way, f = [], [], [], []; inner = {}
    for j, (row, look) in enumerate(zip(rows, looks)):
        along = unit(sub(rows[min(j + 1, m - 1)][q // 2], rows[max(j - 1, 0)][q // 2])); last = size(sub(row[0], row[-1])) < 1e-6
        for i, (p, n) in enumerate(zip(row, look)):
            edge = -1 if i == 0 else 1 if i == q - 1 else 0
            v.append(p); light.append(unit(n)); way.append(along if last else mul(unit(sub(row[-1], row[0])), edge) if edge else unit(n))
    wide = [size(sub(r[0], r[-1])) for r in rows]; most = max(wide) or 1.
    for j in range(m):
        if wide[j] < 1e-6: continue
        for i in range(1, q - 1): t = 2 * i / (q - 1) - 1; inner[j, i] = len(v); p, n = rows[j][i], unit(looks[j][i]); v.append(sub(p, mul(n, thick * min(1., 1.6 * wide[j] / most) * (1 - t * t)))); light.append(n); way.append(mul(n, -1))
    at = lambda j, i: j * q + i
    under = lambda j, i: inner.get((j, i), at(j, i))
    for j in range(m - 1):
        for i in range(q - 1): f += [(at(j, i), at(j + 1, i), at(j + 1, i + 1)), (at(j, i), at(j + 1, i + 1), at(j, i + 1)), (under(j, i), under(j + 1, i + 1), under(j + 1, i)), (under(j, i), under(j, i + 1), under(j + 1, i + 1))]
    a, b, c = (v[i] for i in f[((m // 2) * (q - 1) + (q - 1) // 2) * 4])
    if dot(cross(sub(b, a), sub(c, a)), looks[m // 2][q // 2]) < 0: f = [(a, c, b) for a, b, c in f]
    f = [t for t in f if size(cross(sub(v[t[1]], v[t[0]]), sub(v[t[2]], v[t[0]]))) > 1e-10]
    p = Part(name, v, f, tone); p.facing_as, p.spread = light, way; return p


class Noise:
    """Smooth noise in space, -1..1, always the same for the same seed."""
    def __init__(self, seed=1):
        r = random.Random(seed)
        self.t = [r.uniform(-1, 1) for _ in range(4096)]

    def at(self, i, j, k): return self.t[(i * 73856093 ^ j * 19349663 ^ k * 83492791) & 4095]

    def __call__(self, p):
        i, j, k = (math.floor(x) for x in p)
        x, y, z = (ease(q - math.floor(q)) for q in p)
        out = 0.
        for a, wa in ((0, 1 - x), (1, x)):
            for b, wb in ((0, 1 - y), (1, y)):
                for c, wc in ((0, 1 - z), (1, z)): out += wa * wb * wc * self.at(i + a, j + b, k + c)
        return out


def shade(parts, light=(-.35, .8, .5), dark=(.42, .36, .46), reach=None, cell=None, bands=0, strength=1.):
    """
    Paints light and shadow INTO the pieces, so that they look drawn before any lamp of the game touches them: the side away from the
    light, what lies under something (hair over the brow, belt over the vest) and what is deep in a fold.
    dark = what the shadow multiplies the colour by: tinted, never grey. bands = 2 or 3 gives the hard steps of a cel, 0 a soft paint.
    reach is how far something throws its shade, cell how fine it is looked for. Unsaid, they go by the size of the whole: 12 cm and 1.2 cm for a person, a metre and 10 cm for a house.
    """
    if cell is None or reach is None:
        every = [q for p in parts if not p.hull for q in p.v] or [(0., 0., 0.)]; whole = max(max(q[i] for q in every) - min(q[i] for q in every) for i in range(3))
        cell = cell or (reach / 10 if reach else max(.012, whole / 160)); reach = reach or cell * 10
    lit, full = unit(light), set()
    for p in parts:
        if p.hull: continue
        for a, b, c in p.f:
            m = mul(add(add(p.v[a], p.v[b]), p.v[c]), 1 / 3)
            full.add((int(m[0] // cell), int(m[1] // cell), int(m[2] // cell)))
        for q in p.v: full.add((int(q[0] // cell), int(q[1] // cell), int(q[2] // cell)))
    ways = [lit] + [unit(add(lit, mul(w, .9))) for w in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0))]
    steps = max(3, int(reach / cell))
    for p in parts:
        if p.hull: continue
        out = []
        for q, n in zip(p.v, p.normals()):
            open_ = 0.
            for i, w in enumerate(ways):
                if dot(w, n) < .05: continue
                free = 1.
                for k in range(2, steps + 1):
                    s = add(q, add(mul(n, cell * 1.6), mul(w, k * cell)))
                    if (int(s[0] // cell), int(s[1] // cell), int(s[2] // cell)) in full:
                        free = (k - 2) / steps
                        break
                open_ += free * (2 if i == 0 else 1)
            open_ /= len(ways) + 1
            out.append(clamp(.25 + .55 * (.5 + .5 * dot(n, lit)) + .75 * (open_ - .4)))
        near = p.beside()                                   # the net is coarse: its steps are rubbed out, as with a finger
        for _ in range(3): out = [(l + sum(out[j] for j in near[i]) / len(near[i])) / 2 if near[i] else l for i, l in enumerate(out)]
        if bands: out = [1. if l > .56 else .45 if bands > 2 and l > .36 else 0. for l in out]
        p.shade = [mix((1, 1, 1), mix(dark, (1, 1, 1), l), strength) for l in out]
    return parts


def expand(part):
    """Corners ready to draw or to write: places, normals (hard where the angle says so, or those the part brings), uv, colour, and the triangles."""
    v, flat, near = part.v, [], [[] for _ in part.v]
    for i, (a, b, c) in enumerate(part.f):
        flat.append(cross(sub(v[b], v[a]), sub(v[c], v[a])))
        near[a].append(i); near[b].append(i); near[c].append(i)
    ways, limit, tint = [unit(n) for n in flat], math.cos(math.radians(part.crease)), {}
    seen, P, N, U, C, S, T = {}, [], [], [], [], [], []
    for i, t in enumerate(part.f):
        if part.tones[i] not in tint: tint[part.tones[i]] = rgb(part.tones[i])
        ids = []
        for k, q in enumerate(t):
            if part.crease >= 180: hard = near[q]
            else: hard = [j for j in near[q] if dot(ways[j], ways[i]) > limit]
            n = [0., 0., 0.]
            for j in hard: n[0] += flat[j][0]; n[1] += flat[j][1]; n[2] += flat[j][2]
            n = unit(n)
            if part.facing_as: n = list(part.facing_as[q])
            uv = part.uv[i][k] if part.uv else None
            key = (q, round(n[0], 2), round(n[1], 2), round(n[2], 2), uv, part.tones[i])
            if key not in seen:
                seen[key] = len(P)
                s = part.shade[q] if part.shade else (1, 1, 1)
                base = (1, 1, 1) if part.uv else tint[part.tones[i]]
                P.append(v[q]); N.append(n if size(n) > .5 else ways[i]); U.append(uv); S.append(q)
                C.append((base[0] * s[0], base[1] * s[1], base[2] * s[2]))
            ids.append(seen[key])
        T.append(tuple(ids))
    return {'p': P, 'n': N, 'uv': U if part.uv else None, 'c': C, 'from': S, 't': T}
