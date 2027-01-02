"""The plan of a game's art: where each thing is on its way, what the user said, what it will cost, whether two skills are one repainted, whether a map can be played."""
import hashlib
import json
import math
import re
import time
from collections import deque
from pathlib import Path

from .memory import Memory
from .shape import box, join, rgb

PAGES, DONE = ('idea', 'trial'), ('pass', 'skip')
# The three showings of one thing, and the steps that a yes to each closes: the grey is not the paint.
SHOWN = {'sheets': (), 'clay': ('clay', 'poses', 'bones'), 'done': ('clay', 'poses', 'bones', 'clips', 'hair', 'paint')}
FIRST_SHEET = {'person': ('turnaround', 'crowd'), 'outfit': ('turnaround',), 'creature': ('creature',), 'object': ('object',), 'place': ('place',), 'hud': ('hud',)}

# The clay moves before it is painted: what tears or goes through itself is found while it costs nothing but clay.
STEPS = {
    'person': ['turnaround', 'head', 'clay', 'poses', 'bones', 'clips', 'hair', 'paint', 'effects', 'sounds', 'game'],
    'outfit': ['turnaround', 'pieces', 'clay', 'poses', 'bones', 'paint', 'game'],
    'creature': ['creature', 'clay', 'poses', 'bones', 'clips', 'paint', 'effects', 'sounds', 'game'],
    'object': ['object', 'clay', 'hold', 'paint', 'clips', 'effects', 'sounds', 'game'],
    'skill': ['card', 'clip', 'effects', 'sounds', 'game'],
    'place': ['place', 'plan', 'blocks', 'kit', 'clay', 'dressing', 'light', 'sounds', 'game'],
    'hud': ['hud', 'hudkit', 'pieces', 'game'],
    'music': ['found', 'proposal', 'tunes', 'game'],
}


def is_auto(folder):
    """Nothing is asked until the end: a file, so that it is the same another day, and anybody can take it away."""
    return (Path(folder) / 'AUTOMATIC').exists()


def set_auto(folder, on):
    at = Path(folder) / 'AUTOMATIC'
    if on: at.parent.mkdir(parents=True, exist_ok=True); at.write_text('game-forge asks nothing until everything is made. Without this file it asks at each showing: /game-forge:auto off\n', encoding='utf-8')
    else: at.unlink(missing_ok=True)
    return told_auto(folder)


def told_auto(folder):
    if is_auto(folder): return 'AUTOMATIC is ON: nothing is asked at each step, everything is shown once at the end. To be asked again: /game-forge:auto off'
    return 'AUTOMATIC is off: each thing is shown three times (its pictures, in grey, finished). To be shown everything only at the end: /game-forge:auto'


class Forge:
    """
    The folder of a game's art: style.json, plan.json, memory.md, things/<id>/, pages/ and log.jsonl, where every verdict stays. All that is
    needed to go on another day is in it.
    """
    def __init__(self, folder='forge'):
        self.at = Path(folder)
        if not (self.at / 'style.json').exists(): raise SystemExit(f'{self.at}/style.json is not there: begin with "forge.py scan", then "forge.py init"')
        self.style = _json(self.at / 'style.json')
        self.plan = {'bank': {}, 'things': [], 'clips': {}, 'skills': [], **(_json(self.at / 'plan.json') if (self.at / 'plan.json').exists() else {})}
        for t in self.plan['things']:                                                               # which sheets it needs may also be written in its own file, beside what it is
            own = self.at / 'things' / str(t.get('id')) / 'thing.json'; own = _json(own) if own.exists() else {}
            for k in ('sheets', 'faces'):
                if own.get(k): t.setdefault(k, own[k])
        self.memory = Memory(self.at)

    @property
    def language(self): return self.style.get('language') or 'en'

    @property
    def auto(self): return is_auto(self.at)

    def row(self, id_):
        """What the plan says of a thing."""
        return next((t for t in self.plan['things'] if t['id'] == id_), None)

    def kind(self, id_): return (self.row(id_) or {}).get('kind', '')

    def steps(self, id_):
        """The way of a thing: that of its kind, or its own if the plan says so."""
        return (self.row(id_) or {}).get('steps') or STEPS[self.kind(id_)]

    def more_sheets(self, id_):
        """Sheets painted for this thing beyond those of its way: an extra one of thing.json, its locks, its pieces. They are judged as the others."""
        p = self.at / 'things' / id_; told = _json(p / 'thing.json') if (p / 'thing.json').exists() else {}
        return [n for n in dict.fromkeys([*(told.get('extra') or {}), *(f.stem for f in sorted((p / 'sheets').glob('*.png')) if '.before-' not in f.name)]) if n not in self.steps(id_)]

    def thing(self, id_):
        p = self.at / 'things' / id_ / 'thing.json'
        if not p.exists(): raise SystemExit(f'{p} is not there: write what the thing is before drawing it')
        t = _json(p)
        if 'today' not in t and not t.get('body_only') and not t.get('worn_by'):                    # a game that exists: its own model of this thing is what the painter starts from
            old = next((q for q in sorted(self.at.parent.rglob(f'{id_}.glb')) if 'forge' not in q.relative_to(self.at.parent).parts and 'node_modules' not in q.parts), None); pic = p.parent / '1_before.png'
            if pic.exists() or old: t['today'] = str(pic if pic.exists() else old)
        return t

    def log(self):
        p = self.at / 'log.jsonl'
        return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()] if p.exists() else []

    def note(self, **row):
        with (self.at / 'log.jsonl').open('a', encoding='utf-8') as f:
            f.write(json.dumps({'when': time.strftime('%Y-%m-%d %H:%M'), **row}, ensure_ascii=False) + '\n')

    # --- verdicts -----------------------------------------------------------------------------------------------------------
    def gate(self, id_, step, verdict, who, note=''):
        kind = self.kind(id_)
        if not kind: raise SystemExit(f'{id_} is not in plan.json')
        more = list(dict.fromkeys([*self.more_sheets(id_), *(s for s in sheets_for(self.row(id_)) if s not in self.steps(id_))]))
        if step not in self.steps(id_) and step not in more: raise SystemExit(f'{id_} has no step {step!r}: ' + ', '.join([*self.steps(id_), *more]))
        if verdict == 'skip' and not note: raise SystemExit('a step that is left out needs its reason')
        if who == 'me' and verdict == 'pass' and step in ('bones', 'clips') and kind in ('person', 'creature', 'outfit'):
            gone = self.through(id_)
            if gone: raise SystemExit(f'{id_} does not pass {step} yet:\n  ' + '\n  '.join(gone))
        self.note(id=id_, step=step, verdict=verdict, who=who, note=note)
        if who == 'user' and verdict == 'pass': self.memory.approve(id_, f'{step}: {note or "yes"}')
        if who == 'user' and verdict == 'redo': self.memory.refuse(id_, note)

    def through(self, id_):
        """
        What nobody has looked at, or is wrong, in the newest moving file of this thing: does it go through itself? A file whose name ends in `trials` is not the one
        that goes out: there live the hard poses that it never makes in the game, and they are for the eyes.
        """
        try: from .through import lacking
        except (ImportError, SystemExit): return []                                          # without Pillow nobody can ask
        from .glb import Glb
        for f in sorted((self.at / 'things' / id_ / 'out').glob('*.glb'), key=lambda f: -f.stat().st_mtime):
            if not f.stem.endswith('trials') and Glb(f).doc.get('animations'): return lacking(f)
        return []

    def answer(self, page, verdict, words='', by='page'):
        """What the user said of one of the two pages: yes or again, and their words. It is worth the same from the page and from the chat."""
        if page not in PAGES: raise SystemExit(f'there are two pages: {", ".join(PAGES)}')
        if verdict not in ('yes', 'again'): raise SystemExit('the verdict is yes or again')
        words = ' '.join(str(words).split())
        if verdict == 'again' and not words: raise SystemExit('again, but what? ask for one sentence, or there is nothing to change')
        mine = by == 'auto'                                                                          # nobody was asked: it never counts as their yes
        self.note(page=page, round=self.round(page), verdict=verdict, who='me' if mine else 'user', by=by, note=words, style=self.mark())
        if verdict == 'yes':
            if not mine: self.memory.approve(f'page {page}', words)
            self._seen(page, 'me' if mine else 'user')
        else: self.memory.refuse(f'page {page}', words)
        return self.last(page)

    def shown(self, id_, what, verdict, words='', by='chat', files=()):
        """What the user said of one thing that was shown: its sheets, its grey model, or the finished one. by 'auto': nobody was asked. files: what is kept for the end."""
        if not self.row(id_): raise SystemExit(f'{id_} is not in plan.json')
        if what not in SHOWN or verdict not in ('yes', 'again'): raise SystemExit('show sheets|clay|done, and the verdict is yes or again')
        words = ' '.join(str(words).split())
        if verdict == 'again' and not words: raise SystemExit('again, but what? ask for one sentence, or there is nothing to change')
        who = 'me' if by == 'auto' else 'user'
        self.note(thing=id_, show=what, verdict=verdict, who=who, by=by, note=words, **({'files': [[str(p), n] for p, n in files]} if files else {}))
        have = [*self.steps(id_), *self.more_sheets(id_)]
        if what == 'sheets': steps = [s for s in have if (self.at / 'things' / id_ / 'sheets' / f'{s}.png').exists()]
        else: steps = [s for s in SHOWN[what] if s in have]
        if verdict == 'yes':
            if who == 'user': self.memory.approve(id_, f'{what}: {words or "yes"}')
            for s in steps: self.note(id=id_, step=s, verdict='pass', who=who, note=f'shown: {what}' if who == 'user' else f'automatic: {what}')
        else:
            self.memory.refuse(id_, f'{what}: {words}')
            for s in ([steps[-1]] if what == 'done' and steps else steps[:1]): self.note(id=id_, step=s, verdict='redo', who='user', note=words)

    def showings(self): return [e for e in self.log() if 'show' in e]

    def unseen(self):
        """What was finished without asking and the user has not seen yet: {id: its last showing}."""
        last = {e['thing']: e for e in self.showings() if e.get('thing')}
        return {i: e for i, e in last.items() if e['show'] == 'done' and e['verdict'] == 'yes' and e.get('by') == 'auto' and self.row(i)}

    def _one_thing(self, shows):
        """What comes next by the quick way: it goes by what was shown, not by the two pages of a whole game."""
        e = shows[-1]; i, what = e['thing'], e['show']
        if e['verdict'] == 'again': return 'remake', f'{i}: make its {what} again with the rule, and show it: forge.py show {what} {i}'
        row = self.row(i); lack = [s for s in sheets_for(row) if not any((self.at / 'things' / i / 'sheets' / f'{s}{x}').exists() for x in ('.png', '.jpg', '.webp')) and self.last_steps().get((i, s), {}).get('verdict') != 'skip'] if row and row['kind'] in ('person', 'creature') else []
        first = f'its other pictures come first, painted from the accepted one: {", ".join(lack)} (forge.py orders {i}, or paint; what this one does not need is left out). Then ' if lack else ''
        if what == 'sheets': return 'model', f'{i}: {first}build it in grey, moving, and show it: forge.py show clay {i}'
        if what == 'clay' and self.style.get('family') in ('cel', 'toon', 'lowpoly'): return 'paint', f'{i}: give it its flat colours and its line, in build.py, one tone for each piece; no relief, and a painter only for marks and patterns. Then show it: forge.py show done {i} (the yes was to the grey, not to the colours)'
        if what == 'clay': return 'paint', f'{i}: give it its colour and show it: forge.py show done {i} (the yes was to the grey, not to the paint)'
        latest = {x['thing']: x for x in shows}; left = next((t['id'] for t in self.plan['things'] if (latest.get(t['id'], {}).get('show'), latest.get(t['id'], {}).get('verdict')) != ('done', 'yes')), None)
        if left in latest: return self._one_thing([latest[left]])
        if left and all(self.last_steps().get((left, s), {}).get('verdict') in DONE for s in self.steps(left)[:1]): return 'model', f'{left}: build it in grey, moving, and show it: forge.py show clay {left}'
        if left: return 'sheets', f'{left}: its pictures, then forge.py show sheets {left}'
        if self.unseen(): return 'all', 'everything is made: show it all in one window, once: forge.py show all'
        return 'finished', 'what was made is accepted; put it in the game if it is not there yet (references/improve.md, "Replace in place")'

    def _seen(self, page, who='user'):
        """A yes also closes the steps that were on that page, so that nobody makes them twice: the sheets, and later the pieces of the trial."""
        if page == 'idea': rows = [(t['id'], f.stem) for t in self.samples() for f in self.sheets_shown(t)]
        else:
            p = self.at / 'pages' / 'trial.json'
            ids = [x.get('thing') for x in (_json(p) if p.exists() else {}).get('pieces', ())]
            rows = [(i, s) for i in ids if self.row(i) for s in ('clay', 'poses', 'hair', 'paint', 'bones')]
        for i, s in rows:
            if s in self.steps(i): self.note(id=i, step=s, verdict='pass', who=who, note=f'on the page {page}')

    def last(self, page): return next((e for e in reversed(self.log()) if e.get('page') == page), None)

    def round(self, page): return 1 + sum(e.get('page') == page and e['verdict'] == 'again' for e in self.log())

    def approved(self, page): return (self.last(page) or {}).get('verdict') == 'yes'

    def mark(self):
        """A short mark of what the style says: a yes was given to this style and to no other."""
        return hashlib.sha256(json.dumps({k: v for k, v in self.style.items() if k not in ('sources', 'language')}, sort_keys=True).encode()).hexdigest()[:10]

    # --- where it stands ----------------------------------------------------------------------------------------------------
    def last_steps(self): return {(e['id'], e['step']): e for e in self.log() if 'id' in e}

    def status(self):
        last, lines = self.last_steps(), []; seen = {e['thing']: (e['show'], e.get('verdict')) for e in self.showings() if e.get('thing')}
        for t in self.plan['things']:
            row, nxt = [], None
            for s in self.steps(t['id']):
                e = last.get((t['id'], s))
                done = e and e['verdict'] in DONE
                row.append(('-' if done and e['verdict'] == 'skip' else '+' if done and e['who'] == 'user' else 'o' if done else 'x' if e else '.') + s)
                if not done and nxt is None: nxt = s
            if seen.get(t['id']) == ('done', 'yes'): nxt = None                       # its three showings were accepted: what was not needed is not asked for
            lines.append(f"{t['id']:<18} {t['kind']:<9} {' '.join(row)}   next: {nxt or 'finished'}")
        if not lines: lines = ['the plan has no things yet']
        lines += ['', '+ approved by the user   o passed my own review   - left out, with a reason   x sent back   . not begun', '']
        said = {}
        for e in self.showings(): said.setdefault(e['thing'], {})[e['show']] = e['verdict']
        lines += [f"shown  {i:<12} " + ', '.join(f'{k} {v}' for k, v in d.items()) for i, d in said.items()]
        for p in PAGES if not said or any(self.last(p) for p in PAGES) else ():
            e = self.last(p)
            lines.append(f'page {p:<6} ' + ('not answered yet' if not e else f"{e['verdict']} ({e['when']}, round {e['round']})" + (f": {e['note']}" if e['note'] else '')))
        code, words = self.next()
        return lines + ['', told_auto(self.at), f'NEXT [{code}] {words}']

    def samples(self): return [t for t in self.plan['things'] if t.get('sample')]

    def sheet_of(self, t):
        """The sheet that shows a thing best, if it is there already."""
        here = self.at / 'things' / t['id'] / 'sheets'
        return next((here / f'{s}{x}' for s in FIRST_SHEET.get(t['kind'], ()) for x in ('.png', '.jpg', '.webp') if (here / f'{s}{x}').exists()), None)

    def first_sheets(self, t):
        """What page 1 needs of a sample: its first sheet, and for a realistic person the head too, because there the face decides."""
        face = t['kind'] == 'person' and self.style.get('family') == 'realistic' and 'head' in sheets_for(t)
        return FIRST_SHEET.get(t['kind'], ()) + (('head',) if face else ())

    def sheets_shown(self, t):
        """The sheets of a sample that go on page 1: the first one, and the head whenever it is painted."""
        here = self.at / 'things' / t['id'] / 'sheets'; first = self.sheet_of(t) if t['kind'] in FIRST_SHEET else None
        head = next((here / f'head{x}' for x in ('.png', '.jpg', '.webp') if (here / f'head{x}').exists()), None)
        return [f for f in (first, head) if f]

    def next(self, whole=False):
        """The one thing to do now: (a short code, a sentence). This is how a session that begins another day knows where it is. whole: of a whole game, whatever was shown by itself."""
        if self.memory.rows['open']: return 'learn', 'the user sent something back: write the rule that comes out of it (forge.py learn), make it again, show it again'
        shows = self.showings()
        if shows and not whole and not self.last('idea'): return self._one_thing(shows)
        lack = style_lacks(self.style)
        if lack: return 'style', 'style.json lacks: ' + ', '.join(lack)
        if not self.plan['things']: return 'plan', 'write in plan.json everything that will be made'
        kinds = {t['kind'] for t in self.plan['things']}
        bare = [k for k in ('person', 'creature', 'object', 'place') if k in kinds and not any(t['kind'] == k for t in self.samples())]
        if bare: return 'samples', 'mark with "sample": true one thing of each kind for the first page: ' + ', '.join(bare)
        if not self.approved('idea'):
            if not (self.at / 'painter.json').exists(): return 'painter', 'see who can paint (forge.py painters) and write down what was agreed (forge.py painter)'
            todo = [t['id'] for t in self.samples() if t['kind'] in FIRST_SHEET and not self.sheet_of(t)]
            if todo: return 'sheets', 'paint the first sheet of: ' + ', '.join(todo)
            todo = [t['id'] for t in self.samples() if 'head' in self.first_sheets(t) and not any(f.stem == 'head' for f in self.sheets_shown(t))]
            if todo: return 'sheets', 'in a realistic game the face decides: paint the head sheet of: ' + ', '.join(todo)
            return 'idea', 'show the general idea and wait for the answer: forge.py show idea'
        said = self.last('idea').get('style')
        if said and said != self.mark() and not self.approved('trial'): return 'changed', 'style.json has changed since the general idea was approved: put it back, or show that page again'
        if {'person', 'creature'} & kinds and not self.plan['bank'].get('file'): return 'bones', 'choose the bones (forge.py bone-ways) and write them in plan.json, "bank"'
        if not self.approved('trial'):
            if not (self.at / 'pages' / 'trial.json').exists(): return 'trial', 'finish one or two pieces for real, with bones and three or four movements, and describe them in pages/trial.json'
            return 'show', 'show the cheap trial and wait for the answer: forge.py show trial'
        last = self.last_steps()
        for t in self.plan['things']:
            s = next((s for s in self.steps(t['id']) if last.get((t['id'], s), {}).get('verdict') not in DONE), None)
            if s: return 'make', f"{t['id']}: {s}. No more stops: on with the whole list, in batches, criticising each piece and keeping the gallery up to date"
        if self.unseen(): return 'all', 'everything is made: show it all in one window, once: forge.py show all'
        return 'finished', 'everything in the plan has passed'

    def may_paint(self, id_):
        """Before the first yes only the samples are painted: what is refused must have cost little."""
        self.memory.waiting()
        t = self.row(id_)
        if not t: raise SystemExit(f'{id_} is not in plan.json')
        if not t.get('sample') and not self.approved('idea'):
            raise SystemExit(f'{id_} is not one of the samples, and the general idea has no yes yet: show it first (forge.py show idea), or mark it "sample": true')


def _json(path):
    try: return json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e: raise SystemExit(f'{path} is not good JSON: {e}')


def style_lacks(style):
    """What a style must say before anything is ordered from it. Returns the names of what is missing or wrong."""
    bad = [k for k in ('game', 'genre', 'look', 'family', 'light', 'materials', 'camera', 'engine') if not str(style.get(k) or '').strip() or '|' in str(style.get(k))]
    tones = style.get('palette') or {}
    if len(tones) < 4: bad.append('palette (four named colours at least)')
    bad += [f'palette.{k} (#rrggbb)' for k, v in tones.items() if not re.fullmatch(r'#[0-9a-fA-F]{6}', str(v))]
    if not style.get('never'): bad.append('never (what this game must not look like)')
    b = style.get('budget') or {}
    if style.get('kind') == '2D':
        if not b.get('figure'): bad.append('budget.figure (dots that a figure is high)')
    elif not b.get('person'): bad.append('budget.person (faces)')
    return bad


def brief(forge, id_, step, skill):
    """What a helper agent is told: one step of one thing, and everything it must obey. It knows nothing else, and that is enough."""
    from .sheet import style_text
    t = forge.row(id_)
    if not t: raise SystemExit(f'{id_} is not in plan.json')
    if step not in forge.steps(id_): raise SystemExit(f'{id_} has no step {step!r}: ' + ', '.join(forge.steps(id_)))
    b = forge.style.get('budget') or {}
    most = b.get({'object': 'weapon', 'outfit': 'person'}.get(t['kind'], t['kind']))
    here = forge.at / 'things' / id_
    return '\n'.join(x for x in [
        f"One step of one thing of the game {forge.style['game']}: the {step} of {t.get('name') or id_} ({t['kind']}, {t.get('level', 'cast')}).",
        f"Work only in {here.resolve()}. Read its thing.json and its sheets first, then {Path(skill).resolve() / 'SKILL.md'} and the reference it names for this step.",
        style_text(forge.style), forge.memory.order(id_, t['kind'], step),
        f'At most {most} faces, pictures of {b.get("picture", 1024)} pixels at most.' if most else '',
        'The measure is the sheet. Turn against your own work as references/review.md says: the three worst faults, only those corrected, three rounds at most.',
        'Do not spend money or credits, do not download, do not sign in anywhere, do not publish, do not start other agents. If the step needs any of it, stop and say so.',
        'Give back: what you made and where, its faces and weight, the faults you still see, and what you did not check.'] if x)


# --- how much work it is ------------------------------------------------------------------------------------------------------------
def sheets_for(t):
    """The sheets that a thing of this kind and level of care needs."""
    if 'sheets' in t: return list(t['sheets'])
    level = t.get('level', 'cast')
    return {
        'person': {'hero': ['turnaround', 'head', 'attitudes', 'legs', 'hands'] + (['faces'] if t.get('faces') else []), 'cast': ['turnaround', 'head', 'attitudes', 'legs', 'hands'], 'crowd': ['crowd']},
        'outfit': {'hero': ['turnaround', 'pieces'], 'cast': ['turnaround', 'pieces'], 'crowd': ['pieces']},
        'creature': {'hero': ['creature', 'attitudes', 'head', 'pieces'], 'cast': ['creature', 'attitudes'], 'crowd': ['creature']},
        'object': {'hero': ['object', 'pieces'], 'cast': ['object'], 'crowd': ['object']},
        'place': {'hero': ['place', 'kit'], 'cast': ['place', 'kit'], 'crowd': ['place']},
        'hud': {'hero': ['hud', 'hudkit', 'icons'], 'cast': ['hud', 'hudkit', 'icons'], 'crowd': ['icons']},
        'skill': {'hero': ['effect'], 'cast': [], 'crowd': []},
        'music': {},
    }[t['kind']].get(level, [])


def cost(forge, batch=6):
    """
    What is about to be spent, before spending it: pieces, pictures still to be painted, models, batches. The reserve is for sheets that
    have to be ordered twice. Nobody knows from here what a service charges or how fast a quota goes: that is said, not guessed.
    """
    things, log = forge.plan['things'], forge.last_steps()
    here = lambda t, s: any((forge.at / 'things' / t['id'] / 'sheets' / f'{s}{x}').exists() for x in ('.png', '.jpg', '.webp'))
    wanted = [(t['id'], s) for t in things for s in sheets_for(t)]
    todo = [(i, s) for i, s in wanted if not here(forge.row(i), s)]
    models = [t for t in things if t['kind'] in ('person', 'outfit', 'creature', 'object', 'place') and log.get((t['id'], 'game'), {}).get('verdict') not in DONE]
    reserve = math.ceil(len(todo) * .3)
    by = {}
    for t in things: by[t['kind']] = by.get(t['kind'], 0) + 1
    return {'pieces': len(things), 'by_kind': by, 'pictures': len(wanted), 'pictures_left': len(todo), 'reserve': reserve, 'models_left': len(models),
            'batches': math.ceil(len(models) / batch), 'batch': batch, 'helpers': int((forge.style.get('rules') or {}).get('helpers', 0)), 'todo': todo}


def to_paint(forge, ids=()):
    """The sheets still to be painted that may be painted now: before the first yes, only the first sheets of each sample."""
    may = lambda i, s: forge.approved('idea') or forge.row(i).get('sample') and s in forge.first_sheets(forge.row(i)) and (s != 'head' or forge.sheet_of(forge.row(i)))   # a head is painted from a body already looked at
    over = [(t['id'], f.stem) for t in forge.plan['things'] for f in sorted((forge.at / 'things' / t['id'] / 'clay').glob('*.png')) if f.stem in (forge.thing(t['id']).get('over') or {}) and not (forge.at / 'things' / t['id'] / 'sheets' / f.name).exists()]      # clay that waits to be painted over
    return [(i, s) for i, s in cost(forge)['todo'] + over if (i in ids if ids else may(i, s))]


# --- skills -------------------------------------------------------------------------------------------------------------------------
CARD = ('id', 'who', 'idea', 'element', 'mood', 'motion', 'shape', 'palette', 'objects', 'clip', 'beats', 'warning', 'impact', 'mark', 'sound')


def skills(cards, least_warning=.45):
    """
    Every skill must be told from the others by its outline, its movement and its sound before its colour. Lists what a card lacks and
    the pairs that are one skill repainted.
    """
    lines, fine = [], True
    for c in cards:
        lack = [k for k in CARD if not c.get(k)]
        if lack: fine = False; lines.append(f"  LOOK {c.get('id', '?')}: lacks {', '.join(lack)}")
        b = c.get('beats', {})
        if c.get('foe') and b.get('windup', 0) + b.get('charge', 0) < least_warning:
            fine = False; lines.append(f"  LOOK {c['id']}: it warns for {b.get('windup', 0) + b.get('charge', 0):.2f} s; nobody dodges in less than {least_warning} s")
        if b and b.get('after', 0) < .3: lines.append(f"  note {c['id']}: nothing is left behind (after {b.get('after', 0)} s): a blow that leaves no trace weighs little")
    for i, a in enumerate(cards):
        for b in cards[i + 1:]:
            same = [k for k in ('element', 'motion', 'shape', 'clip', 'mark') if a.get(k) and a.get(k) == b.get(k)]
            if set(a.get('objects') or ()) & set(b.get('objects') or ()): same.append('objects')
            if a.get('palette') and b.get('palette') and _near(a['palette'], b['palette']): same.append('palette')
            if len(same) >= 4 or {'shape', 'motion', 'clip'} <= set(same):
                fine = False; lines.append(f"  LOOK {a['id']} and {b['id']} are one skill repainted: same {', '.join(same)}")
    return ([f'{len(cards)} skills'] + lines + (['  ok   each has its own outline, movement and sound'] if fine else [])), fine


def _near(a, b):
    d = [min(math.dist(rgb(x), rgb(y)) for y in b) for x in a]
    return sum(d) / len(d) < .12


# --- places -------------------------------------------------------------------------------------------------------------------------
MEANS = {'#': 'wall', '.': 'floor', 'S': 'start', 'E': 'goal', 'A': 'fight', '~': 'water', 'D': 'door', '^': 'up', 'v': 'down', ' ': 'void'}


def _grid(level):
    means = {**MEANS, **level.get('legend', {})}
    floors = {int(k): v for k, v in level['floors'].items()}
    return {(f, x, y): means.get(ch, 'prop:' + ch) for f, rows in floors.items() for y, r in enumerate(rows) for x, ch in enumerate(r)}, floors


def place(level):
    """
    Whether a map drawn in letters can be played: everything is reached from the start, paths are wide enough, fights have room, and no
    wall hides the character from the game's camera. North is up; the camera looks from the south unless told otherwise.
    """
    grid, floors = _grid(level)
    cell, person = level.get('cell', 2), level.get('person', 1.8)
    walk = {k for k, v in grid.items() if v in ('floor', 'start', 'goal', 'fight', 'door', 'up', 'down')}
    starts = [k for k, v in grid.items() if v == 'start']
    lines, fine = [f'{len(floors)} floor(s), {len(walk) * cell * cell:.0f} m2 to walk on'], True
    if not starts: return lines + ['  LOOK there is no start (S)'], False
    seen, todo = set(starts), deque(starts)
    while todo:
        f, x, y = k = todo.popleft()
        near = [(f, x + 1, y), (f, x - 1, y), (f, x, y + 1), (f, x, y - 1)]
        if grid[k] == 'up': near.append((f + 1, x, y))
        if grid[k] == 'down': near.append((f - 1, x, y))
        for n in near:
            if n in walk and n not in seen: seen.add(n); todo.append(n)
    lost = walk - seen
    if lost:
        fine = False
        f, x, y = min(lost)
        lines.append(f'  LOOK {len(lost)} cells cannot be reached (the first: floor {f}, column {x}, row {y})')
    else: lines.append('  ok   everything can be reached')
    need = math.ceil(level.get('path', 2) / cell)
    if need > 1:
        thin = [k for k in seen if grid[k] != 'door' and not any(all((k[0], k[1] - i + a, k[2] - j + b) in walk for a in range(need) for b in range(need)) for i in range(need) for j in range(need))]
        ok = not thin; fine &= ok
        lines.append(f'  {"ok  " if ok else "LOOK"} {len(thin)} cells are in passages narrower than {level.get("path", 2)} m' + (f' (the first: {min(thin)})' if thin else ''))
    room = level.get('fight_room', 8)
    for k in [k for k in seen if grid[k] == 'fight']:
        r = 0
        while r < 60 and all((k[0], k[1] + dx, k[2] + dy) in walk for dx in range(-r - 1, r + 2) for dy in range(-r - 1, r + 2) if math.hypot(dx, dy) <= r + 1): r += 1
        ok = (r + .5) * cell >= room; fine &= ok
        lines.append(f'  {"ok  " if ok else "LOOK"} the fight at {k} has {(r + .5) * cell:.0f} m of clear ground round it (wanted {room})')
    pitch, tall = level.get('camera_pitch'), level.get('wall', 3)
    if pitch:
        hidden = [k for k in seen if grid.get((k[0], k[1], k[2] + 1)) == 'wall' and tall - cell / 2 * math.tan(math.radians(pitch)) > person * .6]
        ok = not hidden; fine &= ok
        lines.append(f'  {"ok  " if ok else "LOOK"} walls of {tall} m hide the character in {len(hidden)} cells' + ('' if ok else ': lower the southern walls, cut them, or let the camera come in'))
    return lines, fine


def blocks(level, kit=None):
    """The map in grey blocks at its true size, to walk through before anything is dressed. kit = {letter or meaning: fn(x, y, z, cell) -> Part}."""
    grid, floors = _grid(level)
    cell, tall, storey = level.get('cell', 2), level.get('wall', 3), level.get('storey', level.get('wall', 3) + .4)
    wide, deep = max(len(r) for rows in floors.values() for r in rows), max(len(rows) for rows in floors.values())
    kit, out = kit or {}, {}
    for (f, x, y), what in sorted(grid.items()):
        px, pz, py = (x - (wide - 1) / 2) * cell, (y - (deep - 1) / 2) * cell, f * storey
        made = kit.get(what)
        if made: p = made(px, py, pz, cell)
        elif what == 'void': continue
        elif what == 'wall': p = box('wall', cell, tall, cell, (px, py + tall / 2, pz), .04, '#8b857c')
        elif what == 'water': p = box('water', cell, .1, cell, (px, py - .35, pz), 0, '#3b5a66')
        elif what.startswith('prop:'): p = join('prop', box('prop', cell, .2, cell, (px, py - .1, pz), 0, '#a39c90'), box('prop', cell * .6, 1, cell * .6, (px, py + .5, pz), .05, '#7d6a55'))
        else: p = box('floor', cell, .2, cell, (px, py - .1, pz), 0, {'start': '#7fae7a', 'goal': '#c9a35a', 'fight': '#a4574c', 'door': '#7a5a3c', 'up': '#b9b2c8', 'down': '#8f88a0'}.get(what, '#a39c90'))
        out.setdefault(f'{p.name}_{f}', []).append(p)
    return [join(n, *ps) if len(ps) > 1 else ps[0].copy(n) for n, ps in out.items()]
