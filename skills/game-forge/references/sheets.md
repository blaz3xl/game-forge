# Design sheets: ordering them, measuring them

A sheet is a technical drawing with the soul of an illustration. It must be beautiful enough to approve and dull enough to measure.

## thing.json

`forge/things/<id>/thing.json` holds what is particular to the thing; the style adds the rest of the order.

```json
{
  "name": "Orla", "height": 1.74,
  "brief": "a beekeeper in her forties, broad and long-armed, ... a coat of waxed linen with a straw hood, from whose hem long narrow strips hang to the calves and swing when she runs ...",
  "left_right": "the smoker's strap goes from her left shoulder to her right hip; bracer only on her left arm",
  "arms": 45,
  "faces": ["shouting in attack", "startled", "hurt"],
  "extra": {"gloves": "both gloves, back and palm, and one turned inside out"},
  "pieces": ["the hood, outside", "the hood, inside", "the coat", "the belt with its pouches", "the glove with its bracer", "one boot", "the end of one hanging strip, large"]
}
```

**What a brief says**, looking at the picture of the step before, piece by piece:

- what it is, and what makes its outline unmistakable as a black shape; who (sex, age, build, trade, temper), or for an object its parts from the grip to the working end, or for a creature how many limbs and where its weight lies;
- **what stays** from the step that was accepted, by name, and what disappears;
- layers from the skin out: what has thickness, what hangs, **how each part moves** and how heavy it is, what is not symmetrical;
- what the face feels; matter, wear and light; colours by name of the palette; what it must NOT have;
- what the picture is for: to be measured and modelled, to be laid on a model, to choose a mood.

Say what is seen, not what is felt: not "mysterious", but "a hood that hides the eyes". **Then read it once: if the painter obeys every word to the letter, and a little too much, what comes out?** "A sagging roof" gives a ruin; "a ridge that dips a hand's width in the middle, sound and lived in" gives an old house. "Clear outlines" gives a line of ink round every thing: where the style has none, ask for clear shapes whose edges are told by light against shadow, and attach an accepted sheet for its finish. A hand "for the size" is painted as one more thing: write the measures. Other words that mislead: "scars" are painted as open wounds ("healed years ago, closed, grey, no hair on them"); "lighter towards the tips" is dyed hair ("one colour from root to tip"); "redder" is rouge; "a woman", with no age nor trade, is a face out of an advertisement: say how old, how tired, and what she lives from.

**It is in the game already**: `"today": "FILE"` in thing.json, a picture of it in the game or its `.glb`, goes to the painter with the first sheet, so that it is still the same person. Without writing it, a `.glb` of the game called like the id is taken, or `1_before.png` in its folder.

## The body first, and what it wears apart

When a person will wear more than one thing, or its clothes can be taken off or found, paint and model the **body in plain underwear** as one thing (`"body_only": true`) and each outfit, armour or cloak as another (`"kind": "outfit"`, `"worn_by": "<the body's id>"`): its sheet is then painted from the body's, so it has the same measure and pose.
Agree on the borders once for the whole game: neck, waist, wrist, knee, ankle. What a closed piece covers is hidden, not squeezed under it. Fixed or to be dressed is settled in [quick.md §3](quick.md#3-fixed-or-to-be-dressed): a fixed person is painted DRESSED on its sheets (plus the clothes' detail) and modelled in named parts; only one to be dressed has the body painted in linen and each garment apart.

Nothing is cut out of somebody else's model, not even to measure it.

## The sheets

| Sheet | Order | For |
|---|---|---|
| `turnaround` | first, always, for people | front, left profile and back, each as large as it can be: outline, proportions, colours, paint |
| `head` | when the head is seen close | large, bare neck, mouth closed and quiet, no painted shadow: forehead, nose, jaw in profile. In a realistic game page 1 shows it too, because there it decides |
| `locks` | hair of a special kind, in realistic or painted styles; usually the colours of `head` are enough | dense straight locks, each apart, ending in points: how its hair falls, thick or fine |
| `attitudes`, `legs` | **whatever has a body, before it is modelled** | its body as it really bends: six figures each ([below](#attitudes)) |
| `hands`; `grip` | **the same**; grip if it holds something | eight large hands: how long each finger is, how it folds, how it closes |
| `faces` | if it has expressions | only eyes, brows and mouth change: they become shapes of one face |
| `pieces` | for every hero | each garment without the body |
| `object` | weapons, items, props | front, side, back |
| `creature` | animals, monsters, bosses | profile, front, back, from above |
| `crowd` | six NPCs of a place | what they share, what tells them apart |
| `place`, `kit` | scenery | colour and mood; then its building pieces |
| `hud`, `hudkit`, `icons` | interface | the whole, then its pieces on green |
| `effect` | skills | the stages of an effect, as a reference for the code |

**Any other view** has a name of your own in `"extra"` of thing.json, and is ordered by it: `$F paint keeper gloves`. Without the cape, the legs, four hands, a three-quarter view (the turnaround has none: nothing is measured on it): what the painter never drew, the model cannot have. To have it counted in the plan, give the thing its whole list there: `"sheets": ["turnaround", "head", "hands"]`.

`turnaround` and `place`, `hud` are approved first; the others are painted FROM them (the picture is attached), never from words alone, or they will be somebody else's clothes.

## Arms

Apart from the body, or armpits, waist and hands cannot be modelled. If the bank rests in a T, 45 degrees still is better: shoulders modelled in a T look like coat hangers when the arms come down, and arms are down most of the time.
`rig.stance(arms=45)` puts the bones in the pose of the sheet.

## Attitudes

**Whatever has a body has its sheets before it is modelled**, and the clay is made to come out as true to them as it can: the turnaround first and, painted from it in one batch, large head, attitudes of the arms, legs and hands. Some ten minutes. For a stone or a cup the turnaround is enough; for somebody of the crowd too.

- `$F paint ID attitudes`: arms straight up from front, side and back; the trunk turned with an arm across; arms drawn back; bent forward. `$F paint ID legs`: a lunge, a squat from two sides, a knee raised, a side bend.
- `$F paint ID hands`: eight large pictures of the right hand, open, hanging, as a fist, spread. If it will hold something, `$F paint ID grip` too (`"grip"` in thing.json says what: "a round wooden haft 4 cm thick").
- A creature: `attitudes` as it moves, and its paws, claws or wings in `"extra"`: `{"paws": "the right fore paw from above, below and the side, resting, and striking with its claws out"}`.

When the clay is done, one look at it beside them, in the same views and attitudes:

```bash
$F beside ID out/clay.glb                                  # under each of its sheets
$F beside ID out/clay.glb attitudes "side@Climb:0.8"       # one sheet, and views of your own: an attitude, or a moment of a clip
```

Mend what is worst, and go on. A fold under the armpit, a wing on the back or a hip that breaks is nearly always the shares of the bones, not the bones: [modelling.md](modelling.md#3-clay).

**Fingers come from a real clip too**, as all movement does: a fist, and the hand closed round a weapon, are the closed hand of a clip of the bank, and the grip is fitted to that hand ([animation.md](animation.md)). Never angles out of one's head.

## Sculpt

Not a design sheet: the model's own grey pictures given back as a master's clay (`views`, `paint ID sculpt`, `carve`: [dense.md](dense.md#5b-sculpted-by-the-painter-the-ordinary-way)). The order is written by itself out of thing.json, in six parts, and **it is as good as what you put there**:

| Part | Comes from | Write it when |
|---|---|---|
| What it is | `name`, `brief`, the side it is seen from | |
| What stays | always: every outline, dot over dot; `"sculpt": {"stays"}` adds to it | something must stay straight, closed, smooth |
| **What has thickness, and how much** | `"sculpt": {"relief": {piece: words}}`, else `"matter"`, else `"pieces"` | always for the three or four pieces that are looked at most |
| What disappears | stains, soot, rust, damp: all that is only colour; `"gone"` | a mark of the sheet could be taken for a shape (a tattoo, a pattern) |
| Matter and light | one grey clay, even light from the upper left | never |
| What it is for | heights are measured out of it: shading, no drawn lines | never |

```json
"sculpt": {
  "relief": {"planks": "laid lengthwise, parted by grooves 4 mm deep, where the sheet has them", "bands": "forged iron 5 mm thick, hammer marks, round nail heads 5 mm high"},
  "stays": "everything straight and square"
}
```

Say it as to a person who has to make it with their hands: where it begins, what holds it, how deep in millimetres, what lies over what. Not "detailed", "epic", "high quality". Before sending, read it once and ask: *would somebody who never saw the sheet make this very thing?* `$F order ID sculpt` prints it.

`paint ID paint` orders the colour over that clay in the same way, for the third showing.

## What comes back

`$F sheet FILE --want 3` counts the figures, compares their heights and looks at the ground. Then look yourself:

- Do the views agree? Count buckles, look at which side things hang. Trust the front when they contradict each other.
- Is the profile a real profile? A nose that points a little towards the viewer makes a crooked face.
- Is there a cast shadow, a gradient, a letter? Order it again; do not paint over it.
- Is light painted in from one side? It will fight the game's. Ask for flat, even light, or take it out before laying the sheet on.
- Does it belong to this game? Put it beside an approved sheet.

What you refuse yourself also becomes a rule: `$F learn WHERE "rule"` is how an order changes, not only what the user sends back. Where:

- a sheet of one thing, `keeper.head`: nearly always the right one. A rule for `keeper` goes into ALL its sheets, and then the order of the head talks about the coat.
- a kind or a sheet of everybody, `person`, `turnaround`; or `all`. Several with commas: `keeper.turnaround, keeper.pieces`.

Then order it again. The sheet that was there stays beside the new one as `.before-1.png`, with its order.

- **The shape is wrong** (a coat too short, a strap on the other side): ONE thing changed and the old picture attached with `--ref`: "the same character; only the coat reaches the calves". Changing the whole text gives a different person.
- **The matter is wrong** (skin like wax, cloth like felt, an etched or over-sharpened look): write the words again and paint WITHOUT the old picture. Attached, it hands its matter on, and corrections on corrections get worse: in the realistic person where this was tried, the third and the fifth on top of another looked etched, and the one painted anew from better words was the best.

After two bad tries, the order is at fault: shorten it, remove contradictions, say the most important thing first.

Two things that come back wrong when a whole village is painted after its hero:

- **Everybody has the hero's face**, because the hero's sheet goes with the order for the finish. Say it: another person; then age, build, nose, jaw, hair, what life did to them. The sheet is there for its paint and light only.
- **Clothes come from today's shop**: a fly on the trousers, lapels, tails, soles with a heel. Describe the cut of the time, garment by garment: how it closes (cord, toggle, belt), where it ends, how the sole is sewn. And what it does not have.

## Expressions

Same head, same size, same view; only eyes, brows, mouth and the folds they pull. In the model: either separate pieces (`brow_l`, `mouth_shout`) shown one at a time, right for cel and toon; or moved vertices with the same faces
(morph targets) for painted and realistic ones. If nobody will ever see the face larger than 60 pixels, leave them out and say so.
