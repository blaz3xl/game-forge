"""
Sounds. First the motion is told second by second; then each sound is found, ordered or made here out of noise and tones; then the
long take is cut at its silences and every cut gets the name of its moment. Everything is a mono .wav of 44,100 Hz.
"""
import array
import json
import math
import random
import wave
from pathlib import Path

RATE = 44100


def read(path):
    with wave.open(str(path)) as w:
        n, many, wide, rate = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
        raw = w.readframes(n)
    if wide == 2: s = array.array('h', raw); top = 32768.
    elif wide == 3: s = [int.from_bytes(raw[i:i + 3], 'little', signed=True) for i in range(0, len(raw), 3)]; top = 8388608.
    elif wide == 1: s = [b - 128 for b in raw]; top = 128.
    else: raise SystemExit(f'{path}: {wide * 8} bits are not read; turn it into 16 bits')
    mono = [sum(s[i:i + many]) / many / top for i in range(0, len(s), many)]
    if rate != RATE:
        k = rate / RATE
        mono = [mono[min(len(mono) - 1, int(i * k))] + (mono[min(len(mono) - 1, int(i * k) + 1)] - mono[min(len(mono) - 1, int(i * k))]) * (i * k % 1) for i in range(int(len(mono) / k))]
    return mono


def write(path, s):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(array.array('h', (int(max(-1., min(1., x)) * 32767) for x in s)).tobytes())
    return path


# --- telling ------------------------------------------------------------------------------------------------------------------------
def tell(plan, spaced=True):
    """
    The take in English, moment by moment: what is seen, which effect comes, what must be heard. Spaced: every sound is set apart from
    the next by a silence, so that a generator's long take can be cut without a knife going through a tail.
    """
    gap, at, rows, marks = plan.get('gap', .7), 0., [], []
    for c in sorted(plan['cues'], key=lambda c: c['at']):
        n = c.get('for', .5)
        start = at if spaced else c['at']
        rows.append(f"{start:.2f}-{start + n:.2f} s | {c['sound']}." + (f" (On screen: {c['seen']}" + (f"; {c['effect']}" if c.get('effect') else '') + '.)' if c.get('seen') else ''))
        marks.append({'id': c['id'], 'from': round(start, 3), 'to': round(start + n, 3), 'plays_at': c['at']})
        if spaced: rows.append(f'{start + n:.2f}-{start + n + gap:.2f} s | complete silence.')
        at = start + n + gap
    head = (f"Sound effects for a {plan.get('genre', 'video game')}, one dry mono take of {at:.1f} seconds. {plan.get('world', '')} "
            'No music, no voice unless asked, no ambience, no reverb tail longer than its moment, nothing over the silences.').replace('  ', ' ')
    return head + '\n\n' + '\n'.join(rows), marks


# --- making -------------------------------------------------------------------------------------------------------------------------
def _band(s, lo, hi, q):
    """A band that slides from one pitch to another (state-variable filter)."""
    low = band = 0.
    out, n = [], len(s)
    for i, x in enumerate(s):
        f = 2 * math.sin(math.pi * min(.24, lo * (hi / lo) ** (i / n) / RATE))
        low += f * band
        high = x - low - band / q
        band += f * high
        out.append(band)
    return out


def layer(kind, seconds, seed=1, **o):
    """
    One layer of a sound. kinds: air (a blow through the air, wind, breath: from, to, q) · thump (weight: from, to in Hz) · ring (metal,
    glass, bell: pitch, many, bright) · crack (stone, bone, wood, fire: grains per second, from, to, q) · growl (a throat: pitch,
    from, to, rough) · hum (magic that holds: pitch, wobble) · glitter (magic that breaks: from, to, many) · click.
    """
    r, n = random.Random(seed), max(1, int(seconds * RATE))
    if kind == 'air': s = [x * 1.6 for x in _band([r.uniform(-1, 1) for _ in range(n)], o.get('from', 500), o.get('to', 1800), o.get('q', 1.6))]
    elif kind == 'thump':
        s, ph, a, b = [], 0., o.get('from', 150), o.get('to', 42)
        for i in range(n):
            ph += math.tau * (b + (a - b) * math.exp(-i / RATE * 28)) / RATE
            s.append(math.tanh(1.6 * math.sin(ph)) + .25 * r.uniform(-1, 1) * math.exp(-i / RATE * 160))
    elif kind == 'ring':
        p, many, bright = o.get('pitch', 720), o.get('many', 7), o.get('bright', .6)
        tones = [(p * k * r.uniform(.985, 1.015), bright ** j, r.uniform(0, 6)) for j, k in enumerate((1, 1.47, 2.09, 2.56, 3.39, 4.08, 5.17, 6.3, 7.8)[:many])]
        s = [sum(a * math.sin(math.tau * f * i / RATE + q) * math.exp(-i / RATE * (2.5 + f / 900)) for f, a, q in tones) * .5 for i in range(n)]
    elif kind == 'crack':
        s = [0.] * n
        for _ in range(max(1, int(o.get('grains', 60) * seconds))):
            at, L, a = int(r.random() ** o.get('early', 1.5) * n), r.randint(40, 500), r.uniform(.2, 1)
            for k in range(min(L, n - at)): s[at + k] += a * r.uniform(-1, 1) * math.exp(-5 * k / L)
        s = _band(s, o.get('from', 900), o.get('to', 700), o.get('q', 1.2))
    elif kind == 'growl':
        s, ph, p, rough = [], 0., o.get('pitch', 70), o.get('rough', .5)
        jit = 0.
        for i in range(n):
            jit += (r.uniform(-1, 1) - jit) * .004
            ph += p * (1 + rough * 5 * jit) / RATE
            s.append((2 * (ph % 1) - 1) * (1 - rough * .6 + rough * .6 * math.sin(math.tau * 27 * i / RATE)) + .22 * r.uniform(-1, 1))
        a, b = _band(s, o.get('from', 420), o.get('to', 260), 4), _band(s, o.get('from', 420) * 2.4, o.get('to', 260) * 2.7, 5)
        s = [math.tanh(x + .5 * y) for x, y in zip(a, b)]
    elif kind == 'hum':
        p, wob = o.get('pitch', 110), o.get('wobble', 5)
        s = [sum(math.sin(math.tau * p * k * (1 + .003 * math.sin(math.tau * (wob * .13 + .1 * k) * i / RATE)) * i / RATE + k) / k for k in (1, 2.01, 2.99, 4.02)) * .4 * (.75 + .25 * math.sin(math.tau * wob * i / RATE)) for i in range(n)]
    elif kind == 'glitter':
        s = [0.] * n
        for _ in range(int(o.get('many', 24))):
            at, f = int(r.random() * n * .8), r.uniform(o.get('from', 1800), o.get('to', 5200))
            for k in range(min(n - at, int(.18 * RATE))): s[at + k] += .3 * math.sin(math.tau * f * k / RATE) * math.exp(-k / RATE * 26)
    elif kind == 'click': s = [r.uniform(-1, 1) * math.exp(-i / RATE * 900) for i in range(n)]
    else: raise SystemExit(f'no layer {kind!r}')
    up, down, bend = o.get('in', .004), o.get('out', seconds * .7), o.get('bend', 2.)
    e = []
    for i, x in enumerate(s):
        t = i / RATE
        e.append(x * min(1., t / max(1e-4, up)) * min(1., (seconds - t) / max(1e-4, down)) ** bend * o.get('gain', 1.))
    return e


def make(cue, seed=1):
    """A cue's layers, one over the other: {'kind': 'air', 'at': 0, 'for': .3, ...}."""
    n = max(int(l.get('at', 0) * RATE) + int(l.get('for', cue.get('for', .5)) * RATE) for l in cue['layers']) + 1
    out = [0.] * n
    for i, l in enumerate(cue['layers']):
        o = {k: v for k, v in l.items() if k not in ('kind', 'at', 'for')}
        k = int(l.get('at', 0) * RATE)
        for j, x in enumerate(layer(l['kind'], l.get('for', cue.get('for', .5)), seed * 31 + i, **o)): out[k + j] += x
    return finish(out, cue.get('peak', .8))


def finish(s, peak=.8):
    """Takes the silence off both ends, softens them and brings the loudest point to the same height as every other sound."""
    top = max((abs(x) for x in s), default=0) or 1.
    on = [i for i, x in enumerate(s) if abs(x) > top * .01]
    s = s[max(0, on[0] - 60):on[-1] + 400]
    a, b = 80, min(len(s) // 3, 1400)
    return [x * peak / top * min(1., i / a) * min(1., (len(s) - i) / b) for i, x in enumerate(s)]


# --- cutting ------------------------------------------------------------------------------------------------------------------------
def parts(s, quiet=.02, least_gap=.18, least=.04):
    """The stretches of a take that are not silence, in seconds."""
    w = RATE // 100
    rms = [math.sqrt(sum(x * x for x in s[i:i + w]) / w) for i in range(0, len(s), w)]
    limit = max(rms) * quiet
    out, start, still = [], None, 0
    for i, x in enumerate(rms + [0] * 100):
        if x > limit:
            if start is None: start = i
            still = 0
        elif start is not None:
            still += 1
            if still >= least_gap * 100:
                if (i - still - start) >= least * 100: out.append((max(0, start - 1) / 100, (i - still + 3) / 100))
                start = None
    return out


def cut(path, marks, folder):
    """Cuts a take at its silences and gives every piece the name of its cue. It refuses to guess when the numbers do not match."""
    s = read(path)
    found = parts(s)
    if len(found) != len(marks):
        raise SystemExit(f'{len(found)} sounds were heard and {len(marks)} were asked for: ' + ', '.join(f'{a:.2f}-{b:.2f}' for a, b in found) + '\nask for the take again with longer silences, or join/split by hand with "marks"')
    out = []
    for (a, b), m in zip(found, sorted(marks, key=lambda m: m['from'])):
        p = write(Path(folder) / f"{m['id']}.wav", finish(s[int(a * RATE):int(b * RATE)]))
        out.append((m['id'], round(b - a, 2), str(p)))
    return out


def hear(path):
    """What can be told of a sound without ears: how long, how loud, how low or shrill, whether it clicks or clips."""
    s = read(path)
    n = len(s) or 1
    peak, rms = max(abs(x) for x in s), math.sqrt(sum(x * x for x in s) / n)
    cross = sum(a * b < 0 for a, b in zip(s, s[1:])) / 2 / (n / RATE)
    said = []
    if peak > .99: said.append('it clips')
    if abs(s[0]) > .05 or abs(s[-1]) > .05: said.append('it clicks at an end')
    if rms < .02: said.append('it is hardly heard')
    return {'file': Path(path).name, 'seconds': round(n / RATE, 2), 'peak': round(peak, 2), 'loudness_db': round(20 * math.log10(max(1e-6, rms)), 1), 'pitch_hz': round(cross), 'wrong': said}


def lay(plan, folder, out):
    """The whole scene with every sound at its own moment, to be heard under the film."""
    end = max(c['at'] + c.get('for', .5) for c in plan['cues']) + 1.5
    mix_ = [0.] * int(end * RATE)
    for c in plan['cues']:
        for i, x in enumerate(read(Path(folder) / f"{c['id']}.wav")):
            k = int(c['at'] * RATE) + i
            if k < len(mix_): mix_[k] += x * c.get('gain', .8)
    top = max(abs(x) for x in mix_) or 1
    return write(out, [x * min(1, .89 / top) for x in mix_])
