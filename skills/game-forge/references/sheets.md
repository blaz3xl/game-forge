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

What a brief must say, from large to small: who (sex, age, build, trade, temper), outline (what makes it recognisable as a black shape), layers from the skin out, materials, colours by name of the palette, wear,
what hangs and moves, what is not symmetrical, what it must NOT have. Say what is seen, not what is felt: not "mysterious", but "a hood that hides the eyes".
For an object: parts from the grip to the working end, how each is joined to the next, size beside a person. For a creature: number of limbs, where its weight lies, how it moves, where its danger is.

## The body first, and what it wears apart

When a person will wear more than one thing, or its clothes can be taken off or found, paint and model the **body in plain underwear** as one thing (`"body_only": true`) and each outfit, armour or cloak as another (`"kind": "outfit"`, `"worn_by": "<the body's id>"`): its sheet is then painted from the body's, so it has the same measure and pose.
Agree on the borders once for the whole game: neck, waist, wrist, knee, ankle. What a closed piece covers is hidden, not squeezed under it. For somebody who will always wear the same, one thing with its clothes on is cheaper.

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

**Whatever has a body has four sheets before it is modelled**, and the clay is made to come out as true to them as it can: turnaround, large head, attitudes, hands. One batch, some ten minutes. For a stone or a cup the turnaround is enough; for somebody of the crowd too.

- `$F paint ID attitudes`: arms straight up from front, side and back; the trunk turned with an arm across; arms drawn back; bent forward. `$F paint ID legs`: a lunge, a squat from two sides, a knee raised, a side bend.
- `$F paint ID hands`: eight large pictures of the right hand, open, hanging, as a fist, spread. If it will hold something, `$F paint ID grip` too (`"grip"` in thing.json says what: "a round wooden haft 4 cm thick").
- A creature: `attitudes` as it moves, and its paws, claws or wings in `"extra"`: `{"paws": "the right fore paw from above, below and the side, resting, and striking with its claws out"}`.

**No paint until the clay has stood beside each of them, in the same view and the same attitude**, and the three worst differences are mended:

```bash
$F beside ID attitudes out/clay.glb          # also turnaround, head, legs, hands, grip: the sheet above, the clay under it
$F beside ID attitudes out/clay.glb "side@Climb:0.8" "front@arms up"       # your own views: an attitude, or a moment of a clip
```

`gate ID poses` and `gate ID paint` ask for it. What a thing truly does not need is left out with its reason: `$F gate ID legs skip "a robe to the ground"`. This is where a fold under the armpit, a wing on the back, a hip that breaks or a finger too short is seen, and nowhere earlier. What breaks is nearly always the shares of the bones, not the bones: [modelling.md](modelling.md#3-clay).

**Fingers come from a real clip too**, as all movement does: a fist, and the hand closed round a weapon, are the closed hand of a clip of the bank, and the grip is fitted to that hand ([animation.md](animation.md)). Never angles out of one's head.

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

## Expressions

Same head, same size, same view; only eyes, brows, mouth and the folds they pull. In the model: either separate pieces (`brow_l`, `mouth_shout`) shown one at a time, right for cel and toon; or moved vertices with the same faces
(morph targets) for painted and realistic ones. If nobody will ever see the face larger than 60 pixels, leave them out and say so.
