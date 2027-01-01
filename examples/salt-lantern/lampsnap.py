"""A crab that has made its home in a lost ship's lamp, on the many-legged bones of the starter bank: its front legs became claws."""
import math

from forge import glb
from forge.rig import Rig
from forge.shape import add, blob, lathe, loft, mix, mul, shade, sub, thin, tube, unit

SHELL, BELLY, TIP, BRASS, LIT, INK = '#b8512f', '#e2a77c', '#f0dcc0', '#a87c34', '#ffd583', '#1d1a1b'


def rig_for(bank):
    r = Rig(bank)
    return r.fit(.52, {'leg_a_1': .62, 'leg_a_2': .55, 'leg_a_3': .62, 'leg_b': .80, 'leg_c': .76, 'leg_d': .76})


def leg(r, row, s):
    a, b, c, d = (r.at(f'leg_{row}_{n}_{s}') for n in ('1', '2', '3', 'tip'))
    out = []
    for n, (p, q, w0, w1, tone) in enumerate(((a, b, .030, .044, SHELL), (b, c, .042, .032, SHELL), (c, d, .030, .004, TIP)), 1):
        k = unit(sub(q, p))
        out.append(tube(f'leg_{row}{n}_{s}', [add(p, mul(k, -.012)), mix(p, q, .18), mix(p, q, .62), q if n == 3 else add(q, mul(k, .006))], [w0 * .7, w0, w1, w1 * .8], 14, 4, flat=.82, out=(0, 1, 0), tip=n == 3, tone=tone).set(bones=[f'leg_{row}_{n}_{s}']))
    return out


def claw(r, s):
    """The front leg ends in a heavy pincer: the fixed finger and the one above it."""
    a, b, c, d = (r.at(f'leg_a_{n}_{s}') for n in ('1', '2', '3', 'tip'))
    k, x = unit(sub(d, c)), 1 if s == 'l' else -1
    big = .92 if s == 'r' else .74
    at = lambda f, up, side=0.: add(add(c, mul(k, f * big)), (side * x, up * big, 0))
    arm = [tube(f'claw_arm1_{s}', [a, mix(a, b, .4), b], [.030, .040, .040], 14, 4, tone=SHELL).set(bones=[f'leg_a_1_{s}']), tube(f'claw_arm2_{s}', [b, mix(b, c, .5), c], [.036, .046, .040], 14, 4, tone=SHELL).set(bones=[f'leg_a_2_{s}'])]
    palm = blob(f'claw_{s}', [('limb', at(.0, .0), at(.10, .012), .050 * big, .078 * big), ('limb', at(.12, -.020), at(.25, -.050), .056 * big, .016 * big)], .014, .03, SHELL).set(bones=[f'leg_a_3_{s}'])
    thumb = tube(f'claw_finger_{s}', [at(.09, .052), at(.17, .125), at(.26, .125), at(.32, .060)], [.040 * big, .042 * big, .028 * big, .006], 14, 5, out=(x, 0, 0), tip=True, tone=TIP).set(bones=[f'leg_a_3_{s}'])
    return arm + [palm, thumb]


def lamp(y, z):
    """The lamp it lives in, tilted back: foot, glass, four bars, hood and ring."""
    bits = [lathe('lamp_foot', [(0, 0), (.150, 0), (.162, .012), (.162, .034), (.132, .050), (.118, .066), (0, .066)], 28, BRASS),
            lathe('lamp_glass', [(0, .060), (.104, .064), (.124, .120), (.126, .190), (.108, .256), (0, .258)], 28, LIT).set(rough=.3, glow=.75),
            lathe('lamp_hood', [(0, .250), (.128, .250), (.136, .262), (.126, .284), (.074, .322), (.044, .334), (.044, .352), (0, .356)], 28, BRASS)]
    for i in range(6):
        a = math.tau * i / 6
        bits.append(tube(f'lamp_bar_{i + 1}', [(math.cos(a) * .126, .050, math.sin(a) * .126), (math.cos(a) * .144, .150, math.sin(a) * .144), (math.cos(a) * .126, .262, math.sin(a) * .126)], .0095, 7, 4, tone=BRASS))
    bits.append(tube('lamp_ring', [(math.cos(a) * .046, .392 + math.sin(a) * .046, 0) for a in (math.tau * i / 16 - 1.57 for i in range(17))], .009, 7, 1, tone=BRASS))
    for p in bits:
        if not p.glow: p.set(metal=.55, rough=.42)
    return [p.turn(-16, 0, 7).move(0, y, z).set(bones=['spine_1']) for p in bits]


def build(bank, out, clips, faces=9000):
    r = rig_for(bank)
    m, h = r.at('spine_1'), r.at('head')
    y = m[1] + .035
    shell = loft('shell', [{'y': y - .050, 'z': .020, 'w': .120, 'd': .110}, {'y': y - .020, 'z': .020, 'w': .205, 'f': .165, 'b': .160}, {'y': y + .020, 'z': .018, 'w': .236, 'f': .190, 'b': .185}, {'y': y + .060, 'z': .010, 'w': .205, 'f': .160, 'b': .165}, {'y': y + .088, 'z': 0, 'w': .130, 'd': .110}, {'y': y + .098, 'z': 0, 'w': .040, 'd': .036}], 36, 4, tone=SHELL).set(bones=['spine_1'])
    lo = y + .008
    shell.tones = [BELLY if sum(shell.v[i][1] for i in f) / 3 < lo else SHELL for f in shell.f]
    rim = loft('shell_rim', [{'y': y + .002, 'z': .018, 'w': .228, 'f': .183, 'b': .178}, {'y': y + .008, 'z': .018, 'w': .247, 'f': .201, 'b': .196}, {'y': y + .024, 'z': .018, 'w': .247, 'f': .201, 'b': .196}, {'y': y + .032, 'z': .018, 'w': .228, 'f': .183, 'b': .178}], 36, 2, tone='#8f3c22').set(bones=['spine_1'])
    parts = [shell, rim, *lamp(y + .070, -.030)]
    for i, (x, z) in enumerate(((.15, .09), (-.16, .07), (.17, -.04), (-.15, -.08), (.07, .145), (-.06, .15))):
        parts.append(blob(f'barnacle_{i + 1}', [('ball', (x, y + .060, z), (.022, .018, .022))], .010, .01, TIP).set(bones=['spine_1']))
    for s, x in (('l', 1), ('r', -1)):
        foot, top = (x * .060, y + .040, .165), (x * .085, y + .165, .215)
        parts += [tube(f'stalk_{s}', [foot, mix(foot, top, .5), top], [.021, .015, .018], 12, 4, tone=SHELL).set(bones=['head']), blob(f'eye_{s}', [('ball', top, (.040, .042, .040))], .011, .01, '#f4ecda').set(bones=['head'], rough=.25),
                  blob(f'pupil_{s}', [('ball', add(top, (x * .004, .002, .030)), (.019, .024, .016))], .007, .01, INK).set(bones=['head'], rough=.15), tube(f'eyelid_{s}', [add(top, (-.040, .022 + .010 * x, .006)), add(top, (0, .036, .030)), add(top, (.040, .022 - .010 * x, .006))], .0125, 8, 5, tone='#8f3c22').set(bones=['head'])]
        t = r.at(f'teeth_{s}')
        parts.append(tube(f'mouth_{s}', [(x * .052, y - .002, .180), (x * .050, y - .020, .222), (x * .018, y - .034, .232)], [.020, .019, .006], 10, 4, tip=True, tone=BELLY).set(bones=[f'teeth_{s}']))
        for row in 'bcd': parts += leg(r, row, s)
        parts += claw(r, s)
    for p in parts:
        if not p.metal and p.rough == .85: p.set(rough=.62)
    parts = thin(parts, faces, lambda p: 4 if p.name.startswith(('eye', 'pupil')) else 1)
    shade(parts, strength=.6, dark=(.50, .38, .46))
    glb.write(out, parts, r, clips, 'lampsnap')
    return parts, r
