# Light and the last picture

Good pieces under poor light look poor. This is what joins them, and nobody has to know its names to ask for it: **you propose, in plain words**, and they say yes to a picture.

## How to propose

1. Look at the style, the camera, the weakest machine and **what the game already has**. Count what is there before adding.
2. Choose the **two to four** that give this style most, in the order of the table. Say what each will look like, not what it is called: "rays between the trees in the morning; cheap".
3. One place of the game, before and after, same camera, with the milliseconds of each. By day, by night, and with people.
4. They choose. What they did not choose is not put in by the back door.

Do them from top to bottom: each needs the one above it. Rays and halos over flat light are make-up on a grey wall.

## What there is

| Name, if they use it | What is seen | The cheap way | What it costs | Not when |
|---|---|---|---|---|
| **Directional light** | one sun or moon: all shadows fall one way, warm side and cold side | one light with a shadow map round the hero; the sky as a second, soft and of another tone | the shadows: everything that casts is drawn again | never leave it out; in cel style its edge is hard |
| **Ambient occlusion** | corners, feet of walls and folds go dark; things stand on the ground | painted in (`shade`) for what does not move, a soft blot under what does; on the whole screen only on strong machines | painted: nothing | flat styles |
| **PBR textures** (colour, roughness, metal, relief) | iron looks like iron and wet like wet without being painted so | relief and roughness from the dense model, in two small sheets beside the colour; **the colour without light in it**, or it is lit twice | memory and download | cel, toon, low-poly: one tone is the style |
| **Tone and colour grading** | the whole picture is of one world: cold shadows, held-back reds, no burnt whites | a few lines at the very end, one set for each hour and place, blended | almost nothing: the best value of the table | never; but it does not mend a poor palette |
| **Emissive and bloom** | flames, runes and eyes give light; a soft halo | only what is marked as light, drawn small and blurred; a real light only for the few that matter | one pass over part of the screen | over everything: it looks like fog and hides the modelling. Runes on all things are neon |
| **Fog and distance** | depth, air, a mood; hides where the world ends | by height and distance, in the colour of the sky behind it | almost nothing | where the player has to see far |
| **Volumetric light** | rays through trees, windows, dust | a few slanted sheets of light that fade as one looks along them, and moving dust; marching through the air only if the style lives on it | sheets: little. Marched: dear | at noon, in the open, everywhere |
| **Instancing** | a full world: thousands of stones, plants, candles | one model drawn many times, each with its own turn, size and tint; those out of sight left out; scattered by rule, not by hand | the processor goes down, not up | less than some dozens of the same |
| **Planar reflections** | still water, polished floor | first wet ground that shows the sky, or a mirrored picture of the few large things; the true one at half size, one plane at a time, only when in sight | the true one draws the scene a second time | waves, mud, floors of rough stone; phones |
| **Depth of field, motion blur, grain** | cinema | in a scene that one watches | one pass each | in play: they hide what the player must see |

## A light that somebody carries

A lantern, a torch, a staff. It is the cheapest drama there is, and it goes wrong in the same five ways every time:

- **The light has its own bone, at the flame**, not at the fist nor at the handle; the page or the engine hangs its lamp there. What hangs from the hand swings from a second bone at the ring, a moment later than the hand.
- **The solid parts throw a shadow, the thin ones do not.** Rods, wires and glass draw hard lines on the coat, so they are left out; but tank and lid stay in, or the thing floats: everybody misses the shadow on the ground, nobody misses that of a wire.
- **The one who carries it throws a shadow too**, away from the lamp. A small shadow map is enough (512), beginning beyond the lantern itself so that it does not shut in its own light.
- It lights the near side of its bearer, warm, and falls off within a few steps. The far side keeps the cold light of the place: both are wanted.
- **The same metal is not equally bright everywhere**: roughness changes with wear (polished where the hand goes, dull where it has rusted). One single value is what makes metal look like plastic.

## Rules

- **The light tells where to go** ([maps.md](maps.md#6-dress-it)): the brightest is the goal or the danger.
- **One ceiling for all of it**, in milliseconds, in the style's `budget`, beside that of living things ([living.md](living.md#what-it-costs)). Each has a switch, and a weak machine loses them from the bottom of the table upwards: the sun and the grading stay.
- **Skin, cloth, metal and hair are judged in four lights** before they are given for good: noon, against the sun, shade, and night by a fire. What looks right in one only was made for that one.
- A fair game: fog, halo and grading may not hide a blow that is coming. Look at a fight with each of them.
- **Every place where people stop has its own fire**, and a fire that is seen lights what is round it: a flame that gives no light is the first thing that looks cheap. Use what already hangs there (lanterns, candles, braziers) before adding anything.
- **Far from every fire people keep half of their colour**, under a cold light with a thin edge. All grey, they are statues. Measure it: how much colour skin has beside a fire and away from it.
- **Nothing hides the hero**: a crown or a roof between the camera and the hero opens by a screen of dots round them. No more draws, nothing see-through. In three.js: `opens` in `assets/three/put.js`.
- **Noise without a sine** in clouds, mist and smoke. `fract(sin(dot(p, ...)) * 43758.5)` is rounded by the card otherwise in each square, their borders do not meet, and the clouds are torn paper with straight edges. `vec3 q = fract(p.xyx * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z);` costs the same.
- **The sun of a game asks for darker paint than a studio**, about a quarter for a beast. Look at it from its side in the sun of the morning, in a real fight: from the front at noon a beige one looked right.
- **Brown hair turns red in the sun of the game**: the painter's brown already has light in it. Six tenths of its brightness and two thirds of its strength set it right. Judge hair of any colour from behind, with the sun on it and without.
- **Say what was not tried**: another card, a phone, a crowd.
