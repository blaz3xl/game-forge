"""python3 -m unittest discover tests   (Pillow is needed only where a picture is opened)"""
import few  # noqa: F401, before numpy
import contextlib
import http.client
import importlib.util
import io
import json
import math
import os
import random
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

from forge import pages, painters, plan, shape, start, stone, ways
from forge.memory import Memory

PILLOW = unittest.skipUnless(importlib.util.find_spec('PIL'), 'no Pillow')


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

    def game(self, name, **files):
        at = self.at / name; (at / 'src').mkdir(parents=True)
        for f, t in files.items(): p = at / f.replace('__', '/').replace('_dot_', '.'); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t, 'utf-8')
        return start.scan(at)

    def test_flat_or_deep_is_read_and_a_flat_engine_is_no_style(self):
        deps = lambda n: json.dumps({'dependencies': {n: '^1.0.0'}}); ids = lambda g: [q['id'] for q in start.questions(g, 'es')]
        g = self.game('side', package_dot_json=deps('phaser'), src__main_dot_js='new Phaser.Game({}); // side scroller platformer')
        self.assertEqual(g['kind']['is'], '2D'); self.assertEqual(start.family_of(g), ''); self.assertIn('look', ids(g)); self.assertNotIn('kind', ids(g)); self.assertIn('flat2d.md', ' '.join(start.tell(g)))
        q = next(q for q in start.questions(g, 'es') if q['id'] == 'weight'); self.assertIn('hoja', q['ask']); self.assertNotIn('caras', q['proposal']); s = start.draft(g); self.assertEqual(s['kind'], '2D'); self.assertEqual(plan.style_lacks(s), [])
        g = self.game('iso', package_dot_json=deps('pixi.js'), src__main_dot_js='// isometric farm'); self.assertEqual((g['kind']['is'], start.family_of(g)), ('2D', ''))
        g = self.game('dots', package_dot_json=deps('phaser'), src__main_dot_js='new Phaser.Game({pixelArt: true})'); self.assertEqual(start.family_of(g), 'pixel'); self.assertNotIn('look', ids(g))
        g = self.game('drawn', package_dot_json=deps('phaser'), README_dot_md='An anime game, its sprites drawn by hand.'); self.assertEqual(start.family_of(g), 'cel')

    def test_flat_figures_in_a_world_with_depth_and_a_fixed_side(self):
        three = '{"dependencies":{"three":"1"}}'
        g = self.game('flat', package_dot_json=three, src__main_dot_js='const c = new THREE.OrthographicCamera(); const hero = new THREE.Sprite();'); self.assertEqual(g['kind']['is'], '2.5D'); self.assertIn('main.js:1', g['kind']['where'])
        g = self.game('fixed', package_dot_json=three, src__main_dot_js='const c = new THREE.OrthographicCamera();'); self.assertEqual(g['kind']['is'], '2.5D'); self.assertNotIn('flat2d.md', ' '.join(start.tell(g)))
        g = self.game('round', package_dot_json=three, src__main_dot_js='const c = new THREE.PerspectiveCamera(50); const spark = new THREE.Sprite();'); self.assertEqual(g['kind']['is'], '3D')
        g = self.game('godot', project_dot_godot='', src__hero_dot_tscn='[node name="Hero" type="CharacterBody2D"]'); self.assertEqual(g['kind']['is'], '2D')
        g = self.game('two', project_dot_godot='', src__a_dot_tscn='type="CharacterBody2D"', src__b_dot_tscn='type="CharacterBody3D"'); self.assertEqual(g['kind']['is'], ''); self.assertIn('two things', g['kind']['why']); self.assertEqual(start.questions(g)[0]['id'], 'kind')

    def test_the_colours_and_the_height_that_the_code_says_win_over_the_family(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t); (r / 'src').mkdir(); (r / 'src' / 'style.js').write_text("export const C = { sky: 0x9fd8ff, grass: 0x7fce5a, sand: 0xf2dfa0, sea: 0x3fa7d6, hair: 0xe8527a };"); (r / 'src' / 'hana.js').write_text('/** Hana: 1.55 m, looks towards +z */')
            d = start.draft(start.scan(r), 'cel'); self.assertEqual(d['palette']['sky'], '#9fd8ff'); self.assertEqual(len(d['palette']), 5); self.assertEqual(d['person'], 1.55); self.assertNotIn('palette', d['assumed']); self.assertNotIn('person', d['assumed'])
            self.assertIn('person', start.draft(start.scan(r / 'src' / '..' / 'none'), 'cel')['assumed'])

    def test_nothing_read_is_the_first_question_and_there_are_still_six(self):
        g = start.scan(self.at); q = start.questions(g, 'es'); self.assertEqual(g['kind']['is'], ''); self.assertEqual(len(q), 6); self.assertIn('2.5D', q[0]['ask']); self.assertIn('dibujos planos', q[0]['ask']); self.assertIn('kind', start.draft(g)['assumed'])

    def test_an_engine_copied_into_the_folder_is_not_the_games_code(self):
        engine = 'class OrthographicCamera {} // isometric'; g = self.game('copied', index_dot_html='<script type="module">import * as T from "./lib/three.module.js"</script>', lib__three_dot_module_dot_js=engine, src__lib__three_dot_module_dot_js=engine, src__main_dot_js='const c = new THREE.PerspectiveCamera(50);')
        self.assertEqual(g['engine']['name'], 'three.js'); self.assertEqual([c['where'] for c in g['camera']], ['src/main.js:1']); self.assertEqual(g['kind']['is'], '3D')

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

    def test_an_extra_sheet_is_judged_too(self):
        f = self.forge([ONE]); (f.at / 'things' / 'keeper' / 'thing.json').write_text(json.dumps({'name': 'The keeper', 'extra': {'hands': 'both hands'}}), 'utf-8')
        f.gate('keeper', 'hands', 'pass', 'me'); self.sheet(f, 'keeper', 'locks'); f.gate('keeper', 'locks', 'redo', 'me', 'curls with holes'); self.assertEqual(f.last_steps()['keeper', 'hands']['verdict'], 'pass')
        with self.assertRaises(SystemExit) as no: f.gate('keeper', 'feet', 'pass', 'me')
        self.assertIn('hands', str(no.exception))

    def test_the_trial_shows_the_face_and_the_gesture(self):
        f = self.forge([ONE]); (f.at / 'things' / 'keeper' / 'out').mkdir(parents=True, exist_ok=True); (f.at / 'things' / 'keeper' / 'out' / 'k.glb').write_bytes((SKILL / 'assets' / 'bank' / 'starter-human.glb').read_bytes())
        piece = {'thing': 'keeper', 'file': 'things/keeper/out/k.glb', 'clips': [{'name': 'Idle'}]}; say = lambda: ((f.at / 'pages' / 'trial.json').write_text(json.dumps({'pieces': [piece]}), 'utf-8'), ' '.join(pages.lacks(f, 'trial')))[1]
        self.assertIn('the face from near', say()); self.assertIn('gesture at its height', say())
        piece['looks'] = [{'of': 'face', 'clip': 'Idle'}, {'of': 'gesture', 'clip': 'Dance', 'at': 1}]; self.assertIn("'Dance'", say()); self.assertNotIn('the face from near', say())
        piece['looks'][1]['clip'] = 'Greet'; self.assertNotIn('look', say()); self.assertIn('data-looks="0"', pages.trial(f)); self.assertIn('The gesture, at its height', pages.trial(f))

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
        has = {'system': 'Linux', 'card_gb': 24, 'node': True}; things = [{'id': 'a', 'kind': 'person'}]
        self.assertNotIn('mixamo', dict(ways.choose(things, {'engine': 'three.js', 'family': 'toon'}, has))); self.assertIn('mixamo', dict(ways.choose(things, {'engine': 'Unity', 'family': 'toon'}, has)))


class Made(unittest.TestCase):
    """What the forge makes with its own hands: written, read again and judged."""
    BANK = SKILL / 'assets' / 'bank' / 'starter-human.glb'
    LEGS = [(a + s, b + s, r) for s in ('_l', '_r') for a, b, r in (('thigh', 'calf', .11), ('calf', 'foot', .09))]

    def setUp(self):
        try: import PIL                                                            # noqa: F401
        except ImportError: self.skipTest('no Pillow')
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.at = Path(t.name)

    def square(self, **how):
        from forge.shape import Part
        p = Part('wall', [(-.5, 0, 0), (.5, 0, 0), (.5, 1, 0), (-.5, 1, 0)], [(0, 1, 2), (0, 2, 3)], '#808080'); p.uv = [((0, 1), (1, 1), (1, 0)), ((0, 1), (1, 0), (0, 0))]
        return p.set(**how)

    def test_a_bank_without_a_body_is_filmed(self):
        r = run('film', str(self.BANK), str(self.BANK), 'Walk', '--frames', '3', '--px', '120', '--out', str(self.at / 'walk'), cwd=self.at); self.assertIn('walk.png', r.stdout)
        from PIL import Image
        self.assertGreater(len(Image.open(self.at / 'walk.png').convert('RGB').getcolors(99999)), 20, 'nothing was drawn')
        r = run('film', str(self.BANK), str(self.BANK), 'Nothing', cwd=self.at, fine=False); self.assertIn('Walk', r.stdout + r.stderr)
        r = run('joints', str(self.BANK), str(self.BANK), 'Walk', cwd=self.at, fine=False); self.assertIn('no body', r.stdout + r.stderr)

    def test_paint_in_webp_is_seen_and_compared(self):
        from PIL import Image, ImageDraw
        from forge import glb, judge, look
        im = Image.new('RGB', (64, 64), (30, 90, 160)); im.save(self.at / 'a.webp', lossless=True); ImageDraw.Draw(im).rectangle((20, 20, 40, 40), fill=(200, 40, 30)); im.save(self.at / 'b.webp', lossless=True)
        for n in 'ab': glb.write(self.at / f'{n}.glb', [self.square(image=str(self.at / f'{n}.webp'))])
        glb.write(self.at / 'c.glb', [self.square(image=str(self.at / 'a.webp'), rough=.2)])
        s = look.load(self.at / 'a.glb'); self.assertIsNotNone(s[0].image); c = look.draw(s, px=60).getpixel((30, 30)); self.assertGreater(c[2], c[0] + 40)
        say = lambda a, b: ' '.join(judge.versus(self.at / f'{a}.glb', self.at / f'{b}.glb'))
        self.assertIn('nothing changed', say('a', 'a')); self.assertIn('repainted wall', say('a', 'b')); self.assertNotIn('untouched nothing', say('a', 'b')); self.assertIn('roughness', say('a', 'c'))

    def test_glass_and_a_flame_with_its_colour(self):
        from forge import glb, look
        glass, flame, back = self.square(clear=.8, rough=.1).move(z=.1), self.square(glow=4., glow_tone='#ff8020'), self.square().move(z=-.1); flame.name, back.name = 'flame', 'back'
        for p in (glass, flame, back): p.uv = None
        back.tones = ['#d02020'] * 2; lamp = self.square(glow=.5); lamp.uv = None; lamp.tones = ['#2040ff'] * 2
        glb.write(self.at / 'x.glb', [glass, flame, lamp]); m = glb.Glb(self.at / 'x.glb').doc['materials']
        self.assertEqual(m[0]['alphaMode'], 'BLEND'); self.assertAlmostEqual(m[0]['pbrMetallicRoughness']['baseColorFactor'][3], .2)
        r, g, b = m[1]['emissiveFactor']; self.assertTrue(r > g > b); self.assertEqual(m[1]['extensions']['KHR_materials_emissive_strength']['emissiveStrength'], 4)
        r, g, b = m[2]['emissiveFactor']; self.assertGreater(b, 4 * r, 'it does not shine in its own colour')
        seen = look.draw(look.of([glass, back]), px=60).getpixel((30, 30)); self.assertGreater(seen[0], 1.5 * seen[1], 'the red wall is not seen through the glass')

    def test_no_knee_between_two_strips_and_what_hangs_hangs(self):
        import math
        from forge.mat import apply, inverse
        from forge.rig import Rig
        from forge.shape import add, clamp, dot, mix, mul, size, sub
        r = Rig(self.BANK); n = 10
        for i in range(n):
            a = math.radians(-162 + 36 * i); r.hang(f'skirt{i}', 'pelvis', [(math.sin(a) * (.17 + .03 * k), .98 - .17 * k, math.cos(a) * (.15 + .03 * k) - .02) for k in range(4)])
        h = r.at('hand_r'); r.hang('lamp', 'hand_r', [h, add(h, (0, 0, .3))])
        r.sway('Walk', keep_out=self.LEGS, loop=True, only='skirt', closed='skirt').sway('Greet', stiff=0, loop=False, only='lamp'); low = 9.
        where = lambda w, c, k: w[c['ids'][k]][12:15] if k < 3 else apply(w[c['ids'][-1]], apply(inverse(r.bind[c['ids'][-1]]), c['points'][-1]))
        for k in range(20):
            w = r.world('Walk', r.length('Walk') * k / 20)
            for c, d in zip(r.chains[:n - 1], r.chains[1:n]):
                for l in (1, 2, 3):
                    for f in (0, .25, .5, .75):
                        p = mix(where(w, c, l), where(w, d, l), f)
                        for a, b, rad in self.LEGS:
                            a, b = w[r.find(a)][12:15], w[r.find(b)][12:15]; ab = sub(b, a); low = min(low, size(sub(p, add(a, mul(ab, clamp(dot(sub(p, a), ab) / dot(ab, ab)))))) - rad)
        self.assertGreater(low, -.015, 'a knee comes out of the coat'); c = r.chains[-1]; w = r.world('Greet', 0)
        end = apply(w[c['ids'][0]], apply(inverse(r.bind[c['ids'][0]]), c['points'][1])); self.assertLess(end[1], w[c['ids'][0]][13] - .295, 'the lantern begins lying on its side')

    def test_a_clip_is_bent_and_a_gesture_is_judged(self):
        from forge import glb, judge
        from forge.rig import Rig
        from forge.shape import dot, sub, unit
        r, was = Rig(self.BANK), Rig(self.BANK); r.bend('Idle', 'Old', feet=.5, stand=.6, shoulders=6, rest='l', lean=8)
        for t in (0., 1.3):
            a, b = was.world('Idle', t), r.world('Old', t); at = lambda w, *what: w[r.role(*what)][12:15]
            side = unit([x if i != 1 else 0 for i, x in enumerate(sub(at(a, 'thigh'), at(a, 'thigh', 'r')))]); apart = lambda w: dot(sub(at(w, 'foot'), at(w, 'foot', 'r')), side)     # the body stands turned
            self.assertAlmostEqual(apart(b), .5 * apart(a), delta=.02)
            self.assertAlmostEqual(at(b, 'foot')[1], at(a, 'foot')[1], delta=.01); self.assertGreater(at(b, 'hips')[1], at(a, 'hips')[1]); self.assertLess(abs(at(b, 'hand')[0] - at(b, 'arm')[0]), .14)
        short = r.reach('Old', 'r', when=[(0, 0), (1, 1), (2, 1), (3, 0)], name='Lift'); self.assertLess(short, .02); self.assertAlmostEqual(at(r.world('Lift', 0), 'hand', 'r')[1], at(r.world('Old', 0), 'hand', 'r')[1], delta=.01)
        glb.write(self.at / 'old.glb', [], r, clips=['Old', 'Lift'])
        self.assertTrue(judge.gesture(self.at / 'old.glb', 'Lift', 'light', out=self.at / 'g.png')[1]); lines, fine = judge.gesture(self.at / 'old.glb', 'Old', 'light'); self.assertFalse(fine); self.assertIn('below the eyes', ' '.join(lines))
        r = run('bend', str(self.BANK), 'Idle', '--feet', '.5', '--rest', 'l', '--frames', '1', '--out', str(self.at / 'b.png'), cwd=self.at); self.assertIn("rig.bend('Idle', feet=0.5, rest='l')", r.stdout)

    def test_a_dead_one_rests_on_its_body_and_not_on_its_elbow(self):
        from forge import glb, judge, look
        from forge.rig import Rig
        r = Rig(self.BANK); trunk = shape.tube('trunk', [r.at('pelvis'), r.at('spine_03')], .12, sides=10, steps=6); trunk.bones = ('pelvis', 'spine_01', 'spine_02', 'spine_03'); arm = shape.tube('arm', [r.at('lowerarm_l'), r.at('hand_l')], .04); arm.bones = ('lowerarm_l',); foot = shape.tube('foot', [(0, 0, 0), (0, .1, 0)], .04); foot.bones = ('foot_l',)
        def lies(up):
            q = Rig(self.BANK); hips = q.find('pelvis'); q.clips['Death'] = [(i, w, t, [(v[0], v[1], v[2] + up) for v in vs] if i == hips and w == 'translation' else vs, h) for i, w, t, vs, h in q.clips['Death']]
            f = self.at / f'{up}.glb'; glb.write(f, [trunk, arm, foot], q, clips=['Death', 'Idle']); a = Rig(f); return judge.lying(a, [s for s in look.load(f)], 'Death'), judge.lying(a, look.load(f), 'Idle'), judge.joints(f, f, 'Death', 3)
        low, standing, _ = lies(0.); high, _, (lines, fine) = lies(.3); self.assertIsNone(standing); self.assertIsNotNone(low); self.assertLess(low, .03); self.assertGreater(high, low + .1); self.assertFalse(fine); self.assertIn('it floats', ' '.join(lines))

    def test_joints_names_the_bones(self):
        from forge import body, glb, judge
        from forge.rig import Rig
        r = Rig(self.BANK); glb.write(self.at / 'a.glb', [body.arm(r, 'l'), body.leg(r, 'l')], r, clips=['Idle']); r.bend('Idle', rest='l'); r.notes.clear(); glb.write(self.at / 'b.glb', [body.arm(r, 'l'), body.leg(r, 'l')], r, clips=['Idle'])
        lines, _ = judge.joints(self.at / 'a.glb', self.BANK, 'Idle', 4); self.assertIn('ok   the bones of the body', ' '.join(lines))
        lines, fine = judge.joints(self.at / 'b.glb', self.BANK, 'Idle', 4); said = ' '.join(lines); self.assertFalse(fine); self.assertIn('upperarm_l', said); self.assertRegex(said, r'fingers that are not.*_l')
        self.assertNotIn('on itself', ' '.join(judge.joints(self.at / 'a.glb', self.BANK, 'Idle', 4)[0]), 'the real clip is never accused')
        lines, _ = judge.joints(self.at / 'b.glb', self.BANK, 'Idle', 4, ['_l']); self.assertNotIn("original's do, in degrees", ' '.join(lines)); self.assertIn('on purpose', ' '.join(lines))

    def test_hair_falls_in_layers_and_in_points(self):
        from PIL import Image
        from forge import body, hair
        pic = Image.open(hair.strands(self.at / 'hair.webp', ('#30281f', '#80715f', '#c8bba6'))); al = pic.getchannel('A'); self.assertEqual(pic.mode, 'RGBA')
        for k in range(hair.KINDS):                                                # solid where it grows, open only at the tips
            x = round((k + .5) * 1024 / hair.KINDS); self.assertEqual(min(al.crop((x - 40, 62, x + 40, 190)).tobytes()), 255); self.assertEqual(min(al.crop((x - 50, 440, x + 50, 500)).tobytes()), 0)
        head = body.head(); line = [(0, .07, .09), (.05, .08, .065), (.07, .12, .01)]
        p = hair.grow('beard', head, lambda p, n: p[2] > 0 and p[1] < .075, .06, self.at / 'hair.webp', line=line, every=.016); self.assertEqual(len(p.v), len(p.facing_as)); self.assertEqual(p.bones, ['head'])
        edge, low, starts = [], [], [i for i in range(len(p.v)) if p.uv and i == 0] or [0]
        tips = {}                                                                  # each lock by the corners that hang together
        near = p.beside(); seen = set()
        for i in range(len(p.v)):
            if i in seen: continue
            todo, lock = [i], []; seen.add(i)
            while todo:
                j = todo.pop(); lock.append(j); new = [x for x in near[j] if x not in seen]; seen.update(new); todo += new
            a, b = p.v[min(lock)], p.v[max(lock)]; long_ = sum((x - y) ** 2 for x, y in zip(a, b)) ** .5; (edge if hair.beside(a, line) < .006 else low if hair.beside(a, line) > .035 else []).append(long_)
            self.assertLess(b[1], a[1] + .004, 'a lock that does not fall'); tips[i] = (p.shade[min(lock)][0], p.shade[max(lock)][0])
        self.assertGreater(len(tips), 60); self.assertLess(sum(edge) / len(edge), .6 * sum(low) / len(low), 'no change from short to long'); self.assertGreater(sum(b - a for a, b in tips.values()) / len(tips), .02)

    def test_an_ear_is_one_skin_outside_the_head(self):
        from forge import body, hair
        head = hair.Mass(body.head()); pair = body.ears()
        self.assertEqual([p.name for p in pair], ['ear_l', 'ear_r'])
        for p in pair:
            near, seen, todo = p.beside(), {0}, [0]
            while todo:
                for j in near[todo.pop()]:
                    if j not in seen: seen.add(j); todo.append(j)
            self.assertEqual(len(seen), len(p.v), 'the lobe is another piece'); front = p.v[:11 * 34]
            inside = [q for q in front if (head.near(q) or (0, 0, 1))[2] < -.004]; self.assertLess(len(inside), .05 * len(front)); self.assertGreater(max((head.near(q, .06) or (0, 0, .06))[2] for q in front), .012, 'flat on the skull')
        lo, hi = body.ears(tall=.08)[0].box(); self.assertAlmostEqual(hi[1] - lo[1], .08, delta=.01)

    def test_what_lies_over_the_cloth_stays_off_it(self):
        from PIL import Image, ImageDraw
        from forge.bake import Brush, behind
        im = Image.new('RGB', (200, 200), (60, 90, 60)); ImageDraw.Draw(im).rectangle((85, 0, 115, 100), fill=(250, 20, 20)); im.save(self.at / 's.png')
        coat = self.square(); beard = self.square().scale(.15, .5, 1).move(y=.5, z=.05); red = {}
        for fix in (None, behind(coat, [beard], ('front',))):
            b = Brush(self.at / 's.png', {'front': (100, 200, 200, None)}, fix=fix); red[fix is None] = sum(b((i / 50 - .49, j / 50 + .01, 0), (0, 0, 1))[0] > 150 for i in range(50) for j in range(50))
        self.assertGreater(red[True], 100); self.assertEqual(red[False], 0)


    def test_a_piece_measured_in_pixels_does_not_fill_the_memory(self):
        from forge.bake import behind
        coat, hand = self.square(), self.square().scale(.15, .2, 1).move(y=.3, z=.05); hand.look = [(1000. * x + 90, 1000. * y, 2000. * x, 1000. * y) for x, y, _ in hand.v]     # hand_sheet: pixels of its front and of its back
        fix = behind(coat, [hand], ('front',)); self.assertNotEqual(fix((0, .4, 0), (0, 0, 1), 'front'), (0, .4, 0), 'the hand is not found'); self.assertEqual(fix((.3, .9, 0), (0, 0, 1), 'front'), (.3, .9, 0))
        coat.v = [(x * 900, y * 900, z) for x, y, z in coat.v]
        with self.assertRaises(SystemExit) as no: behind(coat, [hand], ('front',))
        self.assertIn('metres', str(no.exception))

    def test_cloth_from_beside_comes_whole_and_wide_enough(self):
        from PIL import Image, ImageDraw
        from forge.bake import Brush, behind
        im = Image.new('RGB', (400, 400)); d = im.load()
        for x in range(400):
            for y in range(400): d[x, y] = (x // 2, 90, y // 2)
        ImageDraw.Draw(im).ellipse((140, 60, 260, 260), fill=(250, 250, 250)); im.save(self.at / 's.png')     # painted 15 mm wider than it is modelled; it covers the middle, so that no half is free
        import math
        from forge.shape import Part
        coat = self.square(); ring = [(.135 * math.cos(math.tau * k / 24), .6 + .235 * math.sin(math.tau * k / 24), .05) for k in range(24)]; beard = Part('beard', ring, [(0, k, k + 1) for k in range(1, 23)])
        fix = behind(coat, [beard], ('front',)); b = Brush(self.at / 's.png', {'front': (200, 400, 400, None)}, fix=fix); white = torn = all_ = 0
        for i in range(-45, 45):
            row = [b((i / 250, j / 250, 0), (0, 0, 1)) for j in range(80, 220)]; white += sum(c[1] > 110 for c in row)
            if abs(i) < 32:                                                          # inside what is covered, places side by side take their paint from places side by side
                here = [q for q in (fix((i / 250, j / 250, 0), (0, 0, 1), 'front') for j in range(100, 200)) if not isinstance(q[0], tuple)]; all_ += len(here); torn += sum(math.hypot(p[0] - q[0], p[1] - q[1]) > .012 for p, q in zip(here, here[1:]))
        self.assertEqual(white, 0, 'the beard is on the cloth'); self.assertLess(torn / all_, .03, 'a mosaic of pieces from everywhere')

    def test_the_weight_on_one_leg(self):
        from forge.rig import Rig
        from forge.shape import dot, sub, unit
        r = Rig(self.BANK); r.bend('Idle', 'Waits', feet=.6, stagger=.3, weight='l'); at = lambda w, *what: w[r.role(*what)][12:15]
        for t in (0., 1.3):
            w, old = r.world('Waits', t), r.world('Idle', t); side = sub(at(w, 'thigh'), at(w, 'thigh', 'r')); side = unit((side[0], 0., side[2])); mid = [(x + y) / 2 for x, y in zip(at(w, 'thigh'), at(w, 'thigh', 'r'))]
            wide = dot(sub(at(w, 'foot'), at(w, 'foot', 'r')), side); self.assertGreater(dot(sub(mid, at(w, 'foot', 'r')), side) / wide, .62, 'the hips are not over the foot that carries'); self.assertGreater(at(w, 'thigh')[1], at(w, 'thigh', 'r')[1] + .008)
            bent = lambda s: dot(unit(sub(at(w, 'shin', s), at(w, 'thigh', s))), unit(sub(at(w, 'foot', s), at(w, 'shin', s)))); self.assertGreater(bent('l'), bent('r') + .02, 'the free knee is not the loose one')
            for s in 'lr': self.assertAlmostEqual(at(w, 'foot', s)[1], at(old, 'foot', s)[1], delta=.01)

    def test_a_resting_thumb_lies_by_the_forefinger(self):
        import math
        from forge.rig import Rig
        from forge.shape import dot, sub, unit
        r = Rig(self.BANK); r.bend('Idle', 'Rests', rest='l'); w, f = r.world('Rests', .5), lambda n: w[r.find(n)][12:15]
        self.assertLess(math.degrees(math.acos(dot(unit(sub(f('thumb_03_l'), f('thumb_01_l'))), unit(sub(f('index_02_l'), f('thumb_01_l')))))), 24)

    def test_what_the_hand_holds_does_not_lie_down(self):
        import math
        from forge.mat import split, trs, turnv
        from forge.rig import Rig
        from forge.shape import dot
        turned = lambda r, clip, t: turnv(trs(q=split(r.world(clip, t)[r.role('hand', 'r')])[1]), (1, 0, 0))
        r = Rig(self.BANK); r.reach('Idle', 'r', name='Up', wrist=0); r.reach('Idle', 'r', name='Kept'); before = turned(r, 'Idle', 1.)
        self.assertGreater(dot(turned(r, 'Kept', 1.), before), dot(turned(r, 'Up', 1.), before) + .05)
        r.reach('Idle', 'r', name='Level', grip=(1, 0, 0)); self.assertLess(abs(turned(r, 'Level', 1.)[1]), .02, 'the grip is aslant')

    def test_shoulders_too_wide_are_told_before_any_clip(self):
        from forge import body, glb, judge
        from forge.rig import Rig
        for name, how in (('a', {}), ('b', {'size_': 1.1}), ('c', {'lengths': {'clavicle': 1.6}})):
            r = Rig(self.BANK); r.fit(**how); glb.write(self.at / f'{name}.glb', [body.leg(r, 'l')], r, clips=['Idle'])
        for name in 'ab': lines, fine = judge.skeleton(self.at / f'{name}.glb', self.BANK); self.assertTrue(fine, lines)     # larger as a whole is the same skeleton
        lines, fine = judge.skeleton(self.at / 'c.glb', self.BANK); self.assertFalse(fine); self.assertIn('LOOK shoulders', lines[1])
        self.assertTrue(judge.skeleton(self.at / 'c.glb', self.BANK, ['shoulders', 'upperarm'])[1])

    def test_a_bent_clip_is_compared_with_the_same_bend(self):
        from forge import body, glb, judge
        from forge.rig import Rig
        r = Rig(self.BANK); r.bend('Idle', feet=.5, stand=.6, shoulders=6, lean=8, rest='l'); r.reach('Idle', 'r', when=[(0, 0), (1, 1), (3, 0)]); glb.write(self.at / 'a.glb', [body.leg(r, 'l')], r, clips=['Idle'])
        lines, _ = judge.joints(self.at / 'a.glb', self.BANK, 'Idle', 4); said = ' '.join(lines); self.assertNotIn('--meant', said); self.assertIn('feet=0.5', said); self.assertIn('ok   the bones of the body', said)
        r.clips['Idle'] = [(i, w, t, [(v[1], v[0], v[2], v[3]) if i == r.role('shin') and w == 'rotation' else v for v in vs], h) for i, w, t, vs, h in r.clips['Idle']]; glb.write(self.at / 'b.glb', [body.leg(r, 'l')], r, clips=['Idle'])
        lines, _ = judge.joints(self.at / 'b.glb', self.BANK, 'Idle', 4); self.assertIn('LOOK these bones', ' '.join(lines), 'a broken knee hides behind the bend')
        r.clips['Mine'] = r.clips['Idle']; glb.write(self.at / 'c.glb', [body.leg(r, 'l')], r, clips=['Mine']); self.assertIn('no clip of that name', ' '.join(judge.joints(self.at / 'c.glb', self.BANK, 'Mine', 4)[0]))

    def test_a_file_cannot_ask_for_anything_else(self):
        from forge import body, glb, judge
        from forge.rig import Rig
        r = Rig(self.BANK); r.bend('Idle', rest='l'); r.notes['Idle']['did'] = [['world', {}]]; glb.write(self.at / 'x.glb', [body.leg(r, 'l')], r, clips=['Idle'])
        with self.assertRaises(SystemExit) as no: judge.joints(self.at / 'x.glb', self.BANK, 'Idle', 3)
        self.assertIn('no movement of this skill', str(no.exception))

    def test_one_picture_for_all_accuses_only_who_changed(self):
        from PIL import Image, ImageDraw
        from forge import glb, judge
        flat, other = Image.new('RGB', (64, 64), (128, 128, 255)), Image.new('RGB', (64, 64), (128, 128, 255)); ImageDraw.Draw(other).rectangle((40, 8, 56, 56), fill=(220, 90, 200)); Image.new('RGB', (64, 64), (90, 90, 90)).save(self.at / 'c.png')
        for name, im in (('a', flat), ('b', other)):
            im.save(self.at / f'{name}.png'); two = [self.square(image=str(self.at / 'c.png'), normal=str(self.at / f'{name}.png')) for _ in '12']
            for p, n, x in zip(two, ('hat', 'boot'), (0., .5)): p.name = n; p.uv = [tuple((u / 2 + x, v) for u, v in t) for t in p.uv]
            glb.write(self.at / f'{name}.glb', two)
        said = ' '.join(judge.versus(self.at / 'a.glb', self.at / 'b.glb')); self.assertIn('boot', said); self.assertNotIn('hat', said); self.assertIn('relief', said)

    def test_a_closed_coat_is_asked_once_for_each_leg(self):
        """The way out of a leg is worked out, not felt for centimetre by centimetre."""
        import random
        from forge.rig import way_out
        from forge.shape import add, clamp, dot, mul, size, sub
        R = random.Random(4); near = lambda p, a, b: size(sub(p, add(a, mul(sub(b, a), clamp(dot(sub(p, a), sub(b, a)) / dot(sub(b, a), sub(b, a)))))))
        for _ in range(300):
            a, b, p = ([R.uniform(-.3, .3) for _ in range(3)] for _ in range(3)); u = (1., 0., 0.) if R.random() < .5 else (.6, 0., .8); r = R.uniform(.03, .15); d = .36
            while d > 0 and near(add(p, mul(u, d)), a, b) > r: d -= .002
            self.assertAlmostEqual(way_out(p, u, a, b, r, .36), max(0., d), delta=.0045)


class Packed(unittest.TestCase):
    """Smaller numbers in the file, and the same thing read back."""
    def test_a_piece_and_its_bones_come_back_as_they_went(self):
        from forge import glb, rig
        bones = rig.Rig(SKILL / 'assets' / 'bank' / 'starter-human.glb'); ball = shape.blob('ball', [('ball', (0, 1, 0), .2)], cell=.05); plain_ = shape.lathe('open', [(.2, 0), (.2, 1)], 12, caps=False); self.assertEqual(len(plain_.f), 24)
        with tempfile.TemporaryDirectory() as d:
            glb.write(f'{d}/a.glb', [ball], bones, []); g = glb.Glb(f'{d}/a.glb'); at = g.doc['meshes'][0]['primitives'][0]['attributes']; kind = lambda k: g.doc['accessors'][at[k]]['componentType']
            self.assertEqual((kind('JOINTS_0'), kind('WEIGHTS_0')), (5121, 5123)); self.assertTrue(all(abs(sum(w) - 1) < 1e-9 for w in g.read(at['WEIGHTS_0'])))
            glb.write(f'{d}/b.glb', [shape.box('w', 1, 1, 1, tone='#ffffff')]); self.assertNotIn('COLOR_0', glb.Glb(f'{d}/b.glb').doc['meshes'][0]['primitives'][0]['attributes'])
            glb.write(f'{d}/c.glb', [shape.box('w', 1, 1, 1, tone='#ffffff'), shape.box('r', 1, 1, 1, tone='#aa0000')]); self.assertTrue(all('COLOR_0' in m['primitives'][0]['attributes'] for m in glb.Glb(f'{d}/c.glb').doc['meshes']))

    def test_the_shade_goes_by_the_size_of_the_whole(self):
        for k in (1, 40):
            floor, top = shape.box('floor', 2 * k, .1 * k, 2 * k, at=(0, -.05 * k, 0)), shape.box('top', .5 * k, .5 * k, .5 * k, at=(0, .25 * k, 0)); shape.shade([floor, top]); self.assertTrue(top.shade and min(min(c) for c in top.shade) < .8, k)


class Worn(unittest.TestCase):
    """What was made standing still is put on the bones, and follows the flesh under it."""
    def test_a_sleeve_follows_the_arm_and_no_seam_opens(self):
        from forge import glb, rig, wear
        bones = rig.Rig(SKILL / 'assets' / 'bank' / 'starter-human.glb'); at = lambda n: bones.bind[bones.find(n)][12:15]; arm = next(n for n in bones.names if 'arm' in n.lower() and 'l' in n.lower() and 'fore' not in n.lower() and 'lower' not in n.lower())
        i = bones.find(arm); j = next(c for c in bones.children(i)); a, b = bones.bind[i][12:15], bones.bind[j][12:15]; hip = [0, a[1] - .5, a[2]]
        flesh = shape.tube('arm', [a, b], .05); trunk = shape.tube('trunk', [hip, [0, a[1], a[2]]], .15); sleeve = shape.tube('sleeve', [a, b], .065, sides=12, tone='#ffffff'); sleeve.uv = [[(0, 0), (1, 0), (1, 1)] for _ in sleeve.f]
        with tempfile.TemporaryDirectory() as d:
            glb.write(f'{d}/still.glb', [sleeve]); got = wear.take(f'{d}/still.glb')[0]; self.assertEqual((len(got.f), got.name), (len(sleeve.f), 'sleeve')); self.assertGreater(len(got.v), len(sleeve.v))           # split along the seams of its picture
            wear.follow([got], bones, [flesh, trunk], never=('head',)); rows = bones.weights(got); by = {}
            for p, r in zip(got.v, rows):
                self.assertAlmostEqual(sum(x for _, x in r), 1, 6); self.assertEqual(by.setdefault(tuple(round(x, 5) for x in p), r), r)
            mine = {n for r in rows for n, x in r if x > .5}; self.assertIn(bones.joints.index(i), mine); self.assertNotIn(next((n for n, k in enumerate(bones.joints) if 'head' in bones.names[k].lower()), -1), mine)
            glb.write(f'{d}/worn.glb', [flesh, trunk, got], bones, []); self.assertEqual(len(glb.Glb(f'{d}/worn.glb').doc['meshes']), 3)

    def test_what_it_wore_comes_back_with_it(self):
        from forge import glb, wear
        with tempfile.TemporaryDirectory() as d:
            glass = shape.tube('glass', [(0, 0, 0), (0, 1, 0)], .1, tone='#4080c0'); glass.clear = .6; glass.rough = .1
            flame = shape.tube('flame', [(0, 2, 0), (0, 3, 0)], .1, tone='#ff8800'); flame.glow, flame.glow_tone = 3., '#ff8800'
            clay = shape.tube('clay', [(0, 4, 0), (0, 5, 0)], .1, tone='#806040'); clay.shade = [(.5, .5, .5)] * len(clay.v)
            glb.write(f'{d}/a.glb', [glass, flame, clay]); got = {p.name: p for p in wear.take(f'{d}/a.glb')}; glb.write(f'{d}/b.glb', list(got.values())); a, b = glb.Glb(f'{d}/a.glb'), glb.Glb(f'{d}/b.glb')
            self.assertAlmostEqual(got['glass'].clear, .6, 3); self.assertEqual((got['flame'].glow, got['flame'].glow_tone), (3., '#ff8800')); self.assertFalse(got['clay'].clear or got['clay'].glow)
            self.assertEqual([m.get('alphaMode') for m in a.doc['materials']], [m.get('alphaMode') for m in b.doc['materials']]); self.assertEqual([m.get('emissiveFactor') for m in a.doc['materials']], [m.get('emissiveFactor') for m in b.doc['materials']])
            for x, y in zip(a.doc['meshes'], b.doc['meshes']):
                one, two = ({tuple(round(k, 2) for k in c[:3]) for c in g.read(m['primitives'][0]['attributes']['COLOR_0'])} for g, m in ((a, x), (b, y))); self.assertEqual(one, two, x.get('name'))

    def test_what_has_bones_is_refused(self):
        from forge import body, glb, rig, wear
        bones = rig.Rig(SKILL / 'assets' / 'bank' / 'starter-human.glb')
        with tempfile.TemporaryDirectory() as d:
            glb.write(f'{d}/a.glb', [body.arm(bones, 'l')], bones, [])
            with self.assertRaises(SystemExit) as no: wear.take(f'{d}/a.glb')
        self.assertIn('bones', str(no.exception))


class Tones(unittest.TestCase):
    def test_three_tones_are_read_from_one_piece_of_the_sheet(self):
        try: from PIL import Image
        except ImportError: self.skipTest('no Pillow')
        from forge import sheet
        with tempfile.TemporaryDirectory() as d:
            im = Image.new('RGB', (100, 100), '#ffffff')
            for x in range(50):
                for y in range(50): im.putpixel((x, y), (20, 10, 5) if x < 10 else (200, 160, 120) if x > 42 else (100, 70, 50))
            im.save(f'{d}/s.png'); it, low, high = sheet.tones(f'{d}/s.png', (0, 0, 50, 50)); self.assertEqual(sheet.tones(f'{d}/s.png', (0, 0, .5, .5)), (it, low, high))
        red = lambda c: int(c[1:3], 16); self.assertTrue(abs(red(it) - 100) < 4 and 20 < red(low) < 60 and 130 < red(high) < 200, (it, low, high))


class Folds(unittest.TestCase):
    """Folds count, whether they are picture or real shape; being round does not."""
    def bag(self, n, m, folds=0, deep=.006):
        p = []
        for i in range(n):
            t = .05 + (math.pi - .1) * i / (n - 1)
            for j in range(m): a = j * math.tau / m; r = math.sin(t) * (.12 + (deep * math.cos(folds * a) if folds else 0.)); p.append((r * math.cos(a), math.cos(t) * .14, r * math.sin(a) * .5))
        q = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]; s = type('Piece', (), {})(); s.p = p; s.t = [x for a, b, c, d in q for x in ((a, b, c), (a, c, d))]; return s

    def test_folds_of_real_shape_are_found_and_roundness_is_not(self):
        try: from forge import facets
        except (ImportError, SystemExit): self.skipTest('no Pillow')
        for n, m in ((14, 20), (40, 60)): self.assertLess(facets.shaped(self.bag(n, m)), 1.5)
        self.assertGreater(facets.shaped(self.bag(30, 130, 16)), 4); self.assertGreater(facets.shaped(self.bag(30, 130, 16, .009)), facets.shaped(self.bag(30, 130, 16, .002)))


class Daylight(Folder):
    """A tone of the sheet, and the one that is painted so that the game shows it."""
    GAME = {'suns': [['#fff0dc', 3, [-4, 5, 6]], ['#9fb4e0', 2, [5, 4, -5]]], 'sky': '#c6d0e6', 'ground': '#5c5048', 'much': 1.1, 'room': '#4a4d52', 'mapping': 'aces', 'exposure': 1.1}

    def near(self, a, b, most): self.assertLessEqual(max(abs(int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) for i in (1, 3, 5)), most, (a, b))

    def test_it_says_what_a_render_says(self):
        from forge import daylight                         # means of a ball rendered in this light and bent by the formula of three.js
        for c, kind, render in (('#564b41', 'dull', '#403024'), ('#808080', 'dull', '#736e68'), ('#6a635d', 'dull', '#594c41'), ('#564b41', 'shine', '#4c4038'), ('#464240', 'shine', '#3e3936')): self.near(daylight.seen(c, self.GAME, kind), render, 5)

    def test_what_is_painted_is_seen_as_the_sheet(self):
        from forge import daylight
        for how in ('aces', 'reinhard', 'none'):
            for kind in ('dull', 'shine', 'metal'):
                t, ok = daylight.paint('#564b41', {**self.GAME, 'mapping': how}, kind); self.assertTrue(ok, (how, kind)); self.near(daylight.seen(t, {**self.GAME, 'mapping': how}, kind), '#564b41', 6)
        self.assertGreater(daylight.factor('#332d2a', self.GAME), 1.5); self.assertFalse(daylight.paint('#f0f0f0', {**self.GAME, 'suns': [], 'much': .1})[1])

    def test_the_command_says_both(self):
        try: from PIL import Image
        except ImportError: self.skipTest('no Pillow')
        Image.new('RGB', (40, 40), '#564b41').save(self.at / 's.png'); (self.at / 'light.json').write_text(json.dumps(self.GAME), 'utf-8')
        out = run('tones', 's.png', 'patch:cloth=0,0,1,1', '--light', 'light.json', cwd=self.at).stdout; self.assertIn('#564b41', out); self.assertIn('paint', out); self.assertNotIn('LOOK', out)
        self.assertIn('not written down', run('tones', 's.png', 'patch=0,0,1,1', cwd=self.at).stdout); self.assertNotIn('paint', run('tones', 's.png', 'patch=0,0,1,1', '--light', 'no', cwd=self.at).stdout)


class Stone(unittest.TestCase):
    def volume(self, part): return sum(shape.dot(part.v[a], shape.cross(part.v[b], part.v[c])) for a, b, c in part.f) / 6

    def test_a_block_is_closed_looks_outwards_and_loses_what_is_cut(self):
        whole = stone.solid('b', [stone.brick(2, 1, 1)]); self.assertAlmostEqual(self.volume(whole), 2, 6)
        half = stone.solid('b', [stone.cut(stone.brick(2, 1, 1), (1, 0, 0), .5)]); self.assertAlmostEqual(self.volume(half), 1.5, 6)
        broken = stone.solid('b', [stone.chip(stone.brick(2, 1, 1), random.Random(3), 6, .3)]); self.assertTrue(1 < self.volume(broken) < 1.99, self.volume(broken))
        for p in (whole, half, broken):
            edges = [tuple(sorted(e)) for a, b, c in p.f for e in ((a, b), (b, c), (c, a))]; self.assertTrue(all(edges.count(e) == 2 for e in edges), p.name)
        self.assertAlmostEqual(self.volume(stone.solid('p', [stone.prism([(0, 0), (1, 0), (1, 1), (0, 1)], 0, 1, top=(.3, 1, 0))])), 1, 6)

    def test_what_a_neighbour_hides_goes_and_what_is_seen_stays(self):
        blocks, gone = stone.unseen([stone.brick(1, 1, 1), stone.brick(3, 3, 3)]); self.assertEqual((gone, len(blocks[0]), len(blocks[1])), (6, 0, 6))
        blocks, gone = stone.unseen([stone.brick(1, 1, 1), stone.brick(1, 1, 1, at=(1, 0, 0)), stone.brick(1, 1, 1, at=(5, 0, 0))]); self.assertEqual((gone, len(blocks[2])), (2, 6))
        self.assertEqual(stone.unseen([stone.brick(1, 1, 1)] * 2)[1], 6)           # the same block twice: one of them stays
        self.assertEqual(stone.unseen([stone.brick(1, 1, 1)])[1], 0); self.assertEqual(stone.unseen([stone.brick(1, 1, 1)], floor=-.4)[1], 1)


class Dense(unittest.TestCase):
    """What the dense model is made of, the light one that comes from it, its picture, and what is painted on it. Only numpy is needed."""
    def setUp(self):
        try: import numpy
        except ImportError: self.skipTest('no numpy')
        from forge import dense; self.d, self.np = dense, numpy

    def closed(self, p):
        """No free edge, and its faces look outwards."""
        a = p.v[p.tris()]; self.assertEqual(len(p.edges(once=True)), 0, p.name); self.assertGreater((a[:, 0] * self.np.cross(a[:, 1], a[:, 2])).sum(), 0, p.name)

    def test_what_is_tied_and_sewn_is_closed_and_looks_outwards(self):
        d, np = self.d, self.np; path = d.curve([(0, 0, 0), (.05, .03, 0), (.1, 0, .02)], 60); out = np.tile([0., 0, 1], (60, 1))
        for p in (d.tube(path, .004, 9), d.rope(path, .004), d.strap(path, out, .03, .003), d.strap(path, out, .03, .003, False, cuts=2)): self.assertGreater(p.count, 50); self.closed(p)
        x, y = np.meshgrid(np.linspace(0, .1, 9), np.linspace(0, .1, 7)); self.closed(d.slab(np.stack([x, y, 0 * x], -1), np.tile([0., 0, 1], (7, 9, 1)), .003))

    def test_a_light_one_keeps_its_places_where_it_bends(self):
        d, np = self.d, self.np; a = np.linspace(0, np.pi / 2, 40); p = np.r_[np.stack([np.linspace(-1, 0, 60), 0 * np.linspace(0, 1, 60), np.zeros(60)], 1)[:-1], np.stack([np.sin(a) * .2, .2 - np.cos(a) * .2, 0 * a], 1)]
        k = d.stations(p, 8); self.assertEqual((k[0], k[-1], len(k)), (0, len(p) - 1, 8)); self.assertGreaterEqual((k >= 58).sum(), 6)

    def test_pressing_takes_the_belt_and_leaves_the_folds(self):
        d, np = self.d, self.np; y, a = np.meshgrid(np.linspace(0, .2, 60), np.arange(120) * np.pi / 60, indexing='ij'); flat = lambda belt, fold: np.stack([(.1 + belt * np.exp(-((y - .1) / .008) ** 2) + fold * np.cos(12 * a)) * np.cos(a), y, (.1 + belt * np.exp(-((y - .1) / .008) ** 2) + fold * np.cos(12 * a)) * np.sin(a)], -1); r = lambda g: np.hypot(g[..., 0], g[..., 2])
        self.assertLess(np.ptp(r(d.pressed(flat(.004, 0), 60)).mean(1)), .0016); self.assertGreater(np.ptp(r(d.pressed(flat(0, .003), 60, 1., 30))[30]), .009); same = flat(.004, .003); self.assertTrue(np.allclose(d.pressed(same, 60, 1., 30, np.zeros(60)), same))

    def test_the_skin_of_every_matter_is_small_and_never_the_same_twice(self):
        d, np = self.d, self.np; p = np.random.default_rng(1).random((20000, 3)) * .2; n = np.tile([0., 0, 1], (20000, 1))
        for name, f in d.MATTER.items():
            for fine in (False, .0007):
                h = f(p, n, None, fine, 1); self.assertTrue(np.isfinite(h).all(), name); self.assertGreater(h.std(), 1e-6, name); self.assertLess(abs(h).max(), .01, name); self.assertFalse(np.allclose(h, f(p, n, None, fine, 2)), name)

    # --- the way from the dense one to the file, in plain Python -----------------------------------------------------------------------
    def pear(self, cell=.004):
        d = self.d; return d.grow(d.melt(.02, d.ball((0, .1, 0), .06), d.limb((0, .1, 0), (0, .2, 0), .03, .02)), (-.1, 0, -.1), (.1, .25, .1), cell, 'pear', 'leather')

    def quiet(self, f, *a, **k):
        with contextlib.redirect_stdout(io.StringIO()) as s: got = f(*a, **k)
        return got, s.getvalue()

    def test_a_field_becomes_a_closed_even_skin(self):
        p = self.pear(); self.closed(p); self.assertTrue((p.f >= 0).all()); self.assertLess(self.np.abs(self.np.linalg.norm(p.v[p.v[:, 1] < .08] - [0, .1, 0], axis=1) - .06).max(), .001)
        q = p.finer(); self.closed(q); self.assertEqual(q.count, p.count * 4); _, said = self.quiet(self.d.grow, self.d.ball((0, 0, 0), .1), (-.05,) * 3, (.2,) * 3, .01); self.assertIn('out of its box', said)

    def test_a_lighter_net_keeps_its_outline(self):
        d, np = self.d, self.np; from forge import rays; p = self.pear(); self.closed(l := d.light(p, 400)); self.assertLessEqual(l.count, 410); self.assertGreater(l.count, 300)
        off = rays.Tree(l.v, l.tris()).nearest(p.v)[2]; self.assertLess(off.mean(), .0012); self.assertLess(off.max(), .006)
        for a in range(3): self.assertLess(abs(np.ptp(l.v[:, a]) - np.ptp(p.v[:, a])), .004)
        x, y = np.meshgrid(np.linspace(0, .2, 41), np.linspace(0, .1, 21)); i = np.arange(x.size).reshape(x.shape); sheet = d.Piece('sheet', np.stack([x, y, .01 * np.sin(x * 30)], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4))
        s = d.light(sheet, 120, iron=0); e = s.edges(once=True); rim = s.v[np.unique(e)]; on = (np.abs(rim[:, 1]) < 1e-9) | (np.abs(rim[:, 1] - .1) < 1e-9) | (np.abs(rim[:, 0]) < 1e-9) | (np.abs(rim[:, 0] - .2) < 1e-9); self.assertTrue(on.all())                 # an open border runs only along itself
        for c in ((0, 0), (.2, 0), (0, .1), (.2, .1)): self.assertLess(np.linalg.norm(s.v[:, :2] - c, axis=1).min(), 1e-9)

    def test_a_thinned_model_wears_its_own_paint_also_on_its_middle_line(self):
        d, np = self.d, self.np; from forge import facets, lighter; a = np.linspace(.02, np.pi - .02, 40); p = d.lathe([(.06 * np.sin(x), .1 - .1 * np.cos(x)) for x in a], 64); right = np.asarray(p.v[p.tris()].mean(1)[:, 0] > 0); f = p.tris()[right]; half = d.Piece('half', p.v, f); self.quiet(d.unfold, half, 512)
        v = np.r_[p.v, p.v * [-1, 1, 1]]; g = np.r_[half.f[:, :3], half.f[:, :3][:, ::-1] + len(p.v)]; uv = np.r_[half.uv, half.uv[:, ::-1]]; _, one, back = np.unique(np.round(v * 1e6).astype(int), axis=0, return_index=True, return_inverse=True); v, g = v[one], back.ravel()[g]; both = d.Piece('both', v, g); both.uv = uv; few = d.light(both, 500, iron=0)
        near = (v, g, uv); self.assertEqual(len(facets.strays(near, near)), 0); got = facets.strays(near, (few.v, few.f[:, :3], few.uv)); self.assertLess(got.max() if len(got) else 0, .02 * (.2 / 1.8) ** 2 * 1e4 / 100)
        side = few.v[few.f[:, :3]][..., 0]; self.assertFalse(((side.min(1) < -.002) & (side.max(1) > .002)).any(), 'no face goes over the line from one half to the other')
        whole = self.pear(); whole = d.light(whole, 3000); self.quiet(d.unfold, whole, 512); g, uv = whole.f[:, :3], whole.uv; at, h, _, _ = lighter.collapse(whole.v, g, 300); lost = np.zeros((len(whole.v), 2)); lost[g.ravel()] = uv.reshape(-1, 2); self.assertGreater(facets.strays((whole.v, g, uv), (whole.v[at], h, lost[at][h]))[0], .5, 'thinned without its seams')

    def test_what_is_no_number_passes_no_check(self):
        d, np = self.d, self.np; from forge import flat, glb, look, sculpt; from unittest import mock; p = d.light(self.pear(), 400); bad = p.copy(); bad.v[7] = np.nan
        with tempfile.TemporaryDirectory() as t:
            for f in (lambda: d.unfold([bad], 128), lambda: d.light(bad, 100), lambda: d.save(f'{t}/x.glb', [bad]), lambda: glb.write(f"{t}/y.glb", [shape.tube("b", [(0, float("nan"), 0), (0, 1, 0)], .1)])):
                with self.assertRaises(SystemExit) as no: self.quiet(f)
                self.assertIn('no numbers', str(no.exception))
            self.quiet(d.save, f'{t}/z.glb', [p]); raw = bytearray(Path(f'{t}/z.glb').read_bytes()); n = int.from_bytes(raw[12:16], 'little'); raw[28 + n:32 + n] = b'\0\0\xc0\x7f'; Path(f'{t}/z.glb').write_bytes(raw)
            for f in (look.load, sculpt.File):
                with self.assertRaises(SystemExit) as no: f(f'{t}/z.glb')
                self.assertIn('no numbers', str(no.exception))
        u = np.full((4, 2), np.nan); w = np.array([[0, 1, 2], [0, 2, 3]]); v = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0.]])
        with mock.patch.object(flat, '_angles', lambda *a: u): self.assertEqual(flat.open_(v, w), (None, 'folds'))

    def test_a_lighter_net_keeps_its_bones_and_the_borders_of_its_picture(self):
        d, np = self.d, self.np; p = d.light(self.pear(), 3000); self.quiet(d.unfold, p, 256); k = np.clip(p.v[:, 1] / .2, 0, 1); p.w = np.stack([1 - k, k], 1); q = d.light(p, 500, iron=0)
        self.assertLessEqual(q.count, 510); self.assertLess(abs(q.w.sum(1) - 1).max(), 1e-9); self.assertLess(abs(q.w[:, 1] - np.clip(q.v[:, 1] / .2, 0, 1)).max(), 1e-6)
        from forge import rays; a = p.v[p.tris()]; where, t, _ = rays.Tree(p.v, p.tris()).nearest(q.v[q.tris()].mean(1)); s = rays.shares(p.v, p.tris()[t], where); uv = (p.uv[t] * s[..., None]).sum(1); off = np.linalg.norm(uv - q.uv.mean(1), axis=1); self.assertLess(np.median(off), .006); self.assertLess(np.percentile(off, 97), .05)      # the picture has not slid
        whole = lambda u: np.abs((u[:, 1, 0] - u[:, 0, 0]) * (u[:, 2, 1] - u[:, 0, 1]) - (u[:, 1, 1] - u[:, 0, 1]) * (u[:, 2, 0] - u[:, 0, 0])).sum(); self.assertLess(abs(whole(q.uv) / whole(p.uv) - 1), .06)

    def test_what_is_closed_is_laid_flat_without_lying_on_itself(self):
        d, np = self.d, self.np; from forge import rays; path = d.curve([(0, 0, 0), (.05, .03, 0), (.1, 0, .02)], 20); few = [d.light(self.pear(), 400), d.tube(path, .006, 8).called('cord')]; self.quiet(d.unfold, few, 256, share={'cord': 2.}); hit = np.zeros((256, 256), int)
        for p in few:
            self.assertTrue((p.uv >= 0).all() and (p.uv <= 1).all()); a, u = p.v[p.f[:, :3]], p.uv
            for _, x, y, s in rays.dots(u * 256 - .5, 256, 256): ok = s.min(1) > .02; np.add.at(hit, (y[ok], x[ok]), 1)
        self.assertLessEqual(hit.max(), 1); self.assertGreater((hit > 0).mean(), .25)
        dots = lambda p: np.median(np.linalg.norm(p.uv[:, 0] - p.uv[:, 1], axis=1) / np.linalg.norm(p.v[p.f[:, 0]] - p.v[p.f[:, 1]], axis=1)); self.assertLess(abs(dots(few[1]) / dots(few[0]) - 2), .35)

    def test_a_known_relief_is_read_back_from_the_picture(self):
        """A hill laid on a curved thing has to lean the right way wherever its chart lies and however it is turned; what reads the file has to see it so."""
        d, np = self.d, self.np; from forge import finish, over, view; p = d.light(self.pear(), 400); self.quiet(d.unfold, p, 512); hill = d.swell((0, .1, .06), .012, .003)
        with tempfile.TemporaryDirectory() as t:
            self.quiet(d.bake, p, None, t, 512, heights=hill); f = finish.Finish(t); near = f.on & (np.linalg.norm(f.place - [0, .1, .06], axis=-1) < .014) & (np.linalg.norm(f.place - [0, .1, .06], axis=-1) > .004); self.assertGreater(near.sum(), 200)
            away = f.place[near] - [0, .1, .06]; away /= np.linalg.norm(away, axis=1, keepdims=True); net = view.nets(p); T, B, N, ok = over.frames(f, net, near); self.assertTrue(ok.mean() > .95); l = f.lean[near]; way = T * l[:, :1] + B * l[:, 1:2] + N * l[:, 2:]
            self.assertLess(np.abs(way - f.way[near])[ok].max(), .03); self.assertGreater((((way - N) * away).sum(1)[ok] > 0).mean(), .97)                                             # its sides look away from its top
            self.quiet(d.save, f'{t}/p.glb', p, d.plain(t)); a, b = (view.draw(x, 0, 0, 120, (-.07, .03, .07, .17), True, shadow=False).mean(-1) for x in (f'{t}/p.glb', p)); self.assertGreater((a - b)[46:56, 45:57].mean() - (a - b)[65:75, 60:75].mean(), .02)                 # the light comes from above, on the left
            self.assertLess(f.shade[near].min(), 1.01)

    def test_no_border_of_the_picture_is_seen(self):
        d, np = self.d, self.np; from forge import finish; p = d.light(self.pear(), 400); self.quiet(d.unfold, p, 256)
        with tempfile.TemporaryDirectory() as t:
            self.quiet(d.bake, p, None, t, 256, heights=lambda q: .001 * np.sin(q[:, 1] * 300)); f = finish.Finish(t); on = f.on; v = f.place[on]; rows = np.r_[np.c_[v, f.way[on], f.hollow[on], f.edge[on]]]
            e = p.v[np.unique(np.concatenate([p.f[:, [0, 1]], p.f[:, [1, 2]]]), axis=0)]; c = np.zeros((256, 256), bool)
            inner = np.zeros((256, 256), bool)
            for n, m in ((1, 0), (-1, 0), (0, 1), (0, -1)): c |= np.roll(~on, (n, m), (0, 1)) & on
            rim = np.flatnonzero(c[on]); got = []
            for i in rim[:: max(1, len(rim) // 200)]: l = np.linalg.norm(v - v[i], axis=1); j = np.flatnonzero((l < .0016) & (np.abs(np.flatnonzero(on.ravel()) // 256 - np.flatnonzero(on.ravel())[i] // 256) > 12)); got += [np.abs(rows[i, 3:] - rows[k, 3:]).max() for k in j[:3]]
            self.assertGreater(len(got), 30); self.assertLess(np.median(got), .2)

    def test_bare_places_have_no_relief(self):
        d, np = self.d, self.np; p = d.light(self.pear(), 400); self.quiet(d.unfold, p, 128)
        with tempfile.TemporaryDirectory() as t:
            self.quiet(d.bake, [p], [], t, 128, heights={'pear': lambda q: .001 * np.sin(q[:, 1] * 400)}, bare=lambda q: (q[:, 1] > .12).astype(float)); place, lean, n = (np.load(f'{t}/{k}.npy') for k in ('place', 'lean', 'piece')); top, low = (n > 0) & (place[..., 1] > .125), (n > 0) & (place[..., 1] < .11); self.assertLess(np.abs(lean[top][:, :2]).max(), .02); self.assertGreater(np.abs(lean[low][:, :2]).max(), .2)

    def test_from_the_field_to_the_baked_file(self):
        d, np = self.d, self.np; dense = d.emboss(self.pear(.003), 'leather'); s = d.tube(d.curve([(-.03, .1, .053), (0, .1, .061), (.03, .1, .053)], 30), .002, 8).called('seam', 'wool', over=('pear',)); few = d.light(dense, 300)
        with tempfile.TemporaryDirectory() as t:
            at = Path(t) / 'mi juego ñ'; at.mkdir(); self.quiet(d.unfold, few, 128); self.quiet(d.bake, few, [dense, s], str(at / 'out'), 128); self.quiet(d.save, str(at / 'pear.glb'), few, d.plain(str(at / 'out'))); got = {k: np.load(at / 'out' / f'{k}.npy') for k in ('place', 'way', 'lean', 'shade', 'piece')}; names = json.loads((at / 'out' / 'pieces.json').read_text('utf-8'))
            for k, a in got.items(): self.assertEqual(a.shape, (128, 128) if k in ('shade', 'piece') else (128, 128, 3)); self.assertEqual(a.dtype, np.int16 if k == 'piece' else np.float32)
            self.assertEqual([names[k]['name'] for k in ('1', '2')], ['pear', 'seam']); on = got['piece'] == 1; self.assertGreater(on.mean(), .2); self.assertTrue((got['piece'] == 2).any())
            way, place = got['way'][on], got['place'][on]; self.assertLess(abs(np.linalg.norm(way, axis=1) - 1).max(), .02); self.assertGreater(((place - [0, .1, 0]) * way).sum(1).mean(), .03)      # outwards, metres, y up
            self.assertTrue(0 <= got['shade'].min() and got['shade'].max() <= 1); doc = (at / 'pear.glb').read_bytes(); self.assertEqual(doc[:4], b'glTF'); self.assertIn(b'"pear"', doc)
            with self.assertRaises(SystemExit): self.quiet(d.bake, few, [dense.copy().called('apple')], str(at / 'no'), 64)
            from forge import glb, rig, wear; pics = d.plain(str(at / 'out')); self.assertEqual(wear.take(few, pics)[0].image, pics['base']); few.w = np.tile([.25, .75] + [0] * (len(rig.Rig(Made.BANK).joints) - 2), (len(few.v), 1)); r = rig.Rig(Made.BANK); part, = wear.take([few], pics, r); self.assertEqual(r.weights(part)[0][0][1], .75); wear.follow([part], r, [part]); glb.write(at / 'hung.glb', [part], r); self.assertEqual(len(part.f), few.count)

    def test_a_piece_that_comes_through_and_a_hole_are_told(self):
        d, np = self.d, self.np; p = self.pear(); few = d.light(p, 400); out, said = self.quiet(d.swaps, few, [p]); self.assertIn('nowhere in a lump', said); self.assertEqual(list(out), ['pear'])
        c = few.v[few.tris()].mean(1); self.assertIn('a hole', self.quiet(d.swaps, [few.without(np.linalg.norm(c - [0, .1, .06], axis=1) < .02)], p)[1])

    def test_nobody_loses_what_can_be_seen(self):
        """A scarf of two open turns round a neck: seen faces stay, and hidden ones only go when it is said."""
        d, np = self.d, self.np; a = np.linspace(0, 4 * np.pi, 160); x, h = np.meshgrid(a, np.linspace(0, .09, 20)); g = np.stack([(.06 + .0006 * x) * np.cos(x), .1 + h, (.06 + .0006 * x) * np.sin(x)], -1); out = g * [1, 0, 1]; out /= np.linalg.norm(out, axis=-1, keepdims=True); scarf = d.slab(g, out, .002).called('scarf'); self.closed(scarf)
        self.assertEqual(len(d.light(scarf, 900).edges(once=True)), 0); few, _ = self.quiet(d.light, scarf, 900, unseen=True); self.assertIn('nowhere in a lump', self.quiet(d.swaps, few, scarf)[1]); seen = d.seen(scarf); self.assertLess(seen.mean(), 1); self.assertGreater(seen.mean(), .4)

    def test_a_skin_cut_where_it_was_asked_is_cut_nowhere_else(self):
        """A closed mitten with five fingers, cut once round its edge: palm and back. Laid by its angles alone it folds between the fingers, and came back in four."""
        import math; np = self.np; from forge import flat; n, r = 16, 40; at = lambda i, j: (i - 1) * r + j % r; v, f = [], []
        for i in range(1, n):
            for j in range(r): a, b = math.pi * i / n, 2 * math.pi * j / r; far = 1 + 2.5 * max(0, math.cos(5 * b)) ** 2 * math.sin(a) ** 6; v.append((math.sin(a) * math.cos(b) * far, math.cos(a) * .6, math.sin(a) * math.sin(b) * far))
        v += [(0, .6, 0), (0, -.6, 0)]
        for j in range(r):
            f += [(len(v) - 2, at(1, j + 1), at(1, j)), (len(v) - 1, at(n - 1, j), at(n - 1, j + 1))]
            for i in range(1, n - 1): f += [(at(i, j), at(i, j + 1), at(i + 1, j + 1)), (at(i, j), at(i + 1, j + 1), at(i + 1, j))]
        got = flat.charts(np.array(v), np.array(f), np.array([(at(n // 2, j), at(n // 2, j + 1)) for j in range(r)])); self.assertEqual(sorted(len(m) for m, _ in got), [600, 600])
        for _, u in got: self.assertTrue((flat._cross(u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]) > 0).all())

    def test_a_helper_finds_the_seam_between_two_places(self):
        d, np = self.d, self.np; from forge import flat; t = d.tube(np.stack([0 * np.arange(20), np.arange(20) * .01, 0 * np.arange(20)], 1), .02, 16); e = flat.route(t.v, t.tris(), [(0, .01, -.02), (0, .18, -.02)]); self.assertGreater(len(e), 10); self.assertLess(t.v[np.unique(e)][:, 2].max(), .005)

    def test_what_is_painted_over_the_clay_is_laid_where_it_belongs(self):
        """The painter is played here: true colours, on a canvas a little larger and moved, which is what painters do."""
        d, np = self.d, self.np
        try: from PIL import Image
        except ImportError: self.skipTest('no Pillow')
        from forge import finish, onto, over, sheet, view; p = d.light(self.pear(), 400); self.quiet(d.unfold, p, 256); true = lambda q: np.stack([.5 + .3 * np.sin(q[:, 1] * 60), .45 + .2 * np.sin(q[:, 0] * 80 + q[:, 2] * 50), .4 + 0 * q[:, 0]], 1)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / 'sheets').mkdir(); self.quiet(d.bake, p, None, str(t / 'b'), 256); self.quiet(over.clay, t, p, {'all': {'what': 'a pear', 'views': ['front', 'side', 'back', 'other']}}); told = json.loads((t / 'clay/views.json').read_text())['all']; W, H = told['size']; im = np.full((H, W, 3), 107 / 255); n, = view.nets(p); n.tone = true(n.v)
            for o in told['views']: f, k, (x, y) = o['frame'], o['k'], o['at']; h = int((f[3] - f[1]) * k); pic = view.draw(n, o['yaw'], 0, h, [f[0], f[1], f[0] + int((f[2] - f[0]) * k) / k, f[1] + h / k], ground=(107 / 255,) * 3, flat=True); im[y:y + pic.shape[0], x:x + pic.shape[1]] = pic
            view.image(im).resize((int(W * 1.02), int(H * 1.02))).crop((3, 9, 3 + W, 9 + H)).save(t / 'sheets/all.png'); f = finish.Finish(str(t / 'b')); _, said = self.quiet(over.lay, f, p, t); self.assertNotIn('LOOK', said); off = np.abs(f.colour[f.on] - true(f.place[f.on])); self.assertLess(off[f.seen[f.on] > .6].mean(), .035); self.assertLess(off.mean(), .06)
            pics = f.save(str(t / 'p')); self.quiet(d.save, str(t / 'p.glb'), p, pics); q = d.light(self.pear(), 200); self.quiet(d.unfold, q, 128); self.quiet(d.bake, q, None, str(t / 'c'), 128); g = finish.Finish(str(t / 'c')); share, _ = self.quiet(onto.carry, g, q, None, str(t / 'p.glb')); self.assertGreater(share, .97); self.assertLess(np.abs(g.colour[g.on] - true(g.place[g.on])).mean(), .07)
            words = sheet.order('all', {'look': 'grim', 'genre': 'fantasy', 'light': 'hard moonlight'}, {'over': {'all': {'what': 'a pear of leather.'}}}); self.assertIn('It shows a pear of leather.\n', words); self.assertNotIn('moonlight', words)

    def test_paint_goes_from_one_body_to_another_by_its_bones(self):
        """Another body, longer in its limbs and standing otherwise: each dot finds the same place of the same limb."""
        d, np = self.d, self.np; from forge import body, finish, onto, view, wear; from forge.rig import Rig; a, b = Rig(Made.BANK), Rig(Made.BANK); pa = d.of(body.arm(a, 'l'), a)
        i, j = a.find(a.names[a.role('fore', 'l')]), a.role('hand', 'l'); move = np.array([.05, -.04, .03]); part = body.arm(b, 'l'); rows = b.weights(part); low = {n for n, x in enumerate(b.joints) if i in b._line(x)}; away = {n for n, x in enumerate(b.joints) if j in b._line(x)}
        k = np.array([sum(w for n, w in r if n in away) for r in rows]); axis = np.array(b.bind[i][12:15]); tip = np.array(b.bind[j][12:15]); v = np.array(part.v, float); s = np.array([sum(w for n, w in r if n in low) for r in rows]); u = np.clip((v - axis) @ (tip - axis) / ((tip - axis) @ (tip - axis)), 0, 1) * (s > .5); moved = v + np.maximum(u, k)[:, None] * move; part.v = [tuple(x) for x in moved]; b.told[id(part)] = rows
        for x in range(len(b.bind)):
            if j in b._line(x): b.bind[x] = [*b.bind[x][:12], *(np.array(b.bind[x][12:15]) + move), 1.]
        pb = d.of(part, b); mark = lambda q: np.stack([np.clip((q - axis) @ (tip - axis) / ((tip - axis) @ (tip - axis)) * .4 + .3, 0, 1)] * 3, 1); na = view.Net('arm', pa.v, pa.normals(), pa.tris(), tone=mark(pa.v)); self.quiet(d.unfold, pb, 256)
        with tempfile.TemporaryDirectory() as t: self.quiet(d.bake, pb, None, t, 256); f = finish.Finish(t); share, _ = self.quiet(onto.carry, f, pb, b, ([na], a, [pa.w]))
        self.assertGreater(share, .9); axis2, tip2 = axis, tip + move; q = f.place[f.on]; u2 = (q - axis2) @ (tip2 - axis2) / ((tip2 - axis2) @ (tip2 - axis2)); mid = (u2 > .1) & (u2 < .9) & (f.seen[f.on] > .5); self.assertGreater(mid.sum(), 300); self.assertLess(np.abs(f.colour[f.on][mid, 0] - (u2[mid] * .4 + .3)).mean(), .03)

    def test_nothing_else_is_asked_for(self):
        """Plain Python and numpy: no other program, and no other module, stands behind it."""
        r = subprocess.run([sys.executable, '-c', f'import sys; sys.path.insert(0, {str(SKILL / "scripts")!r}); sys.modules.update(torch=None, scipy=None, bpy=None)\nfrom forge import dense, finish, flat, lighter, onto, over, rays, view, wear; dense.light(dense.grow(dense.ball((0, 0, 0), .1), (-.12,) * 3, (.12,) * 3, .02), 60)'], capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stderr)


class Flesh(unittest.TestCase):
    """Skin: one field of heights gives its light and its colour."""
    def test_hollows_are_warm_and_dark_and_have_no_edge(self):
        try: import numpy as np
        except ImportError: self.skipTest('numpy is not here')
        from forge import dense as d, finish
        arm = d.grow(d.limb((0, 0, 0), (0, .3, 0), .045, .04), (-.06, -.06, -.06), (.06, .36, .06), .006, 'arm'); few = [d.light(arm, 700)]; field = d.heights(d.flesh((0, 0, 0), (0, .3, 0), .5, 0, .2, 40, .004), d.flesh((0, 0, 0), (0, .3, 0), .5, 90, .2, 22, -.004)); front, side = np.array([[0, .15, .045], [.045, .15, 0]])
        self.assertGreater(field(front[None])[0], .0035); self.assertLess(field(side[None])[0], -.0035); self.assertLess(abs(field(np.array([[.5, .15, 0]]))[0]), 1e-5); d.unfold(few, 384)
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            d.bake(few, None, t, 384, heights={'arm': field}); f = finish.Finish(t).skin('arm', '#b98a6c', blood=[((0, 0, 0), .05, 1)], alive=0); m = f.on; p, c = f.place[m], f.colour[m]
            near = lambda q, r=.014: c[np.linalg.norm(p - q, axis=1) < r].mean(0); up, low, red = near(front), near(side), near(np.array([0, -.04, 0]), .03); self.assertGreater(up.sum(), low.sum() + .02); self.assertGreater(low[0] / low[2], up[0] / up[2]); self.assertGreater(red[0] / red[1], up[0] / up[1] + .05)


class Joints(unittest.TestCase):
    """Flesh that stays at the joints, and fists that fit what they hold."""
    BANK = SKILL / 'assets' / 'bank' / 'starter-human.glb'

    def left(self, halves):
        from forge import body, glb, through
        from forge.rig import Rig
        rig = Rig(self.BANK)
        if halves: rig.halves(); rig.halves()                     # twice does nothing more than once
        with tempfile.TemporaryDirectory() as d:
            glb.write(Path(d) / 'a.glb', [f(rig, s) for s in 'lr' for f in (body.arm, body.leg)], rig, clips=['Greet', 'Walk']); made = through.Body(Path(d) / 'a.glb')
            self.assertEqual(len(made.rig.names), len(rig.names))
            return {(c, f['joint']): f['left'] for c in ('Greet', 'Walk') for f in through.clip(made, c)['flesh']}

    @PILLOW
    def test_a_bone_in_the_middle_keeps_the_flesh(self):
        before, after = self.left(False), self.left(True)
        for key in (('Greet', 'right elbow'), ('Greet', 'right shoulder'), ('Walk', 'left knee')):
            self.assertLess(before[key], .88, key); self.assertGreater(after[key], .95, key); self.assertLess(after[key], 1.10, key)

    def test_the_bank_keeps_its_bones_and_clips(self):
        from forge.rig import Rig
        a, b = Rig(self.BANK), Rig(self.BANK).halves(); self.assertEqual(a.names, b.names[:len(a.names)]); self.assertEqual(len(b.half), 8); self.assertEqual(a.clips.keys(), b.clips.keys())

    @PILLOW
    def test_hands_are_as_long_as_real_ones(self):
        from forge import body, glb, measure
        from forge.rig import Rig
        with tempfile.TemporaryDirectory() as d:
            for tall, fixed in ((1.8, False), (1.8, True), (1.6, True)):
                rig = Rig(self.BANK).fit(tall / 1.8); rig = rig.hands(tall) if fixed else rig
                glb.write(Path(d) / 'a.glb', [f(rig, s) for s in 'lr' for f in (body.arm, body.hand, body.leg)], rig, clips=['Idle'])
                lines, fine = measure.body(Path(d) / 'a.glb', height=tall); hands = [x for x in lines if 'hand' in x]
                self.assertEqual(len(hands), 2); self.assertEqual(all('ok' in x for x in hands), fixed, hands)
            self.assertTrue(measure.body(Path(d) / 'a.glb', height=1.3, meant=['hand', 'arm', 'thigh', 'shin', 'foot'])[1])      # a style may want them so

    @PILLOW
    def test_a_piece_is_measured_against_what_was_written(self):
        from forge import glb, measure, shape
        with tempfile.TemporaryDirectory() as d:
            glb.write(Path(d) / 'p.glb', [shape.tube('pack', [(0, 0, 0), (0, .30, 0)], .12, 24)])
            self.assertTrue(measure.pieces(Path(d) / 'p.glb', {'pack': [24, 30, 24]})[1]); self.assertTrue(measure.pieces(Path(d) / 'p.glb', {'pack': [0, 30, 0]})[1])
            self.assertFalse(measure.pieces(Path(d) / 'p.glb', {'pack': [24, 40, 24]})[1]); self.assertFalse(measure.pieces(Path(d) / 'p.glb', {'strap': [2, 2, 2]})[1])

    def test_each_finger_stops_at_the_haft(self):
        from forge import grip
        from forge.rig import Rig
        rig = Rig(self.BANK)
        for hand, thick in (('r', .012), ('r', .030), ('l', .020)):
            got = grip.close(rig, thick, hand)
            for finger, gap in got['gaps'].items(): self.assertLess(abs(gap), .004, (hand, thick, finger))
        thin, wide = (grip.close(rig, x, 'r')['palm'] for x in (.010, .030)); self.assertAlmostEqual(abs(wide[0]) - abs(thin[0]), .020, 2)

    def test_it_opens_and_closes_in_a_clip(self):
        from forge.rig import Rig
        rig = Rig(self.BANK); i = rig.find('index_02_r'); was = rig.world('Idle', 0.)[i]; rig.close('Idle', .016, when=[(.3, 0), (.6, 1)])
        for a, b in zip(was, rig.world('Idle', 0.)[i]): self.assertAlmostEqual(a, b, 4)
        self.assertGreater(max(abs(a - b) for a, b in zip(rig.world('Idle', .1)[i], rig.world('Idle', 1.)[i])), .1)


class Through(unittest.TestCase):
    """A body made here, with a hand where no hand can be."""
    BANK = Made.BANK

    @classmethod
    def setUpClass(cls):
        try: import PIL                                                            # noqa: F401
        except ImportError: raise unittest.SkipTest('no Pillow')
        from forge import body, glb
        from forge.rig import Rig
        t = tempfile.TemporaryDirectory(); cls.addClassCleanup(t.cleanup); cls.at = Path(t.name)
        r = Rig(cls.BANK); r.bend('Idle', 'Good', rest='l', apart=6)
        cls.rig = r; glb.write(cls.at / 'a.glb', [f(r, s) for s in 'lr' for f in (body.arm, body.leg)], r, clips=['Good'])

    def deep(self, move):
        """The same file, its right arm carried across by so many metres at the hand."""
        from forge import through
        b = through.Body(self.at / 'a.glb'); real = b.rig.world

        def world(name, t):
            w = [list(m) for m in real(name, t)]; j = b.rig.role('arm', 'r'); below = [i for i in range(len(w)) if j in b.rig._line(i)]
            to = w[b.rig.role('thigh', 'r')]; knee = w[b.rig.role('shin', 'r')]; hand = w[b.rig.role('hand', 'r')]
            for i in below:
                for k in range(3): w[i][12 + k] += move * (.5 * (to[12 + k] + knee[12 + k]) - hand[12 + k])
            return w
        b.rig.world = world; return through.clip(b, 'Good')

    def test_a_hand_in_the_thigh_is_found_and_one_beside_it_is_not(self):
        from forge import through
        bad, good = self.deep(1.), self.deep(0.)
        self.assertEqual([f for f in good['faults'] if f['what'].startswith('hand')], []); self.assertGreater(good['moments'], 9)
        f = next(f for f in bad['faults'] if (f['what'], f['in']) == ('hand_r', 'leg_r')); self.assertGreater(f['deep'], .02)
        lines, fine = through.told(bad); self.assertFalse(fine); self.assertIn('right', ' '.join(lines)); self.assertIn('leg', ' '.join(lines))

    def test_what_was_not_looked_at_is_not_well(self):
        from forge import through
        lines, fine = through.told(self.deep(0.)); self.assertFalse(fine); self.assertIn('not looked at', ' '.join(lines)); self.assertIn('left hand in head', ' '.join(lines))

    def test_a_joint_is_looked_at_before_it_is_refused(self):
        from forge import through
        r = {'clip': 'C', 'seconds': 1., 'moments': 12, 'asked': 9, 'moved': 1., 'faults': [], 'blind': []}; of = lambda left: through.told({**r, 'flesh': [{'joint': 'left knee', 'at': .5, 'degrees': 80, 'left': left}]})
        self.assertNotIn('LOOK', ' '.join(of(.8)[0])); lines, fine = of(.6); self.assertTrue(fine); self.assertIn('LOOK', ' '.join(lines)); self.assertFalse(of(.45)[1])

    def test_a_reason_stays_and_a_new_file_is_asked_again(self):
        from forge import glb, through
        import shutil
        f = self.at / 'b.glb'; shutil.copy(self.at / 'a.glb', f); self.assertIn('nobody asked', through.lacking(f)[0])
        bad = {'clip': 'Good', 'seconds': 1., 'moments': 12, 'asked': 9, 'moved': 1., 'blind': [], 'flesh': [], 'faults': [{'clip': 'Good', 'what': 'hand_r', 'in': 'leg_r', 'at': .5, 'deep': .04, 'from': .4, 'to': .6, 'place': [0, 0, 0]}]}
        through.keep(f, [bad]); self.assertIn('leg', through.lacking(f)[0]); through.keep(f, [bad], meant=[{'what': 'hand', 'in': 'leg', 'why': 'on his knee'}]); self.assertEqual(through.lacking(f), [])
        glb.write(f, self.parts(), self.rig, clips=['Good']); self.assertIn('newer', through.lacking(f)[0]); through.keep(f, [bad]); self.assertEqual(through.lacking(f), [], 'the reason is forgotten')

    def parts(self):
        from forge import body
        return [body.arm(self.rig, 'l'), body.leg(self.rig, 'l'), body.leg(self.rig, 'r')]

    def test_the_command(self):
        r = run('through', 'a.glb', cwd=self.at, fine=False); self.assertEqual(r.returncode, 1); self.assertIn('Good:', r.stdout); self.assertTrue((self.at / 'a.through.json').exists())
        r = run('through', 'a.glb', '--meant', 'hand:leg', cwd=self.at, fine=False); self.assertIn('WHAT:IN:why', r.stdout + r.stderr); self.assertNotIn('Traceback', r.stderr)
        r = run('through', 'a.glb', '--held', 'nothing.glb:hold.json', cwd=self.at, fine=False); self.assertIn('both of them there', r.stdout + r.stderr)

    def test_skin_that_comes_out_of_close_clothes_is_told(self):
        """Linen over a thigh: with the shares of the flesh it covers it in every clip; hung from the trunk alone, the thigh comes out of it."""
        try: import numpy                                                         # noqa: F401
        except ImportError: self.skipTest('no numpy')
        from forge import body, glb, through
        from forge.shape import Part, add, mul
        r = self.rig; leg = body.leg(r, 'l'); thigh, knee = r.at(r.names[r.role('thigh', 'l')]), r.at(r.names[r.role('shin', 'l')]); near = [i for i, p in enumerate(leg.v) if knee[1] + .03 < p[1] < thigh[1] - .03]; new = {i: n for n, i in enumerate(near)}; got = {}
        for name in ('same', 'stiff'):
            linen = Part('linen', [add(leg.v[i], mul(tuple((a - b) / max(1e-9, math.hypot(leg.v[i][0] - thigh[0], leg.v[i][2] - thigh[2])) if k != 1 else 0. for k, (a, b) in enumerate(zip(leg.v[i], thigh))), .008)) for i in near], [tuple(new[i] for i in t) for t in leg.f if all(i in new for i in t)], '#888888'); rows = r.weights(leg); hip = r.joints.index(r.role('hips')); r.told[id(linen)] = (linen, [rows[i] if name == 'same' else [(hip, 1.), (0, 0.), (0, 0.), (0, 0.)] for i in near])
            glb.write(self.at / f'{name}.glb', [leg, linen], r, clips=['Good', 'Walk']); got[name] = [f for f in through.clip(through.Body(self.at / f'{name}.glb'), 'Walk')['faults'] if 'shows' in f]
        self.assertEqual(got['same'], []); self.assertTrue(got['stiff']); f = got['stiff'][0]; self.assertEqual(f['in'], 'linen'); self.assertGreater(f['deep'], .01)
        lines, fine = through.told({'clip': 'Walk', 'seconds': 1., 'moments': 9, 'asked': 1, 'moved': 1., 'blind': [], 'flesh': [], 'faults': got['stiff']}); self.assertFalse(fine); self.assertIn('comes', ' '.join(lines))

    def test_four_lights(self):
        from forge import look
        r = run('lights', 'a.glb', '--px', '120', '--out', 'l.png', cwd=self.at); self.assertIn('by a fire', r.stdout); self.assertTrue((self.at / 'l.png').exists())
        s = look.load(self.at / 'a.glb'); grey = (0, 0, 0)

        def bright(light, yaw): im = look.draw(s, yaw, 0., 120, back=grey, fine=1, light=look.LIGHTS[light]); got = [sum(p) for p in im.getdata() if p != grey]; return sum(got) / len(got)
        self.assertGreater(bright('noon', 0), bright('noon', 180)); self.assertGreater(bright('against the sun', 180), bright('against the sun', 0)); self.assertGreater(bright('shade', 0), bright('by a fire', 180))


class Gate(Folder):
    def test_bones_do_not_pass_unasked(self):
        try: import PIL                                                            # noqa: F401
        except ImportError: self.skipTest('no Pillow')
        from forge import body, glb
        from forge.rig import Rig
        f = self.forge([ONE]); out = f.at / 'things' / 'keeper' / 'out'; out.mkdir(parents=True, exist_ok=True); r = Rig(Made.BANK); glb.write(out / 'k.glb', [body.leg(r, 'l')], r, clips=['Idle'])
        with self.assertRaises(SystemExit) as no: f.gate('keeper', 'bones', 'pass', 'me')
        self.assertIn('through', str(no.exception)); f.gate('keeper', 'bones', 'redo', 'me', 'x'); f.gate('keeper', 'bones', 'pass', 'user'); f.gate('keeper', 'paint', 'pass', 'user')
        (out / 'k.glb').rename(out / 'k_trials.glb'); f.gate('keeper', 'bones', 'pass', 'me')                                                     # hard poses in a file of their own hold nobody back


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


class Better(Folder):
    """A game that exists already: what is read of it, and whether a new model can take the place of an old one."""
    MAIN = """import * as THREE from 'three';
// anime look, please keep it
const scene = new THREE.Scene(); const camera = new THREE.PerspectiveCamera(50, 1, .1, 200);
scene.add(new THREE.AmbientLight('#ffffff', 2));
const ground = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.MeshStandardMaterial({ color: '#6fae5a' })); scene.add(ground);
new GLTFLoader().load('models/hero.glb', (g) => {
  const mixer = new THREE.AnimationMixer(g.scene); scene.add(g.scene);
  const idle = mixer.clipAction(THREE.AnimationClip.findByName(g.animations, 'Idle')); idle.play();
  const walk = g.animations.find((c) => c.name === 'Walk');
  g.scene.getObjectByName('hat').visible = true;
});
"""

    def game(self):
        from forge import glb
        from forge.rig import Rig
        from forge.shape import tube
        (self.at / 'src').mkdir(); (self.at / 'public' / 'models').mkdir(parents=True); (self.at / 'package.json').write_text('{"dependencies":{"three":"^0.170.0"}}'); (self.at / 'README.md').write_text('# Petal Road\nA little adventure with an anime look.')
        (self.at / 'src' / 'main.js').write_text(self.MAIN, 'utf-8'); rig = Rig(SKILL / 'assets' / 'bank' / 'starter-human.glb')

        def make(name, k=1., clips=('Idle', 'Walk'), hat='hat'):
            return glb.write(str(self.at / name), [tube('body', [(0, 0, 0), (0, .9 * k, 0), (0, 1.6 * k, 0)], [.2, .2, .1], sides=6), tube(hat, [(0, 1.6 * k, 0), (0, 1.8 * k, 0)], [.15, .05], sides=6)], rig, clips=list(clips))
        make('public/models/hero.glb'); return make

    def test_a_poor_anime_game_is_read_with_sense(self):
        self.game(); found = start.scan(self.at); told = '\n'.join(start.tell(found, 'es')); what = ' | '.join(h['what'] for h in found['hints'])
        self.assertEqual(start.family_of(found), 'cel'); self.assertFalse(found['empty'])
        for x in ('shaded smoothly', 'no dark line', 'no light with a direction', 'throws a shadow', 'no sky', 'ground is one bare colour', 'hero.glb'): self.assertIn(x, what)
        self.assertLess(what.index('no dark line'), what.index('hero.glb')); self.assertEqual(set(found['drawn']['asks']['clips']), {'Idle', 'Walk'}); self.assertIn('hat', found['drawn']['asks']['nodes']); self.assertIn('references/improve.md', told); self.assertIn('src/main.js:4', told)

    @PILLOW
    def test_what_takes_the_place_of_another_keeps_what_the_game_asks_for(self):
        from forge import instead
        make = self.game(); old = str(self.at / 'public/models/hero.glb'); scan = start.scan(self.at)['drawn']; make('same.glb'); self.assertTrue(instead.compare(old, str(self.at / 'same.glb'), scan=scan)[1])
        make('other.glb', k=1.4, clips=('Idle',), hat='cap'); lines, ok = instead.compare(old, str(self.at / 'other.glb'), scan=scan); said = '\n'.join(lines)
        self.assertFalse(ok); self.assertIn('Walk', said); self.assertIn('hat', said); self.assertIn('+40 %', said)
        self.assertNotEqual(run('instead', 'public/models/hero.glb', 'other.glb', '--game', '.', cwd=self.at, fine=False).returncode, 0)


class Drawn(unittest.TestCase):
    """Anime: what is drawn lies on the face, and the line leaves it alone."""
    def test_eyes_lie_on_the_face_and_lock_by_lock_the_hair_has_names(self):
        from forge import body, cel
        from forge.shape import size, sub
        lm = cel.face(chin=.88, scale=1.14); face = cel.calm(body.head(lm, soft=.12)); eyes = cel.eyes(face); names = [p.name for p in eyes]
        for n in ('eye_l', 'iris_r', 'pupil_l', 'lash_r', 'light_l'): self.assertIn(n, names)
        mid = (0., face.skin((0, 0, 1))[1], face.skin((0, 1, 0))[2])
        for p in eyes:
            self.assertTrue(p.unlit and p.double)
            for q in p.v[::7]: d = sub(q, mid); l = size(d); out = l - size(sub(face.skin(tuple(x / l for x in d)), mid)); self.assertTrue(-.0006 < out < .005, (p.name, out))
        hair = cel.hair(face, '#4a3a7c'); self.assertIn('lock_01', [p.name for p in hair]); self.assertGreater(len(hair), 15)
        lined = {p.name for p in cel.lines([face, *eyes, *hair])}; self.assertIn('cap_line', lined); self.assertFalse([n for n in lined if n.startswith(('eye', 'iris', 'lash'))])
        self.assertEqual(cel.mouth(face).name, 'mouth'); self.assertEqual(cel.mouth(face, open_=.6).name, 'mouth')

    def test_a_head_of_the_nineties_has_its_spikes_and_its_light_and_points_lose_their_line(self):
        if not importlib.util.find_spec('numpy'): self.skipTest('numpy is not here')
        from forge import cel
        lm, parts = cel.head('nineties'); names = [p.name for p in parts]
        for n in ('spike_00', 'gleam0', 'nose_mark', 'iris_l'): self.assertIn(n, names)
        spike = next(p for p in parts if p.name == 'spike_00'); self.assertLess(min(spike.line), .1); self.assertEqual(max(spike.line), 1.); self.assertIn('lock_01', [p.name for p in cel.head('modern')[1]])
        with self.assertRaises(SystemExit): cel.head('eighties')

    def test_shin_and_calf_are_one_bone_and_a_heavy_person_is_said_when_saved(self):
        import contextlib, io
        from forge import glb
        from forge.rig import Rig
        from forge.shape import box
        bank = str(SKILL / 'assets' / 'bank' / 'starter-human.glb'); self.assertEqual(Rig(bank).fit(1, {'shin': 1.1}).bind, Rig(bank).fit(1, {'calf': 1.1}).bind)
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()) as said:
            f = Path(t) / 'forge' / 'things'; f.mkdir(parents=True); (Path(t) / 'forge' / 'style.json').write_text('{"budget": {"person": 10}}'); glb.write(str(f / 'x.glb'), [box('b', 1, 1, 1)], Rig(bank), clips=['Idle'])
        self.assertIn('this game wrote 10', said.getvalue())

    def test_the_first_sheet_starts_from_what_the_game_shows_today(self):
        try: from PIL import Image
        except ImportError: self.skipTest('Pillow is not here')
        from forge import plan, sheet
        with tempfile.TemporaryDirectory() as t:
            r = Path(t); d = r / 'forge' / 'things' / 'hana'; d.mkdir(parents=True); (r / 'forge' / 'style.json').write_text(json.dumps(start.draft(start.scan(r), 'cel'))); (r / 'forge' / 'plan.json').write_text(json.dumps({'things': [{'id': 'hana', 'kind': 'person'}]})); (d / 'thing.json').write_text('{"name": "Hana", "brief": "a courier"}')
            f = plan.Forge(r / 'forge'); self.assertEqual(sheet.references(f, 'hana', 'turnaround'), []); Image.new('RGB', (8, 8)).save(d / '1_before.png')
            self.assertEqual([p.name for p in sheet.references(f, 'hana', 'turnaround')], ['1_before.png']); self.assertIn('as the game shows it TODAY', sheet.order('turnaround', f.style, f.thing('hana'))); self.assertNotIn('TODAY', sheet.order('head', f.style, f.thing('hana')))

    def test_clothes_grown_round_the_bones_keep_their_shares_through_cuts_and_sleeves_their_length(self):
        if not importlib.util.find_spec('numpy'): self.skipTest('numpy is not here')
        import numpy as np
        from forge import garb
        from forge.rig import Rig
        rig = Rig(str(SKILL / 'assets' / 'bank' / 'starter-human.glb')).fit(.92).hands(1.70); rig.stance(arms=58); g = garb.Body(rig); skin = g.trunk(True, loose=.013, faces=900, to=1.5); coat = skin.cut(g.hem(1.12), g.along('l', 1.1), g.along('r', 1.1))
        self.assertTrue(np.allclose(coat.w.sum(1), 1, atol=1e-6)); self.assertLess(coat.v[:, 1].min(), 1.12); trunk = np.abs(coat.v[:, 0]) < .1; self.assertGreater(coat.v[trunk, 1].min(), 1.119)
        low = [i for i, j in enumerate(rig.joints) if any(k in rig.names[j].lower() for k in ('thigh', 'pelvis', 'spine'))]; cuff = skin.cut(g.after('l', 1.0), g.along('l', 1.3)); self.assertLess(cuff.w[:, low].sum(1).max(), .05)
        p = coat.thick(.006).part('coat', '#aa3333', inside='#552222'); self.assertEqual(len(p.shares), len(p.v)); from forge.shape import outline; line = outline(p); self.assertEqual(len(line.f), len(p.f) - (p.inner[1] - p.inner[0])); self.assertIs(line.shares, p.shares)
        fold = coat.ink('fold', [('front', .09, 1.28), ('front', .08, 1.2)], [.02, 0]); self.assertTrue(fold.unlit and fold.double); self.assertEqual(len(fold.shares), len(fold.v))

    def test_a_drawn_style_has_two_tones_and_no_more(self):
        try: import numpy as np
        except ImportError: self.skipTest('numpy is not here')
        from forge import view
        from forge.shape import lathe
        ball = lathe('ball', [(.3 * math.sin(math.pi * k / 24), .3 - .3 * math.cos(math.pi * k / 24)) for k in range(25)], sides=48, tone='#cc5544'); im = view.draw(ball, 30, 0, 160, cel=True, ground=(0, 0, 0)); mid = np.round(im[60:100, 60:100].reshape(-1, im.shape[-1])[:, :3], 2); self.assertLessEqual(len(np.unique(mid, axis=0)), 6)


class Attitudes(Folder):
    """The clay of a body in the attitudes of its sheets."""
    def body(self):
        from forge import body, glb
        from forge.rig import Rig
        rig = Rig(SKILL / 'assets' / 'bank' / 'starter-human.glb').fit(1.).hands(1.8); rig.stance(arms=45); at = self.at / 'clay.glb'
        glb.write(str(at), [body.head(), body.torso(rig), body.arm(rig, 'r'), body.hand(rig, 'r'), body.arm(rig, 'l'), body.leg(rig, 'l'), body.leg(rig, 'r')], rig, clips=['Idle', 'Walk']); return at

    def test_one_look_at_the_clay_under_its_sheets(self):
        try: from PIL import Image
        except ImportError: self.skipTest('no Pillow')
        f = self.forge([ONE]); clay = self.body(); here = f.at / 'things' / 'keeper'; (here / 'sheets').mkdir(parents=True, exist_ok=True)
        for n in ('turnaround', 'hands'): Image.new('RGB', (300, 200), '#c8c8c8').save(here / 'sheets' / f'{n}.png')
        run('beside', 'keeper', str(clay), cwd=self.at); self.assertEqual({p.stem for p in (here / 'beside').glob('*.png')}, {'turnaround', 'hands'})
        self.assertRegex(run('beside', 'keeper', str(clay), 'hands', 'palm@fist', cwd=self.at).stdout, r'palm: (Walk|Idle) at')
        f.gate('keeper', 'legs', 'skip', 'me', 'a robe to the ground'); f.gate('keeper', 'paint', 'pass', 'me')          # nobody is held up by it

    def test_the_attitudes_are_what_they_say(self):
        from forge import attitude
        from forge.rig import Rig
        rig = Rig(self.body()); at = lambda w, role, s: w[rig.role(role, s)][12:15]
        w = attitude.strike(rig, 'arms up'); self.assertGreater(at(w, 'hand', 'r')[1], at(w, 'head', 'r')[1] + .1); w = attitude.strike(rig, 'squat'); self.assertGreater(at(w, 'shin', 'l')[2], at(w, 'thigh', 'l')[2] + .25)
        w = attitude.strike(rig, 'bent forward'); self.assertGreater(at(w, 'head', 'l')[2], at(w, 'hips', 'l')[2] + .25); w = attitude.strike(rig, 'rest'); self.assertEqual(at(w, 'hand', 'l'), at(rig.bind, 'hand', 'l'))
        closed = attitude.fists(rig); self.assertLess(closed[0][0], closed[-1][0])

    @PILLOW
    def test_the_orders_say_hands_fingers_and_what_is_held(self):
        from forge import sheet
        style = start.draft(start.scan(self.at), 'cel'); say = lambda k, **more: sheet.order(k, style, {'name': 'K', 'brief': 'a smith', **more})
        self.assertIn('four fingers and one thumb', say('hands')); self.assertIn('a round wooden haft 4 cm thick', say('grip', grip='a round wooden haft 4 cm thick')); self.assertIn('arms straight up', say('attitudes')); self.assertIn('three fingers', say('hands', fingers='three fingers and one thumb'))


class AfterAYes(Folder):
    def test_what_was_accepted_is_not_asked_again(self):
        f = self.forge([ONE, TWO]); f.shown('pilot', 'sheets', 'yes'); f.shown('keeper', 'done', 'yes'); said = run('status', cwd=self.at).stdout
        self.assertIn('show clay pilot', said); self.assertNotIn('show sheets pilot', said)
        f.shown('pilot', 'clay', 'yes'); f.shown('keeper', 'done', 'yes'); self.assertIn('show done pilot', run('status', cwd=self.at).stdout)
        f.shown('pilot', 'done', 'yes'); self.assertIn('what was made is accepted', run('status', cwd=self.at).stdout)

    def test_a_build_that_stopped_is_not_judged_by_the_model_of_before(self):
        f = self.forge([ONE]); here = f.at / 'things' / 'keeper'; code = 'from pathlib import Path\nfrom forge import glb, shape\nout = Path(__file__).parent / "out" / "keeper.glb"\n{}glb.write(out, [shape.tube("t", [(0, 0, 0), (0, 1, 0)], .1)])\n'
        (here / 'build.py').write_text(code.format(''), 'utf-8'); run('build', 'keeper', cwd=self.at); glb_ = here / 'out' / 'keeper.glb'; os.utime(glb_, (1e9, 1e9)); run('look', str(glb_), cwd=self.at); self.assertFalse((here / '.stopped').exists())
        (here / 'build.py').write_text(code.format('1 / 0\n'), 'utf-8'); self.assertTrue(run('build', 'keeper', cwd=self.at, fine=False).returncode)
        for what in (('look', str(glb_)), ('show', 'clay', 'keeper', '--no-open', '--hours', '0.0001')): r = run(*what, cwd=self.at, fine=False); self.assertTrue(r.returncode); self.assertIn('of before', r.stderr); self.assertNotIn('Traceback', r.stderr)
        (here / 'build.py').write_text(code.format('') + 'raise SystemExit(0)\n', 'utf-8'); run('build', 'keeper', cwd=self.at); run('look', str(glb_), cwd=self.at)

    def test_instead_reads_the_game(self):
        bank = str(SKILL / 'assets' / 'bank' / 'starter-human.glb'); (self.at / 'game.js').write_text("play('Idle')", 'utf-8')
        r = run('instead', bank, bank, '--game', '.', cwd=self.at, fine=False); self.assertNotIn('Traceback', r.stderr)

    def test_who_waits_keeps_the_hands_off_what_is_worn(self):
        from forge import body
        from forge.rig import Rig
        from forge.shape import box
        def hand(parts):
            rig = Rig(SKILL / 'assets' / 'bank' / 'starter-human.glb').fit(1.).hands(1.8); rig.stance(arms=57); rig.calm(parts=parts); return rig.world('Idle', .2)[rig.role('hand', 'l')][12]
        self.assertGreater(hand([box('skirt', .9, .5, .5, (0, .85, 0)).set(bones=['pelvis'])]), hand([box('belt', .2, .1, .2, (0, 1., 0)).set(bones=['pelvis'])]) + .05)


class Examples(unittest.TestCase):
    """What a stranger copies has to work as it is."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.at = Path(self.tmp.name); self.addCleanup(self.tmp.cleanup)

    def test_the_corner(self):
        from forge import join
        run('example', 'corner', 'place', cwd=self.at); run('build', 'place', cwd=self.at); out = self.at / 'forge' / 'things' / 'place' / 'out'
        self.assertEqual({p.stem for p in out.glob('*.glb')}, {'house', 'house_b', 'house_c', 'tree', 'bush', 'flowers', 'stones', 'fence', 'letterbox'})
        for p in sorted(out.glob('*.glb')): self.assertLessEqual(join.join(p)[2], 2, p.name); self.assertLess(join.triangles(p), 8000, 'three houses, a dozen trees and a person have to fit under 150,000')
        self.assertNotEqual(run('example', 'corner', 'place', cwd=self.at, fine=False).returncode, 0)          # what somebody has changed is not written over

    def test_a_person_for_afar(self):
        try: import numpy
        except ImportError: self.skipTest('numpy is not here')
        from forge import join
        from forge.rig import Rig
        run('example', 'person', 'ann', cwd=self.at); run('build', 'ann', '--faces', '9000', cwd=self.at); out = self.at / 'forge' / 'things' / 'ann' / 'out'
        self.assertLess(join.triangles(out / 'ann.9000.glb'), 12000); self.assertIn('Jump_Air', Rig(out / 'ann.9000.glb').clips)
        from forge import through
        f = out / 'ann.9000.glb'; b = through.Body(f); through.keep(f, [through.clip(b, c) for c in ('Idle', 'Walk')]); self.assertEqual(through.lacking(f, clips=('Idle', 'Walk')), [], 'a page would hold back the person of the guide')
        ran = through.clip(b, 'Jog'); self.assertGreater(min(x['left'] for x in ran['flesh']), .60, 'what is grown round the bones has the bones in the middle of its joints too'); self.assertEqual([x for x in ran['faults'] if x['in'] == 'cloth' and 'leg' in x['what']], [])
        said = run('join', str(out / 'ann.9000.glb'), '--fixed', cwd=self.at).stdout; self.assertIn('hardly any skin', said); self.assertRegex(said, r'draws \d+ -> 5')

    def test_the_one_of_the_nineties(self):
        try: import numpy
        except ImportError: self.skipTest('numpy is not here')
        from forge import join
        run('example', 'person-90s', 'rin', cwd=self.at); run('build', 'rin', cwd=self.at); self.assertLess(join.triangles(self.at / 'forge' / 'things' / 'rin' / 'out' / 'rin.glb'), 25000)

    def test_smooth_hair_ends_in_one_line_and_eyes_grow_from_afar(self):
        from forge import body, cel
        f = cel.calm(body.head(cel.face(), soft=.10)); hair = cel.smooth(f, '#803050', long_=.03, uneven=0.); falls = [p for p in hair if p.name.startswith('lock_') and 'under' not in p.name][:17]
        self.assertEqual(len(falls), 17); ends = [min(q[1] for q in p.v) for p in falls]; self.assertLess(max(ends) - min(ends), .004); self.assertAlmostEqual(min(ends), .03, delta=.006)
        half = lambda p: (lambda y: max(q[0] for q in y) - min(q[0] for q in y))([q for q in p.v if abs(q[1] - .07) < .03]); self.assertGreater(half(max(falls, key=lambda p: -abs(sum(q[0] for q in p.v)))), .03, 'a strand is as wide near its end as above')
        self.assertEqual([cel.larger(x) for x in (0, 320, 900)], [1., 1., 1.]); self.assertAlmostEqual(cel.larger(250), 1.131, 2); self.assertEqual(cel.larger(60), 1.3)

    def test_the_numbers_are_read_off_the_sheets(self):
        try: import numpy
        except ImportError: self.skipTest('numpy is not here')
        from PIL import Image, ImageDraw
        from forge import cel, read
        ink, skin, hair = (30, 20, 40), (250, 214, 180), (70, 130, 160); here = self.at / 'ann'; (here / 'sheets').mkdir(parents=True)
        def head(d, x, y, k):
            e = lambda a, b, c, f, fill, w=6: d.ellipse([x + a * k, y + b * k, x + c * k, y + f * k], fill, ink, max(1, int(w * k)))
            d.line([x, y + 8 * k, x - 14 * k, y - 60 * k], hair, int(14 * k)); e(-190, 0, 190, 380, hair); d.rectangle([x - 45 * k, y + 380 * k, x + 45 * k, y + 520 * k], skin); e(-130, 120, 130, 420, skin)
            for s in (-1, 1): e(s * 65 - 32, 230, s * 65 + 32, 290, (255, 255, 255), 2); d.ellipse([x + (s * 65 - 14) * k, y + 240 * k, x + (s * 65 + 14) * k, y + 284 * k], (40, 60, 120))
            d.line([x - 30 * k, y + 360 * k, x + 30 * k, y + 360 * k], ink, max(1, int(5 * k)))
        im = Image.new('RGB', (1400, 700), (200, 200, 200)); d = ImageDraw.Draw(im); head(d, 300, 100, 1.); head(d, 1000, 100, 1.); im.save(here / 'sheets' / 'head.png')
        im = Image.new('RGB', (1200, 900), (200, 200, 200)); d = ImageDraw.Draw(im)
        for x in (300, 800): d.rectangle([x - 60, 200, x + 60, 840], (200, 90, 40)); head(d, x, 60, .4)
        im.save(here / 'sheets' / 'turnaround.png')
        h = read.head(here / 'sheets' / 'head.png'); near = lambda a, b, by: self.assertLessEqual(abs(a - b), by, h)
        near(h['top'], 100, 4); near(h['chin'], 517, 5); near(h['mid'], 300, 3); near(h['eye'][0], 365, 4); near(h['eye'][1], 360, 5); near(h['mouth'], 460, 6); self.assertEqual(h['skin'], '#fad6b4')
        f = read.figure(here / 'sheets' / 'turnaround.png', (here / 'sheets' / 'head.png', h)); near(f['top'], 60, 3); near(f['mid'], 300, 3); near(f['sole'], 840, 2); near(f['chin'], 227, 5)
        said = '\n'.join(read.person(here)); self.assertIn('TOP, SOLE, MID, CHIN_T = ', said); self.assertTrue((here / 'turnaround.ruled.png').exists())
        said = cel.against([], here / 'sheets' / 'head.png', 118, 636, 338); self.assertEqual(len(said), 1); self.assertIn('read ID', said[0], 'no advice about the face from the numbers of another sheet')

    def test_a_thinner_piece_keeps_its_bones_and_its_line(self):
        from forge import cel, shape
        p = shape.loft('p', [dict(y=i * .1, w=.1, d=.1) for i in range(12)], 16, 1, True); p.shares = [(i,) for i in range(len(p.v))]; where = dict(zip(p.shares, p.v)); full = len(p.f)
        shape.thin([p], full // 2); self.assertEqual(len(p.shares), len(p.v)); self.assertTrue(all(where[s] == v for s, v in zip(p.shares, p.v)))
        q = shape.loft('q', [dict(y=i * .1, w=.1, d=.1) for i in range(12)], 16, 1, True); line = cel.lines([q])[0]; self.assertLessEqual(len(line.f), full * .55); self.assertEqual(len(q.f), full)


class Package(unittest.TestCase):
    def test_no_command_uses_what_only_another_one_brought_in(self):
        """A name imported in one branch is a local of the whole function: where it was not imported, it is an error that nobody sees until the command is run."""
        import ast
        tree = ast.parse(CLI.read_text('utf-8')); wrong = []
        def brought(nodes): return {(a.asname or a.name).split('.')[0] for n in nodes for x in ast.walk(n) if isinstance(x, (ast.Import, ast.ImportFrom)) for a in x.names}
        for fn in (n for n in tree.body if isinstance(n, ast.FunctionDef)):
            chains = [n for n in fn.body if isinstance(n, ast.If)]; every = brought(chains); whole = brought([n for n in fn.body if not isinstance(n, ast.If)])
            for n in chains:
                while n:
                    have = brought(n.body) | whole | {a.arg for x in ast.walk(n) if isinstance(x, ast.Lambda) for a in x.args.args} | {x.id for b in n.body for x in ast.walk(b) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store)}
                    wrong += [f'{fn.name}:{x.lineno} {x.id}' for b in n.body for x in ast.walk(b) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load) and x.id in every - have]
                    n = n.orelse[0] if len(n.orelse) == 1 and isinstance(n.orelse[0], ast.If) else None
        self.assertEqual(wrong, [])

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


class Seen(unittest.TestCase):
    """What makes a thing look polygonal, and the paint that comes out of the relief."""
    @PILLOW
    def test_a_coarse_ball_is_refused_and_a_round_one_is_not(self):
        import math
        from forge import facets, glb
        from forge.shape import lathe
        with tempfile.TemporaryDirectory() as t:
            got = []
            for n in (8, 64):
                half = [(.3 * math.sin(math.pi * k / (n // 2)), .3 - .3 * math.cos(math.pi * k / (n // 2))) for k in range(n // 2 + 1)]
                f = Path(t) / f'{n}.glb'; glb.write(str(f), [lathe('ball', half, sides=n)]); got.append(facets.ask(str(f), 600)[1])
            self.assertEqual(got, [False, True])

    def test_hollows_are_dark_and_edges_bare(self):
        try: import numpy as np
        except ImportError: self.skipTest('numpy is not here')
        from forge import finish
        n = 96; u, v = np.meshgrid(np.linspace(0, .1, n), np.linspace(0, .1, n)); h = .004 * np.cos(u * 2 * np.pi / .05); d = .1 / n; lean = np.stack([-np.gradient(h, axis=1) / d, 0 * h, 1 + 0 * h], -1); lean /= np.linalg.norm(lean, axis=-1, keepdims=True)
        with tempfile.TemporaryDirectory() as t:
            for k, a in (('place', np.stack([u, v, h], -1)), ('way', lean), ('lean', lean), ('shade', np.ones((n, n)))): np.save(f'{t}/{k}.npy', a.astype(np.float32))
            np.save(f'{t}/piece.npy', np.ones((n, n), np.int16)); Path(t, 'pieces.json').write_text('{"1": {"name": "flap", "matter": "leather"}}')
            f = finish.Finish(t).matter('flap', 'leather', ('#806040', '#201008', '#e0c090')); light = f.colour.mean(-1); self.assertGreater(light[:, 47:50].mean(), light[:, 23:26].mean() * 1.3)        # the crest and the bottom of the fold
            self.assertLess(f.rough[:, 47:50].mean(), f.rough[:, 23:26].mean())
            for p in f.save(f'{t}/flap').values(): self.assertEqual(Path(p).read_bytes()[:4], b'\x89PNG')
            with self.assertRaises(SystemExit): f.matter('strap', 'iron', ('#000000',) * 3)
            # what is worn shows in the creases of the relief and nowhere else, and not all along them
            h = -.0016 * np.exp(-((u - .05) / .0016) ** 2); lean = np.stack([-np.gradient(h, axis=1) / d, 0 * h, 1 + 0 * h], -1); np.save(f'{t}/lean.npy', lean.astype(np.float32)); red = []
            for seed in range(6): f = finish.Finish(t); f.worn('#ff0000', seed=seed); red.append(f.colour[..., 0] - .5)
            red = np.max(red, 0)
            self.assertGreater(red[:, 46:50].max(), .1); self.assertLess(abs(red[:, :40]).max(), .01); self.assertLess((f.colour[:, 46:50, 0].max(1) > .55).mean(), .95)


class ThirdStranger(Folder):
    """What stopped or misled the third person who tried it knowing nothing."""
    HERO = {'id': 'mia', 'kind': 'person', 'level': 'hero', 'sample': True}

    def mia(self, things=None, **more):
        f = self.forge(things or [self.HERO], {'genre': 'adventure', 'look': 'flat'}).at; d = f / 'things' / 'mia'; d.mkdir(parents=True, exist_ok=True)
        (d / 'thing.json').write_text(json.dumps({'name': 'Mia', 'brief': 'a courier.', **more}), 'utf-8'); return f, d

    def test_a_hero_without_expressions_is_ordered(self):
        f, d = self.mia(); told = run('orders', 'mia', cwd=self.at).stdout; self.assertIn(': 1 orders', told); self.assertIn('4 more are painted FROM these', told); self.assertIn('not there yet', run('order', 'mia', 'head', cwd=self.at).stderr)
        (d / 'sheets').mkdir(); (d / 'sheets' / 'turnaround.png').write_bytes(b'x'); self.assertIn(': 4 orders', run('orders', 'mia', cwd=self.at).stdout)

    def test_what_was_accepted_whole_is_finished(self):
        self.mia(sheets=['turnaround', 'head'])
        for what in ('sheets', 'clay', 'done'): run('answer', what, 'mia', 'yes', cwd=self.at)
        said = run('status', cwd=self.at).stdout; self.assertIn('next: finished', said); self.assertNotIn('next: head', said)

    @PILLOW
    def test_the_shade_on_a_chin_is_not_a_mouth(self):
        import numpy as np
        from forge import cel
        skin = np.array((240, 195, 162.)); a = np.ones((500, 500, 3)) * skin; a[400:470, 180:330] = skin * .70; a[418:421, 230:271] = 30          # a mouth of 41 dots in a shade of 150
        for x in (170, 290): a[290:340, x:x + 40] = 250
        self.assertAlmostEqual(cel._read(a, 100, 500, 250, '#f0c3a2')['mouth'] * 400, 40, delta=2)

    def test_the_sheets_of_its_own_file_count(self):
        f, _ = self.mia(sheets=['turnaround', 'head']); self.assertEqual(plan.cost(plan.Forge(f))['todo'], [('mia', 'turnaround'), ('mia', 'head')])
        f, _ = self.mia(faces=['glad', 'hurt']); self.assertIn(('mia', 'faces'), plan.cost(plan.Forge(f))['todo'])

    def test_the_other_sheets_come_before_the_model(self):
        f, d = self.mia(sheets=['turnaround', 'head']); (d / 'sheets').mkdir(); (d / 'sheets' / 'turnaround.png').write_bytes(b'x')
        run('answer', 'sheets', 'mia', 'yes', cwd=self.at); what, words = plan.Forge(f).next(); self.assertEqual(what, 'model'); self.assertIn('accepted one: head', words)
        (d / 'sheets' / 'head.png').write_bytes(b'x'); self.assertNotIn('pictures', plan.Forge(f).next()[1])

    def test_the_words_of_an_order(self):
        from forge import sheet
        style = {'look': 'flat', 'genre': 'adventure'}; town = sheet.order('place', style, {'name': 'Town', 'brief': 'a square.', 'today': 'x.png'}); self.assertNotIn('face, hair', town); self.assertIn('without any person', town)
        for text in (town, sheet.order('turnaround', style, {'name': 'Mia', 'brief': 'a courier.', 'today': 'x.png'})): self.assertNotRegex(text, r'[^.]\.\.[^.]'); self.assertNotIn('a adventure', text); self.assertIn('an adventure', text)

    def test_only_codex_is_told_how_to_use_its_tool(self):
        f, _ = self.mia(); self.assertIn('image tool', run('order', 'mia', 'turnaround', cwd=self.at).stdout); (f / 'painter.json').write_text(json.dumps({'way': 'hand'}), 'utf-8')
        self.assertNotIn('image tool', run('order', 'mia', 'turnaround', cwd=self.at).stdout)

    @PILLOW
    def test_figures_in_two_rows_and_two_that_touch(self):
        from PIL import Image, ImageDraw
        from forge import sheet
        im = Image.new('RGB', (900, 600), (200, 200, 200)); d = ImageDraw.Draw(im)
        for i in range(6): x, y = 60 + i % 3 * 300, 30 + i // 3 * 300; d.rectangle((x, y, x + 120, y + 220 - 30 * (i % 2)), fill=(40, 40, 90))
        im.save(self.at / 'six.png'); lines, fine, boxes = sheet.measure(self.at / 'six.png', 6); self.assertEqual(len(boxes), 6); self.assertTrue(fine, lines)
        im = Image.new('RGB', (900, 600), (200, 200, 200)); d = ImageDraw.Draw(im)
        for x in (60, 360, 660): d.rectangle((x, 40, x + 120, 560), fill=(40, 40, 90))
        d.rectangle((180, 200, 380, 215), fill=(220, 190, 40)); im.save(self.at / 'three.png'); self.assertEqual(len(sheet.measure(self.at / 'three.png', 3)[2]), 3)

    def test_a_row_is_a_house(self):
        code = (SKILL / 'assets' / 'examples' / 'anime_corner.py').read_text('utf-8'); a = code.index('HOUSES = {'); b = code.index('}\n', a) + 2
        rows = "HOUSES = {'low': dict(high=2.2, gable=False), 'tall': dict(high=3.4, gable=True, chimney=(0, .4), dormer=True, wall='#123456')}\n"
        (self.at / 'two.py').write_text(code[:a] + rows + code[b:], 'utf-8'); r = subprocess.run([sys.executable, 'two.py', 'out'], cwd=self.at, capture_output=True, text=True, env={**os.environ, 'PYTHONPATH': str(SKILL / 'scripts')}); self.assertEqual(r.returncode, 0, r.stderr[-300:])
        from forge import look
        top = {n: max(p[1] for s in look.load(self.at / 'out' / f'{n}.glb') for p in s.p) for n in ('low', 'tall')}; self.assertGreater(top['tall'], top['low'] + 1.); self.assertIn('tall: its smoke comes out at', r.stdout); self.assertNotIn('low: its smoke', r.stdout)


if __name__ == '__main__': unittest.main()
