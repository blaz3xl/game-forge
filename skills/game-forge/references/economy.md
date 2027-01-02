# Beautiful for little: what a thing costs

A game that runs in a browser or on a phone is refused for a jerk long before it is refused for a buckle. So what a thing costs is part of the design, written in `thing.json` beside its measures, and judged like the chin.

## The order

1. **Write the budget before the clay**: faces, bones, size of the paint, bytes that travel, draw calls, milliseconds; for one, and for as many as there will be together. If the game has something of the same kind already, the new one may not cost more at the same distance.
2. **Measure in the real game, before and after**, on the weakest machine that counts: work per frame of processor and of card apart, not frames per second. Find out which of the two holds the game back: they are cured differently.
3. What does not gain is taken out, however clever. What was not measured is not called cheaper.

## How much, in a browser

| A person | Faces, with the dark line | Draws, joined | KB |
|---|---|---|---|
| the heroine, whoever is seen near | up to 25,000 (a third of it is the line) | 5 | 1,500 |
| the others, up to ten at once | 10,000 | 5 | 1,000 |
| a crowd, or from afar | 4,000 to 6,000 | 5 | 900, shared |

The whole picture: under 300,000 triangles and 150 draws; on a phone, half. Draws stop a game before triangles do. **To come down, two commands**: `$F build ID --faces 9000` (the same person for afar, in ID.9000.glb; in a `build.py` of your own, `cel.lighter(parts, 9000)` before the line) and `$F join FILE.glb --fixed`.

## Where detail goes

- **Into the paint, not into the faces.** Folds, rivets, scars, chain and wrinkles are colour and normals taken from the dense model; faces are for the outline.
- **What is only seen near exists only near**: fingers, neck, strands of hair, buckles. From the second level of detail on they are neither faces nor bones.
- **What does not change is a picture.** A dragon asleep on the face of a die is a painting; it becomes a body only for the second in which it wakes. Numbers and letters go over the picture by code, so that one picture serves for all.
- **Share**: one skeleton, one set of clips, clothes in pieces from one atlas and dyed by code. Load what is in sight.

## The trick of the mist

One flat net, and a picture that the card reads: white lifts it, black sinks it. A short list says who stirs it (where, how wide, how strong), the same list for steps, blows, landings and spells. The processor writes a few numbers and never touches a vertex. Before computing anything for each thing, ask whether a picture read by the card can say it for all:

| Wanted | Picture |
|---|---|
| tracks in snow, mud, grass; ripples; blood, soot and frost on the ground | one sheet round the hero in which each step leaves a stain that fades |
| crowds far away | the bones of the common movements recorded once; each body reads its own row |
| flocks, swarms, embers, leaves | hundreds in one draw, moved by a formula of time and of their number |
| flags, tents, sails | the wind that already moves the grass |
| circles of songs, rains and warnings | all in one drawing of the ground |
| auras and spells | few sheets of light that turn, seen edge-on by a formula; not a thousand sparks |

What grows out of a surface (hair, fur, grass, moss) and what changes on a skin go the same way: [living.md](living.md). Light and the whole picture: [light.md](light.md).

Others: far people take a new pose less often, shared out, but never whoever walks near: with the ground going by at every frame and the legs at every second one, they stumble; shadows only for what is near; two cheap layers that slide over each other instead of one that is computed.
Whoever is within reach of a blow always moves whole: a trick of drawing never decides a fight.

## Coming into the world without a stop

"It drops for a moment while it loads" is hardly ever the number of triangles: it is one long thing done inside one frame. Count the frames of over 20 ms along the same ride, before and after, in the **browser and system that people play on** (Chrome on Windows speaks to the card through Direct3D and stops where Linux does not), as a first visit and as a second. What was found in a real game, 18 such frames down to 1, the worst from 116 ms to 21:

- **A picture is undone and sent in the frame that first shows it**: 57 to 93 ms for one of 2048 dots. Undo it beforehand (`createImageBitmap`) and give the card a strip of it in each frame: .6 ms. The pictures inside a model too, before the model is shown.
- **Whole numbers handed to a shader that wants decimals** (the bones of each point, a number of which piece it is): on Windows the program is made again at its first draw, 20 to 60 ms each. Ask for them as whole (`uvec4`, `vertexAttribIPointer`) or send decimals.
- **Shapes made by code the first time somebody comes near them**: houses, stairs, large props, 10 to 60 ms each. Make them all behind the cover of the way in, a few at each picture.
- **Programs**: whoever is not ready is left out of the picture for a moment, never waited for; and few are begun in one frame.
- **Boxes and titles of the interface** stop it too, the first time the browser draws their shadows and cut-outs: 30 to 110 ms. Draw them once behind the cover, as good as clear.
- **Throwing away costs as well**: fields and land left behind go a few at a time.
- Long work in pieces that give way: the budget of a frame is worth nothing if one piece takes three times as much.

Then look at the same places before and after: none of this may change a colour.

## Traps

- Thinning may tear the paint: a face that goes from one piece of the picture to another wears a strip of somebody else's. `dense.light` keeps every seam; whatever was thinned by another program is asked with `$F facets FAR.glb --near NEAR.glb`. A share of the whole says nothing, the largest wrong face does. Then photograph the skin **near**, at every level, beside the original: the outline is no proof.
- **The levels for afar come from the near one, thinned, never made apart**, or they come out with faults that nobody sees close: a head and a body that no longer share their rim (a dark line at the nape), hair or a hat tied to another bone, that stays behind or floats when it walks. Film each level walking, seen from near.
- A joint that swells or thins at the worst moment of a movement is measured against the body it had before, movement by movement; what was accepted is the limit from then on, and the other bodies keep theirs.
- What people cost: the same square and the same camera, empty and with forty, with the code of before and the new one.
- From afar the faces are wide, and what lies under a cloth comes through it: there, whatever is wholly covered goes.
- The cheap version is judged in motion and at playing size; the dear one in the creator, the inventory and the picture of the shop. Both have to hold.
- Phones: textures of whole floats and very large ones may be missing; try half floats.
