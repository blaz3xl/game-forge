# Effects: only code, each skill its own

An effect tells three things in this order: something is COMING, it lands HERE, and THIS is what it was. If it is only pretty, it is noise.

`assets/effects/forge-fx.js` (three.js) makes them without any picture or program: every effect is a function of its age, so that it can be stopped, filmed and corrected. Copy it into the game, or port its shaders (below).
If the game's style is painted and the user agrees, painted pictures moved by code are the stronger recipe: order the `effect` sheet, and use these functions for time and movement.

## The four beats

| Beat | Lasts | What is seen | Function |
|---|---|---|---|
| **Charge** | as long as it is held | matter is drawn INTO the weapon or hand; light climbs; the body tightens | `charge(weapon, tones, {hold})` |
| **Strike** | 0.05-0.2 s | what cuts the air leaves a trail tied to its real path | `trail(points, tones)` |
| **Impact** | 0.1-0.3 s | flash of 2-4 frames, matter thrown the way the force goes, both bodies stop for an instant | `burst(at, tones, {way})` |
| **Trace** | 1-4 s | the ground remembers: cracks that glow and go out, burns, frost, feathers | `cracks(at, tones, {radius, life})` |

The proportion between them is the weight: a great blow has a long charge, a very short strike, a rich trace. A quick one has almost only a trail.

`swarm(geometry, path, tones)` is for what comes out: bees, leaves, bones, petals, moths, coins. Model the thing with `shape.py` (a moth is a body and two plates; `flap` moves them) and give each its own way. `tumble` makes what falls turn over and lie flat at the end; `plumes: {wrist, many, from}` draws feathers on flat wings, which otherwise look cut out of paper.

A skill's file may also use `bone('name')` (a bone of the character), `await shape('file.glb')` (a modelled thing for a swarm) and, in the scene, `"camera": {"at": [x, y, z]}` to look at where the skill lands and not at who casts it.

## Two rounds: first in time, then in character

1. **Plain.** One flat tone, no objects: the trail that follows the weapon, the mark on the ground, the burst, and a light while it is held. Watch the clip first and say aloud what each second asks for ("he stays loaded for half a second: there the light climbs"). Show the film. What is judged here is only WHEN and WHERE.
2. **Its own.** With the times already right, give the same beats to the character's world: its tones, its matter, its creatures. A raven knight leaves feathers and not sparks; a toll keeper, coins. The times are not touched again.

Done in one round, a beautiful effect hides that it arrives late, and a late one is thrown away for its colour.

## From the card to the code

Every skill has its card ([plan.md](plan.md#4-the-skills-each-with-its-card)). Translate field by field; nothing in the effect that is not in the card.

- `palette` = four tones `[core, body, edge, ash]`, from hottest to dead. The core is nearly white of its own colour and tiny; the ash is dark and covers. An effect with only bright tones is neon.
- `element` decides how matter moves: fire rises and eats itself; ice grows in straight pieces and breaks; lightning is there, is not, is there; poison crawls and drips; shadow closes and drags inwards; holy light opens, falls from above, leaves things clean; blood is heavy and falls; stone bursts and lies; wind is only seen
  in what it carries; sound comes in waves that shake what is there.
- `shape` is the outline at full force seen from the game's camera. Draw it as a black shape: two skills with the same black shape are one skill.
- `objects` come from the idea, not from a catalogue. The nails of a coffin, the pages of a book, the coins of a toll.
- `motion`: the body begins, the effect follows from the same hand, in the same direction.

## The stage

`scene.json`:

```json
{"model": "out/paint.glb", "clip": "Attack_1H", "weapon": "../hammer/out/paint.glb", "hold": "hold.json", "skill": "skills/quake.js", "to": 3.2, "night": true, "camera": {"yaw": 28, "pitch": 14, "far": 6}}
```

`skills/quake.js`:

```js
export default ({ fx, stage, weapon, ends, follow }) => {
  const amber = ['#fff1cf', '#f0a63a', '#9c4a17', '#1d1512'], strike = 0.62;             // seconds of the clip: look at the film, do not guess
  stage.add(0, fx.charge(weapon, amber, { hold: 0.45 }));
  stage.add(0.4, fx.trail(follow(ends[0], ends[1], 0.4, 0.75), amber, { life: 0.22 }));
  const at = [0.1, 0.02, 1.1];                                                              // where the head lands: read it from the weapon's end at that second
  stage.add(strike, fx.burst(at, amber, { way: [0, 1, 0.2], stones: 14 }));
  stage.add(strike, fx.cracks(at, amber, { radius: 1.7, life: 3 }));
  return 3.2;
};
```

`node scripts/stage.mjs <project> forge/things/hammer/scene.json --film shots --frames 16`, then `$F strip shots` makes the sheet and the film. It uses the project's three.js, or the copy that comes with the skill. Without a browser tool, open the address and let the user look. `follow` reads the CLIP and lays a curve through its poses, never the frames of the screen: the end of a weapon goes at 50 m/s, and anything coarser is a polygon.

## The critic

Look at the film at playing size, then stopped moment by moment:

- Does the trail come out of the working end, or from the elbow? Does it follow the arc without corners?
- Does the impact happen in the frame in which the weapon arrives? One frame early or late is felt as softness.
- Cover the colours with your hand (or look in greys): is it still told from the others?
- A light edge round something dark (shadow ribbons with a pale rim) looks like a sticker: for shadow, all four tones dark.
- Neat rings, evenly spaced rays, a round glow that fades, perfect spheres: the four signs of a cheap effect. Break them with noise, tear the edge, leave gaps.
- Everything glowing at once: nothing glows. One bright point, the rest matter.
- Does it hide the enemy's warning? What the player must read always wins: own effects are thinner, enemies' marks are clearer.
- On pale ground, by day, at the lowest quality, twenty at a time.
- For people who see badly: no flashes over the whole screen, nothing that blinks more than three times a second, danger told by shape and not only by colour.

## Other engines

The shaders are short and need only noise. **Unity**: the same functions in HLSL, premultiplied blending (`Blend One OneMinusSrcAlpha`), trail as a mesh filled from the animation curve. **Godot**: `shader_type spatial; render_mode unshaded, blend_premul_alpha`; `ImmediateMesh` for the trail. **2D**: draw the same shapes in
the canvas or film the stage from the game's angle and make frames of it. Keep the rule of time: age in seconds goes in, never an amount added per frame.

In the game: reuse the meshes, throw away what is over (`Stage.tidy`), and put a ceiling on how many live at once.
