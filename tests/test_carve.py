"""The sculpted relief: pictures whose relief is known are read, and what comes out has to be that relief."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / 'skills' / 'game-forge'
sys.path.insert(0, str(SKILL / 'scripts'))
try:
    import numpy as np
    from PIL import Image
    from forge import dense, rays, sculpt
except ImportError: np = None


def quiet(f, *a, **k):
    with redirect_stdout(io.StringIO()): return f(*a, **k)


@unittest.skipUnless(np, 'numpy and Pillow are needed')
class Carved(unittest.TestCase):
    def setUp(self): sizes = sculpt.SIZES; sculpt.SIZES = ((420, 420), (640, 420), (420, 640)); self.addCleanup(setattr, sculpt, 'SIZES', sizes); t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.at = Path(t.name) / 'mi cofre ñ'; self.at.mkdir()

    def ball(self, unfolded=True, r=.2):
        p = dense.Piece('ball', *self._ball(r))
        if unfolded: quiet(dense.unfold, [p], 256)
        return quiet(dense.save, str(self.at / 'ball.glb'), [p])

    def _ball(self, r, n=28):
        t, a = np.linspace(0, np.pi, n + 1)[1:-1], np.arange(2 * n) * np.pi / n; v = [(0, r, 0), (0, -r, 0)] + [(r * np.sin(x) * np.sin(y), r * np.cos(x), r * np.sin(x) * np.cos(y)) for x in t for y in a]; m = 2 * n; f = [(0, 2 + i, 2 + (i + 1) % m) for i in range(m)] + [(1, 2 + (n - 2) * m + (i + 1) % m, 2 + (n - 2) * m + i) for i in range(m)]
        for k in range(n - 2): f += [q for i in range(m) for a_, b in ((2 + k * m + i, 2 + k * m + (i + 1) % m),) for q in ((a_, a_ + m, b + m), (a_, b + m, b))]
        return np.array(v, float), np.array(f)

    @staticmethod
    def high(p): return .002 * sum(np.sin(p @ np.array(d) * 70 + i) for i, d in enumerate(((1, .2, .1), (.3, 1, -.2), (-.5, .7, .5), (.6, .6, -.6), (.1, -.3, 1))))

    def sculpted(self, file):
        """What a painter would give back: the same views of a ball with known bumps."""
        net = sculpt._net(sculpt.File(file), {}); told = json.loads((self.at / 'sculpt' / 'views.json').read_text('utf-8'))
        for name, r in told['panels'].items():
            im = np.asarray(Image.open(self.at / 'sculpt' / f'{name}.png'), np.float32) / 255; im = im.copy()
            for o in r['views']:
                who, n, deep = sculpt._see(net, o, *o['size']); R, A = np.array(o['turn']), np.stack(rays.eye(o['yaw'], o['pitch'])); y, x = np.nonzero(who >= 0); W = n[y, x] @ A; p = W * .2; e = 1e-4; g = np.stack([(self.high(p + e * d) - self.high(p - e * d)) / (2 * e) for d in np.eye(3)], 1); g -= W * (g * W).sum(1, keepdims=True); m = dense.unit(W - g) @ A.T; im[y + o['from'][1], x + o['from'][0]] = sculpt._even(m)[:, None]
            Image.fromarray((im * 255).astype(np.uint8)).save(sculpt.file_of(self.at, f'sculpt-{name}'))

    def test_known_bumps_come_back(self):
        f = self.ball(); quiet(sculpt.views, self.at, f); self.sculpted(f); out = quiet(sculpt.carve, self.at, f, size=512, deep=.01); self.assertTrue(out.exists()); b = self.at / 'sculpt' / 'bake'; way, place, on = (np.load(b / f'{k}.npy') for k in ('way', 'place', 'piece')); m = on > 0; n, p = way[m], place[m]; u = dense.unit(p); e = 1e-4
        g = np.stack([(self.high(u * .2 + e * d) - self.high(u * .2 - e * d)) / (2 * e) for d in np.eye(3)], 1); g -= u * (g * u).sum(1, keepdims=True); got = -(n / (n * u).sum(1, keepdims=True) - u); like = (g * got).sum() / np.sqrt((g * g).sum() * (got * got).sum()); self.assertGreater(like, .7); self.assertGreater((g * got).sum() / (g * g).sum(), .5)
        d = sculpt.File(out).doc; mat = d['materials'][0]; self.assertIn('normalTexture', mat); self.assertIn('occlusionTexture', mat)

    def test_a_net_without_a_place_in_a_picture_gets_one_and_colour_goes_on(self):
        f = self.ball(False); quiet(sculpt.views, self.at, f); self.sculpted(f); out = quiet(sculpt.carve, self.at, f, size=256); self.assertIsNotNone(sculpt.File(out).parts[0]['uv'])
        for n in json.loads((self.at / 'sculpt' / 'views.json').read_text('utf-8'))['panels']: im = np.asarray(Image.open(self.at / 'sculpt' / f'{n}.png')).copy(); on = im.max(-1) > 60; im[on] = (200, 60, 40); Image.fromarray(im).save(sculpt.file_of(self.at, f'paint-{n}'))
        quiet(sculpt.colour, self.at, out, size=256); d = sculpt.File(out).doc; self.assertIn('baseColorTexture', d['materials'][0]['pbrMetallicRoughness']); self.assertIn('normalTexture', d['materials'][0])

    def test_bones_clips_and_shares_stay_as_they_were(self):
        from forge import glb, rig, shape
        bank = rig.Rig(str(SKILL / 'assets' / 'bank' / 'starter-human.glb')); a, b = bank.at('lowerarm_l'), bank.at('hand_l'); part = shape.tube('arm', [a, b], .04, sides=12, steps=8); i = bank.find('lowerarm_l'); part.w = [[(i, 1.)] for _ in part.p] if hasattr(part, 'w') else None
        f = self.at / 'arm.glb'
        quiet(glb.write, str(f), [part], bank, [next(iter(bank.clips))])
        file = sculpt.File(f); before = [(p['names'], p['w'].sum()) for p in file.parts]; p = file.parts[0]; file.place(p, p['v'] + .001, p['n']); file.save(self.at / 'b.glb'); again = sculpt.File(self.at / 'b.glb'); self.assertEqual(before, [(p['names'], p['w'].sum()) for p in again.parts]); self.assertEqual(len(rig.Rig(str(f)).clips), len(rig.Rig(str(self.at / 'b.glb')).clips)); self.assertLess(np.abs(again.parts[0]['v'] - p['v']).max(), 1e-5)

    def test_matter_that_is_repeated_joins_at_its_borders(self):
        g = np.random.default_rng(1); S = 288; h = sculpt.soft(g.normal(size=(S, S)).astype(np.float32), 5); h /= h.std(); im = .55 + .1 * (h - np.roll(h, 2, 0)) + .03 * h; Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).save(self.at / 'clay.png'); Image.fromarray(g.integers(0, 255, (S, S, 3), np.uint8)).save(self.at / 'colour.png')
        made = quiet(sculpt.surface, self.at / 'clay.png', self.at / 'wall', self.at / 'colour.png', size=256, deep=.01); a = np.asarray(Image.open(made['height']).convert('L'), float); inside = np.abs(np.diff(a, axis=1)).mean(); self.assertLess(np.abs(a[:, 0] - a[:, -1]).mean(), 2.5 * inside + 1); self.assertGreater(np.corrcoef(a[40:, 40:].ravel(), h[40:256, 40:256].ravel())[0, 1], .5); self.assertEqual(sorted(made), ['colour', 'height', 'normal', 'worn'])

    def test_the_order_says_what_is_thick_and_flat_styles_have_none(self):
        o = {'yaw': 180., 'pitch': 0.}; t = sculpt.order({}, {'name': 'Chest', 'brief': 'an old chest', 'pieces': ['the lid'], 'matter': {'planks': 'wood'}, 'sculpt': {'relief': {'bands': 'iron, 5 mm thick'}, 'stays': 'the lid shut'}}, 'object', 'around', {'views': [o]})
        for w in ('bands: iron, 5 mm thick', 'the back', 'the lid shut', 'planks: long grain', '- the lid:'): self.assertIn(w, t)
        with self.assertRaises(SystemExit) as e: sculpt.flat({'family': 'cel'})
        self.assertIn('cel.md', str(e.exception))

    def test_from_the_terminal_to_the_order(self):
        import subprocess
        say = lambda *a: subprocess.run([sys.executable, str(SKILL / 'scripts' / 'forge.py'), *a], cwd=self.at, capture_output=True, text=True, encoding='utf-8'); self.ball()
        self.assertEqual(say('init', '--family', 'realistic').returncode, 0); plan = self.at / 'forge' / 'plan.json'; p = json.loads(plan.read_text('utf-8')); p['things'] = [{'id': 'ball', 'kind': 'object', 'name': 'Ball', 'sample': True}]; plan.write_text(json.dumps(p), encoding='utf-8'); t = self.at / 'forge' / 'things' / 'ball'; t.mkdir(parents=True); (t / 'thing.json').write_text('{"name": "Ball", "brief": "a stone ball", "matter": {"ball": "stone"}}', encoding='utf-8')
        r = say('views', 'ball', 'ball.glb'); self.assertEqual(r.returncode, 0, r.stderr); r = say('order', 'ball', 'sculpt'); self.assertEqual(r.returncode, 0, r.stderr); self.assertIn('broken faces', r.stdout); self.assertIn('take FILE ball sculpt-', r.stdout)
        name = json.loads((t / 'sculpt' / 'views.json').read_text('utf-8'))['panels']; name = next(iter(name)); r = say('take', str(t / 'sculpt' / f'{name}.png'), 'ball', f'sculpt-{name}'); self.assertEqual(r.returncode, 0, r.stderr); self.assertTrue((t / 'sculpt' / f'{name}.sculpt.png').exists())


if __name__ == '__main__': unittest.main()
