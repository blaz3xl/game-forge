"""
People in clothes, grown round the bones of the bank: one smooth skin for trunk and arms or for hips and legs, so that a shoulder grows out of the chest and a hip into the thigh; cut with clean edges where a garment ends;
each corner with its shares of the bones, spread over a wide passage so that nothing folds at armpit and groin; and the solid black wedges and lines of a drawing, which lie on the cloth and move with it.

    g = garb.Body(rig)                                            # or Body(rig, shoulders=1.05, chest=1, waist=.95, hips=1, arms=1, legs=1)
    top = g.trunk(loose=.004).cut(g.above(1.02)); coat = g.trunk(sleeves=True, loose=.02).cut(g.above(1.1), g.before_fore(.1), g.open_(.06)).thick(.006)
    parts = [top.part('top', '#efe0bd'), coat.part('coat', '#c94a45', inside='#7a2a2e'), coat.ink('fold', [('front', .10, 1.30), ('front', .08, 1.20)], [0, .02])]

Metres, y up, front +z, own left +x. Needs numpy. Numbers come from the sheet: widths there are measured with its clothes on.
"""
import math

import numpy as np

from . import body, dense, rays
from .shape import Part, leaf

INK = '#0c090d'


def _unit(a): a = np.asarray(a, float); return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
def _ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def _rows(rows):
    """A curve through rows of numbers, the first of each where it is; flat beyond its ends."""
    a = np.asarray(rows, float); x, y = a[:, 0], a[:, 1:]; h = np.diff(x)[:, None]; d = np.diff(y, axis=0) / h; m = np.zeros_like(y); m[1:-1] = np.where(d[1:] * d[:-1] > 0, 2 * d[1:] * d[:-1] / np.where(np.abs(d[1:] + d[:-1]) < 1e-12, 1, d[1:] + d[:-1]), 0)

    def f(t):
        t = np.clip(t, x[0], x[-1]); i = np.clip(np.searchsorted(x, t, 'right') - 1, 0, len(x) - 2); k = ((t - x[i]) / h[i, 0])[:, None]
        return y[i] * (1 + 2 * k) * (1 - k) ** 2 + m[i] * h[i] * k * (1 - k) ** 2 + y[i + 1] * k * k * (3 - 2 * k) + m[i + 1] * h[i] * k * k * (k - 1)
    return f


def stack(a, b, rows, side=(1, 0, 0), p=2.):
    """A limb or a trunk from a to b, told by its slices: (how far along 0 to 1, middle to the side, middle to the front, half width, depth to the front, depth to the back). p: 2 round, 3 squarer. As a field for dense.grow and dense.melt."""
    a, b = np.asarray(a, float), np.asarray(b, float); u = _unit(b - a); L = np.linalg.norm(b - a); s = np.asarray(side, float); s = _unit(s - u * (s @ u)); f = np.cross(s, u); f = -f if f[2] < -1e-6 or (abs(f[2]) <= 1e-6 and f[1] < 0) else f; at = _rows(rows); lo, hi = rows[0][0], rows[-1][0]

    def d(q):
        q = q - a; t = q @ u / L; c = at(t); x, z = q @ s - c[:, 0], q @ f - c[:, 1]; w, deep = c[:, 2], np.where(z > 0, c[:, 3], c[:, 4]); r = (np.abs(x / w) ** p + np.abs(z / deep) ** p) ** (1 / p); m = np.minimum(w, deep)
        e = (r - 1) * m; over = np.maximum(np.maximum(lo - t, t - hi), 0) * L; return np.where(over > 0, np.hypot(np.maximum(e + m * .6, 0), over) - m * .6, e)
    return d


class Cloth:
    """A net with the directions of its skin (n) and the shares of the bones (w) at each corner. What is cut from it, thickened or drawn on it keeps both, so that layers that lie together move together."""
    def __init__(self, v, f, n, w, rig): self.v, self.f, self.n, self.w, self.rig, self.rim, self.inner = np.asarray(v, float), np.asarray(f, int), np.asarray(n, float), np.asarray(w, float), rig, None, None

    def cut(self, *keep):
        """Takes away what is where a function of the places is below 0, with a clean edge. Several: one after another."""
        c = self
        for g in keep:
            k = np.asarray(g(c.v), float); k = np.where(np.abs(k) < 1e-5, 1e-5, k); v, n, w, out, new = list(c.v), list(c.n), list(c.w), [], {}

            def mid(i, j):
                key = (i, j) if i < j else (j, i)
                if key not in new: i, j = key; t = k[i] / (k[i] - k[j]); new[key] = len(v); v.append(c.v[i] + (c.v[j] - c.v[i]) * t); n.append(_unit(c.n[i] + (c.n[j] - c.n[i]) * t)); w.append(c.w[i] + (c.w[j] - c.w[i]) * t)
                return new[key]
            for tri in c.f.tolist():
                up = [k[i] > 0 for i in tri]
                if all(up): out.append(tri)
                elif any(up):
                    one = up.index(True) if sum(up) == 1 else up.index(False); a, b, d = tri[one], tri[(one + 1) % 3], tri[(one + 2) % 3]; p, q = mid(a, b), mid(a, d)
                    if sum(up) == 1: out.append([a, p, q])
                    else: out += [[p, b, d], [p, d, q]]
            c = Cloth(v, out, n, w, c.rig)._used()
        return c

    def _used(self):
        f = self.f.reshape(-1, 3); ids, back = np.unique(f, return_inverse=True); return Cloth(self.v[ids], back.reshape(-1, 3), self.n[ids], self.w[ids], self.rig)

    def finer(self, times=1):
        """The same skin with four faces for each one: before cutting something small and round out of it."""
        c = self
        for _ in range(times):
            e = np.sort(np.concatenate([c.f[:, [0, 1]], c.f[:, [1, 2]], c.f[:, [2, 0]]]), 1); e, back = np.unique(e, axis=0, return_inverse=True); a, b, d = back.reshape(3, -1) + len(c.v); i, j, k = c.f.T; half = lambda x: (x[e[:, 0]] + x[e[:, 1]]) / 2
            c = Cloth(np.r_[c.v, half(c.v)], np.concatenate([np.stack(t, 1) for t in ((i, a, d), (a, j, b), (d, b, k), (a, b, d))]), _unit(np.r_[c.n, half(c.n)]), np.r_[c.w, half(c.w)], c.rig)
        return c

    def out(self, far): """The same, so many metres outwards: a number, or a function of the places."""; return Cloth(self.v + self.n * np.broadcast_to(far(self.v) if callable(far) else far, (len(self.v),))[:, None], self.f, self.n, self.w, self.rig)

    def edges(self):
        e = np.concatenate([self.f[:, [0, 1]], self.f[:, [1, 2]], self.f[:, [2, 0]]]); key = np.sort(e, 1); _, back, many = np.unique(key, axis=0, return_inverse=True, return_counts=True); return e[many[back.ravel()] == 1]

    def thick(self, far=.005):
        """Cloth with an inner side and a turned edge, as it has wherever it ends."""
        n = len(self.v); e = self.edges(); side = np.zeros((n, 3)); d = self.v[e[:, 1]] - self.v[e[:, 0]]; way = np.cross(d, self.n[e[:, 0]]); np.add.at(side, e[:, 0], way); np.add.at(side, e[:, 1], way); ids = np.unique(e); new = np.zeros(n, int); new[ids] = np.arange(len(ids)); side = _unit(side[ids]); m = len(ids)
        v = np.r_[self.v, self.v - self.n * far, self.v[ids], self.v[ids] - self.n[ids] * far]; N = np.r_[self.n, -self.n, side, side]; a, b = new[e].T; rim = np.r_[np.stack([b, a, a + m], 1), np.stack([b, a + m, b + m], 1)] + 2 * n
        c = Cloth(v, np.r_[self.f, self.f[:, ::-1] + n, rim], N, np.r_[self.w, self.w, self.w[ids], self.w[ids]], self.rig); c.inner = (len(self.f), 2 * len(self.f)); return c

    def part(self, name, tone, inside=None):
        """A piece of the forge. inside: the tone of its lining."""
        p = Part(name, [tuple(map(float, x)) for x in self.v], [tuple(map(int, t)) for t in self.f], tone); p.facing_as = [tuple(map(float, x)) for x in self.n]; p.shares = _four(self.w); p.inner = self.inner
        if self.inner and inside: a, b = self.inner; p.tones[a:b] = [inside] * (b - a)
        return p

    # --- what is drawn on it
    def border(self, name, wide=.004, tone=INK):
        """The dark line along the edge of a thin stiff piece (a lapel, a flap), as one clean strip in its own plane: round a hard point the usual line tears. Draw it instead of that one: part.line = [0] * len(part.v)."""
        n = len(self.v); e = self.edges(); d = _unit(self.v[e[:, 1]] - self.v[e[:, 0]]); way = np.cross(d, self.n[e[:, 0]]); side = np.zeros((n, 3)); many = np.zeros(n)
        for k in (0, 1): np.add.at(side, e[:, k], way); np.add.at(many, e[:, k], 1)
        ids = np.unique(e); new = np.zeros(n, int); new[ids] = np.arange(len(ids)); u = _unit(side[ids]); part_ = np.linalg.norm(side[ids], axis=1) / np.maximum(many[ids], 1); reach = wide / np.maximum(part_, .45); m = len(ids); a, b = new[e].T
        v = np.r_[self.v[ids] - u * .0006, self.v[ids] + u * reach[:, None]]; return Cloth(v, np.r_[np.stack([b, a, a + m], 1), np.stack([b, a + m, b + m], 1)], np.r_[self.n[ids], self.n[ids]], np.r_[self.w[ids], self.w[ids]], self.rig).part(name, tone).set(unlit=True, double=True)

    def place(self, q):
        """A place on it: (x, y, z) goes to the nearest; ('front' | 'back' | 'left' | 'right', across, y) to the one seen from there. Gives place, direction, shares."""
        if not hasattr(self, 'tree'): m = self.inner[0] if self.inner else len(self.f); self.tree = rays.Tree(self.v, self.f[:m])
        if isinstance(q[0], str):
            way, a, y = q; back = {'front': (0, 0, -1), 'back': (0, 0, 1), 'left': (-1, 0, 0), 'right': (1, 0, 0)}[way]; start = {'front': (a, y, 3), 'back': (a, y, -3), 'left': (3, y, a), 'right': (-3, y, a)}[way]; far, k = self.tree.hit(start, back)
            if k[0] >= 0: q = np.asarray(start, float) + np.asarray(back, float) * far[0]
            else: q = (a, y, .1 if way == 'front' else -.1) if way in ('front', 'back') else (.1 if way == 'left' else -.1, y, a)
        p, k, _ = self.tree.nearest(q); t = self.f[k[0]]; s = rays.shares(self.v, self.f[k], p)[0]; return p[0], _unit(s @ self.n[t]), s @ self.w[t]

    def ink(self, name, path, wide, tone=INK, off=.0022, lean=0., steps=3):
        """
        A solid wedge or a line drawn on it, as in cel paint: through the places of `path`, `wide` metres at each of them (0 at the ends that run out in a point). lean: -1 to 1, how much of its width is on one side: a fold is straight on one
        side and full on the other. It lies on the cloth and moves with it.
        """
        got = [self.place(q)[0] for q in path]; row = _rows([(i, *p, w) for i, (p, w) in enumerate(zip(got, wide))]); m = (len(got) - 1) * steps + 1; c = row(np.linspace(0, len(got) - 1, m)); mid, wide = c[:, :3], c[:, 3]
        for i in range(m): mid[i] = self.place(mid[i])[0]
        along = _unit(np.gradient(mid, axis=0)); v, n, w = [], [], []
        for i in range(m):
            _, N, _ = self.place(mid[i]); across = _unit(np.cross(N, along[i]))
            for k in (-1 + lean, lean * .5, 1 + lean): p, N, W = self.place(mid[i] + across * wide[i] * .5 * k); v.append(p + N * off); n.append(N); w.append(W)
        f = [t for i in range(m - 1) for j in (0, 1) for a in (i * 3 + j,) for t in ((a, a + 1, a + 4), (a, a + 4, a + 3))]; v = np.array(v); t = v[list(f[len(f) // 2])]
        if np.cross(t[1] - t[0], t[2] - t[0]) @ n[f[len(f) // 2][0]] < 0: f = [(a, d, b) for a, b, d in f]
        return Cloth(v, f, n, w, self.rig).part(name, tone).set(unlit=True, double=True)


def _four(w):
    out = []
    for r in np.asarray(w): top = np.argsort(-r)[:4]; top = top[r[top] > .004]; k = r[top].sum() or 1.; out.append([(int(j), float(r[j] / k)) for j in top] + [(0, 0.)] * (4 - len(top)))
    return out


def shares(rig, v, f, wide=.14, only=None, power=5.):
    """How much each bone moves each corner: by nearness to its stretch of flesh, never across to the other leg or arm, and then spread along the skin until the passage from one bone to the next is `wide` metres."""
    bones = [b for b in rig.bones() if only is None or any(k in rig.names[rig.joints[b[0]]].lower() for k in only)]; v = np.asarray(v, float); near = np.full((len(v), len(rig.joints)), np.inf)
    for j, a, b, girth in bones:
        a, b = np.asarray(a, float), np.asarray(b, float); ab = b - a; t = np.clip((v - a) @ ab / max(ab @ ab, 1e-12), 0, 1); d = np.maximum(np.linalg.norm(v - a - t[:, None] * ab, axis=1), 1e-4) / girth; x = rig.bind[rig.joints[j]][12]
        if abs(x) > .015: d = d / np.maximum(_ease((v[:, 0] * np.sign(x) + .035) / .07), 1e-3)
        near[:, j] = np.minimum(near[:, j], d)
    w = (near.min(1, keepdims=True) / near) ** power; w[w < .02] = 0; w /= w.sum(1, keepdims=True); e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0); long_ = np.median(np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1)); many = np.bincount(e.ravel(), minlength=len(v))[:, None]
    for _ in range(int(np.clip((wide / 2.6 / long_) ** 2 * 2, 1, 60))): s = np.zeros_like(w); np.add.at(s, e[:, 0], w[e[:, 1]]); np.add.at(s, e[:, 1], w[e[:, 0]]); w = .5 * w + .5 * s / np.maximum(many, 1)
    return w


class Body:
    """Measures of somebody on the bones of `rig`, as shares of a grown woman's or man's of that height; 1 leaves them as they are."""
    def __init__(self, rig, shoulders=1., chest=1., waist=1., hips=1., arms=1., legs=1., bust=1., cell=.0085):
        self.rig, self.cell, self.m = rig, cell, dict(shoulders=shoulders, chest=chest, waist=waist, hips=hips, arms=arms, legs=legs, bust=bust); j = lambda r, s='l': np.array(body.joint(rig, r, s), float)
        self.j = {r + s: j(r, s) for r in ('arm', 'fore', 'hand', 'thigh', 'shin', 'foot', 'toe') for s in 'lr'}; self.neck, self.head = j('neck'), j('head'); self.h, self.k = self.j['thighl'][1], (self.neck[1] - self.j['thighl'][1]) / .476

    def y(self, t): """Height of a place of the trunk: 0 at the hip joint, 1 at the root of the neck."""; return self.h + t * (self.neck[1] - self.h)

    # --- the masses
    def _trunk(self, loose, hang=0., low=-.16):
        m, k = self.m, self.k; w = lambda x, a: x * k * a + loose; c, wa, h, z = m['chest'], m['waist'], m['hips'], self.neck[2] * .55
        rows = [(-.16, .110, .068, .096, h), (-.04, .146, .080, .110, h), (.08, .146, .082, .106, h), (.22, .128, .079, .090, (h + wa) / 2), (.36, .101, .074, .074, wa), (.48, .104, .078, .078, wa), (.62, .121, .092, .090, c), (.76, .132, .096, .098, c), (.87, .124, .078, .096, c), (.95, .088, .058, .078, c), (1.02, .058, .048, .056, 1.)]
        if hang: top = next(r for r in rows if r[0] == .76); rows = [(t, max(a * x, hang * top[1] * c) / x, max(f, hang * top[2] * .97), max(b, hang * top[3] * .97), x) if t < .76 else (t, a, f, b, x) for t, a, f, b, x in rows]
        zs = lambda t: z + (.016 if t < .2 else .010 * (1 - abs(t - .7))) * k
        return [stack((0, self.y(0), 0), (0, self.y(1), 0), [(t, 0., zs(t), w(a, x), w(f, .5 + .5 * x), w(b, .5 + .5 * x)) for t, a, f, b, x in rows if t >= low], p=2.25)]

    def _chest(self, loose):
        k, b, y, q = self.k, self.m['bust'], self.y(.66), min(1., self.m['chest'] / .88); z = self.neck[2] * .55
        out = [dense.ball((s * .056 * k, y, z + .066 * k), .050 * k * b + loose * .7) for s in (1, -1)] if b > 0 else []
        for s, n in ((1, 'l'), (-1, 'r')):
            a = self.j['arm' + n]; out.append(dense.limb((s * .026 * k, self.y(1.0), self.neck[2] + .006), a + [-.004 * s, -.012 * k, .002], .032 * k + loose * .6, .038 * k * self.m['shoulders'] + loose * .9))          # from the neck to the shoulder
            out.append(dense.limb(a + [-.028 * s, -.030 * k, .030 * k], (s * .060 * k * q, self.y(.74), z + .070 * k * q), .034 * k * q + loose * .6, .030 * k * q + loose * .5)); out.append(dense.limb(a + [-.030 * s, -.040 * k, -.022 * k], (s * .090 * k * q * q, self.y(.60), z - .055 * k * q), .038 * k * q + loose * .6, .030 * k * q + loose * .5))          # the two edges of the armpit
        return out

    def _arm(self, n, loose, to=1., sleeve=None):
        a, b, c = self.j['arm' + n], self.j['fore' + n], self.j['hand' + n]; g, k = self.m['arms'], self.k; r = lambda x: x * k * g + loose; s = 1 if n == 'l' else -1; side = (s, .9, 0)
        up = [(-.06, -.014, 0, r(.036), r(.042), r(.044)), (.07, -.008, .002, r(.042) * self.m['shoulders'], r(.047), r(.050)), (.25, .003, .002, r(.043), r(.046), r(.046)), (.55, 0, .001, r(.037), r(.041), r(.040)), (.85, 0, 0, r(.033), r(.034), r(.036)), (1.04, 0, 0, r(.033), r(.033), r(.036))]
        low = [(-.06, 0, 0, r(.033), r(.033), r(.036)), (.10, .001, .002, r(.036), r(.037), r(.036)), (.26, .001, .002, r(.037), r(.037), r(.035)), (.55, 0, 0, r(.030), r(.030), r(.029)), (.82, 0, 0, r(.0235), r(.0245), r(.024)), (1.02, 0, 0, r(.022), r(.025), r(.025))]
        if sleeve: up, low = ([(t, x, z, w * q(t + i), f * q(t + i), e * q(t + i)) for t, x, z, w, f, e in rows] for i, rows, q in ((0, up, sleeve), (1, low, sleeve)))
        return [stack(a, b, up, side), stack(b, c, [x for x in low if x[0] <= to + .25], side)]

    def _leg(self, n, loose, shape=None):
        a, b, c = self.j['thigh' + n], self.j['shin' + n], self.j['foot' + n]; g, k = self.m['legs'], (self.j['thighl'][1] - self.j['footl'][1]) / .81; s = 1 if n == 'l' else -1; r = lambda x, t: x * k * g * (shape(t) if shape else 1.) + loose
        rows = [(-.10, .004, -.014, .052, .070, .088), (.03, .004, -.008, .080, .084, .096), (.16, .002, .002, .078, .083, .086), (.32, -.002, .010, .067, .073, .074), (.44, -.004, .016, .054, .060, .060), (.505, -.004, .020, .0485, .054, .053), (.57, -.003, .012, .049, .050, .058), (.67, .001, .002, .055, .048, .066), (.72, .001, .000, .052, .046, .062), (.77, .001, .000, .047, .043, .056), (.90, 0, .002, .034, .036, .040), (1.0, 0, .004, .032, .036, .038)]
        line = a + (c - a) * np.array([t for t, *_ in rows])[:, None]; out = []
        for (t, x, y, w, f, e), q in zip(rows, line): W = r(w, t); gap = .007 + .016 * float(_ease((t + .02) / .12)); out.append((t, max(x * k, W + gap - abs(q[0])) * s, y * k, W, r(f, t), r(e, t)))          # what is wider goes outwards: the legs never melt into a skirt
        return [stack(a, c, out)]

    def grow(self, fields, low, high, faces, melt=.045, soft=.012, wide=.14, only=None, cell=None):
        """One skin round all these masses, made light, with its directions read from the masses themselves (soft: how much small relief they leave out, so that the edge of the shade is one clean curve) and its shares of the bones."""
        field = dense.melt(melt, *fields) if len(fields) > 1 else fields[0]; fat = dense.grow(field, low, high, cell or self.cell); few = dense.light(fat, faces, iron=2); v, f = few.v, few.tris(); n = np.stack([field(v + d) - field(v - d) for d in np.eye(3) * soft], 1)
        return Cloth(v, f, _unit(n), shares(self.rig, v, f, wide, only), self.rig)

    # --- skins to cut garments from
    def trunk(self, sleeves=False, loose=.004, faces=2600, sleeve=None, to=1., hang=0.):
        """Neck to seat in one skin, with the shoulders; with the arms if `sleeves`. loose: metres of air and cloth over the body; sleeve(t): how much wider than the arm, t 0 at the shoulder, 1 at the elbow, 2 at the wrist; hang: 0 close to the waist, 1 straight down from the chest."""
        fields = self._trunk(loose, hang) + self._chest(loose)
        for n in 'lr': fields += self._arm(n, loose, to, sleeve) if sleeves else [stack(self.j['arm' + n], self.j['fore' + n], [(-.05, -.012, 0, .038 * self.k, .046 * self.k, .048 * self.k), (.16, -.004, .002, .042 * self.k, .047 * self.k, .049 * self.k)], (1 if n == 'l' else -1, .9, 0))]
        far = abs(self.j['handl'][0]) + .09 if sleeves else abs(self.j['arml'][0]) + .16; c = self.grow(fields, (-far, self.y(-.45), -.30), (far, self.y(1.2), .30), faces, only=None if sleeves else ('spine', 'pelvis', 'hip', 'chest', 'neck', 'clavicle', 'shoulder', 'upperarm', 'arm', 'thigh'))
        return self._sort(c) if sleeves else c

    def sleeve_(self, v):
        """How much each place belongs to an arm and not to the trunk, 0 to 1, and how far down that arm it is (0 the shoulder, 1 the elbow, 2 the wrist)."""
        t = self._trunk(0)[0](v); d, at = np.full(len(v), np.inf), np.zeros(len(v))
        for n in 'lr':
            for i, (a, b) in enumerate(((self.j['arm' + n], self.j['fore' + n]), (self.j['fore' + n], self.j['hand' + n]))): ab = b - a; h = np.clip((v - a) @ ab / (ab @ ab), 0, 1); e = np.linalg.norm(v - a - h[:, None] * ab, axis=1) - .038 * self.k; near = e < d; d = np.where(near, e, d); at = np.where(near, h + i, at)
        return _ease((t - d) / .05 + .5), at

    def _sort(self, c):
        """A sleeve hangs beside the trunk and is not drawn along by it, nor the trunk by the forearm."""
        own, at = self.sleeve_(c.v); arm = np.array([any(k in self.rig.names[j].lower() for k in ('arm', 'hand', 'elbow', 'wrist', 'finger', 'thumb')) for j in self.rig.joints]); w = c.w.copy(); own = own * _ease((at - .15) / .35); w[:, ~arm] *= (1 - own)[:, None]
        fore = np.array([any(k in self.rig.names[j].lower() for k in ('lowerarm', 'forearm', 'hand')) for j in self.rig.joints]); w[:, fore] *= np.where(at < .6, 0, _ease((own - .1) / .5))[:, None]; c.w = w / np.maximum(w.sum(1, keepdims=True), 1e-9); return c

    def hem(self, y):
        """Where a jacket ends on the body: below y goes, but for the sleeves that hang beside it."""
        def g(v): own, at = self.sleeve_(v); return np.where((own > .5) & (at > .45), np.abs(v[:, 1] - y) + .01, v[:, 1] - y)
        return g

    def legs(self, loose=.004, faces=2600, shape=None, seat=1.):
        """Waist to ankles in one skin. shape(t): how much wider than the leg, t 0 at the hip, 1 at the ankle."""
        k = self.k; z = self.neck[2] * .55; seat_ = [dense.ball((s * .066 * k, self.y(.02), z - .050 * k), .068 * k * seat * self.m['hips'] + loose) for s in (1, -1)]; up = self.y(.55); hip = dense.cut(dense.melt(.05, *self._trunk(loose, low=.02), *seat_), lambda p: up - p[:, 1])
        return self.grow([dense.union(*(dense.melt(.022, hip, *self._leg(n, loose, shape)) for n in 'lr'))], (-.32, self.j['footl'][1] - .09, -.32), (.32, up + .05, .32), faces, wide=.16, only=('spine', 'pelvis', 'hip', 'thigh', 'leg', 'calf', 'shin'))

    def arm(self, n, loose=0., faces=420):
        """One bare arm from the shoulder to the wrist."""
        a, c = self.j['arm' + n], self.j['hand' + n]; lo, hi = np.minimum(a, c) - .12, np.maximum(a, c) + .12; return self.grow(self._arm(n, loose), lo, hi, faces, only=('arm', 'hand'), cell=.006)

    def hand(self, n, faces=620, girth=1., loose=0.):
        """One hand in a single skin, its fingers of few clear planes, round the bones of the bank. loose: a glove."""
        q = body.finger_chains(self.rig, n); c, fore = self.j['hand' + n], self.j['fore' + n]; way = _unit(c - fore); long_ = [np.array(p) for k, p in q.items() if k != 'thumb']; fs = []; g = girth * self.k
        if not long_: raise SystemExit('this bank has no bones for the fingers: body.hand makes a closed hand')
        row = _unit(long_[0][0] - long_[-1][0]); flat = _unit(np.cross(way, row)); knuckles = (long_[0][0] + long_[-1][0]) / 2; L = np.linalg.norm(knuckles - c)
        fs.append(stack(c - way * .03, knuckles, [(-.25, 0, 0, .024 * g + loose, .019 * g + loose, .019 * g + loose), (.25, 0, 0, .025 * g + loose, .0175 * g + loose, .0175 * g + loose), (.6, 0, 0, .035 * g + loose, .0155 * g + loose, .0165 * g + loose), (1.02, 0, 0, .038 * g + loose, .0125 * g + loose, .0125 * g + loose)], row, p=2.6))
        for name, p in q.items():
            p = [np.array(x) for x in p]; thumb = name == 'thumb'; fat = {'thumb': .0104, 'index': .0084, 'middle': .0087, 'ring': .0083}.get(name, .0074) * g; end = p[-1] + _unit(p[-1] - p[-2]) * (.004 if len(p) > 3 else .018); path = [*p, end] if not thumb else [*p[1:], end]
            if thumb: fs.append(dense.limb(c + way * .012 + row * .012, p[1], .0150 * g + loose, .0128 * g + loose))
            for i, (a, b) in enumerate(zip(path, path[1:])): fs.append(dense.limb(a, b, fat * (1.06 - .05 * i) + loose, fat * (1. - .06 * i) + loose))
        every = np.array([x for p in q.values() for x in p] + [c - way * .05]); return self.grow(fs, every.min(0) - .04, every.max(0) + .04, faces, melt=.0045, soft=.003, wide=.018, only=('hand', 'finger', 'thumb', 'index', 'middle', 'ring', 'pinky', 'little'), cell=.0024)

    def boot(self, n, high=.20, loose=.006, toe=.122, heel=.052, faces=700):
        """A boot up to `high` metres over the ankle, flat below, with the two soft creases of leather at the ankle. toe, heel: how far it reaches before and behind the ankle's own line."""
        k, a = self.k, self.j['foot' + n]; x, y, z = a; up = self.j['shin' + n]; u = (up - a) / (up - a)[1]; r = lambda w: w * k + loose; h = high
        shaft = stack(a - u * .05, a + u * (h + .03), [(0., 0, 0, r(.030), r(.034), r(.042)), (.20, 0, .002, r(.030), r(.036), r(.041)), (.30, 0, .002, r(.036), r(.043), r(.044)), (.38, 0, .002, r(.032), r(.037), r(.040)), (.48, 0, .002, r(.038), r(.043), r(.046)), (.60, 0, 0, r(.040), r(.042), r(.050)), (1., 0, 0, r(.049), r(.049), r(.063))])
        foot = stack((x, 0, z - heel * k), (x, 0, toe * k), [(0., 0, .034, .034, .040, .040), (.16, 0, .036, .036, .044, .042), (.34, 0, .038, .037, .046, .044), (.55, 0, .032, .042, .036, .038), (.76, 0, .028, .045, .034, .030), (.93, 0, .026, .039, .031, .028), (1., 0, .022, .028, .024, .022)], p=2.2)
        return self.grow([dense.cut(dense.melt(.035, shaft, foot), lambda p: p[:, 1])], (x - .11, -.03, z - .16), (x + .11, a[1] + h + .08, toe * k + .09), faces, wide=.07, only=('foot', 'ball', 'toe', 'calf', 'shin', 'lowerleg'), cell=.0065).cut(self.slope(a + u * h, -u))

    def skirt(self, waist, hem, wide=.24, pleats=8, tone='#39456e', dark=None, name='skirt', strips=10, deep=None, fold=.10, bell=.8):
        """
        A flared skirt from `waist` down to `hem` (heights), `wide` metres from its middle at the hem, `deep` from the front to the middle. It falls in `pleats` soft folds, no two alike: each hollow is a wedge of the dark tone that is born under the waist and opens at the hem; fold: how deep they are
        there. bell: 1 a cone, below 1 fuller near the waist. It hangs on chains of its own, so that the knee pushes it and does not come through: call swing() when every piece is made.
        """
        k, z, deep = self.k, self.neck[2] * .55, deep or wide * .9; a0, b0 = .100 * k * self.m['waist'], .084 * k * self.m['waist']; rows = 8; one = lambda i, s: math.sin(i * 2.4 + s) * .5; turn = [(i + .32 * one(i, .4)) / pleats * math.tau for i in range(pleats)]
        at = lambda t, a, far=1., y=0.: ((a0 + (wide - a0) * t ** bell) * far * math.sin(a), waist + (hem - waist) * t + y, z + (b0 + (deep - b0) * t ** bell) * far * math.cos(a)); v, f, tones, light, way = [], [], [], [], []
        for j in range(rows + 1):
            t = j / rows
            for i, a in enumerate(turn):
                n = turn[(i + 1) % pleats] + (math.tau if i == pleats - 1 else 0); gap = n - a; born = .12 + .25 * (one(i, 2.) + .5); open_ = (.03 + .17 * (1 + one(i, 1.))) * max(.02, (t - born) / (1 - born)) * gap; d = fold * (1 + one(i, 3.)) * t
                for x, far, y in ((a - 0., 1 - d * .8, .006 * t), (a + open_, 1 - d * .1, .002 * t), (a + gap * .45, 1 + d * .45, -.004 * t), (n - open_ * .5, 1 + d * .05, 0.)):
                    v.append(at(t, x, far, y)); p = at(t, x); light.append(_unit((math.sin(x), .22, math.cos(x)))); way.append(_unit((math.sin(x), -1.2 if j == rows else 0., math.cos(x))))
        v += [(q[0] * .94, q[1] + .003, z + (q[2] - z) * .94) for q in v[-pleats * 4:]]; light += light[-pleats * 4:]; way += way[-pleats * 4:]; cols = pleats * 4          # its hem is turned in, and there the dark line has where to lie
        for j in range(rows + 1):
            for i in range(cols): a, b = j * cols + i, j * cols + (i + 1) % cols; f += [(a, a + cols, b + cols), (a, b + cols, b)]; tones += [dark or tone if i % 4 in (0, 3) else tone] * 2
        names = [f'{name}{i}' for i in range(strips)]; pelvis = self.rig.names[self.rig.parent[self.rig.role('thigh', 'l')]]
        for i, n in enumerate(names): self.rig.hang(n, pelvis, [at(t, math.tau * i / strips) for t in (0, .33, .66, 1.)])
        p = Part(name, v, f, tone).set(bones=[b for b in self.rig.names if b.startswith(name)], crease=180); p.tones = tones; p.facing_as, p.spread = ([tuple(map(float, x)) for x in y] for y in (light, way)); return p

    def leaves(self, name, paths, wide, parent, tone='#ffc93c', thick=.008, up=(0, 1, 0)):
        """
        Flat tails of cloth that fly: the ends of a scarf, of a sash, of a ribbon. paths: for each, three places or more from its knot to its point; wide: half its width where it is broadest. Each has its own chain, hung from the bone `parent`: make it move with rig.sway(clip, only=name).
        """
        out = []
        for i, path in enumerate(paths):
            n = f'{name}{i}'; self.rig.hang(n, parent, path); row = _rows([(k, *q) for k, q in enumerate(path)]); m = 10; c = row(np.linspace(0, len(path) - 1, m + 1)); along = _unit(np.gradient(c, axis=0)); rows, looks = [], []
            for j in range(m + 1):
                t = j / m; side = _unit(np.asarray(up, float) - along[j] * (along[j] @ np.asarray(up, float))); face = np.cross(along[j], side); w = wide * (.28 + .72 * math.sin(math.pi / 2 * min(1., t / .55)) ** 1.3 if t < .55 else (1 - ((t - .55) / .45) ** 1.2)); wave = .10 * wide * math.sin(t * 6 + i * 2)
                rows.append([tuple(map(float, c[j] + side * w * x + face * (wave + .22 * w * (1 - x * x)))) for x in (-1, -.5, 0, .5, 1)]); looks.append([tuple(map(float, _unit(face + side * .25 * x + (0, .25, 0)))) for x in (-1, -.5, 0, .5, 1)])
            out.append(leaf(f'{name}_tail{i}', rows, looks, thick, tone).set(bones=[n], crease=180))
        return out

    def swing(self, clips=('Idle', 'Walk', 'Run'), name='skirt', legs=.11):
        """Lets the skirt hang and swing in these clips, its strips together, outside both legs: thigh, shin, and the heel that comes up behind in a crouch."""
        r = self.rig; bone = lambda x, s: r.names[r.role(x, s)]
        for c in clips: r.sway(c, stiff=.25, closed=name, only=name, keep_out=[(bone(a, s), bone(b, s), legs * g * self.k) for s in 'lr' for a, b, g in (('thigh', 'shin', 1.), ('shin', 'foot', .75), ('foot', 'toe', .6))])

    def collar(self, low=.0, high=.065, girth=1., ahead=.006, faces=260):
        """A close collar round the neck, in the way the neck goes, its edge nearly level. low, high: metres from its root; ahead: how far it stands before the neck."""
        k = self.k; u = _unit(self.head - self.neck); a = self.neck - u * .05 + (0, 0, ahead); r = lambda w: w * k * girth; f = stack(a, a + u * .2, [(0, 0, 0, r(.052), r(.050), r(.050)), (.25, 0, 0, r(.047), r(.046), r(.046)), (1, 0, 0, r(.041), r(.043), r(.043))]); c = self.grow([f], a - .11, a + u * .2 + .11, faces, only=('neck', 'spine', 'head'), wide=.05, cell=.006)
        return c.cut(self.slope(self.neck + u * low, u), self.slope(self.neck + u * high, -_unit(u + (0, .6, 0))))

    def sheet(self, grid, like, thick=.005):
        """A stiff flat piece through rows of places (a lapel, a flap): it moves as the cloth `like` beside it."""
        g = np.asarray(grid, float); m, q = g.shape[:2]; v = g.reshape(-1, 3); f = np.array([t for i in range(m - 1) for j in range(q - 1) for a in (i * q + j,) for t in ((a, a + 1, a + q + 1), (a, a + q + 1, a + q))]); n = np.zeros_like(v); N = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        for c in range(3): np.add.at(n, f[:, c], N)
        return Cloth(v, f, _unit(n), np.stack([like.place(p)[2] for p in v]), self.rig).thick(thick)

    def by_arm(self, n, t, turn=0., far=.09):
        """A place beside the arm, for ink on a sleeve: t 0 the shoulder, 1 the elbow, 2 the wrist; turn: degrees round it, 0 in front, 90 outwards and above, 180 behind, -90 towards the body."""
        a, b, c = (self.j[r + n] for r in ('arm', 'fore', 'hand')); a, b, t = (a, b, t) if t <= 1 else (b, c, t - 1); u = _unit(b - a); s = 1 if n == 'l' else -1; up = np.array([s, .9, 0.]); up = _unit(up - u * (up @ u)); ahead = np.array([0, 0, 1.]); ahead = _unit(ahead - u * (ahead @ u)); w = math.radians(turn); return tuple(a + (b - a) * t + (ahead * math.cos(w) + up * math.sin(w)) * far)

    # --- where to cut, as functions for Cloth.cut
    def above(self, y): return lambda v: v[:, 1] - y
    def below(self, y): return lambda v: y - v[:, 1]
    def slope(self, place, way): """What lies on the side of `place` to which `way` points."""; p, w = np.asarray(place, float), _unit(way); return lambda v: (v - p) @ w
    def along(self, n, t):
        """What of arm `n` comes before t: 1 the elbow, 2 the wrist."""
        a, b, c = (self.j[r + n] for r in ('arm', 'fore', 'hand')); a, b, t = (a, b, t) if t <= 1 else (b, c, t - 1); u = _unit(b - a); p = a + (b - a) * t; s = 1 if n == 'l' else -1; return lambda v: np.where((v[:, 0] * s > 0) & (self.sleeve_(v)[0] > .5), (p - v) @ u, 1.)
    def after(self, n, t): g = self.along(n, t); return lambda v: -g(v)
    def open_(self, *rows):
        """Open in front: (y, half width) from top to bottom."""
        at = _rows(sorted((y, w) for y, w in rows)); return lambda v: np.where(v[:, 2] > self.neck[2] * .55, np.abs(v[:, 0]) - at(v[:, 1])[:, 0], .05)

    def throat(self, r): """A hole for the neck, r metres round it."""; a, u = self.neck, _unit(self.head - self.neck); return lambda v: np.where((v - a) @ u > -.012, np.linalg.norm((v - a) - ((v - a) @ u)[:, None] * u, axis=1) - r * self.k, 1.)

    def knuckles(self, n, t=.55):
        """Where a fingerless glove ends: what of the hand comes before t of the first bone of each finger."""
        q = {k: [np.array(x) for x in p] for k, p in body.finger_chains(self.rig, n).items()}; rows = [(p[1], p[2]) if k == 'thumb' else (p[0], p[1]) for k, p in q.items()]; tips = [p[-1] for p in q.values()]

        def g(v):
            best, out = np.full(len(v), np.inf), np.zeros(len(v))
            for (a, b), tip in zip(rows, tips): u = _unit(tip - a); L = np.linalg.norm(tip - a) + .02; h = (v - a) @ u; d = np.linalg.norm(v - a - np.clip(h, -.02, L)[:, None] * u, axis=1); near = d < best; best = np.where(near, d, best); out = np.where(near, (a + (b - a) * t - v) @ _unit(b - a), out)
            return out
        return g

    def tied(self, cloth, y, over=.10):
        """Cloth held by a belt at the height y: there and below it goes with the hips, as belt, buckle and skirt do; `over` metres higher it is free again. Before it is cut."""
        t = np.clip((cloth.v[:, 1] - y - .015) / over, 0, 1)[:, None]; w = np.zeros_like(cloth.w); w[:, self.rig.joints.index(self.rig.role('hips'))] = 1.; cloth.w = cloth.w * t + w * (1 - t); return cloth

    def ring(self, cloth, y, high, far, thick=.004, tilt=0.):
        """A band round a skin: belt, hem, collar. Cut from it at the height y, so it lies on it all round. tilt: metres that its front is lower."""
        f = lambda v: v[:, 1] + tilt * v[:, 2] / .1; return cloth.cut(lambda v: np.where(self.sleeve_(v)[0] > .5, -1., 1.) if np.abs(v[:, 0]).max() > .3 else np.ones(len(v)), lambda v: f(v) - (y - high / 2), lambda v: y + high / 2 - f(v)).out(far).thick(thick)
