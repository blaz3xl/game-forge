"""
Relief that a painter sculpts. Our smooth grey model is drawn in even light; the painter gives the same picture back as the high-detail clay of a master sculptor, dot over dot; the height is measured out of that picture and laid
on the model: the fine part in its picture of directions, the hollows in that of openness, the broad part in the net where it is fine enough to carry it. Few triangles, and the light finds everything on them.

    forge.py views ID out/thing.glb           things/ID/sculpt/PANEL.png: the grey pictures, and views.json, where each one was seen from
    forge.py paint ID sculpt                  all of them sculpted at once: things/ID/sculpt/PANEL.sculpt.png        (order ID sculpt: the text, for another painter)
    forge.py carve ID                         out/thing-carved.glb, the same bones, clips and names; things/ID/sculpt/read-PANEL.jpg to look at: the sculpt, what the height gives back, the height
    forge.py paint ID paint, carve ID --paint     the third showing: its colours over the same sculpted pictures, laid by the same eyes

thing.json, all of it optional:
"sculpt": {"relief": {"the planks": "a groove 4 mm deep between them, long grain"},      piece by piece, what has thickness and how much; unsaid: by "matter", or as the sheet has it
           "stays": "ridge and eaves level", "gone": "stains, rust", "as": "body",       as: body hand garment weapon object building, when it is not what its kind in the plan says
           "deep": 9,                                                                    how far relief may go out or in, in mm
           "panels": {"lid": {"views": [[0, 60]], "pieces": ["lid"]}}}                   besides views (front side back other, degrees, or [degrees, upwards]): pieces, box, upright, mirror as in over.py; bones, without: names of bones; but: words in the names of pieces that are left out
Flat styles (toon, cel, lowpoly, pixel) have no relief to sculpt. numpy is enough.
"""
import copy
import io
import json
import math
import struct
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from . import dense, over, rays
from .finish import soft, step

F = np.float32
GROUND = np.array([.085, .083, .098])                                      # darker than the darkest clay, or the outline is lost there
SIZES = ((1254, 1254), (1536, 1024), (1024, 1536))                          # the canvases that painters give back: wide, high
FLAT = ('toon', 'cel', 'lowpoly', 'pixel')
TYPES, MANY = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}, {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
unit = dense.unit
LOST = .6                                                                   # tried on a man, an arm, a chest and a beast: what was seen to be poor lay under it, what was good from .65 up
LOOSE = ['hair', 'lock', 'beard', 'brow', 'lash', 'eye', 'tooth', 'teeth', 'tongue']                    # of a body, what is not clay: it stays as it is


# ---------------------------------------------------------------- a .glb that is changed and keeps all the rest

class File:
    """A .glb with its pieces as arrays. What is not touched (bones, clips, names, materials) is written back as it was."""
    def __init__(self, path):
        from .glb import Glb
        g = Glb(path); self.doc, self.bin, self.rows = g.doc, g.bin, {}; d = self.doc; self.parts = []; M = self._worlds()
        for i, n in enumerate(d.get('nodes', [])):
            if 'mesh' not in n: continue
            names = [d['nodes'][j].get('name', '') for j in d['skins'][n['skin']]['joints']] if 'skin' in n else []
            for k, p in enumerate(d['meshes'][n['mesh']]['primitives']):
                if p.get('mode', 4) != 4: continue
                a = p['attributes']; m = np.eye(4) if names else M[i]; v = self.read(a['POSITION']).astype(float) @ m[:3, :3].T + m[:3, 3]; f = (self.read(p['indices']).reshape(-1, 3) if 'indices' in p else np.arange(len(v)).reshape(-1, 3)).astype(np.int64)
                if np.linalg.det(m[:3, :3]) < 0: f = f[:, ::-1]
                n_ = unit(self.read(a['NORMAL']).astype(float) @ np.linalg.inv(m[:3, :3])) if 'NORMAL' in a else dense.Piece('', v, f).normals()
                self.parts.append({'name': n.get('name') or d['meshes'][n['mesh']].get('name') or f'piece_{i}', 'p': p, 'm': m, 'v': v, 'n': n_, 'f': f, 'uv': self.read(a['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in a else None,
                                   'names': names, 'j': self.read(a['JOINTS_0']).astype(int) if 'JOINTS_0' in a else None, 'w': self.read(a['WEIGHTS_0']).astype(float) if 'WEIGHTS_0' in a else None})
        if not self.parts: raise SystemExit(f'{path}: there is no net in it')

    def _worlds(self):
        from .mat import trs
        d = self.doc; out = {}

        def go(i, up):
            n = d['nodes'][i]; m = np.array(n['matrix'] if 'matrix' in n else trs(n.get('translation', (0, 0, 0)), n.get('rotation', (0, 0, 0, 1)), n.get('scale', (1, 1, 1))), float).reshape(4, 4).T; out[i] = up @ m
            for c in n.get('children', ()): go(c, out[i])
        kids = {c for n in d.get('nodes', []) for c in n.get('children', ())}
        for i in range(len(d.get('nodes', []))):
            if i not in kids: go(i, np.eye(4))
        return out

    def raw(self, i):
        a = self.doc['accessors'][i]; t, n = np.dtype(TYPES[a['componentType']]), MANY[a['type']]
        if i in self.rows: return np.frombuffer(self.rows[i], t).reshape(a['count'], n).copy()
        if 'sparse' in a: raise SystemExit('sparse accessors are not read: export the file without them')
        if 'bufferView' not in a: return np.zeros((a['count'], n), t)
        b = self.doc['bufferViews'][a['bufferView']]; at, wide = b.get('byteOffset', 0) + a.get('byteOffset', 0), t.itemsize * n; go = b.get('byteStride') or wide
        x = np.ndarray((a['count'], n), t, self.bin, at, (go, t.itemsize)).copy(); return dense.finite(x, 'the file that was opened') if t.kind == 'f' else x

    def read(self, i):
        a, x = self.doc['accessors'][i], self.raw(i)
        return np.maximum(x / {5120: 127., 5121: 255., 5122: 32767., 5123: 65535.}[a['componentType']], -1) if a.get('normalized') else x

    def put(self, part, key, x, like=None):
        """Gives a piece other values for one attribute. like: the accessor whose kind it keeps. A key that begins with a space (' POSITION') is not hung on the piece: whoever asks hangs it where it belongs."""
        x = dense.finite(np.asarray(x), part['name']); x = x.reshape(len(x), -1); a = {k: v for k, v in self.doc['accessors'][like].items() if k in ('componentType', 'type', 'normalized')} if like is not None else {'componentType': 5126, 'type': {1: 'SCALAR', 2: 'VEC2', 3: 'VEC3', 4: 'VEC4'}[x.shape[1]]}
        x = x.astype(TYPES[a['componentType']]); a['count'] = len(x)
        if key.endswith('POSITION'): a['min'], a['max'] = x.min(0).tolist(), x.max(0).tolist()
        self.doc['accessors'].append(a); i = len(self.doc['accessors']) - 1; self.rows[i] = x.tobytes()
        if key == 'indices': part['p']['indices'] = i
        elif key and key[0] != ' ': part['p']['attributes'][key] = i
        return i

    def split(self, part, uv):
        """Gives each corner of each triangle its place in the picture (v downwards)."""
        part['p']['attributes'].pop('TANGENT', None); part['uv'] = self._double(part, np.rint(uv * 65535)) / 65535.; self.put(part, 'TEXCOORD_0', part['uv'])

    def _double(self, part, key):
        """Points whose corners do not all have the same `key` (corner by corner) are made two, with everything they carry. Gives the key of each point."""
        f = part['f']; u, back = np.unique(np.concatenate([f.reshape(-1, 1), key.reshape(f.size, -1)], 1).astype(np.int64), axis=0, return_inverse=True); old = u[:, 0]; p = part['p']
        for k, i in list(p['attributes'].items()): self.put(part, k, self.raw(i)[old], i)
        for t in p.get('targets', ()):
            for k, i in list(t.items()): t[k] = self.put(part, ' ' + k, self.raw(i)[old], i)
        part['f'] = back.reshape(-1, 3)
        for k in ('v', 'n', 'j', 'w', 'uv'): part[k] = None if part[k] is None else part[k][old]
        self.doc['accessors'].append({'componentType': 5125 if len(old) > 65535 else 5123, 'type': 'SCALAR'}); self.put(part, 'indices', part['f'].reshape(-1, 1), len(self.doc['accessors']) - 1); return u[:, 1:]

    def ways(self, part):
        """
        Which way the picture of a piece grows at each corner (u, then v upwards), and the same written in the file (TANGENT). A file that does not say it leaves it to each reader, and not all do as the standard asks: three.js
        divides both ways by the longer one, and where the picture is stretched the relief comes out flatter one way.
        """
        q = dense.Piece(part['name'], part['v'], part['f']); q.uv = part['uv'][part['f']] * [1, -1] + [0, 1]; N = part['n'][part['f']]; T, B = dense._tangents(q, N); none = np.linalg.norm(T, axis=-1) < .5
        if none.any(): n = N[none]; T[none] = unit(np.cross(n, np.where(np.abs(n[:, :1]) < .7, [[1., 0, 0]], [[0, 1., 0]]))); B[none] = np.cross(n, T[none])
        hand = np.where((np.cross(N, T) * B).sum(-1) < 0, -1, 1); at = part['f'].ravel(); two = np.bincount(at, hand.ravel(), len(part['v'])) ** 2 != np.bincount(at, minlength=len(part['v'])) ** 2
        if two[at].any(): self._double(part, hand); at = part['f'].ravel()
        t = np.tile([1., 0, 0, 1], (len(part['v']), 1)); t[at, :3], t[at, 3] = unit(T.reshape(-1, 3) @ np.linalg.inv(part['m'])[:3, :3].T), hand.ravel(); part['tangent'] = np.c_[unit(t[:, :3] @ part['m'][:3, :3].T), t[:, 3]]; self.put(part, 'TANGENT', t); return T, B

    def place(self, part, v, n):
        """Its points and directions, told in the world, written as the file has them."""
        part['v'], part['n'] = v, n; m = part['m']; q = np.linalg.inv(m); self.put(part, 'POSITION', v @ q[:3, :3].T + q[:3, 3]); self.put(part, 'NORMAL', unit(n @ m[:3, :3]))

    def picture(self, name, data, kind):
        d = self.doc; d.setdefault('images', []).append({'name': name, 'mimeType': kind, 'data': data}); d.setdefault('samplers', []).append({}); d.setdefault('textures', []).append({'source': len(d['images']) - 1, 'sampler': len(d['samplers']) - 1}); return len(d['textures']) - 1

    def own(self, parts):
        """Gives these pieces a material that no other piece wears."""
        new = {}
        for p in parts:
            i = p['p'].get('material')
            if i is not None and any(q['p'].get('material') == i for q in self.parts if not any(q is x for x in parts)):
                if i not in new: self.doc['materials'].append(copy.deepcopy(self.doc['materials'][i])); new[i] = len(self.doc['materials']) - 1
                p['p']['material'] = new[i]

    def material(self, part, **pics):
        """Hangs pictures on the material of a piece: normal, worn (openness, roughness, metal) and colour."""
        d = self.doc; i = part['p'].get('material')
        if i is None: d.setdefault('materials', []).append({'name': 'clay', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': .8}}); i = part['p']['material'] = len(d['materials']) - 1
        m = d['materials'][i]; b = m.setdefault('pbrMetallicRoughness', {})
        if 'normal' in pics: m['normalTexture'] = {'index': pics['normal']}
        if 'worn' in pics: m['occlusionTexture'] = {'index': pics['worn']}
        if 'rough' in pics: b['metallicRoughnessTexture'] = {'index': pics['rough']}; b['metallicFactor'] = b['roughnessFactor'] = 1
        if 'colour' in pics: b['baseColorTexture'] = {'index': pics['colour']}; b.pop('baseColorFactor', None); part['p']['attributes'].pop('COLOR_0', None)

    def save(self, path):
        """Only what something still asks for is written."""
        d = copy.deepcopy(self.doc); out, views = bytearray(), []

        def lay(data):
            while len(out) % 4: out.append(0)
            views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(data)}); out.extend(data); return len(views) - 1
        accs, new = [], {}

        def keep(i):
            if i not in new: a = {k: v for k, v in d['accessors'][i].items() if k not in ('bufferView', 'byteOffset')}; a['bufferView'] = lay(self.rows[i] if i in self.rows else self.raw(i).tobytes()); new[i] = len(accs); accs.append(a)
            return new[i]
        for m in d.get('meshes', ()):
            for p in m['primitives']:
                p['attributes'] = {k: keep(i) for k, i in p['attributes'].items()}
                if 'indices' in p: p['indices'] = keep(p['indices'])
                if 'targets' in p: p['targets'] = [{k: keep(i) for k, i in t.items()} for t in p['targets']]
        for s in d.get('skins', ()):
            if 'inverseBindMatrices' in s: s['inverseBindMatrices'] = keep(s['inverseBindMatrices'])
        for a in d.get('animations', ()):
            for s in a['samplers']: s['input'], s['output'] = keep(s['input']), keep(s['output'])
        used, tex = set(), d.get('textures', [])

        def ask(x):
            if isinstance(x, dict):
                for k, y in x.items():
                    if k.endswith('Texture') and isinstance(y, dict) and 'index' in y: t = tex[y['index']]; used.update(s for s in (t.get('source'), *(e.get('source') for e in t.get('extensions', {}).values())) if s is not None)
                    ask(y)
            elif isinstance(x, list): [ask(y) for y in x]
        ask(d.get('materials', []))
        for i, im in enumerate(d.get('images', ())):
            if 'data' in im: data = im.pop('data')
            elif 'bufferView' in im: b = self.doc['bufferViews'][im['bufferView']]; data = self.bin[b.get('byteOffset', 0):b.get('byteOffset', 0) + b['byteLength']]
            else: continue
            if i not in used: data = DOT; im['mimeType'] = 'image/png'
            im['bufferView'] = lay(data)
        d['accessors'], d['bufferViews'] = accs, views
        while len(out) % 4: out.append(0)
        d['buffers'] = [{'byteLength': len(out)}]; text = json.dumps(d, separators=(',', ':'), ensure_ascii=False).encode(); text += b' ' * (-len(text) % 4); Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(out)) + struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(out), 0x004E4942) + bytes(out))


def _png(a, kind='PNG', **how): b = io.BytesIO(); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(b, kind, **how); return b.getvalue()


DOT = _png(np.zeros((1, 1, 3)))


# ---------------------------------------------------------------- the panels: what a thing of each kind has to show

def kind_of(kind, told=None): return (told or {}).get('as') or {'person': 'body', 'creature': 'body', 'outfit': 'garment', 'place': 'building'}.get(kind, 'object')


def panels(file, what, kind):
    """{name: how it is seen}, for what has no "panels" of its own. Limbs are turned upright and seen from four sides; what is alike on both sides is asked for once."""
    low, high = np.min([p['v'].min(0) for p in file.parts], 0), np.max([p['v'].max(0) for p in file.parts], 0); w, h, d = high - low; around = ['front', 'side', 'back', 'other']
    if kind in ('body', 'hand') and any(p['names'] for p in file.parts):
        from .rig import Rig
        r = Rig(what); under = lambda i: [r.names[i]] + [n for c in r.children(i) for n in under(c)]

        def has(role, s='l'):
            try: return r.role(role, s)
            except KeyError: return None
        both, out = _alike(file), {}; roles = {(k, s): has(k, s) for k in ('arm', 'fore', 'hand', 'thigh', 'shin', 'foot') for s in 'lr'}; limbs = [n for s in 'lr' if roles['arm', s] is not None for n in under(roles['arm', s])]
        if kind == 'body': out['trunk'] = {'views': ['front', 'back'], 'box': None}; out['flanks'] = {'views': ['side'] if both else ['side', 'other'], 'without': limbs, **({'mirror': True} if both else {})}
        for s in 'l' if both else 'lr':
            tip = lambda i: max((np.array(r.at(n)) for n in under(i)), key=lambda q: np.linalg.norm(q - r.at(r.names[i])))
            for name, a, b in (('arm', 'arm', 'hand'), ('leg', 'thigh', 'foot'), ('hand', 'hand', None), ('foot', 'foot', None)):
                i, j = roles[a, s], roles[b, s] if b else None
                if i is None or b and j is None or kind == 'hand' and name != 'hand': continue
                bones = [n for n in under(i) if not b or n not in under(j)]; one = {'bones': bones, **({'mirror': True} if both else {})}
                out[f'{name}_{s}'] = {**one, 'views': [0, 60, 90, 180]} if name == 'foot' else {**one, 'views': [0, 90, 180, 270], 'upright': [list(map(float, r.at(r.names[i]))), list(map(float, r.at(r.names[j]) if b else tip(i)))]}
                if name == 'foot': out[f'{name}_{s}']['views'] = [[20, 60], [90, 10], [-90, 10], [180, 10]]
        if out.get('trunk'):
            i = has('head'); out['trunk'] = {'views': ['front', 'back'], 'without': [n for s in 'lr' for k in ('fore', 'shin') if roles[k, s] is not None for n in under(roles[k, s])]}
            if i is not None: out['head'] = {'views': [0, 50, 90, 180] if both else [0, 90, 180, 270], 'bones': under(i), **({'mirror': True} if both else {})}
        return {k: {**h, 'but': LOOSE} for k, h in out.items()}
    if kind == 'building': return {k: {'views': [v]} for k, v in (('front', [0, 0]), ('side', [90, 0]), ('back', [180, 0]), ('other', [-90, 0]), ('roof-front', [0, 55]), ('roof-back', [180, 55]), ('roof-side', [90, 55]), ('roof-other', [-90, 55]))}
    one = {'around': {'views': around}}
    if kind != 'garment' and min(w, d) > .35 * max(w, h, d): one['top'] = {'views': [[0, 89.9]]}
    return one


def _alike(file, off=.004):
    """Is its left side as its right one."""
    v = np.concatenate([p['v'] for p in file.parts]); v = v[:: max(1, len(v) // 4000)]; f = np.concatenate([p['f'] + n for p, n in zip(file.parts, np.cumsum([0] + [len(p['v']) for p in file.parts]))]); _, _, far = rays.Tree(np.concatenate([p['v'] for p in file.parts]), f).nearest(v * [-1, 1, 1]); return float(np.quantile(far, .95)) < off


def _shown(part, how):
    """The triangles of a piece that a panel shows."""
    f = part['f']; ok = np.ones(len(f), bool)
    if how.get('pieces'): ok &= part['name'].startswith(tuple(how['pieces']))
    if how.get('but'): ok &= not any(w in part['name'].lower() for w in how['but'])
    if how.get('box'): b = np.array(how['box'], float); c = part['v'][f].mean(1); ok &= ((c >= b[:3]) & (c <= b[3:])).all(1)
    for key, much in (('bones', .3), ('without', .5)):
        if how.get(key):
            own = (part['w'] * np.isin(part['j'], [i for i, n in enumerate(part['names']) if n in how[key]])).sum(1) if part['w'] is not None else np.zeros(len(part['v'])); ok &= (own[f] > much).all(1) if key == 'bones' else (own[f] < much).all(1)
    return ok


def _net(file, how):
    """All that a panel shows as one net: points, directions, triangles."""
    V, N, T, n = [], [], [], 0
    for p in file.parts: V.append(p['v']); N.append(p['n']); T.append(p['f'][_shown(p, how)] + n); n += len(p['v'])
    return np.concatenate(V), np.concatenate(N), np.concatenate(T)          # the pieces in their order, and each one's triangles in theirs


def _yaw(v): yaw, pitch = (*v, 0)[:2] if isinstance(v, (list, tuple)) else ({'front': 0, 'three': 35, 'side': 90, 'back': 180, 'other': -90}[v] if isinstance(v, str) else v, 0); return float(yaw), float(pitch)


def _see(net, o, wide, high, fine=1, shares=False):
    """What one eye sees in its own part of the canvas: triangle (-1: nothing), direction towards right, up and the eye, depth in metres; and with shares what each corner of the triangle counts for."""
    V, N, T = net; R = np.array(o['turn']); q, n = (V - o['mid']) @ R.T, N @ R.T; A = np.stack(rays.eye(o['yaw'], o['pitch'])); q, n = q @ A.T, n @ A.T; k = o['k'] * fine; x, y = (q[:, 0] - o['frame'][0]) * k + (o['at'][0] - o['from'][0]) * fine, (o['frame'][3] - q[:, 1]) * k + (o['at'][1] - o['from'][1]) * fine
    who, s, deep = rays.front(np.stack([x, y], 1)[T] - .5, q[:, 2][T], wide * fine, high * fine); on = who >= 0; d = np.zeros((*who.shape, 3), F); d[..., 2] = 1; m = (n[T[who[on]]] * s[on][..., None]).sum(1); m[m[:, 2] < -.15] *= -1; d[on] = unit(m); return (who, d, np.where(on, deep, 0).astype(F)) + ((s,) if shares else ())


def _even(n):
    """Even clay: a wide light from the upper left of the eye and a soft sky, nothing cast."""
    s = unit(np.array([-.40, .55, .75])); return .21 + .41 * np.maximum(n @ s, 0) + .10 * (n[..., 1] * .5 + .5) + .06 * np.clip(n[..., 2], 0, 1)


def views(at, what, kind='object', told=None, only=(), say=print):
    """Draws the grey pictures of a thing for the painter: at/sculpt/PANEL.png, and at/sculpt/views.json. kind: as in kind_of(). Gives the names."""
    from . import sheet
    at, file, told = Path(at), File(what), told or {}; (at / 'sculpt').mkdir(parents=True, exist_ok=True); known, done = {'file': str(what), 'kind': kind, 'panels': {}}, []; todo = []
    for name, how in (told.get('panels') or panels(file, what, kind)).items():
        net = _net(file, how); R, mid = np.eye(3), np.zeros(3)
        if not len(net[2]): say(f'  views {name}: nothing of it is there, left out'); continue
        if how.get('upright'):
            a, b = how['upright']
            if isinstance(a, str) or isinstance(b, str):
                from .rig import Rig
                r = Rig(what); a, b = (r.at(x) if isinstance(x, str) else x for x in (a, b))
            R, mid = over._turn(np.array(a, float), np.array(b, float)), np.array(b, float)
        q = (net[0][np.unique(net[2])] - mid) @ R.T; rows = []
        for v in how.get('views', ['front', 'side', 'back', 'other']): yaw, pitch = _yaw(v); x, y, _ = rays.eye(yaw, pitch); a, b = q @ x, q @ y; rows.append((yaw, pitch, [float(a.min()), float(b.min()), float(a.max()), float(b.max())]))
        broad = sum(f[2] - f[0] for *_, f in rows) / max(f[3] - f[1] for *_, f in rows); many = max(1, math.ceil(len(rows) / max(1, int(len(rows) * 3.6 / max(broad, 3.6))))); each = math.ceil(len(rows) / many); sheets = [rows[i:i + each] for i in range(0, len(rows), each)]      # as many eyes on one picture as do not make each other small
        todo += [(name if len(sheets) == 1 else f'{name}-{i + 1}', how, net, R, mid, s) for i, s in enumerate(sheets)]

    def one(job):
        name, how, net, R, mid, rows = job; tall, whole = max(f[3] - f[1] for *_, f in rows) * 1.08, sum(f[2] - f[0] for *_, f in rows); gap = .06 * max(f[2] - f[0] for *_, f in rows); whole += gap * (len(rows) + 1); W, H = max(SIZES, key=lambda s: min(s[0] / whole, s[1] / tall)); k = min(W / whole, H / tall); im = np.full((H, W, 3), GROUND, F); x = (W - whole * k) / 2 + gap * k; out = []
        for yaw, pitch, f in rows:
            w, h = math.ceil((f[2] - f[0]) * k), math.ceil((f[3] - f[1]) * k); pad = max(2, int(min(gap * k / 2 - 1, 24))); x0, y0 = int(round(x)), (H - h) // 2; a, b = max(0, x0 - pad), max(0, y0 - pad); o = {'yaw': yaw, 'pitch': pitch, 'frame': f, 'k': k, 'at': [x0, y0], 'from': [a, b], 'size': [min(W, x0 + w + pad) - a, min(H, y0 + h + pad) - b], 'turn': R.tolist(), 'mid': mid.tolist()}
            who, n, _ = _see(net, o, *o['size'], 2); c = np.where((who >= 0)[..., None], _even(n)[..., None], GROUND); im[b:b + o['size'][1], a:a + o['size'][0]] = over._pool(c, 2); out.append(o); x += (f[2] - f[0] + gap) * k
        sheet.drawn(Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)), at / 'sculpt' / f'{name}.png', *(file_of(at, f'{s}-{name}') for s in STEPS)); return name, {'size': [W, H], 'views': out, **{x: how[x] for x in ('pieces', 'but', 'box', 'bones', 'without', 'mirror') if how.get(x)}}
    with ThreadPoolExecutor(4) as pool:
        for name, r in pool.map(one, [j for j in todo if not only or j[0] in only]): known['panels'][name] = r; done.append(name); say(f"  {at / 'sculpt' / name}.png: {len(r['views'])} views, {1000 / r['views'][0]['k']:.2f} mm a dot")
    old = at / 'sculpt' / 'views.json'
    if only and old.exists(): known['panels'] = json.loads(old.read_text(encoding='utf-8'))['panels'] | known['panels']
    old.write_text(json.dumps(known, indent=1) + '\n', encoding='utf-8'); return done


# ---------------------------------------------------------------- the order

THICK = {'wood': 'long grain with a few drying cracks (1 to 2 mm deep), edges worn round', 'iron': 'flat hammer marks (1 mm), worn edges, nail heads that stand out by 4 to 6 mm', 'brass': 'soft hammer marks, edges worn round', 'leather': 'creases only where it bends, a turned edge, stitches in relief',
         'cloth': 'few large folds that begin where something holds it, coarse weave, hems with their thickness', 'wool': 'thick soft folds, felted surface', 'linen': 'gathered folds, sewn seams, coarse weave', 'skin': 'tendons, veins, creases at each joint, the bones under it, one or two old scars, very fine pores', 'bone': 'fine cracks, worn points',
         'stone': 'broken faces, chipped edges, deep joints between one and the next', 'plaster': 'nearly flat and softly uneven; where it has fallen, a step down to what lies behind'}
MORE = {'body': 'The anatomy of this very person: the edges and furrows of the muscles that show in such a body, bones and tendons under the skin. The SAME limb in every view: each vein and scar lies in the same place seen from each side.',
        'hand': 'Knuckles with their wrinkles, tendons and veins on the back, the creases of each joint and the lines of the palm, the ball of the thumb and that of the little finger, short nails with their rims. Where the grey hides the thumb behind the palm one sees the side of the little finger: no thumb there. The SAME hand in every view.',
        'garment': 'It is loose thick cloth or leather and not a body: nothing of who wears it shows through. The SAME garment in every view.', 'weapon': 'Edges stay straight and true. The SAME weapon in every view.', 'object': 'The SAME object in every view.',
        'building': 'The house is sound and straight: ridge, eaves, sills and lintels level, posts and shutters plumb, each thing held by what it is nailed to. Age is told by its matter, never by bending it.'}
GONE = 'all that is only colour (stains, soot, rust, damp, dirt, shine)'


def order(style, thing, kind, name, panel, step_='sculpt', learned='', end=True):
    """The text for one picture, out of thing.json and of what the panel shows. step_: sculpt or paint."""
    from . import sheet
    say = thing.get('sculpt') or {}; what, seen = thing.get('name', 'the thing'), len(panel['views']); k = kind_of(kind, say); part = name.partition('-')[0].replace('_l', ', left').replace('_r', ', right'); matter = thing.get('matter') or {}; told = say.get('relief') or {}; shown = panel.get('pieces')
    near = lambda key: not shown or any(p.lower() in key.lower() or key.lower() in p.lower() for p in shown)
    rows = [f'- {a}: {b}' for a, b in told.items() if near(a)] + [f'- {a}: {THICK[b]}' for a, b in matter.items() if a not in told and b in THICK and near(a)] + [f'- {p}: as the second picture has it, every edge, joint, nail and fold of it as a true shape' for p in thing.get('pieces', []) if not any(a.lower() in p.lower() for a in (*told, *matter))]
    names = ', '.join(_side(o, k) for o in panel['views'])
    what_is = f'the first picture is a smooth grey render of "{what}" ({thing.get("brief", "")}), ' + (f'seen from {seen} sides, from left to right: {names}' if seen > 1 else f'seen from {names}') + (f'; here only this of it: {part}' if part not in ('around', 'top') and (k in ('body', 'hand') or shown) else '')
    if step_ == 'paint':
        text = (f'WHAT IT IS: the first picture is the finished grey clay sculpt of "{what}"; the second is its approved design sheet. Give back the first picture PAINTED.\nWHAT STAYS, pixel over pixel: canvas, outline, place, size, and every crack, fold, nail and wrinkle of the clay, each where it is.\n'
                f'WHAT IS ADDED: only colour, exactly the colours and the matter of the second picture, as in a scan made with crossed polarised light. Colour follows the relief: a little darker and warmer in the hollows, paler on worn edges; stains, rust and dirt where they gather.\n'
                f'LIGHT: none painted in: perfectly flat and even, no highlights, no cast shadows, no dark side, no darkening towards the outline.\nWHAT IS LEFT OUT: nothing new, no text, no lines between views; the background stays plain.\nWHAT IT IS FOR: the game lights it by itself, and this is laid on the model by the eye that drew it.\n{sheet.style_text({**style, "light": ""})}')
    else:
        text = (f'WHAT IT IS: {what_is}. The second picture is its approved design sheet and says what it is like. Give back the first picture as the finished HIGH-DETAIL CLAY SCULPT of a master sculptor for a game studio.\n'
                f'WHAT STAYS, pixel over pixel: the canvas, every outline, size, pose and place, and the plain dark background. Only what the first picture has there is there: what belongs to another side (a lock, a face, a handle) is not put on this one.{" " + say["stays"].rstrip(". ") + "." if say.get("stays") else ""} {MORE[k]}\n'
                'WHAT HAS THICKNESS, from the outside in, and how much:\n' + '\n'.join(rows or ['- everything that is a shape in the second picture']) + '\nStrong, clear and uneven as real things are, never a repeated pattern; large forms first, then the small ones upon them.\n'
                f'WHAT DISAPPEARS: {say.get("gone", GONE)}.\nMATTER AND LIGHT: everything in ONE matte light grey clay, no colour at all; soft even light from the upper left, the same in every view; only the relief makes shadow, and nothing casts any on the background.\n'
                'WHAT IT IS FOR: heights are measured out of this picture, so depth is told by soft shading and never by drawn black lines: each dark is a real hollow and each light a real ridge. No text, no lines between views. Give only the picture.')
    return text + ('\n\n' + learned if learned else '') + ('\n\n' + sheet.END if end else '')


STEPS = ('sculpt', 'paint')


def _side(o, kind):
    y, p = (round(o['yaw']) + 180) % 360 - 180, o['pitch']
    if p > 75: return 'above'
    return {0: 'the front', 90: 'its left side', -90: 'its right side', -180: 'the back', 180: 'the back'}.get(y, f'{abs(y)} degrees to its {"left" if y > 0 else "right"}') + (' and above' if p > 25 else '')


def jobs(at, sheet):
    """The pictures that `sculpt`, `paint`, or one of them alone (sculpt-PANEL) stand for; [] when it is another sheet."""
    step_, _, one = sheet.partition('-'); file = Path(at) / 'sculpt' / 'views.json'
    if step_ not in STEPS or one and not file.exists(): return []
    if not file.exists(): raise SystemExit(f'{file} is not there: first forge.py views ID FILE.glb')
    names = list(json.loads(file.read_text(encoding='utf-8'))['panels'])
    if one and one not in names: return []
    return [f'{step_}-{n}' for n in ([one] if one else names)]


def file_of(at, job): step_, _, name = job.partition('-'); return Path(at) / 'sculpt' / f'{name}.{step_}.png'


def asked(forge, id_, job, end=True):
    """The text and the pictures of one job of jobs()."""
    from . import sheet
    flat(forge.style); at, (step_, _, name) = forge.at / 'things' / id_, job.partition('-'); panel = json.loads((at / 'sculpt' / 'views.json').read_text(encoding='utf-8'))['panels'][name]; first = forge.sheet_of(forge.row(id_)) if forge.row(id_) else None; first = at / 'sheets' / f'{first}.png' if first else None
    if first is None or not first.exists(): first = next(iter(sorted((at / 'sheets').glob('*.png'))), None)
    return order(forge.style, forge.thing(id_), forge.kind(id_), name, panel, step_, forge.memory.order(id_, forge.kind(id_), step_), end), [at / 'sculpt' / f'{name}.png' if step_ == 'sculpt' else file_of(at, f'sculpt-{name}')] + ([first] if first else [])


def flat(style):
    if style.get('family') in FLAT: raise SystemExit(f"{style['family']}: flat styles are not sculpted; their relief is tone and line (references/cel.md)")


# ---------------------------------------------------------------- from a picture to heights

def _ball(n): x, y, z = n[..., 0], n[..., 1], n[..., 2]; return np.stack([np.ones_like(x), x, y, z, x * y, y * z, x * z, x * x - y * y, 3 * z * z - 1], -1)


def _tone(n, c):
    """The tone that the light c gives to a direction, and how it changes with it."""
    x, y, z = n[..., 0], n[..., 1], n[..., 2]; t = c[0] + c[1] * x + c[2] * y + c[3] * z + c[4] * x * y + c[5] * y * z + c[6] * x * z + c[7] * (x * x - y * y) + c[8] * (3 * z * z - 1)
    return t, np.stack([c[1] + c[4] * y + c[6] * z + 2 * c[7] * x, c[2] + c[4] * x + c[5] * z - 2 * c[7] * y, c[3] + c[5] * y + c[6] * x + 6 * c[8] * z], -1)


def _within(a, on, r): return soft(a * on, r) / np.maximum(soft(on, r), 1e-3)


def _solid(who, deep, dot):
    """Where a picture can be believed: on the thing, and not at an outline nor where one part stands before another."""
    on = (who >= 0).astype(F); jump = np.zeros_like(on); a, b = np.abs(np.diff(deep, axis=0)) > 6 * dot, np.abs(np.diff(deep, axis=1)) > 6 * dot; jump[1:] += a; jump[:-1] += a; jump[:, 1:] += b; jump[:, :-1] += b; return ((soft(on, 1) > .999) & (soft(jump, 1) < 1e-4)).astype(F)


def _asked(): g = rays.around(4000); g = g[g[:, 2] > -.1]; return np.linalg.lstsq(_ball(g), _even(g), rcond=None)[0]


def lamp(seen):
    """The light of one painted picture, read out of its broad tones and the smooth shape; what the shape does not tell is taken as it was ordered. seen: [(tones, where, directions)]. The tones stay as a screen has them: whatever curve
    bends the fine ones has bent the broad ones too, and the light is read out of those (made linear on both sides, the slopes of four painted things came out within about a tenth of these). Gives the nine numbers of the light, and how bright it is beside the one asked for.
    """
    asked = _asked(); A, y, far = [], [], []
    for pic, good, n in seen:                                    # all of it equally blurred: small relief says nothing of the light
        on = over._pool(good, 4); all_ = soft(over._pool(np.concatenate([_ball(n).astype(F), np.stack([pic, _even(n) - _ball(n) @ asked], -1).astype(F)], -1) * good[..., None], 4), 3) / np.maximum(soft(on, 3), 1e-3)[..., None]; k = (on > .9) & (over._pool(n[..., 2], 4) > .3); A.append(all_[k][:, :9].astype(float)); y.append(all_[k][:, 9].astype(float)); far.append(all_[k][:, 10].astype(float))
    A, y = np.concatenate(A), np.concatenate(y); much = np.median(y) / max(np.median(A @ asked), 1e-3); asked = asked * much; y = y - much * np.concatenate(far); c, w = asked, np.ones(len(y)); I = np.eye(9) * len(y) * 4e-3
    for _ in range(6): c = np.linalg.solve((A * w[:, None]).T @ A + I, (A * w[:, None]).T @ y + I @ asked); w = 1 / (np.abs(A @ c - y) + .02); w /= w.mean()
    return c.astype(F), float(much)


def _steps(A, b, x, dia, n):
    """Conjugate steps towards A x = b."""
    r = b - A(x); z = r / dia; p = z.copy(); rz = float((r * z).sum())
    for _ in range(n):
        q = A(p); a = rz / max(float((p * q).sum()), 1e-20); x = x + a * p; r = r - a * q; z = r / dia; new = float((r * z).sum())
        if new < 1e-10 * max(rz, 1e-20) or new <= 0: break
        p = z + new / rz * p; rz = new
    return x


def _dx(u): g = np.zeros_like(u); g[:, 1:-1] = (u[:, 2:] - u[:, :-2]) / 2; return g
def _dy(u): g = np.zeros_like(u); g[1:-1] = (u[:-2] - u[2:]) / 2; return g                                          # upwards: rows go down
def _dxt(r): g = np.zeros_like(r); g[:, 2:] += r[:, 1:-1] / 2; g[:, :-2] -= r[:, 1:-1] / 2; return g
def _dyt(r): g = np.zeros_like(r); g[:-2] += r[1:-1] / 2; g[2:] -= r[1:-1] / 2; return g


def _box(a, r):
    """A plain mean over (2 r + 1) squared dots, nothing beyond the border: the same forwards and backwards."""
    for ax in (0, 1):
        n = a.shape[ax]; b = np.cumsum(a, ax, dtype=np.float64); z = np.zeros_like(np.take(b, [0], ax)); b = np.concatenate([z, b], ax); i = np.arange(n); a = ((np.take(b, np.minimum(i + r + 1, n), ax) - np.take(b, np.maximum(i - r, 0), ax)) / (2 * r + 1)).astype(F)
    return a


def heights(pic, good, n, dot, c, limit, much=1., shade=.25):
    """
    The height (metres, outwards) whose shading, in the light c, gives the picture; with its leaning as (right, up, towards the eye), and the picture it gives back. What is asked is straight lines and squares: how the tone of each
    dot changes when the height beside it does, the darkness of what lies deep included; solved on a small picture first and then on larger ones, twice each, for the light does not fall off in straight lines.
    """
    pic = pic - (_even(n) - _tone(n, _asked())[0]).astype(F) * much             # what nine numbers cannot tell of the light that was asked for is no relief
    t, _ = _tone(n, c); lift = np.clip(_within(pic, good, 75) / np.maximum(_within(t, good, 75), .05), .6, 1.6); g = rays.around(3000).astype(F); want = np.minimum(pic / lift, np.quantile(_tone(g[g[:, 2] > .2], c)[0], .99)).astype(F); h, w = pic.shape; H = None; levels = [f for f in (8, 4, 2, 1) if min(h, w) / f > 24] or [1]
    for f in levels:
        pad = lambda a: np.pad(a, [(0, -h % f), (0, -w % f)] + [(0, 0)] * (a.ndim - 2), mode='edge'); m = over._pool(pad(good), f) if f > 1 else good; few = lambda a: over._pool(pad(a * (good if a.ndim == 2 else good[..., None])), f) / np.maximum(m, 1e-3)[(...,) + (None,) * (a.ndim - 2)] if f > 1 else a; e0, aim, on, d = few(n), few(want), (m > .6).astype(F), dot * f
        e0 = np.where((m > 1e-3)[..., None], e0, np.array([0, 0, 1], F)); e0 = (e0 / np.maximum(np.linalg.norm(e0, axis=-1, keepdims=True), 1e-6)).astype(F); z = np.maximum(e0[..., 2], .22); px, py = -e0[..., 0] / z, -e0[..., 1] / z; det = 1 + px * px + py * py; A = np.stack([1 + py * py, -px * py, px], -1) / det[..., None]; B = np.stack([-px * py, 1 + px * px, py], -1) / det[..., None]
        u = np.zeros(aim.shape, F) if H is None else (over._wide(H, *(s * f_ // f for s in H.shape))[:aim.shape[0], :aim.shape[1]] / d).astype(F); cups = [(round(1.7 * r), .4 * r) for r in (min(limit * x / dot, 24) / f for x in (.55, 2)) if r >= .6]; f_ = f                       # a hollow is dark by how deep it is for its width
        for turn in range(2):
            G = _dx(u)[..., None] * A + _dy(u)[..., None] * B; G = G / (1 + (np.linalg.norm(G, axis=-1, keepdims=True) / 1.2) ** 4) ** .25; q = e0 - G; l = np.maximum(np.linalg.norm(q, axis=-1), 1e-6); q = q / l[..., None]; t, s = _tone(q, c); s = s - q * (s * q).sum(-1, keepdims=True); low = [(_box(u, r) - u) / lo for r, lo in cups]; deep = sum(np.maximum(x, 0) for x in low) if low else 0 * u; dark = np.exp(-.6 * deep)
            seen = t * (1 - shade * (1 - dark)); off = aim - seen; k = (1 - shade * (1 - dark)) / l; cx, cy = -(s * A).sum(-1) * k, -(s * B).sum(-1) * k; cs = [-t * shade * .6 * dark / lo * (.5 if turn == 0 and H is None else 1 / (1 + np.exp(-np.clip(x * 6, -30, 30)))) for (_, lo), x in zip(cups, low)]; W = on / np.maximum(np.abs(off) / .15, 1)
            J = lambda v: cx * _dx(v) + cy * _dy(v) + sum(a * (_box(v, r) - v) for a, (r, _) in zip(cs, cups)); Jt = lambda r_: _dxt(cx * r_) + _dyt(cy * r_) + sum(_box(a * r_, r) - a * r_ for a, (r, _) in zip(cs, cups)); flat, calm, still = .0015, .0025, 2e-3 * (d / limit) ** 2; most = np.maximum(.05, cx * cx + cy * cy); Txx, Tyy, Txy = flat + .15 * (most - cx * cx), flat + .15 * (most - cy * cy), -.15 * cx * cy       # what the light cannot tell, a slope along its edge, costs more: else it comes out in streaks

            def all_(v): a = _bends(v); gx, gy = _dx(v), _dy(v); return Jt(W * J(v)) + _dxt(Txx * gx + Txy * gy) + _dyt(Txy * gx + Tyy * gy) + calm * _bends(a) + still * v + (1 - on) * .05 * v
            dia = W * ((cx ** 2 + cy ** 2) / 2 + sum(a * a for a in cs)) + (Txx + Tyy) / 2 + 20 * calm + still + (1 - on) * .05; u = _steps(all_, Jt(W * (off + J(u))), u, dia, {8: 60, 4: 50, 2: 30, 1: 16}[f]).astype(F)
        H = u * d
    H = (limit * np.tanh(H / limit)).astype(F)[:h, :w]; u = H / dot; A, B = A[:h, :w], B[:h, :w]; G = _dx(u)[..., None] * A + _dy(u)[..., None] * B; t0 = _tone(n, c)[0]; fine_ = lambda a: ((a - _within(a, good, 12)) * good)[good > 0].std()
    G *= np.clip(fine_(want - t0) / max(fine_(_tone(unit(n - G), c)[0] - t0), 1e-4), 1, 1.5); q = unit(n - G); return H, G.astype(F), (_tone(q, c)[0] * lift).astype(F), float((np.abs(_tone(q, c)[0] - want) * good).sum() / max(good.sum(), 1))


def _bends(v): b = np.zeros_like(v); b[1:-1, 1:-1] = v[1:-1, 2:] + v[1:-1, :-2] + v[2:, 1:-1] + v[:-2, 1:-1] - 4 * v[1:-1, 1:-1]; return b


def read(at, file, limit, step_='sculpt', only=(), say=print):
    """Every painted picture of a thing, laid on its render by the outline and read: [{panel, view, leaning or colour, trust, depth}]."""
    at = Path(at); told = json.loads((at / 'sculpt' / 'views.json').read_text(encoding='utf-8'))['panels']

    def one(job):
        name, r, path = job; W, H = r['size']; begun = time.time(); im = over.shaped(Image.open(path).convert('RGB'), W, H, at / 'sculpt' / f'{name}.png')
        im = np.asarray(im.resize((W, H), Image.LANCZOS) if im.size != (W, H) else im, F) / 255; mask, net, got = over.body(im), _net(file, r), []; grey = im @ np.array([.3, .59, .11], F)
        for o in r['views']:
            (a, b), (w, h) = o['from'], o['size']; cut = (slice(b, b + h), slice(a, a + w)); who, n, deep = _see(net, o, w, h); dx, dy, before, after = over.lies(mask[cut].astype(F), (who >= 0).astype(F)); dx, dy = (most * np.tanh(v / most) * (before < .995) for most, v in ((.015 * max(w, h), dx), (.015 * max(w, h), dy))); y, x = np.mgrid[:h, :w].astype(F); dot = 1 / o['k']; good = _solid(who, deep, dot)
            full = over.filled(im[cut], over._soft(mask[cut].astype(F), 1) > .98).astype(F) if step_ == 'paint' else grey[cut][..., None]; laid = over._read(full, x + dx, y + dy); got.append({'panel': name, 'o': o, 'r': r, 'who': who, 'n': n, 'deep': deep, 'dot': dot, 'good': good, 'pic': laid, 'trust': np.clip(soft(good, 5) * 2 - 1, 0, 1) * good, 'same': (before, after)})
        if step_ == 'sculpt':
            c, much = lamp([(g['pic'][..., 0], g['good'], g['n']) for g in got]); [g.update(lamp=c) for g in got]; show = np.zeros((H, 3 * W), F)
            for g in got:
                (a, b), (w, h) = g['o']['from'], g['o']['size']; tall, G, back, g['off'] = heights(g['pic'][..., 0], g['good'] * (g['n'][..., 2] > .2), g['n'], g['dot'], c, limit, much); A = np.stack(rays.eye(g['o']['yaw'], g['o']['pitch'])); g['lean'] = (G @ (A @ np.array(g['o']['turn']))).astype(F); on = g['who'] >= 0
                for k, z in enumerate((g['pic'][..., 0], back, tall / limit * .5 + .5)): show[b:b + h, k * W + a:k * W + a + w] = z * on
            Image.fromarray((np.clip(show, 0, 1) * 255).astype(np.uint8)).save(at / 'sculpt' / f'read-{name}.jpg', quality=88)
        alike = ', '.join(f"{g['same'][1] * 100:.0f} %" for g in got); say(f'  {step_} {name}: outlines {alike} alike' + (f", tones off by {np.mean([g['off'] for g in got]) * 100:.1f} %" if step_ == 'sculpt' else '') + f', {time.time() - begun:.0f} s' + ('' if min(g['same'][1] for g in got) > .9 else '. LOOK at it: that is another shape, have it made again'), flush=True); return got
    work = [(n, r, p) for n, r in told.items() if (not only or n in only) and (p := file_of(at, f'{step_}-{n}')).exists()]; lack = [n for n in told if not file_of(at, f'{step_}-{n}').exists() and (not only or n in only)]
    if lack: say(f'  {step_}: not there yet: ' + ', '.join(lack))
    if not work: raise SystemExit(f'nothing to lay: forge.py paint ID {step_}')
    with ThreadPoolExecutor(4) as pool: return [g for some in pool.map(one, work) for g in some]


# ---------------------------------------------------------------- one height for the whole thing

def _laid(p): return np.flatnonzero(~p['worn']) if p.get('worn') is not None else np.arange(len(p['f']))


def _under(p, size): u = np.clip((p['uv'][p['f']].mean(1) * size).astype(int), 0, size - 1); return u[:, 1] * size + u[:, 0]          # the dot under the middle of each triangle


def _halves(parts, side=1, size=512):
    """
    Left and right that share one place of the picture, as those of most beasts do. The triangles on the other side than `side` (1: its left is carved, -1: its right) that lie over their own reflection are told apart: they only wear
    what is laid there. Gives their share of the whole.
    """
    for p in parts: p.pop('worn', None)
    tall = float(np.max(np.max([p['v'].max(0) for p in parts], 0) - np.min([p['v'].min(0) for p in parts], 0))); P = np.full((size * size, 3), 9e9); mid = [p['v'][p['f']].mean(1) for p in parts]; much = all_ = 0.
    for p, m in zip(parts, mid):
        k = np.flatnonzero(m[:, 0] * side >= 0)
        for t, x, y, s in rays.dots(p['uv'][p['f'][k]] * size - .5, size, size): at = y * size + x; P[at] = (p['v'][p['f'][k[t]]] * s[..., None]).sum(1)
    for p, m in zip(parts, mid):
        at = _under(p, size); a = p['v'][p['f']]; area = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1); worn = (m[:, 0] * side < 0) & (np.linalg.norm(P[at] * [-1, 1, 1] - m, axis=1) < .02 * tall); much += area[worn].sum(); all_ += area.sum()
        if worn.any(): p['worn'] = worn
    return much / max(all_, 1e-12)


class Cloth:
    """The dots of the picture of a thing: which place of it each one is, and which dots are neighbours on the thing, across the cuts of the picture too. Triangles that a piece says it only wears ('worn') are left out."""
    def __init__(self, parts, size):
        S = self.size = size; self.parts, self.half = parts, None; self.part, self.tri, self.s = np.full(S * S, -1, np.int16), np.zeros(S * S, np.int64), np.zeros((S * S, 3), F); self.twice = 0
        for i, p in enumerate(parts):
            own_ = _laid(p)
            for t, x, y, s in rays.dots(p['uv'][p['f'][own_]] * S - .5, S, S): t = own_[t]; at = y * S + x; new = self.part[at] < 0; self.twice += int((~new).sum()); at = at[new]; self.part[at], self.tri[at], self.s[at] = i, t[new], s[new]
        self.at = np.flatnonzero(self.part >= 0); self.on = (self.part >= 0).reshape(S, S); self.p, self.n = self.mix('v'), unit(self.mix('n')); P = np.zeros((S, S, 3), F); P[self.on] = self.p; self.P = P; own = self.part.reshape(S, S); self.dot = math.sqrt(sum(np.linalg.norm(np.cross(p['v'][p['f'][:, 1]] - p['v'][p['f'][:, 0]], p['v'][p['f'][:, 2]] - p['v'][p['f'][:, 0]]), axis=1).sum() / 2 for p in ({'v': p['v'], 'f': p['f'][_laid(p)]} for p in parts)) / max(len(self.at), 1)); self.side = []
        for ax in (0, 1):
            a, b = ((slice(None, -1), slice(None)), (slice(1, None), slice(None))) if ax == 0 else ((slice(None), slice(None, -1)), (slice(None), slice(1, None))); d = P[b] - P[a]; l = np.linalg.norm(d, axis=-1); self.side.append((a, b, d, (self.on[a] & self.on[b] & (own[a] == own[b]) & (l < 4 * self.dot)).astype(F) / np.maximum(l / self.dot, .3) ** 2))
        self.seams()

    def mix(self, key):
        out = np.zeros((len(self.at), 3)); who = self.part[self.at]
        for i, p in enumerate(self.parts): m = who == i; out[m] = (p[key][p['f'][self.tri[self.at[m]]]] * self.s[self.at[m]][..., None]).sum(1)
        return out

    def seams(self):
        """Pairs of dots that lie side by side on the thing and far from each other in the picture."""
        S, one, two = self.size, [], []
        for i, p in enumerate(self.parts):
            f = p['f'][_laid(p)]; same = np.unique(np.round(p['v'] * 1e5).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); c = np.concatenate([f[:, 2], f[:, 0], f[:, 1]]); flip = same[e[:, 0]] > same[e[:, 1]]; e[flip] = e[flip][:, ::-1]; key = same[e[:, 0]].astype(np.int64) * (same.max() + 1) + same[e[:, 1]]; o = np.argsort(key, kind='stable'); k = key[o]; m = np.flatnonzero(k[1:] == k[:-1]); a, b = o[m], o[m + 1]; u = p['uv'] * S - .5; cut = (np.abs(u[e[a]] - u[e[b]]).max((1, 2)) > .5); a, b = a[cut], b[cut]
            if not len(a): continue
            n1, n2 = (unit(np.cross(p['v'][f[x % len(f), 1]] - p['v'][f[x % len(f), 0]], p['v'][f[x % len(f), 2]] - p['v'][f[x % len(f), 0]])) for x in (a, b)); soft_ = (n1 * n2).sum(1) > .5; a, b = a[soft_], b[soft_]
            if not len(a): continue
            many = np.maximum(1, np.ceil(np.linalg.norm(u[e[a, 1]] - u[e[a, 0]], axis=1))).astype(int); who = np.repeat(np.arange(len(a)), many); t = ((np.arange(len(who)) - np.repeat(np.cumsum(many) - many, many) + .5) / many[who])[:, None]; dots = []
            for x in (a, b): q = u[e[x, 0]][who] * (1 - t) + u[e[x, 1]][who] * t; into = u[c[x]][who] - q; q = q + into / np.maximum(np.linalg.norm(into, axis=1, keepdims=True), 1e-6) * .8; r = np.clip(np.rint(q).astype(int), 0, S - 1); dots.append(r[:, 1] * S + r[:, 0])
            ok = (self.part[dots[0]] == i) & (self.part[dots[1]] == i) & (dots[0] != dots[1]); one.append(dots[0][ok]); two.append(dots[1][ok])
        self.a, self.b = (np.concatenate(x) if x else np.zeros(0, np.int64) for x in (one, two)); self.d = self.P.reshape(-1, 3)[self.b] - self.P.reshape(-1, 3)[self.a]; ok = np.linalg.norm(self.d, axis=1) < 6 * self.dot; self.a, self.b, self.d = self.a[ok], self.b[ok], self.d[ok]

    def solve(self, go, hold, x, n, much=None):
        """The values whose steps from dot to dot are `go` (one for each direction, and one for the cuts), held to `hold` (weight, value)."""
        w = [s[3] if much is None else s[3] * np.minimum(much[s[0]], much[s[1]]) for s in self.side]; ws = np.full(len(self.a), 1., F) if much is None else np.minimum(much.ravel()[self.a], much.ravel()[self.b]); S = self.size

        def back(gx, gs):
            out = np.zeros((S, S), F)
            for (a, b, *_), k, g in zip(self.side, w, gx): out[b] += k * g; out[a] -= k * g
            if len(self.a): out += (np.bincount(self.b, ws * gs, S * S) - np.bincount(self.a, ws * gs, S * S)).reshape(S, S).astype(F)
            return out

        def A(v): r = v.ravel(); return back([v[b] - v[a] for a, b, *_ in self.side], r[self.b] - r[self.a]) + hold[0] * v
        dia = np.full((S, S), 1e-6, F) + hold[0]
        for (a, b, *_), k in zip(self.side, w): dia[a] += k; dia[b] += k
        if len(self.a): dia += (np.bincount(self.a, ws, S * S) + np.bincount(self.b, ws, S * S)).reshape(S, S).astype(F)
        return _steps(A, (back(*go) if go else 0) + hold[0] * hold[1], x, dia, n).astype(F)

    def soften(self, h, r):
        """Blurred by r metres along the thing, across its cuts too; what is broad is worked out on a picture of half the size."""
        if r > 6 * self.dot and self.half is not None:
            c = self.half; on = over._pool(self.on.astype(F), 2); small = np.where(c.on, over._pool(h * self.on, 2) / np.maximum(on, .25), 0).astype(F); return over._wide(over.filled(c.soften(small, r)[..., None], c.on)[..., 0], self.size, self.size) * self.on
        k = np.where(self.on, (self.dot / r) ** 2 * 2, 1.).astype(F); return self.solve(None, (k, h), h.copy(), 40)

    def spread(self, x):
        """Values by dot of the thing, as a picture."""
        out = np.zeros((self.size, self.size, *x.shape[1:]), F); out[self.on] = x; return out


def _project(c, g, flip):
    """Where the dots of the thing lie in one view, how well they are seen there, and how straight."""
    o = g['o']; M = np.array([flip, 1., 1.]); R = np.array(o['turn']); A = np.stack(rays.eye(o['yaw'], o['pitch'])) @ R; q, face = (c.p * M - o['mid']) @ A.T, (c.n * M) @ A[2]; x, y = (q[:, 0] - o['frame'][0]) * o['k'] + o['at'][0] - o['from'][0] - .5, (o['frame'][3] - q[:, 1]) * o['k'] + o['at'][1] - o['from'][1] - .5; w, h = o['size']
    ok = (face > .15) & (x > 1) & (y > 1) & (x < w - 2) & (y < h - 2)
    if g['r'].get('mirror'): ok &= c.p[:, 0] * flip >= -.02
    ok &= g['r_shown'][c.part[c.at], c.tri[c.at]] if flip == 1 and not g['r'].get('mirror') else True
    ok &= g['r_shown'].any(1)[c.part[c.at]]                      # hair close to a skull is no skull
    i = np.flatnonzero(ok); x, y = x[i], y[i]; j, k = np.clip(np.rint(y).astype(int), 0, h - 1), np.clip(np.rint(x).astype(int), 0, w - 1); near = (g['who'][j, k] >= 0) & (np.abs(g['deep'][j, k] - q[i, 2]) < g['dot'] * (2 + 2 / np.maximum(face[i], .2))); i, x, y = i[near], x[near], y[near]; return i, x, y, step(.15, .5, face[i]) * over._read(g['trust'][..., None], x, y)[:, 0], M, face[i]


def _eyes(c, got):
    """Each view, and its reflection where left stands for right: (view, dots, right, down, how well seen, left or right, how straight)."""
    top = max(len(p['f']) for p in c.parts)
    for g in got:
        g['r_shown'] = np.zeros((len(c.parts), top), bool)
        for i, p in enumerate(c.parts): g['r_shown'][i, :len(p['f'])] = _shown(p, g['r'])
        for flip in ((1, -1) if g['r'].get('mirror') else (1,)):
            i, *rest = _project(c, g, flip)
            if len(i): yield (g, i, *rest)


def _gather(c, got, key, sharp):
    """What all the views say of each dot, each as much as it sees it straight. Gives (values, how well the best one saw it)."""
    out, W, best = np.zeros((len(c.p), 3), np.float64), np.zeros(len(c.p)), np.zeros(len(c.p))
    for g, i, x, y, t, M, _ in _eyes(c, got): k = t ** sharp + 1e-12; out[i] += over._read(g[key], x, y) * k[:, None]; W[i] += k; best[i] = np.maximum(best[i], t)
    return out / np.maximum(W, 1e-12)[:, None], best


def _part(got, broad):
    """What is broader than `broad` metres in the leaning of each view, apart from the rest; and how far inside its picture each dot lies, so that one picture hands over to the next softly and not at its cut."""
    def one(g):
        n = max(1, int(broad / g['dot'] / 8)); h, w = g['good'].shape; pad = lambda a: np.pad(a, [(0, -h % n), (0, -w % n)] + [(0, 0)] * (a.ndim - 2)); on = over._pool(pad(g['good']), n); r = broad / g['dot'] / n; near = soft(on, r)[..., None]
        g['wide'] = over._wide(np.concatenate([soft(over._pool(pad(g['lean'] * g['good'][..., None]), n), r) / np.maximum(near, 1e-3), step(.5, 1, near)], -1), on.shape[0] * n, on.shape[1] * n)[:h, :w].astype(F)
    with ThreadPoolExecutor(4) as pool: list(pool.map(one, got))


def _lean(c, got):
    """
    How the relief leans at each dot, out of all the views. Painters do not put the same hair in the same place in two pictures, and two coats half a tuft apart put each other out when they are mixed: so only what is broad is an
    understanding between all of them, and what is fine is told by the one that looks at the place most straight and from nearest. Gives (leaning, how well the best one saw it).
    """
    eyes = list(_eyes(c, got)); N = len(c.p); finest = min(g['dot'] for g in got); top, best, W, B = (np.zeros(N) for _ in range(4)); wide, fine = np.zeros((N, 3)), np.zeros((N, 3)); rank, low = [], []
    for g, i, x, y, t, M, face in eyes: b = over._read(g['wide'], x, y); s = face * np.minimum(1, 2 * t) * (finest / g['dot']) ** .25 * (.6 + .4 * b[:, 3]); rank.append(s); low.append(b[:, :3]); top[i] = np.maximum(top[i], s); best[i] = np.maximum(best[i], t)
    for (g, i, x, y, t, M, _), s, b in zip(eyes, rank, low):
        k = t ** 5 + 1e-12; wide[i] += b * M * k[:, None]; W[i] += k; near = np.flatnonzero(s > top[i] - .12); i, k = i[near], np.exp((s[near] - top[i[near]]) * 45); fine[i] += (over._read(g['lean'], x[near], y[near]) - b[near]) * M * k[:, None]; B[i] += k
    return wide / np.maximum(W, 1e-12)[:, None] + fine / np.maximum(B, 1e-12)[:, None], best


_fill = over.bled      # its name until 1.3.0: whoever builds on these parts still calls it so


def _tones(c, got):
    """
    The colours out of all the views. Each painting comes back with a tone of its own, and a trunk painted in one and arms painted in another would be of two people: so what is broader than a hand, measured along the skin and not
    along a picture, is an understanding between all the views that see the place, and the detail on it comes from the one that looks at it straight. Gives (colours, how well the best one saw them).
    """
    d = Cloth(c.parts, min(512, c.size)); wide = .03 * float(max(np.ptp(np.concatenate([p['v'] for p in c.parts]), axis=0))); known = []; N, M_ = len(d.p), len(c.p); log = lambda g, x, y: np.log(np.maximum(over._read(g['pic'], x, y), .02))
    for g, i, x, y, t, M, _ in _eyes(d, got):
        k, a = np.zeros(N, F), np.zeros((N, 3), F); k[i] = t; a[i] = log(g, x, y) * t[:, None]; near = np.maximum(d.soften(d.spread(k), wide)[d.on], 1e-3); low = np.stack([d.soften(d.spread(a[:, j]), wide)[d.on] for j in range(3)], 1) / near[:, None]; known.append(((id(g), int(M[0])), i, t, low[i]))
    gain = over._gains([(None, i, np.exp(low), None, t) for _, i, t, low in known], N); tone, W = np.zeros((N, 3)), np.zeros(N); up = lambda a, on: over._wide(over.filled(a, on), c.size, c.size)[c.on]
    for (_, i, t, low), k in zip(known, gain): tone[i] += (low + np.log(k)) * t[:, None] ** 2; W[i] += t ** 2
    tone = up(d.spread((tone / np.maximum(W, 1e-9)[:, None]).astype(F)), d.on & (d.spread(W.astype(F)) > 1e-6)); own = {k: (i, low) for k, i, _, low in known}; fine, B, best = np.zeros((M_, 3)), np.zeros(M_), np.zeros(M_)
    for g, i, x, y, t, M, _ in _eyes(c, got):
        best[i] = np.maximum(best[i], t); k = own.get((id(g), int(M[0])))
        if k is None: continue
        on = np.zeros(N, bool); on[k[0]] = True; a = np.zeros((N, 3), F); a[k[0]] = k[1]; s = t ** 6 + 1e-12; fine[i] += (log(g, x, y) - up(d.spread(a), d.spread(on.astype(F)) > 0)[i]) * s[:, None]; B[i] += s
    return np.clip(np.exp(tone + fine / np.maximum(B, 1e-12)[:, None]), 0, 1), best


def _step_of(c, h):
    """How a height leans at each dot of the thing, as a vector along its skin."""
    S = c.size; g, n = [np.zeros((S, S), F) for _ in range(2)], [np.zeros((S, S), F) for _ in range(2)]; D = [np.zeros((S, S, 3), F) for _ in range(2)]
    for k, (a, b, d, w) in enumerate(c.side):
        on = w > 0; e = (h[b] - h[a]) * on
        for s in (a, b): g[k][s] += e; n[k][s] += on; D[k][s] += d * on[..., None]
    gx, gy = (np.where(m > 0, x / np.maximum(m, 1), 0)[c.on] for x, m in zip(g, n)); X, Y = (np.where(m[..., None] > 0, x / np.maximum(m, 1)[..., None], 0)[c.on] for x, m in zip(D, n)); a, b, e = (X * X).sum(1), (Y * Y).sum(1), (X * Y).sum(1); q = a * b - e * e; ok = q > 1e-3 * c.dot ** 4; q = np.where(ok, q, 1); return np.where(ok[:, None], X * ((b * gx - e * gy) / q)[:, None] + Y * ((a * gy - e * gx) / q)[:, None], 0)


def _grouped(file, size, say, got):
    """Pieces that share a picture, of those that the views show. Who has no place in one yet, or lies there over somebody else, is laid flat anew, if no colours hang from it."""
    d, sets = file.doc, {}; shown = [r for i, r in enumerate(x['r'] for x in got) if not any(r is y['r'] for y in got[:i])]
    for p in file.parts:
        if not any(_shown(p, r).any() for r in shown): continue
        t = (d['materials'][p['p']['material']].get('pbrMetallicRoughness') or {}).get('baseColorTexture') if 'material' in p['p'] else None; sets.setdefault(t['index'] if t else None, []).append(p)
    out = []
    for tex, parts in sets.items():
        good = all(p['uv'] is not None and p['uv'].min() > -1e-4 and p['uv'].max() < 1 + 1e-4 for p in parts)
        if good and (both := _halves(parts)) > .05: say(f'  {both * 200:.0f} % of ' + ', '.join(p['name'] for p in parts[:4]) + (' ...' if len(parts) > 4 else '') + ' has left and right on one place of the picture: one half is carved, and the other wears the same')
        c = Cloth(parts, 256) if good else None
        if tex is None and (not good or c.twice > .25 * len(c.at)):
            flat_ = []
            for p in parts: _, first, back = np.unique(np.round(p['v'] * 1e6).astype(np.int64), axis=0, return_index=True, return_inverse=True); flat_.append(dense.Piece(p['name'], p['v'][first], back.ravel()[p['f']]))
            [p.pop('worn', None) for p in parts]; dense.unfold(flat_, size); [file.split(p, q.uv * [1, -1] + [0, 1]) for p, q in zip(parts, flat_)]
        elif not good: say('  LOOK ' + ', '.join(p['name'] for p in parts) + ': no place of its own in a picture, left as it is'); continue
        out.append(parts)
    return out


def _told(parts, got, key, sharp):
    """The pieces that the painter's pictures tell something of, and those that only wear what one of them has. Where left and right share their place, the half that the pictures show better is the one that is laid."""
    def ask():
        c = Cloth(parts, 256); _, seen = _gather(c, got, key, sharp); own = c.part[c.at]; some, whose = [], []
        for i, p in enumerate(parts): m = own == i; some.append(m.any() and (seen[m] > .1).mean() > .02); w = c.part[_under(p, 256)]; w = w[w >= 0]; n = np.bincount(w, minlength=len(parts)); whose.append(int(n.argmax()) if len(w) and n[i] < .1 * len(w) else i)
        return [p for p, i in zip(parts, whose) if some[i]], seen.mean() if len(seen) else 0
    out, seen = ask()
    if any(p.get('worn') is not None for p in parts):
        _halves(parts, -1); other, more = ask()
        if more > 1.1 * seen: return other
        _halves(parts)
    return out


def _strength(file, got, broad, pics):
    """
    How much the detail finer than `broad` metres stands out in the finished file, for 1 in the sculpt: each view drawn again with its own light, out of the pictures as they were written. pics: piece -> (leaning, openness). {panel: share}
    """
    parts = file.parts; first = np.cumsum([0] + [len(p['v']) for p in parts]); uv, tan = (np.concatenate([p[k] if p.get(k) is not None else np.zeros((len(p['v']), n)) for p in parts]) for k, n in (('uv', 2), ('tangent', 4)))

    def one(g):
        net = _net(file, g['r']); o = g['o']; who, n, _, s = _see(net, o, *o['size'], shares=True); on = (who >= 0) & (g['good'] > 0) & (n[..., 2] > .5); y, x = np.nonzero(on); t, s = net[2][who[on]], s[on][..., None]; A = np.stack(rays.eye(o['yaw'], o['pitch'])) @ np.array(o['turn']); u = (uv[t] * s).sum(1); tone = np.zeros(on.shape, F); piece = np.searchsorted(first, t[:, 0], 'right') - 1; has = np.zeros(len(t), bool)
        for i in np.unique(piece):
            if i not in pics: continue
            m = piece == i; has[m] = True; lean, open_ = pics[i]; q = over._read(lean, u[m, 0] * lean.shape[1] - .5, u[m, 1] * lean.shape[0] - .5) * 2 - 1; T = unit((tan[t[m], :3] * s[m]).sum(1)); N = unit(n[y[m], x[m]] @ A); B = np.cross(N, T) * tan[t[m][:, 0], 3:]; tone[y[m], x[m]] = _tone(unit(T * q[:, :1] + B * q[:, 1:2] + N * q[:, 2:]) @ A.T, g['lamp'])[0] * over._read(open_, u[m, 0] * open_.shape[1] - .5, u[m, 1] * open_.shape[0] - .5)[:, 0]
        on[y[~has], x[~has]] = False; on = (soft(on.astype(F), 2) > .99).astype(F); r = broad / g['dot']
        if on.sum() < 400: return None
        out = [(((a - (low := _within(a, on, r))) / np.maximum(low, .05))[on > 0] ** 2).sum() for a in (g['pic'][..., 0], tone)]; return g['panel'], out
    sums = {}
    with ThreadPoolExecutor(4) as pool:
        for r in pool.map(one, got):
            if r: a = sums.setdefault(r[0], [0., 0.]); a[0] += r[1][0]; a[1] += r[1][1]
    return {k: math.sqrt(b / max(a, 1e-12)) for k, (a, b) in sums.items()}


def carve(at, what=None, out=None, size=0, deep=0., only=(), net=True, say=print):
    """
    Lays the sculpted pictures of a thing on its model and writes it anew. deep: metres that relief may go out or in; net: the broad part moves its points, where they are near enough to each other. Beside it, in at/sculpt/bake, what finish.Finish()
    asks for to paint on it. Gives the path.
    """
    begun = time.time(); at = Path(at); told = json.loads((at / 'sculpt' / 'views.json').read_text(encoding='utf-8')); what = what or told['file']; file = File(what); thing = json.loads((at / 'thing.json').read_text(encoding='utf-8')) if (at / 'thing.json').exists() else {}; out = Path(out or Path(what).with_name(Path(what).stem + '-carved.glb'))
    tall = float(np.max(np.max([p['v'].max(0) for p in file.parts], 0) - np.min([p['v'].min(0) for p in file.parts], 0))); limit = deep or (thing.get('sculpt') or {}).get('deep', 0) / 1000 or {'body': .009, 'hand': .005}.get(told['kind'], .011 * tall ** .75); size = size or _size(told)
    got = read(at, file, limit, only=only, say=say); groups = _grouped(file, size, say, got); pics = {}
    for n_, parts in enumerate(groups):
        parts, h = _told(parts, got, 'lean', 5), None
        if not parts: continue                                   # nobody sculpted it: it keeps what it has
        file.own(parts); c = Cloth(parts, 256)
        full, finest = size, min(g['dot'] for g in got)
        while full > 512 and c.dot * 256 / full < .6 * finest: full //= 2          # no finer than what was painted
        broad = max(.01 * tall, 10 * max(c.dot * 256 / full, finest)); _part(got, broad)           # what is finer than this is told by one view alone: a hundredth of the thing, and never less than ten dots
        for S in (full // 4, full // 2, full):                   # a small picture first: what is broad is settled there for little
            c, before = Cloth(parts, S), h is not None and c; c.half = before or None; G, seen = _lean(c, got); G = G - c.n * (G * c.n).sum(1, keepdims=True); G = G / (1 + (np.linalg.norm(G, axis=1, keepdims=True) / 1.1) ** 4) ** .25; sure = step(.05, .3, seen); L, K = c.spread(G * sure[:, None]), c.spread(np.maximum(sure, .03)); go = [((L[a] + L[b]) / 2 * d).sum(-1) for a, b, d, _ in c.side]; f = L.reshape(-1, 3)
            h = np.zeros((S, S), F) if h is None else over._wide(h, S, S) * c.on; h = c.solve((go, ((f[c.a] + f[c.b]) / 2 * c.d).sum(1)), (np.where(c.on, (c.dot / (14 * limit)) ** 2, 1.).astype(F), 0), h, 80 if S < full else 50, K)
        h = (limit * np.tanh(h / limit)).astype(F) * c.on; G = _step_of(c, h) * np.maximum(sure, 0)[:, None]; G = G / (1 + (np.linalg.norm(G, axis=1, keepdims=True) / 1.3) ** 4) ** .25; way = unit(c.n - G)
        hollow = np.clip((c.soften(h, .4 * limit) - h) / (.12 * limit), 0, 1) * .45 + np.clip((c.soften(h, 1.4 * limit) - h) / (.35 * limit), 0, 1) * .5
        if net: _push(file, parts, c, c.soften(h, 1.1 * limit), limit)
        c.n = unit(c.mix('n')); lean = np.zeros((len(c.p), 3), F); who = c.part[c.at]
        for i, p in enumerate(parts):
            corner = p['n'][p['f']]; T, B = file.ways(p); m = who == i; t, s = c.tri[c.at[m]], c.s[c.at[m]][..., None]; lean[m] = dense._told(way[m], unit((T[t] * s).sum(1)), unit((B[t] * s).sum(1)), unit((corner[t] * s).sum(1)))
        fill = lambda x, ground: over.bled(np.where(c.on[..., None] if x.ndim == 3 else c.on, x, ground).astype(F), c.on); shade = 1 - .55 * hollow; normal = fill(c.spread(lean * .5 + .5), np.array([.5, .5, 1], F)); worn = np.repeat(fill(shade * c.on, 1.)[..., None], 3, -1)
        two = [_png(normal, 'JPEG', quality=91, subsampling=0), _png(np.asarray(Image.fromarray((worn * 255).astype(np.uint8)).resize((full // 2, full // 2), Image.BOX)) / 255, 'JPEG', quality=86)]; a, b = (file.picture(k, x, 'image/jpeg') for k, x in zip(('relief', 'hollows'), two)); two = [np.asarray(Image.open(io.BytesIO(x)).convert('RGB'), F) / 255 for x in two]
        for p in parts: file.material(p, normal=a, worn=b); pics[next(i for i, q in enumerate(file.parts) if q is p)] = two
        _bake(at / 'sculpt' / ('bake' if not n_ else f'bake-{n_ + 1}'), c, way, lean, shade[c.on], [p['name'] for p in parts]); say(f'  one height of {len(got)} views on {len(c.at)} dots of {c.dot * 1000:.2f} mm: from {h[c.on].min() * 1000:.1f} to {h[c.on].max() * 1000:.1f} mm, {(seen > .3).mean() * 100:.0f} % of it seen; finer than {broad * 1000:.0f} mm, each place by one view', flush=True)
    file.save(out); told['carved'] = str(out); (at / 'sculpt' / 'views.json').write_text(json.dumps(told, indent=1) + '\n', encoding='utf-8'); alike = _strength(file, got, .01 * tall, pics)
    if alike: say('  fine detail of the model for 100 of the sculpt, in the same light: ' + ', '.join(f'{k} {v * 100:.0f}' for k, v in alike.items()), flush=True)
    if lost := [k for k, v in alike.items() if v < LOST]: say('  LOOK at ' + ', '.join(lost) + ': much of the fine detail was lost on the way. Is the sculpt of another shape, is its place in the picture small (--size), or is it deeper than --deep lets it be?')
    say(f"  {out}: {sum(len(p['f']) for p in file.parts)} triangles, {out.stat().st_size // 1024} KB, {time.time() - begun:.0f} s"); return out


def _size(told):
    """As many dots as the painter's pictures have to give, and not more."""
    return 1024 if told['kind'] not in ('body', 'building') and sum((o['frame'][2] - o['frame'][0]) * (o['frame'][3] - o['frame'][1]) * o['k'] ** 2 for p in told['panels'].values() for o in p['views']) < 1.8e6 else 2048


def _push(file, parts, c, broad, limit):
    """The broad part of the relief moves the points of the net, all the copies of a point together, and only where they lie near enough to tell it. The edges of what is straight stay."""
    S = c.size; V = np.concatenate([p['v'] for p in parts]); own = np.cumsum([0] + [len(p['v']) for p in parts]); fs = np.concatenate([p['f'] + k for p, k in zip(parts, own)]); _, same = np.unique(np.round(V * 1e5).astype(np.int64), axis=0, return_inverse=True); same = same.ravel(); n = same.max() + 1; e = np.concatenate([fs[:, :2], fs[:, 1:], fs[:, [2, 0]]]); l = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1); edge = np.zeros(n); many = np.zeros(n)
    for k in (0, 1): edge += np.bincount(same[e[:, k]], l, n); many += np.bincount(same[e[:, k]], minlength=n)
    edge /= np.maximum(many, 1); face = np.cross(V[fs[:, 1]] - V[fs[:, 0]], V[fs[:, 2]] - V[fs[:, 0]]); area = np.linalg.norm(face, axis=1); flat = unit(face); N = unit(dense._sum(same[fs].ravel(), np.repeat(face, 3, 0), n)); turn = np.ones(n); np.minimum.at(turn, same[fs].ravel(), (np.repeat(flat, 3, 0) * N[same[fs].ravel()]).sum(1)); rims = np.zeros(n)
    wide = over.filled(broad[..., None], c.on)[..., 0]; uv = np.concatenate([p['uv'] for p in parts]); x = over._read(wide[..., None], uv[:, 0] * S - .5, uv[:, 1] * S - .5)[:, 0]; h = np.bincount(same, x, n) / np.bincount(same, minlength=n); h *= np.clip(2 - edge / (2.2 * limit), 0, 1) * step(.55, .8, turn); new = V + (N * h[:, None])[same]
    after = np.cross(new[fs[:, 1]] - new[fs[:, 0]], new[fs[:, 2]] - new[fs[:, 0]]); N2 = unit(dense._sum(same[fs].ravel(), np.repeat(after, 3, 0), n)); old = np.concatenate([p['n'] for p in parts]); n1 = unit(old + (N2 - N)[same])
    for p, a, b in zip(parts, own, own[1:]): file.place(p, new[a:b], n1[a:b])


def _bake(to, c, way, lean, shade, names):
    """The same that dense.bake() leaves, so that finish.Finish() and its matters, dust and wear go on from here. Row 0 is the lowest."""
    to.mkdir(parents=True, exist_ok=True); put = lambda x: c.spread(np.asarray(x, F))[::-1]
    for k, x in (('place', c.p), ('way', way), ('lean', lean), ('shade', shade)): np.save(to / f'{k}.npy', put(x))
    np.save(to / 'piece.npy', np.where(c.on, c.part.reshape(c.size, c.size) + 1, 0).astype(np.int16)[::-1]); (to / 'pieces.json').write_text(json.dumps({str(i + 1): {'name': n, 'matter': ''} for i, n in enumerate(names)}, indent=1), encoding='utf-8')


def colour(at, what=None, out=None, size=0, rough=.8, only=(), say=print):
    """The third showing: the painted pictures of the same panels laid on the carved model, by the same eyes. Colours near the hollows are already in the painting. Gives the path."""
    at = Path(at); told = json.loads((at / 'sculpt' / 'views.json').read_text(encoding='utf-8')); what = what or told.get('carved') or told['file']; file = File(what); got = read(at, file, .01, 'paint', only, say); out = Path(out or what); size = size or _size(told)
    for parts in _grouped(file, size, say, got):
        parts = _told(parts, got, 'pic', 6)
        if not parts: continue
        file.own(parts); c = Cloth(parts, size); tone, seen = _tones(c, got); tone = over.beside(c.p, c.part[c.at].astype(int), tone.astype(F), step(.03, .2, seen)); im = over.bled(np.where(c.on[..., None], c.spread(tone), .5).astype(F), c.on); a = file.picture('colour', _png(im, 'JPEG', quality=90, subsampling=0), 'image/jpeg'); [file.material(p, colour=a) for p in parts]; say(f'  painted: {(seen > .2).mean() * 100:.0f} % of it, the rest takes the tone of what lies beside it')
    file.save(out); say(f'  {out}: {out.stat().st_size // 1024} KB'); return out


# ---------------------------------------------------------------- matter that is repeated: a wall, planks, a roof

def surface(sculpt, out, paint=None, tall=2., deep=.02, size=1024, shade=.35, say=print):
    """
    Repeatable matter: one flat square of it as grey sculpted clay, lit from the upper left, and the same square painted. Writes out_normal.png, out_worn.png (openness, roughness, metal), out_height.png and out_colour.png, whose borders join.
    tall: metres that the square is high; deep: metres from its deepest to its highest place.
    """
    begun = time.time(); open_ = lambda f: np.asarray(over.shaped(Image.open(f).convert('RGB'), 1, 1).resize((size + size // 8,) * 2, Image.LANCZOS), F) / 255; clay = open_(sculpt).mean(-1); pics = [clay[..., None]]
    if paint:                                                    # the painter moves things a little: brought back by what both have in common
        p = open_(paint); g = [np.hypot(*np.gradient(soft(x, 1))) for x in (clay, p.mean(-1))]; w = np.hanning(len(clay))[:, None] * np.hanning(len(clay)); a, b = (np.fft.rfft2((x - x.mean()) * w) for x in g); k = a * np.conj(b); z = np.fft.irfft2(k / np.maximum(np.abs(k), 1e-9), g[0].shape); y, x = np.unravel_index(z.argmax(), z.shape); y, x = ((v + len(clay) // 2) % len(clay) - len(clay) // 2 for v in (y, x))
        if max(abs(y), abs(x)) < .03 * size: p = np.roll(p, (y, x), (0, 1))
        pics.append(p); say(f'  the painting lay {x}, {y} dots aside')
    both = np.concatenate(pics, -1); both = _joined(np.swapaxes(_joined(both, size), 0, 1), size).swapaxes(0, 1); grey = both[..., 0]; wide = lambda a, r: np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (np.pi * r) ** 2 * (ky ** 2 + kx ** 2)), a.shape); ky, kx = np.fft.fftfreq(size)[:, None], np.fft.rfftfreq(size)[None]
    light = wide(grey, size / 7); t = grey / np.maximum(light, .05) - 1; s = unit(np.array([-.40, .55, .75])); dot = tall / size                                  # tone = (light towards) n: for small steps  -sx gx - sy gy, and darker where it is deep
    gx, gy = 2j * np.pi * kx, -2j * np.pi * ky; cups = [(size * r, lo) for r, lo in ((.006, .15), (.02, .5))]; A = (-(s[0] * gx + s[1] * gy) / s[2] * .75 / dot).astype(complex)
    for r, lo in cups: A = A + shade * .35 / (lo * deep) * (1 - np.exp(-2 * (np.pi * r) ** 2 * (ky ** 2 + kx ** 2)))
    f2 = (2 * np.pi) ** 2 * (ky ** 2 + kx ** 2); h = np.fft.irfft2(np.conj(A) * np.fft.rfft2(t) / (np.abs(A) ** 2 + .02 * f2 / dot ** 2 + .02 * f2 ** 2 / dot ** 2 + 3e-4 / deep ** 2), t.shape); h -= wide(h, size / 5); lo, hi = np.quantile(h, [.005, .995]); k = min(1., deep / max(hi - lo, 1e-9)); r = max((hi - lo) * k * .6, 1e-9); h = r * np.tanh((h - (lo + hi) / 2) * k / r)
    lean = lambda a, ax: (np.roll(a, -1, ax) - np.roll(a, 1, ax)) / (2 * dot); n = unit(np.stack([-lean(h, 1), lean(h, 0), np.ones_like(h)], -1)); hollow = sum(np.clip((wide(h, size * r) - h) / (q * deep), 0, 1) * .5 for r, q in ((.006, .12), (.02, .35))); out = str(out); made = {}
    for name, a in (('normal', n * .5 + .5), ('worn', np.stack([1 - .55 * hollow, np.full_like(h, .85), 0 * h], -1)), ('height', np.repeat(((h - h.min()) / max(np.ptp(h), 1e-9))[..., None], 3, -1)), *((('colour', both[..., 1:]),) if paint else ())): made[name] = f'{out}_{name}.png'; Path(made[name]).parent.mkdir(parents=True, exist_ok=True); Path(made[name]).write_bytes(_png(a))
    say(f'  {out}_*.png: {size} dots for {tall:g} m, {np.ptp(h) * 1000:.0f} mm from deepest to highest, {time.time() - begun:.0f} s'); return made


def _joined(a, size):
    """Its right border laid on its left one, along the line where the two differ least."""
    lap = a.shape[1] - size; l, r = a[:, :lap], a[:, size:size + lap]; cost = soft(((l - r) ** 2).sum(-1), 1); best = cost.copy()
    for y in range(1, len(best)): up = np.pad(best[y - 1], 1, constant_values=np.inf); best[y] += np.minimum(np.minimum(up[:-2], up[1:-1]), up[2:])
    x = int(best[-1, 3:-3].argmin()) + 3; cut = np.zeros(len(best), int)
    for y in range(len(best) - 1, -1, -1):
        cut[y] = x
        if y: lo, hi = max(3, x - 1), min(lap - 3, x + 2); x = lo + int(best[y - 1, lo:hi].argmin())
    k = np.clip((np.arange(lap)[None] - cut[:, None]) / 3 + .5, 0, 1)[..., None]; out = a[:, :size].copy(); out[:, :lap] = r * (1 - k) + l * k; return out.astype(F)
