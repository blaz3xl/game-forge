"""
What the eye would say of a motion, in numbers and in pictures: does it move as the original, do the joints hold, do the feet stay on
the ground, does the weapon stay in the hands, and when may it change from the back to the hand.
"""
import math
from pathlib import Path

from . import look
from .mat import apply, chain, euler, inverse, qmul, split, times, trs, turnv
from .rig import Rig, plain
from .shape import add, clamp, cross, dot, mix, mul, size, sub, unit

JOINTS = {'shoulders': ('upperarm', 'leftarm', 'rightarm'), 'elbows': ('forearm', 'lowerarm'), 'wrists': ('hand', 'wrist'), 'hips': ('thigh', 'upleg', 'upperleg'), 'knees': ('shin', 'calf', 'lowerleg', 'leftleg', 'rightleg'), 'ankles': ('foot',)}


def _is(name, keys):
    p = plain(name)
    p = p[:-1] if p[-1:] in 'lr' and p[-2:-1] != 'e' else p
    return any(p.endswith(k) for k in keys)


def joints(mine, bank, clip, frames=16):
    """Compares a finished file with the original, clip by clip. Returns lines to read and whether all is well."""
    a, b = Rig(mine), Rig(bank)
    skin = [s for s in look.load(mine) if s.skin and not s.hull]
    if clip not in a.clips: raise SystemExit(f'{mine} has no clip {clip!r}: ' + ', '.join(a.clips))
    source = clip if clip in b.clips else None
    end = a.length(clip)
    stamps = [end * k / (frames - 1) for k in range(frames)]
    where = {}
    for group, keys in JOINTS.items():
        for n, j in enumerate(a.joints):
            if not _is(a.names[j], keys): continue
            mum = a.joints.index(a.parent[j]) if a.parent[j] in a.joints else None
            edges = []
            for s in skin:
                shared = [i for i, ws in enumerate(s.skin) if sum(w for q, w in ws if q == n) > .15 and sum(w for q, w in ws if q == mum) > .15]
                on = set(shared)
                pairs = {(min(x, y), max(x, y)) for t in s.t for x, y in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])) if x in on and y in on}
                edges += [(s, x, y, size(sub(s.p[x], s.p[y]))) for x, y in pairs]
            where.setdefault(group, []).append((n, j, [e for e in edges if e[3] > .002]))
    names = {plain(x): i for i, x in enumerate(b.names)}
    bad = {g: [1., 1., 0.] for g in where}
    lean, low, floor_ = 0., 0., min(p[1] for s in skin for p in s.p)
    for t in stamps:
        wa, wb = a.world(clip, t), b.world(source, t) if source else None
        pal = a.palette(w=wa)
        if wb:
            for i, p in enumerate(a.parent):
                q = names.get(plain(a.names[i]))
                if p < 0 or q is None or i not in a.joints or p not in a.joints: continue
                u, v = sub(wa[i][12:15], wa[p][12:15]), sub(wb[q][12:15], wb[b.parent[q]][12:15])
                if size(u) > .02 and size(v) > .02: lean = max(lean, math.degrees(math.acos(clamp(dot(unit(u), unit(v)), -1, 1))))
        low = min(low, min(apply(pal[max(ws, key=lambda x: x[1])[0]], p)[1] for s in skin for p, ws in zip(s.p[::7], s.skin[::7])) - floor_)
        for g, sides in where.items():
            for n, j, edges in sides:
                if not edges: continue
                ratio, cache = [], {}

                def put(s, i):
                    if (id(s), i) not in cache:
                        cache[id(s), i] = tuple(sum(apply(pal[q], s.p[i])[k] * w for q, w in s.skin[i] if w) for k in range(3))
                    return cache[id(s), i]
                for s, x, y, L in edges: ratio.append(size(sub(put(s, x), put(s, y))) / L)
                ratio.sort()
                hi, lo = ratio[int(.97 * (len(ratio) - 1))], ratio[int(.1 * (len(ratio) - 1))]
                if hi > bad[g][0]: bad[g][0], bad[g][2] = hi, t
                bad[g][1] = min(bad[g][1], lo)
    lines, fine = [f'{clip}: {end:.2f} s, {frames} moments looked at'], True
    if source:
        ok = lean < 3; fine &= ok
        lines.append(f'  {"ok  " if ok else "LOOK"} the bones point where the original\'s do (worst difference {lean:.1f} degrees)')
    ok = low > -.04; fine &= ok
    lines.append(f'  {"ok  " if ok else "LOOK"} lowest point {low * 100:+.1f} cm from the ground')
    for g, (hi, lo, t) in bad.items():
        ok = hi < 1.8 and lo > .2; fine &= ok
        lines.append(f'  {"ok  " if ok else "LOOK"} {g}: the skin stretches to {hi:.2f} and folds to {lo:.2f} of its length (worst at {t:.2f} s)')
    return lines, fine


def _weapon(path, spec, rig, w):
    """Where the weapon is this moment: in the hand, or where it rests."""
    return times(w[rig.find(spec['hand'])], held(rig, spec))


def held(rig, spec):
    """From the hand's bone to the weapon: grip on the palm, 'along' of the weapon on 'line' of the hand. Turned further by 'turn'."""
    palm, turn = spec.get('palm', (0, .08, 0)), spec.get('turn', (0, 0, 0))
    return chain(trs(palm), trs(q=euler(*turn)), trs(mul(spec.get('grip', (0, 0, 0)), -1)))


def rested(rig, spec):
    r = spec['rest']
    return chain(trs(r.get('at', (0, 0, 0))), trs(q=euler(*r.get('turn', (0, 0, 0)))), trs(mul(spec.get('grip', (0, 0, 0)), -1)))


def aim(mine, spec, clip, face=(1, 0, 0), a=0., b=None, frames=60):
    """
    How a weapon must lie in the hand for this clip: across the fingers, on the side where its working end travels fastest, and rolled
    so that its face (the hammer's head, the edge of an axe) looks where it is going at the strike. Gives 'turn' and the strike's second.
    """
    rig = Rig(mine)
    b, h, tip = b or rig.length(clip), rig.find(spec['hand']), size(sub(spec.get('tip', (0, 1, 0)), spec.get('grip', (0, 0, 0))))
    stamps = [a + (b - a) * k / (frames - 1) for k in range(frames)]
    hands = [rig.world(clip, t)[h] for t in stamps]
    palm, best = spec.get('palm', (0, .08, 0)), None
    for way in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)):
        ends = [apply(m, add(palm, mul(way, tip))) for m in hands]
        speed, k = max((size(sub(ends[i + 1], ends[i - 1])), i) for i in range(1, frames - 1))
        if best is None or speed > best[0]: best = (speed, k, way, sub(ends[k + 1], ends[k - 1]))
    speed, k, y, going = best
    inv = inverse(hands[k])
    d = sub(apply(inv, going), apply(inv, (0, 0, 0)))
    x = unit(sub(d, mul(y, dot(d, y))))                     # the face's way, across the haft
    z = cross(x, y)
    if abs(face[2]) > abs(face[0]): x, z = cross(y, x), x
    if face[0] + face[2] < 0: x, z = mul(x, -1), mul(z, -1)
    # columns x, y, z -> degrees about x, then y, then z
    turn = (math.degrees(math.atan2(y[2], z[2])), math.degrees(-math.asin(clamp(x[2], -1, 1))), math.degrees(math.atan2(x[1], x[0])))
    return {'turn': [round(q, 1) for q in turn], 'strike': round(stamps[k], 3), 'speed': round(speed / (stamps[1] - stamps[0]) / 2, 1)}


def ground(mine, spec, clip, weapon, strike, after=.12, most=14):
    """
    A blow that must reach the ground: leans the weapon a little in the hand until its lowest corner touches it just after the strike.
    Gives 'turn' and what is left between them, in metres. More than 'most' degrees is another clip, not a correction.
    """
    rig, h = Rig(mine), None
    hand, points = rig.find(spec['hand']), [p for s in look.load(weapon) for p in s.p[::5]]
    floor_ = min(p[1] for s in look.load(mine) if s.skin for p in s.p[::7])
    poses = [rig.world(clip, strike + after * k / 6)[hand] for k in range(7)]
    best = None
    for way in ((1, 0, 0), (0, 0, 1), (.7, 0, .7), (.7, 0, -.7)):
        for deg in range(-2 * most, 2 * most + 1):
            half = math.radians(deg / 2) / 2
            q = qmul(euler(*spec.get('turn', (0, 0, 0))), (way[0] * math.sin(half), 0., way[2] * math.sin(half), math.cos(half)))
            hold = chain(trs(spec.get('palm', (0, .08, 0))), trs(q=q), trs(mul(spec.get('grip', (0, 0, 0)), -1)))
            gap = min(apply(times(w, hold), p)[1] for w in poses for p in points) - floor_
            cost = abs(gap) + abs(deg) * .0004
            if best is None or cost < best[0]: best = (cost, deg / 2, gap, q)
    _, deg, gap, q = best
    m = trs(q=q)
    x, y, z = m[0:3], m[4:7], m[8:11]
    turn = (math.degrees(math.atan2(y[2], z[2])), math.degrees(-math.asin(clamp(x[2], -1, 1))), math.degrees(math.atan2(x[1], x[0])))
    return {'turn': [round(v, 1) for v in turn], 'lean': deg, 'gap': round(gap, 3)}


def carry(mine, spec, clip, frames=24):
    """
    Follows a weapon through a clip: how far the second hand is from the haft, whether it goes through the ground, and, in a clip of
    drawing, the moment when it may jump from its rest to the hand and how big that jump is.
    """
    rig = Rig(mine)
    end, lines, fine = rig.length(clip), [], True
    stamps = [end * k / (frames - 1) for k in range(frames)]
    hold = held(rig, spec)
    tip, foot = spec.get('tip', (0, 1, 0)), spec.get('end', (0, 0, 0))
    gaps, low, jumps = [], 1e9, []
    for t in stamps:
        w = rig.world(clip, t)
        m = times(w[rig.find(spec['hand'])], hold)
        a, b = apply(m, foot), apply(m, tip)
        low = min(low, a[1], b[1])
        if spec.get('other'):
            o = w[rig.find(spec['other'])]
            p = apply(o, spec.get('palm', (0, .08, 0)))
            c = add(a, mul(sub(b, a), clamp(dot(sub(p, a), sub(b, a)) / max(1e-9, dot(sub(b, a), sub(b, a))))))
            gaps.append((size(sub(p, c)), t))
        if spec.get('rest'):
            r = times(w[rig.find(spec['rest']['bone'])], rested(rig, spec))
            jumps.append((max(size(sub(apply(r, foot), a)), size(sub(apply(r, tip), b))), t))
    out = {'clip': clip, 'seconds': round(end, 3)}
    if gaps:
        worst, t = max(gaps)
        ok = worst < spec.get('reach', .07); fine &= ok
        out['second_hand_cm'] = round(worst * 100, 1)
        lines.append(f'  {"ok  " if ok else "LOOK"} the second hand is at most {worst * 100:.1f} cm from the haft (at {t:.2f} s)')
    ok = low > -.05; fine &= ok
    lines.append(f'  {"ok  " if ok else "LOOK"} lowest point of the weapon {low * 100:+.0f} cm')
    if jumps:
        least, t = min(jumps)
        out.update(swap_at=round(t, 3), jump_cm=round(least * 100, 1), verdict='swap' if least < .12 else 'summon')
        lines.append(f'  the best moment to go from its rest to the hand is {t:.2f} s, with a jump of {least * 100:.0f} cm: ' + ('swap it there' if least < .12 else 'too far, it would be seen to fly: summon it (it dissolves on the back and forms in the hand), or find another clip'))
    return [f'{clip}: the weapon through {frames} moments'] + lines, fine, out


def film(mine, bank, clip, out, frames=10, px=300, yaw=28, weapon=None, spec=None, seconds=None):
    """The original on top, ours below, at the same moments: a sheet (.png) and the same in motion (.webp)."""
    a, b = Rig(mine), Rig(bank) if bank else None
    ours, theirs = look.load(mine), [s for s in look.load(bank) if s.skin] if bank else []
    held_ = look.load(weapon) if weapon else []
    end = seconds or a.length(clip)
    n = frames
    stamps = [end * k / (n - 1 if not plain(clip).endswith('loop') else n) for k in range(n)]
    moving, rows = [], [[], []]
    poses = []
    for t in stamps:
        wa = a.world(clip, t)
        s = [x.posed(a.palette(w=wa)) for x in ours]
        if held_:
            m = times(wa[a.find(spec['hand'])], held(a, spec))
            for x in held_: s.append(look.Surface(x.name, [apply(m, p) for p in x.p], [unit(turnv(m, q)) for q in x.n], x.c, x.t, x.uv, x.image, x.unlit, x.hull, x.glow))
        o = [x.posed(b.palette(clip, t)) for x in theirs] if b and clip in b.clips else []
        poses.append((s, o))

    def frame(which):
        bs = [look.bounds(p[which], yaw) for p in poses if p[which]]
        if not bs: return None
        half = max(max(-x[0], x[2]) for x in bs) * 1.05
        return (-half, min(min(x[1] for x in bs), 0) - .05, half, max(x[3] for x in bs) * 1.04)
    fa, fb = frame(0), frame(1)
    wide = max(round(px * (f[2] - f[0]) / (f[3] - f[1])) for f in (fa, fb) if f)
    for (s, o), t in zip(poses, stamps):
        mine_ = look.label(look.draw(s, yaw, 6, px, fa, fine=1, wide=wide), f'ours {t:.2f} s', 22)
        both = [mine_]
        if o:
            orig = look.label(look.draw(o, yaw, 6, px, fb, fine=1, wide=wide), f'original {t:.2f} s', 22)
            rows[0].append(orig); both.insert(0, orig)
        rows[1].append(mine_); moving.append(look.row(both))
    out = Path(out)
    look.column([look.row(r) for r in rows if r]).save(out.with_suffix('.png'))
    moving[0].save(out.with_suffix('.webp'), save_all=True, append_images=moving[1:], duration=round(1000 * end / n), loop=0, quality=80)
    return out.with_suffix('.png')


def versus(before, after, out=None, px=520, views=('front', 'side'), near=None, sheet=None, clay=False):
    """Before and after, same views and same scale; says which pieces changed, so that a correction is seen to touch only its own."""
    A, B = look.load(before), look.load(after)
    names = lambda S: {s.name: s for s in S}
    a, b, said = names(A), names(B), []
    for n in sorted(set(a) | set(b)):
        if n not in b: said.append(f'  gone     {n}')
        elif n not in a: said.append(f'  new      {n}')
        else:
            p, q = a[n].p, b[n].p
            if len(p) != len(q): said.append(f'  remade   {n} ({len(p)} -> {len(q)} corners)')
            else:
                d = max((size(sub(x, y)) for x, y in zip(p, q)), default=0)
                c = max((max(abs(u - v) for u, v in zip(x, y)) for x, y in zip(a[n].c, b[n].c)), default=0)
                if d > 5e-4: said.append(f'  moved    {n} (up to {d * 100:.1f} cm)')
                elif c > .01: said.append(f'  repainted {n}')
    said = [f'{len(set(a) & set(b)) - sum(x.strip().split()[0] in ("moved", "repainted", "remade") for x in said)} pieces untouched'] + (said or ['  nothing changed'])
    if out:
        frame = look.head(B, near) if near else None
        rows = [look.turnaround(A, views, px, clay, frame, 'before'), look.turnaround(B, views, px, clay, frame, 'after')]
        if sheet:
            im = look.Image.open(sheet).convert('RGB')
            rows.insert(0, look.label(im.resize((rows[0].width, round(im.height * rows[0].width / im.width))), 'the sheet'))
        look.column(rows).save(out)
    return said


def strip(folder, out, columns=4, wide=420, slow=1., moving=900):
    """The pictures of a filmed scene (000_0.00.png ...) on one sheet and in motion."""
    files = sorted(Path(folder).glob('*_*.png'))
    if not files: raise SystemExit(f'{folder} has no pictures')
    ims = [look.Image.open(f).convert('RGB') for f in files]
    big = [im if im.width <= moving else im.resize((moving, round(im.height * moving / im.width)), look.Image.LANCZOS) for im in ims]
    ims = [im.resize((wide, round(im.height * wide / im.width)), look.Image.LANCZOS) for im in ims]
    stamps = [float(f.stem.split('_')[1]) for f in files]
    tagged = [look.label(im, f'{t:.2f} s', 22) for im, t in zip(ims, stamps)]
    out = Path(out)
    look.column([look.row(tagged[i:i + columns]) for i in range(0, len(tagged), columns)]).save(out.with_suffix('.png'))
    step = (stamps[-1] - stamps[0]) / max(1, len(stamps) - 1)
    big[0].save(out.with_suffix('.webp'), save_all=True, append_images=big[1:], duration=max(20, round(1000 * step * slow)), loop=0, quality=82)
    return out.with_suffix('.png')
