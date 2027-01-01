"""
What is painted once serves again: the paint and the relief of one body go onto another one, a new net, a second people, the far distances. The first is stood as the second, bone by bone, and each dot of
the second takes the nearest skin that looks the same way and hangs from the same bone.

    f = finish.Finish('out/second')                              # what dense.bake left for the second body
    onto.carry(f, second_pieces, second_rig, 'out/first.glb')    # the first one, finished, with its bones and its pictures
    f.settle(...); f.save('out/second')

Without bones on both it goes by place alone: enough for a lighter net of the same thing. What is too far from any such skin is left as it was, and told.
"""
import numpy as np

from . import dense, over, rays, view
from .finish import step
from .rig import Rig, plain


def _skin(nets, rig, shares):
    """All corners of some nets with their shares of the bones: (places, directions, triangles, uv, which net each triangle is of, shares or None)."""
    at = np.cumsum([0] + [len(n.v) for n in nets]); v, n = np.concatenate([x.v for x in nets]), np.concatenate([x.n for x in nets]); f = np.concatenate([x.f + a for x, a in zip(nets, at)]); uv = np.concatenate([x.uv if x.uv is not None else np.zeros((len(x.v), 2)) for x in nets]); own = np.concatenate([np.full(len(x.f), i) for i, x in enumerate(nets)])
    return v, n, f, uv, own, None if shares is None else np.concatenate(shares)


def _file(path, only):
    """A finished .glb: its nets, its skeleton and the shares of each corner."""
    from . import look
    rig = Rig(path); found = [s for s in look.load(str(path)) if not s.hull and not s.cut and (not only or s.name.startswith(tuple(only)))]; nets, rows = [], []
    for s in found:
        nets += view.nets(s); w = np.zeros((len(s.p), len(rig.joints)))
        for i, r in enumerate(s.skin or ()):
            for j, x in r: w[i, j] += x
        rows.append(w)
    if not nets: raise SystemExit(f'onto: {path} has none of those pieces')
    return nets, rig, rows


def _own(pieces, rig):
    """The same for the body that gets the paint: light pieces of dense.py or parts, whose shares are in them or in the rig."""
    nets, rows = [], []
    for p in dense._list(pieces) if isinstance(pieces, (dense.Piece, list, tuple)) else [pieces]:
        nets += view.nets(p)
        if rig is None: continue
        if isinstance(p, dense.Piece): w = None if p.w is None else p.w[dense.corners(p)[4] if p.count <= 60_000 else slice(None)]
        else:
            w = np.zeros((len(p.v), len(rig.joints)))
            for i, r in enumerate(rig.weights(p)):
                for j, x in r: w[i, j] += x
            w = w if len(w) == len(nets[-1].v) else _by_place(np.array(p.v, float), w, nets[-1].v)
        if w is None: raise SystemExit(f'onto: {p.name!r} has no shares of the bones: wear.take(..., rig=...) or wear.follow() first, or call it without bones')
        rows.append(w)
    return nets, rows or None


def _by_place(v, w, q):
    """Shares for corners that were split or sorted anew, from the corners at the same places."""
    k = lambda a: np.rint(a * 1e5).astype(np.int64); u, first, back = np.unique(np.concatenate([k(v), k(q)]), axis=0, return_index=True, return_inverse=True); return w[np.minimum(first, len(v) - 1)[back.ravel()[len(v):]]]


def _stand(a, b, names):
    """For each bone of the first skeleton what stands it where the second has the same one: (turn and stretch 3 x 3, from, to). names: {name in the first: name in the second}, where they differ."""
    where = {plain(x): i for i, x in enumerate(b.names)}; to = {}
    for i, x in enumerate(a.names):
        y = plain((names or {}).get(x, x))
        if y in where: to[i] = where[y]
    at = lambda r, i: np.array(r.bind[i][12:15], float); out, lost = [], 0
    for j in a.joints:
        i = j
        while i >= 0 and i not in to: i = a.parent[i]                        # a bone that the second has not goes with the one before it
        if i < 0: out.append((np.eye(3), np.zeros(3), np.zeros(3))); lost += 1; continue
        kids = [k for k in a.children(i) if k in to and b.parent[to[k]] >= 0]; M = np.eye(3)
        if kids:
            k = max(kids, key=lambda k: np.linalg.norm(at(a, k) - at(a, i))); p, q = at(a, k) - at(a, i), at(b, to[k]) - at(b, to[i]); l, m = np.linalg.norm(p), np.linalg.norm(q)
            if l > .01 and m > .01: M = _from_to(p / l, q / m) @ (np.eye(3) + (m / l - 1) * np.outer(p / l, p / l))
        out.append((M, at(a, i), at(b, to[i])))
    return out, lost, [to.get(j, -1) for j in a.joints]


def _from_to(a, b):
    """The least turn that brings a onto b."""
    v, c = np.cross(a, b), float(a @ b)
    if c < -.9999: x = dense.unit(np.cross(a, [1., 0, 0] if abs(a[0]) < .9 else [0, 1., 0])); return 2 * np.outer(x, x) - np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)


def carry(f, pieces, rig, what, only=(), names=None, relief=1., far=.05, to=None, say=print):
    """
    f: a finish.Finish of the body that gets the paint. pieces, rig: that body, and its skeleton or None. what: the finished .glb that gives it, or (its nets, its rig, their shares). only: beginnings of the names of
    the pieces that give. to: of those that get. names: {bone of the first: bone of the second} where they are called otherwise. relief: how much of its relief goes along. far: metres beyond which no skin is taken.
    Colour, relief, roughness and metal go. Gives the share of the dots that found their skin; f.seen says which.
    """
    give, grig, gw = what if isinstance(what, tuple) else _file(what, only) if rig is not None else ([n for n in view.nets(what) if not only or n.name.startswith(tuple(only))], None, None)
    nets, rows = _own(pieces, rig); on = f.of(to); D = over._dots(f, nets, on); own, tri, s, ok = D; T, B, N, _ = over.frames(f, nets, on, D); i = np.flatnonzero(ok)
    V, VN, F, UV, whose, W = _skin(give, grig, gw); at = np.cumsum([0] + [len(n.v) for n in nets]); v2 = np.concatenate([n.v for n in nets]); tri2 = np.concatenate([n.f + a for n, a in zip(nets, at)])[np.cumsum([0] + [len(n.f) for n in nets])[own[i]] + tri[i]]; p = (v2[tri2] * s[i][..., None]).sum(1); way = N[i].astype(float); S, turn = V, None; groups = [(np.arange(len(i)), np.arange(len(F)))]
    if rig is not None and grig is not None:
        stand, lost, same = _stand(grig, rig, names)
        if lost > len(stand) / 2: raise SystemExit(f'onto: {lost} of {len(stand)} bones are called otherwise in the second skeleton: say names={{...}}')
        M = np.stack([m for m, _, _ in stand]); a = np.stack([x for _, x, _ in stand]); b = np.stack([x for *_, x in stand]); off = b - np.einsum('bij,bj->bi', M, a); turn = np.einsum('vb,bij->vij', W, M); S = np.einsum('vij,vj->vi', turn, V) + W @ off
        W2 = np.concatenate(rows); mine = np.zeros((len(tri2), W2.shape[1]), np.float32)
        for c in range(3): mine += W2[tri2[:, c]] * s[i][:, c:c + 1]
        number = {j: k for k, j in enumerate(rig.joints)}; same = np.array([number.get(x, -1) for x in same]); have = np.zeros((len(F), W2.shape[1]), np.float32)
        for k, x in enumerate(same):                                    # the shares of the giver, told in the bones of the one who gets
            if x >= 0: have[:, x] += W[F, k].mean(1)
        first = mine.argmax(1); groups = [(np.flatnonzero(first == k), np.flatnonzero(have[:, k] > .12)) for k in np.unique(first)]; groups = [(x, y if len(y) > 7 else np.arange(len(F))) for x, y in groups]
    tn = S[F]; tn = dense.unit(np.cross(tn[:, 1] - tn[:, 0], tn[:, 2] - tn[:, 0])); got, l, spot = np.full(len(i), -1), np.full(len(i), np.inf), p.copy()
    for mine_, theirs in groups:
        if len(mine_): q, w, z = rays.alike(S, F[theirs], tn[theirs], p[mine_], way[mine_], far); spot[mine_], l[mine_] = q, z; got[mine_] = np.where(w >= 0, theirs[w], -1)
    hit = got >= 0; i, g, q, n2 = i[hit], got[hit], spot[hit], way[hit]; c = F[g]; w = rays.shares(S, c, q)[..., None]; uv = (UV[c] * w).sum(1); gn = dense.unit((VN[c] * w).sum(1)); col, rough, metal, lean = np.zeros((len(i), 3), np.float32), np.full(len(i), .8, np.float32), np.zeros(len(i), np.float32), np.zeros((len(i), 3))
    for k, n in enumerate(give):
        m = np.flatnonzero(whose[g] == k)
        if not len(m): continue
        tone = (np.concatenate([x.tone for x in give])[c[m]] * w[m]).sum(1); col[m] = tone * (view.read(n.pictures['colour'], uv[m])[:, :3] if 'colour' in n.pictures else 1); rough[m], metal[m] = n.rough, n.metal
        if 'worn' in n.pictures: a = view.read(n.pictures['worn'], uv[m]); rough[m], metal[m] = a[:, 1] * n.rough, a[:, 2] * n.metal
        if 'normal' in n.pictures and relief: start = sum(len(x.v) for x in give[:k]); lean[m] = view._leant(n, c[m] - start, gn[m], view.read(n.pictures['normal'], uv[m])[:, :3] * 2 - 1) - gn[m]
    if relief and np.abs(lean).max() > 0:
        if turn is not None: R = (turn[c] * w[..., None]).sum(1); lean, gn = np.einsum('nij,nj->ni', R, lean), dense.unit(np.einsum('nij,nj->ni', R, gn))
        x = np.cross(gn, n2); d = (gn * n2).sum(1, keepdims=True); lean = lean * d + np.cross(x, lean) + x * (x * lean).sum(1, keepdims=True) / (1 + np.maximum(d, -.9))          # from the slope of its skin to the slope of this one
    sure = (1 - step(far * .6, far, l[hit]))[:, None].astype(np.float32); y, x_ = (a[i] for a in np.nonzero(on)); f.colour[y, x_] += (col - f.colour[y, x_]) * sure; f.rough[y, x_] += (rough - f.rough[y, x_]) * sure[:, 0]; f.metal[y, x_] += (metal - f.metal[y, x_]) * sure[:, 0]; f.seen = np.zeros_like(f.rough); f.seen[y, x_] = sure[:, 0]
    if relief: l3 = f.lean[y, x_]; d = np.stack([(lean * T[i]).sum(1), (lean * B[i]).sum(1)], 1) * relief * sure; l3[:, :2] += d * np.maximum(l3[:, 2:], .2); f.lean[y, x_] = l3 / np.linalg.norm(l3, axis=1, keepdims=True)
    share = float((sure > .5).sum() / max(1, on.sum())); say(f'  onto: {share * 100:.0f} % of it found its skin, {np.median(l[hit]) * 1000 if hit.any() else 0:.1f} mm away in the middle' + ('' if share > .97 else '. LOOK at the rest: f.seen says where')); return share
