# Animation: free motion on the file's own bones

Nobody invents a skeleton here and nobody animates people by hand while good free motion exists. One takes a file, keeps its bones and their names, changes their lengths to the character's measures, and checks.

**You do not animate. The animations are those that exist already, with their bones, and you put them on the model.**

**The order is fixed: pictures → model → adjust the model → the skeleton that the animation brings, with the model made round it → real movements that exist already, as they are.** A person's movement is never written with numbers, and a clip is never mended by turning an arm or pushing a strip to hide a fault of the model. What goes through, wrings or collapses is mended in the model, in the place of a bone or in the weights. Learnt from a lamp lifted by formula: the wrist turned 47 degrees on itself and the forearm none, and it looked broken at once.

**Best of all is a body that brings its bones and its weights**, made by people who do only that, with a clean licence: MakeHuman's body (CC0) has weights for the same names of bones as the bank. Face, clothes, weapons and paint are yours, from the sheets; close clothes are taken from that body's own surface, so that they bend as it does.

## Where to look

[bones.md](bones.md): every bank, rigger, model and service, with what it gives, its licence and its price, and a short rule to choose. Write in `forge/sources.md` what was taken, from whom, under which licence. Several banks share clips under other names: compare before showing one as new.

Ask before downloading: what, from where, how large, which licence. FBX has to become GLB (the engine's own importer, or FBX2glTF, or the user's tool): the forge reads `.glb`.
Clips packed with meshopt (Mesh2Motion's are) must be opened first: `node scripts/unpack.mjs <folder of clips> forge/bank/clips <clip>...`, which needs Node and nothing else; without names it opens them all.

Another bank may be used beside the first only if its bones have the same names, or a table of names is written and the result checked clip by clip.

## Choosing a clip

**First write the gesture in three sentences, as if to an actor: how it begins, what effort it makes, how it ends.** "The lamp hangs by his thigh; he lifts two kilos slowly, elbow low, the back leaning away; he ends still, the lamp before his face." Then look for a recording of that EFFORT, not of the place where the hand ends: a greeting also ends with the hand beside the head, and bent into the lifting of a lamp it stays a greeting, with its elbow thrown out and its legs asleep. Real bones and a real recording do not help if it is a recording of something else. For a gesture that will be seen a lot, show the user two or three candidates as film, side by side, and let them choose.

`$F bones bank.glb` lists bones and clips. Choose by weight and intention, not by name: a war hammer needs a clip in which the hips lead and the arms arrive late; a dagger one in which the hand leads. Look at it, with a name of that list: `$F film bank.glb bank.glb Attack_1H` (a bank without a body is drawn as sticks).
A clip that is almost right can be cut (`rig.piece(clip, a, b, name)`), reversed (`rig.reverse(clip, name)`), played at another speed or held on a pose. That is cheaper than another bank.

- **Two clips one after the other**: `rig.join(name, *clips)`, for a cast that the bank keeps in three parts (enter, shoot, exit).
- **A second bank with other names but the same rest pose**: `rig.borrow(bank, clip, name)` pairs the bones by place and copies their turns in the world. Look at its film before trusting it, as with every clip.
- **One-handed run with a two-handed weapon**: `rig.grasp(clip, spec, at, arm, fist=(clip, second))` bends the free arm so that its hand holds the haft in every pose, and returns the worst gap.

**For every movement that is seen much, bring two or three recordings and let the user choose**: standing, walking, running, the gesture that makes the character who it is, each blow of a combo. All on the character itself and not on a dummy, side by side, begun at the same time, in the same light, with a slow speed and a view from the side; say which one you would take and why. Words like "walks tired" mean something else to each person; three films do not.

**Before a gesture is given up, read the list of clips once more**: being hit and the jump were there. A clip called hit is often hardly seen: the beginning of a fall, the push backwards, is. Too large for the game: half of the clip, never another one invented. No run for that body: its walk with longer and quicker steps, each foot still on the ground while it carries, measured at the toe and not at the ankle; worked out for the two bones of the leg, and with three times the moments, or quick hooves sink between two.

**When may a clip be called recorded?** When you have measured it. Left and right equal to the tenth of a millimetre half a step later, or feet that go back at one exact speed, were made by hand or by a program. It serves just as well, and is called a ready clip.

**A clip of another body**: its rest is the moment whose pose is most like that of your sheet. With another moment the wings crossed over the head.

### The way this one stands

**People who look like dolls nearly always have the feet of a doll**: measure feet and knees of every way of standing before anything else. A game whose people all stood with their feet 37 cm apart over hips of 19 was cured by that alone: recorded legs of one clip (one straight, one loose) under the recorded arms of another.

The `Idle` of a bank is nearly always a fighter's: legs apart, one foot ahead, an open hand out to the side. On an old man, a clerk or a child it is wrong, and it is the clip that is seen most. `rig.calm()` in build.py is the quick cure. First say in one line how THIS one waits (weight, shoulders, what the free hand does); then look for a clip that is nearer; if there is none, bend the one you have:

`$F bend bank.glb Idle --feet .45 --stagger .5 --stand .7 --shoulders 5 --arms 6 --lean 6 --rest l` draws before and after and prints the line for build.py, `rig.bend('Idle', feet=.45, ...)`.

- `feet`, `stagger`: how far apart they are, sideways and front to back, beside the clip (.5 is half). `stand`: how much of the bend of the knees is taken away. The soles stay where the ground is.
- `shoulders` lowers them, `arms` brings the upper arms in, `elbows` opens them, `lean` and `head` tilt forwards: all in degrees.
- `weight='l'`: the weight on that leg, the hip out to its side and the other knee loose. It is how everybody waits who is not about to fight.
- `rest='l'`: that arm hangs and swings a little, its fingers half closed. An empty hand held open in the air says "fight" or "dummy". Over a wide coat add `apart=8`.

### What a gesture is for

Before choosing or making a gesture, write what it is FOR; that says where the hand goes, and it is read by the black shape of the body, not by its details:

| for | the hand | |
|---|---|---|
| `light` | before the face, at the height of the eyes, an arm half stretched ahead; the elbow below the hand | under the chest it lights only their own belly; beside or over the head it is a greeting |
| `call`, `threaten` | above the head | |
| `point` | at the shoulder, arm nearly straight | |
| `show`, `give` | at the chest, well ahead of it | |

`rig.reach('Raise', 'r', at=(.15, .14, .27), of='eyes', when=[(0, 0), (.8, 1), (2.2, 1), (3, 0)])` takes the hand there and back (metres from the eyes: out, up, ahead) and returns what the arm lacks. Then
`$F gesture mine.glb Raise --for light --hand r` measures its height and its distance from the body and draws the black shape from three sides. **LOOK means that nobody will read it from afar**: higher, further out, or towards the camera's side.

**What is lifted weighs, and the whole body says so.** The hand alone going up is a puppet's. Look for these, and refuse the clip if most are missing: it passes before the body and not round the side; the forearm folds first and the elbow follows, below the hand; the shoulder blade rises; the trunk leans a little away from the load and the weight goes to the other foot; hips, back, shoulder, arm and head set out one after another and not together; a small settling at the end, and what hangs from the hand comes to rest later than the hand.

Speed sells weight: heavy blows wait long, strike in 2 to 4 frames, and rest long. Do not stretch the whole clip; stretch the wait and the rest.

## Fitting

```python
rig = Rig('forge/bank/bank.glb')
rig.fit(H / 1.80, {'thigh': 1.06, 'calf': 1.06, 'upper_arm': .97})   # whole size, then single bones, both sides at once
rig.stance(arms=45)                                                  # the pose of the sheet, if not a T
```

**The animation brings its skeleton, and the character is made round it.** Take the bank's skeleton as it is, scaled as a whole to the height of yours, and model on its joints; a ready-made body is brought to those joints before it is bound, never the bones to the body. Then every clip fits with no correction: arms, hands on a haft, soles on the ground. Single lengths are changed only for somebody who is really built otherwise (a dwarf, an ogre, long arms).

**The distance between both shoulders is the first number to compare.** `$F joints mine.glb bank.glb`, without a clip, says it before anything moves: shoulders, hips and the length of every bone against the bank's. A clip carries only turns: on a body whose shoulder joints stand further apart than those of its own figure every bone points right and yet the arms hang off the body, running looks like a box, and two hands do not meet on a haft. Seen in a man with 45 cm between joints where the figure had 35: a real one of 1.80 m has some 35 to 38, and the rest of his width is flesh. The collar bone must point as the figure's does, too. Broad is made with muscle over the joint, never by moving the joint out.

**Put the bank's own figure beside yours, the same clip at the same moment, from the front and from the side**, before you believe a number or blame a clip. It is also what the user understands at once.

Then, for every clip that the character uses:

- `$F joints mine.glb bank.glb CLIP...` compares each bone's direction with the original (it must be the same movement), the height of the feet, and measures shoulders, elbows, wrists, hips, knees and ankles: how far the skin stretches and how far it folds.
  It names the bones that differ. A hand that you opened or an arm that you bent on purpose is not a fault: `--meant pinky,ring,upperarm_l` (part of a name is enough) leaves it out of the verdict.
- `$F film mine.glb bank.glb CLIP` puts the original above and yours below, moment by moment. **Show this to the user**, that is what they can judge.

What to do with a LOOK:

| | Usually | Cure |
|---|---|---|
| shoulder collapses | modelled in a T; too few rings | `stance(arms=45)`, `divide()` round the armpit |
| elbow or knee like a hose | joint is not in the middle of the limb | move the limb over the bone, one more ring on each side |
| hand passes through the hip | character wider than the mannequin | a wider `shoulder` in `fit`, or slimmer clothes at the hip; the clip stays |
| foot in the ground or floating | legs changed without the hips | let `fit` do it; check the sole's thickness |
| something goes through the body | nobody looked at every moment | `$F through MINE.glb`, with `--held` what is in the hand; it names the clip, the second and the place |
| shoulder, elbow or knee goes thin when it bends | skin that goes straight from one bone to the next loses flesh by the cosine of half the angle | `$F through` says how much; `rig.halves()` once, before writing: one more bone in each joint that turns half as far and swells a little. The bank's bones and clips stay as they were. More rings help only after that |
| skirt goes through the thigh | weights only from the spine | let it take them from the legs too, or hang it in chains and `sway(closed=...)` |
| helmet bends | soft weights | `part.bones = ['head']`: metal and wood belong to ONE bone, cloth and skin to several |
| forearm like a wrung cloth | many real clips keep the whole turn in the hand's bone (over 100 degrees in a blow) | the clip stays; the MODEL gets a helper bone in the forearm that takes half the turn, by a rule |

## From a text or a video

When no bank has the gesture (sweeping, warming one's hands, a greeting of that people), a sentence or a film of ten seconds can give it: one person whole in the picture, still camera, good light, close clothes. The film must be the user's own or with leave, never from films or other games. Look at the licence of the MODEL, not only of the program: many rest on bodies that are for research only. Which ones may be used: [bones.md](bones.md#movement-out-of-a-text-or-a-video).
What comes out is raw: clean the feet, cut the loop, bring it to the bones by `rig.borrow`, and film it as any other clip. For blows, rolls and deaths a bank made by hand is usually better.

## What the bank does not know

Capes, strips, braids, tails of cloth, big ears: `rig.hang(name, parent, points)` adds a small chain that hangs from a bone of the file; `rig.sway(clip, wind=(0, 0, -6), keep_out=[...])` lets it swing and writes it into the clip. `stiff` from .3 (leather) to .05 (silk); long torn strips: `stiff=.07, drag=.14`, with the air of the run against them (`wind=(0, 0, -7)`). `keep_out`: capsules of trunk, thighs and arms. In a loop the end meets the
beginning by itself; in a clip that does not loop, the chains hang for `settle` seconds before it begins. Three kinds, each with its own call and `only='beginning of the names'`:

- **Loose strips** (a torn cape, braids): as above.
- **One garment that goes round the legs**, modelled as strips (a closed coat, a skirt): `rig.sway(clip, closed='skirt', keep_out=[('thigh_l', 'calf_l', .11), ...])`. The strips move together; one by one they part, and the knee comes out between two of them.
- **What only hangs** (a lantern on its ring, a pendant): `stiff=0`. With any stiffness it stays lying as the hand lay when it was modelled. But what hangs before a cloth that widens downwards (keys before a coat) would go into it, for `keep_out` knows legs and not cloth: there `stiff=.45`.

Then look at it from the front at the widest step. 

If the engine has its own cloth or spring bones, leave the chains and let it move them.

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

**The fist fits what it holds.** A fist taken from a clip is as wide as whatever its actor held: round a dagger it floats, into a great haft it sinks. `rig.close(clip, radius, hand='r')` closes each finger, joint by joint, until its flesh touches a haft of that radius, and brings the thumb round from the other side. It returns `palm`, where the haft has to lie for that thickness (put it in `hold.json`), and the gap of each finger. `when=[(0, 0), (.3, 1)]` opens and closes it. Worked out once for each weapon, it costs the game nothing; in the game, keep one set of turns for each thickness (thin, middle, thick) and mix them. Knuckles that go white, veins and lines are not shape: the material draws them ([living.md](living.md)).

Refused at first sight, always: hands that cross each other, arms like tubes, a one-handed blow bent until two hands hold it.

`$F carry mine.glb hold.json CLIP...` follows it through all moments: is the second hand on the haft, does it enter the ground, and when may it go from its rest to the hand.

`$F aim mine.glb hold.json CLIP --face z --write` finds how the weapon must lie so that its working face goes first at the strike, and says the second of the strike. If a blow must reach the ground and stays above it, add `--ground WEAPON.glb`: it leans the weapon in the hand (up to 14 degrees, nobody sees it) instead of touching the clip.

- **Second hand off the haft**: choose another two-handed clip first; then slide the grip; then correct that arm in the engine (inverse kinematics of two bones). Never let it float.
- **Something carried**: the legs of the rest, and the arms of a carrying clip held still against the chest, or they dance with the basket. A tool in both hands: only the WRISTS turn, until both fists lie on the line that joins the hands, and the tool is put on that line. A thin stick asks for a tighter fist than a sword.
- **A guard without a shield**: the trunk of a recorded parry, held where it stops the blow; the legs of a guard that can walk (a parry is a lunge, and nobody walks in one); and the hands where they cover, by how LONG the thing is: a dagger before the chest with the free hand under it, a sword upright, a haft across, bare forearms. Look at it with the weapon a beginner holds and from the game's own camera: what reads well with a sword is, with a dagger, one arm hanging and the other in the air.
- **Draw and put away** are one clip: putting away is drawing backwards (`rig.reverse`). The weapon changes place at the moment when hand and rest are nearest: `carry` gives the second and the jump. Under about 12 cm nobody sees it.
- **If the jump is larger, or it looks odd**: do not fight it. Summon the weapon: it goes out on the back (0.12 s) and forms in the hand (0.2 s) with the skill's own matter: embers, ink, feathers, sparks. It is quicker for the player too. Decide it once for the whole game, not per weapon.

## Creatures

Look for a bank with that body (quadruped, bird, spider). If there is none, the free model you start from has bones: use those. Only when nothing exists at all, write the movement as code on the bones that the file has: walk as phases of legs, breath, head that arrives late.
See [creatures.md](creatures.md).

## In the engine

Blend 0.1 to 0.2 s between clips; blows enter in 0.05 s. A hit is ADDED on top of what one is doing, it does not replace it. Tie the speed of the run to the metres covered. Stop both bodies for 0.03 to 0.08 s when a blow lands: it costs nothing and is half of the weight.
