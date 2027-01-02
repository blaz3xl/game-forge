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

**Then copy a whole person that works, and change its numbers.** Do not begin from an empty file:

```
$F example person ID          young, modern: round smiling face, short tousled hair, dress with a skirt, flying scarf, satchel, boots
$F example person-90s ID      the nineties: sharp chin, spikes, open jacket, trousers, gloves, belt and bag, black folds
$F build ID                   writes forge/things/ID/out/ID.glb, with its clips
```

Everything that changes stands at the top of `forge/things/ID/build.py`, and each line says on which sheet it is read. In the first, **places are written in dots of the sheet**, as you see them. **`$F read ID` first**: it takes off both sheets where head, chin, middle line, eyes, mouth and soles are, and the tones of skin and hair, and rules the two pictures, so that collar, belt, hem and boots are read and not guessed. Go down the list with them open; take out the pieces that your person does not wear, bring from the other one those it does. The one in the example is nobody: whatever you have not changed is not yours.

- **The head first**, as on its sheet; how she reads at the size of the game comes last (`SEEN`, her height on the screen in dots: eyes and brows grow by it). With `sheets/head.png` in place, building prints `cel.against`: your face beside the sheet's, which number to move and by how much (`face.png` shows both). A help, not an exam: an open mouth is wider than a shut one.
- **Hair is one round mass with locks lying on it**, and its volume is what makes somebody be recognised. Short and tousled: `cel.tousled(face, HAIR, locks, round_=MASS)`, one row of `LOCKS` for each lock: where round the head, where it begins, where its point ends, how wide, where the point goes and how far it stands out. Smooth, ending in one line (a bob, a page's cut): `cel.smooth(face, HAIR, long_=)`, `SMOOTH` in the example. Long hair that falls: `cel.hair(wide=)`. Angular spikes: `cel.spikes`, rows of `cel.SHORT`. Change rows until the outline is that of the sheet from the front, the side and behind.
- **Clothes** are grown round the bones in one skin (`trunk`, `legs`) and then cut, so that shoulder, elbow and hip hold when they move; a garment over another: `.out(.009)`. Where there is a belt, `g.tied(skin, its height)` first: cloth, belt and skirt then bend together. `g.skirt(waist, hem, wide=, deep=, pleats=)` has real folds and `g.swing(CLIPS)` lets the knees push it; `g.leaves(name, paths, wide, 'spine_03', TONE)` makes flat tails (scarf, ribbon, sash), each with its chain, which `rig.sway(clip, only=name)` moves.
- **Folds** are black wedges, `ink`, where the sheet has them: each is born at a seam, an armpit, a knee or the belt and tapers to a point. Few and long; loose ones look like leaves.
- **Somebody who waits**: `rig.calm(parts=parts)`, or the Idle of the bank is a fighter's. It opens the arms as far as what is worn needs. By hand: `bend(arms=)` above 0 brings them to the body, **below 0 opens them**.
- The file of the game's own people instead of the bank: `Rig('their.glb')`, the same lines. `rig.halves()` before writing, or elbows lose half their flesh.

Show it: `$F show clay ID` in grey and already moving, and after their yes, with its tones, `$F show done ID`.

`$F look forge/things/ID/out/ID.glb --cel` draws it as the game will: two tones and line. `--head` from near. Then look at it beside its sheets, `$F beside ID forge/things/ID/out/ID.glb`.

## Correct by a number

| They say | Change |
|---|---|
| "the eyes larger", "farther apart", "harder" | `cel.eyes(wide=, tall=, at=(from the nose, from the chin), tilt=, round_=, open_=)` |
| "the chin" | `cel.face(chin=)`; any other point of the face: `cel.face({'jaw': (x, y, z)})`, in metres, added |
| "angry", "sad" | `cel.brows(tilt=)` below 0 is sad; `cel.mouth(smile=)`, below 0 downwards, `open_=` |
| "that lock" | its name, `lock_04`; the whole: `fringe sides back long_ drop lift loose`. Hair that is not this one (a tail, a bun, spikes) is made with the same `tube(..., flat=.4, tip=True)` |
| "the line" | `cel.lines(parts, wide=, face=, uneven=)`; thicker if it is played from afar: about a dot and a half on the screen. It takes half the faces of each piece (`share=`) |
| "older", "younger" | `cel.face(wide=)`, above 1 rounder and younger; eyes lower and larger; `cel.blush` |
| "she does not smile" | `cel.mouth(open_=, smile=)`: 1 open, with teeth and tongue |

It speaks or blinks: make the shut eyes and the open mouths as pieces of other names, and let the game show one at a time.

## In the game

Two steps of shade, in one place for all that is loaded. Eyes, mouth and line come without light (`KHR_materials_unlit`) and are left as they are. In three.js, `assets/three/put.js` of the skill does it, and puts people and scenery in place ([improve.md](improve.md#putting-it-in-in-threejs)).

One sun, and a `HemisphereLight` of a cold colour: the shade takes its colour from it. Two suns make four tones. Shadows with a hard edge (`THREE.BasicShadowMap` or a small radius). **Teeth and bars on crowns and roofs are the shadow map seen on the thing itself**: `sun.shadow.normalBias` of one dot and a half of it (44 m over 2048 dots: .03). Much more, and the small shadows under sills and eaves are lost. The window of `$F show` does this by itself when the family is `cel`. Hair casts no shadow on a drawn face. Babylon.js: `CellMaterial`. Godot: `diffuse_mode = Toon`, `specular_mode = Toon`. Unity: a toon shader of its own (URP has none ready: look at what the project has). Unreal: a post process of two steps.

**What the game already has** and brings no line: the same hull can be made in the game, a second mesh with the same bones, `BackSide`, and each corner pushed along its normal; on things with hard edges join the normals first, or the line breaks at the corners.

**Places** obey too: flat tones with one painted accent, two steps, the line only on what stands near or can be touched. Ground in two or three tones with clear edges. Leaves and grass in clumps with the normals of a ball, so that the shade is one patch.

## Refuse it if

The eyes look like stickers from the side, or sink into the face · the hair is a helmet, or shows the skull between locks · the shade breaks into islands on the face · both sexes have one face · the line is a cage of wires from afar · bare tight body where the sheet has clothes · hands like forks.
