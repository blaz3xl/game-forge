"""Reading and writing .glb files, with named pieces, bones and clips. No program and no library in between."""
import json
import math
import struct
from pathlib import Path

from .shape import expand, rgb

KIND = {5120: 'b', 5121: 'B', 5122: 'h', 5123: 'H', 5125: 'I', 5126: 'f'}
MANY = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def linear(x): return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
def unlinear(x): return x * 12.92 if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055


def emission(part):
    """(colour in linear light, strength) of what shines by itself: its own colour, or glow_tone. With a picture, the picture shines."""
    if not part.glow: return None
    if part.glow_tone: c = rgb(part.glow_tone)
    elif part.image: c = (1., 1., 1.)
    else:
        every = [rgb(t) for t in part.tones] or [(1., 1., 1.)]
        c = tuple(sum(x[i] for x in every) / len(every) for i in range(3))
    k = min(1., part.glow)
    return tuple(round(linear(x) * k, 5) for x in c), round(max(1., part.glow), 3)


def finite(flat, what):
    """Every check begins here: what is no number passes all of them, for NaN <= 0 is as false as NaN > 0."""
    if not math.isfinite(sum(flat)): raise SystemExit(f'{what}: numbers that are no numbers (NaN or endless) in it: somewhere something was divided by nothing. No check can be believed until that is mended')
    return flat


class Glb:
    """An open file: .doc is its JSON, read(i) the values of an accessor, picture(i) the bytes of an image."""
    def __init__(self, path):
        raw = Path(path).read_bytes()
        if raw[:4] != b'glTF': raise SystemExit(f'{path}: not a .glb (a .gltf with loose files has to be packed first)')
        at, self.bin, self.path = 12, b'', path
        while at < len(raw):
            n, kind = struct.unpack_from('<II', raw, at)
            body = raw[at + 8:at + 8 + n]
            if kind == 0x4E4F534A: self.doc = json.loads(body)
            elif kind == 0x004E4942: self.bin = body
            at += 8 + n

    def read(self, i):
        a = self.doc['accessors'][i]
        many, kind = MANY[a['type']], KIND[a['componentType']]
        if 'bufferView' not in a: return [(0.,) * many if many > 1 else 0.] * a['count']
        if 'sparse' in a: raise SystemExit('sparse accessors are not read: export the file without them')
        view = self.doc['bufferViews'][a['bufferView']]
        start, wide = view.get('byteOffset', 0) + a.get('byteOffset', 0), many * struct.calcsize(kind)
        step = view.get('byteStride') or wide
        if step == wide: flat = struct.unpack_from(f'<{many * a["count"]}{kind}', self.bin, start)
        else: flat = [x for k in range(a['count']) for x in struct.unpack_from(f'<{many}{kind}', self.bin, start + k * step)]
        if kind == 'f': finite(flat, self._whose(i))
        if a.get('normalized'):
            top = {'b': 127, 'B': 255, 'h': 32767, 'H': 65535}[kind]
            flat = [max(-1., x / top) for x in flat]
        return list(flat) if many == 1 else [tuple(flat[k:k + many]) for k in range(0, len(flat), many)]

    def _whose(self, i):
        name = next((m.get('name') or 'a piece' for m in self.doc.get('meshes', []) for p in m['primitives'] if i in (*p['attributes'].values(), p.get('indices'))), 'its bones or clips'); return f'{self.path}, {name}'

    def picture(self, i):
        im = self.doc['images'][i]
        if 'bufferView' not in im: return None
        v = self.doc['bufferViews'][im['bufferView']]
        return self.bin[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]


class Writer:
    def __init__(self):
        self.doc = {'asset': {'version': '2.0'}, 'buffers': [{}], 'bufferViews': [], 'accessors': [], 'nodes': [], 'meshes': [], 'materials': [], 'scenes': [{'nodes': []}], 'scene': 0}
        self.bin = bytearray()

    def view(self, data, target=None):
        while len(self.bin) % 4: self.bin.append(0)
        self.doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': len(data), **({'target': target} if target else {})})
        self.bin += data
        return len(self.doc['bufferViews']) - 1

    def put(self, rows, many, kind='f', target=None, span=False, norm=False):
        flat = [x for r in rows for x in r] if many != 'SCALAR' else list(rows)
        code = {v: k for k, v in KIND.items()}[kind]
        if kind == 'f': finite(flat, 'what is to be written')
        a = {'bufferView': self.view(struct.pack(f'<{len(flat)}{kind}', *flat), target), 'componentType': code, 'count': len(rows), 'type': many}
        if norm: a['normalized'] = True
        if span:
            a['min'] = [min(r[i] for r in rows) for i in range(MANY[many])] if many != 'SCALAR' else [min(rows)]
            a['max'] = [max(r[i] for r in rows) for i in range(MANY[many])] if many != 'SCALAR' else [max(rows)]
        self.doc['accessors'].append(a)
        return len(self.doc['accessors']) - 1

    def texture(self, path, images):
        """The number of a picture, written once. A .webp goes as the extension asks that three.js reads."""
        path = Path(path)
        if path not in images:
            kind = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}.get(path.suffix.lower(), 'image/png'); im = len(self.doc.setdefault('images', [])); self.doc['images'].append({'name': path.stem, 'mimeType': kind, 'bufferView': self.view(path.read_bytes())})
            self.doc.setdefault('samplers', [{}]); t = {'source': im, 'sampler': 0}
            if kind == 'image/webp':
                t = {'sampler': 0, 'extensions': {'EXT_texture_webp': {'source': im}}}
                for k in ('extensionsUsed', 'extensionsRequired'): self.doc[k] = sorted({*self.doc.get(k, []), 'EXT_texture_webp'})
            images[path] = len(self.doc.setdefault('textures', [])); self.doc['textures'].append(t)
        return images[path]

    def material(self, part, images):
        more = {k: getattr(part, k) for k in ('normal', 'worn', 'double', 'dye')}          # a normal map, one map of hollows (red), roughness (green) and metal (blue), and cloth seen from both sides
        shine = emission(part)
        key = (part.image, part.unlit, part.rough, part.metal, shine, part.clear, part.hull, part.cut, *more.values())
        if key in images: return images[key]
        m = {'name': Path(part.image).stem if part.image else 'line' if part.hull else 'paint', 'pbrMetallicRoughness': {'metallicFactor': part.metal, 'roughnessFactor': part.rough}}
        if part.image: m['pbrMetallicRoughness']['baseColorTexture'] = {'index': self.texture(part.image, images)}
        if more['normal']: m['normalTexture'] = {'index': self.texture(more['normal'], images)}
        if more['worn']: i = self.texture(more['worn'], images); m['pbrMetallicRoughness'] |= {'metallicRoughnessTexture': {'index': i}, 'metallicFactor': 1, 'roughnessFactor': 1}; m['occlusionTexture'] = {'index': i}
        if more['double']: m['doubleSided'] = True
        if more['dye']: m['pbrMetallicRoughness']['baseColorFactor'] = [*map(float, more['dye']), 1.]
        if part.cut: m |= {'alphaMode': 'MASK', 'alphaCutoff': .5 if part.cut is True else part.cut, 'doubleSided': True}
        if part.clear:
            base = m['pbrMetallicRoughness']; base['baseColorFactor'] = [*base.get('baseColorFactor', [1., 1., 1., 1.])[:3], round(1. - part.clear, 4)]
            m['alphaMode'] = 'BLEND'; m.pop('alphaCutoff', None)
        if shine:
            m['emissiveFactor'] = list(shine[0])
            if part.image: m['emissiveTexture'] = dict(m['pbrMetallicRoughness']['baseColorTexture'])
            if shine[1] > 1:
                m.setdefault('extensions', {})['KHR_materials_emissive_strength'] = {'emissiveStrength': shine[1]}
                self.doc['extensionsUsed'] = sorted({*self.doc.get('extensionsUsed', []), 'KHR_materials_emissive_strength'})
        if part.unlit:
            m.setdefault('extensions', {})['KHR_materials_unlit'] = {}
            self.doc['extensionsUsed'] = sorted({*self.doc.get('extensionsUsed', []), 'KHR_materials_unlit'})
        images[key] = len(self.doc['materials'])
        self.doc['materials'].append(m)
        return images[key]

    def save(self, path):
        while len(self.bin) % 4: self.bin.append(0)
        self.doc['buffers'][0]['byteLength'] = len(self.bin)
        for k in ('materials', 'meshes', 'accessors', 'bufferViews'):
            if not self.doc[k]: del self.doc[k]
        text = json.dumps(self.doc, separators=(',', ':'), ensure_ascii=False).encode()
        text += b' ' * (-len(text) % 4)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(text) + 8 + len(self.bin)) + struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(self.bin), 0x004E4942) + bytes(self.bin))


def _shares(w):
    """What each bone pulls, in whole numbers that together are exactly the whole."""
    whole = sum(w) or 1.; out = [round(x / whole * 65535) for x in w]; out[out.index(max(out))] += 65535 - sum(out)
    return tuple(out)


def write(path, parts, rig=None, clips=None, name=None):
    """
    One node per piece, with the piece's name. With a rig (rig.py) the pieces hang from its bones, which keep their names, and the
    clips asked for (all of them if None) go along.
    """
    w, images, doc = Writer(), {}, None
    doc = w.doc
    top = {'name': name or Path(path).stem, 'children': []}
    skin = None
    if rig:
        skin = rig.write(w, clips)
        doc['scenes'][0]['nodes'] += rig.tops
    doc['nodes'].append(top)
    doc['scenes'][0]['nodes'].append(len(doc['nodes']) - 1)
    faces, every = 0, [expand(part) for part in parts]
    # Smaller numbers where nothing is lost by them, and the same kind in every piece, so that an engine can join them.
    tinted = any(min(c) < 1 for e in every for c in e['c']); within = all(0 <= x <= 1 for e in every for p in e['uv'] or () for x in p); few = bool(rig) and len(rig.names) < 256
    for part, e in zip(parts, every):
        faces += len(e['t'])
        at = {'POSITION': w.put(e['p'], 'VEC3', target=34962, span=True), 'NORMAL': w.put(e['n'], 'VEC3', target=34962)}
        if tinted: at['COLOR_0'] = w.put([(*(round(linear(min(1., x)) * 65535) for x in c), 65535) for c in e['c']], 'VEC4', 'H', 34962, norm=True)
        if e['uv']: at['TEXCOORD_0'] = w.put([tuple(round(x * 65535) for x in p) for p in e['uv']], 'VEC2', 'H', 34962, norm=True) if within else w.put(e['uv'], 'VEC2', target=34962)
        if rig:
            ws = rig.weights(part)
            at['JOINTS_0'] = w.put([tuple(j for j, _ in ws[i]) for i in e['from']], 'VEC4', 'B' if few else 'H', 34962)
            at['WEIGHTS_0'] = w.put([_shares([x for _, x in ws[i]]) for i in e['from']], 'VEC4', 'H', 34962, norm=True)
        small = len(e['p']) < 65536
        idx = w.put([i for t in e['t'] for i in t], 'SCALAR', 'H' if small else 'I', 34963)
        doc['meshes'].append({'name': part.name, 'primitives': [{'attributes': at, 'indices': idx, 'material': w.material(part, images)}]})
        node = {'name': part.name, 'mesh': len(doc['meshes']) - 1, **({'skin': skin} if rig else {})}
        if part.bones: node['extras'] = {'bones': list(part.bones)}
        doc['nodes'].append(node)
        (doc['scenes'][0]['nodes'] if rig else top['children']).append(len(doc['nodes']) - 1)
    if not top['children']: del top['children']
    w.save(path); limit = _budget(path) if rig else 0
    if limit and faces > limit: line = sum(len(e['t']) for p, e in zip(parts, every) if p.hull); print(f'  LOOK {Path(path).name}: {faces} faces' + (f', {line} of them its dark line' if line else '') + f'; this game wrote {limit} for a person. Most: ' + ', '.join(f'{n} {k}' for k, n in sorted(((len(e['t']), p.name) for p, e in zip(parts, every)), reverse=True)[:3]))
    return faces


def _budget(path):
    """How many faces a person may have here, if this file is inside a forge/ that says it."""
    for p in Path(path).resolve().parents:
        if p.name == 'forge' and (p / 'style.json').exists():
            try: return int((json.loads((p / 'style.json').read_text('utf-8')).get('budget') or {}).get('person') or 0)
            except (ValueError, TypeError, AttributeError): return 0
    return 0
