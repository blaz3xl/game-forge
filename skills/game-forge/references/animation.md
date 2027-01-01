# Animation: free motion on the file's own bones

Nobody invents a skeleton here and nobody animates people by hand while good free motion exists. One takes a file, keeps its bones and their names, changes their lengths to the character's measures, and checks.

## Where to look

[bones.md](bones.md): every bank, rigger, model and service, with what it gives, its licence and its price, and a short rule to choose. Write in `forge/sources.md` what was taken, from whom, under which licence. Several banks share clips under other names: compare before showing one as new.

Ask before downloading: what, from where, how large, which licence. FBX has to become GLB (the engine's own importer, or FBX2glTF, or the user's tool): the forge reads `.glb`.
Clips packed with meshopt (Mesh2Motion's are) must be opened first: `node scripts/unpack.mjs <folder of clips> forge/bank/clips <clip>...`, which needs Node and nothing else; without names it opens them all.

Another bank may be used beside the first only if its bones have the same names, or a table of names is written and the result checked clip by clip.

## Choosing a clip

`$F bones bank.glb` lists bones and clips. Choose by weight and intention, not by name: a war hammer needs a clip in which the hips lead and the arms arrive late; a dagger one in which the hand leads. Look at it: `$F film bank.glb bank.glb Sword_Attack`.
A clip that is almost right can be cut (`rig.piece(clip, a, b, name)`), reversed (`rig.reverse(clip, name)`), played at another speed or held on a pose. That is cheaper than another bank.

- **Two clips one after the other**: `rig.join(name, *clips)`, for a cast that the bank keeps in three parts (enter, shoot, exit).
- **A second bank with other names but the same rest pose**: `rig.borrow(bank, clip, name)` pairs the bones by place and copies their turns in the world. Look at its film before trusting it, as with every clip.
- **One-handed run with a two-handed weapon**: `rig.grasp(clip, spec, at, arm, fist=(clip, second))` bends the free arm so that its hand holds the haft in every pose, and returns the worst gap.

Speed sells weight: heavy blows wait long, strike in 2 to 4 frames, and rest long. Do not stretch the whole clip; stretch the wait and the rest.

## Fitting

```python
rig = Rig('forge/bank/bank.glb')
rig.fit(H / 1.80, {'thigh': 1.06, 'shin': 1.06, 'upper_arm': .97})   # whole size, then single bones, both sides at once
rig.stance(arms=45)                                                  # the pose of the sheet, if not a T
```

Then, for every clip that the character uses:

- `$F joints mine.glb bank.glb CLIP...` compares each bone's direction with the original (it must be the same movement), the height of the feet, and measures shoulders, elbows, wrists, hips, knees and ankles: how far the skin stretches and how far it folds.
- `$F film mine.glb bank.glb CLIP` puts the original above and yours below, moment by moment. **Show this to the user**, that is what they can judge.

What to do with a LOOK:

| | Usually | Cure |
|---|---|---|
| shoulder collapses | modelled in a T; too few rings | `stance(arms=45)`, `divide()` round the armpit |
| elbow or knee like a hose | joint is not in the middle of the limb | move the limb over the bone, one more ring on each side |
| hand passes through the hip | character wider than the mannequin | wider `shoulder`, or open the arms a few degrees |
| foot in the ground or floating | legs changed without the hips | let `fit` do it; check the sole's thickness |
| skirt goes through the thigh | weights only from the spine | let it take them from the legs too, or hang it in chains |
| helmet bends | soft weights | `part.bones = ['head']`: metal and wood belong to ONE bone, cloth and skin to several |
| forearm like a wrung cloth | the whole turn of the hand falls on one bone | a helper bone half way that takes half the turn; the same at shoulder, hip and knee, always by a rule, never by hand |

## From a text or a video

When no bank has the gesture (sweeping, warming one's hands, a greeting of that people), a sentence or a film of ten seconds can give it: one person whole in the picture, still camera, good light, close clothes. The film must be the user's own or with leave, never from films or other games. Look at the licence of the MODEL, not only of the program: many rest on bodies that are for research only. Which ones may be used: [bones.md](bones.md#movement-out-of-a-text-or-a-video).
What comes out is raw: clean the feet, cut the loop, bring it to the bones by `rig.borrow`, and film it as any other clip. For blows, rolls and deaths a bank made by hand is usually better.

## What the bank does not know

Capes, strips, braids, tails of cloth, big ears: `rig.hang(name, parent, points)` adds a small chain that hangs from a bone of the file; `rig.sway(clip, wind=(0, 0, -6), keep_out=[...])` lets it swing and writes it into the clip. `stiff` from .3 (leather) to .05 (silk); long torn strips: `stiff=.07, drag=.14`, with the air of the run against them (`wind=(0, 0, -7)`). `keep_out`: capsules of trunk, thighs and arms. In a loop the end meets the
beginning by itself. If the engine has its own cloth or spring bones, leave the chains and let it move them.

Faces: open the mouth on the strike, close the eyes at the hit, at most 3 or 4 changes per clip.

## Hands and weapons

The weapon has its grip at its own origin and its working end up (+y). `hold.json` says how it is held:

```json
{
  "hand": "DEF-hand.R", "palm": [0, 0.08, 0.02], "turn": [0, 0, 90], "grip": [0, 0, 0],
  "end": [0, -0.35, 0], "tip": [0, 0.95, 0],
  "other": "DEF-hand.L", "reach": 0.07,
  "rest": {"bone": "DEF-spine.003", "at": [0.12, 0.1, -0.16], "turn": [0, 0, 155]}
}
```

`palm`, `turn`: from the hand's bone to where and how the haft lies. `end`, `tip`: the two ends of the weapon (for the ground, and for the trail). `other`: the second hand of a two-handed weapon. `rest`: where it waits when it is put away. `"hang": true`: a lantern, a bucket, a censer: the trial page lets it hang straight down; in the game give it a swing.

Refused at first sight, always: hands that cross each other, arms like tubes, a one-handed blow bent until two hands hold it.

`$F carry mine.glb hold.json CLIP...` follows it through all moments: is the second hand on the haft, does it enter the ground, and when may it go from its rest to the hand.

`$F aim mine.glb hold.json CLIP --face z --write` finds how the weapon must lie so that its working face goes first at the strike, and says the second of the strike. If a blow must reach the ground and stays above it, add `--ground WEAPON.glb`: it leans the weapon in the hand (up to 14 degrees, nobody sees it) instead of touching the clip.

- **Second hand off the haft**: choose another two-handed clip first; then slide the grip; then correct that arm in the engine (inverse kinematics of two bones). Never let it float.
- **Draw and put away** are one clip: putting away is drawing backwards (`rig.reverse`). The weapon changes place at the moment when hand and rest are nearest: `carry` gives the second and the jump. Under about 12 cm nobody sees it.
- **If the jump is larger, or it looks odd**: do not fight it. Summon the weapon: it goes out on the back (0.12 s) and forms in the hand (0.2 s) with the skill's own matter: embers, ink, feathers, sparks. It is quicker for the player too. Decide it once for the whole game, not per weapon.

## Creatures

Look for a bank with that body (quadruped, bird, spider). If there is none, the free model you start from has bones: use those. Only when nothing exists at all, write the movement as code on the bones that the file has: walk as phases of legs, breath, head that arrives late.
See [creatures.md](creatures.md).

## In the engine

Blend 0.1 to 0.2 s between clips; blows enter in 0.05 s. A hit is ADDED on top of what one is doing, it does not replace it. Tie the speed of the run to the metres covered. Stop both bodies for 0.03 to 0.08 s when a blow lands: it costs nothing and is half of the weight.
