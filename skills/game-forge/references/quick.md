# One thing, quickly

The ordinary way for a person, a creature, a garment, a weapon, a thing, an effect or a place: **three showings, and nothing else is asked: its pictures; the model in grey, already moving; the same, painted.** What is wrong is said by the user with the model before them, and only that is mended. No round of improvements before a showing.

## 1. Its pictures

Only those that this thing needs, in the game's style, in one order if the painter can. **First showing.** The user says yes (`$F answer idea yes`) or what to change.

| What | Pictures |
|---|---|
| A person, an NPC | **four sheets, in one batch: turnaround, large head, attitudes (arms; legs), hands**, and the grip if it holds something ([sheets.md](sheets.md#attitudes)); expressions if it speaks. Somebody of the crowd: the turnaround |
| A creature, a boss | front, side and back; its attitudes; its paws, claws or wings large, and how many there are |
| Clothes, armour | the piece alone on a grey body, front, side and back; what it is made of, from near |
| A weapon, a thing | front, side and above; beside a person, for its size; its mark from near |
| An effect | its four moments: it charges, strikes, bursts, and what it leaves |
| A place | one picture for colour and matter, and a plan with measures: a picture alone never fits the game |

**Who paints?** `$F painters`. Without Codex nothing stops: with their yes, ChatGPT or Gemini in their own browser; or by hand, `$F orders` opens a page with each order and a button to copy it, they drop the pictures in `forge/inbox`, and `$F take` puts them in place. If they have no pictures yet and only want to see something, build from your own words and say that it is a first idea. [painters.md](painters.md)

**No `forge/` yet?** `$F init --lang LANG --family FAMILY --game "NAME"` (cel for anime, toon, lowpoly, painted, "dark fantasy", realistic), one row for the thing in `forge/plan.json` with `"sample": true`, and its `forge/things/ID/thing.json`.

## 2. The model

With code, in named parts, straight from those pictures. What moves is made **round the skeleton that its animation brings** ([animation.md](animation.md)); what is held has its grip at its own origin.

**How it gets its surface depends on the family of the style:**

| | Flat: cel (anime), toon, low-poly | Matter that is seen: realistic, painted, dark fantasy |
|---|---|---|
| Shape | big clear shapes, light straight away ([modelling.md](modelling.md)); small nose, large eyes, hair in thick pointed locks | light straight away for the first showing too; the dense one when it is liked ([dense.md](dense.md)) |
| Colour | flat tones from the sheet, one for each piece | skin **out of its own relief** (one field of heights gives light and colour: `dense.muscles`, `Finish.skin`); where there is drawing, **painted over its own clay**: `$F clay`, `$F paint`, `over.lay` ([dense.md](dense.md#6-paint)) |
| Shade | two tones **that the game works out** with its light, and a dark outline; nothing baked | soft light of the game on the relief |
| The painter paints on the model | only eyes, marks of the face, patterns and emblems | face, eyes, hair, marks, patterns; cloth and leather full of detail |
| Never | pores, grain, photographs of skin, baked relief | hollows with an edge (they are read as drawn lines); skin greyed or darkened afterwards to match the sheet; hair nearly black |

An anime person step by step, eyes, outline and the two tones included: [cel.md](cel.md).

**One look at the end of the clay**: `$F beside ID FILE.glb` puts it under each of its sheets, in the same views and attitudes. Mend what is worst, and on.

## 3. What is worn is made apart

A body is a body, in its linen. Clothes, armour, packs and weapons are things of their own with their own pictures, made as everything else is, and then put on it. Each has the weight that it has:

| | How it follows |
|---|---|
| close cloth, leather | the flesh under it (`wear.follow`): it bends where the body bends |
| iron, horn, wood | one bone, whole: it never bends |
| a cape, a strap, a skirt, a tail | its own chain, light or slow according to what it weighs |
| a heavy weapon | does not bend anybody by formula: **the clip is chosen for it**, one of a heavy weapon, as the one of a dagger for a dagger |

## 4. Its movements

Real ones that exist already, chosen by their effort, put on as they are: standing, walking, and the one that is most its own. A fighter also a blow, being hit and falling. Nobody animates.

- **Nothing to download**: the bank inside the skill, `assets/bank/starter-human.glb` (`$F bones` on it lists its clips), is enough for the first showing. `starter-manylegs.glb` for beasts of eight legs.
- **More**: Mesh2Motion, 250 clips for people and a hundred for beasts, free, CC0, no account: https://github.com/Mesh2Motion/mesh2motion-app. Say what, from where and how large, and download it only after their yes. Others: [bones.md](bones.md).
- **None that fits, or they say no**: the nearest one of the starter bank, and say which movement is missing. Never one made up.

## 5. Show it: in grey and moving, then painted

**A 2D game** has the same three showings, and its last step is another: frames, drawn over the model in the drawn styles ([flat2d.md](flat2d.md)).

In 3D, so that they turn it with the mouse and press its movements: `$F through FILE.glb` once, and `$F show trial --open`, with this one thing in `trial.json` ([pages.md](pages.md)).

- **Second showing: the model in grey, moving.** Say that the colour comes next. Folds, hands and shoulders are seen here, and mended for little. Arms and feet go where those of the bank's own figure go.
- **Third showing: painted**, the same page with the finished file.

What you see wrong and can mend at once, mend. The rest is **said**, not hidden nor polished for an hour.

## 6. Mend what they say, and only that

"The chin is too sharp", "move the hands": change that, show it again. Then the next thing. When they like it, and it goes into the game, comes the fine work: in flat styles line, eyes and hair; in the others relief ([dense.md](dense.md)); for both `through`, `facets`, levels of detail, its cost. **The fine work is for what was liked**, never the price of seeing it for the first time.

If a new pass does not win at sight the earlier one stays, whatever the numbers say.

Two rounds without getting nearer: say so, and change the way, not the numbers.
