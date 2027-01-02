"""
Who paints. Says what there is on this computer, in the order in which it is to be tried; keeps what was agreed with the user in
forge/painter.json (one painter, or several that relieve one another, in their order); waits for the limit that each one tells; and, when nobody here can paint, hands over the orders and takes the pictures back from a folder.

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
NAMES = {'codex': 'Codex', 'chatgpt': 'ChatGPT', 'gemini': 'Gemini'}
NO_QUOTA = 'the painter has no quota left for now: '     # how sheet.paint says it for Codex
REST = {'same': 3600, 'other': 24 * 3600}                # after a limit that tells no hour: not again so soon; and the other browser service only if it was agreed before
MONTHS = 'jan feb mar apr may jun jul aug sep oct nov dec'.split()
TOLD = {
    'en': dict(none='No painter has quota now: {who}. Wait for it; meanwhile, what needs no picture, or by hand: forge.py orders', until='{name} until {hour}',
               pair='ChatGPT in the browser and Codex share one account and one plan: ChatGPT relieves only with its own yes to one normal chat (painter browser --service chatgpt --mode debug --normal-chats "their words")',
               open='OPEN: the tray is in until {hour}. To close it: forge.py tray --stop (or Ctrl+C where it runs); it closes by itself when the hours are over. Orders are left for it with forge.py paint', goes='{name} goes on with what is left', closed='the tray is closed: {done} painted, {left} left'),
    'es': dict(none='Ahora ningún pintor tiene cupo: {who}. Toca esperar; mientras, lo que no necesite imágenes, o a mano: forge.py orders', until='{name} hasta las {hour}',
               pair='ChatGPT en el navegador y Codex comparten cuenta y plan: ChatGPT solo releva con su propio sí a un chat normal (painter browser --service chatgpt --mode debug --normal-chats "sus palabras")',
               open='OPEN: la bandeja está dentro hasta las {hour}. Para cerrarla: forge.py tray --stop (o Ctrl+C donde corre); se cierra sola al acabar las horas. Los encargos se le dejan con forge.py paint', goes='{name} sigue con lo que falta', closed='bandeja cerrada: {done} pintadas, {left} pendientes'),
}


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


def agree(forge, way, service='', words='', tool='', mode='', browser='', normal='', then=False):
    """
    Writes down who paints and what the user said about it. For the browser the user's own words are needed, after they have been told what
    it does, what the terms say and what remote debugging opens (browser.question). mode: 'debug' = the program writes, sends and keeps the
    picture by itself, through the browser's remote debugging; 'together' = Claude writes the order, the user sends it and saves the picture.
    normal = their words, apart, for ChatGPT to paint in one normal chat, which stays in their history: it does not paint in temporary ones.
    then = it does not take the place of what was agreed: it goes after it, and relieves it when it has no quota.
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
    rows = queue(forge) if then else []
    if then:
        from . import browser as b
        if not rows: raise SystemExit('nothing is agreed yet that it could relieve: write the first painter without --then')
        if not all(by_itself(h) for h in [*rows, row]): raise SystemExit('only Codex and the browser in the mode debug relieve one another')
        if not row['words']: raise SystemExit('nobody is taken without the user\'s yes: ask them and write their answer with --words')
        if label(row) in [label(h) for h in rows]: raise SystemExit(f'{NAMES[label(row)]} is in the list already')
        pair = {label(h): h for h in [*rows, row]}
        if {'codex', 'chatgpt'} <= set(pair) and 'normal_chats' not in pair['chatgpt']: raise SystemExit(told_line(forge, 'pair'))
        row.setdefault('seal', b.seal(forge))
    (forge.at / 'painter.json').write_text(json.dumps([*rows, row] if then else row, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return row


def queue(forge):
    """The painters agreed, in their order. painter.json holds one, or a list of them."""
    p = forge.at / 'painter.json'
    row = json.loads(p.read_text(encoding='utf-8')) if p.exists() else []
    return row if isinstance(row, list) else [row]


def agreed(forge):
    """The first of them."""
    return next(iter(queue(forge)), None)


def label(how): return how.get('service') if how['way'] == 'browser' else how['way']


def by_itself(how): return how['way'] == 'codex' or how['way'] == 'browser' and how.get('mode') == 'debug'


def able(forge):
    """Those of the list that paint by themselves and whose yes was given in this folder of this computer."""
    from . import browser as b
    return [h for i, h in enumerate(queue(forge)) if by_itself(h) and (i == 0 and h['way'] == 'codex' or h.get('seal') == b.seal(forge))]


def told_line(forge, key, **with_): return TOLD.get(forge.language.split('-')[0], TOLD['en'])[key].format(**with_)


# --- limits: each painter's own is written down and waited for ------------------------------------------------------------------------
def back(says, now):
    """When a painter that tells a limit may be tried again: the hour it tells, if it tells one; else the usual wait."""
    s = says.lower()
    unit = r'(?:days?|d[ií]as?|hours?|hrs?|horas?|minutes?|mins?|minutos?)'
    if m := re.search(rf'\b(?:in|en|after|dentro de)\s+((?:\d+\s*{unit}\b[\s,]*(?:(?:and|y)\s+)?)+)', s):
        return now + sum(int(n) * {'d': 86400, 'h': 3600, 'm': 60}[u[0]] for n, u in re.findall(rf'(\d+)\s*({unit})', m[1]))
    half = lambda h, ap: h % 12 + (12 if ap == 'p' else 0) if ap else h
    if m := re.search(rf'\b({"|".join(MONTHS)})[a-z]*\.? (\d{{1,2}})(?:st|nd|rd|th)?,? (\d{{4}}),? (?:at )?(\d{{1,2}}):(\d\d) ?([ap])?', s):
        return time.mktime((int(m[3]), MONTHS.index(m[1]) + 1, int(m[2]), half(int(m[4]), m[6]), int(m[5]), 0, 0, 0, -1))
    m = re.search(r'\b(\d{1,2})(?::([0-5]\d))?\s*([ap])\.?\s?m\b', s) or re.search(r'\b([01]?\d|2[0-3]):([0-5]\d)()\b', s)
    if not m: return now + REST['same']
    today = time.localtime(now)
    at = time.mktime((today.tm_year, today.tm_mon, today.tm_mday, half(int(m[1]), m[3]), int(m[2] or 0), 0, 0, 0, -1))
    if at <= now - 600 or at > now and re.search(r'\btomorrow\b|(?<!la )\bma[ñn]ana\b', s): return at + 86400
    return at if at > now else now + 600


def _limits(forge):
    p = forge.at / 'browser-pause.json'
    rows = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    if 'service' in rows: rows = {rows['service']: {**rows, 'until': rows['at'] + REST['same']}}   # as it was written before
    return rows


def rest(forge, name, says):
    """Writes down that `name` has no quota, and until when. `spare`: who was agreed beside it at that moment."""
    now = time.time()
    rows = {**_limits(forge), name: {'at': now, 'until': back(says, now), 'says': says, 'spare': [label(h) for h in queue(forge) if by_itself(h)]}}
    (forge.at / 'browser-pause.json').write_text(json.dumps(rows, ensure_ascii=False) + '\n', encoding='utf-8')
    return rows[name]


def resting(forge, name):
    """
    (until when, who told the limit, what is known of it) if `name` may not be used now; None if it may. The other browser service is not
    used to get round a limit: only one that the user had said yes to beforehand goes on.
    """
    now, out = time.time(), []
    for who, row in _limits(forge).items():
        if who == name: until = row['until']
        elif {who, name} <= set(SERVICES) and name not in row.get('spare', ()): until = row['at'] + REST['other']
        else: continue
        if now < until: out.append((until, who, row))
    return max(out, key=lambda x: x[0]) if out else None


def hour(t):
    return time.strftime('%H:%M' if time.strftime('%j', time.localtime(t)) == time.strftime('%j') else '%d/%m %H:%M', time.localtime(t))


def paused(forge, name):
    """Why this painter may not be used now, after a limit that it or the other one told. Empty if it may."""
    if not (r := resting(forge, name)): return ''
    until, who, row = r
    return f"{NAMES[who]} said {max(1, round((time.time() - row['at']) / 60))} minutes ago that there are no more pictures for now: «{row['says']}». " + (f'Wait for it (until {hour(until)})' if who == name else 'The other service is not used to get round that') + '; go on with what needs no picture, or hand over the orders (forge.py orders)'


def nothing(forge, rows):
    """One line for when none of them has quota."""
    return told_line(forge, 'none', who=', '.join(told_line(forge, 'until', name=NAMES[label(h)], hour=hour(resting(forge, label(h))[0])) for h in rows if resting(forge, label(h))))


def free(forge, rows): return next((h for h in rows if not resting(forge, label(h))), None)


def relay(forge, jobs, codex, browser, say, at_once=1):
    """
    Paints the jobs with the first painter agreed that has quota; when it says it has none, the SAME ones that are left go to the next at
    once. codex(thing, sheet) -> what sheet.paint said; browser(how, jobs) -> (painted, left, why); at_once: how many Codex may paint at the
    same time. Returns (painted, left, why).
    """
    rows, done, left, last = able(forge), [], list(jobs), ''
    while left:
        how = free(forge, rows)
        if not how: return done, left, nothing(forge, rows)
        name = label(how)
        if last: say(told_line(forge, 'goes', name=NAMES[name]))
        last = name
        if how['way'] == 'codex':
            while left:
                from concurrent.futures import ThreadPoolExecutor
                now = left[:at_once]
                with ThreadPoolExecutor(at_once) as pool: said = list(pool.map(lambda j: codex(*j), now))
                for got in said: say(got)
                good = [j for j, got in zip(now, said) if got.startswith('painted')]; done += good; left = [j for j in left if j not in good]; out = next((got for got in said if got.startswith(NO_QUOTA)), None)
                if out: rest(forge, name, out[len(NO_QUOTA):]); break
                if len(good) < len(now): return done, left, ''
        else:
            try: made, left, why = browser(how, left)
            except SystemExit as e:
                if not done: raise
                return done, left, str(e)
            done += made
            if not resting(forge, name): return done, left, why
            say(f'  {why}')
    return done, left, ''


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


def home(forge, id_, sheet):
    """Where a picture lives: a sheet among the sheets; what was painted over a view of the model (sculpt-front, paint-side), beside that view."""
    at, (step, _, name) = forge.at / 'things' / id_, sheet.partition('-')
    return at / 'sculpt' / f'{name}.{step}.png' if step in ('sculpt', 'paint') and name and (at / 'sculpt' / 'views.json').exists() else at / 'sheets' / f'{sheet}.png'


def take(forge, file, id_, sheet):
    """Puts a picture that came from anywhere in its place, as a real .png, and keeps the one that was there."""
    from PIL import Image
    from .sheet import put_aside
    file = Path(file)
    if not file.exists(): raise SystemExit(f'{file} is not there')
    if not forge.row(id_): raise SystemExit(f'{id_} is not in plan.json')
    out = home(forge, id_, sheet)
    out.parent.mkdir(parents=True, exist_ok=True)
    try: im = Image.open(file); im.load()
    except Exception as e: raise SystemExit(f'{file} is not a picture that can be opened: {e}')
    part = out.with_name(f'.{out.name}.part')                # whole or not at all: a temporary name, then renamed
    im.convert('RGB').save(part, 'PNG')
    put_aside(out)
    part.replace(out)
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
