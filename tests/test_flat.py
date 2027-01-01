"""2D: frames out of a model (cells, feet on one line, a hole round them, the json), and painted layers (cut, level, repeat)."""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'game-forge'
CLI = SKILL / 'scripts' / 'forge.py'
BANK = SKILL / 'assets' / 'bank' / 'starter-human.glb'
sys.path.insert(0, str(SKILL / 'scripts'))

HAS = all(importlib.util.find_spec(m) for m in ('PIL', 'numpy'))


def forge(*args, cwd):
    r = subprocess.run([sys.executable, str(CLI), *args], cwd=cwd, capture_output=True, text=True, encoding='utf-8')
    if r.returncode: raise AssertionError(r.stdout + r.stderr)
    return r.stdout


@unittest.skipUnless(HAS, 'no Pillow or numpy')
class Frames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from forge import body, glb
        from forge.rig import Rig
        from forge.shape import blob
        cls.tmp = tempfile.TemporaryDirectory(); cls.at = Path(cls.tmp.name) / 'mi juego ñ'; cls.at.mkdir()
        rig = Rig(str(BANK))
        parts = [body.torso(rig, .9, tone='#d04040')] + [p for s in 'lr' for p in (body.arm(rig, s, .8, '#f0c0a0'), body.leg(rig, s, .9, tone='#304080'))]
        glb.write(str(cls.at / 'same.glb'), parts, rig, clips=['Idle', 'Jog'])
        x, y, z = body.joint(rig, 'thigh', 'l')
        bag = blob('bag', [('ball', (x + .16, y, z), .1)], .02, .03, tone='#806030').set(bones=['pelvis'])
        glb.write(str(cls.at / 'bag.glb'), parts + [bag], rig, clips=['Idle'])
        forge('sprites', 'same.glb', '--clips', 'Idle@4,Jog', '--cell', '120', '--line', '3', '--out', 'same', cwd=cls.at)
        forge('sprites', 'bag.glb', '--clips', 'Idle@2/0-1', '--cell', '120', '--out', 'bag', cwd=cls.at)
        cls.data = json.loads((cls.at / 'same' / 'same.json').read_text('utf-8'))

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def cells(self, clip, way='right'):
        from PIL import Image
        import numpy as np
        frames = {f['filename']: (t['image'], f) for t in self.data['textures'] for f in t['frames']}; out = []
        for name in self.data['animations'][f'{clip}/{way}']:
            image, f = frames[name]; r = f['frame']
            out.append(np.array(Image.open(self.at / 'same' / image).crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h']))))
        return out

    def test_the_json_says_what_an_engine_needs(self):
        d = self.data; w, h = d['meta']['cell']; c = d['clips']['Jog']
        self.assertEqual(h, 120); self.assertTrue(c['loop']); self.assertGreater(c['groundSpeed'], 30); self.assertAlmostEqual(c['frames'] / c['fps'], c['seconds'], 2)
        self.assertEqual(set(c['directions']), {'right', 'left'}); self.assertEqual(d['clips']['Idle']['fps'] and round(d['clips']['Idle']['fps']), 4)
        for t in d['textures']:
            for f in t['frames']:
                self.assertEqual((f['frame']['w'], f['frame']['h']), (w, h)); self.assertEqual(f['anchor'], f['pivot']); self.assertAlmostEqual(f['anchor']['y'], d['meta']['feet'][1] / h)
                self.assertLessEqual(f['frame']['x'] + w, t['size']['w']); self.assertLessEqual(f['frame']['y'] + h, t['size']['h'])

    def test_a_hole_round_it_a_dark_line_and_nothing_cut(self):
        for a in self.cells('Idle') + self.cells('Jog'):
            alpha = a[..., 3]
            self.assertEqual(int(alpha[0].max() + alpha[-1].max() + alpha[:, 0].max() + alpha[:, -1].max()), 0)          # the margin is there
            self.assertGreater((alpha == 255).sum(), 200)
            y = int(alpha.any(1).argmax()) + 2; x = int(alpha[y].argmax()) + 1
            self.assertLess(int(a[y, x, :3].max()), 60, 'the rim of it is the line')

    def test_the_feet_stay_on_one_line_and_the_middle_in_one_place(self):
        import numpy as np
        feet = self.data['meta']['feet'][1]; low, mid = [], []
        for a in self.cells('Idle'):
            rows, cols = np.nonzero(a[..., 3] > 127); low.append(rows.max()); mid.append(cols.mean())
        self.assertLessEqual(max(low) - min(low), 1); self.assertLessEqual(abs(int(np.median(low)) - feet), 6); self.assertLess(max(mid) - min(mid), 3)

    def test_one_side_turned_round_only_when_both_are_alike(self):
        same = self.data['meta']['mirrored']; bag = json.loads((self.at / 'bag' / 'bag.json').read_text('utf-8'))
        self.assertEqual(same, ['left']); self.assertEqual(self.data['clips']['Idle']['directions']['left'], {'flip': 'right'})
        self.assertEqual(bag['meta']['mirrored'], []); self.assertIn('Idle/left', bag['animations'])
        self.assertFalse(bag['clips']['Idle']['loop']); self.assertEqual(bag['clips']['Idle']['seconds'], 1)          # a piece of a clip

    def test_pixel_art_and_a_thing_without_bones(self):
        from PIL import Image
        from forge import glb
        from forge.shape import blob
        glb.write(str(self.at / 'stone.glb'), [blob('stone', [('ball', (0, .3, 0), .3)], .04, .06, tone='#808890')])
        forge('sprites', 'stone.glb', '--views', 'front', '--pixel', '24,6', '--out', 'px', cwd=self.at)
        im = Image.open(self.at / 'px' / 'still.png'); seen = im.getcolors(999)
        self.assertEqual(im.height, 24); self.assertEqual({c[3] for _, c in seen}, {0, 255}); self.assertLessEqual(len({c[:3] for _, c in seen if c[3]}), 6)

    def test_the_starter_bank_jogs_and_jumps(self):
        from forge.rig import Rig
        self.assertTrue({'Jog', 'Jump_Start', 'Jump_Air', 'Jump_Land'} <= set(Rig(str(BANK)).clips))


@unittest.skipUnless(HAS, 'no Pillow or numpy')
class Layers(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.at = Path(self.tmp.name); self.addCleanup(self.tmp.cleanup)

    def raw(self, name, boxes):
        from PIL import Image, ImageDraw
        im = Image.new('RGB', (320, 160), (255, 0, 255)); d = ImageDraw.Draw(im)
        for box, tone in boxes: d.rectangle(box, fill=tone)
        (self.at / 'back' / 'raw').mkdir(parents=True, exist_ok=True); im.save(self.at / 'back' / 'raw' / f'{name}.png')

    def test_a_draft_orders_cut_level_and_repeat(self):
        from PIL import Image
        forge('layers', 'back', '--from', 'accepted.png', cwd=self.at)
        spec = json.loads((self.at / 'back' / 'layers.json').read_text('utf-8'))
        self.assertEqual([x['name'] for x in spec['layers']], ['sky', 'far', 'middle', 'play', 'front'])
        for x in spec['layers']: x['keep'], x['gone'] = 'the stones', 'the girl'
        spec['layers'] = [x for x in spec['layers'] if x['name'] == 'play'] + [{'name': 'things', 'speed': 1, 'key': 'magenta', 'piece': True, 'split': ['post', 'stone'], 'what': 'two things', 'wide': {'stone': 30}}]
        (self.at / 'back' / 'layers.json').write_text(json.dumps(spec), 'utf-8')
        said = forge('layers', 'back', '--paint', cwd=self.at)                 # no painter agreed: the orders only
        order = (self.at / 'back' / 'raw' / 'play.order.txt').read_text('utf-8')
        for words in ('KEEP from the attached picture: the stones', 'LEAVE OUT, entirely: the girl', 'LIGHT:', 'WHAT FOR:', '#FF00FF', 'dead level'): self.assertIn(words, order)
        self.assertIn('orders', said)
        self.raw('play', [((0, 100 + x // 40, x, 159), (120, 90, 60)) for x in (319,)] + [((x, 100 + x // 60, x + 59, 159), (120, 90, 60)) for x in range(0, 320, 60)])
        self.raw('things', [((20, 60, 40, 159), (140, 100, 60)), ((150, 100, 229, 159), (150, 150, 150))])
        forge('layers', 'back', cwd=self.at)
        spec = json.loads((self.at / 'back' / 'layers.json').read_text('utf-8')); play, things = spec['layers']
        self.assertEqual(play['repeat'], 'wrap'); self.assertLess(play['size'][0], 320); self.assertEqual(things['pieces']['stone']['size'][0], 30); self.assertEqual(things['pieces']['post']['size'], [21, 100])
        im = Image.open(self.at / 'back' / play['file']).convert('RGBA'); g = play['ground']
        tops = [next(y for y in range(im.height) if im.getpixel((x, y))[3] > 127) for x in range(0, im.width, 7)]
        self.assertLessEqual(max(tops) - min(tops), 2); self.assertLessEqual(abs(tops[0] - g), 1)
        r, gg, b, a = im.getpixel((5, im.height - 3)); self.assertEqual(a, 255); self.assertLess(b, r)          # no magenta in it

    def test_soft_edges_lose_the_key_too(self):
        from PIL import Image, ImageDraw, ImageFilter
        from forge import layers
        im = Image.new('RGB', (120, 80), (255, 0, 255)); ImageDraw.Draw(im).ellipse((30, 20, 90, 100), fill=(50, 120, 40))
        got = layers.cut(im.filter(ImageFilter.GaussianBlur(4)), 'magenta', soft=True)
        self.assertEqual(got.getpixel((3, 3))[3], 0); self.assertEqual(got.getpixel((60, 60))[3], 255)
        for x in range(20, 100, 3):
            r, g, b, a = got.getpixel((x, 50))
            if a > 40: self.assertLess(min(r, b) - g, 25, (x, r, g, b, a))


if __name__ == '__main__': unittest.main()
