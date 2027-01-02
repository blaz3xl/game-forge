"""One window for everything shown, what it writes down, the pieces joined, and the proposals about the plugin."""
import few  # noqa: F401, before numpy
import http.client
import importlib.util
import json
import os
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

from test_forge import ONE, SKILL, Folder, run

from forge import glb, join, pages, plan, propose, window

PNG = b'\x89PNG\r\n\x1a\n'


def pressing(said, seen=None, **head):
    """An opener that reads the page as a browser would and presses one of its answers."""
    def opener(url):
        u = urlsplit(url)
        def go():
            c = http.client.HTTPConnection('127.0.0.1', u.port, timeout=10)
            c.request('GET', u.path); body = c.getresponse().read().decode()
            if seen is not None: seen.append(body)
            c.request('POST', u.path + 'answer', json.dumps(said), {'content-type': 'application/json', **head}); c.getresponse().read(); c.close()
        threading.Thread(target=go).start()
    return opener


class Moving(Folder):
    """A thing with its sheets and a file that moves."""
    def setUp(self):
        super().setUp(); self.f = self.forge([ONE]); self.sheet(self.f, 'keeper', 'turnaround'); self.sheet(self.f, 'keeper', 'head')

    def show(self, what, said, **k):
        seen = []; lines = window.show(self.f, 'keeper', what, opener=pressing(said, seen), **k); return '\n'.join(lines), seen[0]

    def model(self, name='keeper'):
        from forge.shape import tube
        from forge.rig import Rig
        from forge import body
        r = Rig(SKILL / 'assets' / 'bank' / 'starter-human.glb'); out = self.f.at / 'things' / 'keeper' / 'out'
        glb.write(out / f'{name}.glb', [body.leg(r, 'l'), body.leg(r, 'r'), tube('hat', [(0, 1.7, 0), (0, 1.9, 0)], .1)], r, clips=['Idle', 'Walk'])
        return out / f'{name}.glb'



class Window(Moving):
    def test_accepting_the_sheets_is_written_and_closes_their_steps(self):
        said, page = self.show('sheets', {'answer': 'yes'}); self.assertIn('ANSWER yes', said); self.assertIn('show clay keeper', said)
        self.assertIn('Talk in the chat', page); self.assertIn('Again', page); self.assertNotIn('general idea', said)
        done = self.f.last_steps(); self.assertEqual({done[('keeper', s)]['who'] for s in ('turnaround', 'head')}, {'user'}); self.assertNotIn(('keeper', 'clay'), done)

    def test_again_writes_the_words_and_waits_for_their_rule(self):
        said, _ = self.show('sheets', {'answer': 'again', 'words': 'shorter hair'}); self.assertIn('shorter hair', said); self.assertIn('NEXT [learn]', said)
        self.assertIn('sheets: shorter hair', self.f.memory.__class__(self.f.at).rows['open'][0][1])

    def test_chat_writes_nothing(self):
        said, _ = self.show('sheets', {'answer': 'chat'}); self.assertIn('not a yes', said); self.assertEqual(self.f.log(), [])

    def test_a_closed_window_writes_nothing(self):
        def opener(url): return None
        lines = window.show(self.f, 'keeper', 'sheets', hours=0, opener=opener); self.assertIn('CLOSED', lines[-1]); self.assertEqual(self.f.log(), [])

    def test_with_no_desktop_the_same_three_are_asked_in_the_chat(self):
        with mock.patch.dict(os.environ, {'GAME_FORGE_WINDOW': 'none'}): said = '\n'.join(window.show(self.f, 'keeper', 'sheets'))
        for x in ('NO WINDOW', 'Accept', 'Again', 'Talk in the chat', 'answer sheets keeper yes', 'turnaround.png'): self.assertIn(x, said)
        self.assertEqual(self.f.log(), [])
        run('answer', 'sheets', 'keeper', 'yes', cwd=self.at); self.assertEqual(self.f.showings()[0]['by'], 'chat'); self.assertIn('NEXT [model]', run('status', cwd=self.at).stdout)

    @unittest.skipUnless(importlib.util.find_spec('PIL'), 'no Pillow')
    def test_a_grey_model_turns_with_its_clips_and_through_holds_nothing_up(self):
        self.model('clay')
        said, page = self.show('clay', {'answer': 'yes'}); self.assertIn('note (it holds nothing up)', said); self.assertIn('"grey": true', page); self.assertIn('"Walk"', page); self.assertIn('look/trial.js', page)
        done = self.f.last_steps(); self.assertEqual(done[('keeper', 'clay')]['verdict'], 'pass'); self.assertNotIn(('keeper', 'paint'), done)
        self.assertIn('the yes was to the grey, not to the colours', said); self.assertIn('its flat colours and its line', said, 'nothing is painted over an anime person')
        self.f.style['family'] = 'realistic'; self.assertIn('the yes was to the grey, not to the paint', self.f.next()[1])

    def test_the_viewer_and_its_files_are_served_and_nothing_else(self):
        self.model(); got = {}
        def opener(url):
            u = urlsplit(url)
            for p in ('f0', 'look/trial.js', 'vendor/three/build/three.module.js', 'f9', 'vendor/../SKILL.md', 'look/page.css'):
                c = http.client.HTTPConnection('127.0.0.1', u.port, timeout=10); c.request('GET', u.path + p); got[p] = c.getresponse().status; c.close()
        window.show(self.f, 'keeper', 'done', hours=0, opener=opener)
        self.assertEqual(list(got.values()), [200, 200, 200, 404, 404, 404])

    def test_several_to_choose_from(self):
        for n in 'ab': (self.at / f'{n}.png').write_bytes(PNG)
        said, page = self.show('sheets', {'answer': 'yes', 'chosen': 'Long'}, asked=[f'{self.at / "a.png"}=Short', f'{self.at / "b.png"}=Long'], choose=True)
        self.assertIn('data-pick="Long"', page); self.assertIn('ANSWER yes: Long', said)

    def test_both_languages_and_names_cannot_become_code(self):
        self.f.plan['things'][0]['name'] = '<script>x</script>'; self.f.style['language'] = 'es'
        _, page = self.show('sheets', {'answer': 'chat'}); self.assertIn('Hablarlo en el chat', page); self.assertIn('¿Qué', pages.words(self.f)['what']); self.assertNotIn('<script>x', page)

    def test_an_empty_again_or_a_foreign_origin_is_not_taken(self):
        seen = []; lines = window.show(self.f, 'keeper', 'sheets', hours=0, opener=pressing({'answer': 'again', 'words': ' '}, seen)); self.assertEqual(self.f.log(), [])
        lines = window.show(self.f, 'keeper', 'sheets', hours=.0005, opener=pressing({'answer': 'yes'}, origin='https://evil.example')); self.assertIn('CLOSED', lines[-1])

    def test_the_box_of_the_window_turns_automatic_on_and_off(self):
        said, page = self.show('sheets', {'answer': 'yes', 'auto': True}); self.assertIn('id="auto"', page); self.assertNotIn('id="auto" checked', page); self.assertIn('value="steps" checked', page); self.assertIn('AUTOMATIC is ON', said); self.assertTrue(self.f.auto)
        run('auto', 'off', cwd=self.at); self.assertFalse(self.f.auto); self.assertIn('AUTOMATIC is off', run('status', cwd=self.at).stdout)
        self.show('sheets', {'answer': 'yes'}); self.assertFalse(self.f.auto)                     # a page that says nothing of it changes nothing
        pairs = json.loads((SKILL / 'assets' / 'pages' / 'words.json').read_text(encoding='utf-8'), object_pairs_hook=lambda p: (self.assertEqual(len({k for k, _ in p}), len(p), 'a word said twice'), dict(p))[1]); self.assertEqual(set(pairs['en']), set(pairs['es']))
        for lang in ('en', 'es'):
            self.f.style['language'] = lang; page = self.show('sheets', {'answer': 'chat'})[1]
            for x in ('how_on', 'how_steps', 'how_steps_say', 'how_auto', 'how_auto_say'): self.assertIn(pages.words(self.f)[x], page)
            for x in ('/game-forge:steps', '/game-forge:auto'): self.assertIn(f'<code>{x}</code>', page); self.assertTrue((SKILL.parents[1] / 'commands' / f'{x[12:]}.md').is_file())

    def pressed(self, *autos, then=None):
        """Presses automatic or each step as somebody would, and closes the window with or without an answer."""
        kept = []
        def opener(url):
            u = urlsplit(url)
            def go():
                c = http.client.HTTPConnection('127.0.0.1', u.port, timeout=10); live = http.client.HTTPConnection('127.0.0.1', u.port, timeout=10); live.request('GET', u.path + 'alive'); live.getresponse()
                for x in autos: c.request('POST', u.path + 'how', json.dumps({'auto': x}), {'content-type': 'application/json'}); r = c.getresponse(); r.read(); kept.append((r.status, self.f.auto))
                if then: c.request('POST', u.path + 'answer', json.dumps(then), {'content-type': 'application/json'}); c.getresponse().read()
                c.close(); live.close()
            threading.Thread(target=go).start()
        return kept, '\n'.join(window.show(self.f, 'keeper', 'sheets', hours=0 if not then and not autos else .0012, opener=opener))

    def test_what_is_pressed_is_kept_at_once_and_closing_after_automatic_means_go_on_alone(self):
        kept, said = self.pressed(True, 'yes', False); self.assertEqual(kept, [(200, True), (400, True), (200, False)]); self.assertIn('CLOSED: the window', said); self.assertNotIn('AUTOMATIC', said); self.assertEqual(self.f.log(), [])
        kept, said = self.pressed(True); self.assertEqual(kept, [(200, True)]); self.assertIn('AUTOMATIC is ON', said); self.assertIn('go on alone', said); self.assertIn('NEXT', said)
        self.assertEqual({e['who'] for e in self.f.log()}, {'me'})                                # nobody said yes: it passed by whoever makes it

    def test_automatic_asks_nothing_until_everything_is_made_and_never_writes_a_yes_of_the_user(self):
        self.assertIn('AUTOMATIC is ON', run('auto', cwd=self.at).stdout); self.model(); shut = lambda url: self.fail('a window was opened')
        for what in ('sheets', 'clay'): said = '\n'.join(window.show(self.f, 'keeper', what, opener=shut)); self.assertIn('not by the user', said)
        self.assertIn('NEXT [paint]', said); self.assertEqual({e['who'] for e in self.f.log()}, {'me'}); self.assertEqual(self.f.memory.rows['approved'] if 'approved' in self.f.memory.rows else [], [])
        said, page = self.show('done', {'answer': 'yes', 'auto': True}); self.assertIn('ANSWER yes, to all of it', said); self.assertIn('id="auto" checked', page); self.assertIn('NEXT [finished]', said)
        self.assertEqual(self.f.unseen(), {}); self.assertEqual(self.f.showings()[-1]['who'], 'user')

    def test_at_the_end_one_window_has_all_of_it_and_again_says_of_which(self):
        two = {**ONE, 'id': 'baker', 'name': 'Baker'}; self.f = self.forge([{**ONE, 'name': 'Keeper'}, two]); plan.set_auto(self.f.at, True); shut = lambda url: self.fail('a window was opened')
        for i in ('keeper', 'baker'): self.sheet(self.f, i, 'turnaround')
        pic = self.at / 'pic.png'; pic.write_bytes(PNG); model = self.model()
        said = '\n'.join(window.show(self.f, 'keeper', 'done', [str(model)], opener=shut)); self.assertIn('NEXT [sheets] baker', said)
        seen = []; said = '\n'.join(window.show(self.f, 'baker', 'done', [str(model)], opener=pressing({'answer': 'again', 'words': 'a taller hat', 'chosen': 'Baker'}, seen)))
        self.assertIn('Keeper', seen[0]); self.assertIn('Baker', seen[0]); self.assertIn('ANSWER again, baker: a taller hat', said); self.assertEqual(list(self.f.unseen()), ['keeper'])
        self.assertIn('NEXT [learn]', run('status', cwd=self.at).stdout)

    def test_several_to_choose_from_are_chosen_by_whoever_makes_them(self):
        plan.set_auto(self.f.at, True); pics = []
        for n in 'ab': (self.at / f'{n}.png').write_bytes(PNG); pics.append(f'{self.at / n}.png')
        self.assertIn('Choose the best', window.show(self.f, 'keeper', 'sheets', pics, choose=True, opener=lambda url: self.fail('a window was opened'))[0]); self.assertEqual(self.f.log(), [])

    def test_the_two_pages_are_still_there_for_a_whole_game(self):
        self.show('sheets', {'answer': 'yes'}); self.assertNotEqual(self.f.next(whole=True)[0], 'model'); self.assertEqual(self.f.next()[0], 'model')


class Joined(Moving):
    @unittest.skipUnless(importlib.util.find_spec('PIL'), 'no Pillow')
    def test_pieces_of_one_material_become_one_draw_and_what_is_asked_stays(self):
        from forge import look
        from forge.glb import Glb
        f = self.model()
        out, before, after = join.join(f, keep=['hat']); a, b = Glb(f).doc, Glb(out).doc
        self.assertEqual((before, after), (3, 2)); self.assertIn('hat', [n.get('name') for n in b['nodes']])
        self.assertEqual([x['name'] for x in b['animations']], ['Idle', 'Walk'])
        name = lambda d: [d['nodes'][j]['name'] for j in d['skins'][0]['joints']]; self.assertEqual(name(a), name(b))
        faces = lambda p: sum(len(s.t) for s in look.load(p)); self.assertEqual(faces(f), faces(out))
        pts = lambda p: sorted(tuple(round(x, 4) for x in q) for s in look.load(p) for q in s.p); self.assertEqual(pts(f), pts(out))
        self.assertIn('draws 3 -> 1', run('join', str(f), '--out', 'j.glb', cwd=self.at).stdout)


class Looks(Folder):
    """Fixed: the skin that clothes hide goes. To be dressed: nothing does."""
    def leg(self):
        from forge import body
        from forge.rig import Rig
        from forge.shape import tube
        r = Rig(SKILL / 'assets' / 'bank' / 'starter-human.glb'); hip, knee = body.joint(r, 'thigh'), body.joint(r, 'shin')
        mid = lambda k: tuple(a + (b - a) * k for a, b in zip(hip, knee))
        skin = tube('leg_l', [mid(0), mid(.5), mid(1)], .06, sides=12, steps=12); cloth = tube('trouser_l', [mid(-.1), mid(.35), mid(.75)], .08, sides=16, steps=8)
        out = self.at / 'k.glb'; glb.write(out, [skin, cloth], r, clips=['Idle']); return out, mid

    @unittest.skipUnless(importlib.util.find_spec('PIL'), 'no Pillow')
    def test_fixed_takes_out_what_is_hidden_and_keeps_a_margin(self):
        from forge import look
        f, mid = self.leg(); out, before, after = join.join(f, fixed=True); had = {s.name: s for s in look.load(f)}
        self.assertLess(join.triangles(out), join.triangles(f)); self.assertEqual((before, after), (2, 1))
        left = join.hidden(f)['leg_l']; skin = had['leg_l']; hem = mid(.75)[1]
        self.assertGreater(len(left), 20); self.assertLess(len(left), len(skin.t))
        for k in left: self.assertGreater(min(skin.p[i][1] for i in skin.t[k]), hem + .01)                 # nothing near the hem, where it would be seen
        self.assertEqual(join.triangles(out), join.triangles(f) - len(left))
        self.assertIn('triangles', run('join', 'k.glb', '--fixed', cwd=self.at).stdout)

    def test_to_be_dressed_keeps_the_body_whole_and_the_garment_apart(self):
        from forge.glb import Glb
        f, _ = self.leg(); out, before, after = join.join(f, keep=['trouser*'])
        self.assertEqual(join.triangles(out), join.triangles(f)); self.assertIn('trouser_l', [n.get('name') for n in Glb(out).doc['nodes']]); self.assertEqual(after, 2)


class Proposals(Folder):
    def setUp(self):
        super().setUp(); self.f = self.forge([{**ONE, 'name': 'Orla'}], style={'game': 'Petal Road', 'language': 'en'})
        env = mock.patch.dict(os.environ, {'GAME_FORGE_CONFIG': str(self.at / 'config')}); env.start(); self.addCleanup(env.stop)

    def test_only_words_leave(self):
        p = propose.add(self.f.at, 'In Petal Road, Orla broke: see /home/ann/game/src/main.js and C:\\Users\\ann\\x.png, ann@mail.com, https://petal.example/x, `secret()`, hero.glb', 'quick.md says otherwise', 'show the window')
        t = p.read_text('utf-8')
        for x in ('Petal', 'Orla', '/home', 'main.js', 'C:\\', 'ann@', 'https', 'secret', 'hero.glb'): self.assertNotIn(x, t)
        self.assertIn('quick.md', t); self.assertIn('show the window', t)

    def test_offered_once_whole_and_opened_only_as_an_address(self):
        propose.add(self.f.at, 'the window closed too soon'); first = '\n'.join(propose.offer(self.f.at))
        self.assertIn('too soon', first); self.assertIn('PUBLIC', first); self.assertEqual(propose.offer(self.f.at), [])
        u = urlsplit(propose.address(self.f.at, 1)); q = parse_qs(u.query); self.assertEqual(u.netloc, 'github.com'); self.assertIn('too soon', q['body'][0]); self.assertIn('too soon', q['title'][0])

    def test_never_is_remembered(self):
        run('propose', '--never', cwd=self.at); r = run('propose', 'anything wrong here', cwd=self.at); self.assertIn('never', r.stdout); self.assertFalse((self.f.at / 'proposals').exists())

    def test_ignore_only_when_asked(self):
        self.assertFalse((self.at / '.gitignore').exists()); run('ignore', cwd=self.at); run('ignore', cwd=self.at); self.assertEqual((self.at / '.gitignore').read_text(), 'forge/\n')


if __name__ == '__main__': unittest.main()
