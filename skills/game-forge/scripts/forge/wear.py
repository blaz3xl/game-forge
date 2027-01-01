"""
From the bench to the bones. What dense.py made, or any .glb that stands still, becomes pieces of the forge, and what is worn follows the body it lies on:

    from forge import glb, rig, wear
    bones = rig.Rig('bank.glb').fit(...); body = [...]                                # the person, in linen, as always
    coat = wear.take('out/coat.glb', 'out/pictures')                                  # its net, the way its points look, and the pictures it wears
    coat = wear.take(few, paint.save('out/coat'))                                     # the same straight from the light pieces of dense.py
    wear.follow(coat, bones, body, never=('hand', 'head'))                            # shares of the bones, read from the flesh under it
    glb.write('out/keeper.glb', body + coat, bones, ['Idle', 'Walk', 'Lift'])

By the distance to the bones alone a sleeve that hangs near the hip follows the leg, and a collar the chin. From the flesh under it cloth bends where the body
bends; what hangs free of it goes more evenly, as cloth does.
"""
import os
import re
from collections import defaultdict
from pathlib import Path

from .glb import Glb, unlinear
from .rig import plain
from .shape import Part, clamp, mul, size, sub, add

ENDS = {'image/png': '.png', 'image/jpeg': '.jpg', 'image/webp': '.webp'}


def made(pieces, pictures=None, rig=None):
    """Light pieces of dense.py as pieces of the forge. pictures: what Finish.save() or dense.plain() gave. With the rig, the shares of the bones that a piece has of its own (Piece.w) go with it, four to a corner."""
    from . import dense
    pics = {dense.SAME.get(k, k): str(v) for k, v in (pictures or {}).items() if v and os.path.exists(v)}; out = []
    for p in dense._list(pieces):
        v, n, uv, f, of = dense.corners(p); q = Part(p.name, [tuple(map(float, x)) for x in v], [tuple(map(int, t)) for t in f], '#ffffff'); q.facing_as = [tuple(map(float, x)) for x in n]; q.rough, q.metal = (1., 1.) if 'orm' in pics else (.8, 0.)
        if uv is not None: u = [tuple(map(float, x)) for x in uv]; q.uv = [[u[i] for i in t] for t in q.f]; q.image, q.normal, q.worn = pics.get('base'), pics.get('normal'), pics.get('orm')
        if not q.image: q.tones = ['#99908a'] * len(q.f)
        if p.w is not None and rig is not None:
            if p.w.shape[1] != len(rig.joints): raise SystemExit(f'wear: {p.name!r} has shares of {p.w.shape[1]} bones, and this skeleton has {len(rig.joints)}')
            rows = []
            for r in p.w[of]:
                top = sorted(((int(j), float(r[j])) for j in r.nonzero()[0] if r[j] > .004), key=lambda x: -x[1])[:4]; whole = sum(x for _, x in top) or 1.; rows.append([(j, x / whole) for j, x in top] + [(0, 0.)] * (4 - len(top)))
            rig.told[id(q)] = (q, rows)
        out.append(q)
    return out


def take(path, pictures=None, rig=None):
    """
    Light pieces of dense.py go through made(). Of a file:
    The pieces of a still .glb, one for each material of each net, with its colour, its painted light, its holes, its glass and its shine. Its pictures are written
    into the folder `pictures`, beside the file if unsaid. What hangs already from bones is not still: that is said and not guessed.
    """
    if not isinstance(path, (str, Path)): return made(path, pictures, rig)
    g = Glb(path); doc, out, seen = g.doc, [], {}; at = Path(pictures or Path(path).with_suffix('')); every = doc.get('textures', [])

    def picture(where):
        if not where: return None
        t = every[where['index']]; i = t.get('extensions', {}).get('EXT_texture_webp', t).get('source')
        if i not in seen:
            im = doc['images'][i]; at.mkdir(parents=True, exist_ok=True); name = re.sub(r'[^\w-]+', '_', im.get('name') or f'picture_{i}')
            seen[i] = at / (name + ENDS.get(im.get('mimeType'), '.png')); seen[i].write_bytes(g.picture(i))
        return str(seen[i])

    for node in doc.get('nodes', []):
        if 'mesh' not in node: continue
        if any(k in node for k in ('translation', 'rotation', 'scale', 'matrix')): raise SystemExit(f"{path}: {node.get('name')} is moved by its node. Apply its place, turn and size before saving it")
        mesh = doc['meshes'][node['mesh']]
        for n, prim in enumerate(mesh['primitives']):
            a = prim['attributes']
            if 'JOINTS_0' in a: raise SystemExit(f"{path}: {node.get('name')} hangs from bones already. Save it without them, standing still: follow() gives it its own")
            v = g.read(a['POSITION']); ids = g.read(prim['indices']) if 'indices' in prim else list(range(len(v))); p = Part((node.get('name') or mesh.get('name') or 'piece') + (f'_{n}' if n else ''), v, list(zip(*[iter(ids)] * 3)), '#ffffff')
            if 'NORMAL' in a: p.facing_as = g.read(a['NORMAL'])
            if 'TEXCOORD_0' in a: uv = g.read(a['TEXCOORD_0']); p.uv = [[uv[i] for i in t] for t in p.f]
            m = doc['materials'][prim['material']] if 'material' in prim else {}; pbr = m.get('pbrMetallicRoughness', {})
            p.image, p.normal, p.worn = picture(pbr.get('baseColorTexture')), picture(m.get('normalTexture')), picture(pbr.get('metallicRoughnessTexture'))
            p.rough, p.metal, p.double = pbr.get('roughnessFactor', 1.), pbr.get('metallicFactor', 1.), bool(m.get('doubleSided')); *base, solid = pbr.get('baseColorFactor', (1., 1., 1., 1.))
            if p.image: p.dye = None if min(base) >= 1 else tuple(base)
            else: p.tones = ['#' + ''.join(f'{round(unlinear(min(1., x)) * 255):02x}' for x in base)] * len(p.f)
            if 'COLOR_0' in a: p.shade = [tuple(unlinear(min(1., x)) for x in c[:3]) for c in g.read(a['COLOR_0'])]
            how = m.get('alphaMode', 'OPAQUE')                                          # a picture that fades by its dots is drawn with holes: a faded edge would be sorted wrongly
            if how == 'BLEND' and solid < 1: p.clear = 1. - solid
            elif how != 'OPAQUE': p.cut = m.get('alphaCutoff', .5) if how == 'MASK' else .5
            light = m.get('emissiveFactor', (0., 0., 0.))
            if max(light) > 0:
                p.glow = m.get('extensions', {}).get('KHR_materials_emissive_strength', {}).get('emissiveStrength', 1.) * (1. if max(light) >= 1 else max(light))
                if not ('emissiveTexture' in m and min(light) == max(light)): p.glow_tone = '#' + ''.join(f'{round(unlinear(x / max(light)) * 255):02x}' for x in light)
            p.unlit = 'KHR_materials_unlit' in m.get('extensions', {}); out.append(p)
    return out


def _welded(part):
    """A point that a seam of the picture or a hard edge has split is one place still: if its halves followed different bones, a crack would open."""
    at, back, places = {}, [], []
    for p in part.v:
        k = tuple(round(x * 1e5) for x in p)
        if k not in at: at[k] = len(places); places.append(p)
        back.append(at[k])
    beside = [set() for _ in places]
    for t in part.f:
        a, b, c = (back[i] for i in t); beside[a].update((b, c)); beside[b].update((a, c)); beside[c].update((a, b))
    return places, back, [list(s - {i}) for i, s in enumerate(beside)]


def follow(parts, rig, body, never=(), loose=.06, soft=8, near=5):
    """
    Gives each point of what is worn the bones of the flesh under it. never: bones it does not listen to, by a part of their name. loose, in metres: from how far off the
    body it hangs as cloth and no longer as skin. Pieces that are fixed to ONE bone (a buckle, a helmet) say so themselves with `part.bones` and are left alone.
    """
    no = {n for n, j in enumerate(rig.joints) if any(plain(w) in plain(rig.names[j]) for w in never)}; points, cell = [], .05; grid = defaultdict(list)
    for b in body:
        rows = [{n: x for n, x in r if x and n not in no} for r in rig.weights(b)]
        points += [(p, r) for p, r in zip(b.v, rows) if r]
        for t in b.f:                                                                 # the middle of every face too: a light body has few points
            r = defaultdict(float)
            for i in t:
                for n, x in rows[i].items(): r[n] += x / 3
            if r: points.append((mul(add(add(b.v[t[0]], b.v[t[1]]), b.v[t[2]]), 1 / 3), dict(r)))
    if not points: raise SystemExit('wear.follow: there is no body under it whose bones it may take')
    for i, (p, _) in enumerate(points): grid[tuple(int(x // cell) for x in p)].append(i)

    def under(p):
        c, got = tuple(int(x // cell) for x in p), []
        for ring in range(1, 200):
            got = [i for x in range(-ring, ring + 1) for y in range(-ring, ring + 1) for z in range(-ring, ring + 1) for i in grid.get((c[0] + x, c[1] + y, c[2] + z), ())] if ring < 8 else range(len(points))
            best = sorted((size(sub(points[i][0], p)), i) for i in got)[:near]
            if len(best) == min(near, len(points)) and (best[0][0] <= ring * cell or ring >= 8): return best
        return best

    for part in parts:
        if part.bones: continue
        places, back, beside = _welded(part); rows, free = [], []
        for p in places:
            best = under(p); least = best[0][0]; row = defaultdict(float)
            for d, i in best:
                k = 1 / (d - least * .8 + .004) ** 2
                for n, x in points[i][1].items(): row[n] += x * k
            whole = sum(row.values()); rows.append({n: x / whole for n, x in row.items()}); free.append(.3 + .6 * clamp(least / loose))
        for _ in range(soft):
            new = []
            for i, r in enumerate(rows):
                if not beside[i]: new.append(r); continue
                out = defaultdict(float)
                for n, x in r.items(): out[n] += x * (1 - free[i])
                for j in beside[i]:
                    for n, x in rows[j].items(): out[n] += x * free[i] / len(beside[i])
                new.append(out)
            rows = new
        four = []
        for r in rows:
            top = sorted(((n, x) for n, x in r.items() if x > .004), key=lambda q: -q[1])[:4]; whole = sum(x for _, x in top); four.append([(n, x / whole) for n, x in top] + [(0, 0.)] * (4 - len(top)))
        rig.told[id(part)] = (part, [four[i] for i in back])
    return parts
