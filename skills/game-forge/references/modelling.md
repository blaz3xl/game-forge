# Modelling with code

You write `forge/things/<id>/build.py`: a program that makes the pieces, paints them, puts them on the bones and saves a `.glb`, with plain Python. It is run again after every correction, so nothing is ever
"touched by hand", and the user can ask for a wider jaw in six months.

Contents: [Which road](#which-road) · [Measures](#1-measures-from-the-sheet) · [Tools](#2-what-each-shape-is-made-with) · [Clay](#3-clay) · [Hair](#4-hair) · [Cloth](#5-cloth-and-what-hangs) · [Paint](#6-paint) · [Bones](#7-bones) · [Skeleton of build.py](#8-skeleton-of-buildpy) · [Traps](#9-traps)

## Which road

| The style, or the thing | Road |
|---|---|
| **anything whose matter is seen**: realistic, painted, dark fantasy; clothes, leather, boots, bags, bodies, beasts, old wood and iron | dense model → light one → relief baked → colour **out of that relief** for skin, **painted over its clay** where there is drawing, formulas for the rest: **[dense.md](dense.md#6-paint)** |
| cel, toon, low-poly, faceted or pixel; plain blocks of a map; a first grey trial | straight away, light, with the shapes of this page. Anime: **[cel.md](cel.md)** |
| a bare realistic face | the head of this page with its sheet baked on it ([below](#a-realistic-face)), on a body made by the first road |
| dozens of different bare faces, or a face that does not hold | a free body, dressed here (next paragraph) |

**A free body, dressed here.** One base body per sex with a clean licence (CC0 or CC BY; ask before downloading, look at the uploader's page: many "free" models are ripped from games), already on the bones of the bank or fitted to them: its hands, lids and lips are whole, and nobody builds them as well from nothing. Keep its face; make here hair, garments, armour, wounds and paint, from the sheet. One body for all people: then everything fits everybody.
For somebody bent, clawed or of another people too: carry that net bone by bone to the joints of the sheet, but the **trunk along ONE curved line** (bone by bone the chest breaks into a step), then draw it to the outline from front, side and back, each push shared out around. Ears of a beast are drawn out of the ears it has, root, hollow and both faces with them, and not stuck on.

**Which one for a realistic bare face?** First from code, with the paint baked from a large head sheet ([below](#a-realistic-face)): it was tried in dark fantasy and held at 600 pixels of head. Judge it after the paint, never by the clay, at the size it is played. If you still have to defend it, or there are dozens of faces to make, take a free body. Say which and why before beginning.

Everything on this page (measures, clay, hands, hair, bones, traps) holds on both roads.

## 1. Measures from the sheet

`forge.sheet.figures(path)` gives the box of each figure. With the true height, one pixel becomes metres. Write a table of heights and half widths, front and profile, before any shape: top of skull, brow, base of nose, chin, shoulder, armpit, waist, hip, knee, ankle; for each,
half width (front) and depth to the front and to the back (profile). Those tables ARE the rings of `loft`.

## 2. What each shape is made with

`from forge.shape import *` (all in metres, y up, front +z, the character's own left is +x):

| Shape | Use |
|---|---|
| `loft(name, rings)` | anything with slices: head, torso, vest, boot, blade. ring = `{y, w, d}` or `f`/`b` (front/back depth), `x`, `z`, `p` (1 diamond, 2 ellipse, 4 box) |
| `tube(name, path, r, flat=, tip=)` | limbs, locks, straps, horns, tails, cords; `r` is a number or one per point |
| `lathe(name, [(r, y)...])` | turned things: hammer heads, goblets, columns, bosses of shields |
| `blob(name, shapes, cell, melt)` | flesh and organic masses that run into each other; `('ball', c, r)`, `('limb', a, b, ra, rb)`, `('cut', 'ball', ...)` |
| `cloth(name, fn, across, down, inside=)` | capes, skirts, flags: `fn(u, v)` gives the place |
| `wrap(part, name, where, off)` | a garment lifted off the body itself: never sinks into it |
| `plate(name, outline, thick, bevel)` | armour plates, blades, feathers, gears, leaves: a flat outline with thickness |
| `box(name, w, h, d, at, bevel)` | wood, stone, metal blocks |
| `outline(part, width)` | the dark line of drawn styles |
| `.push(at, r, by)` `.flatten(at, facing, r)` `.smooth(times, where=)` `.divide(where)` `.rough_up(height, grain)` `.mirror(name)` | sculpting on what exists |
| `shade(parts, light, dark, reach, bands=)` | light and shadow painted into the pieces |
| `Wall(sheet, height, views).lay(part)` (`forge.sheet`) | the sheet laid on as paint |

Bevel everything that is not a blade: a sharp 90 degree edge catches no light and is what makes things look like computer boxes.

## 3. Clay

One plain colour, no hair, no paint: only then are proportions seen. Order: the large masses, then the outline, then planes, then details; head and body, then garments as volumes, then hands. Half of the time goes to the head: expression and proportion before wrinkles, comparing crops of the same size.
Then the same clay in the attitudes of its sheet ([sheets.md](sheets.md#attitudes)) and in hard poses (`rig.stance({...})`: a strike, a crouch, a fall), before any paint. If the game has its movements already, give them to the clay (`glb.write(..., rig, clips=[...])`) and ask `$F through out/clay.glb`: what goes through the body, and how much flesh shoulders, elbows, seat and knees lose where they bend most. Here a wrong shoulder costs a shoulder; after the paint it costs the paint too. What was made dense comes onto the bones with `wear` ([dense.md](dense.md#7-onto-the-bones-and-moving-in-clay)).

What a joint needs: three rings of faces or more across the bend, closer together than on the bone; weights that go from one bone to the next over the width of the limb, not at a line; **the passage from trunk to arm long**: shares that go over within 4 cm fold the ribs under the armpit, where a grown person needs 14 to 18 cm (8 to 10 % of the height), most of it for the upper spine and the shoulder blade (seen on one body; the measure is still being proved); the shoulder shared between collar bone, arm and the bone that turns half as much (`rig.halves()`, once, before writing: it does shoulders, elbows, knees and ankles, weights and clips included); cloth over it with the weights of the skin below (`wrap`). Ready-made bones do not save a joint with one ring.

What a check can refuse in a body, before the paint:
- **The joint lies in the flesh**: within a centimetre of the middle of the section; the narrowest place of the elbow, at the joint or up to three centimetres above it. Proportions are checked on the drawing, before any bone: an upper arm is 1.27 times a forearm, a hand .108 of the height.
- **Volume at every moment** of the movements that will really be played, not of another bank: shoulder no more than 15 % lost, elbow and knee 10. And for each distance by itself: a body that held near had shoulders that lost half of theirs far away.
- **The shares are at fault before the net is.** Two thousand more faces changed a joint by less than one point; the same net with its shares worked out over the game's own movements went from 37 % lost to 13. More faces only if the difference is seen in a picture.
- The skin under the ankle goes with the foot; the two sides of a seam have the same shares; nothing hangs from a bone it does not touch.
- **Movements carried to a thicker body are asked again** (`$F through`): the same turns put the forearm in the belly. What is held is asked too.

**Do not start from nothing.** `forge.body` builds a person round the bones of the bank, in named pieces: `head(lm)`, `eyes(lm)`, `ears(lm)`, `neck`, `torso`, `arm`, `hand`, `leg`; `place(rig, pieces_of_the_head)` sets the head on the neck. The head is one smooth skin that passes through about fifty named landmarks
(`body.HEAD`: `'jaw corner'`, `'chin'`, `'cheekbone'`, `'nose tip'`...). Measure them on the `head` sheet, front and profile, and write only what differs: `lm = body.marks({'jaw corner': (.006, -.008, 0), 'chin side': (.004, 0, 0)})`. `body.WOMAN`, `body.OLD`, `body.CEL` are such lists too, to be combined.
A later correction ("the jaw wider, its corner lower") is one landmark changed: nothing else can move. Look: `$F look out/clay.glb --clay --head --views front,side,back,three`.

A **head** that is not a person's (toon, creature, mask): build it as a skull (`loft` of 9 to 12 rings, or `blob`) and then push planes, in this order: the front of the face flatter than the back; eye sockets in; brow over them; nose as a wedge with a flat underside; cheekbones; jaw; chin; ears level from brow to base of nose. Eyes are their own
balls with lids over them, half way up the head (beginners put them too high). The head is a seventh to an eighth of the height in natural styles, a sixth in heroic toon, a fifth or less in cute ones.

What reads as **male**: wide jaw with its corner low, near the ear; flat chin from below; straight heavy brow close to the eye; straighter nose; thick neck as wide as the jaw. As **female**: narrower chin, higher and softer brow, larger eyes, slimmer neck. As **old**: longer nose and ears, thin lips, cheeks in. As **young**: large forehead, short nose. These are
tendencies of drawing, not laws: the sheet decides.

**Hands** are looked at more than one thinks, and have a sheet of their own ([sheets.md](sheets.md#attitudes)): length of each finger, where it folds, the ball of the thumb, a round tip. `body.hand` is light; `body.flesh_hand` one skin, for who is seen from near. By hand: palm as a box with a wedge for the thumb, four fingers of different length, slightly bent. For tiny figures a mitten with a thumb.

## 4. Hair

Never a helmet, never a carpet. Two ways:

**Drawn styles (cel, toon, chunky painted).** First a cap close to the skull so that no scalp is seen; then 12 to 30 `tube`s with `flat=.35, tip=True`, thick at the root, each its own curve, in three layers (back, sides, front). Groups of 2 or 3 locks that point together, and some that break the rule. Locks start INSIDE the
cap. Name them `lock_01`... so that "that one covers the eye" is one line of change.

**Painted and realistic: `forge.hair`**, the same for a beard, a moustache, long hair, a mane. Hundreds of narrow locks that follow the fall and end in points:

```python
from forge import hair
tones = hair.colours('sheets/head.png', (230, 520, 420, 760))          # dark, middle, light: a box of the sheet with hair and nothing else
pic = hair.strands('out/strands.webp', tones)                          # one picture for all the hair of this person
chin = beard_mass()                                                    # a plain volume, 6 mm inside the outline of the sheet; its tone: tones[0] at 80 %
mass = hair.Mass([skin, chin])
cheek = [(.0705, .128, .012), (.056, .084, .058), (.030, .066, .083)]  # the edge where the hair begins, ear to mouth, one side
beard = hair.grow('beard', mass, lambda p, n: p[1] < top(p[0]) and p[2] > .004, lambda p: .07 - .18 * abs(p[0]), pic,
                  flow=lambda p, n: (-p[0] * 5, -1, 0), line=cheek)    # down, and inwards to the point of the beard
```

1. **The mass first**, in clay: it gives the outline, the locks only its surface. Dark, because it is seen only between them.
2. **Three layers, from under to over**: wide and dark, the body of it, a few loose thin ones. They are `hair.LAYERS`; for the light version keep the layers and the roots, and give each lock fewer faces: `across=1, steps=4` is 8 faces a lock instead of 20. Only then fewer roots (`every`).
3. **Short and thin where hair begins, long below**: `line` is that edge. Without it a beard looks stuck on.
4. **The fall**: `flow` says how it is combed at each place. Beard: down, and inwards at the sides. Moustache: from the middle outwards, then down, on a mass of the face alone, with `short=.55, reach=.009`. Long hair: away from the parting and back, on a mass of skull, neck and shoulders, `weight=.9, hug=.5, steps=8`, locks twice as wide.
5. **Closer together along an upper edge that no other hair covers** (under the lip, the parting, the top of the moustache): `every` may be a function of the place.
6. Darker at the root than at the tip, and normals bent to the mass: `grow` does both. Do not give the locks the normals of their own flat faces.

Judge it near, and from the side: `$F look out/hair.glb --head --views front,three,side --px 900`. Felt or moss: curls with holes, or one layer. Scales: locks too short and wide. Straw: no `flow`. Stuck on: no `line`. A roll or a sausage: bare mass where there should be locks.

About 12,000 faces for a full beard with its moustache, 20,000 for long hair: for somebody seen near. In the crowd, a third of that.
In the engine the locks are cut out (`alphaMode MASK`), not blended, so that nothing has to be sorted. With antialiasing, three.js softens their edges by `material.alphaToCoverage = true`; `texture.anisotropy = 8` keeps them from turning grey at a slant.

**Ears** are seen as soon as the hair is short: `body.ears(lm, tall=.064)` makes each one whole, rolled edge, ridge, bowl and lobe in one skin, standing 27 degrees off the skull. Painted from a sheet, give it the ear's own box on the profile (`sheet=(frame, box)`): the painted ear is never exactly where the modelled one is, and what slips onto the lobe is hair. `around=18` for the light version.

## 5. Cloth and what hangs

- What lies close to the body (shirt, trousers, vest): `wrap` from the body, with `off` from 6 to 25 mm; then a hem: a `tube` or a folded ring at every edge. A garment without thickness at the edge looks painted on.
- What falls (cape, skirt, coat tails): `cloth` with folds as sines that grow towards the hem; the folds start where it is gathered.
- What swings (strips, braids, feathers, tails): each its own piece, on its own small chain: `rig.hang('strip_03', 'spine', points)` and later `rig.sway(clip)`. This never touches the bones of the file.
- Cloth is what comes out poorest. It hangs FROM something (shoulder, belt), folds are born where it is pulled and open downwards, and it is thinnest at the hem. Thin torn cloth: one sheet with `part.double = True` instead of two that fight.
- Fur and feathers: flat locks in rows, never round strands; what is seen loose, hair by hair ([creatures.md](creatures.md#a-beast-on-four-legs)).

**A wardrobe that exists, on a new body.** It need not be made again:

- **The flesh is measured first**: the joints of two skeletons do not lie at the same place of it, and a neck 9 cm lower creases the whole nape. Put the joints where the flesh says (where the neck leaves the shoulders, the middle of trunk and legs from front to back), and look at the old skin, carried across, over the new one. A body with no skin under its linen: the linen itself, a little inwards, says how much room it takes.
- Cloth and leather keep their distance to the flesh beneath. **Each layer takes its shares from the layer under it**, and not each one from the skin: so they do not cross when they move.
- Iron keeps its shape: each plate is beaten to the new measures as a whole and hangs from one bone, the back plate from the spine and never from one shoulder blade. Hoops round the hips are the exception: stiff, they gape behind when one runs or crouches, so they give way together.
- The order of the layers is written down (collar of mail over the breastplate, belt over the iron): a new body turns it round without a word. A hood or a collar over iron is another cut than over cloth, where the same one would float.
- What a garment hides is not drawn, skin or inner layer. **Made again when the clothes change**: a net cut for other shoes lets the toes out of these.
- Fitted once by the tools and kept as files, never while somebody comes into sight.
- Judge it beside the same outfit on the old body, same place and light: from where one plays, standing, running, striking, from behind, crouching, sitting. What has not been fitted yet is not published half done.

### Many people out of few pieces

- **Faces out of one head**: each painted portrait, front and profile, is laid against your own head seen in the same way, and what differs is told as shares of shapes that the head knows (nose, jaw, brow, age); the eyes stay where they are. A few numbers and one picture of 512 for each face, no net of its own, and all the pictures in one pile on the card. Whoever comes into sight takes, out of five, the one least seen nearby.
- **Another people is another head, not another body**: the sheet of its shaven head, front and side, gives shape and paint. From the brows upwards take the skull of the body: guessed from a portrait, it comes out in a point.
- **Whole suits cut from what fits already**: by code out of fitted garments, painted over their own grey from four sides, all on one picture, dyed by zones (shirt, coat, legs, apron). One sheet dresses a village.
- A skirt splits between the legs when each half follows one: smooth the shares from leg to leg along the cloth itself, and the apron copies those of the skirt.

## 6. Paint

**Flat styles: one tone for each piece, and the game shades it** ([cel.md](cel.md)). **Everything else** ([dense.md](dense.md#6-paint)): bare skin takes light and colour from ONE field of heights (`dense.muscles`, `Finish.skin`), hollows wide and soft; face, eyes, hair, marks and patterns are painted by the painter over its own clay; the rest by formulas on the relief. What follows is for what goes without that.

**Cloth next to the skin is cut out of the skin itself**: its faces under the garment, a few millimetres off, smoothed until no muscle shows, looser towards the hem, with its folds, hem, seams and cord; its weights are those of the flesh, so that it bends with it ([dense.md](dense.md#7-onto-the-bones-and-moving-in-clay)).

**What the sheet gives and what it does not.** A painted sheet stretched over a body is at its best where nobody could invent what it shows: a face, a tattoo, an emblem, embroidery. On oilskin, leather, wool, skin of the hands and metal it comes out blurred, with the painter's own light and stains baked in, and it loses to a plain material that has relief of its own. So in painted and realistic styles:

| From the sheet, laid on or baked | From a material worked out by numbers |
|---|---|
| the face, ears, neck; what is unique | weave, grain, pores, veins, knuckles, scratches: **relief and roughness** in a small tile, repeated at its true size (a thread is a millimetre, also on a giant) |
| of everything else its **colour**, three or four calm tones with the light taken out, and WHERE it is worn, wet, salty, dirty: a soft, small map | seams, stitches, hems, soles: shape, or a narrow strip of their own, never a blurred line of paint |

The judge is a close picture of one boot, one knee, one shoulder and one hand, each beside the same piece with a flat colour and its material alone. If the flat one looks more real, the paint goes.

Four things, in this order:

1. **Matter**: flat `tone`s for cel and low-poly; for painted styles the sheet itself: `bleed(sheet, out)` spreads the borders so that no ground is seen, `Wall(out, height, views).lay(part, sideways=.6)` lays it on. The model must match the sheet's outline within a couple of centimetres or the paint slides: compare first.
2. **Light and shadow** `shade(parts, ...)`: `bands=2` for cel, 0 for paint. The shadow is tinted (cold violet, warm brown), never grey.
3. **What shines and what one sees through**: `part.glow = 1` with `part.glow_tone = '#ff8a2c'` is a flame, over a dark `tone` of the same colour: on a pale one it comes out white. Above 1 it burns towards white, for an engine with bloom. Without `glow_tone` a piece shines in its own colour; `part.clear = .75` is glass, with `rough=.1`. Glass is drawn last and blended, so use it for a lantern, a bottle, a visor, not for a whole palace; two panes, one behind the other, may be sorted wrongly.
4. **Line and accents**: `outline` for drawn styles (thinner on the face); wear on edges, dirt from the ground up, one accent.

Leave the lit part of the work to the game: if its renderer has real lights, use `shade` at half strength.

### A realistic face

1. Order the `head` sheet large: front, true profile, back, one figure 700 pixels high or more. Read the landmarks on it with a grid, front for x and y, profile for y and z, and pass them to `body.head(lm)`.
2. **Bake**, do not project: `forge.bake.Brush` paints a texture of the head from front and profile, each point from the view that sees it best, with `sheet.Warp(pairs)` pulling the drawn eyes, nose and mouth onto the modelled ones. A mouth that is one centimetre off the lips of the clay is what makes a face
   look like a mask. `Fitted` does the same for arms and garments, which never lie exactly as drawn.
3. Hair, beard and brows by `forge.hair` ([above](#4-hair)), in the colours of the head sheet. A sheet of loose locks (`$F paint ID locks`) is only needed for hair of a special kind; never cut curls with gaps out of it: that is what looks like felt.
4. Extra sheets pay for themselves, each with its name in `"extra"` of thing.json ([sheets.md](sheets.md#the-sheets)): without the cape, upper and lower half close, four hands back and palm. What the painter never drew, the model cannot have.
5. **What lies over the cloth on the sheet must not be painted on the cloth**: the beard on the collar, a hand on the coat, a strap. `bake.behind(coat, [beard, hand_l, hand_r])` is the `fix` of a `Brush`: it finds those places from the pieces themselves and takes the paint from the free half, or from just beside. The pieces have to be in the pose of the sheet. If half of a garment is covered, order it alone as an extra sheet instead. `margin` is how much wider the painted thing is than the modelled one (.018; raise it if red of a scarf is left round its edge).

### The light version

A hero for close pictures has 70,000 faces; one among twenty in the game, a fifth of that. `thin(parts, total, weigh=)` (`from forge.shape import thin`) takes corners where they matter least and keeps the outline; do it BEFORE painting, so that the picture is baked on the lighter shape. Build it as one more stage (`build.py light`) and compare both at playing size.

### Centimetres first

A thing of the wrong size is not seen as "too large": it is felt as a toy. So the size is never judged by eye.

1. **Write it before modelling**, in thing.json, against the body that will wear it: `"sizes": {"pack": [24, 30, 12]}` (wide, high, deep, in centimetres; 0 = free). Say beside it what it is compared with: no wider than the shoulder blades, a haft of 3 cm, a door of two metres.
2. **Have it drawn WORN**, on a plain figure of the character's height, next to the same thing alone: the sheet that shows the size is the one on the body.
3. **Measure what came out**: `$F measure MINE.glb --thing thing.json`. It also measures the body against a real one (hand, arm, leg, foot). Mannequins of motion banks bring hands a fifth too long: `rig.hands(height)` after `fit`.

### Somebody dressed, and not a statue with clothes drawn on it

Layers, from the inside out, each its own piece with its own bones: body in its underwear, trousers and boots, coat, cape, scarf, beard. Each one lies OUTSIDE the one below by a clearance written as a number (cloth 4 mm, leather 8). What nobody can see under a layer is taken away at the end, never before. Ask `through` for every pair in every clip, while it is still clay.

Cloth shaped by hand or by formula stands like cardboard; so its folds are read from the sheet: few, large, each one beginning where something holds the cloth (a belt, a shoulder, an elbow). [dense.md](dense.md#3-cloth)

## 7. Bones

`rig = Rig(bank)`; `rig.fit(size_=height / bank_height, lengths={'thigh': 1.05})`; `rig.stance(arms=45)` if the sheet is so; then model ROUND `rig.at('forearm.L')` and the like: joints in the middle of elbows, not beside them. `part.bones = ['head']` keeps rigid things rigid (helmets, plates, the skull);
garments take their weights by themselves, or from the body by `wrap`. Then `$F joints` and `$F film`. [animation.md](animation.md)

## 8. Skeleton of build.py

```python
import sys; sys.path.insert(0, '<skill>/scripts')
from forge.shape import *
from forge.rig import Rig
from forge.sheet import Wall, bleed
from forge import body, glb

STAGE = sys.argv[1] if len(sys.argv) > 1 else 'paint'      # clay | hair | paint
H = 1.78                                                   # metres, from thing.json
rig = Rig('forge/bank/bank.glb').fit(H / 1.80).hands(H); rig.stance(arms=45)

FACE = body.marks({'jaw corner': (.004, -.005, 0)})         # what the sheet says and a common head does not have
def vest(torso): ...                                       # one function per piece: a correction touches one function
def cape(): ...
def strip(i): ...

head = body.place(rig, [body.head(FACE), *body.eyes(FACE), *body.ears(FACE)])
chest = body.torso(rig)
parts = head + [body.neck(rig), chest] + [f(rig, s) for s in 'lr' for f in (body.arm, body.hand, body.leg)]
parts += [vest(chest), cape()] + [strip(i) for i in range(9)]
if STAGE != 'clay': parts += hair()
if STAGE == 'paint':
    wall = Wall(bleed('sheets/turnaround.png', 'out/paint.png'), H, ('front', 'side', 'back', None))
    for p in parts: wall.lay(p, sideways=.6)
    shade(parts, strength=.5)
glb.write(f'out/{STAGE}.glb', parts, rig, clips=['Idle', 'Walk', 'Attack_1H'], name='keeper')        # names as `$F bones` lists them
```

Read the docstrings in `scripts/forge/shape.py` and `rig.py` for the exact parameters before using a function the first time.

## 9. Traps

- Faces inside out look black or vanish: `look` shows them; swap `u` in `cloth`, or the order of the outline in `plate`.
- Colours in `.glb` vertices are linear; the writer converts. Do not convert twice in the engine.
- A pretty close-up that is mud at playing size: too many small things of the same contrast. Join them, keep three tones.
- Two mirrored halves look dead: move the parting of the hair, one buckle, one tear.
- A crease finer than the net turns into a stain. Paint it, or give that place more faces.
- Spend faces on the outline, the face and the hands; a flat back needs few. **Count them by part before you paint**, and look at who pays: for a person seen near, hair and beard at most a fifth of the whole, the head another fifth, each hand 4 %, each boot 3 %, each trouser leg 3 %, and a cloak or coat enough for real folds (a tenth). A keeper of ours spent a third on his beard and less than 1 % on each trouser leg: everybody saw the knees, nobody counted the locks.
- A seam of the net down the front of a boot or along a sleeve is seen as a scar. Put it at the inner side, and weld the directions of the light across it.
- Do not raise the number of faces to hide a wrong shape. Fix the shape.
- Two folders of your own tools that use one another may not have two files of the same name: one covers the other without a word.

**The light of a finer net.** When the same thing exists with many points and with few, `part.facing_as` takes one direction for each point of the light one, read on the dense one (average it over the size of a face first: one point that falls in a furrow makes a stain). `part.crease` is then not used.
