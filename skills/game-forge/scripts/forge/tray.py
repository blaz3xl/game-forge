"""
The tray: one permission for a whole session. It joins the user's browser once (they press Allow once), says OPEN, and paints whatever
order is left for it in forge/tray until its hours are over or it is stopped. An order is <thing>.<sheet>.json there, its words and its
references; it is painted while the picture of that sheet is not there. The painters agreed relieve one another as in paint.
It drives the browser with browser.py and nothing else: the same tabs, the same chats, the same refusals.
"""
import json
import subprocess
import threading
import time
from pathlib import Path

from . import browser, painters, sheet

HOURS = 14                          # at most
BEAT, STALE = 5, 30                 # it says it is there so often; silent for so long, it is not


def _box(forge): return forge.at / 'tray'
def _picture(forge, id_, sheet_): return painters.home(forge, id_, sheet_)


def is_open(forge):
    try: return time.time() - (_box(forge) / 'open').stat().st_mtime < STALE
    except OSError: return False


def leave(forge, id_, sheet_, text, refs):
    """Leaves an order ready. The sheet that was there is set aside first, so that it is painted anew."""
    box, out = _box(forge), _picture(forge, id_, sheet_)
    box.mkdir(parents=True, exist_ok=True)
    old = sheet.put_aside(out)
    row = {'text': text, 'refs': [str((old if old and Path(r).resolve() == out.resolve() else Path(r)).resolve()) for r in refs]}
    part = box / f'.{id_}.{sheet_}.part'
    part.write_text(json.dumps(row, ensure_ascii=False), encoding='utf-8'); part.replace(box / f'{id_}.{sheet_}.json')


def first(forge, names=None):
    """What is most needed is painted before the rest: names of things, or THING.SHEET, in their order. It is read at each turn, so it may be changed while the tray is open. Without names, those that are written."""
    f = _box(forge) / 'FIRST'
    if names is not None: f.parent.mkdir(parents=True, exist_ok=True); f.write_text('\n'.join(names) + '\n', encoding='utf-8')
    try: return f.read_text(encoding='utf-8').split()
    except OSError: return []


def stop(forge):
    if not is_open(forge): return False
    (_box(forge) / 'STOP').touch()
    return True


def _waiting(forge):
    """[(file, thing, sheet, what it says)], what is in FIRST before the rest and then the oldest: the orders whose picture is not there and whose references are."""
    out, line = [], first(forge)
    turn = lambda p: min((n for n, x in enumerate(line) if x in (p.stem, p.stem.rpartition('.')[0])), default=len(line))
    for p in sorted(_box(forge).glob('*.json'), key=lambda p: (turn(p), p.stat().st_mtime, p.name)):
        id_, _, sheet_ = p.stem.rpartition('.')
        try: said = p.read_text(encoding='utf-8'); row = json.loads(said)
        except (OSError, ValueError): continue
        if not _picture(forge, id_, sheet_).exists() and all(Path(r).exists() for r in row['refs']): out.append((p, id_, sheet_, said))
    return out


def run(forge, hours, say=print):
    """Returns (how many were painted, the orders still waiting)."""
    if not 0 < hours <= HOURS: raise SystemExit(f'--hours is more than 0 and at most {HOURS}')
    if is_open(forge): raise SystemExit('a tray is open already: forge.py tray --stop closes it')
    rows = painters.able(forge)
    web = [h for h in rows if h['way'] == 'browser']
    if not web: raise SystemExit('the tray is for the browser as painter, in the mode debug, with the yes given here: forge.py painter browser ... (Codex alone needs no Allow: forge.py paint)')
    b, where = browser.join(web[0].get('browser', ''), say)
    box = _box(forge); box.mkdir(parents=True, exist_ok=True); (box / 'STOP').unlink(missing_ok=True); (box / 'open').touch()
    closing = threading.Event()

    def heart():
        while not closing.wait(BEAT): (box / 'open').touch()
    threading.Thread(target=heart, daemon=True).start()
    end, done, failed, bad, gone, said, last = time.time() + hours * 3600, 0, {}, {}, set(), '', ''
    try:
        say(painters.told_line(forge, 'open', hour=painters.hour(end)))
        while time.time() < end and not (box / 'STOP').exists():
            alive = [h for h in rows if painters.label(h) not in gone]
            if not alive: say('no painter is left that can go on'); break
            tries = lambda j: failed.get((j[0], j[0].stat().st_mtime_ns), 0)
            job = next((j for n in (0, 1) for j in _waiting(forge) if tries(j) == n), None)                       # what failed once goes again, after the rest
            how = painters.free(forge, alive) if job else None
            if job and not how and said != (line := painters.nothing(forge, alive)): said = line; say(line)      # once, not at every look
            if not how: time.sleep(browser.WAIT['beat']); continue
            name = painters.label(how)
            if last and last != name: say(painters.told_line(forge, 'goes', name=painters.NAMES[name]))
            last, said = name, ''
            p, id_, sheet_, words = job; row = json.loads(words); out = _picture(forge, id_, sheet_)
            try:
                if how['way'] == 'codex':
                    got = sheet.paint(row['text'] + '\n\n' + sheet.END, out, row['refs'])
                    if got.startswith(painters.NO_QUOTA): say(got); painters.rest(forge, name, got[len(painters.NO_QUOTA):]); continue
                    if not got.startswith('painted'): raise browser.Lost('the picture', got)
                else:
                    b.normal = normal = browser.normal_chats(how)
                    data = browser.Hand(b, name, say, normal, browser.Chat(forge, name) if normal else None).paint(browser.ASK + row['text'], row['refs'])
                    part = box / '.picture.part'; part.write_bytes(data); painters.take(forge, part, id_, sheet_); part.unlink()
                out.with_suffix('.order.txt').write_text(row['text'], encoding='utf-8')
                done, bad[name] = done + 1, 0
                if p.read_text(encoding='utf-8') == words: p.unlink()
                else: sheet.put_aside(out)                                          # rewritten meanwhile: that picture is of the old words
                say(f'painted: {out}')
            except browser.Limit as e:
                painters.rest(forge, name, str(e)); say(f'{painters.NAMES[name]} has no more pictures for now: «{e}»')
            except browser.Stop as e: gone.add(name); say(f'LOOK {painters.NAMES[name]} stops here: {e}')
            except (browser.Lost, browser.Moved, SystemExit, OSError, subprocess.TimeoutExpired) as e:
                key = (p, p.stat().st_mtime_ns); once = key not in failed; failed[key] = 1 if once and not isinstance(e, SystemExit) else 2   # what has no place would be painted again for nothing
                if once: bad[name] = bad.get(name, 0) + 1                                                          # one hard order does not put a painter aside
                if how['way'] == 'browser': browser.note(forge, name, where, getattr(e, 'step', type(e).__name__))
                say(f'  LOOK {id_} {sheet_}: {e}. {"It is tried once more, after the rest" if failed[key] == 1 else "It is tried again if its order is written again"}')
                if once and bad[name] == 2: gone.add(name); say(f'LOOK two in a row failed with {painters.NAMES[name]}: it is left aside')
    finally:
        closing.set(); b.close()
        for f in ('open', 'STOP'): (box / f).unlink(missing_ok=True)
    left = [f'{i} {s}' for _, i, s, _ in _waiting(forge)]
    say(painters.told_line(forge, 'closed', done=done, left=len(left)))
    return done, left
