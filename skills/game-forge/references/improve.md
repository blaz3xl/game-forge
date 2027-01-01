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

**One person and one corner of the world, in the game itself**, in its camera and its light, before and after from the same spot. The corner has the ground, one large thing, some small ones and the light. The person goes by the quick way ([quick.md](quick.md)).

It is made beside what exists, never over it: a branch in git, and a way back that is one word (`?look=old`, or a scene apart). Put the pictures in `forge/things/ID/` as `1_before.png` and `2_after.png`, and `$F gallery forge/things/ID`. Show it (`$F show done ID`: one window, Accept, Again or Talk in the chat) and say what you still see wrong. **Nothing else is touched until they say yes.** What they say is written: `$F learn`.

### Putting it in, in three.js

Every named piece is a draw of its own, and a person has a hundred and more: **`$F join FILE.glb`** makes them one for each material before the file goes into the game (the skeleton and the clips stay; `--keep "mouth*"` leaves apart what the game shows or hides; a person whose clothes never change: add `--fixed`, [quick.md](quick.md#3-fixed-or-to-be-dressed); the named file stays beside, to be corrected). If the game has no `GLTFLoader`, it is in the skill: copy `vendor/three/examples/jsm/loaders/GLTFLoader.js` and `utils/BufferGeometryUtils.js`, `utils/SkeletonUtils.js` into its `lib/loaders/` and `lib/utils/`, if `REVISION` in its `three.core.js` is that of `vendor/three`.

```js
import * as THREE from 'three';
import { GLTFLoader } from '../lib/loaders/GLTFLoader.js';                // or 'three/addons/loaders/GLTFLoader.js'

export const NEW = new URLSearchParams(location.search).get('look') !== 'old';   // ?look=old: the game as it was
const steps = new THREE.DataTexture(new Uint8Array([150, 255]), 2, 1, THREE.RedFormat);   // two tones (drawn styles only)
steps.minFilter = steps.magFilter = THREE.NearestFilter; steps.needsUpdate = true;
const drawn = new Map();

function dress(root) {
  root.traverse((o) => {
    if (!o.isMesh) return;
    o.frustumCulled = !o.isSkinnedMesh;
    o.castShadow = !o.name.endsWith('_line'); o.receiveShadow = !o.isSkinnedMesh;   // a body that shades itself with a hard two-tone gets dirty
    const m = o.material;
    if (!m.isMeshStandardMaterial) return;                              // the dark line and the eyes come without light
    if (!drawn.has(m)) drawn.set(m, new THREE.MeshToonMaterial({ color: m.color, map: m.map, vertexColors: m.vertexColors, side: m.side, gradientMap: steps }));
    o.material = drawn.get(m);                                          // painted or realistic: leave the material as it is
  });
  return root;
}

// Put in place of what was there: an empty group at once, filled when the file has arrived. The game moves the group as it moved the old one.
export function put(name) {
  const group = new THREE.Group(); let mixer, now; const actions = {};
  new GLTFLoader().load(new URL(`../art/${name}.glb`, import.meta.url).href, ({ scene, animations }) => {
    group.add(dress(scene)); mixer = new THREE.AnimationMixer(scene);
    for (const a of animations) actions[a.name] = mixer.clipAction(a);
    (now = actions.Idle)?.play();
  });
  group.userData.move = (dt, clip) => {                                  // each frame: which clip, and how much time
    const next = actions[clip];
    if (next && next !== now) { next.reset().play(); now?.crossFadeTo(next, .15, false); now = next; }
    mixer?.update(dt);
  };
  return group;
}
```

In the game: `const me = NEW ? put('hana') : oldHana();` and each frame `me.userData.move?.(dt, going ? 'Run' : 'Idle')`. Scenery the same, without `move`; a thing that repeats is loaded once and `clone()`d (one with bones: `SkeletonUtils.clone`).

## 4. Replace in place

- **First a way back.** In git: their own unsaved work is theirs, ask before going on over it; then a branch, and one commit for each thing. Without git: a copy of each file in `forge/before/`, with its folder. The old file is put aside, never erased. Tell them the one line that brings it back.
- **The same file name, height, origin and side it looks to, the same names of bones and clips.** Ask the machine: `$F instead OLD.glb NEW.glb --game .` It says NO where the code would notice.
- **Their bones and movements stay, if they work.** `Rig('their.glb')` instead of a bank: the new body is made round THEIR skeleton and written with THEIR clips (`glb.write(out, parts, rig)` without `clips` takes them all). Look at the old clips first: if they are poor, say it, it is another thing to agree on.
- **A building that people already walk into**: paint over flat grey renders of it as it stands (`$F clay`), so that its footprint, doors and windows stay, and collisions and the inside are not touched. Roof, wall and stone are pictures that repeat without a seam and serve every building; only door, sign and window are its own.
- **Old and new side by side**, by day, at dusk, at night and in the rain, from near and from where it is usually seen. Say it when the old one wins. Often the old wins from afar and the new from near: then the cheap answer is to take the two or three best ideas of the new to the old.
- **Collisions, places of hands, speed of steps, the moment of each blow stay.** If a thing has to be larger, its collision is another change, and it is said.
- Light, line and steps of shade go into ONE place of the code that all things pass through, not into each model.
- Play it: walk, strike, be hit, open a door. A picture does not show that a clip was lost.

## 5. What it weighs

Before and after, in the same spot, on the device they play on: frames in a second or milliseconds a frame, calls to draw and triangles (`renderer.info.render` in three.js), kilobytes that are loaded. If it costs more than it gives, say so and take it out. [economy.md](economy.md)

## Then, all the rest

With their yes, the list goes into `forge/plan.json` ([plan.md](plan.md)), what is seen most first, in batches, each one played before the next. Page 1 and page 2 are not needed again: the sample was both.
