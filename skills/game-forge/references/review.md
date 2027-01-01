# Turning against your own work

The user should never be the first to see that the chin is wrong. After every step you change sides: you are now somebody who has refused better work than this, and who has thirty seconds.

## The pass

1. Take the picture: `$F look out/clay.glb --clay --head --views front,side,back,three`. Look at it at full size and shrunk to the size it is played.
2. Put it beside the sheet. Outline first: would the black shape be recognised? Then proportions, then planes, then details. In that order: a perfect buckle on a wrong torso is a wrong torso.
3. Write down **the three worst faults**, each as *where - what is wrong - what it should be - by how much*: "jaw, front view - narrows to a point like a woman's in this style - corners as wide as the cheekbones, 2 cm lower - +12 mm each side". A fault without a measure is a complaint.
4. Change **only** those. Keep the file from before.
5. `$F versus before.glb after.glb --head --sheet sheets/turnaround.png`: the picture of before and after, front and profile, and the list of pieces that moved. It also names what was only repainted, given another shine, or moved by another clip. If a piece is there that is not in your list, undo it: the user had accepted that piece.
   It compares two files. For a look that went through several passes put ALL of them side by side, same light, same sides (`view.beside('out/all.png', ['1.glb', '2.glb', '3.glb'])`): the newest does not win by being the newest, nor by being nearer the sheet in numbers. If it does not win at sight, the earlier one stays.
6. Again, at most three rounds per step. If the third still fails, the approach is wrong (a face straight from code that does not hold, a bad sheet, a bank that does not fit): say so and change it, instead of polishing.

When the user names a fault, do the same with theirs: their words first, exactly that, nothing else, before and after.

## What to look for, by style

| Style | The usual faults |
|---|---|
| **cel / anime** | chin like a needle on men; both sexes with one face; eyes flat on a round skull (they must sink a little in profile); nose as a cone; hair as a helmet; line of one thickness everywhere; shadows with soft borders; grey shadows |
| **toon** | parts too thin to survive the distance; no exaggeration; everything the same size |
| **painted** | paint that slides off the shape; light painted from two sides; noise instead of brush strokes; plastic shine |
| **dark fantasy** | clean, toy-like, symmetrical; saturated reds; gold everywhere; cartoon skulls; armour like a tin; smooth cloth; glowing eyes as a remedy for no face |
| **low-poly** | smooth shading mixed with facets; too many faces; colours without a plan |
| **realistic** | hair and beard like felt or moss, or with a hard upper edge; ears like slabs; face like wax; skin of one colour; eyes without a wet edge; clothes without thickness |

## By thing

- **People:** eyes at half the head; ears between brow and nose; hands as large as the face from chin to hairline; elbows at the waist; crotch at half the height; feet as long as the forearm; the neck comes out forwards, not up.
- **Creatures:** where is the weight? would it stand? do legs bend where the animal's bend? is the danger (jaws, claws, sting) the clearest thing?
- **Weapons:** haft thin enough for a hand (3 to 4 cm) and not longer than its wielder unless meant; head joined to the haft in a believable way; size at playing distance: usually 1.2 to 1.4 times the real one.
- **Places:** is there somewhere to go? does the eye find it? is there anything for scale (door, stair, barrel)?
- **Effects:** see [effects.md](effects.md#the-critic).
- **Motion:** everybody at rest like a fighter; an empty hand open in the air; a gesture in front of the chest, lost against the body; feet that slide, knees that lock, hands through the body, everything that starts and ends at the same moment.

## The whole cast on one sheet

A thing alone always seems good enough. When a game has many, photograph ALL of them in one light, five by four, whole, with their names, and the heads near on another sheet; then put each one in **stays**, **touch up** or **make again**, measured against the three that the user likes best, with one line of reason. The user goes over the list: they will see an ugly one that you let pass. Compute from the data, not by eye, how many share body, face, hair and clothes in one place: sameness lies more in the clothes than in the faces. The sheet also shows what is missing (a boss with a name and no body) and one body dyed to pass for three.

## A second pair of eyes

If helper agents were agreed (`rules.helpers`), give one ONLY the sheet, the picture and the style, without your reasons, and ask for the three worst faults. It has not fallen in love with the thing. If not, look away first: do another piece, then come back.

## Before it is called finished

- **Hard poses, in clay**: a strike, a crouch or a run, a fall. Armpits, groin, elbows and hems fail there and not at rest.
- **Nothing goes through the body**: `$F through FILE.glb`, every clip, with what it holds (`--held hammer.glb:hold.json`). Forearms in the trunk, a foot in the other leg, a boot through the hem; and the flesh that each joint loses. `gate` does not pass bones or clips of a body, nor does page 2 open, before it was asked. What is meant is said with its reason: `--meant "hand l:hip:he leans on his belt"`. It does not see cloth against cloth, nor what hangs on chains; look at those.
- **Four lights**: `$F lights FILE.glb`, and again with `--head`. Noon, against the sun, in the shade, by a fire. In the shade: is there light painted into the colour? By the fire: is the face lost? Against the sun: do hair and cloth still have an outline? It has no cast shadows and no shine: the last word is the game's.
- **Judge the saved file**, not what is in memory: read the `.glb` back, photograph that one.
- **Build it all once more from its source** and compare: what only exists in one file will be lost.
- By program: open edges where there should be none, pieces inside out, faces and weight against the budget. By eye: everything else.
- Where two skins painted apart meet (neck, wrist), their tone has to meet too. Look at that join alone.
- People who will stand together: no two share three of the same traits (age, build, face, hair, clothes, stance).
- What you did not check is said: "not seen on a phone", "the back was not painted from a sheet".

## Writing the verdict

`$F gate keeper clay pass "jaw widened, neck thicker"` is your own; `--user` only when the user has said it. `redo` with the reason when it is sent back; `skip` with the reason when the thing does not need that step. What the user sends back goes to `forge/memory.md` and waits for its rule: `$F learn WHERE "rule"`.
A rule is one sentence that a painter or a modeller would understand without having been there, with a measure if there is one. What is refused twice goes to `never` in `style.json` too.
