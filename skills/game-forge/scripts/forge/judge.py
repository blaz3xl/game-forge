"""
What the eye would say of a motion, in numbers and in pictures: does it move as the original, do the joints hold, do the feet stay on
the ground, does the weapon stay in the hands, and when may it change from the back to the hand.
"""
import math
import re
from pathlib import Path

from . import look
from .mat import apply, chain, euler, inverse, qmul, split, times, trs, turnv
from .rig import Rig, plain
from .shape import add, clamp, cross, dot, mix, mul, size, sub, unit

FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky', 'little', 'finger')
JOINTS = {'shoulders': ('upperarm', 'leftarm', 'rightarm'), 'elbows': ('forearm', 'lowerarm'), 'wrists': ('hand', 'wrist'), 'hips': ('thigh', 'upleg', 'upperleg'), 'knees': ('shin', 'calf', 'lowerleg', 'leftleg', 'rightleg'), 'ankles': ('foot',)}


def _is(name, keys):
    p = plain(name)
    p = p[:-1] if p[-1:] in 'lr' and p[-2:-1] != 'e' else p
    return any(p.endswith(k) for k in keys)


def _finger(name):
    p = plain(name)
    return any(k in p for k in FINGERS)


WRUNG = 15                                                                                # degrees a hand may turn on itself beyond what it does in the real clip


def _own_turn(rest_mum, rest, now_mum, now, along):
    """How many degrees a bone has turned about its own length against the one it hangs from, since the pose of rest."""
    def axes(m): return [unit(m[k:k + 3]) for k in (0, 4, 8)]
    def under(a, b): return [[dot(x, y) for x in a] for y in b]                           # the axes of b as a sees them
    was, is_ = under(axes(rest_mum), axes(rest)), under(axes(now_mum), axes(now))
    d = [[sum(is_[k][r] * was[k][c] for k in range(3)) for c in range(3)] for r in range(3)]  # the turn from one to the other, in the axes of its mother
    a = unit([dot(along, x) for x in axes(rest_mum)]); w = math.sqrt(max(0., 1 + d[0][0] + d[1][1] + d[2][2])) / 2
    v = (d[2][1] - d[1][2], d[0][2] - d[2][0], d[1][0] - d[0][1])
    return abs((math.degrees(2 * math.atan2(dot(v, a), 4 * w * w)) + 180) % 360 - 180) if w > 1e-4 else 180.


def wrung(rig, clip, frames=16):
    """{hand: (degrees, second)}: the most that each hand turns about its own length against its forearm."""
    out, end = {}, rig.length(clip)
    hands = [i for i in rig.joints if re.sub('left|right', '', plain(rig.names[i])).strip('lr') == 'hand' and rig.parent[i] in rig.joints]
    for t in (end * k / (frames - 1) for k in range(frames)):
        w = rig.world(clip, t)
        for i in hands:
            mum = rig.parent[i]; on = next((c for c in rig.children(i) if 'middle' in plain(rig.names[c])), None); a, b = (i, on) if on is not None else (mum, i)
            d = _own_turn(rig.bind[mum], rig.bind[i], w[mum], w[i], unit(sub(rig.bind[b][12:15], rig.bind[a][12:15])))
            if d >= out.get(rig.names[i], (0, 0))[0]: out[rig.names[i]] = (d, t)
    return out


APART = .08                                                                               # how far a length may be from the one of the bank before it is told


def skeleton(mine, bank, meant=()):
    """
    Whether the bones of a model stand where those of its bank do, before any clip is put on it. A clip only brings turns: with the
    shoulders a hand wider than in the figure that was recorded, the arms look absurd although every turn is right. Returns lines and verdict.
    """
    a, b = Rig(mine), Rig(bank); names = {plain(b.names[i]): i for i in b.joints}
    both = {plain(a.names[i]): (i, names[plain(a.names[i])]) for i in a.joints if plain(a.names[i]) in names and not _finger(a.names[i])}
    at = lambda r, i: r.bind[i][12:15]
    long_ = {n: (size(sub(at(a, i), at(a, a.parent[i]))), size(sub(at(b, j), at(b, b.parent[j])))) for n, (i, j) in both.items()
             if a.parent[i] in a.joints and b.parent[j] in b.joints and plain(a.names[a.parent[i]]) == plain(b.names[b.parent[j]])}
    long_ = {n: x for n, x in long_.items() if x[1] > .03}
    if len(long_) < 4: return [f'  --   {Path(mine).name} and the bank share too few bones by name to be compared'], True
    told = {n: f'{a.names[a.parent[both[n][0]]]} to {a.names[both[n][0]]}' for n in long_}
    ratio = sorted(x / y for x, y in long_.values()); scale = ratio[len(ratio) // 2]          # one number for the whole: a tall man is a short one made larger
    def other(n): return n.replace('left', 'right') if 'left' in n else n[:-1] + 'r' if n.endswith('l') else None
    rows = [(told[n], x, y * scale) for n, (x, y) in long_.items()]
    for n in both:
        o = other(n)
        if o not in both or not _is(n, JOINTS['shoulders'] + JOINTS['hips']): continue
        rows.append(('shoulders' if _is(n, JOINTS['shoulders']) else 'hips',) + tuple(size(sub(at(r, both[n][k]), at(r, both[o][k]))) * m for k, (r, m) in enumerate(((a, 1), (b, scale)))))
    off = sorted(((n, x, y) for n, x, y in rows if abs(x - y) > max(APART * y, .012)), key=lambda q: (q[0] not in ('shoulders', 'hips'), -abs(q[1] / q[2] - 1)))
    lines, fine = [f'{Path(mine).name} against the skeleton of its bank, made {scale:.3f} times as large'], True
    for n, x, y in off:
        why = any(plain(m) in plain(n) for m in meant); fine &= why
        what = f'{n}: {x:.3f} m apart' if n in ('shoulders', 'hips') else f'{n}: {x:.3f} m long'
        lines.append(f"  {'--  ' if why else 'LOOK'} {what}, the bank's would be {y:.3f} ({(x / y - 1) * 100:+.0f} %)")
    if not fine: lines.append('       Make the body round the skeleton of the bank, and not the bones to the body. Somebody who is built so: --meant')
    elif not off: lines.append(f'  ok   every joint stands where the bank has it ({len(rows)} lengths and widths)')
    return lines, fine


TRUNK = ('hips', 'pelvis', 'spine', 'chest', 'torso', 'abdomen', 'ribs', 'trunk', 'body')


def lying(rig, skin, clip):
    """
    How high the trunk of somebody who lies still at the end of a clip is over the ground, in shares of the height: the tenth of its skin that is lowest. None if nobody lies there. The lowest point of all says nothing: a dead man
    propped on an elbow, or on the axe in his belt, touches the ground with that and floats.
    """
    flat_ = [(s, i) for s in skin for i, ws in enumerate(s.skin) if any(k in plain(rig.names[rig.joints[max(ws, key=lambda x: x[1])[0]]]) for k in TRUNK)]; floor_, top = (f(p[1] for s in skin for p in s.p) for f in (min, max)); tall = top - floor_
    if not flat_ or tall <= 0: return None
    pal = rig.palette(clip, rig.length(clip)); put = lambda s, i: sum(apply(pal[q], s.p[i])[1] * w for q, w in s.skin[i] if w) / (sum(w for _, w in s.skin[i]) or 1.); now = sorted(put(s, i) for s, i in flat_[::max(1, len(flat_) // 1500)]); rest = sorted(s.p[i][1] for s, i in flat_)
    if now[len(now) // 2] - floor_ > .45 * (rest[len(rest) // 2] - floor_): return None
    return (now[len(now) // 10] - floor_) / tall


def joints(mine, bank, clip, frames=16, meant=()):
    """
    Compares a finished file with the original, clip by clip. Returns lines to read and whether all is well. meant = names, or parts of
    names, of bones that were turned on purpose (rig.bend, rig.reach): they are told, and not counted as a fault.
    """
    a, b = Rig(mine), Rig(bank)
    skin = [s for s in look.load(mine) if s.skin and not s.hull]
    if not skin: raise SystemExit(f'{mine} has bones and no body: there are no joints to look at. For its clips: film')
    if clip not in a.clips: raise SystemExit(f'{mine} has no clip {clip!r}: ' + ', '.join(a.clips))
    note = a.notes.get(clip) or {'from': clip, 'did': []}
    source = note['from'] if note['from'] in b.clips else None
    if source and note['did']: b = _as_bent(mine, b, source, note['did'])
    end = a.length(clip)
    stamps = [end * k / (frames - 1) for k in range(frames)]
    where = {}
    for group, keys in JOINTS.items():
        for n, j in enumerate(a.joints):
            if not _is(a.names[j], keys): continue
            mum = a.joints.index(a.parent[j]) if a.parent[j] in a.joints else None
            # A bone in the middle of the joint (rig.halves) carries skin that belongs to both: without it there would be no bend to look at.
            between_ = {m for m, i in enumerate(a.joints) if i in a.hanging and not a.children(i) and size(sub(a.bind[i][12:15], a.bind[j][12:15])) < .004}
            edges = []
            for s in skin:
                shared = [i for i, ws in enumerate(s.skin) if sum(w for q, w in ws if q == n or q in between_) > .15 and sum(w for q, w in ws if q == mum or q in between_) > .15]
                on = set(shared)
                pairs = {(min(x, y), max(x, y)) for t in s.t for x, y in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])) if x in on and y in on}
                edges += [(s, x, y, size(sub(s.p[x], s.p[y]))) for x, y in pairs]
            where.setdefault(group, []).append((n, j, [e for e in edges if e[3] > .002]))
    names = {plain(x): i for i, x in enumerate(b.names)}
    bad = {g: [1., 1., 0.] for g in where}
    lean, low, floor_ = {}, 0., min(p[1] for s in skin for p in s.p)
    for t in stamps:
        wa, wb = a.world(clip, t), b.world(source, t) if source else None
        pal = a.palette(w=wa)
        if wb:
            for i, p in enumerate(a.parent):
                q = names.get(plain(a.names[i]))
                if p < 0 or q is None or i not in a.joints or p not in a.joints: continue
                u, v = sub(wa[i][12:15], wa[p][12:15]), sub(wb[q][12:15], wb[b.parent[q]][12:15])
                if size(u) > .012 and size(v) > .012:
                    d = math.degrees(math.acos(clamp(dot(unit(u), unit(v)), -1, 1)))
                    if d > lean.get(a.names[p], (-1, 0))[0]: lean[a.names[p]] = (d, t)          # what points elsewhere is the bone that begins there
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
    if not source: lines.append(f'  --   the bank has no clip of that name ({note["from"]}): its way of moving was compared with nothing. Clips made with rig.bend(clip, name) or rig.reach remember where they come from')
    if source and note['did']: lines.append(f'  --   compared with the bank\'s {source} bent in the same way: ' + '; '.join(f'{what} ' + ', '.join(f'{k}={x!r}' for k, x in how.items() if k != 'when') for what, how in note['did']))
    if source:
        on_purpose = lambda n: any(plain(m) in plain(n) for m in meant)
        say = lambda some: ', '.join(f'{n} {d:.0f} at {t:.2f} s' for n, (d, t) in sorted(some.items(), key=lambda x: -x[1][0])[:5]) + (f' and {len(some) - 5} more' if len(some) > 5 else '')
        off = {n: x for n, x in lean.items() if x[0] >= 3}
        body_ = {n: x for n, x in off.items() if not _finger(n) and not on_purpose(n)}
        hand_, known = {n: x for n, x in off.items() if _finger(n) and not on_purpose(n)}, {n: x for n, x in off.items() if on_purpose(n)}
        rest = max((x[0] for n, x in lean.items() if n not in off), default=0.)
        fine &= not body_ and not hand_
        if body_: lines.append(f'  LOOK these bones do not point where the original\'s do, in degrees: {say(body_)}. If you turned them yourself: --meant')
        else: lines.append(f'  ok   the bones of the body point where the original\'s do{"" if known else f" (worst difference {rest:.1f} degrees)"}')
        if hand_: lines.append(f'  LOOK fingers that are not as in the original, in degrees: {say(hand_)}. Right if you opened or closed that hand: --meant')
        if known: lines.append(f'  --   turned on purpose, in degrees: {say(known)}')
    real = {plain(n): d for n, (d, _) in wrung(b, source, frames).items()} if source else {}
    for n, (d, t) in wrung(a, clip, frames).items():
        if d - real.get(plain(n), 0.) <= WRUNG: continue
        why = any(plain(m) in plain(n) for m in meant); fine &= why
        lines.append(f"  {'--  ' if why else 'LOOK'} {n} turns {d:.0f} degrees on itself at {t:.2f} s" + (f', in the real clip {real.get(plain(n), 0.):.0f}' if source else ', in a clip that no bank knows') + '. Put the real clip on the model as it is')
    ok = low > -.04; fine &= ok
    lines.append(f'  {"ok  " if ok else "LOOK"} lowest point {low * 100:+.1f} cm from the ground')
    down = lying(a, skin, clip)
    if down is not None: ok = down < .03; fine &= ok; lines.append(f'  {"ok  " if ok else "LOOK"} lying at the end, the lowest tenth of its trunk is {down * 100:.1f} % of its height over the ground' + ('' if ok else ': it floats. Lower the hips until the trunk rests, then turn what lies under it (an elbow, what it holds) as little as it takes'))
    for g, (hi, lo, t) in bad.items():
        ok = hi < 1.8 and lo > .2; fine &= ok
        lines.append(f'  {"ok  " if ok else "LOOK"} {g}: the skin stretches to {hi:.2f} and folds to {lo:.2f} of its length (worst at {t:.2f} s)')
    return lines, fine


def _as_bent(mine, bank, source, did):
    """The bank's own clip on the bones of the finished file, bent as the file says that it was: what it should look like now."""
    c = Rig(mine); at = {plain(n): i for i, n in enumerate(c.names)}; rows = []
    for i, way, ts, vs, how in bank.clips[source]:
        j = at.get(plain(bank.names[i]))
        if j is None: continue
        if way == 'translation': k = size(c.t[j]) / max(1e-9, size(bank.t[i])) if size(bank.t[i]) > 1e-6 else 1.; vs = [mul(v, k) for v in vs]
        rows.append((j, way, ts, vs, how))
    c.clips[source] = rows; c.notes.pop(source, None)
    for what, how in did:
        if what not in ('bend', 'reach'): raise SystemExit(f'{mine} says that its clip was made with {what!r}, which is no movement of this skill: not done')      # a file may come from anybody
        getattr(c, what)(source, **{k: v for k, v in how.items() if k != 'name'})
    return c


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
    if not any(s.skin for s in look.load(mine)): raise SystemExit(f'{mine} has bones and no body: there is no ground to measure from')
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
    """
    The original on top, ours below, at the same moments: a sheet (.png) and the same in motion (.webp). A file that has bones and no body,
    as a bank of motions, is drawn as a figure of sticks; a file beside itself is drawn once.
    """
    if bank and Path(bank).resolve() == Path(mine).resolve(): bank = None
    a, b = Rig(mine), Rig(bank) if bank else None
    if clip not in a.clips: raise SystemExit(f'{mine} has no clip {clip!r}: ' + ', '.join(a.clips))
    ours, theirs = look.load(mine), [s for s in look.load(bank) if s.skin] if bank else []
    bare = not any(s.skin for s in ours)
    held_ = look.load(weapon) if weapon else []
    end = seconds or a.length(clip)
    n = frames
    stamps = [end * k / (n - 1 if not plain(clip).endswith('loop') else n) for k in range(n)]
    moving, rows = [], [[], []]
    poses = []
    for t in stamps:
        wa = a.world(clip, t)
        s = [x.posed(a.palette(w=wa)) for x in ours] + (look.sticks(a, wa) if bare else [])
        if held_:
            m = times(wa[a.find(spec['hand'])], held(a, spec))
            s += [x.moved(m) for x in held_]
        o = [] if not b or clip not in b.clips else [x.posed(b.palette(clip, t)) for x in theirs] if theirs else look.sticks(b, b.world(clip, t))
        poses.append((s, o))

    def frame(which):
        bs = [look.bounds(p[which], yaw) for p in poses if p[which]]
        if not bs: return None
        half = max(max(-x[0], x[2]) for x in bs) * 1.05
        return (-half, min(min(x[1] for x in bs), 0) - .05, half, max(x[3] for x in bs) * 1.04)
    fa, fb = frame(0), frame(1)
    wide = max(round(px * (f[2] - f[0]) / (f[3] - f[1])) for f in (fa, fb) if f)
    for (s, o), t in zip(poses, stamps):
        mine_ = look.label(look.draw(s, yaw, 6, px, fa, fine=1, wide=wide), f'{"ours" if b else clip} {t:.2f} s', 22)
        both = [mine_]
        if o:
            orig = look.label(look.draw(o, yaw, 6, px, fb, fine=1, wide=wide), f'original {t:.2f} s', 22)
            rows[0].append(orig); both.insert(0, orig)
        rows[1].append(mine_); moving.append(look.row(both))
    out = Path(out)
    look.column([look.row(r) for r in rows if r]).save(out.with_suffix('.png'))
    moving[0].save(out.with_suffix('.webp'), save_all=True, append_images=moving[1:], duration=round(1000 * end / n), loop=0, quality=80)
    return out.with_suffix('.png')


# What a gesture is for, and so where the hand has to be at least, and how far from the body's middle (shares of the arm's length).
GESTURES = {'light': ('eyes', .30), 'call': ('crown', .25), 'threaten': ('crown', .25), 'point': ('shoulder', .55), 'show': ('chest', .40), 'give': ('chest', .45)}


def gesture(mine, clip, purpose='light', hand='r', at=None, out=None, px=420, weapon=None, spec=None, frames=24, views=('front', 'three', 'side')):
    """
    Whether a gesture can be read: at its height, is the hand where its purpose asks, away from the body, and does it stand out of the body's
    outline? A black figure tells at once what colours hide. Gives lines, whether it is well, and writes the picture.
    """
    from .pose import landmarks
    rig = Rig(mine)
    if clip not in rig.clips: raise SystemExit(f'{mine} has no clip {clip!r}: ' + ', '.join(rig.clips))
    a, e, h = (rig.role(k, hand) for k in ('arm', 'fore', 'hand')); end = rig.length(clip)
    level, free = GESTURES[purpose]
    arm_ = size(sub(rig.bind[e][12:15], rig.bind[a][12:15])) + size(sub(rig.bind[h][12:15], rig.bind[e][12:15]))

    def value(t):
        w = rig.world(clip, t); m, p = landmarks(rig, w), w[h][12:15]
        aside = math.hypot(p[0] - m['shoulder'][0], p[2] - m['shoulder'][2])
        return p[1] - m[level][1], aside, w
    stamps = [end * k / (frames - 1) for k in range(frames)]
    t = at if at is not None else max(stamps, key=lambda t: (lambda v: v[0] + .5 * v[1])(value(t)))
    up, aside, w = value(t)

    def under(j, top):
        while j >= 0:
            if j == top: return True
            j = rig.parent[j]
        return False
    of_hand, of_arm = {n for n, j in enumerate(rig.joints) if under(j, h)}, {n for n, j in enumerate(rig.joints) if under(j, a)}
    surfaces = [x for x in look.load(mine) if not x.hull]; bare = not any(x.skin for x in surfaces); body_, shown = [], []
    for s in ([] if bare else surfaces):
        q = s.posed(rig.palette(w=w))
        main = [max(ws, key=lambda x: x[1])[0] for ws in s.skin] if s.skin else None
        for f in s.t:
            who = [main[i] for i in f] if main else [-1]
            tri = [q.p[i] for i in f]
            if all(x in of_hand for x in who): shown.append(tri)
            elif not any(x in of_arm for x in who): body_.append(tri)
    for s in look.sticks(rig, w) if bare else []:
        j = rig.names.index(s.name); dst = shown if under(rig.parent[j], h) else None if under(rig.parent[j], a) else body_
        if dst is not None: dst += [[s.p[i] for i in f] for f in s.t]
    if weapon:
        m = times(w[rig.find(spec['hand'])], held(rig, spec)); shown += [[apply(m, x.p[i]) for i in f] for x in look.load(weapon) for f in x.t]
    every = [p for f in body_ + shown for p in f]; lo, hi = min(p[1] for p in every) - .05, max(p[1] for p in every) + .05
    k, ims, seen = px / (hi - lo), [], {}
    wide = max(max(abs(p[0]), abs(p[2])) for p in every) * 1.15
    for v in views:
        right = look._camera(look.VIEWS[v] * (1 if hand == 'l' or v != 'three' else -1), 0)[0]; W = int(2 * wide * k)
        flat = lambda f: [(W / 2 + (p[0] * right[0] + p[2] * right[2]) * k, (hi - p[1]) * k) for p in f]
        masks = []
        for some in (body_, shown):
            im = look.Image.new('L', (W, px)); d = look.ImageDraw.Draw(im)
            for f in some: d.polygon(flat(f), fill=255)
            masks.append(im)
        from PIL import ImageChops
        all_, out_ = masks[1].histogram()[255], ImageChops.subtract(masks[1], masks[0]).histogram()[255]
        seen[v] = out_ / all_ if all_ else 0.
        im = look.Image.new('RGB', (W, px), (226, 222, 214)); im.paste((20, 18, 22), (0, 0), masks[0]); d = look.ImageDraw.Draw(im)
        for s in (surfaces if not bare else look.sticks(rig, w)):                      # the arm itself, as black as the body
            q = s.posed(rig.palette(w=w)) if s.skin else s
            for f in s.t: d.polygon(flat([q.p[i] for i in f]), fill=(20, 18, 22))
        im.paste((176, 58, 40), (0, 0), masks[1]); y = (hi - landmarks(rig, w)[level][1]) * k; d.line((0, y, W, y), fill=(70, 120, 150))
        ims.append(look.label(im, f'{v}: {seen[v] * 100:.0f} % free'))
    if out: look.row(ims).save(out)
    high, away, read = up > -.02, aside >= free * arm_, sum(x >= .6 for x in seen.values()) >= min(2, len(seen))
    word = {'crown': 'the top of the head', 'eyes': 'the eyes', 'shoulder': 'the shoulders', 'chest': 'the middle of the chest'}[level]
    lines = [f'{clip}: the gesture at its height, {t:.2f} s, for: {purpose}',
             f'  {"ok  " if high else "LOOK"} the hand is {abs(up) * 100:.0f} cm {"above" if up >= 0 else "below"} {word}' + ('' if high else ': too low for what it is for'),
             f'  {"ok  " if away else "LOOK"} it is {aside * 100:.0f} cm away from the middle of the body' + ('' if away else f'; at least {free * arm_ * 100:.0f} are needed to see past oneself'),
             f'  {"ok  " if read else "LOOK"} outside the outline of the body: ' + ', '.join(f'{v} {x * 100:.0f} %' for v, x in seen.items()) + ('' if read else ': as a shadow nobody would know what the hand does')]
    return lines, high and away and read


def _named(surfaces):
    """Each piece by its name; a piece made of several materials has several parts, and none of them may hide behind another."""
    out = {}
    for s in surfaces:
        n, k = s.name, 2
        while n in out: n = f'{s.name}#{k}'; k += 1
        out[n] = s
    return out


def _paint_changed(a, b, pic=lambda s: s.image, plain_=False):
    """How much of a piece (0 to 1) has another colour than before, and by how much at most (0 to 255). Asked point by point on its faces."""
    def at(s, t, u, v, w):
        x, y, z = t
        c = [1.] * 3 if plain_ else [s.c[x][k] * u + s.c[y][k] * v + s.c[z][k] * w for k in range(3)]
        if s.px and s.uv:
            (p, q), (r, o), (m, n) = s.uv[x], s.uv[y], s.uv[z]; W, H = pic(s).size
            d = s.px[int(clamp(p * u + r * v + m * w, 0, .999999) * W), int(clamp(q * u + o * v + n * w, 0, .999999) * H)]
            c = [e * f / 255 for e, f in zip(c, d)] + [d[3] / 255 if s.cut else 1.]
        return c
    for s in (a, b):
        s.px = pic(s).load() if pic(s) else None
    # Large faces are asked at more places than small ones: a blot in the middle of a wall counts as well.
    area = lambda s, t: size(cross(sub(s.p[t[1]], s.p[t[0]]), sub(s.p[t[2]], s.p[t[0]])))
    every = [area(a, t) for t in a.t]; mean = sum(every) / max(1, len(every)) or 1.
    seen = off = 0; worst = 0.
    for t, q, big in zip(a.t, b.t, every):
        n = int(clamp(math.sqrt(big / mean) * 3, 2, 14)); hits = 0
        for i in range(n):
            for j in range(n - i):
                u, v = (i + 1 / 3) / n, (j + 1 / 3) / n
                d = max(abs(x - y) for x, y in zip(at(a, t, u, v, 1 - u - v), at(b, q, u, v, 1 - u - v)))
                worst = max(worst, d); hits += d > .05
        share = big / (n * (n + 1) / 2); seen += big; off += hits * share
    return off / seen if seen else 0., worst * 255


def _clips_changed(before, after):
    """Clips that are new, gone, or move otherwise. Nothing if the files have none."""
    A, B = (Rig(f).clips if look.Glb(f).doc.get('animations') else {} for f in (before, after))
    def same(a, b):
        if len(a) != len(b): return False
        return all(i == j and way == w and len(t) == len(s) and all(abs(x - y) < 1e-4 for x, y in zip(t, s)) and all(abs(x - y) < 2e-4 for p, q in zip(v, u) for x, y in zip(p, q)) for (i, way, t, v, _), (j, w, s, u, _) in zip(a, b))
    return [f'  new      clip {n}' for n in B if n not in A] + [f'  gone     clip {n}' for n in A if n not in B] + [f'  moves otherwise: clip {n}' for n in A if n in B and not same(A[n], B[n])]


def bent(file, clip, how, out, frames=4, yaw=0., px=380):
    """A clip as it is and as rig.bend makes it, from the front and from the side, one above the other."""
    rig, new = Rig(file), Rig(file); new.bend(clip, **how)
    surfaces = look.load(file); bare = not any(s.skin for s in surfaces); rows = []
    for name, r in (('as it is', rig), ('bent', new)):
        ims = []
        for view in (yaw, yaw + 90):
            for k in range(frames):
                t = r.length(clip) * k / frames; w = r.world(clip, t)
                s = look.sticks(r, w) if bare else [x.posed(r.palette(w=w)) for x in surfaces]
                ims.append((s, view, t))
        rows.append((name, ims))
    b = [look.bounds(s, v) for _, ims in rows for s, v, _ in ims]; half = max(max(-x[0], x[2]) for x in b) * 1.05; f = (-half, min(x[1] for x in b) - .04, half, max(x[3] for x in b) + .04)
    look.column([look.row([look.label(look.draw(s, v, 0, px, f, fine=1), f'{name} {t:.2f} s', 22) for s, v, t in ims]) for name, ims in rows]).save(out)
    return out


def versus(before, after, out=None, px=520, views=('front', 'side'), near=None, sheet=None, clay=False):
    """
    Before and after, same views and same scale; says which pieces changed, so that a correction is seen to touch only its own: their
    places, their paint (of the picture too), what they are made of, and the clips.
    """
    A, B = look.load(before), look.load(after)
    a, b, said, other = _named(A), _named(B), [], set()
    for n in sorted(set(a) | set(b)):
        if n not in b: said.append(f'  gone     {n}'); continue
        if n not in a: said.append(f'  new      {n}'); continue
        now = []
        p, q = a[n].p, b[n].p
        if len(p) != len(q) or a[n].t != b[n].t: now.append(f'  remade   {n} ({len(a[n].t)} -> {len(b[n].t)} faces)')
        else:
            d = max((size(sub(x, y)) for x, y in zip(p, q)), default=0)
            if d > 5e-4: now.append(f'  moved    {n} (up to {d * 100:.1f} cm)')
            share, much = _paint_changed(a[n], b[n])
            if share > .002: now.append(f'  repainted {n} ({max(1, round(share * 100))} % of it, by up to {much:.0f} of 255)')
        what = [k for k in a[n].matter if a[n].matter[k] != b[n].matter.get(k)]
        # One picture often serves for all the pieces: only those are named on whose own patch of it something changed.
        for k in [k for k in what if a[n].maps.get(k) and b[n].maps.get(k)]:
            if a[n].t != b[n].t or _paint_changed(a[n], b[n], lambda s: s.maps[k], True)[0] <= .002: what.remove(k)
        if what: now.append(f'  other matter {n} ({", ".join(what)})')
        if now: other.add(n); said += now
    said += _clips_changed(before, after)
    said = [f'{len(set(a) & set(b)) - len(other)} pieces untouched'] + (said or ['  nothing changed'])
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
