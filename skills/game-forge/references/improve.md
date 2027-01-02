# A game that exists already: better, and still itself

"Improve my game with its own style, the people and the world." The game is theirs and it works: what changes is how it looks, a little at a time, and every step can be undone.

## 1. Look

1. `$F scan`: engine, camera, colours, models, what the code asks for by name, and what seems poor. It reads code, it does not see: each line is a place to look at.
2. **See it.** Run the game as its README or its `package.json` says and take two pictures in its own camera, one with a person near and one of the world. If there is no browser here that you can use, ask them for two screenshots, and go on meanwhile with its models: `$F look FILE.glb --views front,three,side` (`--cel` for anime), all the people on one sheet.
3. Read the notes that `scan` names, above all what was refused before.

**The style is the one the game has.** Say it back in two lines, with its colours (`$F init --family ...` writes it, then correct `forge/style.json` by what you saw; its `ground` is the background of the SHEETS, not the ground of the game). Another style, or a step towards another, only with their yes. If the game has three styles at once, ask which of its own things is the one they like best: that is the measure of all.

## 2. Tell, in one message, in their language

- **What is good and stays.** Truly: two or three things.
- **What spoils the whole**, ordered by how much is gained for how little. Usually in this order, and models come late:
  1. light: one sun with a direction, a fill of another colour, shadows that hold things to the ground, a sky and its air ([light.md](light.md));
  2. how surfaces answer: two steps of shade and one dark line in anime ([cel.md](cel.md)), less shine, the same for ALL that exists;
  3. colours: few, the person clearer than the ground, each place with its own;
  4. the ground and its edges: what fills most of the picture ([maps.md](maps.md), [living.md](living.md));
  5. size of one thing beside another;
  6. things of another style, or that say nothing;
  7. then new models: who is seen most, first.
- **What each takes**: small, middling or large; what you need from them; which pictures have to be painted and who paints ([painters.md](painters.md)). No money, and nothing is downloaded without asking.
- **What you will do first**: the sample below. One question at most.

## 3. One sample of two things

**One person and one corner of the world, in the game itself**, in its camera and its light, before and after from the same spot. The person goes by the quick way ([quick.md](quick.md)); the corner, [below](#a-corner-of-the-open-air).

**A person who exists only in the code of the game** (boxes and spheres, no `.glb`) reaches the painter as it is today: the capture with the person near, cut round it, is `forge/things/ID/1_before.png`. The order for its sheets finds it there and asks for the same person.

It is made beside what exists, never over it: a branch in git, and a way back that is one word (`?look=old`, or a scene apart). Put the pictures in `forge/things/ID/` as `1_before.png` and `2_after.png`, and `$F gallery forge/things/ID`. Show it as everything is shown, **three windows one after another** (`$F show sheets ID`, its pictures; `show clay ID`, the grey model already moving; `show done ID`, finished; Accept, Again or Talk in the chat in each), and say what you still see wrong. **Nothing else is touched until they say yes.** What they say is written: `$F learn`.

### Putting it in, in three.js

1. **`$F join FILE.glb`** for each file: a person has a hundred and more named pieces, each one a draw of its own; joined, five (the skeleton and the clips stay; `--keep "mouth*"` leaves apart what the game shows or hides; clothes that never change: `--fixed`, [quick.md](quick.md#3-fixed-or-to-be-dressed)). The named file stays beside, to be corrected.
2. **Copy `assets/three/put.js`** of the skill into the game's code. It gives `NEW` (`?look=old`: the game as it was), the two tones, and:

```js
import { NEW, put, scatter, path, clouds, living } from './put.js';
const me = NEW ? put('ID') : oldOne();                                   // a group at once: the game moves it as it moved the old one
me.userData.move?.(dt, state);                                           // each frame: 'Idle', 'Walk', 'Jog'...
if (NEW) { scatter(scene, 'tree', TREES); scatter(scene, 'flowers', FLOWERS, { shadow: false }); path(scene, [[0, 0], [1.6, -3], [5, -10]]); clouds(scene); }
const world = NEW && living(scene); if (world) { world.lawn({ half: 30, paths: PATHS, off: [[x, z, 3]] }); world.smoke([x, y, z]); }      // and each frame: world?.step(dt, me.position)
// TREES: [[x, z], { x, z, turn, size, tint }, ...]
```

**Does their code move the old one's limbs by name** (`arm.rotation.x = ...`, `getObjectByName('legL')`)? Look before putting the new one in: it has bones and clips instead, and that line stops the game. Leave it for the old one only (`if (!NEW)`). Anything new that stands in the way (a fence, a tree) needs its collision too, or one walks through it: say which have none. And play one minute with the game's own camera: a crown, a roof or a hill larger than the old one comes between it and the hero. Smaller, further from the paths, or let it fade while it is in the way.

**What repeats is never `clone()`d: `scatter`** draws all of a kind at once, line included, each with its turn, size and tint. A thing with bones that repeats: `SkeletonUtils.clone`. Never `skeleton.pose()` on a file whose points are kept in whole numbers: it takes the bones out of their place. Keep the rest of each bone when it is loaded, and go back to that.

**What the game's states take**, from the bank of the skill: standing `Idle`, walking `Walk`, running `Jog` (or `Run`, faster), and a jump in three pieces: `Jump_Start` when the feet push, `Jump_Air` for as long as it is in the air, `Jump_Land` when it touches. A short hop: `Jump_Air` alone.

If the game has no `GLTFLoader`: copy `vendor/three/examples/jsm/loaders/GLTFLoader.js` and `utils/BufferGeometryUtils.js`, `utils/SkeletonUtils.js` into its `lib/loaders/` and `lib/utils/`, if `REVISION` in its `three.core.js` is that of `vendor/three`.

### A corner of the open air

`$F example corner ID`, then `$F build ID`: house, tree, bush, stones, flowers, fence and letter box in code that works. Change what is at its top to what **the sheet of the place** shows. What gives a corner its life, in the order in which it is noticed:

| | On the sheet, look at | With | Faces, once joined 1 or 2 draws for all of a kind |
|---|---|---|---|
| ground of two or three greens, and a **path** that leads somewhere | its colours, how it bends | `path()`; soft patches of the second tone | hardly any |
| **round trees of two tones**, light above and dark below | how many heaps, where the trunk shows | `CROWN` | 2,200 |
| **a house of its own**: tiles one by one, eaves, shutters, flowers at the window | roof, door, what hangs on its walls | `ROOF`, `TILE`, `WINDOWS`; **footprint and door of the old one** | 9,500 |
| what stands at its foot: bushes, stones, a fence | against walls and along the path, never alone in the middle | `scatter` | 650, 130, 600 |
| **flowers and blades** in clumps, more beside the path | two or three colours | `scatter`, no shadow, no line | 750 |
| **large soft clouds**, low over the horizon | white and the tone of their shade | `clouds()` | 2 draws |
| one thing that says who lives there | a letter box, a signpost, a washing line, smoke | `world.smoke()` | 350 |
| **grass that parts** where one goes, dust at the heels | tone and height of the grass | `living(scene)`: `lawn()`, and `step(dt, me.position)` each frame | 5 draws, 7,000 |
| **no two houses alike** | another roof and wall for each | `tint` of `scatter`, or a second roof | |

All of it together should stay under 150,000 triangles and 25 draws: **count them** (`renderer.info.render`), for a first go has come to twice that; then fewer faces for whoever stands far (`build ID --faces 9000`) and a smaller lawn. Blades that look like knives are too tall and too light for the camera: `lawn({ tall: .15, colors: [...] })`, with three greens close to the ground's. Two or three houses, each with its own roof, wall and chimney, and not one repeated. Sizes beside the person: a door of 1.9 m, a tree of 4, a fence at the hip. **A world that answers is noticed before a better face.** The same game, given once to somebody without this skill, came back with grass that parts, dust, smoke and a letter that flies into its box, and it was liked more than ours, which had a better heroine on an empty lawn. So the corner is not finished until something in it moves by itself and something in it answers the hero. And **look at the heroine at the size the game shows her**: where she is a hand's breadth high, her face has to be read from there (larger eyes, a larger head if the style allows it, a little nearer the camera), not only on her sheet.

Nothing in rows: leave the turn and the size of each to `scatter`. Then the same by evening, if the game has one.

## If the game is in 2D

Same road, same one sample, same way back; what changes is what is replaced. Read [flat2d.md](flat2d.md) for the commands.

1. **Write down what the code expects of the old pictures, before anything new**: file, size of the cell, how many frames of each movement and in which order, frames a second, where the feet stand in the cell, which way it looks, whether the left is the right turned round, and whether pixels are smoothed. Look in the code that loads them (`spritesheet`, `frameWidth`, `atlas`, `slice`, `.import`, `.meta`), not only at the picture.
2. **See it in movement**: take a capture of the game with the hero in the middle of a screen, and lay all the frames of its run in one row. What spoils a 2D game, in the order in which it is usually worth mending:
   1. things of different scale or line on one screen: pixels of two sizes, a thick line beside a thin one. One number of dots for a metre and one line for everything;
   2. the hero does not part from the background: the background paler, bluer and softer the farther it is, the hero with the darkest dark and the lightest light;
   3. one flat background: planes at different speeds (`layers`), made from ONE accepted picture of the whole screen;
   4. movements of few frames or that slide: frames over a real movement (`sprites`, then `draw` in a drawn style), moved at the `groundSpeed` of their json;
   5. nothing answers: dust at the heels, a flash and a stop of some hundredths on a blow, grass and cloth that move, a shadow under the feet;
   6. then the rest of the people, the things and the letters of the screens.
3. **Its style decides how it is made.** Drawn, painted or cartoon: `sprites` and then `draw`. Pixel art, and only then: `sprites --pixel HEIGHT,COLOURS` with the height and the number of colours of its own hero; never turn a drawn game into pixels, nor the other way round, without their yes.
4. **The sample**: the hero standing, running and jumping, over one screen of background, in the game itself, before and after. No sheet skips the three showings: picture of the whole screen and sheets, model in grey moving (`sprites --clay`), drawn.
5. **Putting it in**: if the game reads the json that `sprites` writes (Phaser and PixiJS atlases), change only the loading. If it cuts an even grid by hand, every cell of a sheet is the same size: give it the new width, height, frames and the spot of the feet, in ONE place of the code. Collision boxes, speed of the hero and the moment of each blow stay as they were. For Godot and Unity the sheets are cut as any other, by their even cells; that has not been tried here.

## 4. Replace in place

- **First a way back.** In git: their own unsaved work is theirs, ask before going on over it; then a branch, and one commit for each thing. Without git: a copy of each file in `forge/before/`, with its folder. The old file is put aside, never erased. Tell them the one line that brings it back.
- **The same file name, height, origin and side it looks to, the same names of bones and clips.** Ask the machine: `$F instead OLD.glb NEW.glb --game .` It says NO where the code would notice.
- **Their bones and movements stay, if they work.** `Rig('their.glb')` instead of a bank: the new body is made round THEIR skeleton and written with THEIR clips (`glb.write(out, parts, rig)` without `clips` takes them all). Look at the old clips first: if they are poor, say it, it is another thing to agree on.
- **A building that people already walk into**: paint over flat grey renders of it as it stands (`$F clay`), so that its footprint, doors and windows stay, and collisions and the inside are not touched. Roof, wall and stone are pictures that repeat without a seam and serve every building; only door, sign and window are its own.
- **Old and new side by side**, by day, at dusk, at night and in the rain, from near and from where it is usually seen. What to look for: [review.md](review.md#once-it-stands-in-the-game). Say it when the old one wins. Often the old wins from afar and the new from near: then the cheap answer is to take the two or three best ideas of the new to the old.
- **Collisions, places of hands, speed of steps, the moment of each blow stay.** If a thing has to be larger, its collision is another change, and it is said.
- Light, line and steps of shade go into ONE place of the code that all things pass through, not into each model.
- Play it: walk, strike, be hit, open a door. A picture does not show that a clip was lost.

## 5. What it weighs

Before and after, in the same spot, on the device they play on: frames in a second or milliseconds a frame, calls to draw and triangles (`renderer.info.render` in three.js), kilobytes that are loaded. If it costs more than it gives, say so and take it out. What is sensible, and how to come down: [economy.md](economy.md#how-much-in-a-browser)

## Then, all the rest

With their yes, the list goes into `forge/plan.json` ([plan.md](plan.md)), what is seen most first, in batches, each one played before the next. Page 1 and page 2 are not needed again: the sample was both.
