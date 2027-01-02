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

6. **Family**: three to five variants from one body by proportion, pieces (horns, plates, rags), one dye and one different attack. A change of colour alone is not another monster.
7. **Voice**: idle, notices you, warns, strikes, is hit, dies. Six sounds, two takes each. [sound.md](sound.md)

## A beast on four legs

What makes it that beast and not its tame cousin, by numbers read off the sheet with a grid of metres over it:

- **Throat**: the line from chin to breast. A few centimetres too low and the animal is fat.
- **Ears**: broad leaves with a closed root sunk in the skull, hollow in front, thick at the root and thin at the rim.
- **Brow**: heavy, falling towards the snout, over the upper third of a small eye with ONE thick lid, the corner of the mouth level. Rising brow, rings of lids and a raised corner make the same skull friendly.
- **Mane**: many short flat tufts laid backwards, each row beginning where the one before is half gone, rolled to either hand. Long ones far apart look like a pineapple; in one line, sewn on.
- **Legs** thick to the ground; whatever grows out of them has a root.
- **Clips** of a bank's animal with other lengths of bone and nothing else: one that does not fit is left out and said, never mended by hand. Look at the rest pose first: its mouth may be open.

Its coat: [dense.md](dense.md#a-beast-with-a-coat).

## A boss

It is a small story in three acts, and each act teaches something that the next one demands.

- **Entrance** of 3 to 6 seconds: seen from afar, one gesture only it has, its music begins.
- **Phase 1**: three attacks that teach how it moves. **Phase 2** (60 to 70 % of life): the place changes or it does (loses the armour, breaks the pillars, lights up). One new attack, the old ones faster. **Phase 3** (25 to 30 %): the attack that is only its own; the combination of what was learned.
- **The bar of its balance**: enough blows, or one blocked in time, and it kneels: that is the moment for the great blow. It makes attacking worth while.
- **Ending**: it does not simply fall. What does it leave in the place?

Size: from 2 to 6 persons high. Bigger ones fight as a place (hands, head and feet are different targets). The camera must be able to show it whole from where the player fights: try it with grey blocks before sculpting.
Its room: free ground at least 4 times its reach, cover that can be broken, no pillars between it and the camera.

## NPCs

- Not heroes: common faces, bent backs, working hands, one object that tells the trade. `crowd` gives six at once.
- One shared body per build (thin, broad, old, child if the game has them), interchangeable garments, dyes and hair by data. Twelve pieces of each kind make hundreds of people; never two alike in the same street.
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
