# From the dense model to the light one

This is how things are made in every style that is not flat: realistic, painted, dark fantasy, anything whose matter is seen. A light model made straight away has round outlines and nothing on its skin, and people call it "polygonal" although its triangles
are not what is wrong: a coat that was liked leaned 8 degrees by its folds and seams, one that was refused, with the same outline, 2. So first a model with everything on it, then a light one that carries its relief as a picture.

```
sheet, worn and alone → centimetres → DENSE → light → relief baked → clay, both side by side → bones → the clay moving → paint out of the relief
```

It needs Blender (`$F workshop FAMILY`; free, no window, `$F blend build.py`). Flat styles (cel, toon, low-poly) do not: [modelling.md](modelling.md). Without Blender and without a yes to installing it: fewer, larger shapes made with the forge alone, and it is said beforehand that cloth and leather will be poorer.

Contents: [Before](#1-before-the-first-shape) · [Dense](#2-the-dense-one) · [Cloth](#3-cloth-that-falls) · [Light](#4-the-light-one) · [Relief](#5-the-relief) · [Paint](#6-paint-out-of-the-relief) · [Onto the bones](#7-onto-the-bones-and-moving-in-clay) · [Judge](#8-the-judge) · [Anything worn](#9-anything-worn)

**One flow for everything, from a coat to a stone:**

1. **Its sheet in 2D**, alone, from as many sides as it needs, and approved.
2. **The model in 3D straight from that sheet**, whole, with its large shapes and folds where the picture has them, at its true size and on the measured body if it is worn.
3. **One pass in Blender to adjust it, and no more**: weight where something hangs or sags (a short fall, held where it is fastened), what comes through pushed back, a fold or an edge mended. Blender goes over the model; it does not make it.
4. Details, light model, relief, bones, movement, paint.

A garment is never cut into flat pieces and sewn on the body: it was tried with a coat and took several times longer than a boot shaped from its sheet and let settle. Flat styles go the same way without step 3.

**Three tries for each piece, with the sheet beside it, and then another way**, not a fourth: another cut of the cloth, a shape grown instead of dropped, a part taken from an earlier version that was liked. Numbers moved a little each time are not another way.

## 1. Before the first shape

- `thing.json` says `"sizes"` in centimetres against the body that wears or holds it, and `"matter"`: `{"sack": "leather", "buckle": "iron"}`.
- The object sheet has it from front, side and back, and **four large details**: a knot, a buckle, a seam, a corner. Those four are built straight from the picture, and they are what makes the rest believed.
- Ask: *if this came out perfectly as it is planned, would it look good?* If not, the plan is wrong, not the finish. Two rounds of mending a coarse sheet cost more than making it again.

## 2. The dense one

Between 200,000 and 2,000,000 triangles; nobody will ever download it. Everything that is a shape in the real thing is a shape here: thickness, turned edges, stitches, cord of three strands, the dent under a strap. From `forge.dense`:

- what is organic (a body, a boot, a root): `grow` from a field, balls and limbs melted into each other;
- what hangs: the cloth shaped from its sheet, and then let settle (below);
- what is made by a smith or a saddler: `tube`, `rope`, `knot`, `strap`, `buckle`, `stitches`, `patch`;
- the skin of the matter last: lumps, cracks, dents, some tenths of a millimetre along the outward direction. **Irregular**: an even pattern of cracks is read as scales. Cracks only where the thing bends.

## 3. Cloth that falls

- **Ten times larger** than it is: Blender's cloth is not made for things of twenty centimetres. Size back at the end.
- **Lay the net as the real thing has its seams**: lines along them, never a pole where many faces meet in a point, because there it collapses. What is sewn or tied is pinned softly (a third), not hard.
- **Something holds it from the first moment.** A flap begins already bent over the edge it will hang from. A strap that bites is a band of the cloth that shrinks, not a ring drawn on top.
- **What it falls on is closed.** An open bag throws the flap out on the wrong side: give it a closed body of the same outline instead. Against a back or a chest use the body's own surface; balls and capsules are for arms and legs, and hold cloth off a back.
- 10,000 to 15,000 points and 60 to 120 moments: about a minute. More points do not give better folds, only slower ones. Above two minutes something is wrong: usually the net is far denser than was meant.
- Thin leather or heavy wool lie between what is soft as a shirt and what is stiff as a board: try three values of bending on the same piece, look at the three, keep one.
- **Fullness**: a sack drawn together needs cloth twice as long round as its neck, hardly any slack from below upwards (slack becomes a belt across the belly), and a load whose outline is read from the sheet. `pressed(grid, along, deeper)` irons out what runs across and deepens the folds that run down, without another fall.
- **Print the size after each fall, before taking a picture.** It finds more faults than the picture, and at once.

**Clothes on a body**, learnt from a coat:

- If it shrinks instead of folding, it is too elastic: stiffen it until its edges change by less than two in a hundred.
- **Let it hang first, push the sleeves up afterwards.** A sleeve that is too long and held at the cuff is a strut: it lifts the armpit. Six centimetres pushed up at the end are what gives a sleeve its creases.
- Cloth left over at the chest: smooth that place, take what comes out as the new length of the cloth, and let it hang once more.
- A flap or a collar is shaped on the coat that already hangs. Made as a flat ring it stands off like a tray.
- Pockets, hems and stitches are placed **after** the fall, along the cloth itself: they bend with it and do not disturb it.
- Each layer begins clear of the one below, and follows the bones by its own cloth, not by that of its neighbour.
- If one half came out well and the other tangled, mirror the good one, and then break the likeness by hand: nobody's collar lies alike on both sides.

**What it weighs while it is made.** A field of `grow` costs the cube of its cell: a cliff of 48 x 10 x 44 m took 0.3 GB at 12 cm, 0.6 at 9, 1.7 at 7, 2.6 at 6, and over 10 at 5. So the cell is only as fine as the outline asks; what is finer goes straight into the picture when it is baked. One heavy run at a time, and a browser that draws in 3D without the card counts as one: three of them stop a computer of 32 cores.

## 4. The light one

1. Smooth the small relief away (it will be baked), then thin. `keep` is for joints that have to bend, **not for edges**: a flap whose rim was protected came out with a jagged rim (25 % of its outline in straight pieces), the same number of faces without any weight with 2 %.
2. Take away what nobody can see, and push in what lies hidden under another layer; lift the layer above by a millimetre: fewer faces cut corners, and the one below comes through.
3. Long thin triangles leave dark marks where the light should run smoothly, and the relief does not always hide them: thin again with fewer of them, or turn the edge across.
4. How many: by the picture, never by a number out of the air. **The near level goes by the closest picture in which the thing is seen alone** (the inventory, the creator: `$F facets near.glb --px N`, N = the dots it is high there); **the second level by a whole person** (`$F facets far.glb --px 900 --tall 1.78`). Each has to keep every outline under a tenth of straight pieces. A sack of 28 cm needed some 5,000 triangles for 420 dots and 1,800 for the second level. The faces go where the outline is: the bottom, straps, edges, hooks, cords.
5. Count what comes through: `swaps(light, dense)` looks from twelve sides and says where another piece is seen than in the dense one, and where a face is seen from behind, which is a hole. `LOOK ... in lumps` is a fault to mend; some hundredths of a percent in no lump are only edges. It was written after a hole that every other number had passed.
6. A thin sheet (a flap, a hem) is thinned first and made thick afterwards (`light`, then `.solid`): thinned with its thickness, its two sides come through each other.

## 5. The relief

`unfold` lays the light pieces in one sheet, `bake` writes what the painter needs: where each dot is, which way the dense surface looks, its hollows and its shadow. One sheet of 1024 for a thing in the hand, 2048 for somebody's clothes.
Seams of the net go where nobody looks (inside of sleeve and leg, under the flap). Where two layers touched in the pose of the baking, the ray takes the wrong one: such dots keep the light model's own place.

## 6. Paint out of the relief

The sheet gives **three tones for each matter** (itself, its hollows, its edges, with the painter's light taken out), and `$F tones SHEET.png sack=170,320,90,180` reads them from a piece of it that shows nothing else; WHERE each one goes comes from the relief. `forge.finish`:

```python
from forge import finish
f = finish.Finish('out/bake')
f.matter('sack', 'leather', ('#5b4029', '#241710', '#9c7850'), age=1.2)       # leather oilcloth cloth wool iron brass wood bone stone
f.matter('buckle', 'iron', ('#4a4a4c', '#3a2014', '#9a9a98'))
f.climb('#3a3026', .06).settle('#8a8272', .25)                                # dirt from the ground up; dust on what looks up
pictures = f.save('out/sack')                                                 # colour, direction, and hollows + roughness + metal
```

- **A tone read from the sheet is not the one to paint**: it is colour times the painter's light, and the game lights it again and bends it. Leathers and cloths came out dark, brown and flat until they were made to throw back 1.3 to 2.5 times as much light, the darker the more. Write the light of the game once into `"light"` of `forge/style.json` (`forge/daylight.py` says how), and `$F tones SHEET.png patch:cloth=X,Y,W,H hook:iron=...` gives both: as read, and the three to paint. Metal is only roughly right: look at it in the game.
- Sizes are true: a thread is a millimetre, a pore half of one. What would be finer than two dots of the picture is left out by itself.
- **Pictures by matter, not by person**: cloth, skin, metal and hair apart, each at the size its detail asks. One picture for everything is too coarse for the cloth and too large for the rest.
- **Calm colours.** What makes cloth rich is its relief and how dull it is; a loud colour or a strong grain reads as plastic.
- **Wear comes from the relief, never from a pattern**: `f.worn(TONE, 'sack', .6)` puts raw leather, rust or bare thread into creases and on edges, short and broken. A net of lines that the relief knows nothing of is read as veins drawn on it.
- Iron mirrors: where the game gives it nothing to mirror it is black, and `f.matter(..., metal=.5)` with a lighter tone is the way out.
- Roughness tells matter more than colour does: edges that hands touch are polished, hollows are dull.
- One story for each thing, not five: it has been rained on, OR it has been through a fire. `spot`, `thread`, `climb` and `settle` are for that.
- Still laid on from the sheet: a face ([modelling.md](modelling.md#a-realistic-face)), a tattoo, an emblem, embroidery. What is unique, and only that.

## 7. Onto the bones, and moving in clay

What came out of Blender stands still. Before any colour it is put on the real bones and moves: a coat that is beautiful standing and tears at the shoulder is not finished, and after the paint it costs the paint too.

```python
from forge import glb, rig, wear
coat = wear.take('out/coat.glb', 'out/pictures')                    # net, directions and pictures, as Blender left them
wear.follow(coat, bones, body, never=('hand', 'head'), loose=.06)   # the shares of the bones, read from the flesh under it
glb.write('out/keeper.glb', body + coat, bones, ['Idle', 'Walk', 'Lift'])
```

- Cloth follows **the flesh under it**, not the nearest bone: a sleeve beside the hip would go with the leg. `never`: what it must not listen to (a cuff does not follow the fingers). Further off than `loose` it goes evenly, as what hangs does.
- Layer by layer, from the skin outwards: the shirt on the body, the coat on body and shirt, the flap on the coat.
- A buckle, a button, a sole: `part.bones = ['foot_l']`, one bone, whole.
- What hangs by itself (coat tails, a scarf's end, a strap) gets a chain of its own, `bones.hang`, and `sway` ([animation.md](animation.md)).
- **The hard poses go in a file of their own**, `out/<name>_trials.glb`: an arm straight up, a knee to the chest, the trunk turned. They are for your eyes, to find where cloth tears or flesh shrinks, and the verdict on the bones does not wait for a pose that this one never makes. What fails there is written down as a limit, and shown.
- A long coat and legs: open the free arm a few degrees, make the trousers slimmer where the coat hides them, and push the front of the coat out where a knee comes. A bone you turned on purpose is told to the judge: `$F joints MINE BANK CLIP --meant upperarm,hand`.
- Then, still in clay: `$F joints`, `$F through`, and a film of standing, walking and the gesture that this one will make most. Show that film: it is the step in which most is refused.

## 8. The judge

In this order, and each before the next: sizes (`$F measure`), outline and relief (`$F facets --thing`), what goes through what (`$F through`), and then your eyes.

- **Dense above, light below**, same views, same light, in one picture. It shows most faults by itself.
- **Front, side, back, three quarters and the camera of the game, always**, before any number is believed. A cape that stood off like a tent was filmed only from three quarters behind, and passed.
- **Every number printed has its limit, taken from real life and written before measuring.** A figure without a limit is not a check: one of ours said "the hem stands 35 centimetres behind the hips" for two rounds and nobody called it a fault. A limit is never moved so that the thing passes.
- `facets --thing` counts folds of both kinds, those of the picture and those that are real shape: a better model is not punished for having its folds in the mesh. Being round is no fold.
- That all the checks pass does not mean that it is beautiful. Put it beside the sheet, or beside a photograph of the real thing, and write the three worst faults. If you cannot find three, look nearer.
- Is the way you used to make it better? Keep the last one that was liked, and show both without saying which is which.

## 9. Anything worn

Clothes, capes, packs, belts, in this order: (1) centimetres against the body; (2) a sheet of it WORN, side view included; (3) cloth fallen in Blender **on that very body, in the pose it stands in in the game**; (4) clay, still, from four sides; (5) limits from real life (how far off the back standing, walking, running);
(6) on the bones and moving, in clay, with its cost beside it; (7) the film stopped at its worst moment; (8) only then the user.

- It has to know **everything that may be under it**: sashes, skirts, straps, other outfits, every body of the cast. When a cape came closer, what had always been wrong under it began to show.
- Straps are fitted to the body, not to the loose cloth over it.
- When two causes hide each other, switch suspects off one at a time **and in pairs**: removing either changed nothing, removing both mended it.
- **Cloth that moves, for little**: a few points that swing (five by six are enough for a cape), and the card draws the rest: a smooth surface through them, never straight pieces; the folds of the fallen cloth as a relief that closes when the cloth is pulled and opens when it is gathered; the wind takes the hem first. [living.md](living.md)
