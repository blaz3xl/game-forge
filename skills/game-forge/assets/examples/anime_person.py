"""
A whole anime person, young and smiling: face, tousled hair, dress with a skirt that swings, flying scarf, satchel, boots, dark line, real clips. It works as it is: COPY IT, and change what is at the top, each number read on YOUR sheets.

    $F example person ID        puts it in forge/things/ID/build.py
    $F build ID                  writes forge/things/ID/out/ID.glb, in about twenty seconds

Places are written in DOTS OF THE SHEET, as you read them on the picture: x to the right, y downwards. Nothing has to be converted. This one is nobody: her sheets do not exist. For trousers, an open jacket and the nineties: anime_person_90s.py.
"""
import math
import os
import sys
from pathlib import Path

import numpy as np

import forge
from forge import body, cel, garb, glb
from forge.rig import Rig
from forge.shape import box, join, loft, plate, tube

# ---------------------------------------------------------------- WHAT CHANGES FROM ONE PERSON TO ANOTHER
H = 1.60                                                        # height to the top of the hair, metres: from the game
# sheet "turnaround", the figure seen from the front
TOP, SOLE, MID, CHIN_T = 42, 988, 279, 200                      # top of the hair (not the lock that stands up), soles, middle line, chin
NECK, BUST, WAIST, HEM, SHORTS_END = 252, 330, 388, 590, 606    # collar, chest, belt, end of the skirt, end of the shorts
SOCK, BOOT_TOP = 849, 880                                       # top of the sock, top of the boot
SKIRT_WIDE, SKIRT_DEEP, PLEATS = 120, 96, 7                     # half the width of the hem from the front, and from the side; how many folds
BODY = dict(shoulders=.80, chest=.68, waist=.68, hips=.86, bust=.5, arms=.88, legs=.82)      # 1 is a grown person: lay the figure beside the sheet and change what is too wide
SLEEVE, SLEEVE_WIDE = .46, 1.40                                 # where the sleeve ends (1 the elbow, 2 the wrist), and how much wider than the arm
STRAP = [(326, 252), (290, 330), (262, 388)]                    # the strap over the chest, from the shoulder to the belt; [] for none
BAG, BAG_TURN = (176, 490), -28                                 # middle of the satchel; degrees it looks aside
TAILS = [[(338, 215), (372, 214), (413, 236), (452, 258)], [(338, 222), (368, 240), (408, 275), (444, 320)]]      # the two ends of the scarf, from the knot to the point
# sheet "head", the one seen from the front
CROWN, CHIN, AXIS = 118, 636, 338                               # top of the hair, chin, middle line
EYE, EYE_WIDE, EYE_TALL = (428, 447), 81, 82                    # middle of the eye on the right of the picture, its width and its height
BROW, MOUTH, MOUTH_WIDE, NOSE, CHEEK = (424, 347), 545, 74, 503, (430, 511)
LAUGH, SMILE = 1.1, .0035                                       # the mouth: 0 shut, 1 open; how much its corners rise, metres
FACE = {'jaw': (.002, .003, 0), 'jaw corner': (.013, -.002, 0), 'chin side': (-.001, .002, 0), 'behind jaw': (.006, 0, 0), 'cheek': (.002, 0, 0), 'hollow': (.005, 0, 0)}      # the outline of the face, metres added: `cel.against` says them
ROUNDER, POINTED = 1.06, .95                                    # the face from side to side (above 1 younger); the chin (below 1 sharper)
# the hair: one row, one lock. (degrees round the head, 0 in front, to HER left; degrees down from the crown where it begins to be seen; height of its point over the chin; width; degrees its point goes round; how far its point stands out)
LOCKS = [
    (4, 9, .098, .092, -6, .004), (32, 10, .110, .050, 6, .006), (-26, 10, .116, .040, -5, .006), (-16, 40, .112, .028, -3, .002),
    (43, 12, .050, .062, 8, .003), (-43, 12, .056, .062, -8, .003), (66, 16, .060, .080, 4, .014), (-64, 16, .066, .080, -4, .014), (76, 44, .140, .066, 24, .036), (-76, 44, .146, .066, -24, .036),
    (94, 36, .036, .092, 4, .020), (-94, 36, .040, .092, -4, .020), (122, 44, .022, .096, 2, .024), (-122, 44, .026, .096, -2, .024), (152, 42, .036, .096, 2, .018), (-152, 42, .034, .096, -2, .018), (180, 30, .018, .102, 0, .010),
    (118, 42, .120, .074, 14, .034), (-118, 42, .124, .074, -14, .034),
]
SMOOTH = None                                                   # smooth hair that ends in one line, instead of LOCKS: dict(long_=.02) ends 2 cm over the chin, below 0 under it; the rest in cel.smooth
MASS = dict(top=.262, side=.118, front=.114, back=.142)         # the round of the hair: its top over the chin, its half width, how far before and behind the middle of the head
STANDING = dict(at=(.004, .255, .004), tall=.040, wide=.016, to=-.022)      # the lock that stands up by itself; None for none
SKIN, IRIS, IRIS_DARK, BROW_TONE = '#ffd2aa', '#3f8f78', '#17443f', '#274a52'                       # colours: read on the sheet where no shade falls
HAIR, HAIR_DARK, GLEAM = '#3f8fa0', '#28586e', '#9fdbe0'
DRESS, DRESS_DARK, SCARF, LEATHER, FLAP, BOOT, SOLE_TONE, WHITE, SHORTS, METAL, LINE = '#e2913f', '#a85c35', '#f4ead2', '#7b4a35', '#8d573e', '#5b4a63', '#3c3145', '#fbf6ee', '#4b3550', '#ffd34a', '#231a33'
CLIPS = ['Idle', 'Walk', 'Jog', 'Jump_Start', 'Jump_Air', 'Jump_Land']       # names of the bank: change them to those the game asks for with rig.join(NEW NAME, OLD NAME)
SEEN = 0                                                        # how many dots high she stands on the screen of the game; under 320 her eyes and brows are drawn larger. Set it LAST, when the face is that of its sheet: 0 is the sheet
FACES = int(os.environ.get('FACES', 0))                           # 0: everything, she is seen near. `build ID --faces 9000`: the same one for afar, in ID.9000.glb
# ---------------------------------------------------------------- FROM HERE ON, THE SAME FOR EVERYBODY WHO WEARS THESE THINGS

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / 'out' / (Path(__file__).resolve().parent.name + '.glb')
SHEET = Path(__file__).resolve().parent / 'sheets' / 'head.png'
m = H / (SOLE - TOP)                                            # metres in a dot of the turnaround
y = lambda px: (SOLE - px) * m
x = lambda px: (px - MID) * m
k = (CHIN_T - TOP) * m / (CHIN - CROWN)                         # and in a dot of the head sheet, over the chin and from the middle
hy, hx = lambda px: (CHIN - px) * k, lambda px: abs(px - AXIS) * k

# --- the bones: those of the bank, with its movements
rig = Rig(str(Path(forge.__file__).resolve().parents[2] / 'assets' / 'bank' / 'starter-human.glb')).fit(.965 * H / 1.80, {'clavicle': .70}).hands(H)
rig.stance(arms=57)

# --- the head, made with its chin at 0
lm = cel.face(FACE, chin=POINTED, scale=(CHIN_T - TOP) * m / .263, wide=ROUNDER)
face = cel.quiet(cel.calm(body.head(lm, tone=SKIN, soft=.10, across=28, down=24), .97, .9))
big, near = cel.size_of(face), cel.larger(SEEN)
head = [face, cel.button(face), *[p.move(0, -.014, -.006) for p in body.ears(lm, tall=.054, tone=SKIN, around=8)]]
head += cel.eyes(face, iris=IRIS, dark=IRIS_DARK, at=(hx(EYE[0]) / big * (1 + near) / 2, hy(EYE[1]) / big), wide=EYE_WIDE * k / big * near, tall=EYE_TALL * k / big * near, tilt=2., round_=.95, iris_=.285, upper=1.1, corner=.9, line=LINE)
head += cel.brows(face, BROW_TONE, at=(hx(BROW[0]) / big, (hy(BROW[1]) + (near - 1) * EYE_TALL * k / 2) / big), wide=.036 * near, thick=.0026 * near ** 3, tilt=-3, bow=.005)
head += [cel.mouth(face, wide=MOUTH_WIDE * k / big, open_=LAUGH, smile=SMILE, at=hy(MOUTH) / big, line=LINE), *cel.blush(face, at=(hx(CHEEK[0]) / big, hy(CHEEK[1]) / big))]
head += [cel.drawn(face, 'nose_mark', lambda u: (.0011 * math.sin(math.pi * u), hy(NOSE) - .005 * u), lambda u: (-.0011 * math.sin(math.pi * u), hy(NOSE) - .005 * u), cel.shade(SKIN, .5), .001, 6, 1)]
hair = cel.smooth(face, HAIR, dark=HAIR_DARK, **SMOOTH) if SMOOTH else cel.tousled(face, HAIR, LOCKS, round_=MASS, dark=HAIR_DARK)
head += hair + ([cel.flick(face, HAIR, **STANDING)] if STANDING else [])
for i, (side, wide, way) in enumerate(((-.012, .16, (0, 0, 1)), (0, .17, (0, 0, -1)), (.035, .13, (1, 0, 0)), (-.035, .13, (-1, 0, 0)))):
    head.append(cel.gleam(hair, GLEAM, at=(side, MASS['top'] * .80), wide=wide, high=.026, teeth=3, zigzag=.3, face=way, name=f'gleam{i}'))
if SHEET.exists() and near == 1: print('the face beside its sheet:', *cel.against(head, SHEET, CROWN, CHIN, AXIS, SKIN, SHEET.parents[1] / 'face.png'), sep='\n')      # a help: face.png shows both
body.place(rig, head, lm)

# --- the dress: one skin round trunk and arms, cut where it ends
g = garb.Body(rig, **BODY)
belt_y, hem_y = y(WAIST), y(HEM)
skin = g.trunk(sleeves=True, loose=.006, faces=1200, to=1.1, sleeve=lambda t: 1.02 + (SLEEVE_WIDE - 1.02) * np.clip(t / .5, 0, 1))
g.tied(skin, belt_y)                                            # at the belt it goes with the hips, as belt, buckle and skirt do
dress = skin.cut(g.hem(belt_y - .03), g.throat(.044), g.along('l', SLEEVE), g.along('r', SLEEVE))
parts = [*head, body.neck(rig, .56, SKIN), dress.thick(.004).part('dress', DRESS, inside=DRESS_DARK)]
near = lambda v: .1 - np.hypot(np.abs(v[:, 0]) - .036, v[:, 1] - y(NECK))                                # a collar of two round leaves
parts.append(dress.cut(near).finer().cut(lambda v: .042 - np.hypot(np.abs(v[:, 0]) - .036, (v[:, 1] - y(NECK)) * 1.05)).out(.003).thick(.003).part('collar', WHITE))
parts.append(g.skirt(belt_y - .004, hem_y, wide=SKIRT_WIDE * m, deep=SKIRT_DEEP * m, pleats=PLEATS, tone=DRESS, dark=DRESS_DARK))
belt = g.ring(skin, belt_y, .028, .006, .005)
bz = belt.place(('front', 0, belt_y))[0][2] + .004
bar = lambda w, h, a, b: box('b', w, h, .008, (a, belt_y + b, bz), .001)
buckle = join('buckle', bar(.036, .006, 0, .014), bar(.036, .006, 0, -.014), bar(.006, .034, .016, 0), bar(.006, .034, -.016, 0)).set(bones=['pelvis'])
buckle.tones = [METAL] * len(buckle.f)
parts += [belt.part('belt', LEATHER), buckle]

# --- legs, arms, boots with heel and sole
legs = g.legs(faces=1100, loose=.001)
parts += [legs.cut(g.below(hem_y + .02), g.above(y(SOCK + 13))).part('legs', SKIN), legs.out(.006).cut(g.below(hem_y + .10), g.above(y(SHORTS_END))).part('shorts', SHORTS), legs.out(.006).cut(g.below(y(SOCK)), g.above(y(BOOT_TOP + 20))).thick(.005).part('socks', WHITE)]
for s, q in (('l', 1), ('r', -1)):
    foot = g.j['foot' + s]
    kx, fx, knee = g.j['shin' + s][0] * q, foot[0] * q, g.j['shin' + s][1]
    parts += [g.arm(s, faces=260).cut(g.after(s, SLEEVE - .06)).part(f'arm_{s}', SKIN), g.hand(s, faces=360, girth=.95).part(f'hand_{s}', SKIN)]
    boot = g.boot(s, high=y(BOOT_TOP) - foot[1], loose=.003, toe=.108, heel=.055, faces=340)
    sole = boot.cut(lambda v: np.where(v[:, 2] < foot[2] + .030, .034, .022) - v[:, 1]).out(.005)
    parts += [boot.part(f'boot_{s}', BOOT), sole.part(f'sole_{s}', SOLE_TONE)]
    parts += [legs.ink(f'knee_{s}', [('front', q * (kx - a), knee + b) for a, b in ((.004, .052), (.012, .029), (.006, .003))], [0, .016, 0], cel.mix_(SKIN, '#b5523a', .30)),
              boot.ink(f'toecap_{s}', [('front', q * fx + a, b) for a, b in ((-.034, .043), (-.020, .074), (0, .084), (.020, .074), (.034, .043))], [.003] * 5, LINE)]

# --- satchel: strap on the cloth, bag, flap, stud, a letter
if STRAP:
    for w in ('front', 'back'):
        way = [(w, x(a), y(b)) for a, b in STRAP]
        parts += [dress.ink(f'strap_{w}', way, [.026] * 3, LEATHER, off=.0070, steps=5).set(unlit=False), dress.ink(f'strap_edge_{w}', way, [.034] * 3, LINE, off=.0055, steps=5)]
    bx, by, bz = x(BAG[0]), y(BAG[1]), .060
    bag = loft('satchel', [dict(y=h, w=w, d=d, p=p) for h, w, d, p in ((-.075, .034, .018, 3), (-.066, .052, .026, 3.2), (-.035, .062, .030, 3.4), (.030, .058, .028, 3.4), (.066, .047, .022, 3.2))], 16, 2, True, LEATHER)
    edge = [(-.049, .062), (-.040, .072), (.040, .072), (.049, .062)] + [(.060 * math.cos(a), .030 - .052 * math.sin(a)) for a in (math.pi * i / 10 for i in range(11))]
    flap = plate('flap', edge[::-1], .012, .003, FLAP).move(0, 0, .031)
    stud = plate('stud', [(.0075 * math.cos(a), -.006 + .0095 * math.sin(a)) for a in (math.tau * i / 10 for i in range(10))], .006, .0015, METAL).move(0, 0, .040)
    letter = plate('letter', [(-.040, .045), (.030, .045), (.030, .098), (-.040, .098)], .006, 0, WHITE).turn(0, 0, 12)
    parts += [p.turn(0, BAG_TURN, 0).move(bx, by, bz).set(bones=['pelvis'], crease=45) for p in (bag, flap, stud, letter)]
    for w, z in (('front', 1), ('back', -1)):
        a = dress.place((w, x(STRAP[-1][0]) + .007, y(STRAP[-1][1]) + .013))[0]
        parts.append(tube(f'strap_hip_{w}', [(a[0], a[1] + .01, a[2] + .012 * z), ((a[0] + bx) / 2 + .015, (a[1] + by + .07) / 2, (a[2] + bz) / 2 + .019 * z), (bx + .030, by + .062, bz + .014 * z)], .013, sides=6, steps=3, flat=.28, out=(-.4, 0, z), tone=LEATHER).set(bones=['pelvis'], crease=60))

# --- scarf: two turns round the neck, and two flat tails that fly on chains of their own
n = g.neck
for i, (r, d, h, drop, tilt, wide) in enumerate(((.092, .088, n[1] + .031, .018, -.004, .030), (.070, .070, n[1] + .050, .006, .006, .028))):
    turn = [(math.sin(a) * r, h - drop * math.cos(a) + tilt * math.sin(a), n[2] + .010 + math.cos(a) * d) for a in (math.pi + math.tau * j / 18 for j in range(19))]
    parts.append(tube(f'scarf_{i}', turn, wide, sides=7, steps=1, flat=.60, out=lambda p: (p[0], .5, p[2] - n[2] - .01), tone=SCARF).set(bones=['spine_03', 'neck'], crease=180))
knot = np.array((.060, n[1] + .030, n[2] - .040))
fly = [[tuple(knot + ((a - t[0][0]) * m, (t[0][1] - b) * m, -(a - t[0][0]) * m)) for a, b in t] for t in TAILS]      # as far back as aside
parts += g.leaves('scarf', fly, .034, 'spine_03', SCARF)

# --- the dark line, the way of waiting, what swings, the file
if FACES: cel.lighter(parts, FACES)
parts += cel.lines(parts, wide=.0032, uneven=.5, tone=LINE)
rig.calm(parts=parts)
if 'Walk' in CLIPS: rig.bend('Walk', arms=-15)                    # below 0 the arms open: past the skirt and the bag
rig.halves()
g.swing(CLIPS)
for c in CLIPS: rig.sway(c, stiff=.45, only='scarf', wind=(1.5, 2, -7) if c in ('Jog', 'Run') else (.6, 1.5, -2.5))
OUT.parent.mkdir(parents=True, exist_ok=True)
if FACES: OUT = OUT.with_suffix(f'.{FACES}.glb')
faces = glb.write(str(OUT), parts, rig, clips=CLIPS)
print(f'{OUT}: {faces} faces, {sum(len(p.f) for p in parts if p.hull)} of them the line, {OUT.stat().st_size // 1024} KB')
