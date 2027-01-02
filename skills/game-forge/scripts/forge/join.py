"""
Many draws are what stops a game: every named piece of a file is drawn by itself. Here the pieces that share a material and do not move apart become one:
on the same skeleton, or hanging still from the same node. What moves by itself (a clip moves it, it has children or shapes of its own, its name was asked
to stay) is left as it was. The file for the game only: the one with the named pieces is the one that is corrected.
"""
import fnmatch
import json
import struct
from pathlib import Path

from .glb import Glb, KIND, MANY, Writer

SKIN = ('torso*', 'body*', 'chest*', 'belly*', 'hip*', 'neck*', 'arm_*', 'leg_*', 'legs', 'foot_*', 'skin*')     # what clothes may hide
LOOSE = ('skirt*', 'cape*', 'cloak*', 'coat_tail*', 'hair*', 'lock*', 'cap', 'tail*', 'strap*', 'scarf*')   # what swings hides nothing for sure


def _raw(g, i):
    """The bytes of one accessor, packed, whatever the stride of its view."""
    a = g.doc['accessors'][i]
    if 'bufferView' not in a or 'sparse' in a: return None
    view, wide = g.doc['bufferViews'][a['bufferView']], MANY[a['type']] * struct.calcsize(KIND[a['componentType']])
    at, step = view.get('byteOffset', 0) + a.get('byteOffset', 0), view.get('byteStride') or wide
    return g.bin[at:at + wide * a['count']] if step == wide else b''.join(g.bin[at + k * step:at + k * step + wide] for k in range(a['count']))


def _like(name, patterns): return any(fnmatch.fnmatchcase(name, k) for k in patterns)


def _cells(a, b, size):
    lo, hi = [int(min(a[i], b[i]) // size) for i in range(3)], [int(max(a[i], b[i]) // size) for i in range(3)]
    return [(x, y, z) for x in range(lo[0], hi[0] + 1) for y in range(lo[1], hi[1] + 1) for z in range(lo[2], hi[2] + 1)]


def _hit(o, d, far, tri):
    """Does the ray from o along d (a unit) meet the triangle within far? From either side."""
    a, u, v = tri
    px, py, pz = d[1] * v[2] - d[2] * v[1], d[2] * v[0] - d[0] * v[2], d[0] * v[1] - d[1] * v[0]
    det = u[0] * px + u[1] * py + u[2] * pz
    if -1e-12 < det < 1e-12: return False
    t = (o[0] - a[0], o[1] - a[1], o[2] - a[2]); i = (t[0] * px + t[1] * py + t[2] * pz) / det
    if i < -1e-6 or i > 1 + 1e-6: return False
    q = (t[1] * u[2] - t[2] * u[1], t[2] * u[0] - t[0] * u[2], t[0] * u[1] - t[1] * u[0]); j = (d[0] * q[0] + d[1] * q[1] + d[2] * q[2]) / det
    return j >= -1e-6 and i + j <= 1 + 1e-6 and -.001 <= (v[0] * q[0] + v[1] * q[1] + v[2] * q[2]) / det <= far


def _poses(path):
    """The shapes in which nothing may show through: as modelled, arms up, a knee raised, and moments of each of its clips."""
    from .rig import Rig, plain
    from .mat import inverse, times
    rig = Rig(path); out = [None]
    def turned(turns):
        other = Rig(path)
        for t in turns: other.stance(t)
        return [times(other.bind[j], inverse(rig.bind[j])) for j in rig.joints]
    find = lambda role, s: next((n for n in [_role(rig, role, s)] if n), None)
    up = {find('arm', s): (0, 0, k) for s, k in (('l', 85), ('r', -85)) if find('arm', s)}
    if up: out.append(turned([up]))
    for s in 'lr':
        thigh, shin = find('thigh', s), find('shin', s)
        if thigh and shin: out.append(turned([{thigh: (-85, 0, 0)}, {shin: (95, 0, 0)}]))
    for name in rig.clips:
        end = rig.length(name); out += [rig.palette(name, end * k / 6) for k in range(6)]
    return out


def _role(rig, role, side):
    try: return rig.names[rig.role(role, side)]
    except (KeyError, SystemExit, StopIteration): return None


def hidden(path, skin=SKIN, keep=(), far=.06, margin=.025):
    """
    {name of a piece of skin: its faces that clothes hide in every pose}. A face is hidden if from its corners and middle one meets cloth going outwards;
    and it stays all the same within `margin` metres of anything that is seen, so that no hole opens at an edge when it bends.
    """
    from . import look
    every = look.load(path); cover = [s for s in every if not (s.hull or s.unlit or s.clear or s.cut or _like(s.name, skin) or _like(s.name, LOOSE) or _like(s.name, keep))]
    under = [s for s in every if not s.hull and _like(s.name, skin) and not _like(s.name, keep)]
    if not cover or not under: return {}
    ok = {s.name: [True] * len(s.t) for s in under}
    for pose in _poses(path) if any(s.skin for s in every) else [None]:
        grid, size = {}, far
        for s in cover:
            w = s.posed(pose) if pose else s
            for a, b, c in w.t:
                p, q, r = w.p[a], w.p[b], w.p[c]; tri = (p, tuple(q[i] - p[i] for i in range(3)), tuple(r[i] - p[i] for i in range(3)))
                lo = tuple(min(p[i], q[i], r[i]) for i in range(3)); hi = tuple(max(p[i], q[i], r[i]) for i in range(3))
                for cell in _cells(lo, hi, size): grid.setdefault(cell, []).append(tri)
        def covered(o, d): return any(_hit(o, d, far, tri) for cell in _cells(o, tuple(o[i] + d[i] * far for i in range(3)), size) for tri in grid.get(cell, ()))
        for s in under:
            w = s.posed(pose) if pose else s; seen = {}
            def at(i):
                if i not in seen: seen[i] = covered(w.p[i], w.n[i])
                return seen[i]
            for k, t in enumerate(w.t):
                if not ok[s.name][k]: continue
                middle = tuple(sum(w.p[i][x] for i in t) / 3 for x in range(3)); n = tuple(sum(w.n[i][x] for i in t) for x in range(3)); l = sum(x * x for x in n) ** .5 or 1.
                ok[s.name][k] = all(at(i) for i in t) and covered(middle, tuple(x / l for x in n))
    # the margin: as modelled, nothing hidden is taken from beside what is seen
    margin = max(margin, 1e-4)
    near = {}
    for s in under:
        for k, t in enumerate(s.t):
            if not ok[s.name][k]:
                for i in t: near.setdefault(tuple(int(x // margin) for x in s.p[i]), []).append(s.p[i])
    def beside(p):
        c = tuple(int(x // margin) for x in p)
        return any(sum((p[i] - q[i]) ** 2 for i in range(3)) <= margin * margin for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1) for q in near.get((c[0] + dx, c[1] + dy, c[2] + dz), ()))
    out = {s.name: {k for k, t in enumerate(s.t) if ok[s.name][k] and not any(beside(s.p[i]) for i in t)} for s in under}
    return {k: v for k, v in out.items() if v}


def _cut(g, w, drop):
    """Takes those faces out of the pieces and out of their dark lines, with the corners nothing uses any more. A line with fewer faces than its piece loses those that stand over corners that go."""
    doc = g.doc; whole = {n.get('name'): doc['meshes'][n['mesh']]['primitives'][0] for n in doc.get('nodes', ()) if 'mesh' in n and n.get('name') in drop}
    whole = {k: (g.read(p['attributes']['POSITION']), g.read(p['indices'])) for k, p in whole.items()}
    for n in doc.get('nodes', ()):
        name = n.get('name', ''); gone = drop.get(name) or drop.get(name[:-5] if name.endswith('_line') else None)
        if 'mesh' not in n or not gone: continue
        mesh = doc['meshes'][n['mesh']]
        if len(mesh['primitives']) != 1 or mesh['primitives'][0].get('targets'): continue
        p = mesh['primitives'][0]; idx = g.read(p['indices'])
        if name not in drop:
            at, faces = whole[name[:-5]]
            if len(faces) != len(idx):
                stay = {i for k, i in enumerate(faces) if k // 3 not in gone}; mine = g.read(p['attributes']['POSITION'])
                near = {i: min(range(len(at)), key=lambda q: sum((a - b) ** 2 for a, b in zip(at[q], mine[i]))) for i in set(idx)}
                gone = {k // 3 for k in range(0, len(idx), 3) if not any(near[i] in stay for i in idx[k:k + 3])}
        left = [idx[k:k + 3] for k in range(0, len(idx), 3) if k // 3 not in gone]
        if not left: del n['mesh']; n.pop('skin', None); continue
        used = sorted({i for t in left for i in t}); new = {old: k for k, old in enumerate(used)}
        attributes = {}
        for key, a in p['attributes'].items():
            acc = doc['accessors'][a]; data = _raw(g, a); wide = len(data) // acc['count']; rows = b''.join(data[i * wide:(i + 1) * wide] for i in used)
            step = wide + -wide % 4
            if step != wide: rows = b''.join(rows[k:k + wide] + bytes(step - wide) for k in range(0, len(rows), wide))
            view = w.view(rows, 34962)
            if step != wide: doc['bufferViews'][view]['byteStride'] = step
            made = {**{k: v for k, v in acc.items() if k not in ('byteOffset', 'min', 'max')}, 'bufferView': view, 'count': len(used)}
            if key == 'POSITION': every = g.read(a); made['min'] = [min(every[i][k] for i in used) for k in range(3)]; made['max'] = [max(every[i][k] for i in used) for k in range(3)]
            doc['accessors'].append(made); attributes[key] = len(doc['accessors']) - 1
        p['attributes'] = attributes; p['indices'] = w.put([new[i] for t in left for i in t], 'SCALAR', 'H' if len(used) < 65536 else 'I', 34963)
        g.bin = bytes(w.bin)


def triangles(path):
    doc = Glb(path).doc
    return sum(doc['accessors'][p['indices']]['count'] // 3 for n in doc.get('nodes', ()) if 'mesh' in n for p in doc['meshes'][n['mesh']]['primitives'] if 'indices' in p)


def join(path, out=None, keep=(), fixed=False, skin=SKIN, margin=.025):
    """(file written, draws before, draws after). keep: names (or patterns: 'mouth*') that the game shows, hides or moves. fixed: a look that never changes, so the skin under the clothes is taken out."""
    g = Glb(path); doc = g.doc; nodes = doc.get('nodes', []); meshes = doc.get('meshes', [])
    out = Path(out) if out else Path(path).with_suffix('.joined.glb')
    draws = lambda ns, ms: sum(len(ms[n['mesh']]['primitives']) for n in ns if 'mesh' in n)
    before = draws(nodes, meshes)
    w = Writer(); w.bin = bytearray(g.bin); w.doc = doc
    if fixed: _cut(g, w, hidden(path, skin, keep, margin=margin))
    moved = {c['target'].get('node') for a in doc.get('animations', ()) for c in a['channels']}
    parent = {c: i for i, n in enumerate(nodes) for c in n.get('children', ())}
    groups = {}
    for i, n in enumerate(nodes):
        if 'mesh' not in n or i in moved or n.get('children') or any(fnmatch.fnmatchcase(n.get('name', ''), k) for k in keep): continue
        prims = meshes[n['mesh']]['primitives']
        if len(prims) != 1 or prims[0].get('targets') or 'indices' not in prims[0] or prims[0].get('mode', 4) != 4: continue
        p = prims[0]; acc = doc['accessors']
        if any(_raw(g, a) is None for a in [p['indices'], *p['attributes'].values()]): continue
        kinds = tuple(sorted((k, acc[a]['componentType'], acc[a]['type'], acc[a].get('normalized', False)) for k, a in p['attributes'].items()))
        # On a skeleton the bones place it; still, it must hang from the same node with the same turn and place.
        where = None if 'skin' in n else (parent.get(i), json.dumps({k: n.get(k) for k in ('translation', 'rotation', 'scale', 'matrix')}))
        groups.setdefault((n.get('skin'), where, p.get('material'), kinds), []).append(i)

    gone = set()
    for (skin, _, material, kinds), ids in groups.items():
        if len(ids) < 2: continue
        prims = [meshes[nodes[i]['mesh']]['primitives'][0] for i in ids]
        counts = [doc['accessors'][p['attributes']['POSITION']]['count'] for p in prims]
        attributes = {}
        for name, comp, type_, norm in kinds:
            data = b''.join(_raw(g, p['attributes'][name]) for p in prims)
            wide = MANY[type_] * struct.calcsize(KIND[comp])
            if wide % 4:                                                       # what a card reads starts at every fourth byte
                step = wide + 4 - wide % 4; data = b''.join(data[k:k + wide] + bytes(step - wide) for k in range(0, len(data), wide))
            view = w.view(data, 34962)
            if wide % 4: doc['bufferViews'][view]['byteStride'] = step
            a = {'bufferView': view, 'componentType': comp, 'count': sum(counts), 'type': type_, **({'normalized': True} if norm else {})}
            if name == 'POSITION':
                every = [doc['accessors'][p['attributes'][name]] for p in prims]
                a['min'] = [min(x['min'][k] for x in every) for k in range(3)]; a['max'] = [max(x['max'][k] for x in every) for k in range(3)]
            doc['accessors'].append(a); attributes[name] = len(doc['accessors']) - 1
        index, base = [], 0
        for p, n in zip(prims, counts): index += [x + base for x in g.read(p['indices'])]; base += n
        idx = w.put(index, 'SCALAR', 'H' if base < 65536 else 'I', 34963)
        made = doc['materials'][material].get('name', 'paint') if material is not None else 'paint'
        name = 'joined_line' if all(nodes[i].get('name', '').endswith('_line') for i in ids) else f'joined_{made}'
        doc['meshes'].append({'name': name, 'primitives': [{'attributes': attributes, 'indices': idx, **({'material': material} if material is not None else {})}]})
        first = nodes[ids[0]]; first.pop('extras', None); first.update(name=name, mesh=len(doc['meshes']) - 1); gone |= set(ids[1:])

    # Only what is still used stays, and every number that points is written anew.
    new = {old: k for k, old in enumerate(i for i in range(len(nodes)) if i not in gone)}
    doc['nodes'] = [n for i, n in enumerate(nodes) if i not in gone]
    for n in doc['nodes']:
        if 'children' in n:
            n['children'] = [new[c] for c in n['children'] if c in new]
            if not n['children']: del n['children']
    for s in doc.get('scenes', ()): s['nodes'] = [new[c] for c in s.get('nodes', ()) if c in new]
    for s in doc.get('skins', ()):
        s['joints'] = [new[j] for j in s['joints']]
        if 'skeleton' in s: s['skeleton'] = new[s['skeleton']]
    for a in doc.get('animations', ()):
        for c in a['channels']:
            if 'node' in c['target']: c['target']['node'] = new[c['target']['node']]
    _sweep(doc, w)
    w.save(out)
    return out, before, draws(doc['nodes'], doc.get('meshes', []))


def _sweep(doc, w):
    """Drops the meshes, accessors and views that nothing points to any more."""
    def only(name, used):
        order = sorted(used); new = {old: k for k, old in enumerate(order)}
        if name in doc: doc[name] = [doc[name][i] for i in order]
        return new
    m = only('meshes', {n['mesh'] for n in doc['nodes'] if 'mesh' in n})
    for n in doc['nodes']:
        if 'mesh' in n: n['mesh'] = m[n['mesh']]
    spots = []                                                                 # every (holder, key) that points to an accessor
    for mesh in doc.get('meshes', ()):
        for p in mesh['primitives']:
            if 'indices' in p: spots.append((p, 'indices'))
            for d in [p['attributes'], *p.get('targets', ())]: spots += [(d, k) for k in d]
    spots += [(s, 'inverseBindMatrices') for s in doc.get('skins', ()) if 'inverseBindMatrices' in s]
    spots += [(s, k) for a in doc.get('animations', ()) for s in a['samplers'] for k in ('input', 'output')]
    new = only('accessors', {d[k] for d, k in spots})
    for d, k in spots: d[k] = new[d[k]]
    holders = [*(a for a in doc.get('accessors', ()) if 'bufferView' in a), *(i for i in doc.get('images', ()) if 'bufferView' in i)]
    order = sorted({h['bufferView'] for h in holders}); at = {old: k for k, old in enumerate(order)}
    old, views, w.bin = bytes(w.bin), doc['bufferViews'], bytearray()
    kept = []
    for i in order:
        v = views[i]
        while len(w.bin) % 4: w.bin.append(0)
        kept.append({**v, 'byteOffset': len(w.bin)}); w.bin += old[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
    doc['bufferViews'] = kept
    for h in holders: h['bufferView'] = at[h['bufferView']]
