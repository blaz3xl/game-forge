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
        has = {'system': 'Linux', 'blender': True, 'card_gb': 24, 'node': True}; things = [{'id': 'a', 'kind': 'person'}]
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

    def test_joints_names_the_bones(self):
        from forge import body, glb, judge
        from forge.rig import Rig
        r = Rig(self.BANK); glb.write(self.at / 'a.glb', [body.arm(r, 'l'), body.leg(r, 'l')], r, clips=['Idle']); r.bend('Idle', rest='l'); glb.write(self.at / 'b.glb', [body.arm(r, 'l'), body.leg(r, 'l')], r, clips=['Idle'])
        lines, _ = judge.joints(self.at / 'a.glb', self.BANK, 'Idle', 4); self.assertIn('ok   the bones of the body', ' '.join(lines))
        lines, fine = judge.joints(self.at / 'b.glb', self.BANK, 'Idle', 4); said = ' '.join(lines); self.assertFalse(fine); self.assertIn('upperarm_l', said); self.assertRegex(said, r'fingers that are not.*_l')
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
