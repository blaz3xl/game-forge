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

    def painted(self, file, high):
        """What painters would give back: each view in its own light, with the bumps high(places, number of the view)."""
        net = sculpt._net(sculpt.File(file), {}); told = json.loads((self.at / 'sculpt' / 'views.json').read_text('utf-8')); e = 1e-4
        for name, r in told['panels'].items():
            im = np.asarray(Image.open(self.at / 'sculpt' / f'{name}.png'), np.float32).copy() / 255
            for k, o in enumerate(r['views']):
                who, n, _ = sculpt._see(net, o, *o['size']); A = np.stack(rays.eye(o['yaw'], o['pitch'])); y, x = np.nonzero(who >= 0); W = n[y, x] @ A; im[y + o['from'][1], x + o['from'][0]] = sculpt._even(dense.unit(W - self.slope(W * .2, W, high, k)) @ A.T)[:, None]
            Image.fromarray((im * 255).astype(np.uint8)).save(sculpt.file_of(self.at, f'sculpt-{name}'))

    @staticmethod
    def slope(p, n, high, k=0, e=1e-4): g = np.stack([(high(p + e * d, k) - high(p - e * d, k)) / (2 * e) for d in np.eye(3)], 1); return g - n * (g * n).sum(1, keepdims=True)

    def worn(self, out):
        """The relief of a finished file as an engine reads it, at the middle of each triangle: (places, smooth directions, leaning), by nothing but what stands in the file."""
        f = sculpt.File(out); p = f.parts[0]; d = f.doc; a = p['p']['attributes']; im = d['images'][d['textures'][d['materials'][p['p']['material']]['normalTexture']['index']]['source']]; b = d['bufferViews'][im['bufferView']]; pic = np.asarray(Image.open(io.BytesIO(bytes(f.bin[b['byteOffset']:b['byteOffset'] + b['byteLength']]))).convert('RGB'), np.float32) / 255
        t, mid = p['f'], lambda x: x[p['f']].mean(1); tan = f.read(a['TANGENT']).astype(float); N, T = dense.unit(mid(p['n'])), dense.unit(mid(tan[:, :3])); uv = mid(p['uv']); S = pic.shape[0]; q = sculpt.over._read(pic, uv[:, 0] * S - .5, uv[:, 1] * S - .5) * 2 - 1
        self.assertTrue((tan[t][..., 3] == tan[t][:, :1, 3]).all()); self.assertLess(np.abs(np.linalg.norm(tan[:, :3], axis=1) - 1).max(), 1e-3); m = T * q[:, :1] + np.cross(N, T) * tan[t[:, 0], 3:] * q[:, 1:2] + N * q[:, 2:]; return mid(p['v']), N, N - m / np.maximum((m * N).sum(1, keepdims=True), .05), p

    def test_a_coat_that_two_painters_put_half_a_tuft_apart_is_not_lost(self):
        coat = lambda p, k: .0005 * np.sin(p[:, 1] * 330 + np.pi * k); f = self.ball(); quiet(sculpt.views, self.at, f, told={'panels': {'coat': {'views': [-20, 20]}}}); self.painted(f, coat)
        said = []; out = quiet(sculpt.carve, self.at, f, size=512, deep=.01, net=False, say=lambda *a, **k: said.append(a[0])); got = quiet(sculpt.read, self.at, sculpt.File(f), .01); c = sculpt.Cloth(sculpt.File(f).parts, 512); sculpt._part(got, .014)
        both = (c.n @ rays.eye(-20)[2] > .75) & (c.n @ rays.eye(20)[2] > .75); much = lambda g: np.sqrt((g[both] ** 2).sum(1).mean()); known = much(self.slope(c.p, c.n, coat))
        self.assertLess(much(sculpt._gather(c, got, 'lean', 5)[0]), .5 * known); self.assertGreater(much(sculpt._lean(c, got)[0]), .75 * known)
        p, n, g, _ = self.worn(out); both = (n @ rays.eye(-20)[2] > .75) & (n @ rays.eye(20)[2] > .75); self.assertGreater(much(g), .6 * known)
        line = [x for x in said if 'for 100 of the sculpt' in x]; self.assertEqual(len(line), 1); self.assertGreater(int(line[0].rsplit(' ', 1)[1]), 70)

    def test_left_and_right_on_one_place_of_the_picture_stay_there(self):
        v, f = self._ball(.2); left = dense.Piece('left', v, f[v[f].mean(1)[:, 0] > 0]); quiet(dense.unfold, [left], 256); both = dense.Piece('ball', np.r_[left.v, left.v * [-1, 1, 1]], np.r_[left.f[:, :3], left.f[:, :3][:, ::-1] + len(left.v)]); both.uv = np.r_[left.uv, left.uv[:, ::-1]]; f = quiet(dense.save, str(self.at / 'ball.glb'), [both]); before = sculpt.File(f).parts[0]
        high = lambda p, k: self.high(p * [-1, 1, 1] if k else p); quiet(sculpt.views, self.at, f, told={'panels': {'side': {'views': [90], 'mirror': True}}}); self.painted(f, high); said = []; out = quiet(sculpt.carve, self.at, f, size=512, deep=.01, say=lambda *a, **k: said.append(a[0]))
        self.assertEqual(sum('left and right' in x for x in said), 1); p, n, g, part = self.worn(out); self.assertEqual(len(part['f']), len(before['f'])); self.assertLess(np.abs(part['uv'][part['f']] - before['uv'][before['f']]).max(), 1e-4)
        for side in (1, -1): on = n[:, 0] * side > .6; want = self.slope(p[on] * [side, 1, 1], n[on] * [side, 1, 1], high) * [side, 1, 1]; self.assertGreater((g[on] * want).sum() / np.sqrt((g[on] ** 2).sum() * (want ** 2).sum()), .7)

    def test_a_stretched_place_in_the_picture_keeps_its_relief_both_ways(self):
        # one way has 1.6 times the dots of the other; a reader that is not told the ways of the picture would flatten the relief by as much
        high = lambda p, k: .0008 * (np.sin(p[:, 0] * 160) + np.sin(p[:, 1] * 160)); f = self.ball(); file = sculpt.File(f); p = file.parts[0]; file.split(p, np.c_[p['v'][:, 0] / .4 + .5, .5 - p['v'][:, 1] / 1.3][p['f']] * [1, 1] * [.5, 1] + np.where(p['v'][p['f']].mean(1)[:, 2] > 0, 0, .5)[:, None, None] * [1, 0]); file.save(f)
        quiet(sculpt.views, self.at, f, told={'panels': {'ends': {'views': [0, 180]}}}); self.painted(f, high); out = quiet(sculpt.carve, self.at, f, size=512, deep=.01, net=False); p, n, g, part = self.worn(out); on = n[:, 2] > .8
        way = np.load(self.at / 'sculpt' / 'bake' / 'way.npy')[::-1]; uv = part['uv'][part['f']].mean(1) * 512 - .5; m = sculpt.over._read(way.copy(), uv[:, 0], uv[:, 1]); meant = n - m / (m * n).sum(1, keepdims=True); like = lambda a: [(a[on, k] * meant[on, k]).sum() / (meant[on, k] ** 2).sum() for k in (0, 1)]
        for k in like(g): self.assertAlmostEqual(k, 1, delta=.12)
        self.assertGreater((g[on] * self.slope(p[on], n[on], high)).sum() / (self.slope(p[on], n[on], high) ** 2).sum(), .5)

    def test_a_painter_with_other_tones_gives_the_same_relief(self):
        # the light is read out of the broad tones of the same picture, so a screen's curve that bends both the broad and the fine ones is no loss
        f = self.ball(); quiet(sculpt.views, self.at, f, told={'panels': {'front': {'views': [0]}}}); high = lambda p, k: self.high(p); self.painted(f, high); way = sculpt.file_of(self.at, 'sculpt-front'); c = sculpt.Cloth(sculpt.File(f).parts, 256); much = []
        for curve in (1, 1 / 1.8, 1.8):
            im = np.asarray(Image.open(way), np.float32) / 255; Image.fromarray((im ** curve * 255).astype(np.uint8)).save(way); g, seen = sculpt._gather(c, quiet(sculpt.read, self.at, sculpt.File(f), .01), 'lean', 5); self.painted(f, high); on = seen > .9; want = self.slope(c.p, c.n, high)[on]; much.append((g[on] * want).sum() / (want ** 2).sum())
        for k in much[1:]: self.assertAlmostEqual(k / much[0], 1, delta=.25, msg=str(much))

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
