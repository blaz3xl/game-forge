"""
The beginning: looks at the project for everything that is already decided (engine, scale, camera, models, colours, notes), says where it
saw each thing, and leaves only the questions that the project does not answer, each with a proposal. An empty folder gets a short guided
beginning with defaults that hold together.

It reads, and nothing else. It keeps out of secrets, of what was installed and of what is not the game's.
"""
import colorsys
import json
import os
import re
import struct
from pathlib import Path

SKIP = {'node_modules', '.git', 'dist', 'build', 'out', 'target', 'Library', 'Temp', 'Logs', 'obj', 'bin', '.godot', '.import', 'DerivedDataCache', 'Intermediate', 'Saved', 'Binaries', '__pycache__', '.venv', 'venv', '.next', 'coverage', 'vendor', '.claude', '.idea', '.vscode', 'forge'}
SECRET = re.compile(r'(^|[._-])(env|secret|secrets|credential|credentials|token|password|id_rsa)([._-]|$)|\.(pem|key|p12|pfx)$', re.I)
MODELS, PICTURES, SOUNDS = {'.glb', '.gltf', '.fbx', '.obj', '.blend', '.vrm', '.dae', '.usdz'}, {'.png', '.jpg', '.jpeg', '.webp', '.tga', '.psd', '.ktx2', '.svg'}, {'.wav', '.ogg', '.mp3', '.flac'}
CODE = {'.ts', '.tsx', '.js', '.jsx', '.mjs', '.cs', '.gd', '.py', '.rs', '.lua', '.cpp', '.h', '.tscn', '.css', '.scss', '.html', '.glsl', '.vue', '.svelte'}
NOTES = {'.md', '.txt', '.rst'}

# How each engine measures: what the exporter has to know.
ENGINES = {
    'three.js': 'metres, y up, the front looks along +z', 'Babylon.js': 'metres, y up, the front looks along +z (left-handed unless told otherwise)', 'PlayCanvas': 'metres, y up, the front looks along +z',
    'Unity': 'metres, y up, the front looks along +z (left-handed: the importer turns .glb round)', 'Godot': 'metres, y up, the front looks along +z (Godot looks along -z: turn the node, not the file)',
    'Unreal Engine': 'centimetres, z up, the front looks along +x (the importer converts .glb)', 'Bevy': 'metres, y up, the front looks along +z (Bevy looks along -z)', 'Phaser': 'pixels, 2D', 'PixiJS': 'pixels, 2D',
    'GameMaker': 'pixels, 2D', 'LÖVE': 'pixels, 2D', 'Pygame': 'pixels, 2D', 'Defold': 'pixels, 2D or 3D', 'RPG Maker': 'pixels, 2D', 'Roblox': 'studs, y up, the front looks along -z',
}
FLAT = {'Phaser', 'PixiJS', 'GameMaker', 'LÖVE', 'Pygame', 'RPG Maker'}
WORDS = {                                                # words in the notes that speak of a look: what family they point to
    'cel': 'cel|anime|manga|toon shad', 'toon': 'cartoon|toon|cute|cozy|cosy|casual|kawaii|dibujos|acogedor', 'lowpoly': r'low[- ]?poly|faceted|flat[- ]shaded', 'pixel': r'pixel[- ]?art|8[- ]?bit|16[- ]?bit',
    'realistic': 'realis|photoreal|pbr', 'dark fantasy': 'dark fantasy|fantas[ií]a oscura|gothic|g[óo]tic|grim|horror|souls', 'painted': r'hand[- ]?painted|painterly|stylized|stylised|pintado a mano',
}

LIBRARY = re.compile(r'^(?!src/lib/)(.*/)?(libs?|third[_-]?party|jsm)/|\.min\.|(^|/)(three|phaser|pixi|babylon|playcanvas|excalibur|kaboom|matter|cannon|ammo|rapier|howler|gsap|lil-gui|dat\.gui|stats|jquery|love)([.-][\w.-]*)?\.m?js$', re.I)
# Flat drawings, flat figures in a world with depth, or a world one goes round: [(what it says, where it is looked for, pattern)].
PEOPLE = r'(?:character|player|hero|enem|people|person|npc|figure|personaje|jugador|enemig)'
DEPTH = [
    ('2D', {'.tscn'}, r'type="(?:CharacterBody2D|RigidBody2D|Node2D|Sprite2D|AnimatedSprite2D|TileMap\w*|Camera2D)"'), ('2D', {'.gd', '.cs'}, r'\b(?:CharacterBody2D|RigidBody2D|Rigidbody2D|KinematicBody2D|AnimatedSprite2D)\b'), ('2D', {'.unity', '.prefab'}, r'^Rigidbody2D:|^(?:Box|Circle|Capsule)Collider2D:|^Tilemap:'),
    ('2.5D', {'.tscn'}, r'type="(?:Sprite3D|AnimatedSprite3D)"'),
    ('2.5D', CODE, PEOPLE + r'[^\n]{0,80}\b(?:billboard|Sprite3D|new (?:THREE\.)?Sprite\()|\b(?:billboard|Sprite3D|new (?:THREE\.)?Sprite\()[^\n]{0,80}' + PEOPLE),
    ('3D', {'.tscn'}, r'type="(?:CharacterBody3D|Node3D|MeshInstance3D|Camera3D)"'), ('3D', {'.gd', '.cs'}, r'\b(?:CharacterBody3D|RigidBody3D|CharacterController)\b'), ('3D', {'.unity', '.prefab'}, r'^(?:MeshRenderer|SkinnedMeshRenderer|CharacterController|Rigidbody):'),
]
PIXELS = r'pixelArt\s*:\s*true|roundPixels\s*[:=]\s*true|image-rendering\s*:\s*(?:pixelated|crisp-edges)|setDefaultFilter\(\s*[\'"]nearest|SCALE_MODES?\.NEAREST|scaleMode\s*[:=]\s*[\'"]nearest|default_texture_filter\s*=\s*0|filterMode:\s*0|FilterMode\.Point'


def walk(root, most=20000):
    """The project's own files, without what was installed, built or is secret."""
    seen = 0
    for here, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith('.') and not SECRET.search(d))
        for f in sorted(files):
            if f.startswith('.') or SECRET.search(f): continue
            seen += 1
            if seen > most: return
            yield Path(here) / f


def _text(path, most=200_000):
    try:
        with open(path, encoding='utf-8', errors='ignore') as f: return f.read(most)
    except OSError: return ''


def _engine(root, files):
    names = {f.name for f in files}
    if (root / 'ProjectSettings' / 'ProjectVersion.txt').exists():
        v = re.search(r'm_EditorVersion:\s*(\S+)', _text(root / 'ProjectSettings' / 'ProjectVersion.txt'))
        return 'Unity', v[1] if v else '', 'ProjectSettings/ProjectVersion.txt'
    for f in files:
        rel = f.relative_to(root).as_posix()
        if f.name == 'project.godot':
            v = re.search(r'config/features=PackedStringArray\("([\d.]+)', _text(f)); return 'Godot', v[1] if v else '', rel
        if f.suffix == '.uproject':
            v = re.search(r'"EngineAssociation":\s*"([^"]+)"', _text(f)); return 'Unreal Engine', v[1] if v else '', rel
        if f.suffix == '.yyp': return 'GameMaker', '', rel
        if f.name == 'game.project': return 'Defold', '', rel
        if f.suffix in ('.rpgproject', '.rmmzproject'): return 'RPG Maker', '', rel
        if f.suffix in ('.rbxl', '.rbxlx') or f.name == 'default.project.json': return 'Roblox', '', rel
    for f in files:
        if f.name != 'package.json': continue
        try: deps = json.loads(_text(f))
        except ValueError: continue
        if not isinstance(deps, dict): continue
        deps = {**(deps.get('dependencies') or {}), **(deps.get('devDependencies') or {})}
        for key, name in (('three', 'three.js'), ('@babylonjs/core', 'Babylon.js'), ('babylonjs', 'Babylon.js'), ('playcanvas', 'PlayCanvas'), ('phaser', 'Phaser'), ('pixi.js', 'PixiJS')):
            if key in deps: return name, str(deps[key]).lstrip('^~'), f.relative_to(root).as_posix()
    for f in files:
        if f.name == 'Cargo.toml' and re.search(r'^\s*bevy\s*=', _text(f), re.M): return 'Bevy', '', f.relative_to(root).as_posix()
    if 'main.lua' in names and ('conf.lua' in names or any('love.' in _text(f, 20000) for f in files if f.name == 'main.lua')): return 'LÖVE', '', 'main.lua'
    for f in files:
        if f.suffix == '.py' and re.search(r'^\s*(import|from) pygame', _text(f, 20000), re.M): return 'Pygame', '', f.relative_to(root).as_posix()
    for f in files:
        if f.suffix == '.html' and re.search(r'three(\.module)?(\.min)?\.js|from [\'"]three[\'"]', _text(f)): return 'three.js', '', f.relative_to(root).as_posix()
    return '', '', ''


def _camera(root, files):
    """What the code says of how the game is seen."""
    out = []
    looks = [(r'PerspectiveCamera\(\s*([\d.]+)', 'perspective, {} degrees'), (r'OrthographicCamera|orthographic:\s*1|projection = 1|is_orthogonal|size_mode.*ORTHO', 'orthographic'), (r'(?:third[_ -]?person|ThirdPerson|SpringArm)', 'third person'),
             (r'(?:first[_ -]?person|FirstPerson|PointerLockControls)', 'first person'), (r'(?:isometric|isometrico|isométric)', 'isometric'), (r'(?:top[_ -]?down|TopDown)', 'from above'), (r'(?:side[_ -]?scroll|platformer)', 'from the side')]
    for f in files:
        if f.suffix not in CODE | NOTES | {'.unity', '.prefab'}: continue
        t = _text(f)
        for pat, say in looks:
            m = re.search(pat, t, re.I)
            if m: out.append((say.format(*m.groups()), f'{f.relative_to(root).as_posix()}:{t[:m.start()].count(chr(10)) + 1}'))
    seen, few = set(), []
    for say, where in out:
        if say not in seen: seen.add(say); few.append({'says': say, 'where': where})
    return few[:5]


def _depth(root, files, engine, camera):
    """2D, 2.5D or 3D: {'is', 'why', 'where'}. 'is' is empty if nothing says it, or if two places say different things."""
    say = {}
    if engine in FLAT: say['2D'] = (f'{engine} draws flat pictures', '')
    for f in files:
        t = ''
        for what, kinds, pat in DEPTH:
            if what in say or f.suffix not in kinds: continue
            t = t or _text(f); m = re.search(pat, t, re.I | re.M)
            if m: say[what] = (m[0].strip()[:60], f'{f.relative_to(root).as_posix()}:{t[:m.start()].count(chr(10)) + 1}')
    seen = {c['says'].split(',')[0]: c['where'] for c in camera}; solid = engine in ('three.js', 'Babylon.js', 'PlayCanvas', 'Unreal Engine', 'Bevy', 'Roblox') or '3D' in say
    if '2.5D' in say: say.pop('3D', None); solid = False                                # flat figures in a world with depth: both are true, and it is called 2.5D
    if solid and '2D' not in say:
        fixed = next((k for k in ('isometric', 'from the side') if k in seen), 'orthographic' if 'orthographic' in seen and 'perspective' not in seen else ''); free = next((k for k in ('third person', 'first person') if k in seen), '')
        if fixed and not free: say = {'2.5D': (f'a world of models always seen from one side: {fixed}', seen[fixed])}
        elif not fixed and (free or 'perspective' in seen or 'from above' in seen): k = free or ('perspective' if 'perspective' in seen else 'from above'); say = {'3D': (f'a world of models, {k}', seen[k])}
        elif fixed: say = {'2.5D': (fixed, seen[fixed]), '3D': (free, seen[free])}
    told = {}
    for f in files:
        if f.suffix.lower() not in NOTES: continue
        t = _text(f)
        for m in re.finditer(r'(?<![\w.,])(2[.,]5|2|3)[ -]?D\b', t, re.I): told.setdefault(m[1].replace(',', '.') + 'D', f'{f.relative_to(root).as_posix()}:{t[:m.start()].count(chr(10)) + 1}')
    if len(told) == 1:                                                                  # the notes speak of one alone: that counts as much as the code
        k, where = next(iter(told.items()))
        if k == '2.5D' and '2D' not in say: say = {k: ('written in the notes', where)}
        else: say.setdefault(k, ('written in the notes', where))
    if len(say) == 1: k, (why, where) = next(iter(say.items())); return {'is': k, 'why': why, 'where': where}
    return {'is': '', 'why': 'it says two things: ' + '; '.join(f'{k}, {why}' + (f' ({w})' if w else '') for k, (why, w) in say.items()) if say else '', 'where': ''}


def _tiny(files):
    """Are most of its drawings as small as those of pixel art? Read from the heading of each .png."""
    tall = []
    for f in [f for f in files if f.suffix.lower() == '.png'][:60]:
        try:
            with open(f, 'rb') as o: head = o.read(24)
        except OSError: continue
        if head[:8] == b'\x89PNG\r\n\x1a\n' and len(head) == 24: tall.append(max(struct.unpack('>II', head[16:24])))
    return len(tall) >= 4 and sum(x <= 64 for x in tall) > .6 * len(tall)


def _glb(path):
    """What a .glb holds, from its heading alone: pieces, faces, bones, clips and how high it is."""
    try:
        with open(path, 'rb') as f:
            head = f.read(20)
            if head[:4] != b'glTF': return None
            doc = json.loads(f.read(struct.unpack_from('<I', head, 12)[0]))
    except (OSError, ValueError, struct.error): return None
    acc = doc.get('accessors', [])
    prims = [p for m in doc.get('meshes', []) for p in m.get('primitives', [])]
    faces = sum(acc[p['indices'] if 'indices' in p else p['attributes']['POSITION']]['count'] // 3 for p in prims if p.get('mode', 4) == 4)
    ys = [(a['min'][1], a['max'][1]) for p in prims for a in [acc[p['attributes']['POSITION']]] if 'min' in a and 'max' in a]
    return {'faces': faces, 'bones': max((len(s['joints']) for s in doc.get('skins', [])), default=0), 'clips': [a.get('name', '?') for a in doc.get('animations', [])][:40], 'tall': round(max(y for _, y in ys) - min(y for y, _ in ys), 2) if ys else None}


def _tones(root, files):
    """The colours the project names itself (variables of css, constants), or else those of its pictures. With where they were seen."""
    found, where = {}, ''
    for f in files:
        if f.suffix not in ('.css', '.scss', '.html', '.ts', '.js', '.json', '.gd', '.cs'): continue
        for name, hex_ in re.findall(r'(?:--|\$|\b)([A-Za-z][\w-]{2,24})["\']?\s*[:=]\s*["\']?#([0-9a-fA-F]{6})\b', _text(f)):
            if name.lower() not in found and len(found) < 24: found[name.lower().replace('_', '-')] = f'#{hex_.lower()}'; where = where or f.relative_to(root).as_posix()
        said = {n.lower().replace('_', '-'): f'#{h.lower()}' for n, h in re.findall(r'\b([A-Za-z][\w-]{1,24})["\']?\s*[:=]\s*0x([0-9a-fA-F]{6})\b', _text(f)) if n.lower() not in ('color', 'colour', 'emissive', 'background')} if f.suffix in ('.ts', '.js', '.cs') else {}
        if len(said) >= 4: return dict(list(said.items())[:16]), f.relative_to(root).as_posix()                            # a list of the game's own colours: 'skin: 0xffd9b8, hair: 0xe8527a'
    if len(found) >= 4: return dict(list(found.items())[:10]), where
    for f in files:                                                                 # a design document: "night #1b2238", "| sand | `#e5c38a` |"
        if f.suffix.lower() not in NOTES: continue
        said = {}
        for name, hex_ in re.findall(r'([^\W\d][\w-]{2,24})[\s:=(|`*"\']{1,6}#([0-9a-fA-F]{6})\b', _text(f)): said.setdefault(name.lower(), f'#{hex_.lower()}')
        if len(said) >= 4: return dict(list(said.items())[:10]), f.relative_to(root).as_posix()
    try: from PIL import Image
    except ImportError: return found, where
    pics = sorted((f for f in files if f.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp') and 4000 < f.stat().st_size < 12_000_000), key=lambda f: ('screenshot' not in f.stem.lower() and 'concept' not in f.stem.lower(), -f.stat().st_size))[:8]
    count = {}
    for f in pics:
        try: im = Image.open(f).convert('RGBA').resize((48, 48))
        except Exception: continue
        raw = im.tobytes()
        for i in range(0, len(raw), 4):
            if raw[i + 3] > 128: k = tuple(v // 32 * 32 + 16 for v in raw[i:i + 3]); count[k] = count.get(k, 0) + 1
    few = []
    for c, _ in sorted(count.items(), key=lambda x: -x[1]):
        if all(sum(abs(a - b) for a, b in zip(c, d)) > 90 for d in few): few.append(c)
        if len(few) == 7: break
    for c in few: found[_name(c)] = '#%02x%02x%02x' % c
    return found, where or (pics[0].relative_to(root).as_posix() + (f' and {len(pics) - 1} more' if len(pics) > 1 else '') if few else '')


def _name(c):
    h, l, s = colorsys.rgb_to_hls(*(x / 255 for x in c))
    deep = 'dark ' if l < .3 else 'pale ' if l > .72 else ''
    if s < .14: return deep + 'grey'
    return deep + next(n for top, n in ((.04, 'red'), (.11, 'orange'), (.18, 'yellow'), (.42, 'green'), (.52, 'teal'), (.70, 'blue'), (.82, 'violet'), (.95, 'pink'), (1.01, 'red')) if h < top)


def _height(root, files):
    """How tall a person of this game is, if its code or its notes say so: ('1.55', where)."""
    for pat in (r'\b(?:player|person|hero|heroine|character|personaje|jugador|persona)\w*\W{1,4}(?:height|tall|alto|alta|altura|mide|is|es)?\W{0,4}([12]\.\d{1,2})\b', r'\b(?:height|altura|estatura|PERSON|TALL)\s*[:=]\s*(1\.[3-9]\d?|2\.[0-2]\d?)\b', r'\b[A-Z][a-z]+\s*[:,(]\s*(1\.[3-9]\d?)\s*m\b'):
        for f in files:
            if f.suffix.lower() not in CODE | NOTES: continue
            m = re.search(pat, _text(f))
            if m and 1.2 <= float(m[1]) <= 2.3: return float(m[1]), f'{f.relative_to(root).as_posix()}:{_text(f)[:m.start()].count(chr(10)) + 1}'
    return None, ''


def scan(folder='.'):
    """Everything the project says by itself. Each finding carries where it was seen, so that it can be checked and not believed."""
    root = Path(folder).resolve()
    files = list(walk(root)) if root.is_dir() else []
    engine, version, where = _engine(root, files); every, files = files, [f for f in files if f.suffix.lower() not in CODE or not LIBRARY.search(f.relative_to(root).as_posix())]          # an engine copied into the folder is not the game's own code
    found = {'folder': str(root), 'files': len(every), 'empty': not any(f.suffix.lower() in CODE | MODELS | PICTURES or f.name in ('package.json', 'project.godot') for f in every),
             'engine': {'name': engine, 'version': version, 'where': where, 'axes': ENGINES.get(engine, ''), 'flat': engine in FLAT} if engine else None, 'camera': _camera(root, files)}
    found['kind'] = _depth(root, files, engine, found['camera'])
    models = [f for f in files if f.suffix.lower() in MODELS]
    found['models'] = [{'file': f.relative_to(root).as_posix(), 'kb': f.stat().st_size // 1024, **((_glb(f) or {}) if f.suffix.lower() == '.glb' else {})} for f in sorted(models, key=lambda f: -f.stat().st_size)[:25]]
    found['how_many'] = {'models': len(models), 'pictures': sum(f.suffix.lower() in PICTURES for f in files), 'sounds': sum(f.suffix.lower() in SOUNDS for f in files)}
    found['palette'], found['palette_where'] = _tones(root, files); found['person'], found['person_where'] = _height(root, files)
    notes, family = [], {}
    for f in files:
        if f.suffix.lower() not in NOTES: continue
        t = _text(f)
        for name, pat in WORDS.items():
            for m in re.finditer(pat, t, re.I): family.setdefault(name, []).append(f'{f.relative_to(root).as_posix()}:{t[:m.start()].count(chr(10)) + 1}')
        if re.search(r'\b(art|style|look|palette|visual|design|lore|estilo|arte|paleta|dise[ñn]o)\b', f.stem + ' ' + ' '.join(re.findall(r'^#+ .*', t, re.M)), re.I) or f.stem.lower() in ('readme', 'claude', 'agents'): notes.append(f.relative_to(root).as_posix())
    found['notes'] = notes[:15]
    found['look_words'] = {k: v[:3] for k, v in sorted(family.items(), key=lambda x: -len(x[1]))}
    from . import instead
    found['drawn'] = instead.read(root, files, _text, CODE)
    if not family and found['drawn']['signs'].get('two steps of shade'): found['look_words'] = {'cel': found['drawn']['signs']['two steps of shade'][:3]}
    if not found['look_words']:                                                     # nobody wrote it in a note: a word in the code is better than a question
        for f in files:
            m = re.search(r'\b(anime|manga|cel[ -]?shad\w*)\b', _text(f), re.I) if f.suffix.lower() in CODE else None
            if m: found['look_words'] = {'cel': [f'{f.relative_to(root).as_posix()}:{_text(f)[:m.start()].count(chr(10)) + 1}']}; break
    if not found['look_words'] and found['kind']['is'] == '2D':                     # a flat engine says 2D and nothing of the look: pixels only if the game says so
        for f in files:
            m = re.search(PIXELS, _text(f)) if f.suffix.lower() in CODE | {'.godot', '.meta'} else None
            if m: found['look_words'] = {'pixel': [f'{f.relative_to(root).as_posix()}:{_text(f)[:m.start()].count(chr(10)) + 1}']}; break
        else:
            if _tiny(files): found['look_words'] = {'pixel': ['most of its pictures are 64 dots or less']}
    found['hints'] = instead.hints(found, family_of(found), budget((found['engine'] or {}).get('name', ''))['person']) if not found['empty'] else []
    found['forge'] = (root / 'forge' / 'style.json').exists()
    return found


# --- what is left to ask ------------------------------------------------------------------------------------------------------------
# A look for each family: a beginning that holds together, to be changed by what the user says.
FAMILIES = {
    'toon': {'look': 'chunky storybook adventure: big simple shapes, rounded edges, warm and a little worn, readable from afar', 'line': 'no outlines; shapes are told apart by colour and soft shade', 'light': 'soft late-afternoon light, tinted shadows, never grey',
             'proportions': 'four and a half heads high, large hands and boots, small face with few features', 'materials': 'matt painted surfaces, wool, wood and worn metal, a few big details instead of many small ones',
             'palette': {'sea': '#2f6f78', 'sail': '#efe3c8', 'rust': '#b8512f', 'sun': '#f0b43c', 'pine': '#37513a', 'ink': '#24272e'}, 'never': ['plastic shine', 'thin parts that vanish from afar', 'everything the same size']},
    'cel': {'look': 'anime adventure with clean shapes: flat colours, two tones of shadow, confident outline', 'line': 'dark warm outline, thicker outside, thinner on the face', 'light': 'one clear key light, hard edge between light and shadow', 'proportions': 'six and a half heads high, long legs, small nose, hair in thick pointed locks',
            'materials': 'flat colour with one crisp highlight on metal and hair', 'palette': {'indigo': '#3a3f78', 'skin': '#f0c8a8', 'coral': '#e8674f', 'mint': '#8fd0b4', 'cream': '#f6ecd6', 'ink': '#232036'}, 'never': ['soft grey shadows', 'needle chins', 'hair like a helmet']},
    'lowpoly': {'look': 'faceted low-poly world with a clear colour plan: few faces, each one meant', 'line': 'no outlines; the facets draw the form', 'light': 'strong sun, clean shade, a little haze in the distance', 'proportions': 'five heads high, simple hands like mittens, strong outlines', 'materials': 'one flat tone per facet, no textures',
                'palette': {'meadow': '#7c9f4f', 'clay': '#c4714b', 'stone': '#8d8f94', 'snow': '#eef1ee', 'lake': '#3d7ea6', 'bark': '#54402f'}, 'never': ['smooth shading mixed with facets', 'noise textures', 'more than three tones on one thing']},
    'painted': {'look': 'hand-painted heroic fantasy: brush strokes seen, chunky forms, light painted in', 'line': 'no outline; edges picked out with lighter paint', 'light': 'warm key and cool fill painted into the surface', 'proportions': 'six heads high, broad shoulders, large weapons and hands', 'materials': 'thick leather, hammered metal, heavy cloth, all with visible brush work',
                'palette': {'bronze': '#9a6b3c', 'crimson': '#8d2f2b', 'forest': '#3f5a3a', 'parchment': '#dcc9a0', 'steel': '#70797f', 'night': '#262a3a'}, 'never': ['plastic shine', 'noise instead of brush strokes', 'light painted from two sides']},
    'dark fantasy': {'look': 'grounded dark fantasy for adults: worn iron, wet leather, raw wool, old stone; heavy, believable, never cute', 'line': 'no outlines; dark joints and worn, slightly lit edges', 'light': 'cold overcast light from above, deep soft shadow in folds, one warm accent at most', 'proportions': 'natural adults, seven and a half heads high',
                     'materials': 'matt and rough: cracked leather, visible weave, dented iron, dirt from the ground up', 'palette': {'iron': '#5b5f63', 'leather': '#4a3426', 'wool': '#6a5f50', 'linen': '#a39a86', 'ember': '#d9622b', 'night': '#1b1a20'}, 'never': ['plastic shine', 'neat rings and evenly spaced rays', 'clean toy-like surfaces', 'gold on everything']},
    'realistic': {'look': 'believable present-day realism: real materials, real wear, nothing heroic about the light', 'line': 'no outlines', 'light': 'natural light of one hour of the day, physically plausible', 'proportions': 'real people of several builds and ages', 'materials': 'photographic matter with the right roughness, dust and use', 'palette': {'concrete': '#8b8a84', 'denim': '#41536b', 'rust': '#8a4b2c', 'skin': '#c79a7d', 'grass': '#5e6b3c', 'asphalt': '#2e3033'},
                  'never': ['waxy skin', 'eyes without a wet edge', 'clothes without thickness']},
    'pixel': {'look': 'pixel art on one fixed grid: limited palette, outlines chosen pixel by pixel, no mixed resolutions', 'line': 'dark selective outline one pixel wide', 'light': 'from above and left, two tones of shadow', 'proportions': 'three heads high, large head, clear hands', 'materials': 'matter told by clusters, not by noise', 'palette': {'outline': '#1f1a2b', 'skin': '#e3a77f', 'cloth': '#3f6c8c', 'leaf': '#5f8f4a', 'gold': '#e0b040', 'bone': '#efe6cf'},
              'never': ['pixels of two sizes on one screen', 'automatic gradients', 'blurred edges']},
}
ASK = {
    'en': {
        'kind': ('What kind of game is it, and how is it seen?', 'adventure in the third person, seen from above at an angle'), 'look': ('What should it look like? From realistic to cartoon.', None), 'mood': ('Which colours and which mood?', None),
        'references': ('Is there a game, film or artist whose look you have in mind? And anything you hate?', 'none; I propose and you correct'), 'engine': ('Which engine, and on what will it be played?', 'three.js in the browser, computer and phone'),
        'weight': ('How heavy may a model be?', None), 'weight2': ('How large is a figure on the screen, and how large may its sheet of frames be?', '{} dots high; sheets of up to {} x {}'),
        'depth': ('Is it 2D, 2.5D or 3D? That is: flat drawings; drawings or models always seen from one fixed side; or a world that one goes round. And what kind of game is it?', '3D: adventure in the third person, seen from above at an angle'),
        'kind2': ('What kind of game is it, and from where is it seen: from the side, from above, at an angle?', 'adventure, seen from the side'),
    },
    'es': {
        'kind': ('¿Qué tipo de juego es y cómo se ve?', 'aventura en tercera persona, vista desde arriba en ángulo'), 'look': ('¿Qué aspecto tiene que tener? De realista a dibujo animado.', None), 'mood': ('¿Qué colores y qué ambiente?', None),
        'references': ('¿Algún juego, película o artista con el aspecto que tienes en la cabeza? ¿Y algo que no soportes?', 'ninguno; yo propongo y tú corriges'), 'engine': ('¿Qué motor, y dónde se va a jugar?', 'three.js en el navegador, ordenador y móvil'),
        'weight': ('¿Cuánto puede pesar un modelo?', None), 'weight2': ('¿Qué tamaño tiene una figura en la pantalla, y cuánto puede ocupar su hoja de fotogramas?', '{} puntos de alto; hojas de hasta {} x {}'),
        'depth': ('¿Es 2D, 2.5D o 3D? Es decir: dibujos planos; dibujos o modelos vistos siempre desde un lado fijo; o un mundo que se recorre y se rodea. ¿Y qué tipo de juego es?', '3D: aventura en tercera persona, vista desde arriba en ángulo'),
        'kind2': ('¿Qué tipo de juego es, y desde dónde se ve: de lado, desde arriba, en ángulo?', 'aventura, vista de lado'),
    },
}


def family_of(found):
    """What the project's own words point to, if they point anywhere."""
    words = found.get('look_words') or {}
    if words: return next(iter(words))
    return ''


def budget(engine, phone=True):
    """Faces and pictures that a game of this kind can afford: a beginning, to be measured in the real game. person: whoever is seen near, with the dark line, which is a third of it; the others: references/economy.md."""
    web = engine in ('', 'three.js', 'Babylon.js', 'PlayCanvas', 'Roblox')
    if web and phone: return {'person': 24000, 'creature': 10000, 'weapon': 1500, 'bones_per_corner': 4, 'picture': 1024, 'kilobytes': 1500}
    if web: return {'person': 28000, 'creature': 15000, 'weapon': 2500, 'bones_per_corner': 4, 'picture': 2048, 'kilobytes': 4000}
    return {'person': 30000, 'creature': 25000, 'weapon': 5000, 'bones_per_corner': 4, 'picture': 2048, 'kilobytes': 12000}


def flat_budget(family=''):
    """The same for a game of flat drawings: dots that a figure is high, and the side of the picture that holds its frames."""
    return {'figure': 32, 'sheet': 512, 'kilobytes': 200} if family == 'pixel' else {'figure': 150, 'sheet': 2048, 'kilobytes': 1500}


def questions(found, lang='en'):
    """Only what the project did not answer: [{id, ask, proposal}]. A plain "yes" to all of them has to be a complete answer."""
    say, out = ASK.get(lang, ASK['en']), []
    fam = family_of(found)
    look = FAMILIES[fam or 'toon']; deep = found['kind']['is']; way = {}
    if not deep: way['kind'] = 'depth'
    elif deep == '2D': way['kind'], way['weight'] = 'kind2', 'weight2'
    if not deep or not found['camera']: out.append(('kind', say[way.get('kind', 'kind')][1]))
    if not fam: out.append(('look', f'toon: {look["look"]}'))
    if len(found['palette']) < 4: out.append(('mood', ', '.join(f'{k} {v}' for k, v in look['palette'].items())))
    if not found['notes'] or not fam: out.append(('references', say['references'][1]))
    if not found['engine']: out.append(('engine', say['engine'][1]))
    if deep == '2D': b = flat_budget(fam); out.append(('weight', say['weight2'][1].format(b['figure'], b['sheet'], b['sheet'])))
    elif not any(m.get('faces') for m in found['models']):
        b = budget((found['engine'] or {}).get('name', ''))
        out.append(('weight', {'en': f'up to {b["person"]} faces and {b["kilobytes"]} KB for a person', 'es': f'hasta {b["person"]} caras y {b["kilobytes"]} KB por personaje'}.get(lang, f'{b["person"]} faces, {b["kilobytes"]} KB')))
    return [{'id': k, 'ask': say[way.get(k, k)][0], 'proposal': p} for k, p in out]


def draft(found, family='', lang='en', game=''):
    """A whole style.json out of what was found and, for the rest, of the family. What was only proposed is listed in 'assumed'."""
    fam = family or family_of(found)
    assumed = [] if fam else ['family']
    fam = fam or 'toon'
    if fam not in FAMILIES: raise SystemExit(f'no family {fam!r}; there are: ' + ', '.join(FAMILIES))
    look, eng, deep = FAMILIES[fam], found['engine'] or {}, found['kind']['is']
    if not deep: assumed.append('kind')
    tones = found['palette'] if len(found['palette']) >= 4 else look['palette']
    if tones is look['palette']: assumed.append('palette')
    if not found['camera']: assumed.append('camera')
    if not eng: assumed.append('engine')
    seen = [m for m in found['models'] if m.get('bones') and m.get('tall')]
    person = found.get('person') or next((m['tall'] for m in seen if 1.2 <= m['tall'] <= 2.4), None)
    if not person: assumed.append('person'); person = 1.8
    limit = budget(eng.get('name', ''))
    if deep == '2D': limit = flat_budget(fam); assumed.append('budget')
    elif seen: limit['person'] = max(3000, round(max(m['faces'] for m in seen if m['faces']) / 1000) * 1000)
    else: assumed.append('budget')
    return {
        'game': game or Path(found['folder']).name, 'language': lang, 'kind': deep or '3D', 'genre': 'adventure', 'family': fam, **{k: look[k] for k in ('look', 'line', 'light', 'proportions', 'materials')},
        'palette': tones, 'accent': '', 'never': list(look['never']), 'ground': 'light grey (#c8c8c8)', 'camera': '; '.join(c['says'] for c in found['camera'][:2]) or ('from the side' if deep == '2D' else 'from above at 40 degrees') + f", a person about {limit.get('figure', 150)} pixels high", 'person_pixels': limit.get('figure', 150), 'person': person,
        'engine': f"{eng.get('name', 'three.js')} {eng.get('version', '')}".strip() if eng else 'three.js, in the browser, computer and phone', 'axes': eng.get('axes') or ENGINES['three.js'], 'budget': limit,
        'rules': {'warning': .45, 'free_only': True, 'helpers': 0}, 'sound': {'world': '', 'hits': '', 'magic': '', 'music': ''},
        'sources': [x for x in [eng.get('where'), found.get('palette_where'), found.get('person_where'), *(c['where'] for c in found['camera'][:2]), *found['notes'][:4]] if x], 'assumed': [*assumed, 'genre'],
    }


def tell(found, lang='en'):
    """The findings as lines to read."""
    e, out = found['engine'], [f"{found['folder']}: {found['files']} files" + (' - there is no game here yet' if found['empty'] else '')]
    out.append('  engine    ' + (f"{e['name']} {e['version']} ({e['where']}); {e['axes']}" if e else 'not found'))
    d = found['kind']; out.append('  kind      ' + (f"{d['is']}: {d['why']}" + (f" ({d['where']})" if d['where'] else '') if d['is'] else (d['why'] or 'nothing says whether it is 2D, 2.5D or 3D') + ': ask it'))
    if d['is'] == '2D': out.append('            the same road, and only its last step differs: the finished model is drawn as frames (sprites, then draw) and the background painted in layers (references/flat2d.md). Do not go on as if it were 3D')
    out.append('  camera    ' + ('; '.join(f"{c['says']} ({c['where']})" for c in found['camera']) or 'not found'))
    out.append('  look      ' + ('; '.join(f'{k} ({", ".join(v)})' for k, v in found['look_words'].items()) or 'nothing written about it'))
    out.append('  palette   ' + (', '.join(f'{k} {v}' for k, v in found['palette'].items()) + f" ({found['palette_where']})" if found['palette'] else 'not found'))
    if found.get('person'): out.append(f"  a person  {found['person']} m ({found['person_where']})")
    n = found['how_many']
    out.append(f"  there are {n['models']} models, {n['pictures']} pictures, {n['sounds']} sounds")
    for m in found['models'][:8]: out.append(f"            {m['file']} {m['kb']} KB" + (f", {m['faces']} faces, {m['bones']} bones, {len(m['clips'])} clips, {m['tall']} high" if m.get('faces') is not None else ''))
    out.append('  notes     ' + (', '.join(found['notes']) or 'none') + (' - read them: what was refused before matters most' if found['notes'] else ''))
    asks = found['drawn']['asks']
    for k, say in (('files', 'models the code loads'), ('clips', 'movements it asks for by name'), ('nodes', 'pieces or bones it asks for by name')):
        if asks[k]: out.append(f'  {say}: ' + ', '.join(f'{n} ({w})' for n, w in list(asks[k].items())[:14]) + (f' and {len(asks[k]) - 14} more' if len(asks[k]) > 14 else ''))
    if found['hints']:
        out.append('  there is a game here. To LOOK at with your own eyes before saying it, cheapest first (to improve it: references/improve.md):')
        out += [f"    - {h['what']}" + (f" [{h['where']}]" if h['where'] else '') + f" -> {h['takes']}" for h in found['hints'][:12]]
    ask = questions(found, lang)
    out.append('')
    if found['forge']: out.append('forge/style.json is there already: go on from it (forge.py status)')
    elif ask:
        out.append(f'left to ask ({len(ask)}), all at once, each with its proposal:')
        out += [f"  {i}. {q['ask']}\n     proposal: {q['proposal']}" for i, q in enumerate(ask, 1)]
    else: out.append('nothing left to ask: write the style and show it on the first page')
    return out
