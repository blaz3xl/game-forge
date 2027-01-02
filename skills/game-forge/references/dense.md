# From the dense model to the light one

For every style whose matter is seen: realistic, painted, dark fantasy. **Flat styles (cel, toon, low-poly) do not come this way**: [modelling.md](modelling.md), light straight away.

A light model made at once has round outlines and nothing on its skin, and people call it "polygonal" although its triangles are not what is wrong: the light finds nothing on it. So first a model with everything on it, then a light one that wears the relief of the first as a picture.

```
sheet → centimetres → DENSE → light → relief → clay, both side by side → bones → the clay moving → colour out of the relief, drawing painted → worn by time
```

Everything here is the skill's own code, with plain Python and **numpy** (`import numpy` fails: say it, ask, `python3 -m pip install numpy`). No other program is used or asked for.

Contents: [Before](#1-before-the-first-shape) · [Dense](#2-the-dense-one) · [Cloth](#3-cloth) · [Light](#4-the-light-one) · [Relief](#5-the-relief) · [**Sculpted by the painter**](#5b-sculpted-by-the-painter-the-ordinary-way) · [Hands](#hands) · [Paint](#6-paint) · [Onto the bones](#7-onto-the-bones-and-moving-in-clay) · [Judge](#8-the-judge) · [Anything worn](#9-anything-worn) · [Not offered](#10-what-is-not-offered)

**One flow for everything, even a stone:** its sheet, approved; the model by code straight from that sheet, round the skeleton that its animation brings if it moves; relief and paint; real movements as they are; show it; mend only what they say.

**The earlier one stays unless the new one wins at sight**: nearer the sheet by numbers and worse to look at is worse.

**Three tries for each piece, with the sheet beside it, and then another way**, not a fourth: a shape grown instead of drawn, a part taken from an earlier version that was liked. Numbers moved a little each time are not another way.

## 1. Before the first shape

- `thing.json` says `"sizes"` in centimetres against the body that wears or holds it, and `"matter"`: `{"sack": "leather", "buckle": "iron"}`.
- The object sheet has it from front, side and back, and **four large details**: a knot, a buckle, a seam, a corner. Those four are built straight from the picture, and they make the rest believed.
- Ask: *if this came out perfectly as it is planned, would it look good?* If not, the plan is wrong, not the finish.

## 2. The dense one

Some 200,000 triangles and more; nobody will ever download it. Everything that is a shape in the real thing is a shape here: thickness, turned edges, stitches, cord of three strands, the dent under a strap. From `forge.dense`:

- organic (a body, a boot, a root): `grow` from a field of `ball`s and `limb`s that `melt` into each other;
- made by a smith or a saddler: `tube`, `rope`, `knot`, `strap`, `buckle`, `stitches`, `patch`, `slab`;
- a shape that exists already (a piece of `forge.body`, a light net that was liked): `dense.of(part)`, and its relief as **heights**;
- **heights**: functions of a place that give metres outwards, for what need not be a net of its own. `fold`, `furrow` and `ridge` along a line of places read on the sheet, `swell` for a muscle, a bone, a dent; `heights(a, b, only=...)` adds them up. `bake` takes them, with a dense piece or without;
- last, the skin of the matter: `emboss(piece, 'leather')`. **Irregular**: an even pattern of cracks is read as scales. Cracks only where the thing bends.

A field costs the cube of its cell: a cliff of 48 x 10 x 44 m took 0.3 GB at 12 cm and over 10 at 5. The cell is as fine as the outline asks; what is finer goes into the picture. One heavy run at a time.

## 3. Cloth

It is shaped **from its sheet**, with its folds where the sheet has them, over the body that wears it. It is not let fall by simulation, and it is never cut flat and sewn.

- Each fold begins where something holds or pulls the cloth (a belt, a shoulder, an elbow), opens away from it and dies. Few and large; no two alike; none at an even distance.
- The large ones are shape, for they make the outline; the small ones are heights.
- A garment lies clear of the layer below by a written number: linen 4 mm, leather 8.
- Six centimetres of sleeve too long, pushed up, are what gives a sleeve its creases. A hem has its turned edge. A strap makes a dent.
- `dangle` lets ONE cord, strap or chain hang by its weight over what it lies on. `pressed` irons out what runs across a cloth and deepens what runs down.

## 4. The light one

```python
few = [dense.light(bag, 1800), dense.light(flap_sheet, 500).solid(.003)]       # a thin sheet is made light first and thick afterwards
dense.swaps(few, [bag, flap])                                                  # lists, or one piece alone: holes, and what comes through
```

1. The outline stays, and so do its bones (`piece.w`), seams and the borders of its picture. The small relief is ironed out first (`iron`): it will be in the picture.
   `light` is for what is round, folded or dented. **A box, a plank, a lid, a blade are built light by hand** (`dense.of(shape.box(...))`) and only wear the relief of the dense one: thinned out, a hard corner comes out ragged.
2. `keep` is for joints that have to bend, **not for edges**: a flap whose rim was protected came out jagged.
3. `unseen=True` takes away what nobody can see from anywhere. Only for what always lies as it lies now: a scarf, a coat or a sleeve moves and shows its inner side.
4. How many faces: by the picture. **The near level by the closest picture in which it is seen alone** (`$F facets near.glb --px N`), **the second by a whole person** (`$F facets far.glb --px 900 --tall 1.78`). Each keeps every outline under a tenth of straight pieces.
5. `swaps` says `LOOK ... in lumps`: a fault to mend. Hundredths of a percent in no lump are only edges.
6. **Triangles go where the eye goes**: face, hands, hooves, what breaks the outline. Rings that close on a rump, a skull or a sole get fewer points ring by ring, or hundreds end in a place that nobody looks at. Count them by part before it is called finished.
7. **A dense model that the user brings** comes through the same `light`. Where its trunk and limbs have to bend cleanly in squares, there are free programs for that alone, such as openclare (GPL-3.0, its engine runs by itself from the command line): named to the user, downloaded only with their yes, never packed with their game. Tried on a boar: back and legs beautiful, also running; snout, open mouth and ears destroyed, with more triangles than ours had. So never for a head that opens its mouth, and its net is laid beside the one you have before it is taken.

## 5. The relief

```python
dense.unfold(few, 1024)                                                        # cut at sharp edges and at its seams, all in one sheet
dense.bake(few, [bag, flap], 'out/bake', 1024, heights={'bag': creases}, bare=near_the_neck)
```

- **Where you cut, it is cut, and nowhere else**, as long as it can be laid in one sheet: a whole head in six pieces, a hand in two (palm and back). Each needless cut is a pale line in the paint. Look at the pieces before painting.
- Where a seam goes: `flat.route(v, triangles, [place, place, ...])` finds the line between two or three places that you name, and `piece.seam` takes it: inside of sleeve and leg, back of a boot. Without it the net is cut by itself, rather well on things and badly on people.
- `bare`: 1 where there must be NO relief, such as a neck that has to meet a head painted apart.
- `reach`: how far the dense skin may lie from the light one. Two layers that touch need it short.
- 1024 dots for a thing in the hand, 2048 for somebody's clothes.

## 5b. Sculpted by the painter: the ordinary way

What parts a cheap model from a professional one of the same triangles is the **sculpt**, not the net and not the paint. So for realistic, painted and dark fantasy this comes first, and the dense model of section 2 is for what it cannot give (loose thickness, cord, a hem seen from inside). Flat styles (anime, toon, low-poly) do not use it. In the second showing: in grey, and already moving.

```
smooth model, right in outline and moving → grey pictures in even light → the painter gives them back as a master's high-detail clay → heights read out of them → few triangles, all the relief
```

```bash
$F views keeper out/keeper.glb        # a picture for each part that its kind has to show; look at them: what is wrong here is wrong for ever
$F paint keeper sculpt                # all at once, over those pictures and with the approved sheet beside them
$F carve keeper                       # out/keeper-carved.glb: same bones and clips. About half a minute a picture, three minutes a whole body
$F look out/keeper-carved.glb --relief --clay
$F paint keeper paint && $F carve keeper --paint      # the third showing: colour over the same clay
```

- **Outline first.** The sculpt adds up to some millimetres; it mends no wrong shoulder. Breadths and lengths come from the sheet, before.
- **Say what is thick and how much**, piece by piece, in `"sculpt": {"relief": {...}}` of thing.json ([sheets.md](sheets.md#sculpt)). Long exact orders gave better clay than short ones.
- **A piece that ends in a cut** (an arm without its hand, a neck without its head) is closed with a flat face first, and the order says that it is a cut: an open tube comes back sculpted as something hollow. The neck of somebody who stoops is cut nearly level and not square to its bone, or the cut takes the chest with it.
- **Small things** (rope, bone, teeth, an eye, a stone) go together on one sheet, a flat plate for each with its own place in the picture, and are sculpted and painted like the rest.
- **The usual views do not see the top of the shoulders, the nape nor the crown from behind**, and those stay smooth as rubber: two views more, from above and from behind.
- **What is sculpted in a second go takes what is sculpted already for its reference**, and not the sheet: so the folds go on from one to the other.
- **A piece that is sculpted apart leaves its copy in its place**, a little stouter, or what it covered in the picture is painted on the body behind it.
- **Look at the sculpt before it is carved**: the same outline, the same vein in the same place seen from each side, nothing of the front on the back. If not, have that one alone made again: `paint ID sculpt-PANEL`.
- `sculpt/read-PANEL.jpg` has the sculpt, what the heights give back, and the heights. If the second is duller than the first, the light of the sculpt was uneven: order it again.
- The broad part moves the net where its points are near enough; the fine part goes into the picture. Boxes, blades and walls are never bent by it. A body of 20,000 triangles carries its muscles in the net; one of 3,000, in the picture.
- **What is fine comes from one view alone**, the one that looks at the place most straight; only what is broader than a hundredth of the thing is mixed. Two painted views never have the same hair in the same place, and mixed they put each other out.
- The last lines of `carve` say how much fine detail is left for 100 of the sculpt, view by view, in the sculpt's own light. From 75 up is usual, and under 60 it warns. Low: another shape in the sculpt, too few dots (`--size`), or relief deeper than `--deep`. Ask who ate it before making it stronger.
- A game's light is often softer than the sculpt's, and the same relief looks flatter in it. That is light and not loss: the strength of the material (`normalScale` in three.js, `scale` of `normalTexture` in the file) is the place for it, for all things alike.
- Left and right may share one place of the picture: `carve` sees it, says so, carves one half and the other wears the same. Scars are then on both sides.
- Something standing off (a ring, a strap) has to be a piece of the net: the sculpt draws only its shadow on what lies behind.
- `sculpt/bake` is what `Finish` asks for, when the colour is to be made by matters (section 6) and not painted.

### A beast with a coat

What a person does not need. Shape first, for a wrong one comes back wrong and well made ([creatures.md](creatures.md#a-beast-on-four-legs)). Say the coat in millimetres and centimetres, place by place: where the tufts are long, where short, which way they lie. Long hair that stands off (mane, tail, fringe) is pieces of its own: name them in `but` of the panels, and say in `"stays"` that none is to be added. Head and legs get panels of their own, cut off by a straight plane: a ragged cut comes back as tufts. The unfolding runs smoothly along the body, or the coat is sheared where a leg begins. What no view sees (belly, inside of the thighs) stays smooth: give it a view, or a piece of the flank.

### Hands

1. Begin from a whole hand, one skin from wrist to tips. Never from tubes put on a palm: it is seen at once and no sculpt hides it.
2. Measure on the sheet the breadth of each finger at its middle joint, of the palm at the knuckles, and the length from wrist to tip; give them to the hand before anything else. An adult's index is 16 to 20 mm wide there, a heavy worker's 22.
3. Fingers begin at the knuckles, well above the web that the palm shows; the back is longer than the palm.
4. Two full balls in the palm, of the thumb and of the little finger, with the hollow between them.
5. Some 900 triangles a hand. When faces are taken away: first the flat places, last tips, knuckles and folds; both sides of a cut in the picture together.
6. The sculpt gives the rest: wrinkles of the knuckles, tendons, nails, lines of the palm. Four sides, the thumb told in each.
7. Grip: lay the haft across the palm until the flesh is pressed by about 1.5 mm, then close each finger joint by joint, from knuckle to tip, until it touches; the thumb last, over the fingers.
8. Measure the grip against the real haft: nothing deeper than 2 mm, no finger in the air. Each weapon has its own turns, by its thickness.
9. Those turns are put on the fingers while the thing is held. No clip is changed.
10. Where a fist closes, the palm's flesh has to go somewhere: push it out a little as the fingers turn, or it folds into itself.

## 6. Paint

**Three kinds of surface, each by its own way:**

| | How |
|---|---|
| **Bare skin, a hairless hide** | out of its own relief: one field of heights, from which both its light and its colour come (below) |
| **Where there is drawing**: face, eyes, hair, tattoos, patterns, emblems; and cloth, leather or bark full of things that a formula does not know | painted by the painter over its own clay, and laid back |
| **The rest**: iron, wood, plain leather, plain cloth, what is seen from afar; and time passing over everything | formulas on the relief |

**Skin.** The body round the skeleton that its movements bring; then ONE field of heights over it (muscles, hollows, tendons), from its own bones and from what the sheet shows, baked on the light net; then its colour **out of the same field**: warmer and a little darker in the hollows, lighter on what stands out, blood at knees, elbows and knuckles, hair where a body has it. Its tone is read from the sheet: warm, alive.

```python
field = dense.heights(dense.muscles(rig, 1.), dense.flesh(elbow, wrist, .7, 10, .2, 12, .0012))        # a start, and what the sheet has
dense.bake([skin], None, 'out/bake', 2048, heights={'skin': field}, bare=near_the_neck)
f = finish.Finish('out/bake'); f.skin('skin', '#b98a6c', blood=[(knee, .06, .8), (elbow, .045, .7)], sun=[(hand, .16, 1)], hair=[(shin, .12, .5)])
```

- **Hollows are wide and soft and have no edge.** One with an edge is read as a line drawn on the skin, on back and ribs before anywhere. Look at both twice: without the relief, and at the relief alone. What is still a line goes out.
- **Do not correct its colour by numbers afterwards.** Greyed, calmed or darkened "to come nearer the sheet", skin dies. Nor hair nearly black: it loses its shape.

**Painted over its clay** (for an order of your own, [the six things it says](painters.md#an-order-that-comes-back-pixel-over-pixel)):

1. In thing.json, `"over"`: one entry for each region, with what is seen there in the painter's words, its views, its pieces; an arm, a hand or a foot alone, turned four times (`"upright"`, `"mirror"`). The head of `forge/over.py` has the whole example.
2. `$F clay ID out/thing.glb` draws them without light. `$F paint ID REGION` orders each one painted over: same canvas, same outline, flat light, the tones of the sheet. Without Codex the same orders are in `$F orders ID`, with the clay to attach.
3. `over.lay(f, 'out/thing.glb', 'forge/things/ID')` lays it back: outlines brought onto each other first, each place from the view that sees it straightest, seams where there is least detail, hidden places from what lies beside them, and the fine relief out of its light and dark. It says how alike the outlines were: under 93 % once laid, have it painted again.
   **Straight on the net, by the camera that each was rendered with.** A paint that was baked before, and had its light taken away in bands afterwards, turns into camouflage, and whoever carries it across carries the spots: paint again instead. Take away only very broad light.
   Judge first the side that the game shows: seen from behind, the back.
   Its places are read on the finest net, the one the painter saw, never on the thinned one; skin that shows through an opening, where the surface of the garment was. What no view shows goes on mirrored from its border with its grain alone, or a navel or a wound comes out twice.
4. Painted once, it serves again: `onto.carry(f, pieces, rig, 'out/first.glb')` puts paint and relief on another net, another body with the same bones, the far level.

**Formulas for the rest**, what has no picture or is seen from afar, and for time passing over everything:

```python
from forge import finish, over
f = finish.Finish('out/bake')
f.matter('buckle', 'iron', ('#6a6a6c', '#3a2014', '#a9a9a6'))                 # leather oilcloth cloth wool iron brass wood bone stone
over.lay(f, 'out/thing.glb', 'forge/things/bag')
f.worn('#9c7850', 'sack', .5).climb('#3a3026', .06).settle('#8a8272', .25)    # rubbed edges; dirt from the ground up; dust on what looks up
pictures = f.save('out/bag'); dense.save('out/bag.glb', few, pictures)
```

- The three tones of a matter (itself, its hollows, its edges) come from the sheet: `$F tones SHEET.png sack:leather=170,320,90,180`. **A tone read from the sheet is not the one to paint**: the game lights it again. Write its light once into `"light"` of `forge/style.json` and `tones` gives both.
- **Calm colours on things, never on skin.** What makes cloth rich is its relief and how dull it is. Roughness tells matter more than colour does.
- Wear comes from the relief, never from a pattern. One story for each thing, not five.
- Iron mirrors: where the game gives it nothing to mirror it is black, and `metal=.5` with a lighter tone is the way out.

## 7. Onto the bones, and moving in clay

Before any colour it is put on the real bones and moves. A coat that is beautiful standing and tears at the shoulder is not finished.

```python
from forge import glb, rig, wear
coat = wear.take(few)                                               # light pieces, or the path of a still .glb; with pictures once it is painted: wear.take(few, pictures)
wear.follow(coat, bones, body, never=('hand', 'head'), loose=.06)   # the shares of the bones, read from the flesh under it
glb.write('out/keeper.glb', body + coat, bones, ['Idle', 'Walk', 'Lift'])
```

- Cloth follows **the flesh under it**, layer by layer from the skin outwards: a sleeve beside the hip would go with the leg. `never`: what it must not listen to.
- A piece that has its own shares (`piece.w`) keeps them: `wear.take(few, rig=bones)`, and no `follow`.
- A buckle, a sole: `part.bones = ['foot_l']`, one bone, whole. What hangs by itself gets a chain of its own, `bones.hang` ([animation.md](animation.md)).
- **The same attitudes as on its sheet** ([sheets.md](sheets.md#attitudes)), and the hard poses in a file of their own, `out/<name>_trials.glb`. What fails there is written down as a limit, and shown.
- Then, still in clay: `$F joints`, `$F through` (it also says where skin comes out through close clothes), and a film of standing, walking and its own gesture. Show that film.

## 8. The judge

In this order: sizes (`$F measure`), outline and relief (`$F facets --thing`), what goes through what (`$F through`), and then your eyes.

- **Dense above, light below**, same sides, same light: `view.beside('out/beside.png', [dense_pieces, 'out/light.glb'], clay=(True, True))`. `$F look FILE.glb --relief` draws one file with its relief and shine.
- **Front, side, back, three quarters and the camera of the game, always**, before any number is believed.
- **Every number has its limit, taken from real life and written before measuring.** A limit is never moved so that the thing passes.
- That all checks pass does not mean that it is beautiful. Put it beside the sheet and write the three worst faults. If you cannot find three, look nearer.

## 9. Anything worn

(1) Centimetres against the body; (2) a sheet of it WORN, side included; (3) shaped on that very body, in the pose it stands in in the game; (4) clay, still, from four sides; (5) limits from real life (how far off the back standing, walking, running); (6) on the bones and moving, in clay; (7) the film stopped at its worst moment; (8) only then the user.

- It has to know **everything that may be under it**: sashes, skirts, straps, other outfits, every body of the cast.
- Straps are fitted to the body, not to the loose cloth over it.
- When two causes hide each other, switch suspects off one at a time **and in pairs**.
- **Cloth that moves, for little**: few points that swing, and the card draws a smooth surface through them. [living.md](living.md)

## 10. What is not offered

Cloth that falls by simulation, sewing patterns, bones put into a strange body by themselves ([bones.md](bones.md) names who does that), sculpting by hand. Say it when it is asked for, with what is done instead.
