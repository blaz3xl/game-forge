"""
A whole person in the anime of the nineties: sharp chin, tall eyes, angular spikes with a zigzag light, open jacket, trousers, fingerless gloves, belt and bag, boots, solid black folds. COPY IT and change what is at the top, each number read on YOUR sheets.

    $F example person-90s ID        puts it in forge/things/ID/build.py
    $F build ID                  writes forge/things/ID/out/ID.glb, in about twenty seconds

Heights and widths in metres: dots of the turnaround, from the sole, times HEIGHT / dots from the sole to the top of the hair. For somebody young in a dress, modern: anime_person.py.
"""
import math
import os
import sys
from pathlib import Path

import numpy as np

import forge
from forge import body, cel, garb, glb
from forge.rig import Rig
from forge.shape import box, join

# ---------------------------------------------------------------- WHAT CHANGES FROM ONE PERSON TO ANOTHER
H = 1.70                                                         # height, from the game
LENGTHS = {'clavicle': .74, 'thigh': 1.07, 'calf': 1.05}         # turnaround: narrow shoulders, long legs (1 is a real person)
BODY = dict(shoulders=.95, chest=.88, waist=.92, hips=.95)       # turnaround: how wide, beside a grown person
SKIN, HAIR, LIGHT, IRIS = '#f3b888', '#2d2a45', '#67659e', '#1f559a'      # head sheet, where no shade falls
JACKET, CUFF, LINING, SHIRT, SHIRT_FOLD, SHIRT_IN = '#d0534b', '#d6665f', '#7a2a2e', '#ecdab8', '#8d8474', '#b9ab8b'
TROUSERS, LEATHER, FLAP, METAL, STUD, SOLE, GLOVE, BAND = '#332f4b', '#7e4b33', '#875139', '#8f8a80', '#a79c8b', '#4a2a1c', '#543b2f', '#4a352c'
SPIKES, FACE = None, 'nineties'                                  # head sheet: the spikes, a copy of cel.SHORT with its rows changed; None, as they come
BELT, HEM, CUFFS, TROUSER_END = 1.090, 1.125, (1.03, 1.36), .285 # turnaround: belt, end of the jacket, from where to where its cuff goes (1 elbow, 2 wrist), end of the trousers
OPEN = ((1.44, .030), (1.36, .048), (1.28, .056), (1.20, .060), (HEM, .076))      # turnaround: how far open the jacket is, (height, half width)
SLEEVE = lambda t: 1.04 + .24 * min(1, max(0, t / .8)) + .12 * min(1, max(0, t - .8))      # how much wider than the arm, 0 the shoulder, 1 the elbow
LEG = lambda t: .80 + .26 * max(0, min(1, (t - .16) / .34)) + .16 * max(0, min(1, (t - .50) / .14)) - .40 * max(0, min(1, (t - .69) / .07))      # the same for the trousers, 0 the hip, 1 the ankle: full at the calf, gathered in the boot
# the collar of the jacket, half of it from the front to the nape: (where it is born, where its edge is); the third number of the first one is counted from the chest
COLLAR = [((.046, 1.420, -.010), (.112, 1.418, -.014)), ((.058, 1.450, -.006), (.112, 1.424, -.030)), ((.060, 1.470, -.060), (.102, 1.416, -.086)), ((.036, 1.476, -.102), (.062, 1.404, -.134)), ((0, 1.477, -.112), (0, 1.396, -.146))]
POINT = ((.040, 1.345, -.003), (.058, 1.350, -.002))             # and its point in front (the third number, from the chest)
# folds, one wedge each: (the places it goes through, how wide at each: 0 where it ends in a point, which side is fuller). On a sleeve, (how far down the arm, degrees round it); on the rest, (side it is seen from, across, height)
ARM_FOLDS = [([(.26, -52), (.50, -22), (.84, 8)], [.030, .016, 0], .4), ([(1.08, -62), (.88, -30), (.58, 2)], [.030, .016, 0], -.4), ([(1.08, 74), (.90, 58), (.66, 50)], [.022, .012, 0], 0), ([(.26, 232), (.50, 204), (.84, 172)], [.030, .016, 0], .4), ([(1.08, 242), (.88, 210), (.58, 178)], [.030, .016, 0], -.4)]
SIDE_FOLDS = [([(.136, 1.268), (.110, 1.222), (.096, 1.150)], [.018, .018, 0], 0), ([(.108, HEM), (.096, 1.175), (.070, 1.235)], [.024, .014, 0], 0)]
BACK_FOLDS = [([(-.132, 1.272), (-.104, 1.260), (-.030, 1.238), (.088, 1.172)], [0, .036, .028, 0], -.4), ([(.134, 1.275), (.108, 1.228), (.092, 1.160)], [.014, .016, 0], 0), ([(-.100, HEM), (-.085, 1.165), (-.050, 1.205)], [.022, .012, 0], 0)]
SHIRT_FOLDS = [([(-.05, 1.235), (.0, 1.262)], [.020, 0]), ([(.055, 1.225), (.02, 1.205)], [.016, 0]), ([(-.05, 1.125), (.03, 1.135)], [.010, 0])]
LEG_FOLDS = [('front', [(.003, .868), (.030, .905), (.072, .958)], [.013, .010, 0]), ('front', [(.014, .815), (.030, .735), (.052, .620)], [0, .016, 0]), ('front', [(.158, .505), (.112, .545), (.050, .610)], [.034, .019, 0]), ('front', [(.064, .300), (.080, .385), (.114, .490)], [.028, .024, 0]), ('front', [(.070, 1.070), (.084, .990), (.094, .860)], [.007, .005, 0]),
             ('back', [(.002, .890), (.050, .893), (.125, .922)], [.020, .014, 0]), ('back', [(.014, .815), (.032, .735), (.056, .620)], [0, .016, 0]), ('back', [(.020, .480), (.066, .512), (.128, .590)], [.030, .022, 0]), ('back', [(.064, .300), (.082, .390), (.118, .480)], [.026, .022, 0]),
             ('side', [(-.020, .560), (.004, .650), (.026, .770)], [0, .018, 0]), ('side', [(.060, .300), (.020, .395), (-.020, .500)], [.024, .018, 0])]
BAG = (.118, .985)                                               # turnaround: middle of the bag on the hip, across and height
CLIPS = ['Idle', 'Walk', 'Run', 'Attack_1H']                     # names of the bank
FACES = int(os.environ.get('FACES', 0))                           # 0: everything, she is seen near. `build ID --faces 9000`: the same one for afar, in ID.9000.glb
# ---------------------------------------------------------------- FROM HERE ON, THE SAME FOR EVERYBODY WHO WEARS THESE THINGS

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / 'out' / (Path(__file__).resolve().parent.name + '.glb')
rig = Rig(str(Path(forge.__file__).resolve().parents[2] / 'assets' / 'bank' / 'starter-human.glb')).fit(.97 * H / 1.80, LENGTHS).hands(H)
rig.stance(arms=58)
lm, head = cel.head(FACE, SKIN, HAIR, IRIS, light=LIGHT, table=SPIKES)
body.place(rig, head, lm)
g = garb.Body(rig, **BODY)
parts = [*head, body.neck(rig, .70, SKIN)]

# --- the shirt and its close collar
shirt = g.trunk(loose=.004, faces=900).cut(g.above(BELT - .01), g.throat(.040), lambda v: np.maximum(1.365 - v[:, 1], v[:, 2] + .075))
parts += [shirt.part('top', SHIRT), g.collar(.0, .082, 1.16, ahead=.010, faces=200).thick(.005).part('collar', SHIRT, inside=SHIRT_IN)]
parts += [shirt.ink(f'fold_top{i}', [('front', *q) for q in way], wide, SHIRT_FOLD) for i, (way, wide) in enumerate(SHIRT_FOLDS)]

# --- the jacket: trunk and arms in one skin, cut open in front; its collar, a flat piece with its own clean edge; its cuffs turned up
skin = g.trunk(True, loose=.013, faces=1700, sleeve=SLEEVE, to=1.5, hang=.86)
coat = skin.cut(g.hem(HEM), g.open_(*OPEN), g.throat(.052), g.along('l', 1.10), g.along('r', 1.10))
parts.append(coat.thick(.006).part('coat', JACKET, inside=LINING))
chest = coat.place(('front', .078, 1.365))[0][2] + .012                                   # how far ahead the chest is there
ahead = [[(a, b, chest + c) for a, b, c in COLLAR[0]], *COLLAR[1:]]
half = [np.array(c, float) for c in ahead]
whole = half + [c * [-1, 1, 1] for c in half[-2::-1]]
at = garb._rows([(i, *c.ravel()) for i, c in enumerate(whole)])
q = at(np.linspace(0, len(whole) - 1, 17)).reshape(-1, 2, 3)
end = np.array([(a, b, chest + c) for a, b, c in POINT])
q = np.concatenate([[end], q, [end * [-1, 1, 1]]])
rows = [[a, (a + b) / 2 + (0, .004, 0), b] for a, b in q]
lapel = g.sheet(rows, coat, .004).part('lapel', JACKET, inside=JACKET)
lapel.line = [.7] * len(lapel.v)
parts += [lapel, g.sheet(rows, coat, .0).border('fold_lapel', .0042)]
parts += [coat.ink(f'fold_back{i}', [('back', *p) for p in way], wide, lean=lean) for i, (way, wide, lean) in enumerate(BACK_FOLDS)]
for s, k in (('l', 1), ('r', -1)):
    parts.append(skin.cut(g.after(s, CUFFS[0]), g.along(s, CUFFS[1])).out(.009).thick(.008).part(f'cuff_{s}', CUFF, inside=LINING))
    parts += [coat.ink(f'fold_arm{i}_{s}', [g.by_arm(s, t, turn, far=.055) for t, turn in way], wide, lean=lean) for i, (way, wide, lean) in enumerate(ARM_FOLDS)]
    parts += [coat.ink(f'fold_side{i}_{s}', [('front', k * a, b) for a, b in way], wide, lean=lean * k) for i, (way, wide, lean) in enumerate(SIDE_FOLDS)]

# --- trousers and belt
pants = g.legs(loose=.008, faces=1550, shape=LEG).cut(g.below(BELT + .03), g.above(TROUSER_END))
parts += [pants.part('trousers', TROUSERS), pants.ink('seam', [('front', 0, BELT), ('front', 0, .99), ('front', 0, .90)], [.003, .003, .003])]
for s, k in (('l', 1), ('r', -1)):
    side = 'left' if k > 0 else 'right'
    low = 0 if k > 0 else -.022                                                            # the two legs not as in a mirror
    for i, (w, way, wide) in enumerate(LEG_FOLDS): parts.append(pants.ink(f'fold_leg{i}_{s}', [(side if w == 'side' else w, a if w == 'side' else k * a, b + (low if b < .8 else 0)) for a, b in way], wide))
    parts.append(pants.cut(lambda v: TROUSER_END + .014 + .010 * np.sin(v[:, 0] * 95 + v[:, 2] * 60) - v[:, 1], lambda v, k=k: v[:, 0] * k).out(.0022).part(f'fold_hem_{s}', garb.INK).set(unlit=True))
belt = g.ring(pants, BELT, .036, .007, .005)
parts.append(belt.part('belt', LEATHER))
bz = belt.place(('front', 0, BELT))[0][2] + .004
hips = [rig.names[rig.role('hips')]]
bar = lambda w, h, a, b: box('b', w, h, .008, (a, BELT + b, bz), .002)
buckle = join('buckle', bar(.042, .007, 0, .018), bar(.042, .007, 0, -.018), bar(.007, .042, .019, 0), bar(.007, .042, -.019, 0)).set(bones=hips)
buckle.tones = [METAL] * len(buckle.f)
parts.append(buckle)

# --- the bag on the hip, turned as the hip is there, and its two straps
p, way, _ = pants.place(('front', *BAG))
yaw = math.atan2(way[0], way[2])
c = p + np.array([math.sin(yaw), 0, math.cos(yaw)]) * .030
for name, w, h, d, up, out, tone in (('satchel', .092, .140, .046, -.010, 0, LEATHER), ('flap', .098, .076, .052, .028, .001, FLAP), ('stud', .014, .014, .006, .004, .029, STUD)):
    parts.append(box(name, w, h, d, (0, up, out), .003, tone).turn(0, math.degrees(yaw), 0).move(*map(float, c)).set(bones=hips))
straps = [[('front', .032, BELT), ('front', .072, BELT - .038), ('front', .104, BELT - .070)], [('left', -.060, BELT), ('left', -.02, BELT - .040), ('left', .030, BELT - .070)]]
for i, way in enumerate(straps): parts += [pants.ink(f'strap{i}', way, [.022] * 3, LEATHER, off=.0125).set(unlit=False), pants.ink(f'fold_strap{i}', way, [.029] * 3, off=.0105)]

# --- arms, fingerless gloves, boots with heel, sole and two creases
for s, k in (('l', 1), ('r', -1)):
    arm, hand, knuckles = g.arm(s, faces=260), g.hand(s, faces=400), g.knuckles(s)
    parts += [arm.cut(g.after(s, 1.05), g.along(s, 1.97)).part(f'arm_{s}', SKIN), arm.cut(g.after(s, 1.80), g.along(s, 1.96)).out(.006).thick(.004).part(f'band_{s}', BAND)]
    parts += [hand.cut(lambda v: .006 - knuckles(v)).part(f'fingers_{s}', SKIN), hand.cut(knuckles).out(.0014).part(f'glove_{s}', GLOVE)]
    boot = g.boot(s, faces=380)
    parts += [boot.part(f'boot_{s}', LEATHER), boot.cut(lambda v: np.where(v[:, 2] < g.j['footl'][2] + .022, .034, .017) - v[:, 1]).out(.004).part(f'sole_{s}', SOLE)]
    a, side = k * .082, 'left' if k > 0 else 'right'
    parts += [boot.ink(f'fold_boot0_{s}', [('front', a - .03, .155), ('front', a, .140), ('front', a + .032, .152)], [0, .010, 0]), boot.ink(f'fold_boot1_{s}', [(side, -.085, .120), (side, -.045, .132), (side, -.005, .118)], [0, .012, 0])]

# --- the dark line, uneven as a brush leaves it, and the file. Her Idle is a fighter's stance, and she is one: for somebody who waits, rig.calm(parts=parts)
if FACES: cel.lighter(parts, FACES)
parts += cel.lines(parts, wide=.0042, face=.0022, uneven=.7)
OUT.parent.mkdir(parents=True, exist_ok=True)
if FACES: OUT = OUT.with_suffix(f'.{FACES}.glb')
faces = glb.write(str(OUT), parts, rig, clips=CLIPS)
print(f'{OUT}: {faces} faces, {sum(len(p.f) for p in parts if p.hull)} of them the line, {OUT.stat().st_size // 1024} KB')
