"""
Where the bones come from: looks at what the plan needs and at what this computer has, and says in which order to try. The whole offer, with
licences and addresses, is in references/bones.md; the table below is its short form and both are checked together by the tests.
"""
import platform
import shutil
import subprocess

from .painters import wsl

# what it gives | may the clips or the result go inside a game that is sold, and in a file that anybody can download
WAYS = {
    'own': 'the bones and clips that the game already has',
    'starter': 'the two small banks inside this skill (CC0): a person with fingers, and a body with eight legs',
    'mesh2motion': 'Mesh2Motion: 250 clips for people; fox, horse, dragon, bird, spider, snake, shark, great beast (CC0, GLB, no account)',
    'quaternius': 'Quaternius, Universal Animation Library 1 and 2: one person, 45 + 42 free clips (CC0)',
    'kaykit': 'KayKit Character Animations: 161 clips for chunky figures (CC0)',
    'mixamo': 'Mixamo: thousands of clips and an automatic rigger for two-legged bodies (free, Adobe account; not as raw files, so not for games of the browser)',
    'rigify': 'Blender with Rigify: any body, fingers and face, made by hand or by script (free)',
    'accurig': 'AccuRIG 2: automatic, with fingers, only for Windows (free, account)',
    'unirig': 'UniRig: a model that gives bones to any shape, on this computer (MIT, NVIDIA, 8 GB)',
    'skintokens': 'SkinTokens: the same, newer (MIT, NVIDIA, 14 GB)',
    'paid': 'services that charge (Meshy, Tripo, Auto-Rig Pro...): only if the user has them or says yes',
}


def machine():
    """What this computer can do for bones: system, Blender, the card's memory in GB."""
    gb = 0
    if exe := shutil.which('nvidia-smi'):
        try: gb = max((int(x) for x in subprocess.run([exe, '--query-gpu=memory.total', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=10).stdout.split() if x.isdigit()), default=0) / 1024
        except (OSError, subprocess.TimeoutExpired): pass
    return {'system': 'WSL' if wsl() else platform.system(), 'blender': bool(shutil.which('blender')), 'card_gb': round(gb, 1), 'node': bool(shutil.which('node'))}


def choose(things, style, has, own=()):
    """
    The order in which to try, with the reason of each: [(way, why)]. own = models of the game that have bones already, from scan().
    A browser game gives its files to whoever asks for them, so a licence that forbids raw files rules itself out.
    """
    kinds = {t['kind'] for t in things}
    legs = {t.get('body', '') for t in things if t['kind'] == 'creature'}
    web = any(w in (style.get('engine') or '').lower() for w in ('three', 'babylon', 'playcanvas', 'browser', 'web', 'phaser', 'pixi'))
    fam, out = style.get('family', ''), []
    if own: out.append(('own', 'the game has bones already: everything new must fit them, or nothing can be shared'))
    if fam == 'pixel': return out + [('none', 'sprites have no bones: the sheet is cut into frames')]
    if 'person' in kinds or 'creature' in kinds: out.append(('starter', 'enough for the cheap trial without downloading anything'))
    if 'person' in kinds:
        if fam in ('toon', 'lowpoly'): out.append(('kaykit', 'made for short, chunky figures'))
        out += [('mesh2motion', 'the widest free bank whose clips may travel in any file, with fingers'), ('quaternius', 'same freedom; try it where the first lacks a clip')]
        if not web: out.append(('mixamo', 'the largest; the game is compiled, so its clips are not handed out as raw files'))
    if legs & {'four legs', 'wings', 'snake', 'many legs', 'fish'} or 'creature' in kinds and not legs - {''}: out.append(('mesh2motion', 'it has beasts too: fox, horse, dragon, bird, spider, snake, shark'))
    if 'creature' in kinds:
        if has['blender']: out.append(('rigify', 'Blender is here: for a body that no bank knows'))
        if has['card_gb'] >= 13.5: out.append(('skintokens', f"the card has {has['card_gb']} GB: bones for any shape, on this computer"))
        elif has['card_gb'] >= 7.5: out.append(('unirig', f"the card has {has['card_gb']} GB: bones for any shape, on this computer"))
    if has['system'] == 'Windows' and 'person' in kinds: out.append(('accurig', 'if a body comes from elsewhere without bones'))
    seen, few = set(), []
    for w, why in out:
        if w not in seen: seen.add(w); few.append((w, why))
    return few


def told(rows, has):
    return [f"this computer: {has['system']}, Blender {'yes' if has['blender'] else 'no'}, graphics memory {has['card_gb'] or 'not seen'}{' GB' if has['card_gb'] else ''}", ''] + [f'{i}. {w}: {WAYS.get(w, w)}\n     {why}' for i, (w, why) in enumerate(rows, 1)] + ['', 'The whole table, with licences and addresses: references/bones.md. A skeleton is never invented.']
