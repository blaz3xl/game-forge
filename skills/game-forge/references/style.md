# The style: find it, ask for it, write it

Everything made by this skill is an answer to `forge/style.json`. A vague style gives five beautiful things that do not belong together.

## 1. Look before asking

Go through the project and note what is already decided, with where you saw it:

- **Engine and measures:** three.js, Unity, Godot, Unreal, Phaser...; units, up axis, which way a model faces, height of a person, size of the world.
- **How it is seen:** camera kind, tilt, distance; how many pixels high a person is in normal play. That number decides how much detail exists: at 60 pixels only
  the outline and three colours are seen, at 400 the buckles are.
- **What there is:** models (open three with `forge.py look`), skeletons and clip names (`forge.py bones`), textures, shaders, colours in css or constants, fonts, icons,
  sounds, music.
- **What was said:** design documents, chat, notes about what was approved and, above all, **what was refused**. Refusals go to `never`.
- **References the user names:** look at the real thing. Copy its arrangement, its contrast, its finish; never its characters, names, logos or melodies.

`$F scan` does the first round of this ([start.md](start.md)); the eyes are yours.

## 2. Ask only what the game does not answer

Few questions, in one message, each with your proposal, so that "yes" is a complete answer. Worth asking when it is truly open:

- The family (below), with a picture of each if they hesitate. Have two or three small samples of the SAME thing painted in different styles: people choose with their eyes.
- How hard: blood, horror, nudity limits, age of the audience.
- Proportions: heads per body, size of hands and weapons.
- What they hate.

If they answer "whatever you think", decide, say it in one line and go on.

## 3. Families, and what each one changes

| | Sheets | Modelling | Paint | Effects | Sound |
|---|---|---|---|---|---|
| **cel / anime** | flat colours, two tones of shadow, clean dark line | big clear shapes, hair in thick pointed locks, small nose, few faces | `tone` per face + `shade(bands=2)` + `outline` | solid shapes, few frames, hard edges, white core | bright, short, exaggerated |
| **toon** | round forms, saturated | exaggerated proportions, everything bevelled and soft | `tone` + soft `shade` | puffs, stars, bounces | elastic, wooden, comic |
| **painted** (hand-painted fantasy) | brush seen, light painted in | chunky, large bevels, exaggerated plates | the sheet laid on with `Wall` + `shade` | painted-looking, torn edges, thick smoke | rich, weighty |
| **dark fantasy** | worn matter, cold light, one warm accent, dirt | heavy silhouettes, asymmetry, layers, rags and iron | the sheet laid on; dark joints, worn edges; nothing plastic | burnt ground, embers, matter thrown, light only at the core | low, dry, organic; silence before the blow |
| **low-poly** | flat facets | few faces on purpose, `crease = 0` look (split faces) | one tone per face | polygons as particles | clean, small |
| **realistic** | photographic matter | the head by landmarks with its sheet baked on it; a free base body if that does not hold, or for many faces ([which road](modelling.md#which-road)) | real textures | physically plausible | recorded, not made |
| **pixel / 2D** | sprites with a fixed palette and cell | none: the sheet is cut into frames | palette | animated sprites on the same grid | chip or short |

Mixed styles exist (cel faces on painted armour): write the mix down in `look`, one sentence a painter would understand.

## 4. Write style.json

- `look`: school, finish and mood in one sentence. It opens every order. "Dark fantasy painted by hand: worn iron, wet leather and raw wool, cold overcast light, one ember-orange accent; heavy, believable, never cute".
- `line`, `light`, `proportions`, `materials`: one phrase each. The more exact, the more alike the sheets come out.
- `palette`: 6 to 10 named colours with their use: `{"iron": "#5d6166", "blood": "#6b1c1a", "ember": "#e0662a"}`. Reserve one bright colour for what the player must see (danger, own blows).
- `never`: what was refused, what is off style: "no gold trim", "no neat rings", "no plastic shine", "no pixel art".
- `kind` (2D, 2.5D, 3D), `camera`, `person`, `budget`, `axes`, `engine`: what the code needs. In 2D `budget` is `figure` (dots high) and `sheet` (side of the picture of its frames).
- `rules.warning`: the shortest warning an enemy's blow gives. `rules.free_only`: true unless the user says otherwise.
- `rules.helpers`: how many helper agents at once; 0 unless the user asked for them.
- `accent`, `camera_pitch`, `person_pixels`, `person`: what the two pages need. `assumed`: what nobody has confirmed yet; it must end empty.
- `sound`: how the world, blows, magic and music sound, one phrase each.

## 5. Prove it

Before producing in series, make ONE small thing from end to end (a dagger, a crate, a rat) and put it in the game beside what exists. If it does not look like the same game, correct
`style.json`, not the dagger. After this, the style only changes with the user's word, and then everything already made is looked at again.
