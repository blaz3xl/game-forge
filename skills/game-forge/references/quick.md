# One thing, quickly

The ordinary way for a person, a creature, a garment, a weapon, a thing, an effect or a place: **three showings, and nothing else is asked: its pictures; the model in grey, already moving; the same, painted.** What is wrong is said by the user with the model before them, and only that is mended. No round of improvements before a showing.

## 1. Its pictures

Only those that this thing needs, in the game's style, in one order if the painter can. **First showing.** Show them with `$F show sheets ID` (below).

| What | Pictures |
|---|---|
| A person, an NPC | **turnaround first; then, painted from it and in one batch: large head, attitudes of the arms, legs, hands**, and the grip if it holds something ([sheets.md](sheets.md#attitudes)); expressions if it speaks. Somebody of the crowd: the turnaround |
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

**An anime person: copy one that works**, `$F example person ID`, and change its numbers by your sheets (`$F read ID` takes them off): [cel.md](cel.md). After the yes to the grey nobody paints over it: its flat tones and its line are numbers of the same file.

**One look at the end of the clay**: `$F beside ID FILE.glb` puts it under each of its sheets, in the same views and attitudes. Mend what is worst, and on.

## 3. Fixed, or to be dressed

| | **Fixed**: one look for ever (a hero, an NPC, a boss, a figure to be shown) | **To be dressed**: the player changes armour, a creator of characters, many people out of a few bodies |
|---|---|---|
| Sheets | of the person DRESSED: turnaround, head, attitudes, hands, and the detail of the clothes | of the body in its linen, and of each garment |
| Model | still in **named parts** (a part can be mended, a lump cannot), dressed from the start | the body whole; each garment a thing of its own, fitted to it; hair and faces that can be changed |
| For the game | `$F join FILE.glb --fixed`: skin that the clothes hide is taken out, and pieces of one material become one draw (one for each material: it makes no single picture for all); the triangles saved go to face, hands and folds | `$F join` each file by itself; nothing hidden is taken out, and `--keep` what is shown or hidden |

**When nothing in the game changes clothes, Fixed is the default.** Read it from the game first (inventory, equipment, outfit, skins, a creator of characters, in code or notes). If it cannot be read: for one thing asked quickly, take Fixed without asking and say it in one sentence («its clothes do not come off; tell me if they should»); for a whole game, one line inside the first question of the one message, with that proposal. Write it: `"look": "fixed"` or `"dressed"` in thing.json (or `"person_look"` in style.json for everybody). It is a note for whoever goes on: no command reads it, `--fixed` is what does it.

In both: **what has a movement of its own stays with its bones** (hair, cape, skirt, straps), and **what is held in the hand is always a thing apart**, with its grip. From fixed to dressed later, the parts keep their names in `build.py`, so only what was taken out is made again: say so when they ask.

| | How it follows |
|---|---|
| close cloth, leather | the flesh under it (`wear.follow`): it bends where the body bends |
| iron, horn, wood | one bone, whole: it never bends |
| a cape, a strap, a skirt, a tail | its own chain, light or slow according to what it weighs |
| a heavy weapon | does not bend anybody by formula: **the clip is chosen for it**, one of a heavy weapon, as the one of a dagger for a dagger |

## 4. Its movements

Real ones that exist already, chosen by their effort, put on as they are: standing, walking, and the one that is most its own. A fighter also a blow, being hit and falling. Nobody animates.

- **Nothing to download**: the bank inside the skill, `assets/bank/starter-human.glb` (`$F bones` on it lists its fourteen clips: `Idle Idle_Lantern Walk Jog Run Jump_Start Jump_Air Jump_Land Greet Attack_1H Attack_2H_Slam Attack_Spear Hit Death`), is enough for the first showing. A jump is three pieces: it pushes, it is in the air, it lands. `starter-manylegs.glb` for beasts of eight legs.
- **More**: Mesh2Motion, 250 clips for people and a hundred for beasts, free, CC0, no account: https://github.com/Mesh2Motion/mesh2motion-app. Say what, from where and how large, and download it only after their yes. Others: [bones.md](bones.md).
- **None that fits, or they say no**: the nearest one of the starter bank, and say which movement is missing. Never one made up.

## 5. Show it: one window each time

Each of the three showings is one command, run in the background; it ends when they answer.

**A 2D game** has the same three showings, and its last step is another: frames, drawn over the model in the drawn styles ([flat2d.md](flat2d.md)).

| Showing | Command | What is in the window |
|---|---|---|
| its pictures | `$F show sheets ID` | its sheets |
| the model in grey, moving | `$F show clay ID` (or with the file: `... ID FILE.glb`) | the `.glb` without colour, turned with the mouse, with its clips |
| finished | `$F show done ID` | the same file with its paint |

Three answers: **Accept**, **Again** (and what they would change), **Talk in the chat**. Accept and Again are written down by themselves. Talk, or a closed window, writes nothing and is not a yes: go on in the chat. **A yes to the grey is not a yes to the paint.** Nothing of the two pages of a whole game is asked for, and nothing holds the window back: what `through` finds is only a note under it.

**In automatic** (`$F auto on`) the same commands open nothing: what you show is written as passed by YOU, and the last `show done` opens one window with everything (`$F show all`). Several to choose from: you choose.

Several things to show at once: `$F show sheets ID a.png="Short hair" b.png="Long hair" --choose`. A place has several files: `$F show done ID house.glb=House tree.glb=Tree`. `--say "..."`, in their language: what to look at, **what you yourself find weakest**, and what happens with a yes. What is half done is shown as half done.

**No browser or desktop** (a server, a session from far away): the command says `NO WINDOW`. Show them the files and ask the same three with your question card; then `$F answer clay ID yes`, or `... again "their words"`. Talk: write nothing.

- **Before the second showing, and before the painter gets your grey**: lay it over its sheet and mend what is built wrong; it comes back as you sent it. [review.md](review.md#mend-before-the-painter-not-after)
- **Before the third**: look at it in the game, beside the old one, at noon and at night. [review.md](review.md#once-it-stands-in-the-game)
- **Second showing: say that the colour comes next.** Folds, hands and shoulders are seen here, and mended for little. Arms and feet go where those of the bank's own figure go.
- What you see wrong and can mend at once, mend. The rest is **said**, not hidden nor polished for an hour.

## 6. Mend what they say, and only that

"The chin is too sharp", "move the hands": change that, show it again. Then the next thing. When they like it, and it goes into the game, comes the fine work: in flat styles line, eyes and hair; in the others relief ([dense.md](dense.md)); for both `through`, `facets`, levels of detail, its cost. **The fine work is for what was liked**, never the price of seeing it for the first time.

If a new pass does not win at sight the earlier one stays, whatever the numbers say.

Two rounds without getting nearer: say so, and change the way, not the numbers.
