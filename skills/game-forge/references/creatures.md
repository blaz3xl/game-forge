# Monsters, bosses, NPCs

The same loop as a character. What changes is what they are for: a monster is a question asked to the player, and its body must ask it clearly.

## A monster

1. **One sentence about its danger**: "it waits still and jumps far", "slow, but the ground belongs to it". Outline, clip, effect and sound all say that sentence.
2. **Sheet** `creature`: profile, front, back, above. Say where its weight lies, how many joints a leg has, what it attacks with.
3. **Body**: flesh with `blob` (cell half of the finest thing seen), shell and horn with `loft`, `plate`, `tube`; the head as its own piece, jaw apart (it opens), eyes apart (they can glow or go out). `rough_up` for hide and stone.
4. **Bones** of a bank with that body or of a free model. Weight in `rig.weights` as for people.
5. **Attacks**, each as a row:

| attack | gesture that warns | seconds of warning | where it hurts (shape, size) | how one escapes | what it leaves |
|---|---|---|---|---|---|
| leap | crouches, tail goes stiff, growls | 0.6 | disc of 1.5 m where you ARE when it leaves the ground | step aside | dust, scratch marks |

Rules that make a fight fair: the warning is seen (body), read (mark on the ground) and heard, all from the first moment; the mark says exactly where it hurts, not more or less; two attacks never have the same warning; after attacking it is open for a moment, longer the stronger the blow was.

6. **Family**: three to five kinds out of one body ([below](#a-family-one-body-with-numbers)), each with an attack of its own. A change of colour alone is not another monster.
7. **Voice**: idle, notices you, warns, strikes, is hit, dies. Six sounds, two takes each. [sound.md](sound.md)

## A family: one body with numbers

- **One file whose pieces have names; each kind is a row**: which pieces it wears, height, belly, thickness of each limb, tone of the skin (only where the picture is marked as skin), its blow. Six kinds made so took 21 MB on the card where six files took 90, and the seventh is one line.
- **Two animals that are alike: one program and two sheets of numbers**, never two copied folders, or each fault is mended once and stays once.
- **What is there many times is made once.** One leg, straight and apart, sculpted and painted; all the others take it from there, with eight times the room in the picture.
- **Fatter or thinner when it is painted already**: swell the finished net along its relief too; outwards alone, the painted part sinks under belt and belly. Its clips were recorded by somebody slim: one still turn of both arms for each clip, until `$F through` finds no hand in the belly.
- **In the place of another**, equal it by the bulk of its body, not by the tip of its mane, or it comes out small.
- A small animal is worked at five times its size and shrunk when it is saved: the tools are measured for bodies of a metre.

## A beast on four legs

What makes it that beast and not its tame cousin, by numbers read off the sheet with a grid of metres over it:

- **Throat**: the line from chin to breast. A few centimetres too low and the animal is fat.
- **Ears**: broad leaves with a closed root sunk in the skull, hollow in front, thick at the root and thin at the rim.
- **Brow**: heavy, falling towards the snout, over the upper third of a small eye with ONE thick lid, the corner of the mouth level. Rising brow, rings of lids and a raised corner make the same skull friendly.
- **Mane**: many short flat tufts laid backwards, each row beginning where the one before is half gone, rolled to either hand. Long ones far apart look like a pineapple; in one line, sewn on.
  One that bristles shows the back between two rows: one row more in between.
- **Loose hairs**: one triangle for each, one or two at a place and more at the joints, every one with its own length and lean, in the tone of the skin that it grows from. Twelve hairs painted on a card close into a thorn a few steps away, and equal tufts are brushes. Long hair is tied point by point to the skin under it, not by its root, or it stands stiff when the leg bends. The feet are measured without hairs, or the lowest one lifts the beast off the ground.
- **Legs** thick to the ground; whatever grows out of them has a root.
- **Clips** of a bank's animal with other lengths of bone and nothing else: one that does not fit is left out and said, never mended by hand. Look at the rest pose first: its mouth may be open.

Its coat: [dense.md](dense.md#a-beast-with-a-coat).

## What flies, what is worn, what lies dead

- **A bird has two pairs of wings**: folded, one sculpted shell; open, painted feathers; the size of a bone says which is seen. Far cheaper than a wing that really folds.
- **A skull worn as a helmet is read by its teeth**, resting on the wearer's own brow, its sockets black and dull, leaned back. Cut off above the teeth it is a second head.
- **A hood** is a fan of arches over the head with a skirt to the shoulders. Traced from the skin under it, it has gaps.
- **The dead rest on their body**, not on an elbow, a rag or what they hold: `$F joints` looks at the trunk at the end of a clip that falls. What lies under it gives way by the smallest turn. Look at them from near and from the side.

## A boss

It is a small story in three acts, and each act teaches something that the next one demands.

- **Entrance** of 3 to 6 seconds: seen from afar, one gesture only it has, its music begins.
- **Phase 1**: three attacks that teach how it moves. **Phase 2** (60 to 70 % of life): the place changes or it does (loses the armour, breaks the pillars, lights up). One new attack, the old ones faster. **Phase 3** (25 to 30 %): the attack that is only its own; the combination of what was learned.
- **The bar of its balance**: enough blows, or one blocked in time, and it kneels: that is the moment for the great blow. It makes attacking worth while.
- **Ending**: it does not simply fall. What does it leave in the place?

A giant's hands, feet and neck grow, its head does not. Its blow: a third of the time to gather, a very short fall, half to get up again.
Size: from 2 to 6 persons high. Bigger ones fight as a place (hands, head and feet are different targets). The camera must be able to show it whole from where the player fights: try it with grey blocks before sculpting.
Its room: free ground at least 4 times its reach, cover that can be broken, no pillars between it and the camera.

## NPCs

- Not heroes: common faces, bent backs, working hands, one object that tells the trade. `crowd` gives six at once.
- One shared body per build (thin, broad, old, child if the game has them); faces and clothes by data ([modelling.md](modelling.md#many-people-out-of-few-pieces)). Never two alike in the same street.
- What makes them alive is what they DO: a clip for the trade, a look at who passes, a place to sit. Better than another garment.

## Combos

Shared by players, bosses and duelists: a chain of clips where each blow begins in the pose in which the last one ended.

```json
{"weapon": "hammer", "blows": [
  {"clip": "swing_r", "strike": 0.42, "next_from": 0.55, "next_to": 1.1, "leave_from": 0.7, "height": "mid",  "way": "right to left", "weight": 1.0},
  {"clip": "swing_l", "strike": 0.36, "next_from": 0.5,  "next_to": 1.0, "leave_from": 0.6, "height": "low",  "way": "left to right", "weight": 1.0},
  {"clip": "overhead", "strike": 0.6,  "next_from": null, "next_to": null, "leave_from": 1.0, "height": "high", "way": "down", "weight": 1.6}
]}
```

Heights and sides alternate, weight grows, the last one leaves a mark on the ground and a silence after it. Trail, impact and sound grow in the same measure: if all three blows sound the same, there is no combo, there are three blows.
