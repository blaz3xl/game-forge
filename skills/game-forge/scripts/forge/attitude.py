"""
The clay beside each sheet of a body, in the same view and the same attitude, BEFORE any paint: where a rib folds, a shoulder thins or a finger is too short it is seen here and nowhere earlier. The file has to have its bones.

    forge.py beside ID turnaround|head|attitudes|legs|hands|grip|ANY FILE.glb [VIEW[@WHAT]...]     ->  things/ID/beside/SHEET.png, and the gate of "poses" and "paint" asks for it

Without views each sheet has its own, those that its order asks the painter for. VIEW: front side back three other, or for a hand back palm thumb little. WHAT: a moment of a clip (Strike:0.4), or an attitude of POSES. The attitudes only turn bones of the file to LOOK at it;
nothing of this goes into the game. Fists and grips are never made of invented angles: the moment of its own clips in which that hand is most closed is looked for, and said.
"""
from pathlib import Path

from .mat import between, chain, times, trs
from .rig import Rig
from .shape import add, cross, dot, mul, size, sub, unit

# Each attitude: [(bone by what it is, side or '', where it points, in the body's own axes: outwards, up, ahead)], from the trunk outwards. 'lean' bends the whole trunk: (forward, sideways, turned), in degrees.
UP, AHEAD, DROP = (.12, 1, .04), (.25, -.15, 1), (.12, -1, .05)
POSES = {
    'rest': [], 'arms up': [('arm', 'lr', UP), ('fore', 'lr', (.02, 1, .04))], 'turned': [('lean', '', (0, 0, 42)), ('arm', 'l', (-.35, -.05, 1)), ('fore', 'l', (-1, .05, .35)), ('arm', 'r', DROP), ('fore', 'r', DROP)], 'drawn back': [('arm', 'lr', (.35, -.30, -.9)), ('fore', 'lr', (-.05, -.15, 1))],
    'bent forward': [('lean', '', (55, 0, 0)), ('arm', 'lr', AHEAD), ('fore', 'lr', AHEAD)], 'lunge': [('thigh', 'l', (.12, -.45, .9)), ('shin', 'l', (0, -1, -.05)), ('thigh', 'r', (.12, -.75, -.65)), ('shin', 'r', (.05, -.55, -.85)), ('arm', 'lr', DROP), ('fore', 'lr', DROP)],
    'squat': [('thigh', 'lr', (.35, -.10, .95)), ('shin', 'lr', (.05, -.9, -.42)), ('lean', '', (25, 0, 0)), ('arm', 'lr', AHEAD), ('fore', 'lr', AHEAD)], 'knee up': [('thigh', 'l', (.05, .35, .95)), ('shin', 'l', (0, -1, -.1)), ('arm', 'lr', DROP), ('fore', 'lr', DROP)],
    'side bend': [('thigh', 'lr', (.40, -.92, 0)), ('shin', 'lr', (.40, -.92, 0)), ('lean', '', (0, 32, 0)), ('arm', 'lr', (0, -1, 0)), ('fore', 'lr', (0, -1, 0))],
}
VIEWS = {'turnaround': ['front', 'side', 'back'], 'creature': ['front', 'side', 'back', 'three'], 'head': ['front', 'side', 'back'], 'attitudes': ['front@arms up', 'side@arms up', 'back@arms up', 'front@turned', 'back@drawn back', 'side@bent forward'],
         'legs': ['front@lunge', 'side@lunge', 'side@squat', 'front@squat', 'side@knee up', 'back@side bend'], 'hands': ['back', 'palm', 'thumb', 'back@rest', 'back@fist', 'thumb@fist', 'palm@fist', 'palm@open'], 'grip': ['back@fist', 'palm@fist', 'thumb@fist', 'little@fist']}
BODY = ('turnaround', 'creature', 'head', 'attitudes', 'legs', 'hands')      # the sheets that have to stand beside the clay of a body before it is painted, if it has them


def _turned(rig, w, i, q):
    """The bones from i on turned about its joint."""
    c = w[i][12:15]; m = chain(trs(c), trs(q=q), trs(mul(c, -1))); todo = [i]
    while todo: j = todo.pop(); w[j] = times(m, w[j]); todo += rig.children(j)


def _after(rig, role, side): return rig.role({'arm': 'fore', 'fore': 'hand', 'thigh': 'shin', 'shin': 'foot'}[role], side)


def strike(rig, pose):
    """The places of all its bones in one of the POSES, from the pose in which it was modelled."""
    w = list(rig.bind); from math import cos, radians, sin
    for role, sides, to in POSES[pose]:
        if role == 'lean':
            chain_ = []; j = rig.parent[rig.role('neck')]; hips = rig.role('hips')
            while j >= 0 and j != hips: chain_.append(j); j = rig.parent[j]
            for axis, deg in zip(((1, 0, 0), (0, 0, 1), (0, 1, 0)), to):
                h = radians(deg / max(1, len(chain_))) / 2
                if deg: [_turned(rig, w, j, (*mul(axis, sin(h)), cos(h))) for j in reversed(chain_)]
            continue
        for s in sides: i, e = rig.role(role, s), _after(rig, role, s); k = 1 if s == 'l' else -1; _turned(rig, w, i, between(unit(sub(w[e][12:15], w[i][12:15])), unit((to[0] * k, to[1], to[2]))))
    return w


def fists(rig, side='r', steps=12):
    """[(how far the finger ends are from the wrist, as a share of their length in the pose it was modelled in, clip, second)], the most closed first."""
    hand = rig.role('hand', side); ends = [i for i in _below(rig, hand) if not rig.children(i)]; far = lambda w: sum(size(sub(w[i][12:15], w[hand][12:15])) for i in ends) / max(1, len(ends)); own = far(rig.bind) or 1.; out = []
    if len(ends) < 2: return []
    for clip in rig.clips:
        end = rig.length(clip); out += [(far(rig.world(clip, end * k / steps)) / own, clip, end * k / steps) for k in range(steps + 1)]
    return sorted(out)


def _below(rig, i): out, todo = [], [i]; [(out.append(j), todo.extend(rig.children(j))) for j in iter(lambda: todo.pop() if todo else None, None)]; return out


def _hand(rig, w, ss, side, view):
    """Only that hand, with a little of the forearm, upright, seen from its back, palm, thumb or little finger."""
    hand, fore = rig.role('hand', side), rig.role('fore', side); mine = set(_below(rig, hand)); numbers = {k for k, j in enumerate(rig.joints) if j in mine}; c, along = w[hand][12:15], None
    first = [b for b in rig.children(hand) if 'thumb' not in rig.names[b].lower()]; thumb = [b for b in rig.children(hand) if 'thumb' in rig.names[b].lower()]; mid = mul([sum(w[b][12 + k] for b in first) for k in range(3)], 1 / len(first)) if first else None
    along = unit(sub(mid, c)) if mid else unit(sub(c, w[fore][12:15])); to = sub(w[thumb[0]][12:15], c) if thumb else (0, 0, 1); to = unit(sub(to, mul(along, dot(to, along)))); back = cross(along, to) if side == 'r' else cross(to, along)
    z = {'back': back, 'palm': mul(back, -1), 'thumb': to, 'little': mul(to, -1)}.get(view, back); y = mul(along, -1); x = cross(y, z); m = [x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, 0, 0, 0, 1]; m = times(m, trs(mul(c, -1))); reach = 2.6 * size(sub(mid, c)) if mid else .2; out = []
    for s, was in ss:
        near = [size(sub(p, c)) < 1.5 * reach and dot(sub(p, c), along) > -.28 * reach and sum(a for j, a in w_ if j in numbers or rig.joints[j] == fore) > .3 for p, w_ in zip(s.p, was)] if was else []; keep = [t for t in s.t if any(near[i] for i in t) and sum(near[i] for i in t) > 1] if was else []
        if keep: q = s.moved(m); q.t = keep; used = sorted({i for t in keep for i in t}); at = {i: k for k, i in enumerate(used)}; q.p, q.n, q.c = ([a[i] for i in used] for a in (q.p, q.n, q.c)); q.uv = [q.uv[i] for i in used] if q.uv else q.uv; q.t = [tuple(at[i] for i in t) for t in keep]; out.append(q)
    return out


def _draw(ss, yaw, px, frame=None):
    from . import look
    try: from . import view
    except ImportError: return look.draw([s for s in ss if not s.hull], yaw, 0, px, frame)
    return view.image(view.draw([s for s in ss if not s.hull], yaw, 0., px, frame, clay=True))


def beside(file, sheet, name, out, views=(), side='r', px=420):
    """The sheet above, the clay under it. Gives what was drawn, in words."""
    from PIL import Image

    from . import look
    rig = Rig(file); ss = look.load(file); views = list(views) or VIEWS.get(name) or VIEWS['turnaround']; said, pics, closed = [], [], None; isolated = name in ('hands', 'grip')
    for v in views:
        v, _, what = v.partition('@')
        if what in ('fist', 'open'):
            closed = closed or fists(rig, side)
            if not closed: said.append(f'{v}@{what}: no clip moves these fingers, or they have no bones'); continue
            _, clip, t = closed[0] if what == 'fist' else closed[-1]; w = rig.world(clip, t); told = f'{v}: {clip} at {t:.2f} s'
        elif ':' in what: clip, t = what.rsplit(':', 1); w = rig.world(clip, float(t)); told = f'{v}: {clip} at {t} s'
        elif what and what not in POSES: raise SystemExit(f'no attitude {what!r}; there are: ' + ', '.join(POSES) + ', fist, open, or CLIP:SECOND')
        else: w = strike(rig, what or 'rest'); told = f'{v}' + (f': {what}' if what else '')
        pal = rig.palette(w=w); posed = [(s.posed(pal), s.skin) for s in ss if not s.hull]
        if isolated: pics.append(look.label(_draw(_hand(rig, w, posed, side, v), 0, px), told))
        else:
            if v not in look.VIEWS: raise SystemExit(f'no view {v!r}: ' + ', '.join(look.VIEWS))
            seen = [s for s, _ in posed]; frame = look.head(seen) if name == 'head' else None; pics.append(look.label(_draw(seen, look.VIEWS[v], px, frame), told))
        said.append(told)
    if not pics: raise SystemExit('nothing could be drawn: ' + '; '.join(said))
    many = 3 if len(pics) in (3, 5, 6) else 4; rows = [look.row(pics[i:i + many]) for i in range(0, len(pics), many)]; clay = look.column(rows); out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    if sheet: top = Image.open(sheet).convert('RGB'); top = top.resize((clay.width, round(top.height * clay.width / top.width)), Image.LANCZOS); clay = look.column([top, clay])
    clay.save(out); return said


def lacking(at, names, passed):
    """Which sheets of a body have not been painted, or have not been put beside its clay since. at: the folder of the thing; names: those it needs; passed: sheets left out with a reason."""
    out = []
    for name in names:
        if name in passed: continue
        sheet = next((f for x in ('.png', '.jpg', '.webp') if (f := Path(at) / 'sheets' / f'{name}{x}').exists()), None); mine = Path(at) / 'beside' / f'{name}.png'
        if not sheet: out.append(f'{name}: no such sheet yet (paint ID {name}; if it needs none: gate ID {name} skip "why")')
        elif not mine.exists() or mine.stat().st_mtime < sheet.stat().st_mtime: out.append(f'{name}: the clay has not been put beside it (beside ID {name} FILE.glb), same view, same attitude; then mend the three worst differences')
    return out
