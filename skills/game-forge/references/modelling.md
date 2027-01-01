# Modelling with code

You write `forge/things/<id>/build.py`: a program that makes the pieces, paints them, puts them on the bones and saves a `.glb`. It is run again after every correction, so nothing is ever
"touched by hand", and the user can ask for a wider jaw in six months.

Contents: [Two ways](#two-ways) · [Measures](#1-measures-from-the-sheet) · [Tools](#2-what-each-shape-is-made-with) · [Clay](#3-clay) · [Hair](#4-hair) · [Cloth](#5-cloth-and-what-hangs) · [Paint](#6-paint) · [Bones](#7-bones) · [Skeleton of build.py](#8-skeleton-of-buildpy) · [Traps](#9-traps)

## Two ways

**A. Everything from code.** For cel, toon, low-poly, chunky painted styles; and in ANY style for armour, weapons, props, buildings, constructs, skeletons, masks, helmets, hoods, creatures of shell or stone.

**B. A free body, dressed here.** For many different people with bare realistic faces, or when the face of way A does not hold. Take one base body per sex with a clean licence (CC0 or CC BY; ask before downloading, look at the uploader's page: many "free" models are ripped from games), already on the bones
of the bank or fitted to them. Keep its face; build here hair, garments (`wrap` from the body itself, so that they follow it), armour, wounds and paint, from the sheet. One body for all people: then everything fits everybody.

**Which one for a realistic bare face?** Way A first, with the paint baked from a large head sheet ([below](#a-realistic-face)): it was tried in dark fantasy and held at 600 pixels of head. Judge it after the paint, never by the clay, at the size it is played. If you still have to defend it, or there are dozens of faces to make, take way B. Say which and why before beginning.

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
Then the same clay in hard poses (`rig.stance({...})`: a strike, a crouch, a fall), before any paint.

**Do not start from nothing.** `forge.body` builds a person round the bones of the bank, in named pieces: `head(lm)`, `eyes(lm)`, `ears(lm)`, `neck`, `torso`, `arm`, `hand`, `leg`; `place(rig, pieces_of_the_head)` sets the head on the neck. The head is one smooth skin that passes through about fifty named landmarks
(`body.HEAD`: `'jaw corner'`, `'chin'`, `'cheekbone'`, `'nose tip'`...). Measure them on the `head` sheet, front and profile, and write only what differs: `lm = body.marks({'jaw corner': (.006, -.008, 0), 'chin side': (.004, 0, 0)})`. `body.WOMAN`, `body.OLD`, `body.CEL` are such lists too, to be combined.
A later correction ("the jaw wider, its corner lower") is one landmark changed: nothing else can move. Look: `$F look out/clay.glb --clay --head --views front,side,back,three`.

A **head** that is not a person's (toon, creature, mask): build it as a skull (`loft` of 9 to 12 rings, or `blob`) and then push planes, in this order: the front of the face flatter than the back; eye sockets in; brow over them; nose as a wedge with a flat underside; cheekbones; jaw; chin; ears level from brow to base of nose. Eyes are their own
balls with lids over them, half way up the head (beginners put them too high). The head is a seventh to an eighth of the height in natural styles, a sixth in heroic toon, a fifth or less in cute ones.

What reads as **male**: wide jaw with its corner low, near the ear; flat chin from below; straight heavy brow close to the eye; straighter nose; thick neck as wide as the jaw. As **female**: narrower chin, higher and softer brow, larger eyes, slimmer neck. As **old**: longer nose and ears, thin lips, cheeks in. As **young**: large forehead, short nose. These are
tendencies of drawing, not laws: the sheet decides.

**Hands** are looked at more than one thinks: palm as a box with a wedge for the thumb, four fingers of different length, slightly bent. For tiny figures a mitten with a thumb.

## 4. Hair

Never a helmet. Locks: first a cap close to the skull so that no scalp is seen; then 12 to 30 `tube`s with `flat=.35, tip=True`, thick at the root, each its own curve, in three layers (back, sides, front). Groups of 2 or 3 locks that point together, and some that break the rule. Locks start INSIDE the
cap. Name them `lock_01`... so that "that one covers the eye" is one line of change.

## 5. Cloth and what hangs

- What lies close to the body (shirt, trousers, vest): `wrap` from the body, with `off` from 6 to 25 mm; then a hem: a `tube` or a folded ring at every edge. A garment without thickness at the edge looks painted on.
- What falls (cape, skirt, coat tails): `cloth` with folds as sines that grow towards the hem; the folds start where it is gathered.
- What swings (strips, braids, feathers, tails): each its own piece, on its own small chain: `rig.hang('strip_03', 'spine', points)` and later `rig.sway(clip)`. This never touches the bones of the file.
- Cloth is what comes out poorest. It hangs FROM something (shoulder, belt), folds are born where it is pulled and open downwards, and it is thinnest at the hem. Thin torn cloth: one sheet with `part.double = True` instead of two that fight.
- Fur and feathers: flat locks in rows, never round strands.
- Layers: each one 4 to 8 mm further out than the one below, or they will fight for the same place in motion.

## 6. Paint

Three layers, in this order:

1. **Matter**: flat `tone`s for cel and low-poly; for painted styles the sheet itself: `bleed(sheet, out)` spreads the borders so that no ground is seen, `Wall(out, height, views).lay(part, sideways=.6)` lays it on. The model must match the sheet's outline within a couple of centimetres or the paint slides: compare first.
2. **Light and shadow** `shade(parts, ...)`: `bands=2` for cel, 0 for paint. The shadow is tinted (cold violet, warm brown), never grey.
3. **Line and accents**: `outline` for drawn styles (thinner on the face); wear on edges, dirt from the ground up, one accent.

Leave the lit part of the work to the game: if its renderer has real lights, use `shade` at half strength.

### A realistic face

1. Order the `head` sheet large: front, true profile, back, one figure 700 pixels high or more. Read the landmarks on it with a grid, front for x and y, profile for y and z, and pass them to `body.head(lm)`.
2. **Bake**, do not project: `forge.bake.Brush` paints a texture of the head from front and profile, each point from the view that sees it best, with `sheet.Warp(pairs)` pulling the drawn eyes, nose and mouth onto the modelled ones. A mouth that is one centimetre off the lips of the clay is what makes a face
   look like a mask. `Fitted` does the same for arms and garments, which never lie exactly as drawn.
3. Hair from its own sheet of loose locks (`$F paint ID locks`): ribbons with cut-out edges (`ribbon`, `Part.cut`), three layers, over a cap painted like the hair.
4. Extra sheets pay for themselves, each with its name in `"extra"` of thing.json ([sheets.md](sheets.md#the-sheets)): without the cape, upper and lower half close, four hands back and palm. What the painter never drew, the model cannot have.

### The light version

A hero for close pictures has 70,000 faces; one among twenty in the game, a fifth of that. `thin(parts, total, weigh=)` takes corners where they matter least and keeps the outline; do it BEFORE painting, so that the picture is baked on the lighter shape. Build it as one more stage (`build.py light`) and compare both at playing size.

### With Blender, if the user has it or wants it

The forge needs only Python. Blender without its window (`blender --background --python x.py`) adds what is dear to write by hand: thinning that respects the islands of the paint, normals of the dense model baked on the light one, first weights for shoulders and hands, cloth that falls by itself. It is a tool of the workshop, never of the game. The order does not change: sheet, clay, hair and cloth, paint, bones; and the same judge.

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
rig = Rig('forge/bank/bank.glb').fit(H / 1.80); rig.stance(arms=45)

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
glb.write(f'out/{STAGE}.glb', parts, rig, clips=['Idle_Loop', 'Jog_Fwd_Loop', 'Sword_Attack'], name='keeper')
```

Read the docstrings in `scripts/forge/shape.py` and `rig.py` for the exact parameters before using a function the first time.

## 9. Traps

- Faces inside out look black or vanish: `look` shows them; swap `u` in `cloth`, or the order of the outline in `plate`.
- Colours in `.glb` vertices are linear; the writer converts. Do not convert twice in the engine.
- A pretty close-up that is mud at playing size: too many small things of the same contrast. Join them, keep three tones.
- Two mirrored halves look dead: move the parting of the hair, one buckle, one tear.
- A crease finer than the net turns into a stain. Paint it, or give that place more faces.
- Spend faces on the outline, the face and the hands; a flat back needs few.
- Do not raise the number of faces to hide a wrong shape. Fix the shape.

**The light of a finer net.** When the same thing exists with many points and with few, `part.facing_as` takes one direction for each point of the light one, read on the dense one (average it over the size of a face first: one point that falls in a furrow makes a stain). `part.crease` is then not used.
