# Anime and drawn styles

Nothing here is baked and nothing has pores. **The game works out two tones of shade with its own light, a dark line goes round things, and everything else is shape and flat colour.** So it is light, quick to make, and one number corrects it.

Who paints: the sheets; and on the model only what is drawn in the drawing too: eyes of a special kind, marks of the face, tattoos, patterns, emblems. Never skin, never folds as a photograph.

## What makes it convince, in this order

1. **Outline of the whole at playing size**: hair, shoulders, skirt, boots. Three big shapes, one of them only theirs.
2. **The head**: a little large (1.1 to 1.3 of a real one), round skull, short lower face, small chin; a nose that is a point, almost no lips.
3. **Eyes**: large, low on the head (at or under its half), flat ON the face, thick upper lash with a corner, two lights. Both lights on the same side in both eyes.
4. **Hair in thick pointed locks**, in layers that overlap, each with its own size. Not a helmet, not threads.
5. **The edge of the shade is clean.** One patch on the cheek or under the fringe, no islands: `cel.calm(face)`.
6. **The line is uneven**: thicker outside, thinner on the face, none round eyes and mouth.

## A person, whole

**It begins with the sheets** (turnaround, head, attitudes, hands: [sheets.md](sheets.md#attitudes)), accepted. No person is built without them, not even as a trial: a body with no sheet is a doll, and anime is in the drawing, in the shape of the clothes, the locks of the hair, the eyes, legs and shoulders of few sure curves.

Then the code builds **what the sheet shows**. Measure on it, and change every number and tone here: height, chin, eyes, each lock, widths of shoulder, waist and hip, and its clothes as pieces with thickness ([modelling.md](modelling.md)). What follows is only the order of the pieces and their names, never the person to show. Run it from the folder of the game.

```python
import sys; sys.path.insert(0, 'PATH OF THE SKILL/scripts')
from forge import body, cel, garb, glb
from forge.rig import Rig

H = 1.62; SKIN, HAIR, TOP, SKIRT, BOOT = '#f5d0b5', '#4a3a7c', '#efe9dc', '#39456e', '#6b3b34'
rig = Rig('PATH OF THE SKILL/assets/bank/starter-human.glb').fit(H / 1.80, {'clavicle': .78}).hands(H); rig.stance(arms=58)      # or the file of the game's own people
lm, head = cel.head('modern', SKIN, HAIR, '#3f86c8')             # or 'nineties'
body.place(rig, head, lm)
g = garb.Body(rig, shoulders=.95, chest=.88, waist=.90, hips=.95); WAIST, HEM = g.y(.34), g.y(-.72)                  # widths and heights, read on the sheet

whole = g.trunk(sleeves=True, loose=.008, faces=1500, to=1.1); top = whole.cut(g.hem(WAIST - .02), g.throat(.050), g.along('l', .62), g.along('r', .62))
legs = g.legs(faces=1300).cut(g.below(HEM + .22), g.above(.27))
parts = head + [body.neck(rig, .66, SKIN), top.thick(.004).part('top', TOP), g.ring(whole, WAIST, .034, .006).part('belt', BOOT), g.skirt(WAIST, HEM, tone=SKIRT, dark='#2b3454'), legs.part('legs', SKIN)]
for s in 'lr': parts += [g.arm(s, faces=300).cut(g.after(s, .45)).part(f'arm_{s}', SKIN), g.hand(s, faces=380).part(f'hand_{s}', SKIN), g.boot(s, faces=380).part(f'boot_{s}', BOOT)]
parts += [top.ink(f'fold_{s}', [('front', x * .11, g.y(.80)), ('front', x * .09, g.y(.66)), ('front', x * .085, g.y(.52))], [.016, .009, 0]) for s, x in (('l', 1), ('r', -1))]
parts += cel.lines(parts, wide=.0036, uneven=.6)                 # last of all
rig.calm(); g.swing(['Idle', 'Walk'])                            # the bank's Idle is a fighter's stance: this is somebody who waits; and the skirt swings, outside the legs
print(glb.write('forge/things/ID/out/ID.glb', parts, rig, clips=['Idle', 'Walk']), 'faces')
```

- **Hair.** 'modern' brings `cel.hair`, locks that fall. **Short and tousled is another thing**: `cel.spikes(face, HAIR, table)`, large pointed locks, one row of `cel.SHORT` for each: where it grows, where its point ends, how wide. Copy the table and change rows until the outline is that of the sheet, from the front and from the side.
- **Clothes** are grown round the bones in one skin (`trunk`, `legs`) and then cut, so that shoulder, elbow and hip hold when they move. A jacket: `.cut(g.hem(1.12), g.open_((1.44, .03), (1.12, .076)), ...)`, `.thick(.006).part('coat', RED, inside=LINING)`; a garment over the first one: `.out(.009)`.
- **Folds** are black wedges, `ink`, where the sheet has them: each is born at a seam, an armpit, a knee or the belt and tapers to a point. Few and long; loose ones look like leaves.
- **The nineties** (`'nineties'`): sharp chin, tall eyes under a strong lash, a black wedge for a nose, spikes with a zigzag light; a line of changing thickness, `cel.lines(parts, wide=.0042, uneven=.7)`.
- Limbs made with `body.arm` and `body.leg` instead: `rig.halves()` before writing, or elbows lose half their flesh.

Show it: `$F show clay ID` in grey and already moving, and after their yes, with its tones, `$F show done ID`.

`$F look forge/things/ID/out/ID.glb --cel` draws it as the game will: two tones and line. `--head` from near. Then look at it beside its sheets, `$F beside ID forge/things/ID/out/ID.glb`.

## Correct by a number

| They say | Change |
|---|---|
| "the eyes larger", "farther apart", "harder" | `cel.eyes(wide=, tall=, at=(from the nose, from the chin), tilt=, round_=, open_=)` |
| "the chin" | `cel.face(chin=)`; any other point of the face: `cel.face({'jaw': (x, y, z)})`, in metres, added |
| "angry", "sad" | `cel.brows(tilt=)` below 0 is sad; `cel.mouth(smile=)`, below 0 downwards, `open_=` |
| "that lock" | its name, `lock_04`; the whole: `fringe sides back long_ drop lift loose`. Hair that is not this one (a tail, a bun, spikes) is made with the same `tube(..., flat=.4, tip=True)` |
| "the line" | `cel.lines(parts, wide=, face=)`; thicker if it is played from afar: about a dot and a half on the screen |

It speaks or blinks: make the shut eyes and the open mouths as pieces of other names, and let the game show one at a time.

## In the game

Two steps of shade, in one place for all that is loaded. Eyes, mouth and line come without light (`KHR_materials_unlit`) and are left as they are. In three.js:

```js
const steps = new THREE.DataTexture(new Uint8Array([120, 255]), 2, 1, THREE.RedFormat);   // the shade, the light
steps.minFilter = steps.magFilter = THREE.NearestFilter; steps.needsUpdate = true;
const drawn = new Map();
function cel(root) {
  root.traverse((o) => {
    if (!o.isMesh || !o.material.isMeshStandardMaterial) return;
    const m = o.material;
    if (!drawn.has(m)) drawn.set(m, new THREE.MeshToonMaterial({ color: m.color, map: m.map, vertexColors: m.vertexColors, side: m.side, alphaTest: m.alphaTest, transparent: m.transparent, opacity: m.opacity, gradientMap: steps }));
    o.material = drawn.get(m);
  });
}
```

One sun, and a `HemisphereLight` of a cold colour: the shade takes its colour from it. Two suns make four tones. Shadows with a hard edge (`THREE.BasicShadowMap` or a small radius). The window of `$F show` does this by itself when the family is `cel`. Hair casts no shadow on a drawn face. Babylon.js: `CellMaterial`. Godot: `diffuse_mode = Toon`, `specular_mode = Toon`. Unity: a toon shader of its own (URP has none ready: look at what the project has). Unreal: a post process of two steps.

**What the game already has** and brings no line: the same hull can be made in the game, a second mesh with the same bones, `BackSide`, and each corner pushed along its normal; on things with hard edges join the normals first, or the line breaks at the corners.

**Places** obey too: flat tones with one painted accent, two steps, the line only on what stands near or can be touched. Ground in two or three tones with clear edges. Leaves and grass in clumps with the normals of a ball, so that the shade is one patch.

## Refuse it if

The eyes look like stickers from the side, or sink into the face · the hair is a helmet, or shows the skull between locks · the shade breaks into islands on the face · both sexes have one face · the line is a cage of wires from afar · bare tight body where the sheet has clothes · hands like forks.
