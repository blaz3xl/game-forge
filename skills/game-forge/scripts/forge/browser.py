"""
ChatGPT or Gemini, in the browser the user has open, through that browser's own remote debugging: it opens a temporary chat in a tab of its
own, attaches the reference, writes the order, sends it, waits for the picture, keeps it whole and closes the tab.

ChatGPT does not paint in temporary chats. With the user's own yes to a normal one it uses ONE, that it began itself and whose address it
keeps (Chat): it writes in no other, and deletes that one and no other when it is full.

The user switches debugging on in their browser, and the browser asks them again when the program connects. What connects to a browser in
that way could reach all of it; so what this one may do is written here as a short list, and everything else is refused by the code:
only the commands of MAY, only tabs it opened itself, only the two addresses of SITES, looked at again before every action. It signs in
nowhere, answers no human check, presses nothing that leads to a payment, does not go round a limit, and does not hide that it is a program.
"""
import base64
import hashlib
import io
import json
import os
import platform
import queue
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

from .painters import paused, rest

HERE = Path(__file__).resolve().parent
MAY = {'Target.createTarget', 'Target.getTargetInfo', 'Target.attachToTarget', 'Target.closeTarget', 'Page.enable', 'Page.bringToFront', 'Page.getResourceTree', 'Page.getResourceContent', 'Runtime.evaluate', 'DOM.setFileInputFiles', 'Input.insertText'}
LABELS = {'sendLabel': r'^(send|enviar)( (prompt|message|mensaje|petici[oó]n|indicaci[oó]n))?$', 'stopLabel': r'^(stop|detener|parar)\b', 'loginLabel': r'^(log in|sign in|iniciar sesi[oó]n|inicia sesi[oó]n|acceder)$',
          'buy': r'upgrade|subscri|\bbuy\b|purchase|\bpay\b|payment|billing|checkout|pricing|\bplans?\b|\bcredits?\b|free trial|\bplus\b|\bpro\b|\bultra\b|mejorar|suscri|comprar|pagar|facturaci|precios|cr[eé]ditos|prueba gratis',
          'limit': [r"(you|you['’]ve|you have|has|hemos|se ha|ha)\b[^.\n]{0,20}\b(hit|reached|exceeded|alcanzado|llegado|superado)\b[^.\n]{0,80}(limit|l[ií]mite|quota|cuota)", r'(limit|l[ií]mite)[^.\n]{0,60}(reset|restable|renew|renueva|renovar)',
                    r'(image|images|imagen|im[aá]genes)[^.\n]{0,50}\b(limit|l[ií]mite|quota|cuota)\b', r"(can['’]?t|cannot|unable to|no puedo|no se pueden)[^.\n]{0,60}(more|m[aá]s)[^.\n]{0,40}(image|im[aá]gen)[^.\n]{0,100}(today|until|tomorrow|hoy|hasta|ma[ñn]ana)", r'too many requests|demasiadas solicitudes'],
          'refused': [r"(image|picture)s?\b[^.\n]{0,60}(unavailable|not available|isn['’]t available|not supported|disabled)[^.\n]{0,60}temporary chat", r"temporary chats?\b[^.\n]{0,80}(can['’]?t|cannot|don['’]t|doesn['’]t|\bnot\b|unavailable)[^.\n]{0,60}(image|picture)", r"(can['’]?t|cannot|unable to|not able to)[^.\n]{0,60}(image|picture)s?\b[^.\n]{0,60}temporary chat",
                      r'im[aá]gen(es)?\b[^.\n]{0,60}(no (est[aá]n?|se encuentran?)[^.\n]{0,15}disponible|desactivad)[^.\n]{0,60}(chat|conversaci[oó]n)(e?s)? temporal', r'(chat|conversaci[oó]n)(e?s)? temporal(es)?\b[^.\n]{0,80}\bno\b[^.\n]{0,60}im[aá]gen', r'no (puedo|es posible|se pueden?)[^.\n]{0,60}im[aá]gen[^.\n]{0,60}(chat|conversaci[oó]n)(e?s)? temporal']}
SITES = {
    'chatgpt': {**LABELS, 'name': 'ChatGPT', 'origin': 'https://chatgpt.com', 'start': 'https://chatgpt.com/?temporary-chat=true', 'normal': 'https://chatgpt.com/', 'tempParam': 'temporary-chat',
                'editor': '#prompt-textarea[contenteditable=true], .ProseMirror[contenteditable=true], textarea#prompt-textarea', 'send': '[data-testid="send-button"], #composer-submit-button[data-testid*="send"]', 'stop': '[data-testid="stop-button"]',
                'user': '[data-message-author-role="user"], [data-turn="user"]', 'login': '[data-testid="login-button"]', 'doors': ['auth.openai.com', 'auth0.openai.com'],
                # the one long chat: what the page says when it is full or is not there, and the three things pressed to delete it
                'full': [r'conversation[^.\n]{0,30}too long|maximum length[^.\n]{0,30}conversation|(length limit|max(imum)? length)[^.\n]{0,40}(chat|conversation)', r'conversaci[oó]n[^.\n]{0,30}demasiado larga|(longitud|duraci[oó]n) m[aá]xima[^.\n]{0,30}(conversaci[oó]n|chat)|l[ií]mite de longitud[^.\n]{0,40}(conversaci[oó]n|chat)'],
                'gone': [r'unable to load conversation|conversation[^.\n]{0,40}not found|no se (ha )?(pod(ido|[ií]a)|puede|pudo) (cargar|encontrar)[^.\n]{0,20}conversaci[oó]n'],
                'more': '[data-testid="conversation-options-button"]', 'moreLabel': r'^(open )?conversation options$|^(abrir )?opciones de (la )?conversaci[oó]n$',
                'remove': '[data-testid="delete-chat-menu-item"]', 'removeLabel': r'^(delete|eliminar|borrar)( (chat|conversation|el chat|la conversaci[oó]n))?$',
                'sure': '[data-testid="delete-conversation-confirm-button"]', 'sureAbout': r'(delete|eliminar|borrar)[^?\n]{0,40}(chat|conversation|conversaci[oó]n)'},
    'gemini': {**LABELS, 'name': 'Gemini', 'origin': 'https://gemini.google.com', 'start': 'https://gemini.google.com/app', 'temp': 'button[data-test-id="temp-chat-button"]', 'tempLabel': r'temporary chat|(chat|conversaci[oó]n) temporal',
               'editor': 'rich-textarea [contenteditable=true], .ql-editor[contenteditable=true]', 'send': 'button.send-button:not(.stop)', 'stop': 'button.send-button.stop',
               'user': 'user-query', 'login': 'a[href*="accounts.google.com/ServiceLogin"]', 'doors': ['accounts.google.com']},
}
ASK = 'Make ONE picture, and answer with nothing but the picture. '                     # a chat may answer with words to what is only a description
LEAST = 512                                                                         # a picture smaller than this is a preview or an ornament
SHOWN = 160                                                                         # and one shown narrower than this is what we attached, or an icon
WAIT = {'allow': 900, 'load': 60, 'attach': 90, 'start': 60, 'picture': 600, 'quiet': 90, 'still': 8, 'user': 600, 'beat': 2.}
CHAT = {'most': 25, 'slow': 3, 'first': 3}                                          # the one chat is full: so many pictures, or one takes so many times what the first ones took
ONLY = 'Only the picture attached to THIS message counts; forget the earlier ones. '  # a long chat remembers


class Stop(Exception):
    """Something only the user or time can mend: nothing more is sent, neither this picture nor the next."""


class Limit(Stop): pass


class Refused(Stop):
    """The service does not paint in temporary chats. Normal ones are another thing to ask the user, never a way out taken from here."""


class Full(Exception):
    """The page says that the chat is too long."""


class Lost(Exception):
    """A step was not found on the page. Nothing was pressed blindly; this picture goes another way."""
    def __init__(self, step, more=''): super().__init__(step + (f': {more}' if more else '')); self.step = step


class Moved(Exception):
    """The tab is at the service, but no longer at the chat it has to be in. Not a Lost: no step may take it for its own and go on."""
    step = 'the chat'
    def __init__(self): super().__init__('the tab is not where it was, so nothing was done there')


# --- which browsers, and whether their switch is on ----------------------------------------------------------------------------------
def wsl(): return 'microsoft' in platform.uname().release.lower()


FOLDERS = {
    'Windows': {'Chrome': ['Google/Chrome/User Data'], 'Brave': ['BraveSoftware/Brave-Browser/User Data'], 'Edge': ['Microsoft/Edge/User Data']},
    'Darwin': {'Chrome': ['Google/Chrome'], 'Brave': ['BraveSoftware/Brave-Browser'], 'Edge': ['Microsoft Edge']},
    'Linux': {'Chrome': ['.config/google-chrome', '.var/app/com.google.Chrome/config/google-chrome'], 'Brave': ['.config/BraveSoftware/Brave-Browser', '.var/app/com.brave.Browser/config/BraveSoftware/Brave-Browser', 'snap/brave/current/.config/BraveSoftware/Brave-Browser'], 'Edge': ['.config/microsoft-edge']},
}
PAGES = {'Chrome': 'chrome://inspect/#remote-debugging', 'Brave': 'brave://inspect/#remote-debugging', 'Edge': 'edge://inspect/#remote-debugging'}


def _shell(): return shutil.which('powershell.exe') or '/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe'


def _windows(command):
    """One short question to the Windows that holds this WSL. Empty if it does not answer."""
    try: r = subprocess.run([_shell(), '-NoProfile', '-Command', '[Console]::OutputEncoding=[Text.Encoding]::UTF8; ' + command], capture_output=True, cwd='/mnt/c', timeout=30, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired): return ''
    return r.stdout.decode('utf-8', 'replace').strip()


def _path(way, p): return subprocess.run(['wslpath', way, str(p)], capture_output=True, text=True, check=True).stdout.strip()


def look():
    """[{browser, folder, port, via}]: the browsers of this computer, and the port of those that left one written. It connects to none."""
    out, places = [], []
    if wsl():
        home = _windows("[Environment]::GetFolderPath('LocalApplicationData')")
        if home: places.append((Path(_path('-u', home)), 'Windows', 'bridge'))
        places.append((Path.home(), 'Linux', 'direct'))
    elif platform.system() == 'Windows': places.append((Path(os.environ.get('LOCALAPPDATA', str(Path.home() / 'AppData' / 'Local'))), 'Windows', 'direct'))
    elif platform.system() == 'Darwin': places.append((Path.home() / 'Library' / 'Application Support', 'Darwin', 'direct'))
    else: places.append((Path.home(), 'Linux', 'direct'))
    for root, system, via in places:
        for name, folders in FOLDERS[system].items():
            for f in folders:
                if (root / f).is_dir(): out.append({'browser': name, 'folder': root / f, 'via': via, 'port': port_of(root / f)})
    return out


def port_of(folder):
    """What the browser wrote when its switch was turned on: a port and a path. None if it is off."""
    try: port, path = (folder / 'DevToolsActivePort').read_text(encoding='utf-8').split()[:2]
    except (OSError, ValueError): return None
    return (int(port), path) if port.isdigit() and path.startswith('/devtools/browser') else None


def answers(row):
    """Is somebody there? It knocks at the port without speaking: the browser does not ask the user anything for that."""
    if not row['port']: return False
    port = row['port'][0]
    if row['via'] == 'bridge': return _windows(f"$c = New-Object Net.Sockets.TcpClient; try {{ $c.Connect('127.0.0.1', {port}); 'yes' }} catch {{ 'no' }}") == 'yes'
    with socket.socket() as s: s.settimeout(1); return s.connect_ex(('127.0.0.1', port)) == 0


# --- the line to the browser ---------------------------------------------------------------------------------------------------------
class Direct:
    """A WebSocket client, no more than what this needs: text, whole or in pieces, ping and close."""
    def __init__(self, port, path, wait):
        self.s = socket.create_connection(('127.0.0.1', port), 10); self.rest, self.lock = b'', threading.Lock()
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall(f'GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n'.encode())
        self.s.settimeout(wait)                                                     # until the user presses Allow
        try:
            while b'\r\n\r\n' not in self.rest:
                got = self.s.recv(4096)
                if not got or len(self.rest) > 65536: raise ConnectionError('the browser closed the door')
                self.rest += got
        except (socket.timeout, TimeoutError): self.s.close(); raise ConnectionError('nobody pressed Allow')
        head, _, self.rest = self.rest.partition(b'\r\n\r\n')
        want = base64.b64encode(hashlib.sha1((key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest()).decode()
        lines = head.decode('latin-1').split('\r\n'); told = {k.strip().lower(): v.strip() for k, _, v in (x.partition(':') for x in lines[1:])}
        if ' 101' not in lines[0] or told.get('sec-websocket-accept') != want: self.s.close(); raise ConnectionError('the browser said no: ' + lines[0][:80])
        self.s.settimeout(None)

    def _read(self, n):
        while len(self.rest) < n:
            got = self.s.recv(1 << 20)
            if not got: raise ConnectionError('closed')
            self.rest += got
        out, self.rest = self.rest[:n], self.rest[n:]
        return out

    def _frame(self, code, data):
        n, mask = len(data), os.urandom(4)
        size = bytes([128 | n]) if n < 126 else b'\xfe' + struct.pack('>H', n) if n < 65536 else b'\xff' + struct.pack('>Q', n)
        body = (int.from_bytes(data, 'little') ^ int.from_bytes((mask * (n // 4 + 1))[:n], 'little')).to_bytes(n, 'little') if n else b''
        with self.lock: self.s.sendall(bytes([128 | code]) + size + mask + body)

    def put(self, text): self._frame(1, text.encode())

    def get(self):
        whole = []
        while True:
            a, b = self._read(2); n = b & 127
            if n == 126: n = struct.unpack('>H', self._read(2))[0]
            elif n == 127: n = struct.unpack('>Q', self._read(8))[0]
            mask = self._read(4) if b & 128 else None
            data = self._read(n)
            if mask: data = bytes(x ^ mask[i % 4] for i, x in enumerate(data))
            code = a & 15
            if code == 8: return None
            if code == 9: self._frame(10, data); continue
            if code == 10: continue
            whole.append(data)
            if a & 128: return b''.join(whole).decode('utf-8')

    def close(self):
        try: self._frame(8, b'\x03\xe8')
        except OSError: pass
        try: self.s.shutdown(socket.SHUT_RDWR)
        except OSError: pass
        self.s.close()


class Bridge:
    """The same through PowerShell, for a browser of Windows seen from WSL."""
    def __init__(self, port_file, wait):
        self.p = subprocess.Popen([_shell(), '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', _path('-w', HERE / 'bridge.ps1'), '-PortFile', _path('-w', port_file)], cwd='/mnt/c', stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        clock = threading.Timer(wait, self.p.kill); clock.start()
        try: hello = self.p.stdout.readline()
        finally: clock.cancel()
        if b'"joined"' not in hello: self.p.kill(); raise ConnectionError('the browser said no, or nobody pressed Allow')

    def put(self, text): self.p.stdin.write(text.encode() + b'\n'); self.p.stdin.flush()

    def get(self): line = self.p.stdout.readline(); return line.decode('utf-8') if line else None

    def close(self):
        try: self.p.stdin.close(); self.p.wait(5)
        except (OSError, subprocess.TimeoutExpired): self.p.kill()


class Browser:
    """One connection, held open for a whole batch. call() is the only way through, and it refuses whatever is not its own business."""
    def __init__(self, line):
        self.line, self.n, self.mine, self.inbox = line, 0, {}, queue.Queue()       # mine: {tab: (service, session)}
        self.normal = False                                                         # normal chats, only after the user's own yes to them
        self.own, self.pins = set(), {}                                             # the address of the chat it began; {tab: the path it has to be at}
        threading.Thread(target=self._ears, daemon=True).start()

    def _ears(self):
        try:
            while (text := self.line.get()) is not None: self.inbox.put(text)
        except (OSError, ValueError, ConnectionError): pass
        self.inbox.put(None)

    def call(self, method, params=None, tab=None, wait=60):
        params = dict(params or {})
        if method not in MAY: raise PermissionError(f'{method} is not among what this program may do')
        if method == 'Target.createTarget':
            if params.get('url') not in {s['start'] for s in SITES.values()} | ({s['normal'] for s in SITES.values() if 'normal' in s} | self.own if self.normal else set()): raise PermissionError('only the two services may be opened')
        elif method.startswith('Target.'):
            if params.get('targetId') not in self.mine: raise PermissionError('that tab was not opened by this program')
        else:
            if tab not in self.mine: raise PermissionError('that tab was not opened by this program')
            self.at_home(tab)                                                       # looked at again before every action
        self.n += 1
        row = {'id': self.n, 'method': method, 'params': params}
        if tab: row['sessionId'] = self.mine[tab][1]
        try: self.line.put(json.dumps(row))
        except (OSError, ValueError): raise Stop('the browser closed the connection')
        end = time.time() + wait
        while True:
            try: text = self.inbox.get(timeout=max(.01, end - time.time()))
            except queue.Empty: raise Lost('answer of the browser', method)
            if text is None: self.inbox.put(None); raise Stop('the browser closed the connection')
            got = json.loads(text)
            if got.get('id') != row['id']: continue
            if 'error' in got: raise Lost('command of the browser', f"{method}: {str(got['error'].get('message', ''))[:120]}")
            return got.get('result', {})

    def address(self, tab): return self.call('Target.getTargetInfo', {'targetId': tab})['targetInfo'].get('url', '')

    def at_home(self, tab):
        u = urlsplit(self.address(tab)); site = SITES[self.mine[tab][0]]
        if f'{u.scheme}://{u.netloc}' != site['origin']: raise Away(u.hostname or '', site)
        if tab in self.pins and not re.fullmatch(self.pins[tab], u.path): raise Moved()

    def open(self, service, normal=False, chat=''):
        tab = self.call('Target.createTarget', {'url': chat or SITES[service]['normal' if normal else 'start']})['targetId']
        self.mine[tab] = (service, None)
        self.mine[tab] = (service, self.call('Target.attachToTarget', {'targetId': tab, 'flatten': True})['sessionId'])
        return tab

    def shut(self, tab):
        if tab not in self.mine: return
        try: self.call('Target.closeTarget', {'targetId': tab}, wait=10)
        except (Lost, Stop, OSError): pass
        self.mine.pop(tab, None); self.pins.pop(tab, None)

    def run(self, tab, code, value=True, wait=60):
        r = self.call('Runtime.evaluate', {'expression': code, 'awaitPromise': True, 'returnByValue': value, 'userGesture': True}, tab, wait)
        if 'exceptionDetails' in r: raise Lost('reading the page', str(r['exceptionDetails'].get('text', ''))[:80])
        return r['result'].get('value') if value else r['result']

    def eyes(self, tab, what='look', order='', chat=None, mark=''):
        site = {**{k: v for k, v in SITES[self.mine[tab][0]].items() if k not in ('start', 'normal', 'doors', 'name')}, 'order': order, 'chat': chat, 'mark': mark}
        got = self.run(tab, f"/*forge:{what}*/({(HERE / 'eyes.js').read_text(encoding='utf-8').strip()})({json.dumps(site)}, {json.dumps(what)})") or {}
        if got.get('away'): raise Away('', SITES[self.mine[tab][0]])
        return got

    def close(self):
        for tab in list(self.mine): self.shut(tab)
        self.line.close()


class Away(Exception):
    """The tab is no longer at the service. door = it went to where one signs in."""
    def __init__(self, host, site): super().__init__(host); self.host, self.door = host, host in site['doors']


def connect(row, say=print):
    say(f"{row['browser']} asks now whether to allow remote debugging: the user has to press Allow (waiting up to {WAIT['allow'] // 60} minutes)")
    try: line = Bridge(row['folder'] / 'DevToolsActivePort', WAIT['allow']) if row['via'] == 'bridge' else Direct(*row['port'], WAIT['allow'])
    except (OSError, ConnectionError) as e: raise Stop(f"{row['browser']}: {e}")
    return Browser(line)


class _Folder:
    def __init__(self, folder, files): self.folder, self.files = folder, files
    def __enter__(self): return self.files
    def __exit__(self, *a): self.folder.cleanup()


# --- the one long chat ---------------------------------------------------------------------------------------------------------------
class Chat:
    """
    The one normal chat that this program began: its address, kept beside painter.json, and how it has gone. An address that was not written
    here, by this computer for this folder, is nobody's: it is neither opened nor deleted.
    """
    def __init__(self, forge, service='chatgpt'):
        self.p, self.key, self.site = forge.at / f'{service}-chat.json', seal(forge), SITES[service]
        try: row = json.loads(self.p.read_text(encoding='utf-8'))
        except (OSError, ValueError): row = {}
        good = self.ours(str(row.get('url', ''))) and row.get('seal') == self._seal(row['url'])
        self.row = row if good else {}

    def ours(self, url): return bool(re.fullmatch(re.escape(self.site['origin']) + r'/c/[\w-]+', url))
    def _seal(self, url): return hashlib.sha256(f'{self.key}|{url}'.encode()).hexdigest()[:16]
    @property
    def url(self): return self.row.get('url', '')
    def save(self): self.p.write_text(json.dumps(self.row) + '\n', encoding='utf-8')
    def begin(self, url): self.row = {'url': url, 'seal': self._seal(url), 'sent': 1, 'times': []}; self.save()
    def forget(self): self.row = {}; self.p.unlink(missing_ok=True)

    def took(self, seconds):
        """Notes how long a picture took. Returns why the chat is full now, or nothing."""
        if not self.url: return ''
        first = self.row['times']
        slow = len(first) >= CHAT['first'] and seconds > CHAT['slow'] * sum(first) / len(first)
        if len(first) < CHAT['first']: first.append(round(seconds, 2))
        self.save()
        return 'it has grown slow' if slow else f"it holds {CHAT['most']} pictures" if self.row['sent'] >= CHAT['most'] else ''


# --- one picture ---------------------------------------------------------------------------------------------------------------------
class Hand:
    """One order in one temporary chat of one service, or in the one chat that is this program's own."""
    def __init__(self, browser, service, say=print, normal=False, chat=None):
        self.b, self.service, self.site, self.say, self.tab, self.normal, self.text, self.before = browser, service, SITES[service], say, None, normal, '', set()
        self.chat, self.sent = chat if normal else None, False
        if self.chat and self.chat.url: self.b.own.add(self.chat.url)

    def _state(self):
        """What the page shows, with the three things that are not ours to solve told apart: signing in, a human check, a limit."""
        try: s = self.b.eyes(self.tab, order=self.text, mark=ONLY if self.chat else '')
        except Away as a: return {'login': True} if a.door else {'away': a.host or 'another address'}
        except Lost: return {}                                                      # the page was changing under us: look again
        return s

    def _until(self, fine, wait, step):
        """Looks until fine(state). Signing in, a human check or a window are left to the user, and waited for. A limit ends everything."""
        end, told, mine = time.time() + wait, '', 0
        while True:
            s = self._state()
            if s.get('refused') and not self.normal: raise Refused(f"{self.site['name']} does not paint in temporary chats: «{s['refused']}»")
            if self.chat and s.get('full'): raise Full(s['full'])
            if s.get('limit'): raise Limit(s['limit'])
            if s.get('away') and s['away'] != 'another address': raise Stop(f"the tab went to {s['away']}, which is not {self.site['name']}: nothing was done there")
            need = 'sign in' if s.get('login') else 'answer the human check' if s.get('human') else 'close the window that is open on that page' if s.get('window') else ''
            if need:
                self.helped = True
                if told != need: told, mine = need, time.time() + WAIT['user']; self.say(f"LOOK {self.site['name']}: the user has to {need}, in the tab that was just opened. This program does not do it. Waiting up to {max(1, WAIT['user'] // 60)} minutes")
                if time.time() > mine: raise Stop(f"{self.site['name']} still asks to {need}: when that is done, run the same command again")
                end = time.time() + wait
            elif 'editor' in s and fine(s): return s
            elif time.time() > end: raise Lost(step)
            time.sleep(WAIT['beat'])

    def paint(self, text, refs=()):
        """Returns the bytes of the picture as the service gave them. Whatever happens, its tab is closed."""
        text, self.refs, why = ' '.join(text.split()), refs, f"{self.site['name']} keeps asking for the user"
        for _ in range(3):
            self.helped, self.sent, url = False, False, self.chat.url if self.chat else ''
            self.text = f"{ONLY}Request {self.chat.row.get('sent', 0) + 1} of this chat. {text}" if self.chat else text     # no two alike in one chat
            try:
                self.tab = self.b.open(self.service, self.normal, url)
                if url and not self._back(url): continue
                if self.chat: self._stay(urlsplit(url or self.site['normal']).path)
                s = self._until(lambda s: s.get('loaded') and s.get('editor'), WAIT['load'], 'where one writes')
                if self.helped: continue                                            # the user signed in or solved something: begin clean
                with self._copies(refs) as files: return self._order(s, self.text, files)
            except Moved:
                if self.sent: raise                                                 # the order went: it is not sent twice
                why = f"the tab does not stay in its chat at {self.site['name']}: nothing was sent"
            except Full:
                if not (self.chat and self.chat.url): raise Lost('the chat', 'the page says that a new one is too long already')
                self._drop('the page says it is too long')
            except Away as a: raise Stop(f"the tab left {self.site['name']}{' to sign in' if a.door else ''}: nothing more was done")
            finally:
                self._remember()
                self.b.shut(self.tab)
        raise Stop(why)

    def _stay(self, path):
        """From here on nothing is done in this tab unless it is at this path."""
        self.path, self.b.pins[self.tab] = path, re.escape(path)

    def _at(self): return re.split(r'[?#]', self.b.address(self.tab))[0]

    def _back(self, url):
        """Is the chat it began still there? If not, or if that cannot be seen, it is forgotten and a new one begins."""
        here = lambda: self._at() == url
        try:
            s = self._until(lambda s: s.get('loaded') and (s.get('ours') or s.get('gone') or not here()), WAIT['load'], 'the chat it began')
            if self.helped: return False
            if s.get('ours') and not s.get('gone') and here(): return True
            self.say(f"the chat this program began is not there any more (deleted?): a new one begins")
        except Lost: self.say(f'LOOK the chat this program began could not be seen again: a new one begins. If it is still in the history, the user deletes it by hand: {url}')
        self.chat.forget(); self.b.shut(self.tab)
        return False

    def _remember(self):
        """Writes down the address of the chat that has just begun: only while the page there shows the order that this program sent."""
        if not (self.chat and self.sent and not self.chat.url and self.tab in self.b.mine): return
        try:
            url = self._at()
            if self.chat.ours(url) and self.b.eyes(self.tab, order=self.text)['asked'] and self._at() == url:
                self.chat.begin(url); self.b.own.add(url); self._stay(urlsplit(url).path)
        except (Lost, Moved, Stop, Away, KeyError): pass

    def _drop(self, why):
        """Deletes the chat it began and no other: the tab at that very address, looked at again before each press. If in doubt, nothing."""
        url = self.chat.url; path = urlsplit(url).path
        try:
            self._stay(path)
            if self._at() != url: raise Moved()
            for what in ('more', 'remove', 'sure'): self._press(what, chat=path)
            end = time.time() + WAIT['load']
            while self._at() == url:
                if time.time() > end: raise Lost('deleting', 'the chat is still shown')
                time.sleep(WAIT['beat'])
            self.say(f'the chat of this program was full ({why}): it was deleted, and a new one begins')
        except (Lost, Moved, Stop, Away): self.say(f'LOOK the chat of this program is full ({why}) and it could not be surely deleted: a new one begins, and the user deletes the old one by hand: {url}')
        self.chat.forget(); self.b.shut(self.tab)

    def _press(self, what, tries=5, chat=None):
        for _ in range(tries):
            did = self.b.eyes(self.tab, what, chat=chat)['did']
            if did == 'pressed': return True
            if did == 'moved': raise Moved()
            if did == 'money': raise Lost(what, 'what is in its place leads to a payment; it was not pressed')
            time.sleep(WAIT['beat'])
        raise Lost(what, {'missing': 'it is not on the page', 'off': 'it stays off', 'covered': 'something covers it', 'many': 'there is more than one'}[did])

    def _copies(self, refs):
        """The references under names that say nothing, in a folder of their own that the browser can read and that goes away at the end."""
        root = _path('-u', _windows('[IO.Path]::GetTempPath()')) if refs and isinstance(self.b.line, Bridge) else None
        d = tempfile.TemporaryDirectory(dir=root, prefix='forge-', **({'ignore_cleanup_errors': True} if sys.version_info >= (3, 10) else {}))
        files = [shutil.copyfile(r, Path(d.name) / f'reference-{i}{Path(r).suffix}') for i, r in enumerate(refs, 1)]
        return _Folder(d, [_path('-w', f) if root else str(f) for f in files])

    def _order(self, s, text, files):
        if self.normal: pass
        elif not s['temporary'] and not self.site.get('tempParam'):
            self._press('temporary')
            try: self._until(lambda s: s.get('temporary') and s.get('editor'), 15, 'temporary chat')
            except Lost: raise Lost('temporary chat', 'it could not be seen to be on, so nothing was sent')
        elif not s['temporary']: raise Lost('temporary chat', 'the page did not keep it on, so nothing was sent')
        self.b.call('Page.bringToFront', {}, self.tab)
        if files: self._attach(files)
        self._press('focus'); self.b.call('Input.insertText', {'text': text}, self.tab)
        bare = lambda x: re.sub('[\\s\u200b\ufeff]+', '', x or '')
        try: s = self._until(lambda s: bare(s.get('text')) == bare(text), 15, 'writing the order')
        except Lost: raise Lost('writing the order', 'what the box holds is not the order, so it was not sent')
        if not s['temporary'] and not self.normal: raise Lost('temporary chat', 'it went off, so nothing was sent')
        self.before = set(s['there'])                                               # pictures that were there before asking are not the answer
        if self.chat and self.chat.url: self.chat.row['sent'] += 1; self.chat.save()
        begun = time.time()
        self._send()
        data = self._picture()
        self._remember()
        if self.chat and (why := self.chat.took(time.time() - begun)): self._drop(why)
        return data

    def _attach(self, files):
        before = self._until(lambda s: s.get('files'), 15, 'where a picture is attached')
        box = self.b.run(self.tab, "/*forge:box*/(()=>{const l=[...document.querySelectorAll('input[type=file]')].filter(i=>!i.disabled&&(!i.accept||/image/.test(i.accept)));return l.find(i=>/^image/.test(i.accept))||l[0]||null})()", value=False)
        if 'objectId' not in box: raise Lost('where a picture is attached')
        self.b.call('DOM.setFileInputFiles', {'files': files, 'objectId': box['objectId']}, self.tab)
        try: self._until(lambda s: s['previews'] > before['previews'] and not s['loading'], WAIT['attach'], 'the attached picture')
        except Lost: raise Lost('the attached picture', 'it was not seen to arrive, so the order was not sent without it')

    def _send(self):
        """Once. It is pressed again only while the order is still in the box and nothing has begun: a picture on its way up holds it back."""
        end, pressed = time.time() + WAIT['start'], False
        while time.time() < end:
            s = self._until(lambda s: 'editor' in s, WAIT['start'], 'send')
            if s['asked'] or s['busy'] or pressed and not s['text'].strip(): return
            if s['text'].strip():
                new = self.chat and not self.chat.url
                pressed = self.sent = self._press('send', chat=self.path if self.chat else None)
                if new: self.b.pins[self.tab] = rf"{re.escape(self.path)}|/c/[\w-]+"   # the chat gets its address now
            time.sleep(WAIT['beat'])
        raise Lost('send', 'it was pressed and nothing began')

    def _picture(self):
        """Waits for the picture itself: large, loaded, the service at rest, and the same one for a while."""
        end, quiet, one, found = time.time() + WAIT['picture'], time.time(), (None, 0), False
        while time.time() < end:
            s = self._until(lambda s: 'pictures' in s, WAIT['load'], 'the answer')
            found |= s['asked']
            self._remember()
            good = [p for p in s['pictures'] if max(p['w'], p['h']) >= LEAST and min(p['w'], p['h']) >= LEAST / 2 and p['shown'] >= SHOWN and p['src'] not in self.before]
            if good:
                best = max(p['w'] * p['h'] for p in good); p = [p for p in good if p['w'] * p['h'] == best][-1]
                if p['src'] != one[0]: one = (p['src'], time.time())
                if p['whole'] and not s['busy'] and time.time() - one[1] >= WAIT['still']: return self._kept(p)
            if s['busy'] or good: quiet = time.time()
            elif time.time() - quiet > WAIT['quiet'] and not found: raise Lost('the order among what the page shows', 'so its answer cannot be told from the rest')
            elif time.time() - quiet > WAIT['quiet']: raise Lost('the picture', f"the service answered without one: {s['said'] or '(nothing)'}")
            time.sleep(WAIT['beat'])
        raise Lost('the picture', 'it did not come in time')

    def _kept(self, p):
        """The picture is painted already: fetching it again costs nothing, so what arrives in halves is asked for three times."""
        for n in range(3):
            try: return self._keep(p)
            except Lost as e:
                if n == 2 or e.step != 'keeping the picture': raise
                time.sleep(WAIT['beat'])

    def _keep(self, p):
        data = None
        if p['src'].startswith('https:') or p['src'].startswith('http:'):           # as it came over the wire, of this tab only
            try:
                self.b.call('Page.enable', {}, self.tab); tree, frames = [self.b.call('Page.getResourceTree', {}, self.tab)['frameTree']], []
                while tree:
                    t = tree.pop(); tree += t.get('childFrames', []); frames += [t['frame']['id'] for r in t.get('resources', []) if r['url'] == p['src']]
                if frames: r = self.b.call('Page.getResourceContent', {'frameId': frames[-1], 'url': p['src']}, self.tab, 120); data = base64.b64decode(r['content']) if r.get('base64Encoded') else None
            except Lost: pass
        if not data:
            got = self.b.run(self.tab, f"/*forge:keep*/(async()=>{{try{{const b=await(await fetch({json.dumps(p['src'])})).blob();return await new Promise(r=>{{const f=new FileReader();f.onload=()=>r(f.result);f.readAsDataURL(b)}})}}catch{{return ''}}}})()", wait=120)
            data = base64.b64decode(got.partition(',')[2]) if got else b''
        from PIL import Image
        try: im = Image.open(io.BytesIO(data)); im.load()
        except Exception: raise Lost('keeping the picture', 'what was kept is not a whole picture')
        if im.size != (p['w'], p['h']): raise Lost('keeping the picture', f"it measures {im.size[0]} x {im.size[1]} and the page shows {p['w']} x {p['h']}")
        for r in self.refs:
            with Image.open(r) as old:
                if old.size == im.size and old.convert('RGB').tobytes() == im.convert('RGB').tobytes(): raise Lost('the picture', 'what was found is the reference that was attached')
        return data


NO_TEMPORARY = 'Normal chats are another question, that the user answers apart (forge.py browser --ask --service chatgpt; then painter ... --normal-chats "their words"): do not switch to them by yourself. With a ChatGPT plan, Codex paints with the same account and without the browser (forge.py painter codex); or go on together or by hand'


def join(wanted, say=print):
    """(the browser agreed, or the one whose switch was turned on last, joined once; its name)."""
    row = choose(look(), wanted)
    if not row: raise SystemExit('no browser with remote debugging switched on: forge.py browser says how')
    try: return connect(row, say), row['browser']
    except Stop as e: raise SystemExit(f'{e}. Nothing was sent')


def normal_chats(agreed): return bool(agreed.get('normal_chats')) and 'normal' in SITES[agreed['service']]


# --- a batch -------------------------------------------------------------------------------------------------------------------------
def seal(forge):
    """Ties a yes to this folder of this computer: a painter.json that came with somebody else's repository is not this user's word."""
    return hashlib.sha256(f'{platform.node()}|{Path.home()}|{forge.at.resolve()}'.encode()).hexdigest()[:16]


def note(forge, service, where, step, lang=''):
    """What failed, so that it can be mended: the step and nothing of what the page or the account said."""
    with (forge.at / 'browser-notes.jsonl').open('a', encoding='utf-8') as f: f.write(json.dumps({'when': time.strftime('%Y-%m-%d %H:%M'), 'service': service, 'browser': where, 'step': step}) + '\n')


def choose(rows, wanted=''):
    """The browser to use: the one agreed, or else the one whose switch was turned on last."""
    good = [r for r in rows if r['port'] and (not wanted or r['browser'].lower() == wanted.lower())]
    return next((r for r in sorted(good, key=lambda r: -(r['folder'] / 'DevToolsActivePort').stat().st_mtime) if answers(r)), None)


def work(forge, agreed, jobs, make, keep, say=print, browser=None):
    """
    jobs: [(thing, sheet)]. make(thing, sheet) -> (order, references), asked for when its turn comes, because one sheet is painted from
    another. keep(thing, sheet, bytes) puts it in its place. One connection for all; two that fail one after the other end it.
    Returns (painted, left, why it ended).
    """
    service = agreed['service']
    if agreed.get('seal') != seal(forge): raise SystemExit('the yes in painter.json was not given here: ask the user (forge.py browser --ask) and write it down again')
    if why := paused(forge, service): raise SystemExit(why)
    where = agreed.get('browser', '')
    if browser is None: browser, where = join(where, say)
    browser.normal = normal = normal_chats(agreed)
    chat = Chat(forge, service) if normal else None
    done, left, bad, why = [], list(jobs), 0, ''
    try:
        while left:
            id_, sheet = left[0]
            try: text, refs = make(id_, sheet)
            except (SystemExit, OSError) as e: say(f'  LOOK {id_} {sheet}: {e}'); left.pop(0); continue     # a missing reference must not end the turn of the rest: the permission would go with it
            try: data = Hand(browser, service, say, normal, chat).paint(ASK + text, refs); say(f'painted: {keep(id_, sheet, data)}'); done.append(left.pop(0)); bad = 0
            except (Lost, Moved) as e:
                note(forge, service, where, e.step); left.pop(0); bad += 1
                say(f'  LOOK {id_} {sheet}: step not found: {e}. For this one: forge.py orders {id_} (together, or by hand)')
                if bad == 2: why = 'two in a row failed: the page may have changed'; break
            except Refused as e: why = f'{e}. {NO_TEMPORARY}'; break
            except Limit as e:
                rest(forge, service, str(e))
                why = f"{SITES[service]['name']} has no more pictures for now: «{e}»"; break
            except Stop as e: why = str(e); break
    finally: browser.close()
    return done, left, why


# --- what the user is told, in their language ----------------------------------------------------------------------------------------
SAY = {
    'en': {
        'ready': '{b}: ready. When the first order goes out, {b} asks whether to allow it: press Allow.', 'off': '{b}: the switch is off.\n   1. In {b}, open {page}\n   2. Tick «Allow remote debugging for this browser instance» (it needs version 144 or newer)\n   3. Leave {b} open and run this again',
        'stale': '{b}: it was switched on before, but nobody answers now. Open {b}, and if this does not change, look at {page}', 'none': 'No Chrome, Brave or Edge was found here. The orders can still be copied by hand: forge.py orders', 'after': 'Afterwards, untick it at {page}: while it is on, a program that you allow reaches the whole browser.',
        'ask': '''May I paint the sheets with {name}, in the {b} you have open, with your own account?
{codex}
What I would do: open a temporary chat in a tab of its own, attach the reference, write the order, send it, keep the picture and close the tab. Only the orders and sheets of this game. I do not look at your other tabs or chats, and if it asks you to sign in or to prove you are a person, I stop and leave it to you.

What you should know first:
- The terms of both services speak against automatic use, and the account they could limit or close is yours.
  {name}: {says}
  {where}
- To do it you switch on remote debugging in {b} ({page}). While it is on, whoever you allow to connect can reach ALL of that browser, not only {name}. Switch it off when we finish, in the same place.

You can answer:
1. Yes, do it by yourself.
2. Together: I write the order, you press send and save the picture.
3. No: I give you the orders to copy, and you paint them wherever you like.
{normal}
I ask only once for this game.''',
        'relay': '{first} paints; when it has no quota left, may {next} go on in your {b}?',
        'relieved': '{first} paints in your {b}; when it has no quota left, may {next} go on?',
        'codex': '''
If you have a ChatGPT plan, there is something better: Codex paints with that same account and needs no browser. That is what I propose first.
''',
        'normal': '''
And one question apart, which a yes to the first does not answer: ChatGPT does not paint in temporary chats (seen on 1 January 2027).
By itself it would use ONE normal chat, always the same, so the pictures stay in that chat of your history, under your account's data settings, until it is deleted (when it is full I delete it, only that one, and begin another). Codex and ChatGPT live on the same account, and the service's terms speak against automatic use, so the risk is that account's.
I do it only if you say so, in words like «a normal chat too». If not, ChatGPT stays for 2 and 3.
'''},
    'es': {
        'ready': '{b}: listo. Cuando salga el primer encargo, {b} pregunta si lo permites: pulsa Permitir.', 'off': '{b}: el interruptor está apagado.\n   1. En {b}, abre {page}\n   2. Marca la casilla que permite la depuración remota («Allow remote debugging for this browser instance»; hace falta la versión 144 o posterior)\n   3. Deja {b} abierto y ejecuta esto otra vez',
        'stale': '{b}: se encendió en su día, pero ahora no contesta nadie. Abre {b} y, si no cambia, mira en {page}', 'none': 'Aquí no se ha encontrado Chrome, Brave ni Edge. Los encargos se pueden copiar a mano: forge.py orders', 'after': 'Al terminar, desmárcala en {page}: mientras está encendida, un programa al que se lo permitas llega a todo el navegador.',
        'ask': '''¿Puedo pintar las láminas con {name}, en el {b} que tienes abierto y con tu cuenta?
{codex}
Lo que haría: abrir un chat temporal en una pestaña propia, adjuntar la referencia, escribir el encargo, enviarlo, guardar la imagen y cerrar la pestaña. Solo los encargos y las láminas de este juego. No miro tus otras pestañas ni tus otros chats, y si pide iniciar sesión o demostrar que eres una persona, paro y te lo dejo a ti.

Lo que conviene saber antes:
- Las condiciones de los dos servicios hablan en contra del uso automático, y la cuenta que podrían limitar o cerrar es la tuya.
  {name}: {says}
  {where}
- Para hacerlo enciendes la depuración remota en {b} ({page}). Mientras está encendida, quien se conecte con tu permiso llega a TODO ese navegador, no solo a {name}. Apágala al terminar, en el mismo sitio.

Puedes contestar:
1. Sí, hazlo tú solo.
2. Juntos: yo escribo el encargo, tú pulsas enviar y guardas la imagen.
3. No: te doy los encargos para copiar y los pintas donde quieras.
{normal}
Solo lo pregunto una vez para este juego.''',
        'relay': 'Pinta {first}; cuando se quede sin cupo, ¿puede seguir {next} en tu {b}?',
        'relieved': 'Pinta {first} en tu {b}; cuando se quede sin cupo, ¿puede seguir {next}?',
        'codex': '''
Si tienes un plan de ChatGPT hay algo mejor: Codex pinta con esa misma cuenta y no necesita el navegador. Es lo primero que te propongo.
''',
        'normal': '''
Y una pregunta aparte, que no se contesta con el sí de arriba: ChatGPT no pinta en los chats temporales (visto el 1 de enero de 2027).
Yo solo usaría UN chat normal, siempre el mismo, así que las imágenes se quedan en ese chat de tu historial, con los ajustes de datos de tu cuenta, hasta que se borra (cuando se llena lo borro, solo ese, y empiezo otro). Codex y ChatGPT viven en la misma cuenta, y las condiciones del servicio hablan en contra del uso automático, así que el riesgo es para esa cuenta.
Solo lo hago si lo dices tú, con palabras como «también un chat normal». Si no, ChatGPT queda para la 2 y la 3.
'''},
}


def told(lang='en', rows=None):
    """Whether each browser is ready and, if not, what to do in it."""
    t, rows, out = SAY.get(lang.split('-')[0], SAY['en']), look() if rows is None else rows, []
    for r in rows:
        b, page = r['browser'], PAGES[r['browser']]
        out.append(t['off' if not r['port'] else 'ready' if answers(r) else 'stale'].format(b=b, page=page))
        if r['port']: out.append('   ' + t['after'].format(page=page))
    return out or [t['none']]


def question(service, lang='en', rows=None, after='', then=''):
    """after = who paints before this service; then = who goes on when it has no quota. Both yeses may be asked for at once."""
    from .painters import NAMES, TERMS
    rows = look() if rows is None else rows
    b = next((r['browser'] for r in rows if r['port']), rows[0]['browser'] if rows else 'Chrome')
    t = SAY.get(lang.split('-')[0], SAY['en']); more = {k: t[k] if 'normal' in SITES[service] else '' for k in ('codex', 'normal')}
    first = ''
    if after or then:
        names = dict(first=NAMES[after or service], next=NAMES[then or service], b=b)
        first = t['relay' if after else 'relieved'].format(**names) + '\n\n'
        if 'codex' in (after, then): more['codex'] = ''
    return first + t['ask'].format(**more, name=SITES[service]['name'], b=b, page=PAGES[b], says=TERMS[service]['says'], where='  '.join(TERMS[service]['where']))
