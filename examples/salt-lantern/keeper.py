"""The keeper of the light: a short old sailor in yellow oilskin, on the bones of the starter bank. Nothing of him was downloaded but the bones."""
import math

from forge import body, glb
from forge.rig import Rig
from forge.shape import add, blob, box, lathe, loft, mix, shade, thin, tube

OIL, DEEP, WOOL, SKIN, BEARD, BOOT, BRASS = '#e0a22e', '#b97a1f', '#2f5560', '#d99a78', '#e9dfcb', '#3a2e2b', '#b98a3a'


def rig_for(bank):
    """The bank's own skeleton made short and broad: only the lengths of its bones change."""
    r = Rig(bank)
    r.fit(.98, {'thigh': .74, 'calf': .74, 'upperarm': .86, 'lowerarm': .84, 'clavicle': 1.12, 'spine_01': .95})
    r.stance(arms=45)
    return r


def boots(r, s):
    x = 1 if s == 'l' else -1
    a, b, t = r.at(f'calf_{s}'), r.at(f'foot_{s}'), r.at(f'ball_{s}')
    shaft = loft(f'boot_shaft_{s}', [{'y': b[1] - .03, 'x': b[0], 'z': b[2] + .005, 'w': .066, 'd': .072}, {'y': b[1] + .05, 'x': b[0], 'z': b[2], 'w': .064, 'd': .067}, {'y': mix(b, a, .5)[1], 'x': mix(b, a, .5)[0], 'z': mix(b, a, .5)[2] - .012, 'w': .077, 'd': .083},
                                     {'y': mix(b, a, .72)[1], 'x': mix(b, a, .72)[0], 'z': mix(b, a, .72)[2] - .012, 'w': .084, 'd': .088}], 22, 4, tone=BOOT).set(bones=[f'calf_{s}', f'foot_{s}'])
    y = mix(b, a, .72)
    cuff = loft(f'boot_cuff_{s}', [{'y': y[1] - .034, 'x': y[0], 'z': y[2] - .012, 'w': .090, 'd': .094}, {'y': y[1] - .026, 'x': y[0], 'z': y[2] - .012, 'w': .097, 'd': .101}, {'y': y[1] + .012, 'x': y[0], 'z': y[2] - .012, 'w': .099, 'd': .103}, {'y': y[1] + .020, 'x': y[0], 'z': y[2] - .012, 'w': .090, 'd': .094}], 22, 2, tone='#6b5648').set(bones=[f'calf_{s}'])
    foot = blob(f'boot_{s}', [('limb', (b[0], .058, b[2] - .035), (b[0] + .006 * x, .060, b[2] + .05), .056, .060), ('limb', (b[0] + .006 * x, .058, b[2] + .05), (t[0] + .012 * x, .056, t[2] + .022), .059, .062), ('cut', 'ball', (b[0], -.36, b[2]), (1, .36, 1))], .012, .035, BOOT).set(bones=[f'foot_{s}', f'ball_{s}'], rough=.55)
    lo, hi = foot.box()
    sole = loft(f'sole_{s}', [{'y': 0, 'x': (lo[0] + hi[0]) / 2, 'z': (lo[2] + hi[2]) / 2, 'w': .070, 'd': (hi[2] - lo[2]) / 2 + .002, 'p': 2.6}, {'y': .020, 'x': (lo[0] + hi[0]) / 2, 'z': (lo[2] + hi[2]) / 2, 'w': .074, 'd': (hi[2] - lo[2]) / 2 + .007, 'p': 2.6}], 26, 1, tone='#1d1a1b').set(bones=[f'foot_{s}', f'ball_{s}'])
    for p in (foot, sole):                                                          # toe and heel turned up a little: a flat sole sinks when the foot rolls
        p.v = [(q[0], q[1] + .42 * max(0., q[2] - t[2] + .03) + .30 * max(0., b[2] - .035 - q[2]), q[2]) for q in p.v]
    return [shaft, cuff, foot, sole]


def coat(r):
    hip, chest, neck = r.at('pelvis'), r.at('spine_03'), r.at('neck_01')
    hem, top = r.at('calf_l')[1] + .075, neck[1]
    rows = [(0, .250, .205, .205), (.10, .243, .198, .200), (.30, .222, .186, .186), (.46, .212, .180, .172), (.60, .214, .180, .164), (.76, .218, .164, .160), (.87, .218, .140, .150), (.94, .196, .116, .134), (1.0, .150, .098, .116), (1.05, .104, .088, .098)]
    main = loft('coat', [{'y': hem + (top - hem) * t, 'z': -.014, 'w': w, 'f': f, 'b': b, 'p': 2.35} for t, w, f, b in rows], 44, 4, tone=OIL)
    inner = loft('coat_hem', [{'y': hem - .014, 'z': -.014, 'w': .249, 'd': .204, 'p': 2.35}, {'y': hem - .004, 'z': -.014, 'w': .259, 'd': .213, 'p': 2.35}, {'y': hem + .024, 'z': -.014, 'w': .257, 'd': .212, 'p': 2.35}, {'y': hem + .032, 'z': -.014, 'w': .246, 'd': .203, 'p': 2.35}], 44, 2, tone=DEEP)
    return main, inner, hem, top


def front(main, y, x):
    """The place of the coat's front at a height."""
    near = [p for p in main.v if p[2] > 0]
    return max(near, key=lambda p: -abs(p[1] - y) * 3 - abs(p[0] - x) * 2 + p[2] * .2)


def trim(r, main, hem, top):
    out = []
    flap = [front(main, hem + (top - hem) * t, .045) for t in (.01, .16, .32, .48, .64, .80)]
    out.append(tube('coat_flap', [add(p, (0, 0, .004)) for p in flap], .036, 10, 5, flat=.22, out=(0, 0, 1), tone=DEEP))
    for i, t in enumerate((.30, .46, .62, .77)):
        p = front(main, hem + (top - hem) * t, .045)
        out.append(lathe(f'button_{i + 1}', [(0, 0), (.017, 0), (.019, .006), (.012, .011), (0, .012)], 14, BRASS).turn(90).move(p[0], p[1], p[2] + .010).set(metal=.7, rough=.35, bones=['spine_02' if t > .5 else 'pelvis']))
    for s, x in (('l', .135), ('r', -.135)):
        p = front(main, hem + (top - hem) * .24, x)
        out.append(box(f'pocket_{s}', .100, .105, .030, (p[0], p[1] - .02, p[2] - .004), .012, OIL).turn(0, 24 * (1 if x > 0 else -1), 0, (p[0], p[1], p[2])).set(bones=['pelvis', f'thigh_{s}']))
        out.append(box(f'pocket_lid_{s}', .112, .036, .034, (p[0], p[1] + .034, p[2] + .001), .012, DEEP).turn(0, 24 * (1 if x > 0 else -1), 0, (p[0], p[1], p[2])).set(bones=['pelvis', f'thigh_{s}']))
    n = r.at('neck_01')
    out.append(loft('scarf', [{'y': n[1] - .055, 'z': n[2] - .004, 'w': .112, 'f': .118, 'b': .104}, {'y': n[1] - .035, 'z': n[2], 'w': .134, 'f': .140, 'b': .122}, {'y': n[1] + .030, 'z': n[2] + .006, 'w': .134, 'f': .142, 'b': .122}, {'y': n[1] + .078, 'z': n[2] + .004, 'w': .112, 'f': .112, 'b': .104}], 30, 4, tone=WOOL).rough_up(.006, .035, 4).set(bones=['neck_01', 'spine_03']))
    return out


def arms(r, s):
    a, b, c = r.at(f'upperarm_{s}'), r.at(f'lowerarm_{s}'), r.at(f'hand_{s}')
    x = 1 if s == 'l' else -1
    sleeve = tube(f'sleeve_{s}', [add(a, (-.060 * x, -.060, 0)), add(a, (-.006 * x, -.022, 0)), mix(a, b, .30), mix(a, b, .8), b, mix(b, c, .45), mix(b, c, .80)], [.060, .076, .079, .073, .072, .071, .076], 20, 5, flat=1.02, out=(0, 0, 1), tone=OIL)
    cuff = tube(f'cuff_{s}', [mix(b, c, .68), mix(b, c, .71), mix(b, c, .90), mix(b, c, .93)], [.076, .087, .091, .080], 20, 3, out=(0, 0, 1), tone=DEEP).set(bones=[f'lowerarm_{s}'])
    return [sleeve, cuff, body.hand(r, s, 1.28, SKIN).set(name=f'hand_{s}')]


def head(r):
    """A large, kind, weathered head: the landmarks say what is his, and the rest is anybody's."""
    lm = body.marks({'nose tip': (0, -.004, .016), 'nose under': (0, -.005, .012), 'nose tip side': (.009, -.002, .010), 'nostril': (.006, 0, .004), 'nose side': (.004, 0, .002), 'cheek': (.004, 0, .004), 'cheekbone': (.004, 0, .003), 'jaw corner': (.004, -.002, 0),
                     'chin': (0, 0, -.006), 'hollow': (.006, 0, .002), 'brow': (0, -.002, .003)}, body.OLD, scale=1.42)
    k = 1.42
    parts = [body.head(lm, tone=SKIN), *body.eyes(lm, r=.0178, open_=.80, white='#f0e9dc', iris='#2f6f78', lid='#c98866', out=.0036, wide=1.05), *body.ears(lm, .066, '#cf8d6c')]
    for x, n in ((1, 'l'), (-1, 'r')):
        y, z = lm['brow'][1], lm['brow'][2]
        parts.append(tube(f'brow_{n}', [(.018 * x, y + .013, z + .006), (.046 * x, y + .016, z + .007), (.078 * x, y - .002, z - .020)], [.011, .014, .007], 10, 5, flat=.75, out=(0, 0, 1), tip=True, tone=BEARD))
        m = lm['upper lip']
        parts.append(tube(f'moustache_{n}', [(.004 * x, m[1] + .010, m[2] + .016), (.030 * x, m[1] + .007, m[2] + .016), (.062 * x, m[1] - .010, m[2] - .010), (.086 * x, m[1] - .008, m[2] - .034)], [.015, .019, .014, .006], 12, 5, flat=.85, out=(0, 0, 1), tip=True, tone='#f4ecda'))
    c, j = lm['chin'], lm['jaw']
    parts.append(blob('beard', [('limb', (.088, .085, -.002), (.070, .030, .050), .022, .030), ('limb', (-.088, .085, -.002), (-.070, .030, .050), .022, .030), ('limb', (.070, .030, .050), (0, .012, c[2] - .016), .034, .044), ('limb', (-.070, .030, .050), (0, .012, c[2] - .016), .034, .044),
                                ('limb', (.030, .002, c[2] - .026), (.008, -.074, c[2] - .012), .042, .012), ('limb', (-.030, .002, c[2] - .026), (-.006, -.066, c[2] - .012), .042, .012)], .0125, .03, BEARD))
    hair = [blob('hair', [('limb', (.094, .120, -.030), (.088, .070, -.075), .026, .034), ('limb', (-.094, .120, -.030), (-.088, .070, -.075), .026, .034), ('limb', (.088, .070, -.075), (0, .052, -.135), .034, .044), ('limb', (-.088, .070, -.075), (0, .052, -.135), .034, .044),
                          ('limb', (.082, .055, -.085), (.088, .012, -.092), .026, .008), ('limb', (-.082, .055, -.085), (-.088, .012, -.092), .026, .008), ('limb', (.045, .045, -.125), (.050, -.004, -.140), .030, .008), ('limb', (-.045, .045, -.125), (-.050, -.004, -.140), .030, .008), ('limb', (0, .045, -.135), (0, -.012, -.150), .030, .008)], .0125, .03, BEARD)]
    for p in parts + hair: p.bones = ['head']
    for p in (out := body.place(r, parts + hair + hat(lm), scale=1.3)): p.move(0, -.046, -.004)
    return out


def hat(lm):
    """A sou'wester: a soft crown and a brim that is long behind, so that the rain does not go down the neck."""
    y = lm['forehead'][1] + .006
    crown = loft('hat', [{'y': y - .012, 'z': -.012, 'w': .128, 'f': .146, 'b': .150}, {'y': y + .030, 'z': -.014, 'w': .128, 'f': .142, 'b': .148}, {'y': y + .078, 'z': -.018, 'w': .112, 'f': .120, 'b': .130}, {'y': y + .112, 'z': -.022, 'w': .074, 'f': .078, 'b': .086}, {'y': y + .124, 'z': -.024, 'w': .022, 'd': .024}], 32, 4, tone=OIL)
    band = loft('hat_band', [{'y': y - .006, 'z': -.012, 'w': .131, 'f': .149, 'b': .153}, {'y': y + .002, 'z': -.012, 'w': .137, 'f': .155, 'b': .159}, {'y': y + .022, 'z': -.013, 'w': .136, 'f': .153, 'b': .158}, {'y': y + .028, 'z': -.013, 'w': .130, 'f': .146, 'b': .151}], 32, 2, tone=DEEP)
    n, v = 40, []
    for r, drop in ((.90, .000), (1.0, .002), (1.24, -.010), (1.40, -.030), (1.44, -.040), (1.38, -.040), (1.20, -.022), (.94, -.010)):
        for i in range(n):
            a = math.tau * i / n
            back = max(0., -math.cos(a))
            k = 1 + (r - 1) * (.62 + 1.15 * back)
            v.append((math.sin(a) * .131 * k, y - .002 + drop * (1 + 2.6 * back) + (.012 * max(0., math.cos(a)) if r > 1.2 else 0), -.012 + math.cos(a) * .150 * k))
    f = []
    for j in range(8):
        for i in range(n):
            a, b, c, d = j * n + i, j * n + (i + 1) % n, (j + 1) % 8 * n + i, (j + 1) % 8 * n + (i + 1) % n
            f += [(a, c, b), (b, c, d)]
    from forge.shape import Part, closed
    brim = closed(Part('hat_brim', v, f, OIL)).set(crease=70)
    return [p.set(bones=['head']) for p in (crown, band, brim)]


def legs(r, s):
    a, b = r.at(f'thigh_{s}'), r.at(f'calf_{s}')
    x = 1 if s == 'l' else -1
    return tube(f'trousers_{s}', [add(a, (-.02 * x, .06, 0)), a, mix(a, b, .5), b, mix(b, r.at(f'foot_{s}'), .36)], [.085, .096, .092, .078, .064], 18, 4, out=(0, 0, 1), tone=WOOL)


def build(bank, out, clips, faces=12000):
    r = rig_for(bank)
    main, hem_, low, top = coat(r)
    parts = [main, hem_, *trim(r, main, low, top), *head(r)]
    for s in 'lr': parts += [*boots(r, s), legs(r, s), *arms(r, s)]
    for p in parts:
        if p.name.startswith(('coat', 'sleeve', 'cuff', 'hat', 'pocket')): p.set(rough=.42)
        elif not p.name.startswith(('button', 'boot', 'eye')): p.set(rough=.88)
    parts = thin(parts, faces, lambda p: 5 if p.name.startswith(('eye', 'lid', 'brow', 'moustache')) else 3 if p.name == 'face' else 1)
    shade(parts, strength=.62, dark=(.50, .40, .50))
    glb.write(out, parts, r, clips, 'keeper')
    return parts, r
