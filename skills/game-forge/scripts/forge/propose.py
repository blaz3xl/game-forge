"""
When somebody corrects the PLUGIN (not the taste of their game), it is mended here and may be offered to its maker as a proposal: words only, cleaned of
whatever belongs to the game or to the person. Nothing is ever sent from here: with their yes, their own browser opens at a new issue already written, and THEY press.
"""
import getpass
import json
import os
import re
from pathlib import Path
from urllib.parse import urlencode

NEW = 'https://github.com/blaz3xl/game-forge/issues/new'
SKILL = Path(__file__).resolve().parents[2]
ENDS = r'png|jpe?g|webp|gif|glb|gltf|fbx|blend|py|js|ts|tsx|jsx|json|jsonl|md|html|css|gd|cs|cpp|h|lua|toml|ya?ml|txt|wav|mp3|ogg|mp4|webm|zip|env|sql|sh'
SAY = {
    'en': {'what': 'What went wrong', 'was': 'What it did', 'should': 'What it should do',
           'ask': 'You corrected the plugin, not your game: these could help its maker. Read each whole. If you send one it is PUBLIC, under your own GitHub name, and you press the button yourself.\nSend which? Each needs its own yes (forge.py propose --send N). Not these: say no. Never ask again: forge.py propose --never.'},
    'es': {'what': 'Qué ha fallado', 'was': 'Lo que hacía', 'should': 'Lo que debería hacer',
           'ask': 'Has corregido el plugin, no tu juego: esto puede servirle a quien lo hace. Léelas enteras. Si envías una será PÚBLICA, con tu nombre de GitHub, y el botón lo pulsas tú.\n¿Cuál enviamos? Cada una necesita su propio sí (forge.py propose --send N). Estas no: di que no. No volver a preguntar: forge.py propose --never.'},
}


def _settings():
    return Path(os.environ.get('GAME_FORGE_CONFIG') or Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'game-forge') / 'propose.json'


def never(on=None):
    """Whether they said never: remembered for every game on this computer."""
    p = _settings()
    if on is not None: p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps({'never': bool(on)}), encoding='utf-8')
    try: return bool(json.loads(p.read_text(encoding='utf-8')).get('never'))
    except (OSError, ValueError): return False


def clean(text, own=()):
    """Words only: no code, address, mail, path, file of theirs, or name (the game, its things, the person). own: those names."""
    t = str(text or '')
    t = re.sub(r'```.*?(```|$)|`[^`]*`', '…', t, flags=re.S)
    t = re.sub(r'[\w.+-]+@[\w-]+(\.[\w-]+)+', '…', t)                                          # mail
    t = re.sub(r'\b[a-z][a-z0-9+.-]*://\S+|\bwww\.\S+', '…', t, flags=re.I)                     # address
    t = re.sub(r'[A-Za-z]:\\\S*|(?<![\w$])(~|\.{1,2})?/[\w.~@-][^\s,;:"\')]*|\b[\w.-]+/[\w./-]*[\w-]\.\w+|\b[\w.-]+\\[\w.\\-]+', '…', t)   # path
    mine = {f.name for f in SKILL.rglob('*') if f.is_file()}                                     # the plugin's own files may be named
    t = re.sub(rf'\b[\w-]+(\.[\w-]+)*\.({ENDS})\b', lambda m: m[0] if m[0] in mine else '…', t, flags=re.I)
    try: own = [*own, getpass.getuser()]
    except (KeyError, OSError): pass
    for name in sorted({str(n).strip() for n in own if n and len(str(n).strip()) > 2}, key=len, reverse=True):
        t = re.sub(rf'(?<!\w){re.escape(name)}(?!\w)', '…', t, flags=re.I)
    return re.sub(r'[ \t]+', ' ', t).strip()


def _own(at):
    """The names of this game, which no proposal may carry."""
    def read(n):
        try: return json.loads((at / n).read_text(encoding='utf-8'))
        except (OSError, ValueError): return {}
    style, plan = read('style.json'), read('plan.json')
    return [style.get('game'), at.resolve().parent.name, *(x for t in plan.get('things', ()) for x in (t.get('id'), t.get('name')))], (style.get('language') or 'en').split('-')[0]


def _drafts(at): return sorted((at / 'proposals').glob('[0-9]*.md'))
def _told(at):
    try: return json.loads((at / 'proposals' / 'told.json').read_text(encoding='utf-8'))
    except (OSError, ValueError): return []


def add(at, what, was='', should=''):
    """Writes forge/proposals/NN.md. Returns its path, or None if they said never."""
    if never(): return None
    own, lang = _own(at); say = SAY.get(lang, SAY['en']); what = clean(what, own)
    if not what.strip('… '): raise SystemExit('say in plain words what went wrong')
    n = 1 + max((int(p.stem) for p in _drafts(at) if p.stem.isdigit()), default=0)
    p = at / 'proposals' / f'{n:02d}.md'; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(''.join(f'## {say[k]}\n\n{v}\n\n' for k, v in (('what', what), ('was', clean(was, own)), ('should', clean(should, own))) if v), encoding='utf-8')
    return p


def offer(at):
    """All that were not offered yet, whole, with the question. Each is offered once."""
    if never(): return []
    told = _told(at); new = [p for p in _drafts(at) if p.name not in told]
    if not new: return []
    say = SAY.get(_own(at)[1], SAY['en'])
    (at / 'proposals' / 'told.json').write_text(json.dumps([*told, *(p.name for p in new)]), encoding='utf-8')
    return [x for p in new for x in (f'--- {int(p.stem)} ---', p.read_text(encoding='utf-8').strip())] + ['', say['ask']]


def address(at, number):
    """The new issue, with its title and text filled in. Cleaned again: the file may have been touched."""
    p = at / 'proposals' / f'{int(number):02d}.md'
    if not p.is_file(): raise SystemExit(f'there is no proposal {number}')
    own, _ = _own(at); lines = p.read_text(encoding='utf-8').splitlines()
    body = '\n'.join(x if x.startswith('## ') else clean(x, own) for x in lines).strip()
    first = next((clean(x, own) for x in lines if x.strip() and not x.startswith('## ')), 'Proposal')
    title = first[:80]
    while len(url := f'{NEW}?{urlencode({"title": title, "body": body})}') > 7500: body = body[:len(body) * 9 // 10]          # longer than that, an address is refused
    return url
