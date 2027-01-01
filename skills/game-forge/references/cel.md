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
from forge import body, cel, glb
from forge.rig import Rig
from forge.shape import blob

H = 1.62; SKIN, HAIR, SHIRT, CLOTH, SHOE = '#f5d0b5', '#4a3a7c', '#efe9dc', '#39456e', '#6b3b34'
rig = Rig('PATH OF THE SKILL/assets/bank/starter-human.glb').fit(H / 1.80, {'clavicle': .84}).hands(H); rig.stance(arms=45)      # or the file of the game's own people
lm = cel.face(chin=.88, scale=1.14); face = cel.calm(body.head(lm, tone=SKIN, soft=.12))
head = [face, *body.ears(lm, tone=SKIN), *cel.eyes(face, iris='#3f86c8'), *cel.brows(face, '#3a2c56'), cel.mouth(face), *cel.hair(face, HAIR)]
body.place(rig, head, lm)

def shoe(s):
    x, _, z = body.joint(rig, 'foot', s)
    return blob(f'shoe_{s}', [('limb', (x, .045, z - .02), (x, .036, z + .10), .040, .034), ('limb', (x, .05, z - .01), (x, .13, z - .005), .040, .046)], .008, .03, tone=SHOE).set(bones=[rig.names[rig.role('foot', s)]])

parts = head + [body.neck(rig, .66, SKIN), body.torso(rig, .84, tone=SHIRT)]
for s in 'lr': parts += [body.arm(rig, s, .74, SKIN), body.hand(rig, s, .85, SKIN), body.leg(rig, s, .84, tone=CLOTH), shoe(s)]
parts += cel.lines(parts)                                       # last of all
print(glb.write('forge/things/ID/out/ID.glb', parts, rig, clips=['Idle', 'Walk']), 'faces')
```

**Another decade.** `lm, head = cel.head('nineties', skin, hair, iris)` gives sharp chin, tall eyes under a strong upper lash, a black wedge for a nose and short hair in large angular spikes with a zigzag light; `cel.lines(parts, wide=.0042, uneven=.7)` gives a line of changing thickness. `cel.SHORT` is the table of the spikes, one row each: copy it, change rows until the outline is that of the sheet, and pass it to `cel.spikes(table=)`.

**Clothes** come from `garb.py`, grown round the bones in one skin and then cut, so that shoulder and hip hold when they move:

```python
from forge import garb
g = garb.Body(rig, shoulders=.95, chest=.88, waist=.92, hips=.95)                    # widths, read on the sheet
body_ = g.trunk(sleeves=True, loose=.013, to=1.5, hang=.86); coat = body_.cut(g.hem(1.12), g.open_((1.44, .03), (1.12, .076)), g.throat(.052), g.along('l', 1.1), g.along('r', 1.1))
legs = g.legs(loose=.008).cut(g.below(1.12), g.above(.285)); belt = g.ring(legs, 1.09, .036, .007)
parts += [coat.thick(.006).part('coat', '#c9484a', inside='#7a2a2e'), legs.part('trousers', '#333058'), belt.part('belt', '#7d472b')]
parts += [g.boot(n).part(f'boot_{n}', '#7d472b') for n in 'lr'] + [coat.ink('fold', [('front', .09, 1.28), ('front', .08, 1.20)], [.02, 0])]
```

Rest the arms near where the sheet has them (`rig.stance(arms=58)`): shoulders keep their corner. Folds are drawn where the sheet has them: sharp at both ends, full near the joint they come from. In the game, hair casts no shadow on a drawn face.

`$F look forge/things/ID/out/ID.glb --cel` draws it as the game will: two tones and line. `--head` from near. Then look at it beside its sheets, `$F beside ID forge/things/ID/out/ID.glb`. Here it is still a bare body in tight cloth: what it wears (jacket, skirt, belt, sleeves that open) is half of the character, and comes from the sheet.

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

One sun, and a `HemisphereLight` of a cold colour: the shade takes its colour from it. Two suns make four tones. Shadows with a hard edge (`THREE.BasicShadowMap` or a small radius). The page of the trial does this by itself when the family is `cel`. Babylon.js: `CellMaterial`. Godot: `diffuse_mode = Toon`, `specular_mode = Toon`. Unity: a toon shader of its own (URP has none ready: look at what the project has). Unreal: a post process of two steps.

**What the game already has** and brings no line: the same hull can be made in the game, a second mesh with the same bones, `BackSide`, and each corner pushed along its normal; on things with hard edges join the normals first, or the line breaks at the corners.

**Places** obey too: flat tones with one painted accent, two steps, the line only on what stands near or can be touched. Ground in two or three tones with clear edges. Leaves and grass in clumps with the normals of a ball, so that the shade is one patch.

## Refuse it if

The eyes look like stickers from the side, or sink into the face · the hair is a helmet, or shows the skull between locks · the shade breaks into islands on the face · both sexes have one face · the line is a cage of wires from afar · bare tight body where the sheet has clothes · hands like forks.
