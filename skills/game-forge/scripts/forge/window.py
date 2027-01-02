"""
One window for everything that is shown: pictures, films and .glb files turned with the mouse, and three answers: accept it, again (saying what), or talk about it in the chat.

Python's own server, on 127.0.0.1 and nowhere else, with a key made for that one time; it gives only the files named, and the viewer's own. With no desktop
there is no window: the same three are then asked with the question card of Claude Code, and the answer is written with forge.py answer.
"""
import html
import json
import mimetypes
import os
import secrets
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
LOOKS, VENDOR = SKILL / 'assets' / 'pages', SKILL / 'vendor'
FILMS, MODELS = ('.mp4', '.webm'), ('.glb',)
TYPES = {'.js': 'text/javascript', '.glb': 'model/gltf-binary'}
AUTO, STEPS, AT = '/game-forge:auto', '/game-forge:steps', ' id="auto"'
CSS = """
*{box-sizing:border-box}html{color-scheme:dark}body{margin:0;height:100vh;height:100dvh;display:grid;grid-template-rows:auto 1fr auto;background:#17181b;color:#ecebe7;font:16px/1.5 system-ui,"Segoe UI",sans-serif}
header{padding:16px 24px 12px}h1{margin:0;font-size:21px;font-weight:650;text-wrap:balance}header p{margin:4px 0 0;color:#b9b8b2;max-width:80ch}
main{overflow:auto;min-height:0;padding:0 24px 16px;display:grid;gap:16px;align-content:start;grid-template-columns:repeat(var(--n),minmax(0,1fr))}
figure{margin:0;background:#222327;border-radius:10px;overflow:hidden;border:2px solid transparent}figure.on{border-color:#e7c46a}figure img,figure video{display:block;width:100%;height:auto;max-height:calc(100dvh - 400px);object-fit:contain;background:#101114}figure img{cursor:zoom-in}
figcaption{display:flex;gap:12px;align-items:center;justify-content:space-between;padding:10px 14px;font-weight:600}
.model{grid-column:1/-1;display:grid;gap:10px}.stage{position:relative;height:calc(100dvh - 430px);min-height:260px;border-radius:10px;overflow:hidden;background:#101114}.stage canvas{display:block;width:100%;height:100%}.stage .say{position:absolute;left:12px;bottom:6px;margin:0;font-size:13px;text-shadow:0 1px 2px #000}
.desk{display:flex;gap:16px;flex-wrap:wrap}fieldset{border:0;padding:0;margin:0}legend{font-size:13px;color:#b9b8b2;padding:0}.set{display:flex;gap:6px;flex-wrap:wrap}.desk button{min-height:36px;padding:0 12px;font-weight:500}.desk button[aria-pressed=true]{border-color:#e7c46a;color:#f2d27d}
footer{padding:14px 24px 18px;border-top:1px solid #303137;background:#1c1d21}.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
button{font:inherit;font-weight:600;min-height:44px;padding:0 20px;border-radius:8px;border:1px solid #4a4b52;background:#2a2b31;color:inherit;cursor:pointer}button:hover{background:#35363d}button:active{transform:translateY(1px)}button:focus-visible,textarea:focus-visible{outline:3px solid #8fb7ff;outline-offset:2px}
.main{background:#e7c46a;border-color:#e7c46a;color:#1b1608}.main:hover{background:#f2d27d}button:disabled{opacity:.45;cursor:default}.end{margin-left:auto}
textarea{width:100%;min-height:84px;margin:6px 0 10px;padding:10px 12px;border-radius:8px;border:1px solid #4a4b52;background:#121316;color:inherit;font:inherit;resize:vertical}label{font-weight:600}[hidden]{display:none!important}
dialog{border:0;padding:0;background:#000d;max-width:none;max-height:none;width:100vw;height:100vh;overflow:auto;cursor:zoom-out}dialog img{display:block;margin:auto;max-width:none}
@media(max-width:760px){main{grid-template-columns:1fr}.end{margin-left:0}.stage{height:46dvh}}
"""
JS = """
const $=s=>document.querySelector(s),foot=$('#ask'),again=$('#again'),TOLD=JSON.parse($('#window').textContent);let chosen=TOLD.chosen,sent=false;new EventSource('alive');
async function send(answer,words=''){if(sent)return;sent=true;const all=foot.querySelectorAll('button');all.forEach(b=>b.disabled=true);let ok=false;try{ok=(await fetch('answer',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({answer,words,chosen,auto:$('#auto')?$('#auto').checked:undefined})})).ok}catch{}
 foot.hidden=again.hidden=true;$('#said').hidden=false;$('#said').textContent=ok?TOLD.done:TOLD.lost;if(ok)setTimeout(()=>window.close(),900)}
document.querySelectorAll('[data-pick]').forEach(b=>b.onclick=()=>{chosen=b.dataset.pick;document.querySelectorAll('figure').forEach(f=>f.classList.toggle('on',f.contains(b)));send('yes')});
document.querySelectorAll('[data-group=pieces] button').forEach(b=>b.addEventListener('click',()=>{chosen=b.textContent}));
if($('#yes'))$('#yes').onclick=()=>send('yes');$('#no').onclick=()=>{foot.hidden=true;again.hidden=false;$('#words').focus()};$('#back').onclick=()=>{again.hidden=true;foot.hidden=false};$('#chat').onclick=()=>send('chat');
$('#send').onclick=()=>{const w=$('#words').value.trim();if(w)send('again',w);else $('#words').focus()};
const big=$('dialog');document.querySelectorAll('figure img').forEach(i=>i.onclick=()=>{big.firstChild.src=i.src;big.showModal()});big.onclick=()=>big.close();
"""


def esc(x): return html.escape(str(x), quote=True)


def _data(x): return json.dumps(x, ensure_ascii=False).replace('<', '\\u003c')


def how(say, auto):
    """To be shown each step or everything at the end: both said side by side, each with what is written in the chat for the same."""
    one = lambda k, more, on, order: f'<label><input type="radio" name="how" value="{k}"{more}{" checked" if on else ""}><b>{esc(say["how_" + k])}</b><span>{esc(say[f"how_{k}_say"])}</span><code>{order}</code></label>'
    return f'<fieldset class="how" data-steps="{esc(say["how_kept_steps"])}" data-auto="{esc(say["how_kept_auto"])}"><legend>{esc(say["how_on"])}</legend>{one("steps", "", not auto, STEPS)}{one("auto", AT, auto, AUTO)}<p role="status"></p></fieldset>'


def page(title, files, say, lang='en', note='', choose=False, viewer=None, auto=None, which=False):
    """auto: whether nothing is asked until the end (None: it is not told). which: 'again' says of which piece. files: [(path, label)]. say: the words of words.json. viewer: {'clips': {index: [names]}, 'grey', 'cel', 'game'} for the .glb among them."""
    viewer = viewer or {}
    models = [(i, n or p.stem) for i, (p, n) in enumerate(files) if p.suffix.lower() in MODELS]
    shots = [(i, p, n) for i, (p, n) in enumerate(files) if p.suffix.lower() not in MODELS]
    out, three = [], ''
    if models:
        button = lambda words_, more, on: f'<button type="button" {more} aria-pressed="{str(on).lower()}">{esc(words_)}</button>'
        group = lambda name, buttons, data='': f'<fieldset><legend>{esc(name)}</legend><div class="set"{data}>{buttons}</div></fieldset>'
        desk = [group(say['pieces'], ''.join(button(n, '', k == 0) for k, (_, n) in enumerate(models)), ' data-group="pieces"')] if len(models) > 1 else []
        desk += [group(say['moves'], '', ' data-group="moves"'),
                 group(say['light'], ''.join(button(say[k], f'data-light="{k}"', k == 'day') for k in ('day', 'dusk', 'night')), ' data-group="light"'),
                 group(say['view'], '<span class="set">' + button(say['close'], 'data-view="close"', True) + button(say['playing'], 'data-view="playing"', False) + '</span>' + button(say['turn'], 'data-turn', True) + button(say['show_bones'], 'data-bones', False))]
        told = {'pieces': [{'file': f'f{i}', 'clips': [{'name': c, 'label': c} for c in viewer.get('clips', {}).get(i, [])], 'looks': [], 'with': []} for i, _ in models],
                'cel': bool(viewer.get('cel')), 'grey': bool(viewer.get('grey')), 'light': {}, 'say': {k: say[k] for k in ('no3d', 'loading', 'drag')}, 'game': viewer.get('game') or {'pitch': 40, 'pixels': 150, 'person': 1.8}}
        out.append(f'<div class="model"><div class="stage"><canvas></canvas><p class="say" role="status"></p></div><div class="desk">{"".join(desk)}</div></div>')
        three = f'<script type="application/json" id="trial">{_data(told)}</script><script type="importmap">{{"imports":{{"three":"./vendor/three/build/three.module.js","three/addons/":"./vendor/three/examples/jsm/"}}}}</script><script type="module" src="look/trial.js"></script>'
    for i, p, name in shots:
        what = f'<video src="f{i}" autoplay loop muted playsinline controls></video>' if p.suffix.lower() in FILMS else f'<img src="f{i}" alt="{esc(name or title)}">'
        pick = f'<button class="main" data-pick="{esc(name or p.stem)}">{esc(say["win_pick"])}</button>' if choose and not models else ''
        out.append(f'<figure>{what}' + (f'<figcaption><span>{esc(name)}</span>{pick}</figcaption>' if name or pick else '') + '</figure>')
    pictured = choose and not models
    yes = '' if pictured else f'<button class="main" id="yes">{esc(say["win_pick" if choose else "win_yes"])}</button>'
    n = max(1, min(len(shots), 3 if len(shots) == 3 else 2))
    told = {'done': say['win_done'], 'lost': say['win_lost'], 'chosen': (models[0][1] if models else '') if which or choose and not pictured else ''}
    switch, more, run = ('', '', '') if auto is None else (how(say, auto), (LOOKS / 'how.css').read_text(encoding='utf-8'), (LOOKS / 'how.js').read_text(encoding='utf-8'))
    return f'''<!doctype html><html lang="{esc(lang)}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title><link rel="icon" href="data:,"><style>{CSS}{more}</style><body style="--n:{n}"><header><h1>{esc(title)}</h1>{f"<p>{esc(note)}</p>" if note else ""}</header><main>{"".join(out)}</main>
<footer><div class="row" id="ask">{yes}<button id="no">{esc(say["again"])}</button><button id="chat" class="end">{esc(say["win_chat"])}</button></div><div id="again" hidden><label for="words">{esc(say["what"])}</label><textarea id="words" maxlength="4000" placeholder="{esc(say["win_hint"])}"></textarea><div class="row"><button class="main" id="send">{esc(say["win_send"])}</button><button id="back">{esc(say["back"])}</button></div></div><div id="said" role="status" hidden></div>{switch}</footer><dialog><img alt=""></dialog>
<script type="application/json" id="window">{_data(told)}</script><script>{JS}{run}</script>{three}</body></html>'''.encode()


def desktop():
    """Is there anybody in front of this computer to show a window to?"""
    if os.environ.get('GAME_FORGE_WINDOW') == 'none': return False
    if os.name == 'nt' or sys.platform == 'darwin': return not os.environ.get('SSH_CONNECTION')
    return bool(os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY') or Path('/mnt/c/Windows').exists() and not os.environ.get('SSH_CONNECTION'))


def open_(url):
    """A window with no tabs nor address, as a dialog is, if there is a browser that can; else the usual one. False: nothing could be opened."""
    if Path('/mnt/c/Windows').exists(): found = [f'/mnt/c/{p}' for p in ('Program Files/Google/Chrome/Application/chrome.exe', 'Program Files (x86)/Microsoft/Edge/Application/msedge.exe')]
    elif os.name == 'nt': found = [os.path.expandvars(p) for p in (r'%ProgramFiles%\Google\Chrome\Application\chrome.exe', r'%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe')]
    else: found = ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', *(shutil.which(x) or '' for x in ('google-chrome', 'chromium', 'chromium-browser', 'microsoft-edge'))]
    for b in found:
        if b and Path(b).exists():
            try: subprocess.Popen([b, f'--app={url}', '--window-size=1400,900'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd='/mnt/c/Users/Public' if b.startswith('/mnt/') else None, start_new_session=True); return True
            except OSError: continue
    return bool(webbrowser.open(url))


def serve(files, body, opener=open_, hours=12., switch=lambda on: None):
    """Shows the page and waits: {'answer': 'yes'|'again'|'chat'|'closed'|'none', 'words', 'chosen', and 'auto' if it was said}. 'none': no window could be opened. switch: what to do as soon as automatic is pressed or left."""
    key, got, over, alive, now = secrets.token_urlsafe(18), {}, threading.Event(), {'n': 0, 'last': 0.}, {}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *x): pass

        def mine(self): return self.path.startswith(f'/{key}/') and (self.headers.get('host') or '').lower() in (f'127.0.0.1:{s.server_port}', f'localhost:{s.server_port}')

        def give(self, code, b=b'', kind='text/plain', **more):
            self.send_response(code)
            for k, v in {'content_type': kind, 'content_length': len(b), 'cache_control': 'no-store', 'referrer_policy': 'no-referrer', **more}.items(): self.send_header(k.replace('_', '-'), str(v))
            self.end_headers()
            if self.command != 'HEAD': self.wfile.write(b)

        def do_GET(self):
            if not self.mine(): return self.give(404)
            what = self.path.split('/', 2)[2].split('?')[0]
            if what == '': return self.give(200, body, 'text/html; charset=utf-8')
            if what == 'alive':
                self.send_response(200); self.send_header('content-type', 'text/event-stream'); self.end_headers(); alive['n'] += 1
                try:
                    while not over.is_set(): self.wfile.write(b': here\n\n'); self.wfile.flush(); alive['last'] = time.time(); over.wait(1)
                except OSError: pass
                alive['n'] -= 1; return
            file = None
            if what[:1] == 'f' and what[1:].isdigit() and int(what[1:]) < len(files): file = files[int(what[1:])][0]
            elif what == 'look/trial.js': file = LOOKS / 'trial.js'
            elif what.startswith('vendor/') and what.endswith('.js') and '..' not in what: file = VENDOR / what[7:]
            if not file or not file.is_file(): return self.give(404)
            b, kind = file.read_bytes(), TYPES.get(file.suffix.lower()) or mimetypes.guess_type(file.name)[0] or 'application/octet-stream'
            r = self.headers.get('range')
            if r and r.startswith('bytes='):
                lo, _, hi = r[6:].partition('-'); lo = int(lo or 0); hi = min(int(hi or len(b) - 1), len(b) - 1)
                return self.give(206, b[lo:hi + 1], kind, content_range=f'bytes {lo}-{hi}/{len(b)}', accept_ranges='bytes')
            self.give(200, b, kind, accept_ranges='bytes')

        def do_POST(self):
            origin = self.headers.get('origin')
            if not self.mine() or not self.path.endswith(('/answer', '/how')) or 'json' not in (self.headers.get('content-type') or '') or origin and origin not in (f'http://127.0.0.1:{s.server_port}', f'http://localhost:{s.server_port}'): return self.give(404)
            try:
                d = json.loads(self.rfile.read(min(int(self.headers.get('content-length') or 0), 20000))); said, words = d.get('answer'), str(d.get('words', '')).strip()[:4000]
            except (ValueError, AttributeError): return self.give(400)
            if self.path.endswith('/how'):
                if not isinstance(d.get('auto'), bool) or over.is_set(): return self.give(400)
                now['auto'] = d['auto']; switch(d['auto']); return self.give(200, b'ok')
            if said not in ('yes', 'again', 'chat') or said == 'again' and not words: return self.give(400)
            if not over.is_set(): got.update(answer=said, words=words, chosen=str(d.get('chosen', ''))[:200], **({'auto': d['auto']} if isinstance(d.get('auto'), bool) else {}))
            self.give(200, b'ok'); over.set()

    s = ThreadingHTTPServer(('127.0.0.1', 0), H); s.daemon_threads = True; s.handle_error = lambda *a: None; threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        if opener(f'http://127.0.0.1:{s.server_port}/{key}/') is False: return {'answer': 'none', 'words': '', 'chosen': ''}
        end = time.time() + hours * 3600
        while not over.wait(1):
            if time.time() > end or (alive['last'] and not alive['n'] and time.time() - alive['last'] > 8): break      # the window was closed with no answer
        time.sleep(.4)
    finally: s.shutdown(); s.server_close()
    return {**now, **(got or {'answer': 'closed', 'words': '', 'chosen': ''})}


# --- one thing of the game -------------------------------------------------------------------------------------------------------------
def files_of(forge, id_, what, asked=()):
    """What is shown of a thing: what was named (FILE or FILE=Label), else its sheets, or the model that moves."""
    from .pages import SHEETS_FIRST
    here = forge.at / 'things' / id_
    if asked:
        out = [(Path(f.partition('=')[0]), f.partition('=')[2]) for f in asked]
        gone = [str(p) for p, _ in out if not p.is_file()]
        if gone: raise SystemExit('not found: ' + ', '.join(gone))
        return out
    if what == 'sheets':
        found = [p for p in (here / 'sheets').glob('*') if p.suffix.lower() in ('.png', '.jpg', '.webp') and '.before-' not in p.name]
        found.sort(key=lambda p: (SHEETS_FIRST.index(p.stem) if p.stem in SHEETS_FIRST else 99, p.stem))
        if not found: raise SystemExit(f'{here / "sheets"}: no picture yet (forge.py paint {id_} turnaround)')
        return [(p, p.stem) for p in found]
    models = sorted((here / 'out').glob('*.glb'), key=lambda p: -p.stat().st_mtime)
    models = [p for p in models if not p.stem.endswith(('trials', 'joined'))]
    want = ('clay', id_, 'paint') if what == 'clay' else (id_, 'paint')
    best = next((p for n in want for p in models if p.stem == n), None) or next((p for p in models if what == 'clay' or p.stem != 'clay'), None)
    if not best: raise SystemExit(f'{here / "out"}: no .glb yet; build it, or name the file: forge.py show {what} {id_} FILE.glb')
    if (mark := here / '.stopped').exists() and best.stat().st_mtime < mark.stat().st_mtime: raise SystemExit(f'the last build of {id_} stopped half way, and {best.name} is the one of before: forge.py build {id_}')
    return [(best, '')]


def _clips(files):
    """The movements of each .glb among them, by its number."""
    from .start import _glb
    out = {}
    for i, (p, _) in enumerate(files):
        if p.suffix.lower() != '.glb': continue
        got = _glb(p)
        if not got: raise SystemExit(f'{p} cannot be read as .glb')
        out[i] = got['clips']
    return out


def _viewer(forge, clips):
    s = forge.style
    return {'clips': clips, 'cel': s.get('family') == 'cel', 'game': {'pitch': s.get('camera_pitch', 40), 'pixels': s.get('person_pixels', 150), 'person': s.get('person', 1.8)}}


def _ask(forge, files, body, opener, hours):
    """Shows it, and keeps at once what is pressed of automatic. Gives (what was answered, the lines that say so if it is not as it was)."""
    from .plan import set_auto, told_auto
    was = forge.auto; got = serve(files, body, opener or open_, hours, lambda on: set_auto(forge.at, on)) if opener or desktop() else {'answer': 'none', 'words': '', 'chosen': ''}
    if got.get('auto', forge.auto) != forge.auto: set_auto(forge.at, got['auto'])
    return got, [told_auto(forge.at)] if forge.auto != was else []


def _by_itself(forge, id_, what, files, choose, note, hours, opener):
    """In automatic nobody is asked: it is written as passed by whoever makes it, never by the user, and kept for the end. What is finished last opens the one window."""
    if choose and len(files) > 1: return ['AUTOMATIC: nobody is asked. Choose the best of them yourself, beside the style and the sheets, and show only that one.']
    forge.shown(id_, what, 'yes', note, 'auto', [(p.resolve(), n) for p, n in files] if what == 'done' else ())
    code, words_ = forge.next()
    if code == 'all': return show_all(forge, hours, opener)
    return ['AUTOMATIC: no window. It passed by your own judgement, not by the user\'s: nobody else will look at it before the end. If you would not sign it beside its sheets, mend it now, before going on.', f'NEXT [{code}] {words_}']


def show_all(forge, hours=12., opener=None):
    """Once, at the end: everything that was finished without asking, in one window."""
    from .pages import words
    say, kept = words(forge), forge.unseen(); files, of = [], {}
    for i, e in kept.items():
        name = forge.row(i).get('name') or i; mine = [(Path(p), n) for p, n in e.get('files', ()) if Path(p).is_file()] or files_of(forge, i, 'done')
        for p, n in mine: label = f'{name} · {n}' if n and len(mine) > 1 else name; files.append((p, label)); of[label] = i
    if not files: return ['nothing waits to be seen']
    got, told = _ask(forge, files, page(say['win_title_all'], files, say, forge.language, say['win_say_all'], False, _viewer(forge, _clips(files)), forge.auto, True), opener, hours)
    if got['answer'] == 'yes':
        for i in kept: forge.shown(i, 'done', 'yes', got['words'], 'window')
        return told + ['ANSWER yes, to all of it', 'NEXT [{}] {}'.format(*forge.next())]
    if got['answer'] == 'again':
        i = of.get(got['chosen']) or (next(iter(kept)) if len(kept) == 1 else None)
        if i: forge.shown(i, 'done', 'again', got['words'], 'window')
        else: forge.memory.refuse('all', got['words'])
        return told + [f"ANSWER again, {i or 'without saying of which: it is in their words'}: {got['words']}", 'Write the rule that comes out of it (forge.py learn), make it again, and then forge.py show all. What they did not name is still waiting for their yes.']
    if got['answer'] == 'none':
        return told + ['NO WINDOW: there is no browser or desktop to show it on. Show them these files:', *(f'  {n}: {p.resolve()}' for p, n in files), 'Ask once for all of it. Then, for each one: forge.py answer done ID yes   |   forge.py answer done ID again "their words"']
    return told + [('CHAT: they want to talk about it.' if got['answer'] == 'chat' else 'CLOSED: the window was closed with no answer.') + ' Nothing is written, and it is not a yes. Go on in the chat.']


def show(forge, id_, what, asked=(), choose=False, note='', hours=12., opener=None):
    """Shows one thing and writes what was answered. Returns the lines to print. Nothing is asked of the two pages of a whole game, and nothing holds it back."""
    from .pages import words
    row = forge.row(id_)
    if not row: raise SystemExit(f'{id_} is not in plan.json')
    say, files = words(forge), files_of(forge, id_, what, asked)
    clips, notes = _clips(files), []
    for p, _ in files:
        if p.suffix.lower() == '.glb' and what != 'sheets':
            try: from .through import lacking; notes += lacking(p)
            except (ImportError, SystemExit): pass
    if forge.auto: return [f'note (it holds nothing up): {n}' for n in notes] + _by_itself(forge, id_, what, files, choose, note, hours, opener)
    name = row.get('name') or id_
    text = ' '.join(x for x in (note or say['win_say_' + what], say['win_through'] if any('forge.py through' not in n for n in notes) else '') if x)
    got, now = _ask(forge, files, page(say['win_title_' + what].format(name=name), files, say, forge.language, text, choose, {**_viewer(forge, clips), 'grey': what == 'clay'}, False), opener, hours)
    told = [f'note (it holds nothing up): {n}' for n in notes] + now
    if got['answer'] == 'closed' and forge.auto: return told + ['CLOSED after choosing automatic: go on alone, this one too.'] + _by_itself(forge, id_, what, files, choose, note, hours, opener)
    if got['answer'] in ('yes', 'again'):
        words_ = ' / '.join(x for x in (got['chosen'] if choose else '', got['words']) if x)
        forge.shown(id_, what, got['answer'], words_, 'window')
        told.append(f"ANSWER {got['answer']}" + (f': {words_}' if words_ else ''))
        if got['answer'] == 'again': told.append('Write the rule that comes out of it (forge.py learn), make it again, show it again.')
        return told + ['NEXT [{}] {}'.format(*forge.next())]
    if got['answer'] == 'none':
        return told + ['NO WINDOW: there is no browser or desktop to show it on. Show them these files:', *(f'  {p.resolve()}' for p, _ in files),
                       f'Ask with your question card, three answers: "{say["win_yes"]}" · "{say["again"]}" ({say["what"]}) · "{say["win_chat"]}".',
                       f'Then: forge.py answer {what} {id_} yes   |   forge.py answer {what} {id_} again "their words"   |   talk: write nothing.']
    return told + [('CHAT: they want to talk about it.' if got['answer'] == 'chat' else 'CLOSED: the window was closed with no answer.') + ' Nothing is written, and it is not a yes. Go on in the chat.']
