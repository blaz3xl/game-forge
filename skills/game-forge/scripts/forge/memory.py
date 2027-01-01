"""
What this game has taught, in forge/memory.md: a file that people read and mend by hand, and that goes inside every order.

Each line is "- [where it holds] what". Where: all, a kind (person, creature, object, place, hud, skill, music), a sheet (head, faces...), one thing by its id, or one sheet
of one thing (keeper.head). Several with commas. A rule for a thing goes into ALL its sheets: what is about its clothes belongs to keeper.turnaround.
What the user sends back waits under "Still to learn", in their own words, until the rule that comes out of it is written: an order made
before that would repeat the fault.
"""
import re
import time
from pathlib import Path

HEADS = {
    'rules': 'Rules',
    'approved': 'Approved',
    'refused': 'Refused',
    'open': 'Still to learn',
}
ABOUT = {
    'rules': 'Obeyed by every order and every piece. Write here by hand whatever you want.',
    'approved': 'What the user said yes to. It only changes with their word.',
    'refused': 'What was sent back, and the rule it left. It does not come back under another name.',
    'open': 'Sent back, in the user\'s own words. Nothing more is painted until each has its rule: forge.py learn WHERE "the rule"',
}
LINE = re.compile(r'^- \[([^\]]+)\] (.+)$')


class Memory:
    def __init__(self, folder):
        self.at = Path(folder) / 'memory.md'
        self.rows = {k: [] for k in HEADS}
        if self.at.exists(): self._read()

    def _read(self):
        part = None
        for line in self.at.read_text(encoding='utf-8').splitlines():
            if line.startswith('## '):
                part = next((k for k, h in HEADS.items() if line[3:].strip().lower() == h.lower()), None)
                continue
            m = LINE.match(line.strip())
            if part and m: self.rows[part].append((m[1].strip(), m[2].strip()))

    def save(self):
        out = ['# What this game has taught', '', 'Read before every order and every piece. One line each: where it holds, in brackets, and what.', '']
        for k, head in HEADS.items():
            out += [f'## {head}', '', ABOUT[k], '', *(f'- [{a}] {b}' for a, b in self.rows[k]), '']
        self.at.parent.mkdir(parents=True, exist_ok=True)
        self.at.write_text('\n'.join(out), encoding='utf-8')

    def _put(self, part, where, what):
        row = (_flat(where).strip('[]') or 'all', _flat(what))
        if row not in self.rows[part]: self.rows[part].append(row); self.save()

    def approve(self, where, words=''): self._put('approved', where, f'{_quoted(words) or "yes"} ({_today()})')

    def refuse(self, where, words): self._put('open', where, f'{_quoted(words) or "no reason given: ask for it"} ({_today()})')

    def learn(self, where, rule, number=None):
        """
        A rule, and the refusals it answers: all that are open, or the one with that number (from 1). Returns how many it closed.
        """
        if not rule.strip(): raise SystemExit('the rule is empty')
        some = self.rows['open'] if number is None else self.rows['open'][number - 1:number]
        if number is not None and not some: raise SystemExit(f'there is no refusal number {number}: {len(self.rows["open"])} are open')
        for w, words in list(some):
            self.rows['refused'].append((w, f'{words} -> {_flat(rule)}'))
            self.rows['open'].remove((w, words))
        self._put('rules', where, rule)
        self.save()
        return len(some)

    def rules(self, *where):
        """The rules that hold for all and for any of these places (a kind, a sheet, an id)."""
        want = {'all', *(w.lower() for w in where if w)}
        if len(where) > 1: want.add(f'{where[0]}.{where[-1]}'.lower())                # the first is the thing, the last the sheet
        return [what for w, what in self.rows['rules'] if {x.strip().lower() for x in w.split(',')} & want]

    def order(self, *where):
        """The same, as one paragraph for a painter or a helper."""
        got = self.rules(*where)
        return 'LEARNED IN THIS GAME, obey every point: ' + ' '.join(f'{i}) {x.rstrip(".")}.' for i, x in enumerate(got, 1)) if got else ''

    def waiting(self):
        """Stops whoever wants to go on over a refusal that has taught nothing yet."""
        if self.rows['open']:
            raise SystemExit('sent back and not learned yet:\n' + '\n'.join(f'  {i}. [{w}] {x}' for i, (w, x) in enumerate(self.rows['open'], 1))
                             + '\nWrite first the rule that comes out of it, so that it does not happen again:\n  forge.py learn WHERE "the rule, one sentence a painter would understand"')


def _flat(x): return ' '.join(str(x).split())


def _quoted(x): return f'«{_flat(x)}»' if str(x).strip() else ''


def _today(): return time.strftime('%Y-%m-%d')
