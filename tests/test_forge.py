"""python3 -m unittest discover tests   (Pillow is needed only where a picture is opened)"""
import contextlib
import http.client
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'game-forge'
CLI = SKILL / 'scripts' / 'forge.py'
sys.path.insert(0, str(SKILL / 'scripts'))

from forge import pages, painters, plan, start, ways
from forge.memory import Memory


def run(*args, cwd, fine=True):
    r = subprocess.run([sys.executable, str(CLI), *args], cwd=cwd, capture_output=True, text=True, encoding='utf-8')
    if 'needs Pillow' in r.stdout + r.stderr: raise unittest.SkipTest('no Pillow')
    if fine and r.returncode: raise AssertionError(r.stdout + r.stderr)
    return r


class Folder(unittest.TestCase):
    """Every test works in a folder whose name has spaces and an accent."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.at = Path(self.tmp.name) / 'mi juego ñ'; self.at.mkdir()
        self.addCleanup(self.tmp.cleanup)

    def forge(self, things=(), style=None):
        run('init', '--lang', 'en', '--family', 'toon', '--game', 'Testing', cwd=self.at)
        f = self.at / 'forge'
        if style: s = json.loads((f / 'style.json').read_text('utf-8')); s.update(style); (f / 'style.json').write_text(json.dumps(s), 'utf-8')
        p = json.loads((f / 'plan.json').read_text('utf-8')); p['things'] = list(things); p['bank'].update({'from': 'a bank', 'licence': 'CC0'}); (f / 'plan.json').write_text(json.dumps(p), 'utf-8')
        for t in things: d = f / 'things' / t['id']; d.mkdir(parents=True, exist_ok=True); (d / 'thing.json').write_text('{"name": "Somebody", "height": 1.7, "brief": "a person in a coat"}', 'utf-8')
        return plan.Forge(f)

    def sheet(self, f, id_, kind): d = f.at / 'things' / id_ / 'sheets'; d.mkdir(parents=True, exist_ok=True); (d / f'{kind}.png').write_bytes(b'\x89PNG\r\n\x1a\n')


ONE = {'id': 'keeper', 'kind': 'person', 'level': 'hero', 'sample': True}
TWO = {'id': 'pilot', 'kind': 'person'}


class Start(Folder):
    def test_empty_folder_leaves_everything_to_ask(self):
        found = start.scan(self.at); q = start.questions(found, 'es')
        self.assertTrue(found['empty']); self.assertEqual(len(q), 6)
        for x in q: self.assertTrue(x['proposal'] if isinstance(x, dict) else x[1])

    def test_reads_what_the_project_says(self):
        (self.at / 'package.json').write_text('{"dependencies":{"three":"^0.170.0"}}')
        (self.at / 'src').mkdir(); (self.at / 'src' / 'main.ts').write_text("const camera = new THREE.OrthographicCamera(-1, 1, 1, -1);")
        (self.at / 'DESIGN.md').write_text('# Look\nCel shaded, anime. Palette: night #1b2238, sand #e5c38a, coral #ff6f59, leaf #4f8f5b')
        (self.at / '.env').write_text('KEY=#abcdef'); (self.at / 'secrets.md').write_text('realistic #010203')
        found = start.scan(self.at)
        self.assertEqual(found['engine']['name'], 'three.js'); self.assertEqual(start.family_of(found), 'cel')
        self.assertIn('#1b2238', [v.lower() for v in found['palette'].values()])
        self.assertNotIn('010203', json.dumps(found)); self.assertNotIn('abcdef', json.dumps(found))
        self.assertLess(len(start.questions(found, 'en')), 6)
        s = start.draft(found, lang='en'); self.assertNotIn('engine', s['assumed']); self.assertEqual(plan.style_lacks(s), [])

    def test_every_family_gives_a_whole_style(self):
        for fam in start.FAMILIES: self.assertEqual(plan.style_lacks(start.draft(start.scan(self.at), fam)), [], fam)

    def test_init_never_writes_over(self):
        self.forge([ONE]); before = (self.at / 'forge' / 'plan.json').read_text('utf-8'); run('init', cwd=self.at)
        self.assertEqual(before, (self.at / 'forge' / 'plan.json').read_text('utf-8'))


class Verdicts(Folder):
    def test_the_road(self):
        f = self.forge(); self.assertEqual(f.next()[0], 'plan')
        f = self.forge([{**ONE, 'sample': False}, TWO]); self.assertEqual(f.next()[0], 'samples')
        f = self.forge([ONE, TWO]); self.assertEqual(f.next()[0], 'painter')
        painters.agree(f, 'hand'); self.assertEqual(f.next()[0], 'sheets')
        self.sheet(f, 'keeper', 'turnaround'); self.assertEqual(f.next()[0], 'idea'); self.assertEqual(pages.lacks(f, 'idea'), [])
        with self.assertRaises(SystemExit): f.may_paint('pilot')
        f.answer('idea', 'yes', '', 'chat'); f.may_paint('pilot'); self.assertEqual(f.next()[0], 'bones')
        f.plan['bank']['file'] = 'bank.glb'; self.assertEqual(f.next()[0], 'trial')
        (f.at / 'pages' / 'trial.json').write_text('{"pieces": [{"thing": "keeper"}]}', 'utf-8')
        f.answer('trial', 'yes', 'good', 'page'); self.assertEqual(f.next()[0], 'make')
        done = {k[1] for k, e in f.last_steps().items() if k[0] == 'keeper' and e['verdict'] == 'pass'}     # what was on a page is not made twice
        self.assertEqual(done, {'turnaround', 'clay', 'poses', 'hair', 'paint', 'bones'}); self.assertIn('head', f.next()[1])

    def test_again_needs_words_and_a_rule(self):
        f = self.forge([ONE]); painters.agree(f, 'hand'); self.sheet(f, 'keeper', 'turnaround')
        with self.assertRaises(SystemExit): f.answer('idea', 'again', '  ')
        f.answer('idea', 'again', 'too shiny'); self.assertEqual(f.next()[0], 'learn'); self.assertEqual(f.round('idea'), 2)
        with self.assertRaises(SystemExit): f.may_paint('keeper')
        self.assertTrue(pages.lacks(f, 'idea'))
        f.memory.learn('all', 'metal is dull'); self.assertEqual(f.next()[0], 'idea')
        self.assertIn('too shiny', pages.idea(f)); self.assertIn('metal is dull', pages.idea(f))

    def test_a_new_session_remembers(self):
        f = self.forge([ONE]); f.answer('idea', 'yes', 'love the coat'); g = plan.Forge(f.at)
        self.assertTrue(g.approved('idea')); self.assertIn('love the coat', g.memory.at.read_text('utf-8'))

    def test_the_users_redo_reaches_the_memory(self):
        f = self.forge([ONE]); f.gate('keeper', 'clay', 'redo', 'user', 'the chin is a needle')
        self.assertIn('chin', f.memory.rows['open'][0][1])

    def test_cost_counts_what_is_left(self):
        f = self.forge([ONE, TWO]); a = plan.cost(f); self.sheet(f, 'keeper', 'turnaround'); b = plan.cost(f)
        self.assertEqual(a['pieces'], 2); self.assertEqual(a['pictures_left'] - b['pictures_left'], 1)


class Remembering(Folder):
    def test_rules_go_where_they_hold(self):
        m = Memory(self.at); m.learn('all', 'no gold'); m.learn('person, outfit', 'hands are large'); m.learn('keeper', 'the beard is white')
        m = Memory(self.at)
        self.assertEqual(m.rules('creature'), ['no gold']); self.assertEqual(len(m.rules('person', 'keeper')), 3)
        self.assertIn('1) no gold.', m.order('creature'))

    def test_inside_every_order(self):
        f = self.forge([ONE, TWO]); f.memory.learn('person', 'the boots are never clean')
        self.assertIn('the boots are never clean', run('order', 'keeper', 'turnaround', cwd=self.at).stdout)
        self.assertIn('the boots are never clean', run('brief', 'keeper', 'clay', cwd=self.at).stdout)
        run('orders', cwd=self.at); self.assertIn('the boots are never clean', (f.at / 'orders' / '01_keeper.turnaround.txt').read_text('utf-8'))

    def test_a_line_written_by_hand_counts(self):
        m = Memory(self.at); m.learn('all', 'a'); t = m.at.read_text('utf-8').replace('- [all] a', '- [all] a\n- [place] no palm trees'); m.at.write_text(t, 'utf-8')
        self.assertEqual(Memory(self.at).rules('place'), ['a', 'no palm trees'])


class Painters(Folder):
    def test_the_browser_needs_the_users_words(self):
        f = self.forge([ONE])
        with self.assertRaises(SystemExit) as e: painters.agree(f, 'browser', 'chatgpt')
        self.assertIn('https://', str(e.exception))
        self.assertEqual(painters.agree(f, 'browser', 'gemini', words='yes, together')['mode'], 'together')

    def test_paint_obeys_what_was_agreed(self):
        f = self.forge([ONE]); painters.agree(f, 'hand'); r = run('paint', 'keeper', 'turnaround', cwd=self.at, fine=False)
        self.assertNotEqual(r.returncode, 0); self.assertIn('hand', r.stdout + r.stderr)

    def test_the_inbox(self):
        f = self.forge([ONE]); box = f.at / 'inbox'; box.mkdir(exist_ok=True)
        try: from PIL import Image
        except ImportError: self.skipTest('no Pillow')
        for n in ('keeper.turnaround.png', 'nobody.turnaround.png'): Image.new('RGB', (64, 64), (200, 200, 200)).save(box / n)
        placed, lost = painters.empty_inbox(f)
        self.assertTrue(f.sheet_of(ONE).exists()); self.assertEqual(len(placed), 1); self.assertEqual([str(x) for x in lost], ['nobody.turnaround.png'])


class Sheets(Folder):
    def test_ordering_again_loses_nothing(self):
        try: from PIL import Image
        except ImportError: self.skipTest('no Pillow')
        if os.name == 'nt': self.skipTest('the pretended Codex is a shell script')
        f = self.forge([ONE]); painters.agree(f, 'codex'); home = self.at / 'codex'; (home / 'bin').mkdir(parents=True); made = home / 'generated_images' / 'ab-1'; made.mkdir(parents=True)
        (home / 'bin' / 'codex').write_text(f'#!/bin/sh\ncat > /dev/null\necho "session id: ab-1"\n[ -e "{home}/next.png" ] && cp "{home}/next.png" "{made}/one.png"\n'); (home / 'bin' / 'codex').chmod(0o755)
        env = {**os.environ, 'PATH': f"{home / 'bin'}:{os.environ['PATH']}", 'CODEX_HOME': str(home)}; at = f.at / 'things' / 'keeper' / 'sheets'
        go = lambda: subprocess.run([sys.executable, str(CLI), 'paint', 'keeper', 'turnaround'], cwd=self.at, capture_output=True, text=True, env=env)
        for n, rule in enumerate(('red', 'green', 'blue')):
            f.memory.learn('keeper', f'the coat is {rule}'); Image.new('RGB', (64, 64), rule).save(home / 'next.png'); r = go(); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for name, rule in (('turnaround.before-1', 'red'), ('turnaround.before-2', 'green'), ('turnaround', 'blue')):
            self.assertEqual(Image.open(at / f'{name}.png').getpixel((9, 9)), Image.new('RGB', (1, 1), rule).getpixel((0, 0))); self.assertIn(f'coat is {rule}', (at / f'{name}.order.txt').read_text('utf-8'))
        (home / 'next.png').unlink(); (made / 'one.png').unlink(); self.assertNotEqual(go().returncode, 0)
        self.assertEqual(len(list(at.glob('*.png'))), 3, 'an order that failed moved the sheet'); self.assertIn('blue', (at / 'turnaround.order.txt').read_text('utf-8'))

    def test_what_the_sheets_ask_for(self):
        f = self.forge([ONE]); (f.at / 'things' / 'keeper' / 'thing.json').write_text(json.dumps({'name': 'The keeper', 'brief': 'a person', 'extra': {'hands': 'both hands, back and palm'}}), 'utf-8')
        say = lambda s, fine=True: run('order', 'keeper', s, cwd=self.at, fine=fine).stdout
        self.assertIn('three times', say('turnaround')); self.assertNotIn('four', say('turnaround').split('STYLE')[0].lower() + say('turnaround').split('Show')[1])
        head = say('head'); self.assertIn('bare down to the collar bones', head); self.assertIn('no shadow painted', head); self.assertNotIn('same The', head)
        self.assertIn('loose locks', say('locks')); self.assertIn('back and palm', say('hands'))
        r = run('order', 'keeper', 'feet', cwd=self.at, fine=False); self.assertNotEqual(r.returncode, 0); self.assertIn('"extra"', r.stdout + r.stderr); self.assertIn('hands', r.stdout + r.stderr)

    def test_a_rule_for_one_sheet_of_one_thing(self):
        m = Memory(self.at); m.learn('keeper.head, pilot', 'no scarf'); m.learn('keeper', 'a grey beard')
        self.assertEqual(m.rules('keeper', 'person', 'head'), ['no scarf', 'a grey beard']); self.assertEqual(m.rules('keeper', 'person', 'turnaround'), ['a grey beard'])
        self.assertEqual(m.rules('other', 'person', 'head'), []); self.assertEqual(m.rules('pilot', 'person', 'faces'), ['no scarf'])

    def test_the_head_goes_on_the_page(self):
        f = self.forge([ONE, TWO], {'family': 'realistic', 'assumed': []}); painters.agree(f, 'hand'); self.assertEqual(plan.to_paint(f), [('keeper', 'turnaround')])
        self.sheet(f, 'keeper', 'turnaround'); self.assertEqual(f.next()[0], 'sheets'); self.assertIn('head', f.next()[1]); self.assertEqual(plan.to_paint(f), [('keeper', 'head')])
        self.sheet(f, 'keeper', 'head'); self.assertEqual(f.next()[0], 'idea'); page = pages.idea(f)
        self.assertIn('sheets/turnaround.png', page); self.assertIn('sheets/head.png', page)
        f.answer('idea', 'yes'); self.assertEqual({e['step'] for e in f.log() if 'step' in e}, {'turnaround', 'head'})
        f.style['family'] = 'toon'; self.assertEqual(f.first_sheets(ONE), ('turnaround', 'crowd'))

    def test_one_piece_is_not_a_whole_game(self):
        for lang, whole in (('en', 'whole game'), ('es', 'juego entero')):
            f = self.forge([ONE]); f.style['language'] = lang; self.sheet(f, 'keeper', 'turnaround'); f.plan['things'] = [ONE]; self.assertNotIn(whole, pages.idea(f))
            f.plan['things'] = [ONE, TWO, {'id': 'x', 'kind': 'object'}]; self.assertIn(whole, pages.idea(f)); self.assertNotIn('{', re.sub(r'(?s)<script.*?</script>|<style.*?</style>', '', pages.idea(f)))


class Bones(unittest.TestCase):
    def test_the_table_and_the_rule_agree(self):
        text = (SKILL / 'references' / 'bones.md').read_text('utf-8')
        for w in ways.WAYS:
            if w != 'own': self.assertIn(f'`{w}`', text, w)
        self.assertIn('1 January 2027', text)

    def test_mixamo_never_for_the_browser(self):
        has = {'system': 'Linux', 'blender': True, 'card_gb': 24, 'node': True}; things = [{'id': 'a', 'kind': 'person'}]
        self.assertNotIn('mixamo', dict(ways.choose(things, {'engine': 'three.js', 'family': 'toon'}, has))); self.assertIn('mixamo', dict(ways.choose(things, {'engine': 'Unity', 'family': 'toon'}, has)))


class Server(Folder):
    def setUp(self):
        super().setUp(); self.f = self.forge([ONE]); painters.agree(self.f, 'hand'); self.sheet(self.f, 'keeper', 'turnaround')
        (self.f.at / '.hidden.png').write_bytes(b'x'); (self.at / 'outside.png').write_bytes(b'x')
        self.desk = pages.Desk(self.f, 'idea'); threading.Thread(target=self.desk.serve_forever, daemon=True).start()
        self.addCleanup(self.desk.server_close); self.addCleanup(self.desk.shutdown)

    def ask(self, path, method='GET', body=None, key=True, **head):
        c = http.client.HTTPConnection('127.0.0.1', self.desk.server_port, timeout=5)
        c.request(method, (f'/{self.desk.key}/' if key else '/') + path, body, {k.replace('_', '-'): v for k, v in head.items()}); r = c.getresponse(); data = r.read(); c.close(); return r, data

    def say(self, what, **head):
        return self.ask('answer', 'POST', json.dumps(what), **{'content_type': 'application/json', 'x_forge_key': self.desk.second, **head})[0].status

    def test_only_this_computer(self): self.assertEqual(self.desk.server_address[0], '127.0.0.1')

    def test_serves_the_page_and_its_files(self):
        r, page = self.ask(''); self.assertEqual(r.status, 200); self.assertIn("default-src 'none'", r.headers['Content-Security-Policy']); self.assertIn(b'Testing', page)
        for p in ('look/page.css', 'look/colours.css', 'look/answer.js', 'vendor/three/build/three.module.js', 'vendor/archivo/archivo-latin.woff2', 'files/things/keeper/sheets/turnaround.png'): self.assertEqual(self.ask(p)[0].status, 200, p)

    def test_refuses_the_rest(self):
        for p in ('files/style.json', 'files/memory.md', 'files/.hidden.png', 'files/../../outside.png', 'files/%2e%2e/outside.png', 'vendor/../scripts/forge.py', 'etc/passwd', 'files//etc/passwd'): self.assertEqual(self.ask(p)[0].status, 404, p)
        self.assertEqual(self.ask('', key=False)[0].status, 404)

    def test_a_link_out_of_the_folder_is_not_followed(self):
        try: (self.f.at / 'link.png').symlink_to(self.at / 'outside.png')
        except OSError: self.skipTest('no links here')
        self.assertEqual(self.ask('files/link.png')[0].status, 404)

    def test_another_name_or_page_is_refused(self):
        self.assertEqual(self.ask('', host='evil.example')[0].status, 404)
        yes = {'page': 'idea', 'verdict': 'yes', 'words': ''}
        self.assertEqual(self.say(yes, origin='https://evil.example'), 403); self.assertEqual(self.say(yes, x_forge_key='guess'), 403); self.assertEqual(self.say(yes, content_type='text/plain'), 403)
        self.assertIsNone(self.f.last('idea'))

    def test_answers(self):
        self.assertEqual(self.say({'page': 'trial', 'verdict': 'yes'}), 400); self.assertEqual(self.say({'page': 'idea', 'verdict': 'again', 'words': ' '}), 400); self.assertEqual(self.say({'page': 'idea', 'verdict': 'yes', 'words': 'x' * 30000}), 413)
        self.assertEqual(self.say({'page': 'idea', 'verdict': 'yes', 'words': 'más grande'}), 200); self.say({'page': 'idea', 'verdict': 'again', 'words': 'twice'})
        self.assertEqual(self.f.last('idea')['verdict'], 'yes'); self.assertEqual(self.f.last('idea')['note'], 'más grande')

    def test_the_chat_closes_the_page(self):
        desk = pages.Desk(self.f, 'idea'); got = []
        t = threading.Thread(target=lambda: got.append(desk.wait(.01))); t.start()
        import time; time.sleep(.5); plan.Forge(self.f.at).answer('idea', 'yes', 'from the chat', 'chat'); t.join(10)
        self.assertEqual(got[0]['note'], 'from the chat')

    def test_text_cannot_become_code(self):
        f = self.forge([{**ONE, 'name': '<script>x</script>', 'why': '"><img src=x onerror=y>'}]); page = pages.idea(f)
        self.assertNotIn('<script>x', page); self.assertNotIn('<img src=x', page)


class Words(unittest.TestCase):
    def test_both_languages_say_the_same_things(self):
        w = json.loads((SKILL / 'assets' / 'pages' / 'words.json').read_text('utf-8')); self.assertEqual(set(w['en']), set(w['es']))
        for k in w['en']: self.assertEqual(sorted(re.findall(r'{\w+}', w['en'][k])), sorted(re.findall(r'{\w+}', w['es'][k])), k)


class Package(unittest.TestCase):
    def test_manifests(self):
        p, m = (json.loads((ROOT / '.claude-plugin' / f'{n}.json').read_text('utf-8')) for n in ('plugin', 'marketplace'))
        self.assertEqual(p['name'], m['plugins'][0]['name']); self.assertNotIn('version', m['plugins'][0]); self.assertIn(p['version'], (ROOT / 'CHANGELOG.md').read_text('utf-8'))

    def test_the_skill_says_what_it_is_within_its_limits(self):
        s = (SKILL / 'SKILL.md').read_text('utf-8'); d = re.search(r'^description: (.*)$', s, re.M)[1]
        self.assertLessEqual(len(d), 1536); self.assertIn('3D skill for Claude Code', d); self.assertLess(s.count('\n'), 500)

    def test_every_link_leads_somewhere(self):
        for f in [*ROOT.glob('*.md'), *SKILL.rglob('*.md')]:
            for to in re.findall(r'\]\(([^)#\s]+)(?:#[^)]*)?\)', f.read_text('utf-8')):
                if not re.match(r'https?:|mailto:', to): self.assertTrue((f.parent / to).exists(), f'{f.name} -> {to}')

    def test_every_command_named_exists(self):
        known = set(re.findall(r"cmd == '([\w-]+)'", CLI.read_text('utf-8'))) | set(re.findall(r"'([\w-]+)'", ' '.join(re.findall(r'cmd in \(([^)]*)\)', CLI.read_text('utf-8'))))) | {'help'}
        for f in SKILL.rglob('*.md'):
            for c in re.findall(r'\$F ([a-z][\w-]*)', f.read_text('utf-8')): self.assertIn(c, known, f'{f.name}: {c}')

    def test_reads_in_python_3_9(self):
        import ast
        for f in [*SKILL.rglob('*.py'), *(ROOT / 'examples').rglob('*.py')]:
            ast.parse(f.read_text('utf-8'), feature_version=(3, 9))


if __name__ == '__main__': unittest.main()
