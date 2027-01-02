#!/usr/bin/env python3
"""
The forge from the terminal. Everything works with plain Python 3; Pillow is needed for pictures, and numpy for dense models, their relief and their paint (pip install pillow numpy).

  scan [folder] [--lang es] [--json]    what the project already says of its look, and the few questions that are left
  init [folder] [--family F] [--lang L] [--game NAME]   a new forge/ with the style drafted from what was found, and an empty plan
  status                                where each thing is, what the user said, and the one thing to do now
  cost                                  how much work the plan is, before it is begun
  gate ID STEP pass|redo|skip [--user] [NOTE]   write down a verdict (--user: it is the user's own)
  learn WHERE "RULE" [--number N]       the rule that comes out of what was sent back, by the user or by you (WHERE: all, a kind, a sheet, an id, or ID.SHEET; several with commas)
  memory [WHERE...]                     the rules that hold there
  brief ID STEP                         everything a helper agent has to know for one step of one thing

  painters                              who can paint here, in order, and what the terms of the services say
  painter WAY [--service chatgpt|gemini] [--mode debug|together] [--browser NAME] [--tool NAME] [--words "..."] [--normal-chats "..."] [--then]   write down what was agreed (codex tool browser hand); --then: after the ones there, to relieve them when they have no quota
  browser [--ask --service chatgpt|gemini] [--after WHO | --then WHO] [--lang L]   whether the user's browser is ready to paint, and how to get it ready; --ask: the question to put to them first (--after codex: «Codex paints; may this go on?»)
  tray [--hours 4] [--stop]             joins the browser once (one Allow) and paints what paint leaves for it, for hours
  tray --first ID[.SHEET]...            what is most needed is painted before the rest, in this order; also while it is open
  bone-ways                             where the bones can come from, for this plan and this computer

  example person|person-90s|corner ID   a complete anime person, or the pieces of a corner of the open air, in code that works: put in forge/things/ID/build.py, to be changed at its top
  build ID [--faces 9000]               runs forge/things/ID/build.py with the skill at hand; --faces: the same person for afar
  show idea|trial [--open] [--hours N] [--check]   show one of the two pages and wait for the answer
  show sheets|clay|done ID [FILE[=LABEL]...] [--choose] [--say ".."]   one window: its pictures, the grey model moving, or the finished one; Accept, Again or Talk in the chat
  answer idea|trial yes|again ["WORDS"] the same answer, given in the chat
  answer sheets|clay|done ID yes|again ["WORDS"]   the same of one thing
  auto [on|off]                         automatic: nothing is asked at each step, everything is shown once at the end; off: asked again. Without more, on
  show all                              that one window of the end, with all that was finished without asking
  orders [ID...]                        every order still to be painted, on a page to copy from
  take [FILE ID SHEET]                  put a picture in its place; without more, all that is in forge/inbox

  order ID SHEET                        the painter's order for a sheet (turnaround faces head attitudes legs locks pieces object creature crowd place kit hud hudkit icons effect, or an "extra" or "over" one of its thing.json)
  paint ID SHEET [--ref FILE]...        have it painted into things/ID/sheets/SHEET.png, by Codex or by the browser in the mode debug; the one before is kept
  clay ID FILE.glb [REGION...] [--colour]   the finished net drawn without light, a picture for each region in "over" of its thing.json; paint ID REGION then paints over it, and over.lay() lays it back
  beside ID FILE.glb [SHEET [VIEW[@CLIP:S|@ATTITUDE]...]] [--hand r]   the clay under each of its sheets, same views, same attitudes: one look at the end of the clay
  views ID FILE.glb [PANEL...]          the grey model in even light, by the panels that its kind needs: what the painter sculpts over
  paint ID sculpt | paint               all its panels at once, given back as a master's clay (sculpt), or that clay in colour (paint); order ID sculpt: the texts alone
  carve ID [FILE.glb] [--out FILE.glb] [--size N] [--deep MM] [--paint]   the height read out of the sculpts and laid on the model; --paint: the colours on the carved one
  carve --surface SCULPT.png [COLOUR.png] --out NAME [--tall M] [--deep MM] [--size N]   the same for matter that is repeated, with borders that join
  paint --all [ID...] [--many 6]        the next batch of what is still to be painted, one after another
  read ID                               the numbers that the top of a person's build.py asks for, taken off its turnaround and head sheets, and both ruled, to read the rest by eye
  sheet FILE [--want N]                 measure a sheet: figures, heights, ground

  bones BANK.glb [--all]                bones and clips of a motion file
  look FILE.glb [--clay] [--views front,side,back,three] [--px N] [--pitch DEG] [--head] [--out PNG] [--relief | --cel]   relief: with its pictures of relief and shine, and a shadow; cel: in two tones with its dark line, as a drawn game lights it
  lights FILE.glb [--head] [--clip CLIP --at S] [--views front,back] [--out PNG]   the same thing at noon, against the sun, in the shade and by a fire
  instead OLD.glb NEW.glb [--game FOLDER]   can the new one take the place of the old in the game: height, feet, names of bones and clips, weight (with the folder: what its code asks for)
  propose ["what went wrong" --was .. --should ..] | --send N | --never   a correction of the PLUGIN, offered to its maker: words only, sent only by their own hand
  ignore [--sheets]                      only if they want: forge/ (or just its sheets and builds) in .gitignore
  join FILE.glb [--out F] [--keep "mouth*,hat"] [--fixed]   for the game: pieces of one material that do not move apart become one draw (FILE.joined.glb); --fixed: a look that never changes, skin under the clothes taken out
  versus BEFORE.glb AFTER.glb [--out PNG] [--head] [--clay] [--sheet FILE]
  bend FILE.glb CLIP [--feet .5] [--stand .7] [--shoulders 6] [--arms 8] [--rest l] [--weight l] ...   the clip as this body would do it, before and after, and the line for build.py
  gesture MINE.glb CLIP --for light|call|threaten|point|show|give [--hand l] [--at S] [--weapon FILE.glb --hold hold.json]   is it high enough, away from the body, and read as a shadow
  joints MINE.glb BANK.glb [CLIP...] [--meant BONE,BONE]   do its bones stand where the bank's do; with clips: does it move as the original, do the joints hold (meant: different on purpose)
  measure MINE.glb [--thing thing.json] [--height 1.78] [--meant hand,foot]   the lengths of the body against a real one, and the pieces against the centimetres written in "sizes"
  tones SHEET.png NAME:MATTER=X,Y,W,H ... [--light FILE|no]
                                          the three tones of each matter in the sheet: itself, its hollows, its edges (dots, or shares of the picture up to 1), and the ones to PAINT so that
                                          in the light of the game they are seen like that ("light" of forge/style.json; what it is made of: forge/daylight.py). Painted as read, all comes out darker
  facets FILE.glb [--px 420] [--tall 1.78] [--thing thing.json]   does it look polygonal: straight pieces in its outline at the size it is played (px: dots that `tall` metres take), and what the light finds on each "matter"
  facets FAR.glb --near NEAR.glb        does a model thinned for afar still wear its own paint, and how large is the worst face that does not
  through MINE.glb [CLIP...] [--held FILE.glb:hold.json]... [--meant "WHAT:IN:why"]... [--out PNG]   does it go through itself, and how much flesh its joints lose; in clay already
  film MINE.glb BANK.glb CLIP [--out NAME] [--frames N] [--weapon FILE.glb --hold hold.json]   a bank beside itself is drawn as sticks
  aim MINE.glb hold.json CLIP [--face=-x] [--ground WEAPON.glb] [--write]   how the weapon must lie in the hand; the second of the strike
  carry MINE.glb hold.json CLIP...      does the weapon follow the hands, when may it change place
  strip FOLDER [--out NAME] [--slow 2]  the pictures taken by stage.mjs --film, on one sheet and in motion

  sprites FILE.glb [--clips Idle@8,Jog,Jump_Land@12/0-0.6] [--views side|4|8|NAMES] [--turn DEG] [--pitch 0|30] [--cell 256 | --ppm N] [--frames N | --fps 12] [--line PX] [--clay] [--pixel N,COLOURS] [--only NAMES] [--mirror|--real] [--out DIR]
                                        the finished model drawn as 2D frames: one sheet with a hole per clip, and one .json with cells, feet point, fps and ground speed (Phaser, PixiJS); --clay: in grey, to be shown before the paint; a file with no bones: one picture per view
  draw DIR [--thing ID] [--keys CLIP=0,2,4]... [--real] [--like PICTURE] [--sheet FILE] [--again CLIP:FRAME... [--say "..."]]
                                        the frames of sprites DRAWN by the painter over their poses (drawn styles): few drawings, ten to a sheet, cut and laid on the real frames; same names, same json; the photographed ones are kept in DIR/plain
  layers DIR [--from PICTURE] [--paint [NAME...]]   the painted background of a 2D game in layers of different speeds, each ordered from the accepted picture on magenta or green and cut

  skills [FILE.json]                    are the skills different from one another
  place level.json [--blocks OUT.glb]   can the map be played; its grey blocks

  tell sounds.json                      the scene second by second, for a sound maker or a library search
  make sounds.json FOLDER               the sounds whose cues have layers, made here
  cut TAKE.wav sounds.json FOLDER       cut a long take at its silences
  hear FILE.wav...                      length, loudness, pitch, faults
  gallery [FOLDER] [--title T]          one page with everything made so far; with a folder, one thing and its steps
"""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
HERE = Path(__file__).resolve().parent.parent


def current(files):
    """A build that stopped leaves the model of before with its old name, and whoever goes on judges that one as the new: no command takes it."""
    for f in files:
        f = Path(f.partition('=')[0])
        if f.suffix.lower() != '.glb' or not f.is_file(): continue
        for up in f.resolve().parents[:3]:
            if (m := up / '.stopped').exists() and f.stat().st_mtime < m.stat().st_mtime: raise SystemExit(f'{f} is of before: the last build of {up.name} stopped half way. Mend that first (forge.py build {up.name})')


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help', 'help'): return print(__doc__.strip())
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd != 'build': current(args)
    p = argparse.ArgumentParser(prog=f'forge.py {cmd}')
    add = p.add_argument
    fine = True

    def done(): return p.parse_args(args)

    def show(lines): print('\n'.join(lines))
    if cmd == 'auto':
        from forge import plan
        add('how', nargs='?', default='on', choices=('on', 'off')); add('--forge', default='forge'); a = done()
        return print(plan.set_auto(a.forge, a.how == 'on'))
    if cmd in ('scan', 'init'):
        from forge import start
        add('folder', nargs='?', default='.' if cmd == 'scan' else 'forge'); add('--lang', default='en'); add('--json', action='store_true'); add('--family', default=''); add('--game', default=''); a = done()
        if cmd == 'scan':
            found = start.scan(a.folder)
            return print(json.dumps({**found, 'questions': start.questions(found, a.lang)}, ensure_ascii=False, indent=1)) if a.json else show(start.tell(found, a.lang))
        to = Path(a.folder); (to / 'things').mkdir(parents=True, exist_ok=True); (to / 'pages').mkdir(exist_ok=True)
        if (to / 'style.json').exists(): print(f'{to / "style.json"} was there already: left as it is')
        else:
            style = start.draft(start.scan(to.resolve().parent), a.family, a.lang, a.game)
            (to / 'style.json').write_text(json.dumps(style, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            print(f'{to / "style.json"}: a draft. Only assumed, so ask or decide, then empty the list "assumed": ' + ', '.join(style['assumed']))
        if (to / 'plan.json').exists(): print(f'{to / "plan.json"} was there already: left as it is')
        else: shutil.copyfile(HERE / 'assets' / 'plan.json', to / 'plan.json'); print(f'{to / "plan.json"}: write in it everything that will be made')
        if not (to / '.gitignore').exists(): (to / '.gitignore').write_text('inbox/\norders/\nbrowser-notes.jsonl\nbrowser-pause.json\nchatgpt-chat.json\ntray/\nproposals/\n.stopped\n__pycache__/\n', encoding='utf-8')
        if (to.resolve().parent / '.git').exists(): print('its sheets weigh megabytes: only if they want them out of git, forge.py ignore (all of forge/) or forge.py ignore --sheets')
        return
    if cmd in ('status', 'cost', 'gate', 'learn', 'memory', 'brief', 'painters', 'painter', 'browser', 'bone-ways', 'show', 'answer', 'orders', 'take', 'order', 'paint', 'tray', 'views', 'carve', 'clay', 'beside', 'read', 'skills'):
        from forge import plan
        add('--forge', default='forge')
        if cmd == 'status': show(plan.Forge(done().forge).status())
        elif cmd == 'cost':
            c = plan.cost(plan.Forge(done().forge))
            print(f"{c['pieces']} pieces: " + ', '.join(f'{n} {k}' for k, n in c['by_kind'].items()))
            print(f"{c['pictures']} sheets, {c['pictures_left']} still to paint, and about {c['reserve']} more for those ordered twice\n{c['models_left']} models left, {c['batches']} batches of {c['batch']}\nhelper agents allowed: {c['helpers'] or 'none'}")
            print('What the painter\'s quota or a service charges for that is not known from here: say so.')
            show([f'  {i}: {s}' for i, s in c['todo']])
        elif cmd == 'gate':
            add('id'); add('step'); add('verdict', choices=('pass', 'redo', 'skip')); add('note', nargs='*'); add('--user', action='store_true'); a = done()
            plan.Forge(a.forge).gate(a.id, a.step, a.verdict, 'user' if a.user else 'me', ' '.join(a.note))
        elif cmd == 'read':
            from forge import read
            a = add('id') and done(); show(read.person(plan.Forge(a.forge).at / 'things' / a.id))
        elif cmd == 'beside':
            from forge import attitude
            add('id'); add('file'); add('sheet', nargs='?'); add('views', nargs='*'); add('--hand', default='r', choices=('l', 'r')); a = done(); f = plan.Forge(a.forge); here = f.at / 'things' / a.id
            of = lambda n: next((p for x in ('.png', '.jpg', '.webp') if (p := here / 'sheets' / f'{n}{x}').exists()), None)
            for n in [a.sheet] if a.sheet else [n for n in attitude.BODY if of(n)] or ['turnaround']:
                out = here / 'beside' / f'{n}.png'; said = attitude.beside(a.file, of(n), n, out, a.views, a.hand); show([f'{out}   ' + ' | '.join(said) + ('' if of(n) else '   (no such sheet: only the clay)')])
            print('LOOK at them once: mend what is worst, and go on')
        elif cmd == 'learn':
            add('where'); add('rule'); add('--number', type=int); a = done()
            f = plan.Forge(a.forge); n = f.memory.learn(a.where, a.rule, a.number)
            print(f'{f.memory.at}: written for {a.where}' + (f'; it answers {n} that was sent back' if n else ''))
        elif cmd == 'memory':
            add('where', nargs='*'); a = done(); f = plan.Forge(a.forge)
            show(f.memory.rules(*a.where) if a.where else [f'[{w}] {x}' for w, x in f.memory.rows['rules']] or ['nothing yet'])
        elif cmd == 'brief':
            add('id'); add('step'); a = done(); print(plan.brief(plan.Forge(a.forge), a.id, a.step, HERE))
        elif cmd == 'painters':
            from forge import painters
            done(); show(painters.told(painters.find()))
        elif cmd == 'painter':
            from forge import painters
            add('way', choices=painters.WAYS); add('--service', default=''); add('--mode', default=''); add('--browser', default='', choices=('', 'chrome', 'brave', 'edge')); add('--tool', default=''); add('--words', default=''); add('--normal-chats', default='', metavar='WORDS'); add('--then', action='store_true'); a = done(); f = plan.Forge(a.forge)
            painters.agree(f, a.way, a.service, a.words, a.tool, a.mode, a.browser, a.normal_chats, a.then)
            print(json.dumps(painters.queue(f) if a.then else painters.agreed(f), ensure_ascii=False))
        elif cmd == 'browser':
            from forge import browser
            add('--ask', action='store_true'); add('--service', default='chatgpt', choices=tuple(browser.SITES)); add('--lang', default=''); add('--after', default='', choices=('', 'codex', *browser.SITES)); add('--then', default='', choices=('', 'codex', *browser.SITES)); a = done()
            lang = a.lang or (plan.Forge(a.forge).language if (Path(a.forge) / 'style.json').exists() else 'en')
            if a.ask: print(browser.question(a.service, lang, after=a.after, then=a.then))
            else: show(browser.told(lang))
        elif cmd == 'bone-ways':
            from forge import start, ways
            f, has = plan.Forge(done().forge), ways.machine()
            own = [m for m in start.scan(f.at.resolve().parent)['models'] if m.get('bones')]
            show(ways.told(ways.choose(f.plan['things'], f.style, has, own), has) + [f"   bones in the game: {m['file']} ({m['bones']} bones, {len(m['clips'])} clips)" for m in own[:5]])
        elif cmd == 'show' and args[:1] == ['all']:
            from forge import window
            add('what'); add('--hours', type=float, default=12); add('--no-open', action='store_true'); a = done()
            show(window.show_all(plan.Forge(a.forge), a.hours, (lambda url: print(url, flush=True)) if a.no_open else None))
        elif cmd == 'show' and args[:1] and args[0] in plan.SHOWN:
            from forge import window
            add('what', choices=tuple(plan.SHOWN)); add('id'); add('files', nargs='*'); add('--choose', action='store_true'); add('--say', default=''); add('--hours', type=float, default=12); add('--no-open', action='store_true'); a = done()
            f = plan.Forge(a.forge)
            opener = (lambda url: print(url, flush=True)) if a.no_open else None
            show(window.show(f, a.id, a.what, a.files, a.choose, a.say, a.hours, opener))
        elif cmd == 'show':
            from forge import pages
            add('page', choices=plan.PAGES); add('--open', action='store_true'); add('--hours', type=float, default=12); add('--port', type=int, default=0); add('--check', action='store_true'); a = done()
            f = plan.Forge(a.forge); lack = pages.lacks(f, a.page)
            if lack: show([f'the page {a.page} cannot be shown yet:'] + [f'  {x}' for x in lack]); sys.exit(1)
            if a.check: return print(f'the page {a.page} has all it needs')
            if f.auto and a.page == 'trial':
                f.answer('trial', 'yes', '', 'auto'); return print('AUTOMATIC: no window. The trial passed by your own judgement, not by the user\'s: what you would not sign, mend it now.\nNEXT [{}] {}'.format(*f.next()))
            desk = pages.Desk(f, a.page, a.port); print(desk.address, flush=True)
            if a.open: import webbrowser; webbrowser.open(desk.address)
            got = desk.wait(a.hours)
            if not got: print('NOBODY ANSWERED'); sys.exit(3)
            print(f"ANSWER {got['verdict']}: {got['note'] or '(no words)'}")
            if got['verdict'] == 'again': print('Write the rule that comes out of it (forge.py learn), make it again, show it again.')
        elif cmd == 'answer' and args[:1] and args[0] in plan.SHOWN:
            add('what', choices=tuple(plan.SHOWN)); add('id'); add('verdict', choices=('yes', 'again')); add('words', nargs='*'); a = done()
            f = plan.Forge(a.forge); f.shown(a.id, a.what, a.verdict, ' '.join(a.words), 'chat'); print('NEXT [{}] {}'.format(*f.next()))
        elif cmd == 'answer':
            add('page', choices=plan.PAGES); add('verdict', choices=('yes', 'again')); add('words', nargs='*'); a = done()
            f = plan.Forge(a.forge); f.answer(a.page, a.verdict, ' '.join(a.words), 'chat'); print('NEXT [{}] {}'.format(*f.next()))
        elif cmd == 'clay':
            from forge import over
            add('id'); add('file'); add('regions', nargs='*'); add('--colour', action='store_true'); a = done(); f = plan.Forge(a.forge); f.thing(a.id)
            over.clay(f.at / 'things' / a.id, a.file, only=a.regions, colour=a.colour); print(f"  {f.at / 'things' / a.id / 'clay'}: look at them; then paint {a.id} REGION")
        elif cmd == 'views':
            from forge import sculpt
            add('id'); add('file'); add('panels', nargs='*'); a = done(); f = plan.Forge(a.forge); sculpt.flat(f.style); t = f.thing(a.id)
            sculpt.views(f.at / 'things' / a.id, a.file, sculpt.kind_of(f.kind(a.id), t.get('sculpt')), t.get('sculpt'), a.panels); print(f'then: forge.py paint {a.id} sculpt')
        elif cmd == 'carve':
            from forge import sculpt
            add('id', nargs='?'); add('file', nargs='?'); add('--out'); add('--size', type=int, default=0); add('--deep', type=float, default=0); add('--paint', action='store_true'); add('--surface', nargs='+', metavar='PICTURE'); add('--tall', type=float, default=2.); a = done()
            if a.surface: return sculpt.surface(a.surface[0], a.out or str(Path(a.surface[0]).with_suffix('')), *a.surface[1:2], tall=a.tall, deep=a.deep / 1000 or .02, size=a.size or 1024)
            if not a.id: raise SystemExit('carve ID, or carve --surface SCULPT.png COLOUR.png --out NAME')
            here = plan.Forge(a.forge).at / 'things' / a.id
            if a.paint: return sculpt.colour(here, a.file, a.out, a.size)
            out = sculpt.carve(here, a.file, a.out, a.size, a.deep / 1000); print(f'look at it in grey (forge.py look {out} --relief --clay); then paint {a.id} paint, and carve {a.id} --paint')
        elif cmd == 'orders':
            from forge import painters, sheet
            add('ids', nargs='*'); a = done(); f = plan.Forge(a.forge); f.memory.waiting()
            todo = plan.to_paint(f, a.ids); later = [x for x in plan.cost(f)['todo'] if x not in todo]
            bare = sorted({i for i, _ in todo if not (f.at / 'things' / i / 'thing.json').exists()}); todo = [x for x in todo if x[0] not in bare]
            if bare: print('  LOOK no thing.json yet, so no order: ' + ', '.join(bare))
            first = [x for x in todo if all(r.exists() for r in sheet.references(f, *x))]; after = [x for x in todo if x not in first]; todo = first or todo       # what is painted from a picture waits until that picture is there
            rows = [(i, s, sheet.order(s, f.style, f.thing(i), f.memory.order(i, f.kind(i), s), end=False), sheet.references(f, i, s)) for i, s in todo]
            print(f'{painters.hand_over(f, rows).resolve()}: {len(rows)} orders. The pictures go to {(f.at / "inbox").resolve()}; then: forge.py take')
            if first and after: print(f'  {len(after)} more are painted FROM these, so they come after: {", ".join(i + "." + s for i, s in after)}. Once these are in and looked at, the same command gives them, all together')
            elif later and not a.ids: print(f'  {len(later)} more are painted from these, so they come after: once these are in and looked at, forge.py orders ID gives the others of that thing')
        elif cmd == 'take':
            from forge import painters, sheet
            add('what', nargs='*', metavar='FILE ID SHEET'); a = done(); f = plan.Forge(a.forge)
            if a.what and len(a.what) != 3: raise SystemExit('take FILE ID SHEET, or nothing to empty forge/inbox')
            if a.what and a.what[2].startswith(('sculpt-', 'paint-')):
                from forge import sculpt
                if not sculpt.jobs(f.at / 'things' / a.what[1], a.what[2]): raise SystemExit(f'{a.what[1]} has no such panel: see its sculpt/views.json')
                return print(painters.take(f, *a.what))
            placed, lost = ([(a.what[1], a.what[2], painters.take(f, *a.what))], []) if a.what else painters.empty_inbox(f)
            for i, s, where in placed: print(f'{where}'); show(sheet.measure(where, sheet.FIGURES.get(s))[0])
            for n in lost: print(f'  LOOK {n}: nobody knows what it is; call it <thing>.<sheet>.png')
            if not placed: print('nothing was taken')
        elif cmd == 'tray':
            from forge import tray
            import signal
            add('--hours', type=float, default=4); add('--stop', action='store_true'); add('--first', nargs='*', metavar='ID[.SHEET]'); a = done(); f = plan.Forge(a.forge)
            if a.first is not None: return print('painted first: ' + (', '.join(tray.first(f, a.first)) or 'the oldest order'))
            if a.stop: return print('the tray closes' if tray.stop(f) else 'no tray is open')
            signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
            tray.run(f, a.hours, lambda x: print(x, flush=True))
        elif cmd == 'skills':
            add('file', nargs='?'); a = done()
            f = plan.Forge(a.forge) if not a.file else None
            cards = json.loads(Path(a.file).read_text(encoding='utf-8')) if a.file else f.plan['skills']
            lines, fine = plan.skills(cards.get('skills', cards) if isinstance(cards, dict) else cards, f.style.get('rules', {}).get('warning', .45) if f else .45); show(lines)
        else:
            from forge import sheet
            if cmd == 'order': add('id'); add('sheet'); a = done()
            else:
                add('id', nargs='?'); add('sheet', nargs='?'); add('--all', nargs='*', metavar='ID'); add('--many', type=int, default=6); add('--ref', action='append', default=[]); add('--model'); a = done()
                if (a.all is None) != bool(a.id and a.sheet): raise SystemExit('paint ID SHEET, or paint --all [ID...] for the next batch')
            f = plan.Forge(a.forge)
            carved = ()
            if a.sheet and a.sheet.partition('-')[0] in ('sculpt', 'paint'):
                from forge import sculpt
                carved = [(a.id, j) for j in sculpt.jobs(f.at / 'things' / a.id, a.sheet)]
            words = lambda i, s, end: sculpt.asked(f, i, s, end)[0] if (i, s) in carved else sheet.order(s, f.style, f.thing(i), f.memory.order(i, f.kind(i), s), end)
            from forge import painters, tray
            how = painters.agreed(f) or {}
            if cmd == 'order':
                if carved: return print('\n\n'.join((f'=== {s}, over ' + ' and '.join(map(str, sculpt.asked(f, i, s)[1])) + f'; take it in with: take FILE {i} {s}\n' if len(carved) else '') + words(i, s, how.get('way', 'codex') == 'codex') for i, s in carved))
                print(words(a.id, a.sheet, how.get('way', 'codex') == 'codex'))
                for r in sheet.references(f, a.id, a.sheet): print(f'goes with it: {r.resolve()}' + ('' if r.exists() else '   (not there yet: that one is painted first)'), file=sys.stderr)
                return
            rows = painters.able(f)
            if not rows:
                how = painters.agreed(f) or {}
                raise SystemExit(f'paint is for Codex, or for the browser in the mode debug with the yes given here, and what was agreed is: {" ".join(how[k] for k in ("way", "mode") if k in how) or "nothing yet"}. See who can paint (forge.py painters), write it down (forge.py painter ...), or use: forge.py orders, forge.py take')
            jobs = list(carved) or [(a.id, a.sheet)] if a.all is None else plan.to_paint(f, a.all)[:a.many]
            if not jobs: return print('nothing left to paint')
            for i, _ in jobs: f.may_paint(i)
            def make(i, s, end=False):
                refs = [Path(r) for r in a.ref] or (sculpt.asked(f, i, s)[1] if (i, s) in carved else sheet.references(f, i, s))
                for r in refs:
                    if not r.exists(): raise SystemExit(f'{r} is not there: the sheet {s} is painted from it, so that one comes first')
                return words(i, s, end), refs
            at = lambda i, s: painters.home(f, i, s)
            if tray.is_open(f):
                for i, s in jobs:
                    text, refs = make(i, s); tray.leave(f, i, s, text, refs)
                    print(f'left for the tray: {at(i, s)}')
                return
            if not painters.free(f, rows): raise SystemExit(painters.nothing(f, rows))
            def codex(i, s):
                text, refs = make(i, s, True)
                return sheet.paint(text, at(i, s), refs, a.model)
            def web(how, left):
                from forge import browser
                import signal, tempfile
                signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))               # so that its tabs are closed also when it is told to stop
                def keep(i, s, data):
                    with tempfile.TemporaryDirectory() as d: (got := Path(d) / 'picture').write_bytes(data); out = painters.take(f, got, i, s)
                    out.with_suffix('.order.txt').write_text(words(i, s, False), encoding='utf-8'); return out
                return browser.work(f, how, left, make, keep, lambda x: print(x, flush=True))
            made, left, why = painters.relay(f, jobs, codex, web, lambda x: print(x, flush=True), 6 if carved else 1)         # the same thing from several sides: ordered all at once
            for i, s in made if not carved else (): show(sheet.measure(at(i, s), sheet.FIGURES.get(s))[0])
            if why: print(f'STOPPED: {why}')
            print(f'{len(made)} painted, {len(jobs) - len(made)} not. Look at each one before going on')
            if len(made) < len(jobs): sys.exit(1)
            if carved: print(f"then: forge.py carve {a.id}" + (' --paint' if a.sheet.startswith('paint') else ''))
    elif cmd == 'sprites':
        from forge import sprites
        add('file'); add('--clips', default=''); add('--views', default='side'); add('--pitch', type=float, default=0.); add('--cell', type=int, default=256); add('--ppm', type=float); add('--frames', type=int); add('--fps', type=float, default=12.)
        add('--line', type=float); add('--clay', action='store_true'); add('--pixel', default=''); add('--only', default=''); add('--mirror', action='store_true'); add('--real', action='store_true'); add('--turn', type=float); add('--out'); a = done()
        show(sprites.make(a.file, a.out or str(Path(a.file).with_suffix('')) + '_sprites', clips=[c for c in a.clips.split(',') if c], views=a.views, pitch=a.pitch, cell=a.cell, ppm=a.ppm, frames=a.frames, fps=a.fps, line=a.line, clay=a.clay,
                          pixel=tuple(int(x) for x in a.pixel.split(',')) if a.pixel else None, only=tuple(x for x in a.only.split(',') if x), mirror=True if a.mirror else False if a.real else None, turn=a.turn))
    elif cmd == 'draw':
        from forge import draw, painters, plan
        add('folder'); add('--thing', default=''); add('--forge', default='forge'); add('--keys', action='append', default=[]); add('--real', action='store_true'); add('--like', default=''); add('--sheet', default='')
        add('--again', nargs='+', default=[]); add('--say', default=''); a = done()
        how = painters.agreed(plan.Forge(a.forge)) if (Path(a.forge) / 'style.json').exists() else None
        show(draw.make(a.folder, thing=a.thing, forge=a.forge, asked=a.keys, real=a.real, like=a.like, sheet_=a.sheet, again=a.again, say=a.say, painter=(how or {}).get('way') == 'codex'))
    elif cmd == 'layers':
        from forge import layers, painters, plan
        add('folder'); add('--from', dest='from_'); add('--paint', nargs='*'); add('--forge', default='forge'); a = done()
        if a.from_: return print(layers.draft(a.folder, a.from_))
        if not (Path(a.folder) / 'layers.json').exists(): raise SystemExit(f'{a.folder} has no layers.json yet: layers {a.folder} --from THE_ACCEPTED_PICTURE')
        if a.paint is not None:
            how = painters.agreed(plan.Forge(a.forge)) if (Path(a.forge) / 'style.json').exists() else None
            show(layers.paint(a.folder, a.paint, painter=(how or {}).get('way') == 'codex'))
        show(layers.build(a.folder))
    elif cmd == 'sheet':
        from forge import sheet
        add('file'); add('--want', type=int); a = done()
        lines, fine, _ = sheet.measure(a.file, a.want); show(lines)
    elif cmd == 'bones':
        from forge.rig import Rig
        add('file'); add('--all', action='store_true'); a = done()
        r = Rig(a.file)
        for i, n in enumerate(r.names):
            if a.all or not any(k in n.lower() for k in ('index', 'middle', 'ring', 'pinky', 'thumb', 'finger')):
                print(f"{n:<24} < {r.names[r.parent[i]] if r.parent[i] >= 0 else '-':<22} " + ' '.join(f'{x:+.3f}' for x in r.bind[i][12:15]))
        print(f'\n{len(r.clips)} clips: ' + ', '.join(f'{c} {r.length(c):.2f}s' for c in r.clips))
    elif cmd == 'look':
        from forge import look
        add('file'); add('--clay', action='store_true'); add('--views', default='front,side,back'); add('--px', type=int, default=640); add('--head', action='store_true'); add('--relief', action='store_true'); add('--cel', action='store_true'); add('--pitch', type=float, default=0.); add('--out'); a = done()
        s = look.load(a.file)
        out = a.out or str(Path(a.file).with_suffix('.png'))
        if a.relief or a.cel:
            from forge import view
            view.beside(out, [a.file], [look.VIEWS[v] for v in a.views.split(',')], a.pitch, a.px, [a.clay], frame=look.head(s) if a.head else None, cel=a.cel); return print(out)
        if a.pitch: look.row([look.label(look.draw(s, look.VIEWS[v], a.pitch, a.px, None, a.clay), v) for v in a.views.split(',')]).save(out)
        else: look.turnaround(s, a.views.split(','), a.px, a.clay, look.head(s) if a.head else None).save(out)
        print(f'{out}: {len(s)} pieces, {sum(len(x.t) for x in s)} faces')
    elif cmd == 'lights':
        from forge import look
        add('file'); add('--head', action='store_true'); add('--clip'); add('--at', type=float, default=0.); add('--views', default='front,back'); add('--px', type=int, default=480); add('--out'); a = done()
        out = a.out or str(Path(a.file).with_suffix('.lights.png')); im, lines = look.lights(a.file, a.views.split(','), a.px, a.head, a.clip, a.at); im.save(out); show(lines); print(f'  {out}')
    elif cmd == 'instead':
        from forge import instead
        from forge import start
        add('old'); add('new'); add('--game', default=''); a = done(); lines, ok = instead.compare(a.old, a.new, scan=start.scan(a.game)['drawn'] if a.game else None); show(lines)
        if not ok: raise SystemExit(1)
    elif cmd == 'example':
        have = {p.stem.replace('_', '-').removeprefix('anime-'): p for p in sorted((HERE / 'assets' / 'examples').glob('*.py'))}
        add('name', choices=tuple(have)); add('id'); add('--forge', default='forge'); a = done(); to = Path(a.forge) / 'things' / a.id / 'build.py'
        if to.exists(): raise SystemExit(f'{to} is there already: left as it is')
        to.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(have[a.name], to); print(f'{to}: it works as it is. Change what is at its top, each number read on your sheets; then: forge.py build {a.id}')
    elif cmd == 'build':
        import runpy
        add('id'); add('--faces', type=int, default=0); add('--forge', default='forge'); a = done(); os.environ['FACES'] = str(a.faces); p_ = Path(a.forge) / 'things' / a.id / 'build.py'
        if not p_.exists(): raise SystemExit(f'{p_} is not there: forge.py example person {a.id}, or write it')
        mark = p_.parent / '.stopped'; mark.touch()                                # while it stands, what is there is of before
        sys.argv = [str(p_)]
        try: runpy.run_path(str(p_), run_name='__main__')
        except SystemExit as e:
            if e.code: raise
        mark.unlink(missing_ok=True)
    elif cmd == 'versus':
        from forge import judge
        add('before'); add('after'); add('--out'); add('--head', action='store_true'); add('--clay', action='store_true'); add('--sheet'); a = done()
        show(judge.versus(a.before, a.after, a.out, near=('face', 'head', 'skull') if a.head else None, sheet=a.sheet, clay=a.clay))
    elif cmd == 'joints':
        from forge import judge
        add('mine'); add('bank'); add('clips', nargs='*'); add('--meant', default=''); a = done(); meant = [x.strip() for x in a.meant.split(',') if x.strip()]
        lines, fine = judge.skeleton(a.mine, a.bank, meant); show(lines)
        for c in a.clips:
            lines, ok = judge.joints(a.mine, a.bank, c, meant=meant); show(lines); fine &= ok
    elif cmd == 'measure':
        from forge import measure
        add('file'); add('--thing'); add('--height', type=float); add('--meant', default=''); a = done()
        lines, fine = measure.ask(a.file, a.thing, a.height, [x.strip() for x in a.meant.split(',') if x.strip()]); show(lines)
    elif cmd == 'tones':
        from forge import daylight, sheet
        from forge.daylight import SURFACE
        add('sheet'); add('boxes', nargs='+', metavar='NAME:MATTER=X,Y,W,H'); add('--light'); a = done(); own = Path('forge/style.json'); said = a.light
        if not said and own.exists() and 'light' in json.loads(own.read_text(encoding='utf8')): said = str(own)
        light, known = (None, True) if a.light == 'no' else daylight.read(said)
        for b in a.boxes:
            name, _, at = b.rpartition('='); name, _, matter = name.partition(':'); t = sheet.tones(a.sheet, [float(x) for x in at.split(',')]); print(f"  {name or at}: {t}" + (' as read' if light else ''))
            if light is None: continue
            kind = SURFACE.get(matter, 'dull'); got = [daylight.paint(x, light, kind) for x in t]; print(f'    paint {tuple(x for x, _ in got)}  ({matter or "cloth"}: as read it would be seen as {daylight.seen(t[0], light, kind)}; it has to throw back {daylight.factor(t[0], light, kind):.2f} times as much light)')
            if not all(ok for _, ok in got): print('    LOOK in this light it cannot be seen so bright: ' + ('let it mirror something ("room"), or paint it as half a metal' if kind == 'metal' else 'the light of the game is too weak for this sheet'))
        if not known: print('  LOOK the light of this game is not written down: a common one was taken. ' + 'Put "light" into forge/style.json (forge/daylight.py says how)')
    elif cmd == 'facets':
        from forge import facets
        add('file'); add('--px', type=int, default=420); add('--tall', type=float); add('--thing'); add('--only', default=''); add('--near', metavar='NEAR.glb'); a = done()
        if a.near: lines, fine = facets.paint(a.near, a.file); show(lines); return None if fine else sys.exit(1)
        lines, fine = facets.ask(a.file, a.px, a.tall, only=tuple(x for x in a.only.split(',') if x)); matters = json.loads(Path(a.thing).read_text(encoding='utf8')).get('matter', {}) if a.thing else {}
        if matters: more, good = facets.skins(a.file, matters); lines += more; fine &= good
        show(lines)
    elif cmd == 'through':
        from forge import through
        add('mine'); add('clips', nargs='*'); add('--held', action='append', default=[], metavar='FILE.glb:hold.json'); add('--meant', action='append', default=[], metavar='WHAT:IN:why'); add('--out'); a = done()
        lines, fine, out = through.ask(a.mine, a.clips, a.held, a.meant, a.out); show(lines)
        if out: print(f'  {out}')
    elif cmd == 'bend':
        from forge import judge
        add('file'); add('clip'); add('--out'); add('--yaw', type=float, default=0.); add('--frames', type=int, default=4); add('--rest', default='', choices=('', 'l', 'r', 'lr')); add('--weight', default='', choices=('', 'l', 'r'))
        how = {'feet': 1., 'stagger': 1., 'toes': 0., 'stand': 0., 'shoulders': 0., 'arms': 0., 'elbows': 0., 'lean': 0., 'head': 0., 'swing': .35, 'apart': 0., 'tip': 5.}
        for k, x in how.items(): add(f'--{k}', type=float, default=x)
        a = done(); said = {k: getattr(a, k) for k, x in how.items() if getattr(a, k) != x} | ({'rest': a.rest} if a.rest else {}) | ({'weight': a.weight} if a.weight else {})
        if not said: raise SystemExit('bend: say at least one number, such as --feet .5 --stand .7 --shoulders 6 --arms 8 --rest l')
        print(judge.bent(a.file, a.clip, said, a.out or f'{a.clip}_bent.png', a.frames, a.yaw))
        print(f"for build.py:  rig.bend({a.clip!r}, {', '.join(f'{k}={x!r}' for k, x in said.items())})")
    elif cmd == 'gesture':
        from forge import judge
        add('mine'); add('clip'); add('--for', dest='purpose', default='light', choices=tuple(judge.GESTURES)); add('--hand', default='r', choices=('l', 'r')); add('--at', type=float); add('--out'); add('--weapon'); add('--hold'); a = done()
        out = a.out or f'{a.clip}_gesture.png'
        lines, fine = judge.gesture(a.mine, a.clip, a.purpose, a.hand, a.at, out, weapon=a.weapon, spec=json.loads(Path(a.hold).read_text(encoding='utf-8')) if a.hold else None); show(lines); print(f'  {out}')
    elif cmd == 'join':
        from forge import join
        add('file'); add('--out'); add('--keep', default='', help='names or patterns that the game shows, hides or moves: mouth*,eye_*'); add('--fixed', action='store_true', help='one look for ever: the skin that the clothes hide is taken out'); add('--skin', default='', help='names of the pieces of skin, if not the usual'); add('--margin', type=float, default=.025); a = done()
        names = lambda t: [x.strip() for x in t.split(',') if x.strip()]
        out, before, after = join.join(a.file, a.out, names(a.keep), a.fixed, names(a.skin) or join.SKIN, a.margin)
        print(f'{out}\n  triangles {join.triangles(a.file)} -> {join.triangles(out)}   draws {before} -> {after}   kilobytes {Path(a.file).stat().st_size // 1024} -> {out.stat().st_size // 1024}\n  for the game only: correct and build from {a.file}')
        if a.fixed and join.triangles(out) > .99 * join.triangles(a.file): print('  hardly any skin was hidden under the clothes: right for a person made in pieces that end where the clothes begin. Skin under a skirt or a cape stays: it is seen when they fly. Skin with other names: --skin "name*"')
    elif cmd == 'propose':
        from forge import propose, window
        add('what', nargs='?'); add('--was', default=''); add('--should', default=''); add('--send', type=int); add('--never', action='store_true'); add('--forge', default='forge'); a = done(); at = Path(a.forge)
        if a.never: propose.never(True); print('never again: no proposal will be written nor offered on this computer')
        elif a.send is not None:
            url = propose.address(at, a.send)
            print(url if window.desktop() and __import__('webbrowser').open(url) else f'open this address and press the button yourself:\n{url}')
        elif a.what:
            p_ = propose.add(at, a.what, a.was, a.should)
            print(f'{p_} written; say nothing now, offer it at the end with: forge.py propose' if p_ else 'they said never: nothing written')
        else: show(propose.offer(at) or ['nothing to offer'])
    elif cmd == 'ignore':
        add('--sheets', action='store_true'); a = done()
        want = ['forge/things/*/sheets/', 'forge/things/*/out/'] if a.sheets else ['forge/']
        g = Path('.gitignore'); had = g.read_text(encoding='utf-8') if g.exists() else ''
        new = [x for x in want if x not in had.split()]
        if new: g.write_text(had + ('' if not had or had.endswith('\n') else '\n') + '\n'.join(new) + '\n', encoding='utf-8')
        print(f'.gitignore: {", ".join(new) + " added" if new else "had it already"}')
    elif cmd == 'film':
        from forge import judge
        add('mine'); add('bank'); add('clip'); add('--out'); add('--frames', type=int, default=10); add('--px', type=int, default=300); add('--yaw', type=float, default=28); add('--weapon'); add('--hold'); a = done()
        out = a.out or (f'forge/films/{a.clip}_film' if Path('forge').is_dir() else f'{a.clip}_film'); Path(out).parent.mkdir(parents=True, exist_ok=True)
        print(judge.film(a.mine, a.bank, a.clip, out, a.frames, a.px, a.yaw, a.weapon, json.loads(Path(a.hold).read_text(encoding='utf-8')) if a.hold else None))
    elif cmd == 'aim':
        from forge import judge
        add('mine'); add('hold'); add('clip'); add('--face', default='x', choices=('x', '-x', 'z', '-z')); add('--ground'); add('--write', action='store_true'); a = done()
        spec = json.loads(Path(a.hold).read_text(encoding='utf-8'))
        got = judge.aim(a.mine, spec, a.clip, {'x': (1, 0, 0), '-x': (-1, 0, 0), 'z': (0, 0, 1), '-z': (0, 0, -1)}[a.face])
        if a.ground: got.update(judge.ground(a.mine, {**spec, 'turn': got['turn']}, a.clip, a.ground, got['strike']))
        print(json.dumps(got))
        if a.write: Path(a.hold).write_text(json.dumps({**spec, 'turn': got['turn']}, indent=1) + '\n', encoding='utf-8')
    elif cmd == 'carry':
        from forge import judge
        add('mine'); add('hold'); add('clips', nargs='+'); a = done()
        spec = json.loads(Path(a.hold).read_text(encoding='utf-8'))
        for c in a.clips:
            lines, ok, out = judge.carry(a.mine, spec, c); show(lines); print('  ' + json.dumps(out)); fine &= ok
    elif cmd == 'strip':
        from forge import judge
        add('folder'); add('--out'); add('--columns', type=int, default=4); add('--slow', type=float, default=1.); a = done()
        print(judge.strip(a.folder, a.out or a.folder.rstrip('/') + '_film', a.columns, slow=a.slow))
    elif cmd == 'place':
        from forge import glb, plan
        add('file'); add('--blocks'); a = done()
        level = json.loads(Path(a.file).read_text(encoding='utf-8'))
        lines, fine = plan.place(level); show(lines)
        if a.blocks: print(f'{a.blocks}: {glb.write(a.blocks, plan.blocks(level))} faces')
    elif cmd in ('tell', 'make', 'cut'):
        from forge import sound
        if cmd == 'cut': add('take')
        add('file'); add('folder', nargs='?'); add('--as-played', action='store_true'); a = done()
        scene = json.loads(Path(a.file).read_text(encoding='utf-8'))
        text, marks = sound.tell(scene, not a.as_played)
        if cmd == 'tell': print(text)
        elif cmd == 'cut':
            for n, s, f in sound.cut(a.take, marks, a.folder): print(f'{n}: {s} s, {f}')
        else:
            for i, c in enumerate(scene['cues']):
                if not c.get('layers'): print(f"{c['id']}: no layers, to be found or ordered"); continue
                print(sound.hear(sound.write(Path(a.folder) / f"{c['id']}.wav", sound.make(c, i + 1))))
            if all((Path(a.folder) / f"{c['id']}.wav").exists() for c in scene['cues']): print(sound.lay(scene, a.folder, Path(a.folder) / 'scene.wav'))
    elif cmd == 'hear':
        from forge import sound
        add('files', nargs='+')
        for f in done().files:
            h = sound.hear(f); fine &= not h['wrong']; print(h)
    elif cmd == 'gallery':
        from forge import pages, plan
        add('folder', nargs='?'); add('--title'); add('--forge', default='forge'); a = done()
        print((pages.one(a.folder, a.title) if a.folder else pages.gallery(plan.Forge(a.forge))).resolve())
    else: raise SystemExit(f'no command {cmd!r}\n\n{__doc__.strip()}')
    if not fine: sys.exit(1)


if __name__ == '__main__':
    for out in (sys.stdout, sys.stderr):                                            # Windows may still write in an old alphabet
        if hasattr(out, 'reconfigure'): out.reconfigure(encoding='utf-8', errors='replace')
    try: main()
    except ModuleNotFoundError as e:
        need = {'PIL': ('Pillow', 'pillow'), 'numpy': ('numpy', 'numpy')}.get((e.name or '').split('.')[0])
        if not need: raise
        raise SystemExit(f'this step needs {need[0]}, which Python lacks here: ask the user, then "python3 -m pip install {need[1]}"')
