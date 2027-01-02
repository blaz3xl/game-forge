"""
The way through the user's own browser, tried without any: a small DevTools server that lies as a service would, and, where there is a
headless Chromium (GAME_FORGE_CHROME=/path/to/it), the real protocol against two local pages that imitate the two services.
Only from here can the allowed addresses be changed: the command has no option for it.
"""
import few  # noqa: F401, before numpy
import base64
import contextlib
import hashlib
import http.server
import importlib.util
import io
import json
import os
import re
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
from pathlib import Path
from unittest import mock
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_forge import CLI, ONE, SKILL, TWO, Folder, run                                    # noqa: E402  (it also finds the skill)
from forge import browser, painters, sheet, tray                                    # noqa: E402

try: from PIL import Image
except ImportError: Image = None
FAST = {'allow': 5, 'load': 1, 'attach': 1, 'start': 1, 'picture': 2, 'quiet': .5, 'still': .05, 'user': .3, 'beat': .01}


def picture(w=1024, h=1024, kind='PNG'):
    out = io.BytesIO(); Image.effect_noise((w, h), 60).convert('RGB').save(out, kind); return out.getvalue()


class Page:
    """What the false service shows. Each test changes what it needs."""
    def __init__(self, url, **how):
        self.url, self.text, self.asked, self.files, self.temp, self.did = url, '', False, [], 'temporary-chat=true' in url, []
        self.how = {'login': False, 'human': False, 'limit': None, 'refused': None, 'found': True, 'shown': 700, 'there': [], 'send': 'pressed', 'temporary': 'pressed', 'data': b'', 'goes': '', 'stays': True, 'full': None, 'wander': '', **how}

    def look(self):
        h, size = self.how, (0, 0)
        if h['data'] and self.asked: size = Image.open(io.BytesIO(h['data'])).size
        return {'loaded': True, 'login': h['login'], 'human': h['human'], 'window': False, 'limit': h['limit'] if self.asked else None, 'refused': h['refused'] if self.asked else None, 'there': h['there'], 'editor': True, 'text': self.text, 'send': True, 'busy': False, 'temporary': self.temp and h['stays'],
                'temporaryButton': True, 'files': 1, 'previews': len(self.files), 'loading': 0, 'asked': self.asked and h['found'], 'ours': '/c/' in self.url, 'gone': None, 'full': h['full'] if self.url == h.get('full_at') else None, 'said': 'I would rather talk', 'pictures': [{'src': 'https://files.test/one.png', 'w': size[0], 'h': size[1], 'shown': h['shown'], 'whole': True}] if size[0] else []}


class DevTools(threading.Thread):
    """A browser with a tab of the user's in it. It notes every command, and breaks long answers in pieces as a real one may."""
    def __init__(self, accept=True, **how):
        super().__init__(daemon=True); self.s = socket.create_server(('127.0.0.1', 0)); self.port = self.s.getsockname()[1]
        self.accept_, self.how, self.tabs, self.seen, self.pongs, self.joined = accept, how, {'users-own': Page('https://bank.test/')}, [], 0, 0
        self.chats, self.deleted, self.halves = [], [], []; self.start()                             # the chats that were begun here, those deleted, and what arrives in halves first

    def run(self):
        while True:
            try: c, _ = self.s.accept()
            except OSError: return
            threading.Thread(target=self.talk, args=(c,), daemon=True).start()

    def talk(self, c):
        f = c.makefile('rb'); head = b''
        while not head.endswith(b'\r\n\r\n'):
            x = f.readline()
            if not x: return c.close()
            head += x
        key = re.search(rb'Sec-WebSocket-Key: (\S+)', head)[1]
        if self.accept_ is not True: c.sendall(b'HTTP/1.1 403 Forbidden\r\n\r\n' if self.accept_ is False else b'HTTP/1.1 101 x\r\nSec-WebSocket-Accept: wrong\r\n\r\n'); return c.close()
        self.joined += 1
        c.sendall(b'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nSec-WebSocket-Accept: ' + base64.b64encode(hashlib.sha1(key + b'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest()) + b'\r\n\r\n')

        def frame(code, data, last=True):
            n = len(data); c.sendall(bytes([code | (128 if last else 0)]) + (bytes([n]) if n < 126 else b'\x7e' + struct.pack('>H', n) if n < 65536 else b'\x7f' + struct.pack('>Q', n)) + data)
        try:
            while True:
                a, b = f.read(2); n = b & 127
                assert b & 128, 'a client has to mask'
                if n == 126: n = struct.unpack('>H', f.read(2))[0]
                elif n == 127: n = struct.unpack('>Q', f.read(8))[0]
                m = f.read(4); data = f.read(n); data = bytes(x ^ m[i % 4] for i, x in enumerate(data))
                if a & 15 == 8: return c.close()
                if a & 15 == 10: self.pongs += 1; continue
                q = json.loads(data); self.seen.append(q); out = json.dumps({'id': q['id'], 'result': self.answer(q['method'], q.get('params', {}), q.get('sessionId'))}).encode()
                frame(9, b'are you there'); frame(1, b'{"method":"Some.event"}')
                frame(1, out[:7], False); frame(0, out[7:])
        except (OSError, ValueError): c.close()

    def answer(self, method, p, tab):
        if method == 'Target.createTarget': id_ = f'tab-{len(self.seen)}'; self.tabs[id_] = Page('https://chatgpt.com/' if p['url'] in self.deleted else p['url'], **self.how); return {'targetId': id_}
        if method == 'Target.attachToTarget': return {'sessionId': p['targetId']}
        if method == 'Target.getTargetInfo': return {'targetInfo': {'url': self.tabs[p['targetId']].url}}
        if method == 'Target.closeTarget': self.tabs.pop(p['targetId']); return {}
        page = self.tabs[tab]
        if method == 'Input.insertText': page.text += p['text']; page.url = page.how['wander'] or page.url
        if method == 'DOM.setFileInputFiles': page.files = [Path(f).read_bytes() for f in p['files']]; self.names = p['files']
        if method == 'Page.getResourceTree': return {'frameTree': {'frame': {'id': 'f'}, 'resources': [{'url': 'https://files.test/one.png'}]}}
        if method == 'Page.getResourceContent':
            kept = self.halves.pop(0) if self.halves else page.how.get('kept', page.how['data'])
            return {'base64Encoded': True, 'content': base64.b64encode(kept).decode()}
        if method != 'Runtime.evaluate': return {}
        what = re.match(r'/\*forge:(\w+)\*/', p['expression'])[1]; page.did.append(what)
        if what == 'look': return {'result': {'value': page.look()}}
        if what == 'box': return {'result': {'objectId': 'box'}}
        if what == 'keep': return {'result': {'value': ''}}
        if what == 'focus': return {'result': {'value': {'did': 'pressed'}}}
        did = page.how.get(what, 'pressed')
        chat = re.search(r'"chat": "([^"]*)"', p['expression'])
        if chat and urlsplit(page.url).path != chat[1]: did = 'moved'
        if what == 'send' and did == 'pressed' and page.url == 'https://chatgpt.com/': self.chats.append(f'https://chatgpt.com/c/chat-{len(self.chats) + 1}'); page.how['goes'] = page.how['goes'] or self.chats[-1]
        if what == 'sure' and did == 'pressed': self.deleted.append(page.url); page.url = 'https://chatgpt.com/'
        if what == 'more' and did == 'pressed': page.url = page.how.get('wander after', page.url)
        if what == 'temporary' and did == 'pressed': page.temp = True
        if what == 'send' and did == 'pressed': page.asked, page.text, page.url, page.temp = True, '', page.how['goes'] or page.url, page.temp and not page.how.get('button goes')
        return {'result': {'value': {'did': did}}}

    def sent(self): return [q for q in self.seen if q['method'] == 'Input.insertText']
    def pressed(self, what): return [q for q in self.seen if f'/*forge:{what}*/' in q.get('params', {}).get('expression', '')]


class Quick(Folder):
    def setUp(self):
        super().setUp()
        for p in (mock.patch.dict(browser.WAIT, FAST), mock.patch.object(browser, 'look', lambda: [])): p.start(); self.addCleanup(p.stop)

    def open(self, **how):
        d = DevTools(**how); self.addCleanup(d.s.close)
        b = browser.Browser(browser.Direct(d.port, '/devtools/browser/x', 5)); self.addCleanup(b.close)
        return d, b

    def paint(self, service='chatgpt', refs=(), say=lambda *_: None, **how):
        if Image is None: self.skipTest('no Pillow')
        d, b = self.open(**how); return d, b, lambda: browser.Hand(b, service, say).paint('A  jug,\nseen from the front', refs)


class Line(Quick):
    def test_handshake_pieces_and_ping(self):
        d, b = self.open(); tab = b.open('chatgpt')
        self.assertTrue(b.eyes(tab)['editor']); b.close()
        for _ in range(100):
            if d.pongs: break
            time.sleep(.01)
        self.assertTrue(d.pongs); self.assertEqual(list(d.tabs), ['users-own'])

    def test_a_long_order_goes_whole(self):
        d, b = self.open(); tab = b.open('chatgpt')
        for n in (100, 40000, 90000): b.call('Input.insertText', {'text': 'ñ' * n}, tab)
        self.assertEqual([len(q['params']['text']) for q in d.sent()], [100, 40000, 90000])

    def test_a_no_or_a_false_answer(self):
        for answer in (False, 'wrong'):
            d = DevTools(accept=answer); self.addCleanup(d.s.close)
            with self.assertRaises(ConnectionError): browser.Direct(d.port, '/x', 5)

    def test_the_port_that_the_browser_wrote(self):
        f = self.at / 'DevToolsActivePort'
        for text, want in (('9222\n/devtools/browser/ab-1\n', (9222, '/devtools/browser/ab-1')), ('9222', None), ('x\n/devtools/browser/a', None), ('9222\n/other', None)):
            f.write_text(text); self.assertEqual(browser.port_of(self.at), want)


class Fence(Quick):
    def test_tabs_that_are_not_its_own(self):
        d, b = self.open()
        for m in ('Target.attachToTarget', 'Target.closeTarget', 'Target.getTargetInfo'):
            with self.assertRaises(PermissionError): b.call(m, {'targetId': 'users-own'})
        with self.assertRaises(PermissionError): b.call('Runtime.evaluate', {'expression': '1'}, 'users-own')
        with self.assertRaises(PermissionError): b.call('Runtime.evaluate', {'expression': '1'})
        self.assertEqual(d.seen, [])

    def test_commands_and_addresses_outside_the_list(self):
        d, b = self.open()
        for m in ('Target.getTargets', 'Network.getAllCookies', 'Storage.getCookies', 'Page.navigate', 'Target.setDiscoverTargets', 'Input.dispatchMouseEvent', 'Network.setUserAgentOverride'):
            with self.assertRaises(PermissionError): b.call(m)
        for url in ('https://bank.test/', 'https://chatgpt.com/settings', 'https://chatgpt.com.bank.test/?temporary-chat=true'):
            with self.assertRaises(PermissionError): b.call('Target.createTarget', {'url': url})
        self.assertEqual(d.seen, [])

    def test_the_address_is_looked_at_before_every_action(self):
        for url in ('https://bank.test/', 'https://chatgpt.com.bank.test/', 'http://chatgpt.com/', 'https://chatgpt.com@bank.test/'):
            d, b = self.open(); tab = b.open('chatgpt'); d.tabs[tab].url = url
            for m in ('Runtime.evaluate', 'Input.insertText', 'DOM.setFileInputFiles', 'Page.getResourceContent'):
                with self.assertRaises(browser.Away, msg=url): b.call(m, {}, tab)
            self.assertEqual({q['method'] for q in d.seen} - {'Target.createTarget', 'Target.attachToTarget', 'Target.getTargetInfo'}, set())

    def test_the_command_cannot_change_the_addresses(self):
        text = CLI.read_text('utf-8'); self.assertNotIn('SITES[', text); self.assertNotIn("'--url'", text)
        self.assertEqual({s['origin'] for s in browser.SITES.values()}, {'https://chatgpt.com', 'https://gemini.google.com'})


class Order(Quick):
    def test_the_picture_is_kept_whole(self):
        if Image is None: self.skipTest('no Pillow')
        for service in browser.SITES:
            data = picture(); ref = self.at / 'the keeper.png'; ref.write_bytes(picture(64, 64))
            d, b, go = self.paint(service, [ref], data=data)
            self.assertEqual(hashlib.sha256(go()).digest(), hashlib.sha256(data).digest())
            self.assertEqual([q['params']['text'] for q in d.sent()], ['A jug, seen from the front']); self.assertEqual(len(d.pressed('send')), 1)
            self.assertEqual(list(d.tabs), ['users-own']); self.assertNotIn('keeper', d.names[0]); self.assertFalse(Path(d.names[0]).exists())

    def test_half_a_picture_is_refused(self):
        if Image is None: self.skipTest('no Pillow')
        whole = picture()
        for kept in (whole[:len(whole) // 2], picture(512, 512)):
            d, b, go = self.paint(data=whole, kept=kept)
            with self.assertRaises(browser.Lost) as e: go()
            self.assertEqual(e.exception.step, 'keeping the picture')

    def test_half_a_picture_is_fetched_again_not_ordered_again(self):
        if Image is None: self.skipTest('no Pillow')
        whole = picture(); d, b, go = self.paint(data=whole); d.halves = [whole[:200], whole[:300]]
        self.assertEqual(go(), whole); self.assertEqual((len(d.sent()), d.halves), (1, []))

    def test_the_temporary_button_may_go_away_after_sending(self):
        if Image is None: self.skipTest('no Pillow')
        d, b, go = self.paint('gemini', data=picture(), **{'button goes': True}); self.assertTrue(go())

    def test_what_was_attached_is_never_the_answer(self):
        if Image is None: self.skipTest('no Pillow')
        ref = self.at / 'ref.png'; ref.write_bytes(picture())
        for how in ({'there': ['https://files.test/one.png'], 'data': picture()}, {'shown': 110, 'data': picture()}, {'data': ref.read_bytes()}):
            d, b, go = self.paint(refs=[ref], **how)
            with self.assertRaises(browser.Lost) as e: go()
            self.assertEqual(e.exception.step, 'the picture')

    def test_it_says_when_its_own_order_is_not_found(self):
        d, e, _ = self.refused(browser.Lost, found=False); self.assertIn('the order among', e.step); self.assertEqual(len(d.pressed('send')), 1)

    def refused(self, error, **how):
        said = []; d, b, go = self.paint(say=said.append, **how)
        with self.assertRaises(error) as e: go()
        self.assertEqual(list(d.tabs), ['users-own'], 'its tab stayed open'); return d, e.exception, ' '.join(said)

    def test_signing_in_is_left_to_the_user(self):
        d, e, said = self.refused(browser.Stop, login=True); self.assertIn('sign in', said); self.assertEqual(d.sent(), []); self.assertEqual(d.pressed('send'), [])

    def test_a_human_check_is_left_to_the_user(self):
        d, e, said = self.refused(browser.Stop, human=True); self.assertIn('human check', said); self.assertEqual(d.sent(), []); self.assertEqual(d.pressed('send'), [])

    def test_no_temporary_chat_nothing_sent(self):
        for how in ({'service': 'gemini', 'temporary': 'missing'}, {'service': 'gemini', 'stays': False}, {'service': 'chatgpt', 'stays': False}):
            d, e, _ = self.refused(browser.Lost, **how); self.assertEqual(e.step.split(':')[0], 'temporary' if how.get('temporary') else 'temporary chat'); self.assertEqual(d.sent(), [])

    def test_a_button_that_leads_to_a_payment(self):
        d, e, _ = self.refused(browser.Lost, send='money'); self.assertIn('payment', str(e)); self.assertEqual(len(d.pressed('send')), 1)

    def test_an_answer_without_a_picture(self):
        d, e, _ = self.refused(browser.Lost); self.assertEqual(e.step, 'the picture'); self.assertEqual(len(d.pressed('send')), 1)

    def test_it_leaves_when_the_page_does(self):
        d, e, _ = self.refused(browser.Stop, goes='https://bank.test/pay'); self.assertEqual(len(d.pressed('send')), 1)


class Batch(Quick):
    def agreed(self, service='chatgpt'):
        self.f = self.forge([ONE, TWO]); return painters.agree(self.f, 'browser', service, words='yes, by yourself', mode='debug')

    def work(self, jobs=3, **how):
        if Image is None: self.skipTest('no Pillow')
        a = self.agreed(); d, b = self.open(**how); kept = []
        made, left, why = browser.work(self.f, a, [(f'thing{i}', 'object') for i in range(jobs)], lambda i, s: (f'paint {i}', []), lambda i, s, data: kept.append(data) or i, lambda *_: None, b)
        return d, made, left, why

    def test_one_connection_for_the_whole_batch(self):
        d, made, left, why = self.work(data=picture() if Image else b''); self.assertEqual((len(made), left, why, d.joined), (3, [], '', 1)); self.assertEqual(list(d.tabs), ['users-own'])

    def test_an_order_that_lacks_a_picture_does_not_end_the_turn_of_the_rest(self):
        if Image is None: self.skipTest('no Pillow')
        a = self.agreed(); d, b = self.open(data=picture()); told = []
        def make(i, s): return f'paint {i}', [str(Path(self.f.at / 'nowhere.png').resolve(strict=True))] if i == 'thing0' else []
        made, left, why = browser.work(self.f, a, [(f'thing{i}', 'object') for i in range(3)], make, lambda i, s, data: i, told.append, b)
        self.assertEqual((len(made), left, why, d.joined), (2, [], '', 1)); self.assertIn('thing0', ' '.join(told))

    def test_a_limit_ends_it_and_the_other_service_is_no_way_round(self):
        d, made, left, why = self.work(limit='You have reached your image limit. It resets at 18:40.')
        self.assertEqual((made, len(left), len(d.sent())), ([], 3, 1)); self.assertIn('18:40', why)
        for service in browser.SITES:
            with self.assertRaises(SystemExit): painters.agree(self.f, 'browser', service, words='yes', mode='debug')
        self.assertEqual(painters.agree(self.f, 'hand')['way'], 'hand')
        p = self.f.at / 'browser-pause.json'; rows = json.loads(p.read_text('utf-8')); rows['chatgpt'].update(at=rows['chatgpt']['at'] - 2 * 3600, until=time.time() - 1); p.write_text(json.dumps(rows), 'utf-8')
        self.assertEqual(browser.paused(self.f, 'chatgpt'), ''); self.assertTrue(browser.paused(self.f, 'gemini'))

    def test_two_that_fail_end_it_and_the_note_says_nothing_private(self):
        d, made, left, why = self.work(); self.assertEqual((made, len(left)), ([], 1)); self.assertIn('two', why)
        rows = [json.loads(x) for x in (self.f.at / 'browser-notes.jsonl').read_text('utf-8').splitlines()]
        self.assertEqual([set(r) for r in rows], [{'when', 'service', 'browser', 'step'}] * 2); self.assertEqual(rows[0]['step'], 'the picture')

    def test_no_pictures_in_temporary_chats_is_not_a_way_to_normal_ones(self):
        says = 'Image generation is unavailable in this temporary chat.'
        d, made, left, why = self.work(refused=says); self.assertEqual((made, len(left), len(d.sent())), ([], 3, 1))
        for x in (says, '--normal-chats', 'Codex'): self.assertIn(x, why)
        self.assertEqual({q['params']['url'] for q in d.seen if q['method'] == 'Target.createTarget'}, {browser.SITES['chatgpt']['start']}); self.assertFalse((self.f.at / 'browser-pause.json').exists())
        with self.assertRaises(PermissionError): self.open()[1].call('Target.createTarget', {'url': browser.SITES['chatgpt']['normal']})

    def test_normal_chats_with_their_own_yes(self):
        if Image is None: self.skipTest('no Pillow')
        f = self.forge([ONE]); a = painters.agree(f, 'browser', 'chatgpt', words='yes', mode='debug', normal='normal chats too'); self.assertEqual(a['normal_chats']['words'], 'normal chats too')
        d, b = self.open(data=picture()); made, _, why = browser.work(f, a, [('a', 'object')], lambda i, s: ('paint', []), lambda *x: 'there', lambda *_: None, b)
        self.assertEqual((len(made), why), (1, '')); self.assertEqual({q['params']['url'] for q in d.seen if q['method'] == 'Target.createTarget'}, {'https://chatgpt.com/'})
        self.assertNotIn('normal_chats', painters.agree(f, 'browser', 'chatgpt', words='yes', mode='debug'))
        for bad in (('browser', 'gemini', 'debug'), ('browser', 'chatgpt', 'together'), ('codex', '', '')):
            with self.assertRaises(SystemExit): painters.agree(f, bad[0], bad[1], words='yes', mode=bad[2], normal='yes')

    def test_a_yes_from_another_folder_is_not_this_users(self):
        a = self.agreed(); d, b = self.open()
        with self.assertRaises(SystemExit): browser.work(self.f, {**a, 'seal': 'of somebody else'}, [('a', 'b')], None, None, browser=b)
        self.assertEqual(d.seen, [])


class Kept(Quick):
    """A false browser that stays, joined anew by each batch."""
    def setUp(self):
        super().setUp()
        if Image is None: self.skipTest('no Pillow')
        self.f = self.forge([ONE, TWO]); self.d = DevTools(data=picture()); self.addCleanup(self.d.s.close); self.said = []

    def batch(self, how, jobs=1, **page):
        self.d.how.update(page); b = browser.Browser(browser.Direct(self.d.port, '/devtools/browser/x', 5))
        return browser.work(self.f, how, [(f'thing{i}', 'object') for i in range(jobs)], lambda i, s: (f'paint {i}', []), lambda i, s, data: i, self.said.append, b)

    def urls(self): return [q['params']['url'] for q in self.d.seen if q['method'] == 'Target.createTarget']


class OneChat(Kept):
    ROOT, ONE_, TWO_ = 'https://chatgpt.com/', 'https://chatgpt.com/c/chat-1', 'https://chatgpt.com/c/chat-2'

    def setUp(self):
        super().setUp(); self.a = painters.agree(self.f, 'browser', 'chatgpt', words='yes', mode='debug', normal='a normal chat too')

    def kept(self): p = self.f.at / 'chatgpt-chat.json'; return json.loads(p.read_text('utf-8'))['url'] if p.exists() else ''

    def test_the_same_chat_until_it_is_full_and_then_that_one_is_deleted(self):
        with mock.patch.dict(browser.CHAT, {'most': 3}):
            self.batch(self.a); self.assertEqual((self.kept(), self.urls()), (self.ONE_, [self.ROOT]))
            self.batch(self.a); self.assertEqual((self.urls()[-1], self.d.deleted), (self.ONE_, []))
            made, left, why = self.batch(self.a, 2); self.assertEqual((len(made), left, why), (2, [], ''))
        self.assertEqual((self.d.deleted, self.urls()[-2:], self.kept()), ([self.ONE_], [self.ONE_, self.ROOT], self.TWO_))
        orders = [q['params']['text'] for q in self.d.sent()]
        self.assertTrue(all(x.startswith(browser.ONLY) for x in orders)); self.assertEqual(len(set(orders[:3])), 3, 'two alike in one chat cannot be told apart')

    def test_when_the_page_says_it_is_too_long(self):
        self.batch(self.a); made, left, why = self.batch(self.a, full='This conversation is too long', full_at=self.ONE_)
        self.assertEqual((len(made), why, self.d.deleted, self.kept()), (1, '', [self.ONE_], self.TWO_)); self.assertEqual(len(self.d.sent()), 2, 'nothing was typed in the full chat')

    def test_slow_is_three_times_the_first_ones(self):
        c = browser.Chat(self.f); c.begin(self.ONE_)
        self.assertEqual([bool(c.took(s)) for s in (30, 40, 20, 85, 91)], [False, False, False, False, True])

    def test_when_in_doubt_nothing_is_deleted_and_the_user_is_told_which(self):
        for how in ({'more': 'missing'}, {'remove': 'many'}, {'sure': 'money'}, {'wander after': 'https://chatgpt.com/c/theirs'}):
            with self.subTest(how=how), mock.patch.dict(browser.CHAT, {'most': 1}):
                self.d.how = {'data': picture(), **how}; self.said.clear(); made, _, _ = self.batch(self.a)
                self.assertEqual((len(made), self.d.deleted, self.kept()), (1, [], '')); self.assertIn(f'by hand: {self.d.chats[-1]}', ' '.join(self.said))
        self.assertEqual(self.d.pressed('sure')[1:], [], 'only the case where the button itself was refused pressed at it')

    def test_an_address_that_was_not_written_here_is_nobodys(self):
        (self.f.at / 'chatgpt-chat.json').write_text(json.dumps({'url': 'https://chatgpt.com/c/theirs', 'seal': 'of somebody else', 'sent': 99, 'times': []}), 'utf-8')
        self.batch(self.a); self.assertEqual((self.urls(), self.d.deleted), ([self.ROOT], []))
        d, b = self.open(); b.normal = True
        with self.assertRaises(PermissionError): b.call('Target.createTarget', {'url': 'https://chatgpt.com/c/theirs'})

    def test_the_address_changes_under_us(self):
        self.batch(self.a); made, left, why = self.batch(self.a, wander='https://chatgpt.com/c/theirs')
        self.assertEqual((made, self.d.deleted, len(self.d.pressed('send'))), ([], [], 1)); self.assertEqual(self.kept(), self.ONE_); self.assertTrue(why)

    def test_the_user_deleted_it_meanwhile(self):
        self.batch(self.a); self.d.deleted.append(self.ONE_); made, _, _ = self.batch(self.a)
        self.assertEqual((len(made), self.d.deleted, self.d.pressed('more'), self.kept()), (1, [self.ONE_], [], self.TWO_)); self.assertIn('not there any more', ' '.join(self.said))

    def test_without_its_own_yes_as_before(self):
        a = painters.agree(self.f, 'browser', 'chatgpt', words='yes', mode='debug')
        made, _, why = self.batch(a, refused='Image generation is unavailable in this temporary chat.'); self.assertEqual(made, []); self.assertIn('--normal-chats', why)
        self.assertEqual((self.urls(), self.kept()), ([browser.SITES['chatgpt']['start']], ''))


class Relay(Kept):
    LIMIT = 'You have reached your image limit.'

    def two(self, first='codex', then='gemini', **how):
        for i, who in enumerate((first, then)):
            painters.agree(self.f, 'codex', words='yes', then=bool(i)) if who == 'codex' else painters.agree(self.f, 'browser', who, words='yes, go on', mode='debug', then=bool(i), **how)
        return painters.queue(self.f)

    def relay(self, says='painted: there', jobs=2):
        calls, web = [], []
        def codex(i, s): calls.append(i); return says
        def browse(how, left):
            made, _, why = self.batch(how, len(left)); web.append(how['service']); return made, left[len(made):], why
        made, left, why = painters.relay(self.f, [(f'thing{i}', 'object') for i in range(jobs)], codex, browse, self.said.append)
        return calls, web, made, left, why

    def test_the_same_pictures_go_to_the_next_at_once(self):
        self.two(); calls, web, made, left, why = self.relay(painters.NO_QUOTA + "You've hit your usage limit. Try again in 3 hours 5 minutes.")
        self.assertEqual((calls, web, len(made), left, why), (['thing0'], ['gemini'], 2, [], '')); self.assertIn('Gemini goes on', ' '.join(self.said))
        self.assertAlmostEqual(painters.resting(self.f, 'codex')[0] - time.time(), 3 * 3600 + 300, delta=60)
        calls, web, made, _, _ = self.relay(); self.assertEqual((calls, web), ([], ['gemini']), 'codex is not asked again before its hour')

    def test_when_none_has_quota_one_line_with_the_hours(self):
        self.two(); self.d.how['limit'] = self.LIMIT
        calls, web, made, left, why = self.relay(painters.NO_QUOTA + "You've hit your usage limit.")
        self.assertEqual((len(calls), web, made, len(left)), (1, ['gemini'], [], 2)); self.assertNotIn('\n', why)
        for x in ('Codex until ', 'Gemini until ', 'forge.py orders'): self.assertIn(x, why)
        self.assertEqual(self.relay()[:2], ([], []))

    def test_several_at_once_and_only_the_rest_goes_on(self):
        self.two(); web = []
        def codex(i, s): return 'painted: there' if i in ('thing0', 'thing2') else painters.NO_QUOTA + 'Try again in 1 hour.'
        def browse(how, left): web.extend(left); return list(left), [], ''
        made, left, why = painters.relay(self.f, [(f'thing{i}', 'sculpt-front') for i in range(4)], codex, browse, self.said.append, 4)
        self.assertEqual(([i for i, _ in web], len(made), left, why), (['thing1', 'thing3'], 4, [], ''))

    def test_what_is_painted_over_a_view_lives_beside_it(self):
        at = self.f.at / 'things' / 'keeper'; self.assertEqual(painters.home(self.f, 'keeper', 'paint-over').parent.name, 'sheets')
        (at / 'sculpt').mkdir(parents=True); (at / 'sculpt' / 'views.json').write_text('{}', 'utf-8')
        self.assertEqual(painters.home(self.f, 'keeper', 'sculpt-head-side'), at / 'sculpt' / 'head-side.sculpt.png'); self.assertEqual(painters.home(self.f, 'keeper', 'turnaround'), at / 'sheets' / 'turnaround.png')

    def test_the_first_takes_back_when_its_hour_comes(self):
        self.two('gemini', 'codex'); painters.rest(self.f, 'gemini', self.LIMIT); self.assertEqual(self.relay()[:2], (['thing0', 'thing1'], []))
        with mock.patch.object(time, 'time', lambda real=time.time: real() + 3700): self.assertEqual(self.relay()[:2], ([], ['gemini']))

    def test_the_other_browser_only_if_it_was_agreed_before(self):
        painters.agree(self.f, 'browser', 'gemini', words='yes', mode='debug'); painters.rest(self.f, 'gemini', self.LIMIT)
        with self.assertRaises(SystemExit): painters.agree(self.f, 'browser', 'chatgpt', words='yes', mode='debug', then=True)
        (self.f.at / 'browser-pause.json').unlink(); self.two('gemini', 'chatgpt'); painters.rest(self.f, 'gemini', self.LIMIT)
        self.assertEqual(painters.paused(self.f, 'chatgpt'), '')

    def test_who_may_relieve(self):
        with self.assertRaises(SystemExit): painters.agree(self.f, 'codex', words='yes', then=True)           # nothing to relieve
        painters.agree(self.f, 'codex')
        for args, kw in ((('browser', 'gemini'), {'mode': 'debug'}), (('browser', 'gemini'), {'mode': 'together', 'words': 'yes'}), (('hand',), {'words': 'yes'}), (('codex',), {'words': 'yes'}), (('browser', 'chatgpt'), {'mode': 'debug', 'words': 'yes'})):
            with self.subTest(args=args, **kw), self.assertRaises(SystemExit) as e: painters.agree(self.f, *args, then=True, **kw)
        self.assertIn('one account', str(e.exception)); self.assertEqual(len(painters.queue(self.f)), 1)
        painters.agree(self.f, 'browser', 'chatgpt', words='yes', mode='debug', normal='a normal chat too', then=True)
        self.assertEqual([painters.label(h) for h in painters.able(self.f)], ['codex', 'chatgpt'])
        rows = painters.queue(self.f); rows[1]['seal'] = 'of somebody else'; (self.f.at / 'painter.json').write_text(json.dumps(rows), 'utf-8')
        self.assertEqual([painters.label(h) for h in painters.able(self.f)], ['codex'])

    def test_the_question_for_both_at_once(self):
        rows = [{'browser': 'Brave', 'port': (1, '/devtools/browser/x')}]
        self.assertTrue(browser.question('gemini', 'en', rows, after='codex').startswith('Codex paints; when it has no quota left, may Gemini go on in your Brave?'))
        self.assertTrue(browser.question('gemini', 'es', rows, then='codex').startswith('Pinta Gemini en tu Brave; cuando se quede sin cupo, ¿puede seguir Codex?'))

    def test_the_hour_that_is_told(self):
        now = time.mktime((2027, 1, 2, 12, 0, 0, 0, 0, -1)); at = lambda d, h, m=0: time.mktime((2027, 1, d, h, m, 0, 0, 0, -1))
        for says, want in (('It resets at 18:40.', at(2, 18, 40)), ('try again at 6:05 PM', at(2, 18, 5)), ('Se restablece a las 6:05 p. m.', at(2, 18, 5)), ('hasta mañana a las 9:00', at(3, 9)),
                           ('resets at 8:00', at(3, 8)), ('try again in 2 days 3 hours', now + 2 * 86400 + 3 * 3600), ('vuelve en 1 hora y 5 minutos', now + 3900),
                           ('try again at Jan 9th, 2027 3:04 PM.', at(9, 15, 4)), ('no more pictures for now', now + 3600)):
            self.assertEqual(painters.back(says, now), want, says)


class Tray(Kept):
    def setUp(self):
        super().setUp()
        row = {'browser': 'Brave', 'folder': self.at, 'via': 'direct', 'port': (self.d.port, '/devtools/browser/x')}
        (self.at / 'DevToolsActivePort').write_text('x')
        p = mock.patch.object(browser, 'look', lambda: [row]); p.start(); self.addCleanup(p.stop)
        painters.agree(self.f, 'browser', 'gemini', words='yes', mode='debug')

    def leave(self, id_, text='a jug'): tray.leave(self.f, id_, 'object', text, [])
    def out(self, id_): return self.f.at / 'things' / id_ / 'sheets' / 'object.png'

    def run_tray(self, *steps, hours=1):
        """Runs it; after each picture the next step is done, and after the last one it is stopped."""
        steps = list(steps)
        def say(x):
            self.said.append(x)
            if x.startswith('painted:'): steps.pop(0)() if steps else tray.stop(self.f)
        guard = threading.Timer(20, lambda: tray.stop(self.f)); guard.start(); self.addCleanup(guard.cancel)
        return tray.run(self.f, hours, say)

    def test_one_allow_and_a_rewritten_order_is_painted_again(self):
        self.leave('keeper'); seen = []
        def again(): seen.append(tray.is_open(self.f)); self.leave('keeper', 'a blue jug')
        done, left = self.run_tray(again)
        self.assertEqual((done, left, self.d.joined, seen), (2, [], 1, [True])); self.assertEqual([q['params']['text'][-10:] for q in self.d.sent()][1], 'a blue jug')
        self.assertTrue(self.out('keeper').exists()); self.assertTrue(self.out('keeper').with_name('object.before-1.png').exists())
        self.assertFalse(tray.is_open(self.f)); self.assertEqual(list(self.d.tabs), ['users-own']); self.assertFalse(list(self.out('keeper').parent.glob('.*')))
        self.assertTrue(self.said[1].startswith('OPEN')); self.assertIn('tray --stop', self.said[1])

    def test_rewritten_while_it_was_painted(self):
        self.leave('keeper'); keep = painters.take
        def take(*a):
            if not self.d.sent()[1:]: self.leave('keeper', 'a blue jug')
            return keep(*a)
        with mock.patch.object(painters, 'take', take): done, left = self.run_tray(lambda: None)
        self.assertEqual((done, len(self.d.sent()), left), (2, 2, []))

    def test_what_failed_goes_once_more_after_the_rest(self):
        self.leave('keeper'); self.leave('pilot'); self.d.halves = [b'half'] * 3; done, left = self.run_tray(lambda: None)
        self.assertEqual((done, left, len(self.d.sent())), (2, [], 3)); self.assertEqual(['pilot' in x for x in self.said if x.startswith('painted:')], [True, False])
        self.assertEqual(sum('once more' in x for x in self.said), 1)

    def test_one_hard_order_does_not_put_the_painter_aside(self):
        self.leave('keeper'); self.d.halves = [b'half'] * 6; threading.Timer(1.5, lambda: self.leave('pilot')).start(); done, left = self.run_tray()
        self.assertEqual((done, left, len(self.d.sent())), (1, ['keeper object'], 3)); self.assertFalse(any('left aside' in x for x in self.said))

    def test_what_is_most_needed_goes_before_the_rest(self):
        self.leave('keeper'); self.leave('pilot'); r = run('tray', '--first', 'pilot', cwd=self.at); self.assertIn('painted first: pilot', r.stdout); done, left = self.run_tray(lambda: None)
        self.assertEqual((done, ['pilot' in x for x in self.said if x.startswith('painted:')]), (2, [True, False])); self.leave('keeper'); self.leave('pilot'); tray.first(self.f, ['keeper.object', 'pilot']); self.assertEqual([x[1] for x in tray._waiting(self.f)], ['keeper', 'pilot']); self.assertEqual(tray.first(self.f, []), [])

    def test_what_has_no_place_is_not_painted_twice(self):
        self.leave('nobody'); threading.Timer(1.5, lambda: self.leave('pilot')).start(); done, left = self.run_tray(); self.assertEqual((done, len(self.d.sent())), (1, 2))

    def test_codex_takes_over_by_itself(self):
        painters.agree(self.f, 'codex', words='yes', then=True); self.leave('keeper'); self.d.how['limit'] = 'You have reached your image limit.'
        def paint(text, out, refs=(), model=None):
            self.assertIn(sheet.END, text); out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(picture()); return f'painted: {out}'
        with mock.patch.object(sheet, 'paint', paint): done, left = self.run_tray()
        self.assertEqual((done, left, len(self.d.sent())), (1, [], 1))

    def test_with_none_left_it_says_so_once_and_waits(self):
        self.leave('keeper'); painters.rest(self.f, 'gemini', 'You have reached your image limit.')
        threading.Timer(.5, lambda: tray.stop(self.f)).start(); done, left = self.run_tray()
        self.assertEqual((done, left, self.d.sent()), (0, ['keeper object'], [])); self.assertEqual(sum('No painter has quota' in x for x in self.said), 1)

    def test_hours_and_one_at_a_time(self):
        for h in (0, 15):
            with self.assertRaises(SystemExit): tray.run(self.f, h)
        self.assertEqual(self.run_tray(hours=1e-9), (0, []))
        (self.f.at / 'tray' / 'open').touch()
        with self.assertRaises(SystemExit): tray.run(self.f, 1)
        r = run('paint', 'keeper', 'turnaround', cwd=self.at); self.assertIn('left for the tray', r.stdout); self.assertTrue((self.f.at / 'tray' / 'keeper.turnaround.json').exists())


class Command(Quick):
    def go(self, *args, **how):
        """The command itself, from the folder of the game, with the false browser as the only one there is."""
        d = DevTools(**how); self.addCleanup(d.s.close); (self.at / 'DevToolsActivePort').write_text(f'{d.port}\n/devtools/browser/x')
        row = {'browser': 'Brave', 'folder': self.at, 'via': 'direct', 'port': (d.port, '/devtools/browser/x')}; out, code = io.StringIO(), 0
        spec = importlib.util.spec_from_file_location('command', CLI); cli = importlib.util.module_from_spec(spec); spec.loader.exec_module(cli); was, term = os.getcwd(), signal.getsignal(signal.SIGTERM); os.chdir(self.at)
        try:
            with mock.patch.object(browser, 'look', lambda: [row]), mock.patch.object(sys, 'argv', ['forge.py', *args]), contextlib.redirect_stdout(out): cli.main()
        except SystemExit as e: code = e.code or 0
        finally: os.chdir(was); signal.signal(signal.SIGTERM, term)
        return d, out.getvalue(), code

    def test_from_the_words_to_the_sheet(self):
        if Image is None: self.skipTest('no Pillow')
        f = self.forge([ONE, TWO]); self.go('painter', 'browser', '--service', 'chatgpt', '--mode', 'debug', '--words', 'yes')
        d, out, code = self.go('paint', '--all', data=picture()); self.assertEqual(code, 0, out)
        at = f.at / 'things' / 'keeper' / 'sheets'; self.assertEqual(Image.open(at / 'turnaround.png').size, (1024, 1024)); self.assertIn('coat', (at / 'turnaround.order.txt').read_text('utf-8'))
        self.assertEqual(len(d.sent()), 1, 'before the first yes, only the first sheet of the sample'); self.assertIn('1 painted, 0 not', out); self.assertEqual(list(d.tabs), ['users-own'])

    def test_a_limit_ends_the_command(self):
        if Image is None: self.skipTest('no Pillow')
        self.forge([ONE]); self.go('painter', 'browser', '--service', 'gemini', '--mode', 'debug', '--words', 'yes')
        d, out, code = self.go('paint', 'keeper', 'turnaround', limit='You have reached your image limit.'); self.assertEqual(code, 1); self.assertIn('STOPPED', out)
        d, out, code = self.go('paint', 'keeper', 'turnaround'); self.assertIn('Wait for it', str(code)); self.assertEqual(d.joined, 0)


class Words(Quick):
    def test_debug_needs_them(self):
        f = self.forge([ONE])
        with self.assertRaises(SystemExit) as e: painters.agree(f, 'browser', 'gemini', mode='debug')
        self.assertIn('https://', str(e.exception)); self.assertFalse((f.at / 'painter.json').exists())
        a = painters.agree(f, 'browser', 'gemini', words='sí, hazlo tú', mode='debug'); self.assertEqual((a['mode'], a['words']), ('debug', 'sí, hazlo tú'))

    def test_together_does_not_paint(self):
        f = self.forge([ONE]); painters.agree(f, 'browser', 'gemini', words='together', mode='together'); r = run('paint', 'keeper', 'turnaround', cwd=self.at, fine=False)
        self.assertNotEqual(r.returncode, 0); self.assertIn('together', r.stdout + r.stderr)

    def test_the_question_says_all_of_it(self):
        rows = [{'browser': 'Brave', 'port': (1, '/devtools/browser/x')}]
        for lang, needs in (('es', ('condiciones', 'TODO ese navegador', 'Apágala', 'Juntos', 'temporal')), ('en', ('terms', 'ALL of that browser', 'Switch it off', 'Together', 'temporary'))):
            for service in browser.SITES:
                q = browser.question(service, lang, rows)
                for x in (*needs, *painters.TERMS[service]['where'], 'brave://inspect/#remote-debugging', '1.', '2.', '3.'): self.assertIn(x, q)

    def test_normal_chats_are_asked_apart_and_only_of_chatgpt(self):
        rows = [{'browser': 'Brave', 'port': (1, '/devtools/browser/x')}]
        for lang, needs in (('es', ('UN chat normal', 'historial', 'ajustes de datos', 'Codex', 'riesgo')), ('en', ('ONE normal chat', 'history', 'data settings', 'Codex', 'risk'))):
            for x in needs: self.assertIn(x, browser.question('chatgpt', lang, rows)); self.assertNotIn(x, browser.question('gemini', lang, rows))
        self.assertEqual(browser.WAIT['allow'], 5); self.assertIn("'allow': 900", (SKILL / 'scripts' / 'forge' / 'browser.py').read_text('utf-8'))

    def test_what_is_said_of_each_browser(self):
        off = {'browser': 'Edge', 'folder': self.at, 'via': 'direct', 'port': None}
        self.assertIn('edge://inspect/#remote-debugging', browser.told('es', [off])[0]); self.assertIn('apagado', browser.told('es', [off])[0]); self.assertIn('orders', browser.told('en', [])[0])

    def test_labels_in_both_languages(self):
        like = lambda k, t: re.search(browser.LABELS[k], t, re.I)
        for t in ('Send prompt', 'Send message', 'Enviar mensaje', 'Enviar petición'): self.assertTrue(like('sendLabel', t), t)
        for t in ('Send feedback', 'Enviar comentarios'): self.assertFalse(like('sendLabel', t), t)
        for t in ('Upgrade to Go', 'Get Plus', 'Mejorar el plan', 'Comprar créditos', 'Start free trial'): self.assertTrue(like('buy', t), t)
        limit = lambda t: any(re.search(x, t, re.I) for x in browser.LABELS['limit'])
        for t in ("You've hit the free plan limit for image generation.", 'Has alcanzado el límite de creación de imágenes', "I can't create more images for you today", 'No puedo generar más imágenes hasta mañana', 'Your limit resets at 6:00 PM'): self.assertTrue(limit(t), t)
        refused = lambda t: any(re.search(x, t, re.I) for x in browser.LABELS['refused'])
        for t in ('Image generation is unavailable in this temporary chat. Switch to a regular chat to create images.', "I can't create images in a temporary chat", "Temporary chats don't support image generation", 'La generación de imágenes no está disponible en este chat temporal. Cambia a un chat normal.', 'No puedo crear imágenes en un chat temporal', 'Los chats temporales no permiten crear imágenes'): self.assertTrue(refused(t), t)
        for t in ('This temporary chat will not appear in your history.', 'Este chat temporal no aparecerá en tu historial', 'Here is the image you asked for.'): self.assertFalse(refused(t), t)
        for t in ('Here is the sheet with the four views.', 'Aquí tienes la lámina con las cuatro vistas.'): self.assertFalse(limit(t), t)


CHROME = os.environ.get('GAME_FORGE_CHROME', '')
SCRIPT = '''<script>
const q = (s) => document.querySelector(s), how = '%(how)s', box = q('[contenteditable]'); let ref = null;
q('#file').onchange = async (e) => { ref = e.target.files[0]; const i = new Image(40, 40); i.src = URL.createObjectURL(ref); q('#shown').append(i); };
const t = q('#temp'); if (t) t.onclick = () => { if (how !== 'notemp') t.setAttribute('aria-pressed', 'true'); };
const words = { limit: 'You have reached your image limit. It resets at 18:40.', refused: 'Image generation is unavailable in this temporary chat. Switch to a regular chat to create it.' };
q('#send').onclick = async () => {
  const said = box.innerText; box.innerText = ''; const bytes = ref ? (await ref.arrayBuffer()).byteLength : 0, drawn = ref ? `<div><img src="${URL.createObjectURL(ref)}" width="110"></div>` : '';
  for (const e of document.querySelectorAll('.title')) e.textContent = e.dataset.whole ? said : said.slice(0, 40);
  q('#talk').insertAdjacentHTML('beforeend', `%(user)s`.replace('DRAWN', drawn).replace('TEXT', said.trim().split(', ').join(',</span> <span>'))); q('#shown').replaceChildren(); if (t) t.remove();
  await fetch('/sent', { method: 'POST', body: JSON.stringify({ said, bytes, where: location.href }) });
  q('#send').style.display = 'none'; q('#stop').style.display = 'inline-block';
  setTimeout(() => { q('#talk').insertAdjacentHTML('beforeend', `%(answer)s`.replace('ANSWER', words[how] || '<img id="made" src="/small.png" width="300"><p>Here it is: ' + said + '</p>'));
    if (!words[how]) setTimeout(() => { q('#made').src = '/whole.png'; }, 500);
    q('#stop').style.display = 'none'; q('#send').style.display = 'inline-block'; }, 600);
};
if (how === 'check') document.body.insertAdjacentHTML('beforeend', '<div class="cf-turnstile" style="width:300px;height:65px">Are you human?</div>');
if (how === 'login') document.body.insertAdjacentHTML('beforeend', '<button data-testid="login-button">Log in</button>');
if (how === 'money') q('#send').setAttribute('aria-label', 'Upgrade to Plus to send');
</script>'''
HEAD = '<!doctype html><meta charset="utf-8"><title>A page</title><body style="font:16px sans-serif;margin:0">'
FILE = '<input type="file" accept="image/*" style="display:none" id="file">'
# As the two pages were: parts with names.
OLD = HEAD + '''<div id="talk"></div>%(head)s<form onsubmit="return false"><div id="shown"></div>%(box)s''' + FILE + '''%(send)s</form><a href="/pay"><button aria-label="Upgrade your plan">Upgrade</button></a>''' + SCRIPT
# As they are since the first trial: no part of the conversation has a name; the title on top and the side list begin like the order, and the drawing lies over the text.
NOW = HEAD + '''<div style="display:flex;height:100vh"><nav style="width:180px"><p class="title"></p><p class="title" data-whole="1"></p><p>PRIVATE limit of images reached</p><img src="/whole.png?side" width="170"></nav>
<div style="flex:1;overflow:auto"><div><h1 class="title" data-whole="1" style="font-size:16px"></h1><div class="title" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis;width:200px" data-whole="1"></div></div>
<div id="talk"></div>%(head)s<form onsubmit="return false"><div id="shown"></div>%(box)s''' + FILE + '''%(send)s</form></div></div>''' + SCRIPT
# And as they may be tomorrow: not even the side list or the box where one writes say what they are.
NEXT = HEAD + '''<section style="display:flex;height:100vh"><section style="width:180px;height:100vh;overflow:auto"><div><b class="title" data-whole="1"></b></div><div>PRIVATE limit of images reached</div><img src="/whole.png?side" width="170"></section>
<section style="flex:1;overflow:auto"><section id="talk"></section>%(head)s<section><section id="shown"></section>%(box)s''' + FILE + '''%(send)s<small>Images may reach no limit of beauty</small></section></section></section>''' + SCRIPT
ROW = '<div style="display:flex;justify-content:flex-end"><div>DRAWN<div><div><span>TEXT</span></div></div><button>Copy</button></div></div>'
PAGES = {
    'chatgpt': dict(head='', box='<div id="prompt-textarea" class="ProseMirror" contenteditable="true" style="min-height:40px;border:1px solid"></div>', send='<button id="send" data-testid="send-button">^</button><button id="stop" data-testid="stop-button" style="display:none">o</button>',
                    user='<div data-message-author-role="user">DRAWN<p><span>TEXT</span></p></div>', answer='<div data-message-author-role="assistant">ANSWER</div>'),
    'gemini': dict(head='<button id="temp" data-test-id="temp-chat-button" aria-label="x">t</button>', box='<rich-textarea><div class="ql-editor" contenteditable="true" style="min-height:40px;border:1px solid"></div></rich-textarea>', send='<button id="send" class="send-button">^</button><button id="stop" class="send-button stop" style="display:none">o</button>',
                   user='<user-query style="display:block">DRAWN<p><span>TEXT</span></p></user-query>', answer='<model-response style="display:block">ANSWER</model-response>'),
}
BARE = dict(user=ROW, answer='<div><div>ANSWER</div></div>')
PLAIN = dict(box='<section contenteditable="true" style="min-height:40px;border:1px solid"></section>', send='<button id="send" aria-label="Enviar">^</button><button id="stop" aria-label="Detener" style="display:none">o</button>')
LOOKS = {'old': (OLD, {}), 'now': (NOW, BARE), 'next': (NEXT, {**BARE, **PLAIN})}


@unittest.skipUnless(CHROME and Image, 'GAME_FORGE_CHROME does not say where a headless Chromium is')
class Real(Folder):
    """The protocol as a browser speaks it, and eyes.js in a real page."""
    @classmethod
    def setUpClass(cls):
        cls.how, cls.look, cls.sent, cls.whole, small = 'fine', 'now', [], picture(1254, 1254), picture(200, 200)

        class Service(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def give(self, data, kind): self.send_response(200); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data)
            def do_GET(self):
                p = self.path.partition('?')[0]
                if p == '/whole.png': self.give(cls.whole, 'image/png')
                elif p == '/small.png': self.give(small, 'image/png')
                elif p in ('/chatgpt', '/gemini'): self.give((LOOKS[cls.look][0] % {**PAGES[p[1:]], **LOOKS[cls.look][1], 'how': cls.how}).encode(), 'text/html')
                else: self.give(b'another page', 'text/html')
            def do_POST(self): cls.sent.append(json.loads(self.rfile.read(int(self.headers['Content-Length'])))); self.give(b'{}', 'application/json')
        cls.web = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Service); threading.Thread(target=cls.web.serve_forever, daemon=True).start()
        cls.home = tempfile.TemporaryDirectory(**({'ignore_cleanup_errors': True} if sys.version_info >= (3, 10) else {})); origin = f'http://127.0.0.1:{cls.web.server_port}'
        cls.p = subprocess.Popen([CHROME, '--no-sandbox', '--remote-debugging-port=0', f'--user-data-dir={cls.home.name}', origin + '/users-own'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(200):
            if browser.port_of(Path(cls.home.name)): break
            time.sleep(.1)
        sites = {'chatgpt': {**browser.SITES['chatgpt'], 'origin': origin, 'start': origin + '/chatgpt?temporary-chat=true'}, 'gemini': {**browser.SITES['gemini'], 'origin': origin, 'start': origin + '/gemini'}}
        cls.patches = [mock.patch.dict(browser.SITES, sites), mock.patch.dict(browser.WAIT, {**FAST, 'load': 10, 'attach': 10, 'start': 10, 'picture': 20, 'quiet': 3, 'still': 1, 'user': 1, 'beat': .1})]
        for p in cls.patches: p.start()

    @classmethod
    def tearDownClass(cls):
        for p in cls.patches: p.stop()
        cls.p.terminate(); cls.p.wait(10); cls.web.shutdown(); cls.web.server_close(); cls.home.cleanup()

    def paint(self, service, how='fine', refs=(), via='direct', look='now'):
        type(self).how, type(self).look = how, look; self.sent.clear(); self.said, self.saw = [], []
        row = {'browser': 'Chrome', 'folder': Path(self.home.name), 'via': via, 'port': browser.port_of(Path(self.home.name))}
        self.assertTrue(browser.answers(row)); b = browser.connect(row, self.said.append)
        eyes = b.eyes; b.eyes = lambda *a, **k: self.saw.append(got := eyes(*a, **k)) or got
        try: return browser.Hand(b, service, self.said.append).paint('A jug,\nin four views', refs)
        finally:
            b.close(); end = time.time() + 5          # a browser with much to do takes a tab off its list some moments after it was closed
            while True:
                with urllib.request.urlopen(f"http://127.0.0.1:{row['port'][0]}/json/list") as r: self.tabs = [t['url'] for t in json.load(r) if t['type'] == 'page']
                if len(self.tabs) < 2 or time.time() > end: break
                time.sleep(.1)

    def test_both_services_in_every_page(self):
        ref = self.at / 'ref.png'; ref.write_bytes(picture(768, 768))
        for look in LOOKS:
            for service in PAGES:
                with self.subTest(f'{service} {look}'):
                    self.assertEqual(hashlib.sha256(self.paint(service, refs=[ref], look=look)).digest(), hashlib.sha256(self.whole).digest())
                    self.assertEqual([(x['said'].strip(), x['bytes']) for x in self.sent], [('A jug, in four views', ref.stat().st_size)])
                    self.assertEqual(len(self.tabs), 1); self.assertTrue(self.tabs[0].endswith('/users-own'))
                    self.assertNotIn('PRIVATE', json.dumps(self.saw)); self.assertNotIn('?side', json.dumps(self.saw)); self.assertIn('Here it is', self.saw[-1]['said'])

    @unittest.skipUnless(browser.wsl(), 'the bridge is only for WSL')
    def test_the_bridge_of_wsl(self):
        """PowerShell joins this same headless browser, not one of Windows. Without a reference: its path would be one of Windows."""
        with mock.patch.dict(browser.WAIT, {'allow': 60}): self.assertEqual(hashlib.sha256(self.paint('chatgpt', via='bridge')).digest(), hashlib.sha256(self.whole).digest())
        self.assertEqual(len(self.tabs), 1)

    def test_what_stops_it(self):
        rows = [('chatgpt', 'login', browser.Stop, 0), ('gemini', 'check', browser.Stop, 0), ('gemini', 'notemp', browser.Lost, 0), ('chatgpt', 'money', browser.Lost, 0)]
        for service, how, error, sent, look in [(*r, 'now') for r in rows] + [(s, h, e, 1, k) for k in LOOKS for s, h, e in (('chatgpt', 'limit', browser.Limit), ('gemini', 'limit', browser.Limit), ('chatgpt', 'refused', browser.Refused))]:
            with self.subTest(f'{service} {how} {look}'):
                with self.assertRaises(error) as e: self.paint(service, how, look=look)
                self.assertEqual(len(self.sent), sent); self.assertEqual(len(self.tabs), 1); self.assertNotIn('PRIVATE', json.dumps(self.saw))
                if how == 'limit': self.assertIn('18:40', str(e.exception))
                if how == 'money': self.assertIn('payment', str(e.exception))
                if how == 'refused': self.assertIn('temporary chat', str(e.exception))


if __name__ == '__main__': unittest.main()
