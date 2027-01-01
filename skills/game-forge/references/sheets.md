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
| `turnaround` | first, always, for people | outline, proportions, colours, paint |
| `head` | when the head is seen close | large, bare neck, mouth closed and quiet, no painted shadow: forehead, nose, jaw in profile |
| `faces` | if it has expressions | only eyes, brows and mouth change: they become shapes of one face |
| `pieces` | for every hero | each garment without the body |
| `object` | weapons, items, props | front, side, back |
| `creature` | animals, monsters, bosses | profile, front, back, from above |
| `crowd` | six NPCs of a place | what they share, what tells them apart |
| `place`, `kit` | scenery | colour and mood; then its building pieces |
| `hud`, `hudkit`, `icons` | interface | the whole, then its pieces on green |
| `effect` | skills | the stages of an effect, as a reference for the code |

`turnaround` and `place`, `hud` are approved first; the others are painted FROM them (the picture is attached), never from words alone, or they will be somebody else's clothes.

## Arms

Apart from the body, or armpits, waist and hands cannot be modelled. If the bank rests in a T, 45 degrees still is better: shoulders modelled in a T look like coat hangers when the arms come down, and arms are down most of the time.
`rig.stance(arms=45)` puts the bones in the pose of the sheet.

## What comes back

`$F sheet FILE --want 4` counts the figures, compares their heights and looks at the ground. Then look yourself:

- Do the views agree? Count buckles, look at which side things hang. Trust the front when they contradict each other.
- Is the profile a real profile? A nose that points a little towards the viewer makes a crooked face.
- Is there a cast shadow, a gradient, a letter? Order it again; do not paint over it.
- Is light painted in from one side? It will fight the game's. Ask for flat, even light, or take it out before laying the sheet on.
- Does it belong to this game? Put it beside an approved sheet.

Order again with ONE thing changed and the old picture attached ("the same character; only the coat reaches the calves"). Changing the whole text gives a different person.
After two bad tries, the order is at fault: shorten it, remove contradictions, say the most important thing first.

## Expressions

Same head, same size, same view; only eyes, brows, mouth and the folds they pull. In the model: either separate pieces (`brow_l`, `mouth_shout`) shown one at a time, right for cel and toon; or moved vertices with the same faces
(morph targets) for painted and realistic ones. If nobody will ever see the face larger than 60 pixels, leave them out and say so.
