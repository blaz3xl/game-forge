"""
One picture for a whole thing. Every piece is cut open into flat patches, the patches are packed into one square, and each point of the
square is painted from the sheets: from the front, the side and the back at once, melted into each other by how squarely each of them
sees that point. Laying the sheet face by face (Wall.lay) is enough for hard things; skin, cloth and faces need this, or a seam shows
where the front ends and the profile begins. It is also what a game wants: one picture, one material, one call.
"""
import math
import multiprocessing
import os

from PIL import Image

from .shape import add, clamp, cross, dot, ease, mul, rgb, size, sub, unit

AXES = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
WAYS = {'front': (0, 0, 1), 'back': (0, 0, -1), 'side': (1, 0, 0), 'other': (-1, 0, 0)}


class Brush:
    """
    A sheet and how it is held against the thing.
      frames    {view: (pixel of x 0, pixel of y 0, pixels in a metre, box or None[, the same downwards])}, as in sheet.Wall
      without   views where something hides this piece
      weigh     {view: factor}: which view is believed more (a face: {'side': .5})
      sharp     how quickly one view gives way to the next: 3 melts, 12 cuts
      fix       a function (place, facing, view) -> place: where to look instead, for what a lock of hair or a belt covers on the sheet
                (behind(part, [beard, hand]) makes one out of the pieces themselves);
                or -> (place, another place, share of the other), to melt from one into the other
      flat      (x0, y0, x1, y1): a patch of plain material on the sheet, for what no view of it sees squarely
      both      the profile paints both sides of the body (when the sheet has only one)
    The picture should be a bled one (sheet.bleed), so that no ground gets in at the rim.
    """
    def __init__(self, path, frames, without=(), weigh=None, sharp=5, fix=None, flat=None, both=True):
        self.path, self.frames, self.without, self.weigh, self.sharp, self.fix, self.flat, self.both = str(path), frames, without, weigh or {}, sharp, fix, flat, both
        self.px = None

    def open(self):
        im = Image.open(self.path).convert('RGB')
        self.w, self.h = im.size
        self.px = im.tobytes()
        self.eyes = [(v, WAYS[v], self.weigh.get(v, 1.), self.frames[v]) for v in self.frames if v not in self.without]

    def at(self, x, y, box=None):
        x0, y0, x1, y1 = box or (0, 0, self.w, self.h)
        x, y = min(max(x - .5, x0), x1 - 2.001), min(max(y - .5, y0), y1 - 2.001)
        i, j = int(x), int(y)
        u, v = x - i, y - j
        a = (j * self.w + i) * 3
        b, px = a + self.w * 3, self.px
        p, q, r, s = (1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v
        return px[a] * p + px[a + 3] * q + px[b] * r + px[b + 3] * s, px[a + 1] * p + px[a + 4] * q + px[b + 1] * r + px[b + 4] * s, px[a + 2] * p + px[a + 5] * q + px[b + 2] * r + px[b + 5] * s

    def __call__(self, p, n):
        if self.px is None: self.open()
        R = G = B = total = best = 0.
        for v, way, k, (cx, cy, per, box, *down) in self.eyes:
            d = n[0] * way[0] + n[2] * way[2]
            if v == 'side' and self.both: d = abs(n[0])
            if d <= .02: continue
            w = k * d ** self.sharp
            if d > best: best = d
            q = self.fix(p, n, v) if self.fix else p
            looks = ((q[0], 1 - q[2]), (q[1], q[2])) if self.fix and isinstance(q[0], tuple) else ((q, 1.),)
            for q, share in looks:
                if share <= .004: continue
                if v == 'front': x = q[0]
                elif v == 'back': x = -q[0]
                else: x = -q[2] if v == 'side' else q[2]
                r, g, b = self.at(cx + x * per, cy - q[1] * (down[0] if down else per), box)
                share *= w
                R += r * share; G += g * share; B += b * share
            total += w
        up = 1 - ease((best - .30) / .30) if self.flat else 0.
        if total <= 1e-9:
            if not self.flat: return self.at(self.eyes[0][3][0] + p[0] * self.eyes[0][3][2], self.eyes[0][3][1] - p[1] * self.eyes[0][3][2], self.eyes[0][3][3])
            up, total = 1., 1.
        R /= total; G /= total; B /= total
        if up > 0:
            x0, y0, x1, y1 = self.flat
            per = self.eyes[0][3][2]
            s, t = (p[0], p[2]) if abs(n[1]) >= abs(n[0]) else (p[2], p[1])
            r, g, b = self.at(x0 + _fold(s * per, x1 - x0), y0 + _fold(t * per, y1 - y0))
            R += (r - R) * up; G += (g - G) * up; B += (b - B) * up
        return R, G, B


def behind(part, over, views=('front', 'side', 'back'), cell=.004, margin=.006):
    """
    For Brush(fix=): keeps off a piece what lies over it on the sheet. A beard painted on the collar, a hand on the coat, a belt: where one of
    the pieces 'over' stands before it, seen from that side, the paint is taken from the other half of the body if that is free there, or
    else from just beside, mirrored at the edge, so that the cloth goes on without a seam. The model itself says where: all of them have to
    be in the pose of the sheet (or carry .look, their places as they were in it). 'over' is a little smaller than what is painted: margin.
    """
    place = lambda p: [q[:3] for q in (getattr(p, 'look', None) or p.v)]
    flat = {'front': lambda q: (q[0], q[1], q[2]), 'back': lambda q: (-q[0], q[1], -q[2]), 'side': lambda q: (-q[2], q[1], abs(q[0])), 'other': lambda q: (q[2], q[1], abs(q[0]))}
    turned = {'front': lambda x, y, q: (x, y, q[2]), 'back': lambda x, y, q: (-x, y, q[2]), 'side': lambda x, y, q: (q[0], y, -x), 'other': lambda x, y, q: (q[0], y, x)}

    def cover(parts, v, wide):
        """How near to the eye these pieces come, cell by cell."""
        deep, r = {}, math.ceil(wide / cell)
        for p in parts:
            V = [flat[v](q) for q in place(p)]
            for t in p.f:
                a, b, c = (V[i] for i in t); area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
                if abs(area) < 1e-12: continue
                for i in range(math.floor(min(a[0], b[0], c[0]) / cell), math.ceil(max(a[0], b[0], c[0]) / cell) + 1):
                    for j in range(math.floor(min(a[1], b[1], c[1]) / cell), math.ceil(max(a[1], b[1], c[1]) / cell) + 1):
                        x, y = i * cell, j * cell
                        s, u = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / area, ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / area
                        if min(s, u, 1 - s - u) < -.05: continue
                        z = a[2] + (b[2] - a[2]) * s + (c[2] - a[2]) * u
                        if z > deep.get((i, j), -1e9): deep[i, j] = z
        if not r: return deep
        out = dict(deep)
        for (i, j), z in deep.items():
            for a in range(-r, r + 1):
                for b in range(-r, r + 1):
                    if a * a + b * b <= r * r and z > out.get((i + a, j + b), -1e9): out[i + a, j + b] = z
        return out
    above, own, known = {v: cover(over, v, margin) for v in views}, {v: cover([part], v, 0.) for v in views}, {}
    at = lambda x, y: (round(x / cell), round(y / cell))

    def hidden(v, x, y, z): return above[v].get(at(x, y), -1e9) > z + .002

    def free(v, x, y):
        z = own[v].get(at(x, y))
        return z is not None and not hidden(v, x, y, z)

    def fix(p, n, v):
        if v not in above: return p
        x, y, z = flat[v](p)
        if not hidden(v, x, y, z): return p
        if v in ('front', 'back') and free(v, -x, y): return turned[v](-x, y, p)
        k = at(x, y)
        if k not in known.setdefault(v, {}):
            best = None
            for w in range(16):                              # the nearest way out of what covers it
                a = math.tau * w / 16; u = (math.cos(a), math.sin(a)); d = 0.
                while d < .4 and not free(v, x + u[0] * d, y + u[1] * d): d += cell
                if d < .4 and (best is None or d < best[0]): best = (d, u)
            known[v][k] = best
        if not known[v][k]: return p
        d, u = known[v][k]
        for far in (2 * d + cell, 1.5 * d + cell, d + 2 * cell, d + cell, d):
            if free(v, x + u[0] * far, y + u[1] * far): return turned[v](x + u[0] * far, y + u[1] * far, p)
        return p
    return fix


class Fitted(Brush):
    """
    For pieces whose .look already says the pixels of every corner, (x, y) on the picture of its front and (x, y) on that of its back
    (sheet.Warp gives them), and whose .facing says which way each corner looks as the sheet sees it.
    """
    def __init__(self, path, sharp=3): super().__init__(path, {}, sharp=sharp)

    def __call__(self, p, n):
        if self.px is None: self.open()
        k = .5 + .5 * n[2]
        a, b = k ** self.sharp, (1 - k) ** self.sharp
        s = a / (a + b)
        if s > .996: return self.at(p[0], p[1])
        if s < .004: return self.at(p[2], p[3])
        f, g = self.at(p[0], p[1]), self.at(p[2], p[3])
        return tuple(y + (x - y) * s for x, y in zip(f, g))


def _fold(x, room):
    x %= 2 * room
    return x if x < room else 2 * room - x


def patches(part, turn=.38):
    """The piece cut open: groups of faces that look the same way, each with the way it is laid flat."""
    v, ways = part.v, []
    for a, b, c in part.f: ways.append(unit(cross(sub(v[b], v[a]), sub(v[c], v[a]))))
    edges, near = {}, [[] for _ in part.f]
    for i, t in enumerate(part.f):
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            k = (a, b) if a < b else (b, a)
            if k in edges: near[i].append(edges[k]); near[edges[k]].append(i)
            else: edges[k] = i
    face = [max(range(6), key=lambda k: dot(AXES[k], n)) for n in ways]
    for _ in range(4):                                      # a lone face that looks elsewhere joins those round it
        new = list(face)
        for i, js in enumerate(near):
            say = {}
            for j in js: say[face[j]] = say.get(face[j], 0) + 1
            if say:
                k = max(say, key=say.get)
                if say[k] >= 2 and k != face[i] and dot(AXES[k], ways[i]) > turn: new[i] = k
        face = new
    seen, out = [False] * len(part.f), []
    for i in range(len(part.f)):
        if seen[i]: continue
        todo, group, k = [i], [], face[i]
        seen[i] = True
        while todo:
            j = todo.pop(); group.append(j)
            for m in near[j]:
                if not seen[m] and face[m] == k: seen[m] = True; todo.append(m)
        out.append((k, group))
    return out


def _lie(k, p): return ((-p[2], p[1]), (p[2], p[1]), (p[0], -p[2]), (p[0], p[2]), (p[0], p[1]), (-p[0], p[1]))[k]


def _fit(sizes, room, k, gap):
    """Shelves: the tallest first. Where each patch goes, or None if they do not fit."""
    order = sorted(range(len(sizes)), key=lambda i: -sizes[i][1])
    x = y = high = 0
    out = [None] * len(sizes)
    for i in order:
        w, h = math.ceil(sizes[i][0] * k) + 2 * gap, math.ceil(sizes[i][1] * k) + 2 * gap
        if w > room: return None
        if x + w > room: x, y, high = 0, y + high, 0
        if y + h > room: return None
        out[i] = (x + gap, y + gap); x += w; high = max(high, h)
    return out


JOBS = []


def _paint(i):
    """One patch: a picture of its own, painted point by point."""
    faces, brush, w, h, tint = JOBS[i]
    out, done = bytearray(w * h * 3), bytearray(w * h)
    for (x0, y0), (x1, y1), (x2, y2), P, N in faces:
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(area) < 1e-9: continue
        q = 1 / area
        far = max(size((x1 - x0, y1 - y0, 0)), size((x2 - x0, y2 - y0, 0)), size((x2 - x1, y2 - y1, 0)))
        slack = 1.6 * far * abs(q)                          # a point and a half round it, so that no gap shows between patches
        a, b, c = P
        three = len(a) == 3
        d, e, f = N
        for y in range(max(0, int(min(y0, y1, y2) - 2)), min(h, int(max(y0, y1, y2) + 3))):
            for x in range(max(0, int(min(x0, x1, x2) - 2)), min(w, int(max(x0, x1, x2) + 3))):
                i = y * w + x
                if done[i] == 2: continue
                px, py = x + .5 - x0, y + .5 - y0
                s, t = (px * (y2 - y0) - (x2 - x0) * py) * q, ((x1 - x0) * py - px * (y1 - y0)) * q
                r = 1 - s - t
                least = min(r, s, t)
                if least < -slack or least < 0 and done[i]: continue
                done[i] = 2 if least >= 0 else 1
                p = (a[0] * r + b[0] * s + c[0] * t, a[1] * r + b[1] * s + c[1] * t, a[2] * r + b[2] * s + c[2] * t) if three else tuple(i_ * r + j_ * s + k_ * t for i_, j_, k_ in zip(a, b, c))
                n = unit((d[0] * r + e[0] * s + f[0] * t, d[1] * r + e[1] * s + f[1] * t, d[2] * r + e[2] * s + f[2] * t))
                R, G, B = brush(p, n) if brush else tint
                i *= 3
                out[i], out[i + 1], out[i + 2] = min(255, int(R + .5)), min(255, int(G + .5)), min(255, int(B + .5))
    return w, h, bytes(out), bytes(done)


def bake(parts, brushes, out, px=2048, fine=None, gap=2, workers=3, ground=(40, 36, 34)):
    """
    parts: the pieces. brushes: function (part) -> Brush, or None to keep the piece's own flat colour. out: the picture that is written.
    fine: function (part) -> how much detail it deserves beside the rest (a head 2.5, a sole .5).
    A piece that was turned or moved after it was measured on the sheet may carry .look, its corners as they were when it matched it
    (and .facing, the way each looked, if that does not follow from them).
    """
    all_, sizes = [], []
    for p in parts:
        k = fine(p) if fine else 1.
        for way, group in patches(p):
            flat = {i: _lie(way, p.v[i]) for j in group for i in p.f[j]}
            if max(q[0] for q in flat.values()) - min(q[0] for q in flat.values()) > max(q[1] for q in flat.values()) - min(q[1] for q in flat.values()):
                flat = {i: (-q[1], q[0]) for i, q in flat.items()}     # all of them upright: they pack closer
            x0, y0 = min(q[0] for q in flat.values()), min(q[1] for q in flat.values())
            x1, y1 = max(q[0] for q in flat.values()), max(q[1] for q in flat.values())
            all_.append((p, group, flat, x0, y1, k)); sizes.append(((x1 - x0) * k, (y1 - y0) * k))
    lo, hi, best = 1., 20000., None
    for _ in range(24):
        mid = (lo + hi) / 2
        got = _fit(sizes, px, mid, gap)
        if got: lo, best = mid, (mid, got)
        else: hi = mid
    if not best: raise SystemExit('bake: too many patches for the picture; make it larger or join pieces')
    scale, spots = best
    sheet, jobs, uvs, facing, look = Image.new('RGB', (px, px), ground), [], {}, {}, {}
    for (p, group, flat, x0, y1, k), (sx, sy), (w, h) in zip(all_, spots, sizes):
        if id(p) not in facing:
            see, as_ = p.copy(), getattr(p, 'look', None) or p.v
            if len(as_[0]) == 3: see.v = as_
            facing[id(p)], look[id(p)], uvs[id(p)] = getattr(p, 'facing', None) or see.normals(), as_, [None] * len(p.f)
        N, V, faces = facing[id(p)], look[id(p)], []
        w, h = math.ceil(w * scale) + 2 * gap, math.ceil(h * scale) + 2 * gap
        spot = {i: ((q[0] - x0) * k * scale + gap, (y1 - q[1]) * k * scale + gap) for i, q in flat.items()}
        for j in group:
            t = p.f[j]
            faces.append((*(spot[i] for i in t), [V[i] for i in t], [N[i] for i in t]))
            uvs[id(p)][j] = tuple(((spot[i][0] + sx - gap) / px, (spot[i][1] + sy - gap) / px) for i in t)
        tint = tuple(c * 255 for c in rgb(p.tones[group[0]]))
        jobs.append((faces, brushes(p), w, h, tint))
    order = sorted(range(len(jobs)), key=lambda i: -jobs[i][2] * jobs[i][3])
    JOBS[:] = jobs
    if workers > 1 and 'fork' in multiprocessing.get_all_start_methods():
        with multiprocessing.get_context('fork').Pool(min(workers, os.cpu_count() or 1)) as pool: done = dict(zip(order, pool.map(_paint, order, 2)))
    else: done = {i: _paint(i) for i in order}
    for i, (w, h, data, mark) in done.items():
        x, y = spots[i][0] - gap, spots[i][1] - gap
        sheet.paste(Image.frombytes('RGB', (w, h), data), (x, y), Image.frombytes('L', (w, h), mark).point(lambda v: 255 if v else 0))
    sheet.save(out)
    for p in parts: p.uv = uvs[id(p)]; p.set(image=str(out))
    return scale
