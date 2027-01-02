"""
The two pages where the user says yes or again, the small server that keeps the answer, and the gallery.

The server is Python's own. It listens on 127.0.0.1 and nowhere else, its address carries a key made for that one time, it gives only the
files that the page names kinds of inside forge/, and it goes away as soon as there is an answer, from the page or from the chat.
"""
import colorsys
import hmac
import html
import json
import mimetypes
import re
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

from .painters import agreed
from .plan import FIRST_SHEET, PAGES, cost, set_auto
from .start import _glb
from .window import how

SKILL = Path(__file__).resolve().parents[2]
LOOKS, VENDOR = SKILL / 'assets' / 'pages', SKILL / 'vendor'
GIVES = {'.png', '.jpg', '.jpeg', '.webp', '.glb', '.wav', '.mp3', '.ogg', '.js', '.css', '.woff2'}
TYPES = {'.js': 'text/javascript', '.css': 'text/css', '.glb': 'model/gltf-binary', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png', '.wav': 'audio/wav'}
esc = lambda x: html.escape(str(x), quote=True)


def words(forge):
    """The page's own words in the user's language. Any other than English and Spanish: forge/words.<language>.json with the same names."""
    all_ = json.loads((LOOKS / 'words.json').read_text(encoding='utf-8'))
    say = {**all_['en'], **all_.get(forge.language.split('-')[0], {})}
    own = forge.at / f'words.{forge.language}.json'
    return {**say, **(json.loads(own.read_text(encoding='utf-8')) if own.exists() else {})}


def _told(forge, page):
    p = forge.at / 'pages' / f'{page}.json'
    try: return json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    except json.JSONDecodeError as e: raise SystemExit(f'{p} is not good JSON: {e}')


def _light(hex_):
    r, g, b = (int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5))
    f = lambda x: x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
    return .2126 * f(r) + .7152 * f(g) + .0722 * f(b)


def ink(hex_): return '#17181a' if _light(hex_) > .2 else '#ffffff'


def colours(style):
    """The page's ground is the ground of the sheets; its one colour is the game's own accent, or the liveliest of its palette."""
    found = re.search(r'#[0-9a-fA-F]{6}', style.get('ground') or '')
    ground = found[0] if found else '#c8c8c8'
    tones = [v for v in (style.get('palette') or {}).values() if re.fullmatch(r'#[0-9a-fA-F]{6}', str(v))]
    accent = style.get('accent') or max(tones, key=lambda c: (lambda h: h[2] * h[1])(colorsys.rgb_to_hsv(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))), default='#17181a')
    dark = _light(ground) < .2
    rows = {'--ground': ground, '--ink': '#f2f2f0' if dark else '#17181a', '--dim': '#c4c6ca' if dark else '#3d3f43', '--line': '#6e7177' if dark else '#8a8a8a', '--field': '#ffffff22' if dark else '#ffffff66', '--accent': accent, '--on-accent': ink(accent)}
    return ':root{' + ';'.join(f'{k}:{v}' for k, v in rows.items()) + '}' + ''.join(f'.tone{i}{{background:{v};color:{ink(v)}}}' for i, v in enumerate((style.get('palette') or {}).values()))


# --- what each page needs -----------------------------------------------------------------------------------------------------------
def lacks(forge, page):
    """What is missing before this page may be shown. A page with holes is not shown."""
    told, out = _told(forge, page), []
    if page == 'idea':
        code, what = forge.next(whole=True)
        if code in ('style', 'plan', 'samples', 'painter', 'sheets', 'learn'): out.append(what)
        bank = forge.plan['bank']
        if {'person', 'creature'} & {t['kind'] for t in forge.plan['things']} and not (bank.get('from') and bank.get('licence')): out.append('plan.json, "bank": say from where the bones come and under which licence')
        return out
    if not forge.approved('idea'): out.append('the general idea has no yes yet')
    if forge.memory.rows['open']: out.append('something was sent back and its rule is not written (forge.py learn)')
    if not told.get('pieces'): return out + ['pages/trial.json lacks "pieces": [{"thing", "file", "clips": [{"name", "label"}]}]']
    for p in told['pieces']:
        f = forge.at / p.get('file', '')
        if not inside(forge.at, f) or not f.is_file(): out.append(f"{p.get('thing')}: there is no {f}"); continue
        got = _glb(f)
        if not got: out.append(f'{f} cannot be read as .glb'); continue
        if not p.get('clips'): out.append(f"{p.get('thing')}: say which movements to show")
        out += [f"{p.get('thing')}: the file has no clip {c['name']!r}, it has " + ', '.join(got['clips']) for c in p.get('clips', ()) if c['name'] not in got['clips']]
        if p.get('clips') and not got['bones']: out.append(f"{p.get('thing')}: the file has no bones")
        looks = p.get('looks', ())
        if (forge.row(p.get('thing')) or {}).get('kind') in ('person', 'creature'):
            # From the distance of a whole body nobody sees a bad beard, nor that a hand stops short: these two are always on the page.
            for of, what in (('face', 'the face from near'), ('gesture', 'its own gesture at its height')):
                if not any(x.get('of') == of for x in looks): out.append(f'{p.get("thing")}: "looks" lacks {what}: {{"of": "{of}", "clip": "...", "at": seconds}}')
        out += [f"{p.get('thing')}: a look asks for the clip {x.get('clip')!r}, which the file has not" for x in looks if x.get('clip') not in got['clips']]
        if p.get('clips') and got['bones'] and not any(c['name'] not in got['clips'] for c in p['clips']):
            try: from .through import lacking; out += [f"{p.get('thing')}: {x}" for x in lacking(f, clips=[c['name'] for c in p['clips']])]
            except (ImportError, SystemExit): pass                                           # without Pillow nobody can ask
        out += [f"{p.get('thing')}: there is no {forge.at / w['file']}" for w in p.get('with', ()) if not (forge.at / w['file']).is_file()]
    return out


def _n(x): return f'{x:,}'.replace(',', '\u202f') if isinstance(x, int) and x >= 10000 else x


def inside(root, file):
    try: Path(file).resolve().relative_to(Path(root).resolve()); return True
    except ValueError: return False


# --- the pages ----------------------------------------------------------------------------------------------------------------------
def _name(t): return t.get('name') or t['id'].replace('-', ' ').replace('_', ' ').capitalize()


def _img(src, alt, strip=True): return f'<div class="strip"><img src="{esc(quote(src))}" alt="{esc(alt)}"></div>' if strip else f'<img src="{esc(quote(src))}" alt="{esc(alt)}">'


def _learned(forge, page, say):
    rows = [b for a, b in forge.memory.rows['refused'] if a == f'page {page}']
    if not rows: return ''
    told = []
    for r in rows:
        theirs, _, rule = r.partition(' -> ')
        told.append(f'<li><q>{esc(theirs)}</q>{esc(rule)}</li>')
    return f'<section><h2>{esc(say["learned"])}</h2><ul class="plain">{"".join(told)}</ul></section>'


def _list(title, rows): return f'<div><h2>{esc(title)}</h2><ul class="plain">{"".join(f"<li>{esc(x)}</li>" for x in rows)}</ul></div>' if rows else ''


def _painter(forge, say):
    p = agreed(forge)
    if not p: return say['nobody']
    return say[p['way']].format(tool=p.get('tool', ''), service={'chatgpt': 'ChatGPT', 'gemini': 'Gemini'}.get(p.get('service'), ''))


def idea(forge, key=''):
    s, told, say, plan = forge.style, _told(forge, 'idea'), words(forge), forge.plan
    tones = ''.join(f'<li class="tone{i}"><b>{esc(k)}</b>{esc(v)}</li>' for i, (k, v) in enumerate(s['palette'].items()))
    shown = []
    for t in forge.samples():
        files = forge.sheets_shown(t)
        if not files: continue
        wide = ' class="wide"' if t['kind'] in ('person', 'place', 'outfit', 'hud') else ''
        shown.append(f'<figure{wide}>{"".join(_img("files/" + f.relative_to(forge.at).as_posix(), _name(t), t["kind"] != "place") for f in files)}<figcaption><h3>{esc(_name(t))}</h3><p>{esc(t.get("why", ""))}</p></figcaption></figure>')
    groups = []
    for kind in ('person', 'outfit', 'creature', 'object', 'place', 'skill', 'hud', 'music'):
        rows = [t for t in plan['things'] if t['kind'] == kind] + ([{'id': c['id'], 'name': c.get('name'), 'why': c.get('idea', ''), 'kind': 'skill'} for c in plan['skills'] if not forge.row(c['id'])] if kind == 'skill' else [])
        if rows: groups.append(f'<div><h3>{esc(say[kind])}</h3><ul>' + ''.join(f'<li><b>{esc(_name(t))}</b><span>{esc(t.get("why", ""))}{" (" + esc(say[t["level"]]) + ")" if t.get("level") in ("hero", "cast", "crowd") else ""}</span></li>' for t in rows) + '</ul></div>')
    c, b, bank = cost(forge), {'person': '?', 'creature': '?', 'weapon': '?', 'picture': '?', 'kilobytes': '?', **(s.get('budget') or {})}, plan['bank']
    rows = [(say['painter'], _painter(forge, say)),
            (say['bones'], f"{bank['from']} ({say['licence']}: {bank['licence']}). {bank.get('why', '')}" if bank.get('from') else say['bones_none']),
            (say['weight'], say['weight_of'].format(**{k: _n(v) for k, v in b.items()}) if s.get('kind') != '2D' else f"{b.get('figure', '?')} px · {b.get('sheet', '?')} × {b.get('sheet', '?')}"), (say['work'], ' '.join(x for x in (say['work_of'].format(**c), say['work_more'].format(**c) if c['reserve'] else '') if x)),
            (say['helpers'], say['helpers_some'].format(n=c['helpers']) if c['helpers'] else say['helpers_none']), (say['money'], say['money_some'].format(cost=told['money']) if told.get('money') else say['money_none'])]
    spec = ''.join(f'<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in rows)
    few = len(plan['things']) + len(plan['skills']) <= 2                            # a single piece is not a whole game
    body = f'''<ul class="tones">{tones}</ul>{_learned(forge, 'idea', say)}
<section><h2>{esc(say["samples_few" if few else "samples"])}</h2><div class="samples">{"".join(shown)}</div></section>
<section><h2>{esc(say["all"])}</h2><div class="list">{"".join(groups)}</div></section>
<section><h2>{esc(say["how"])}</h2><dl class="spec">{spec}</dl></section>
<section class="two">{_list(say["never"], s.get("never", []))}{_list(say["doubts"], told.get("doubts", []))}</section>'''
    return _page(forge, 'idea', say, told.get('words') or s['look'], body, key)


def trial(forge, key=''):
    s, told, say = forge.style, _told(forge, 'trial'), words(forge)
    limit, pieces, cards = s.get('budget') or {}, [], []
    for n, p in enumerate(told['pieces']):
        t = forge.row(p['thing']) or {'id': p['thing'], 'kind': ''}
        f = forge.at / p['file']
        got, most = _glb(f), limit.get({'object': 'weapon'}.get(t['kind'], t['kind']))
        name = p.get('name') or _name(t)
        sheet, film = forge.sheet_of(t) if t['kind'] in FIRST_SHEET else None, p.get('film')
        facts = say['facts'].format(faces=_n(got['faces']), bones=got['bones'], kb=round(f.stat().st_size / 1024))
        fit = '' if not most else f', {say["within"]}' if got['faces'] <= most else f'. <span class="over">{esc(say["over"].format(n=_n(most)))}</span>'
        cards.append(f'<article class="piece"{" hidden" if n else ""}><div><h2>{esc(name)}</h2><p>{esc(p.get("words", ""))}</p><p>{esc(facts)}{fit}</p></div><div>'
                     + (f'<p class="film" hidden>{_img("files/" + film, name, False)}</p>' if film else '') + (f'<div class="looks" data-looks="{n}"></div>' if p.get('looks') else '') + (_img('files/' + sheet.relative_to(forge.at).as_posix(), f'{name}: {say["sheet"]}') if sheet else '') + '</div></article>')
        pieces.append({'file': 'files/' + quote(p['file']), 'height': p.get('height'), 'clips': [{'name': c['name'], 'label': c.get('label') or c['name']} for c in p['clips']],
                       'looks': [{**{k: x[k] for k in ('of', 'clip', 'at', 'yaw', 'near') if k in x}, 'label': x.get('label') or say.get('look_' + x.get('of', ''), '')} for x in p.get('looks', ())],
                       'with': [{'file': 'files/' + quote(w['file']), 'hold': w['hold'] if isinstance(w['hold'], dict) else json.loads((forge.at / w['hold']).read_text(encoding='utf-8'))} for w in p.get('with', ())]})
    data = {'pieces': pieces, 'cel': s.get('family') == 'cel', 'light': told.get('light', {}), 'say': {k: say[k] for k in ('no3d', 'loading', 'drag')}, 'game': {'pitch': s.get('camera_pitch', 40), 'pixels': s.get('person_pixels', 150), 'person': s.get('person', 1.8)}}
    buttons = lambda rows, attr, first=0: ''.join(f'<button type="button"{attr(k)} aria-pressed="{str(i == first).lower()}">{esc(v)}</button>' for i, (k, v) in enumerate(rows))
    lights = [(k, v.get('label') or say.get(k, k)) for k, v in {**{k: {} for k in ('day', 'dusk', 'night')}, **told.get('light', {})}.items()]
    desk = [f'<fieldset><legend>{esc(say["pieces"])}</legend><div class="set" data-group="pieces">{buttons([(i, p.get("name") or _name(forge.row(p["thing"]) or {"id": p["thing"]})) for i, p in enumerate(told["pieces"])], lambda k: "")}</div></fieldset>'] if len(pieces) > 1 else []
    desk += [f'<fieldset><legend>{esc(say["moves"])}</legend><div class="set" data-group="moves"></div></fieldset>',
             f'<fieldset><legend>{esc(say["light"])}</legend><div class="set" data-group="light">{buttons(lights, lambda k: f""" data-light="{esc(k)}" """.rstrip())}</div></fieldset>',
             f'<fieldset><legend>{esc(say["view"])}</legend><div class="set"><span class="set">{buttons([("close", say["close"]), ("playing", say["playing"])], lambda k: f""" data-view="{k}" """.rstrip())}</span><button type="button" data-turn aria-pressed="true">{esc(say["turn"])}</button><button type="button" data-bones aria-pressed="false">{esc(say["show_bones"])}</button></div></fieldset>']
    body = f'''<div class="stage"><canvas aria-label="{esc(", ".join(p.get("name") or p["thing"] for p in told["pieces"]))}"></canvas><p class="say" role="status"></p></div>
<div class="desk">{"".join(desk)}</div>{"".join(cards)}{_learned(forge, 'trial', say)}
<section class="two">{_list(say["doubts"], told.get("doubts", []))}</section>
<script type="application/json" id="trial">{_safe(data)}</script>'''
    return _page(forge, 'trial', say, told.get('words') or say['lead_trial'], body, key, three=True)


def _safe(data): return json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')


def _page(forge, page, say, look, body, key, three=False):
    said = {k: say[k] for k in ('what', 'what_yes', 'send_yes', 'send_again', 'say_what', 'done_yes', 'done_again', 'failed')}
    first = f'lead_{page}' + ('_few' if page == 'idea' and len(forge.plan['things']) + len(forge.plan['skills']) <= 2 else '')
    lead = '' if look == say[first] else f'<p class="lead">{esc(say[first])}</p>'
    scripts = '<script type="importmap" nonce="{nonce}">{"imports":{"three":"./vendor/three/build/three.module.js","three/addons/":"./vendor/three/examples/jsm/"}}</script><script type="module" src="look/trial.js"></script>' if three else ''
    title = forge.style['game'] if page == 'idea' else say['page_trial']
    return f'''<!doctype html><html lang="{esc(forge.language)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(forge.style["game"])}: {esc(say[f"page_{page}"])}</title>
<link rel="icon" href="data:,"><link rel="stylesheet" href="look/page.css"><link rel="stylesheet" href="look/how.css"><link rel="stylesheet" href="look/colours.css"></head><body class="{page}">
<div class="top"><span><b>{esc(forge.style["game"])}</b></span><span>{esc(say["of"].format(n=PAGES.index(page) + 1))}, {esc(say["round"].format(n=forge.round(page)))}</span></div>
<header><h1>{esc(title)}</h1><p class="look">{esc(look)}</p>{lead}</header>
<main>{body}</main><div class="room"></div>
<aside class="answer" data-page="{page}" data-key="{esc(key)}">
<div class="row ask"><div><strong>{esc(say[f"ask_{page}"])}</strong><small>{esc(say["chat"])}</small></div><div class="set"><button type="button" data-say="again">{esc(say["again"])}</button><button type="button" class="main" data-say="yes">{esc(say["yes"])}</button></div></div>
<form class="tell" hidden><label for="words"></label><textarea id="words" maxlength="4000"></textarea><p class="wrong" role="alert" hidden></p><div class="set"><button type="button" class="back">{esc(say["back"])}</button><button type="submit" class="main"></button></div></form>
<strong class="done" role="status" tabindex="-1" hidden></strong>
{how(say, forge.auto)}</aside>
<script type="application/json" id="say">{_safe(said)}</script><script type="module" src="look/answer.js"></script><script type="module" src="look/how.js"></script>{scripts}</body></html>'''


# --- the server ---------------------------------------------------------------------------------------------------------------------
class Desk(ThreadingHTTPServer):
    """Shows one page and waits for its answer."""
    daemon_threads, allow_reuse_address = True, False

    def __init__(self, forge, page, port=0):
        self.forge, self.page, self.key, self.second = forge, page, secrets.token_urlsafe(18), secrets.token_urlsafe(18)
        self.got, self.lock = threading.Event(), threading.Lock()
        super().__init__(('127.0.0.1', port), Handler)
        self.hosts = {f'127.0.0.1:{self.server_port}', f'localhost:{self.server_port}'}

    @property
    def address(self): return f'http://127.0.0.1:{self.server_port}/{self.key}/'

    def wait(self, hours=12.):
        """Until somebody answers, here or in the chat. None if nobody does."""
        before, end = len(self.forge.log()), time.time() + hours * 3600
        threading.Thread(target=self.serve_forever, daemon=True).start()
        try:
            while time.time() < end:
                if self.got.wait(1): time.sleep(1.2); break                          # the page still has to be told
                if any(e.get('page') == self.page for e in self.forge.log()[before:]): break
            else: return None
            return self.forge.last(self.page)
        finally: self.shutdown(); self.server_close()


class Handler(BaseHTTPRequestHandler):
    server_version, sys_version, protocol_version = 'forge', '', 'HTTP/1.1'

    def log_message(self, *a): pass

    def _home(self):
        """Only this computer, by its own name: another name that points here is somebody else's page trying its luck."""
        return self.client_address[0] == '127.0.0.1' and (self.headers.get('host') or '').lower() in self.server.hosts

    def _give(self, code, body=b'', kind='text/plain; charset=utf-8', **more):
        self.send_response(code)
        for k, v in {'Content-Type': kind, 'Content-Length': len(body), 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer', 'Cross-Origin-Resource-Policy': 'same-origin', 'X-Frame-Options': 'DENY', **more}.items(): self.send_header(k, str(v))
        self.end_headers()
        if self.command != 'HEAD': self.wfile.write(body)

    def _path(self):
        """What is asked for, after the key; None if the key is not there."""
        first, _, rest = unquote(urlsplit(self.path).path).lstrip('/').partition('/')
        return rest if hmac.compare_digest(first.encode(), self.server.key.encode()) else None

    def do_GET(self):
        path = self._path()
        if not self._home() or path is None: return self._give(404)
        if path == '':
            nonce = secrets.token_urlsafe(12)
            page = {'idea': idea, 'trial': trial}[self.server.page](self.server.forge, self.server.second).replace('{nonce}', nonce)
            return self._give(200, page.encode(), 'text/html; charset=utf-8', **{'Content-Security-Policy': f"default-src 'none'; script-src 'self' 'nonce-{nonce}' 'wasm-unsafe-eval'; style-src 'self'; img-src 'self' data: blob:; font-src 'self'; media-src 'self'; connect-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"})
        if path == 'look/colours.css': return self._give(200, colours(self.server.forge.style).encode(), 'text/css')
        area, _, rest = path.partition('/')
        root = {'look': LOOKS, 'vendor': VENDOR, 'files': self.server.forge.at}.get(area)
        file = root / rest if root else None
        if not file or '\0' in rest or file.suffix.lower() not in GIVES or any(x.startswith('.') for x in Path(rest).parts) or not inside(root, file) or not file.is_file(): return self._give(404)
        self._give(200, file.read_bytes(), TYPES.get(file.suffix.lower()) or mimetypes.guess_type(file.name)[0] or 'application/octet-stream')

    do_HEAD = do_GET

    def do_POST(self):
        size, origin = self.headers.get('content-length', ''), self.headers.get('origin')
        if not size.isdigit() or int(size) > 20_000: self.close_connection = True; return self._give(413)
        raw = self.rfile.read(int(size))
        if not self._home() or self._path() not in ('answer', 'how') or origin and origin not in {f'http://{h}' for h in self.server.hosts}: return self._give(403)
        if self.headers.get('content-type', '').split(';')[0] != 'application/json' or not hmac.compare_digest(self.headers.get('x-forge-key', '').encode(), self.server.second.encode()): return self._give(403)
        if self._path() == 'how':                                                   # it holds from the moment it is pressed
            try: on = json.loads(raw)['auto']
            except (ValueError, KeyError, TypeError): return self._give(400)
            if not isinstance(on, bool): return self._give(400)
            set_auto(self.server.forge.at, on); return self._give(200, b'{"ok":true}', 'application/json')
        try: said = json.loads(raw); page, verdict, text = said['page'], said['verdict'], str(said.get('words', ''))[:4000]
        except (ValueError, KeyError, TypeError): return self._give(400)
        if page != self.server.page or verdict not in ('yes', 'again') or verdict == 'again' and not text.strip(): return self._give(400)
        with self.server.lock:                                                      # two presses are one answer
            if not self.server.got.is_set():
                if isinstance(said.get('auto'), bool) and said['auto'] != self.server.forge.auto: set_auto(self.server.forge.at, said['auto'])
                self.server.forge.answer(page, verdict, text, 'page'); self.server.got.set()
        self._give(200, b'{"ok":true}', 'application/json')


# --- the gallery --------------------------------------------------------------------------------------------------------------------
def _css(forge=None, up=''):
    font = f"{up}gallery-letters.woff2"
    return (LOOKS / 'page.css').read_text(encoding='utf-8').replace('../vendor/archivo/archivo-latin.woff2', font) + (colours(forge.style) if forge else '')


SHEETS_FIRST, SOUNDS = ('turnaround', 'creature', 'object', 'place', 'hud', 'head', 'faces', 'locks', 'pieces'), ('.wav', '.mp3', '.ogg')


def _shots(folder, base):
    """The pictures, films and sounds of a thing in the order of its steps: sheets, then what was numbered, then the rest."""
    files = [p for p in folder.rglob('*') if p.suffix.lower() in ('.png', '.jpg', '.webp', *SOUNDS) and '.before-' not in p.name and not any(x.startswith('.') or x == 'work' for x in p.relative_to(folder).parts)]
    films = {p.with_suffix('') for p in files if p.suffix == '.webp'}
    files = [p for p in files if not (p.suffix == '.png' and p.with_suffix('') in films and p.stem.endswith('_film'))]
    order = lambda p: (p.parent.name != 'sheets', SHEETS_FIRST.index(p.stem) if p.parent.name == 'sheets' and p.stem in SHEETS_FIRST else 99, p.as_posix())
    out = []
    for p in sorted(files, key=order):
        rel, name = quote(p.relative_to(base).as_posix()), p.stem.replace('_', ' ').replace('-', ' ')
        out.append(f'<figure>{f"""<audio controls preload="none" src="{esc(rel)}"></audio>""" if p.suffix in SOUNDS else f"""<a href="{esc(rel)}"><img loading="lazy" src="{esc(rel)}" alt="{esc(name)}"></a>"""}<figcaption>{esc(name)}</figcaption></figure>')
    return out


def gallery(forge):
    """One page with everything made so far, thing by thing, in the order of the plan. It opens from the folder, without a server."""
    import shutil
    say, last, bits, menu, rest = words(forge), forge.last_steps(), [], [], []
    for t in forge.plan['things']:
        shots = _shots(forge.at / 'things' / t['id'], forge.at) if (forge.at / 'things' / t['id']).is_dir() else []
        done = [last.get((t['id'], s), {}) for s in forge.steps(t['id'])]
        todo = next((s for s, e in zip(forge.steps(t['id']), done) if e.get('verdict') not in ('pass', 'skip')), None)
        state = say['finished'] if not todo else say['waiting'] if not shots else say['sent_back'] if any(e.get('verdict') == 'redo' for e in done) else say['step'].format(s=todo)
        if not shots and todo:
            rest.append(f'<li><b>{esc(_name(t))}</b><span>{esc(say[t["kind"]])}{", " + esc(state) if state != say["waiting"] else ""}</span></li>'); continue
        menu.append(f'<a href="#{esc(t["id"])}">{esc(_name(t))}</a>')
        bits.append(f'<section class="thing" id="{esc(t["id"])}"><h2>{esc(_name(t))}</h2><p class="state">{esc(say[t["kind"]])}, {esc(state)}</p><div class="shots">{"".join(shots)}</div></section>')
    if rest: bits.append(f'<section><h2>{esc(say["to_come"])}</h2><ul class="list">{"".join(rest)}</ul></section>')
    shutil.copyfile(VENDOR / 'archivo' / 'archivo-latin.woff2', forge.at / 'gallery-letters.woff2')
    out = forge.at / 'gallery.html'
    out.write_text(f'''<!doctype html><html lang="{esc(forge.language)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(forge.style["game"])}: {esc(say["gallery"])}</title><style>{_css(forge)}</style></head><body>
<header><h1>{esc(forge.style["game"])}</h1><p class="look">{esc(say["gallery"])}</p><nav class="index">{"".join(menu)}</nav></header><main>{"".join(bits)}</main><div class="room"></div></body></html>''', encoding='utf-8')
    return out


PLAY = '''<script>for (const b of document.querySelectorAll('[data-sound]')) b.onclick = async () => {
  const img = b.closest('.film').querySelector('img'), sound = new Audio(b.dataset.sound), at = img.src.split('?')[0]; sound.preload = 'auto';
  await new Promise((ok) => { sound.oncanplaythrough = ok; sound.onerror = ok; sound.load(); });
  const again = new Image(); again.src = at + '?' + Date.now(); await again.decode().catch(() => {}); img.src = again.src; sound.play();
};</script>'''


def one(folder, title=None, lang='en'):
    """
    One thing by itself: every step in order, or what gallery.json tells, a list of {title, words, files: [...], film?, sound?, button?}.
    A film with its sound gets one button that starts both at once: a sound judged apart from its picture is not judged.
    """
    import shutil
    folder = Path(folder)
    title, told, body = title or folder.resolve().name, folder / 'gallery.json', []
    if told.exists():
        for n, s in enumerate(json.loads(told.read_text(encoding='utf-8'))):
            for f in [*s.get('files', ()), *(s[k] for k in ('film', 'sound') if k in s)]:
                if not (folder / f).exists(): raise SystemExit(f'gallery.json: there is no {folder / f}')
            film = f'<div class="film"><img src="{esc(s["film"])}" alt="{esc(s["title"])}">' + (f'<p class="set"><button type="button" data-sound="{esc(s["sound"])}">{esc(s.get("button", "Play with its sound"))}</button></p>' if 'sound' in s else '') + '</div>' if 'film' in s else ''
            files = ''.join(f'<figure>{f"""<audio controls preload="none" src="{esc(f)}"></audio>""" if f.endswith(SOUNDS) else f"""<a href="{esc(f)}"><img loading="lazy" src="{esc(f)}" alt="{esc(s["title"])}"></a>"""}</figure>' for f in s.get('files', ()))
            body.append(f'<section class="thing" id="s{n}"><h2>{esc(s["title"])}</h2><p>{esc(s.get("words", ""))}</p>{film}<div class="shots">{files}</div></section>')
    else: body = [f'<section class="thing"><div class="shots">{"".join(_shots(folder, folder))}</div></section>']
    shutil.copyfile(VENDOR / 'archivo' / 'archivo-latin.woff2', folder / 'gallery-letters.woff2')
    out = folder / 'index.html'
    out.write_text(f'<!doctype html><html lang="{esc(lang)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(title)}</title><style>{_css()}</style></head><body><header><h1>{esc(title)}</h1></header><main>{"".join(body)}</main>{PLAY}</body></html>', encoding='utf-8')
    return out
