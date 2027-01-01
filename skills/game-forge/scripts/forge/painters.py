"""
Who paints. Says what there is on this computer, in the order in which it is to be tried; keeps what was agreed with the user in
forge/painter.json; and, when nobody here can paint, hands over the orders and takes the pictures back from a folder.

Nothing here signs in, pays, or goes round a limit. What costs money, or uses the user's own browser, needs the user's own words.
How the browser is driven is in browser.py.
"""
import html
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import time
from pathlib import Path

WAYS = ('codex', 'tool', 'browser', 'hand')
MODES = ('debug', 'together')
SERVICES = {'chatgpt': 'https://chatgpt.com/', 'gemini': 'https://gemini.google.com/app'}
TERMS = {                                                 # read on this day, in these places: read them again before quoting them
    'read': '2027-01-01',
    'chatgpt': {'says': 'What you cannot do: «Automatically or programmatically extract data or Output» and «circumvent any rate limits or restrictions or bypass any protective measures»',
                'where': ['https://openai.com/policies/row-terms-of-use/', 'https://openai.com/policies/eu-terms-of-use/']},
    'gemini': {'says': 'Not allowed: «using automated means to access content from any of our services in violation of the machine-readable instructions on our web pages (for example, robots.txt files…)»; robots.txt of gemini.google.com says «Disallow: /app/»',
               'where': ['https://policies.google.com/terms', 'https://gemini.google.com/robots.txt']},
}
PICTURES = ('.png', '.jpg', '.jpeg', '.webp')


def wsl(): return 'microsoft' in platform.uname().release.lower()


def _run(cmd, wait=12):
    exe = shutil.which(cmd[0])
    if not exe: return None
    try: r = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=wait, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired): return None
    return r.returncode, (r.stdout + r.stderr).strip()


def _open(port):
    with socket.socket() as s:
        s.settimeout(.3)
        return s.connect_ex(('127.0.0.1', port)) == 0


def browsers():
    """Chrome and its kin, where each system keeps them."""
    spots = {
        'Chrome': ['google-chrome', 'google-chrome-stable', '/Applications/Google Chrome.app', r'%ProgramFiles%\Google\Chrome\Application\chrome.exe', r'%LocalAppData%\Google\Chrome\Application\chrome.exe'],
        'Brave': ['brave', 'brave-browser', '/Applications/Brave Browser.app', r'%ProgramFiles%\BraveSoftware\Brave-Browser\Application\brave.exe', r'%LocalAppData%\BraveSoftware\Brave-Browser\Application\brave.exe'],
        'Edge': ['microsoft-edge', '/Applications/Microsoft Edge.app', r'%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe'],
    }
    return [n for n, all_ in spots.items() if any(shutil.which(x) or (('/' in x or '\\' in x) and Path(os.path.expandvars(x)).exists()) for x in all_)]


def find(project='.'):
    """
    The ways to paint, in order, each with whether it is ready and what it costs. The tools that Claude itself has connected cannot be
    seen from a script: that line says so.
    """
    out = []
    login = _run(['codex', 'login', 'status'])
    if shutil.which('codex') is None: out.append({'way': 'codex', 'ready': False, 'why': 'the Codex CLI is not installed. With a ChatGPT plan it paints with that same account and needs no browser: offer it before the browser'})
    elif login and login[0] == 0:
        key = 'api key' in login[1].lower()
        out.append({'way': 'codex', 'ready': not key, 'money': key, 'why': 'signed in with an API key: each picture is charged to it, so it needs an explicit yes' if key else 'signed in: the pictures come out of the limits of the ChatGPT plan (they use them faster than text does; the free plan has none)'})
    else: out.append({'way': 'codex', 'ready': False, 'why': 'installed, but nobody is signed in: the user does it with "codex login"'})
    here = []
    if _open(8188): here.append('ComfyUI answers on this computer (port 8188): free')
    if _open(7860): here.append('something answers on port 7860, perhaps a Stable Diffusion page: free')
    if shutil.which('higgsfield'): here.append('the Higgsfield CLI is installed: it spends credits of the account')
    for f in (Path(project) / '.mcp.json',):
        if f.exists():
            try: names = [n for n in json.loads(f.read_text(encoding='utf-8')).get('mcpServers', {}) if re.search(r'image|paint|draw|higgs|flux|diffusion|comfy|replicate|fal|imagen|banana|leonardo|midjourney', n, re.I)]
            except (ValueError, AttributeError): names = []
            here += [f'the project connects "{n}", which sounds like pictures' for n in names]
    out.append({'way': 'tool', 'ready': bool(here), 'why': '; '.join(here) or 'nothing seen from here', 'also': 'Claude: look in your own list of tools for one that makes pictures (Higgsfield or any other). If it spends credits, ask first'})
    from . import browser
    rows = browser.look(); on = [r['browser'] for r in rows if r['port']]; found = sorted({r['browser'] for r in rows} | set(browsers()))
    why = f"remote debugging is on in {', '.join(on)}: after a yes, ChatGPT or Gemini paint by themselves (--mode debug)" if on else f"found {', '.join(found)}, with remote debugging off: forge.py browser says how to switch it on, if the user says yes" if found else 'no Chrome, Brave or Edge found where they usually are'
    also = 'the question to ask, in the user\'s language: forge.py browser --ask --service chatgpt|gemini'
    if wsl(): also += '. The other mode, together, needs Claude in Chrome, which does not work from WSL (code.claude.com/docs/en/chrome)'
    out.append({'way': 'browser', 'ready': bool(found), 'ask': True, 'why': why, **({'also': also} if found else {})})
    out.append({'way': 'hand', 'ready': True, 'why': 'always possible: the orders come on a page with a button to copy each, and the pictures are taken from a folder'})
    return out


def agree(forge, way, service='', words='', tool='', mode='', browser='', normal=''):
    """
    Writes down who paints and what the user said about it. For the browser the user's own words are needed, after they have been told what
    it does, what the terms say and what remote debugging opens (browser.question). mode: 'debug' = the program writes, sends and keeps the
    picture by itself, through the browser's remote debugging; 'together' = Claude writes the order, the user sends it and saves the picture.
    normal = their words, apart, for ChatGPT to paint in normal chats, which stay in their history: it does not paint in temporary ones.
    """
    if way not in WAYS: raise SystemExit('the ways are: ' + ', '.join(WAYS))
    normal = ' '.join(normal.split())
    if normal and (way, service, mode) != ('browser', 'chatgpt', 'debug'): raise SystemExit('--normal-chats is only for: painter browser --service chatgpt --mode debug')
    row = {'way': way, 'when': time.strftime('%Y-%m-%d'), 'words': ' '.join(words.split())}
    if way == 'browser':
        from . import browser as b
        if service not in SERVICES: raise SystemExit('say with which: --service ' + ' or '.join(SERVICES))
        if (mode := mode or 'together') not in MODES: raise SystemExit('--mode is ' + ' or '.join(MODES))
        if not row['words']: raise SystemExit(f"this uses the user's own account and browser: ask them first and write their answer down with --words. The question, ready to be shown: forge.py browser --ask --service {service}\n  {TERMS[service]['says']}\n  " + '\n  '.join(TERMS[service]['where']))
        if why := b.paused(forge, service): raise SystemExit(why)
        row |= {'service': service, 'mode': mode, 'address': SERVICES[service], 'terms_read': TERMS['read']}
        if mode == 'debug': row |= {'seal': b.seal(forge), **({'browser': browser} if browser else {}), **({'normal_chats': {'words': normal, 'when': row['when']}} if normal else {})}
    if way == 'tool':
        if not tool: raise SystemExit('say which tool: --tool NAME')
        row['tool'] = tool
    (forge.at / 'painter.json').write_text(json.dumps(row, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return row


def agreed(forge):
    p = forge.at / 'painter.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else None


# --- by hand, or through a browser --------------------------------------------------------------------------------------------------
SAY = {
    'en': dict(title='Orders to paint', lead='Copy each order into the service you use, with the picture it asks for, and save what comes back in the folder below with the name it says. A temporary chat is better where there is one.', copy='Copy the order', copied='Copied', attach='Attach', save='Save it as', folder='Folder', none='Nothing left to paint.'),
    'es': dict(title='Encargos para pintar', lead='Copia cada encargo en el servicio que uses, con la imagen que pide, y guarda lo que salga en la carpeta de abajo con el nombre que dice. Mejor en un chat temporal, donde lo haya.', copy='Copiar el encargo', copied='Copiado', attach='Adjunta', save='Guárdala como', folder='Carpeta', none='No queda nada por pintar.'),
}


def hand_over(forge, orders):
    """orders: [(thing, sheet, text, [references])]. Writes each as a text and all of them on one page. Returns the page's path."""
    at, box = forge.at / 'orders', forge.at / 'inbox'
    at.mkdir(parents=True, exist_ok=True); box.mkdir(parents=True, exist_ok=True)
    say, esc, bits = SAY.get(forge.language, SAY['en']), lambda x: html.escape(str(x), quote=True), []
    for old in at.glob('*.txt'): old.unlink()
    for n, (id_, sheet, text, refs) in enumerate(orders, 1):
        (at / f'{n:02d}_{id_}.{sheet}.txt').write_text(text, encoding='utf-8')
        need = ''.join(f'<p>{esc(say["attach"])}: <code>{esc(Path(r).resolve())}</code></p>' for r in refs)
        bits.append(f'<section><h2>{n}. {esc(id_)}, {esc(sheet)}</h2>{need}<p>{esc(say["save"])}: <code>{esc(id_)}.{esc(sheet)}.png</code></p><textarea readonly rows="9">{esc(text)}</textarea><button>{esc(say["copy"])}</button></section>')
    page = at / 'index.html'
    page.write_text(f'''<!doctype html><html lang="{esc(forge.language)}"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{esc(say["title"])}</title>
<style>body{{margin:0 auto;padding:28px 20px 80px;max-width:860px;background:#c8c8c8;color:#17181a;font:17px/1.5 system-ui,sans-serif}}h1{{font-size:30px;margin:0 0 8px}}h2{{font-size:20px;margin:36px 0 6px}}p{{margin:0 0 8px}}code{{overflow-wrap:anywhere}}textarea{{box-sizing:border-box;width:100%;padding:12px;border:1px solid #6d6d6d;background:#dcdcdc;color:inherit;font:15px/1.45 ui-monospace,monospace}}button{{min-height:44px;margin-top:8px;padding:0 20px;border:0;background:#17181a;color:#fff;font:inherit;cursor:pointer}}</style>
<h1>{esc(say["title"])}</h1><p>{esc(say["lead"])}</p><p>{esc(say["folder"])}: <code>{esc(box.resolve())}</code></p>{"".join(bits) or f"<p>{esc(say['none'])}</p>"}
<script>for (const b of document.querySelectorAll('button')) b.onclick = () => {{ const t = b.previousElementSibling; t.select(); document.execCommand('copy'); navigator.clipboard?.writeText(t.value).catch(() => {{}}); b.textContent = {json.dumps(say["copied"])}; }};</script></html>''', encoding='utf-8')
    return page


def take(forge, file, id_, sheet):
    """Puts a picture that came from anywhere in its place, as a real .png, and keeps the one that was there."""
    from PIL import Image
    from .sheet import put_aside
    file = Path(file)
    if not file.exists(): raise SystemExit(f'{file} is not there')
    if not forge.row(id_): raise SystemExit(f'{id_} is not in plan.json')
    out = forge.at / 'things' / id_ / 'sheets' / f'{sheet}.png'
    out.parent.mkdir(parents=True, exist_ok=True)
    try: im = Image.open(file); im.load()
    except Exception as e: raise SystemExit(f'{file} is not a picture that can be opened: {e}')
    put_aside(out)
    im.convert('RGB').save(out)
    return out


def empty_inbox(forge):
    """Takes every picture of forge/inbox that is called <thing>.<sheet>.<ending>. Returns (what was placed, what nobody knows)."""
    from .sheet import known
    box, placed, lost = forge.at / 'inbox', [], []
    for f in sorted(box.glob('*')) if box.is_dir() else []:
        if f.suffix.lower() not in PICTURES: continue
        id_, _, sheet = f.stem.rpartition('.')
        sheet = re.sub(r'\s*\(\d+\)$', '', sheet)
        here = forge.row(id_) and (forge.at / 'things' / id_ / 'thing.json').exists()
        if forge.row(id_) and known(sheet, forge.thing(id_) if here else {}):
            placed.append((id_, sheet, take(forge, f, id_, sheet))); f.unlink()
        else: lost.append(f.name)
    return placed, lost


def told(ways, lang='en'):
    lines = []
    for i, w in enumerate(ways, 1):
        lines.append(f"{i}. {w['way']:<8} {'ready    ' if w['ready'] and not w.get('ask') else 'to ask   ' if w['ready'] else 'not ready'} {w['why']}")
        if w.get('also'): lines.append(f"            {w['also']}")
    return lines + ['', 'Before asking for the browser, tell the user what the terms say, with the address (read on ' + TERMS['read'] + '):', *(f"   {k}: {TERMS[k]['says']}\n     {'  '.join(TERMS[k]['where'])}" for k in SERVICES)]
