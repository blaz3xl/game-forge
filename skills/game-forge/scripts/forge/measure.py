"""
Is it the size it should be? A hand two centimetres too long is not seen as "too long": it is felt as a clumsy person. So nobody judges it by eye.
The body against the lengths of a real one, and every piece against the centimetres that were written before modelling it.
"""
import json
from pathlib import Path
from . import look
from .rig import Rig
from .shape import dot, size, sub, unit

# Shares of the height, from joint to joint (Drillis and Contini, 1966, as every book of biomechanics copies them), and how far one may go from them.
BODY = {'hand': (.108, .07), 'upper arm': (.186, .13), 'forearm': (.146, .13), 'thigh': (.245, .10), 'shin': (.246, .10), 'foot': (.152, .18)}
FINGERS = ('index', 'middle', 'ring', 'pinky', 'little', 'finger')
ON_TOP = ('hat', 'cap', 'hood', 'helm', 'hair', 'lock', 'crown', 'horn', 'plume', 'feather')


def _flesh(surfaces, rig):
    """The points of the skin under the bone each one follows most."""
    out = {}
    for s in surfaces:
        for p, ws in zip(s.p, s.skin or ()):
            if ws: out.setdefault(rig.joints[max(ws, key=lambda x: x[1])[0]], []).append(p)
    return out


def _tip(rig, flesh, chain):
    """From the first joint of a chain to the end of its flesh, along its bones: a finger that is bent measures the same as a straight one."""
    last = max((i for i, j in enumerate(chain) if flesh.get(j)), default=0)
    at = [rig.bind[j][12:15] for j in chain[:last + 1]]
    if last < 1: return 0.
    way = unit(sub(at[-1], at[-2]))
    return sum(size(sub(b, a)) for a, b in zip(at, at[1:])) + max(0., *(dot(sub(p, at[-1]), way) for p in flesh[chain[last]]))


def _chains(rig, j):
    kids = rig.children(j)
    return [[j] + c for k in kids for c in _chains(rig, k)] if kids else [[j]]


def body(path, height=None, meant=()):
    """Lines to read, and whether all is right. meant: what this style makes large or small on purpose."""
    rig, all_ = Rig(path), [s for s in look.load(path) if not s.hull]
    flesh = _flesh(all_, rig)
    if not flesh: return ['  this file has no skin on its bones: there is no body to measure'], True
    bare = [s for s in all_ if not any(w in s.name.lower() for w in ON_TOP)] or all_
    low = min(p[1] for s in all_ for p in s.p); tall = height or max(p[1] for s in bare for p in s.p) - low
    at, got = lambda role, side: rig.bind[rig.role(role, side)][12:15], {}
    for side, word in (('l', 'left'), ('r', 'right')):
        try: arm, fore, hand, thigh, shin, foot = (rig.role(k, side) for k in ('arm', 'fore', 'hand', 'thigh', 'shin', 'foot'))
        except KeyError as e: return [f'  {e.args[0]}: only people are measured'], True
        far = lambda a, b: size(sub(rig.bind[a][12:15], rig.bind[b][12:15]))
        fingers = [c for c in _chains(rig, hand) if len(c) > 1 and any(k in rig.names[c[1]].lower() for k in FINGERS)]      # not what the hand holds
        if fingers: got[f'{word} hand'] = max(_tip(rig, flesh, c) for c in fingers)
        got[f'{word} upper arm'], got[f'{word} forearm'], got[f'{word} thigh'], got[f'{word} shin'] = far(arm, fore), far(fore, hand), far(thigh, shin), far(shin, foot)
        sole = [p for c in _chains(rig, foot) for j in c for p in flesh.get(j, ())]
        if sole: got[f'{word} foot'] = max(p[2] for p in sole) - min(p[2] for p in sole)
    lines, fine = [f'  {tall * 100:.0f} cm tall' + ('' if height else ', without what it wears on its head')], True
    for name, long_ in got.items():
        want, slack = BODY[name.split(' ', 1)[1]]; off = long_ / tall / want - 1
        if not long_: continue
        ok = abs(off) <= slack or any(m in name for m in meant); fine &= ok
        lines.append(f'  {"ok  " if ok else "LOOK"} {name}: {long_ * 100:.1f} cm; a real one of this height, {want * tall * 100:.1f}' + ('' if ok else f'. {abs(off) * 100:.0f} % too {"long" if off > 0 else "short"}'))
    return lines, fine


def pieces(path, sizes, slack=.08):
    """sizes: {beginning of a piece's name: [wide, high, deep]} in centimetres, as they were written in thing.json before modelling."""
    lines, fine, all_ = [], True, look.load(path)
    for name, want in sizes.items():
        pts = [p for s in all_ if s.name.startswith(name) and not s.hull for p in s.p]
        if not pts: lines.append(f'  LOOK no piece begins with {name!r}'); fine = False; continue
        box = [(max(p[k] for p in pts) - min(p[k] for p in pts)) * 100 for k in range(3)]
        off = [(w, b) for w, b, t in zip(('wide', 'high', 'deep'), box, want) if t and abs(b / t - 1) > slack]; fine &= not off
        lines.append(f'  {"LOOK" if off else "ok  "} {name}: ' + ' x '.join(f'{b:.1f}' for b in box) + ' cm; written: ' + ' x '.join(f'{t:g}' if t else '-' for t in want))
    return lines, fine


def ask(path, thing=None, height=None, meant=()):
    sizes = json.loads(Path(thing).read_text(encoding='utf8')).get('sizes', {}) if thing else {}
    lines, fine = body(path, height, meant) if look.Glb(path).doc.get('skins') else ([], True)          # a bag or a hammer has no bones: only its pieces are measured
    more, good = pieces(path, sizes) if sizes else ([], True)
    return lines + more, fine and good
