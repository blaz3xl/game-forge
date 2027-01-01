"""
A game that exists already: what its code says of how it is lit and drawn, what it asks of its models by name, what seems poor, cheapest first; and whether a new model can take the place of an old one without the code noticing.
Everything said here is a reason to LOOK, not a verdict: each line carries where it was seen.
"""
import re
from pathlib import Path

LOADED = re.compile(r'[\'"`]([^\'"`\s]+\.(?:glb|gltf|vrm|fbx))[\'"`]', re.I)
CLIPS = re.compile(r'(?:findByName\([^,()]*(?:\([^()]*\))?[^,()]*,\s*|clipAction\(\s*|(?:clips?|actions?|animations?|anims?)\s*(?:\[|\.get\()\s*|(?:clip|action|anim)Name\s*[:=]\s*|(?:\bplay|\bcrossFadeTo|\bfadeTo|\bfadeToAction|\bsetAnimation|CrossFade|SetTrigger)\(\s*|\.name\s*===?\s*)[\'"`]([\w .|:-]+)[\'"`]', re.I)
NODES = re.compile(r'(?:getObjectByName|getNodeByName|getTransformNodeByName|getMeshByName|findByName|transform\.Find|get_node|find_child|GetSocketByName)\(\s*[\'"`]([\w .|:/$-]+)[\'"`]')
SIGNS = {                                                        # what is looked for in the code that draws: {name: pattern}
    'two steps of shade': r'MeshToonMaterial|gradientMap|CellMaterial|toon|cel[_ -]?shad|diffuse_toon', 'plain shaded materials': r'MeshStandardMaterial|MeshPhysicalMaterial|MeshPhongMaterial|MeshLambertMaterial|StandardMaterial', 'outline': r'outline|inverted.?hull|BackSide|onBeforeCompile.*line|renderOutline|cull_front',
    'sun': r'DirectionalLight|SpotLight|DirectionalLight3D|createDirectional', 'fill': r'AmbientLight|HemisphereLight|HemisphericLight|WorldEnvironment', 'shadows': r'shadowMap\.enabled\s*=\s*true|castShadow\s*=\s*true|\bshadows\b|ShadowGenerator|shadow_enabled\s*=\s*true', 'fog': r'\bFog(?:Exp2)?\(|fogMode|fog_enabled\s*=\s*true|scene\.fog',
    'sky': r'scene\.background|Sky\(|CubeTexture|skybox|setClearColor|ProceduralSky', 'tone of the whole': r'toneMapping|EffectComposer|ColorGrading|LUTPass|tonemap', 'ground': r'PlaneGeometry|CircleGeometry|CreateGround|PlaneMesh|GridHelper', 'pictures on things': r'TextureLoader|\bmap\s*:|\.map\s*=|alphaMap|vertexColors',
    'boxes as things': r'(?:BoxGeometry|CapsuleGeometry|CylinderGeometry|SphereGeometry|ConeGeometry|CreateBox|CreateCapsule|BoxMesh|CapsuleMesh)\('}


def read(root, files, text, code):
    """{'signs': {name: [where]}, 'asks': {'files', 'clips', 'nodes': {name: where}}} out of the game's own code."""
    signs, asks = {}, {'files': {}, 'clips': {}, 'nodes': {}}
    for f in files:
        if f.suffix.lower() not in code or f.suffix.lower() in ('.css', '.scss') or re.search(r'\.min\.|three\.(module|core)|/(vendor|lib|libs)/', f.as_posix()): continue
        t = text(f); rel = f.relative_to(root).as_posix(); at = lambda m: f'{rel}:{t[:m.start()].count(chr(10)) + 1}'
        for k, pat in SIGNS.items():
            for m in list(re.finditer(pat, t, 0 if k in ('fog', 'sky') else re.I))[:20]: signs.setdefault(k, []).append(at(m))
        for k, pat in (('files', LOADED), ('clips', CLIPS), ('nodes', NODES)):
            for m in pat.finditer(t): asks[k].setdefault(m[1], at(m))
    return {'signs': signs, 'asks': asks}


def hints(found, family, limit):
    """What seems to spoil the whole, as [(what, where, what it would take)], what is cheap and seen everywhere first. Only for games in three dimensions whose code could be read."""
    signs, models = found['drawn']['signs'], found['models']; out = []; eng = found.get('engine') or {}; at = lambda k: ', '.join(signs.get(k, [])[:2]); web = eng.get('name') in ('three.js', 'Babylon.js', 'PlayCanvas')
    say = lambda what, where, takes: out.append({'what': what, 'where': where, 'takes': takes})
    if web and (signs.get('sun') or signs.get('fill') or signs.get('plain shaded materials')):
        if family == 'cel' and not signs.get('two steps of shade'): say('said to be anime, but every surface is shaded smoothly, as plastic', at('plain shaded materials') or at('sun'), 'light: two steps of shade by the game itself, no new model')
        if family == 'cel' and not signs.get('outline'): say('no dark line round anything', '', 'light: one line for all that exists, no new model')
        if not signs.get('sun'): say('no light with a direction: nothing has a lit side and a shaded one', at('fill'), 'light: one sun and a fill of another colour')
        if not signs.get('shadows'): say('nothing throws a shadow: things float', at('sun'), 'light: shadows of the sun, or a soft dark spot under each one')
        if not signs.get('fog') and not signs.get('sky'): say('no sky and no air: the world ends at a cut', '', 'light: a sky of two colours and its fog')
    if web and signs.get('ground') and not signs.get('pictures on things'): say('the ground is one bare colour', at('ground'), 'ground: two or three tones, edges of paths, tufts worked out by the card')
    if web and len(signs.get('boxes as things', [])) > 2 and len(models) < 6: say('things made of plain boxes, balls and tubes', at('boxes as things'), 'models, a few that repeat: kit of the place')
    for m in models:
        if m.get('faces') is None: continue
        who = m.get('bones', 0) > 5
        if who and m['faces'] < 900 and family not in ('lowpoly', 'pixel'): say(f"{m['file']}: {m['faces']} faces for somebody with bones", m['file'], 'a new body round the same bones')
        if who and not m.get('clips'): say(f"{m['file']}: bones, and no movement inside", m['file'], 'see where its clips come from')
        if limit and m['faces'] > 4 * limit: say(f"{m['file']}: {m['faces']} faces, far more than a game on this device can have many of", m['file'], 'the same outline in fewer')
    tall = [m for m in models if m.get('bones', 0) > 5 and m.get('tall')]
    if len(tall) > 1 and max(m['tall'] for m in tall) > 20 * min(m['tall'] for m in tall): say('people and creatures are not written in one scale', ', '.join(f"{m['file']} {m['tall']}" for m in tall[:4]), 'see how the code corrects it before replacing any')
    return out


def _of(path):
    from . import look
    from .glb import Glb
    g = Glb(path); doc = g.doc; own = {j for s in doc.get('skins', ()) for j in s['joints']}; nodes = doc.get('nodes', []); ss = look.load(path); ps = [p for s in ss if not s.hull for p in s.p] or [(0, 0, 0)]; box = [(min(p[i] for p in ps), max(p[i] for p in ps)) for i in range(3)]
    long_ = lambda a: max((doc['accessors'][s['input']].get('max', [0])[0] for s in a['samplers']), default=0)
    return {'bones': [nodes[j].get('name', '') for j in sorted(own)], 'names': {n.get('name', '') for n in nodes}, 'clips': {a.get('name', '?'): long_(a) for a in doc.get('animations', ())}, 'box': box, 'faces': sum(len(s.t) for s in ss), 'pieces': len(ss), 'kb': round(Path(path).stat().st_size / 1024)}


def compare(old, new, root=None, scan=None):
    """Can `new` take the place of `old`? (lines, yes). With the folder of the game, only what its code asks for by name must be there; without it, everything that the old one had."""
    a, b = _of(old), _of(new); said, bad = [], []; asks = (scan or {}).get('asks') if scan else None
    size = lambda x: [hi - lo for lo, hi in x['box']]; A, B = size(a), size(b); tall = max(A[1], 1e-6)
    said.append(f'  height     {A[1]:.2f} -> {B[1]:.2f}'); said.append(f"  lowest     {a['box'][1][0]:+.2f} -> {b['box'][1][0]:+.2f}"); said.append(f"  faces      {a['faces']} -> {b['faces']}"); said.append(f"  pieces     {a['pieces']} -> {b['pieces']} (each is drawn apart: forge.py join)"); said.append(f"  kilobytes  {a['kb']} -> {b['kb']}")
    if abs(B[1] / tall - 1) > .12: bad.append(f'its height changes by {100 * (B[1] / tall - 1):+.0f} %: collisions, camera and doors were made for the other')
    if abs(a['box'][1][0] - b['box'][1][0]) > .04 * tall: bad.append('its feet are not at the same height: it will sink or float')
    for i, n in ((0, 'sideways'), (2, 'forwards')):
        d = sum(b['box'][i]) / 2 - sum(a['box'][i]) / 2
        if abs(d) > .12 * tall: bad.append(f'its middle moved {d:+.2f} {n}: it will not turn nor strike where the other did')
    asked = lambda kind, had: [n for n in had if asks is None or n in asks[kind]]
    lost = [n for n in asked('clips', a['clips']) if n not in b['clips']]; more = [n for n in a['clips'] if n not in b['clips'] and n not in lost]
    if lost: bad.append('clips that are ' + ('asked for' if asks else 'in the old one') + ' and not here: ' + ', '.join(lost[:12]))
    if more: said.append('  clips that only the old one has, and no code seen asks for: ' + ', '.join(more[:12]))
    far = [f'{n} {a["clips"][n]:.2f} -> {b["clips"][n]:.2f} s' for n in a['clips'] if n in b['clips'] and abs(a['clips'][n] - b['clips'][n]) > .08]
    if far: bad.append('clips that last another time, blows and steps are counted by it: ' + ', '.join(far[:8]))
    gone = [n for n in a['bones'] if n not in b['names']]
    if gone: bad.append(f'{len(gone)} bones have another name or are missing: ' + ', '.join(gone[:10]))
    held = [n for n in asked('nodes', sorted(a['names'] - set(a['bones']))) if n and n not in b['names']] if asks else []
    if held: bad.append('names that the code asks for and are not here: ' + ', '.join(held[:10]))
    return [f'{old} -> {new}', *said, *(f'  NO: {x}' for x in bad), 'it can take its place: same name, the old one put aside, and look at it in the game' if not bad else 'not yet: mend what says NO, or change the code knowingly'], not bad
