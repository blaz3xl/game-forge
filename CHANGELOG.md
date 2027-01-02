# Changelog

## 1.4.2 - 2027-01-02

- **The examples stand on the first page**, in pictures that move, in both languages.
- **Coming into the world without a stop** (`economy.md`): what makes a browser game halt for a moment while it loads, measured in a real one, and what took it from 18 long frames to 1.

## 1.4.1 - 2027-01-02

**Automatic or each step, said plainly in every window.** Where there was one box to tick there are now two choices side by side, **Show me each step** and **Automatic**, each with what it does and with what you would write in the chat for the same: `/game-forge:steps` and `/game-forge:auto`. What you press is kept at once, also if you close the window without an answer; and closing it after choosing Automatic means: go on alone. `/game-forge:auto off` still works.

**The same game, given to somebody who had only the plugin**, showed what was missing in anime:

- **`read ID`**: the numbers that a person's recipe asks for, taken off her sheets: top, chin, soles, middle line, eyes, mouth, skin and hair. What no program knows is read by eye on the same pictures, ruled in dots of the sheet. Until they are those of the sheet, building gives no advice about her face.
- **Elbows and knees keep their flesh in whoever is grown round the bones** (`garb`, both example people). The bones in the middle of the joints were there and nothing hung from them: an elbow bent to run lost 60 % and now loses 25.
- **The skirt is pushed by the shins and heels too**, and not only by the thighs: in a run nothing goes through it, and in a deep crouch a third of what did.
- **Smooth hair that ends in one line** (`cel.smooth`, `SMOOTH` in the example).
- **A face that is read from afar**: `SEEN`, how tall she is on the screen, and eyes and brows grow by it.
- **Three houses, no two alike**: one row, one house, with its roof, colours, chimney and dormer. Each weighs a fifth less, and the lining of their roofs no longer flickers.
- **Crowns and roofs open round whoever is played**, line included, in `put.js`, with no more draws.
- **Grass that comes to the ankle**, in greens taken from the ground, in a meadow of any shape.
- After a yes to the grey of an anime person the next step says flat colours and line, and not paint.
- Who paints by hand no longer reads the part about the browser: it is a guide of its own.
- The tests, and helpers who work side by side, take two cores each, and not all that there are.

In the guides, where each thing is needed: a family of creatures out of one body with numbers, and what flies, is worn or lies dead ([creatures.md](skills/game-forge/references/creatures.md)); many people out of one head and a few garments, and a wardrobe carried from one body to another ([modelling.md](skills/game-forge/references/modelling.md#many-people-out-of-few-pieces)); places dressed with composed scenes and looked at from the height of the eyes ([maps.md](skills/game-forge/references/maps.md#6-dress-it)); loose hairs, why hair shines white and why brown turns red in the sun; words that mislead a painter; teeth on the shade of crowns and roofs; what is carried with both hands, the feet of who stands still, and when a clip may be called recorded ([animation.md](skills/game-forge/references/animation.md)).

## 1.4.0 - 2027-01-02

**What went wrong while a whole game was made with it**, mended in the code, so that nobody has to know of it:

- **One tone for the whole body.** Each painted view comes back with a tone of its own, and a trunk painted in one and arms painted in another looked like two people. What is broader than a hand, measured along the skin, is now an understanding between all the views; the detail comes from one.
- **A painter that gives back another proportion**: the picture is cut to that of its order, where the outline lies, and never stretched nor refused.
- **The whole sheet is filled outwards** with the nearest colour. Models for afar cut the corners of their pieces and read what lies between them: dark slits in the chest.
- **Thinning keeps the middle line** of a body whose left and right share one place of the picture, as it kept the other seams: nose and brow came out of one flat colour. `facets FAR.glb --near NEAR.glb` says whether a model thinned elsewhere still wears its own paint, and how large the worst face is, in real square centimetres.
- **The dead lie on their body.** The lowest point touched the ground and the man floated, propped on an elbow or on the axe in his belt: `joints` now looks at the trunk.
- **Numbers that are none** (NaN) passed every check, for no comparison with them is true. They are looked for first, in whatever is read, unfolded, thinned or written, and told by the name of the piece.
- **An old picture is not judged as the new one.** A build that stops half way leaves the model of before with its name: no command takes it any more. When the grey pictures change, what was painted over the old ones is set aside. A film is cleared before the next is taken into the same folder.
- **`tray --first ID...`**: what is most needed is painted before the rest, also while the tray is open.

## 1.3.0 - 2027-01-02

**Automatic mode.** `/game-forge:auto`, or the box **Automatic** in any of its windows: nothing is asked at each step, and everything is shown once, at the end, in one window. `/game-forge:auto off`, or clearing the box, and it asks again at each of the three showings. What passes without you is written as its own judgement, never as your yes. It still stops for money, downloads, signing in, and once for the general idea of a whole game.

## 1.2.0 - 2027-01-02

**Games in 2D too, also those that exist already.** `/game-forge:improve` in the folder of a 2D game: what its code expects of each picture is written down first, and the hero and one screen are shown before and after, in the game itself, before anything else is touched ([improve.md](skills/game-forge/references/improve.md#if-the-game-is-in-2d)).

New:
- **Sculpted relief**, the ordinary way for realistic, painted and dark styles: `views` draws the smooth grey model, the painter gives it back as a master sculptor's clay, `carve` measures the height out of it and lays it on the model. Few triangles, and the light finds every vein, nail and crack. numpy alone, about half a minute a picture; `carve --surface` for matter that is repeated ([dense.md](skills/game-forge/references/dense.md)).
- **The fine detail of a sculpt reaches the model**, hair above all: what is fine comes from the one view that looks at the place most straight, where mixing several views put it out. `carve` says at the end how much is left of each view's detail, and warns when much was lost. Files carry the ways of their picture (`TANGENT`), so that no engine flattens the relief where the picture is stretched.
- **Left and right on one place of the picture**, as most animals have them, are recognised: one half is carved, the other wears the same, and the net keeps its unfolding. Pieces that no picture shows no longer have the rest unfolded anew.
- **Skins are cut only where you say.** What folded when it was laid flat was cut in two until it lay: a head came out in 38 pieces where six were asked for, a hand in twelve instead of two. Now it is eased from a disc, where nothing can fold.
- What a beast needs that a person does not ([creatures.md](skills/game-forge/references/creatures.md#a-beast-on-four-legs)).
- **Painters that relieve one another.** Codex, then Gemini or ChatGPT in your browser, each only with your yes: when one has no quota, what is left goes to the next at once, and each one's own limit is waited for.
- **One Allow for a whole night**: `tray` joins the browser once and paints what is left for it, for up to 14 hours. A picture that arrives in halves is fetched again, and an order that failed goes once more after the rest.
- **ChatGPT, one chat of its own**: with your yes to a normal chat it uses always the same one, and deletes that one and no other when it is full. Deleting has not been tried on the real page yet.
- The guide says how to order what has to come back pixel over pixel.
- Light: fires that light what is round them, people who keep their colour at night, crowns that open before the hero, and noise whose squares meet, also in the effects that come with it ([light.md](skills/game-forge/references/light.md#rules)).
- Neighbours who do not have the hero's face nor clothes of today ([sheets.md](skills/game-forge/references/sheets.md#what-comes-back)), and a wardrobe that exists put on a new body ([modelling.md](skills/game-forge/references/modelling.md#5-cloth-and-what-hangs)).
- Houses: what makes one look old and not new, and how one becomes a street ([maps.md](skills/game-forge/references/maps.md)).
- **Frames and planes for 2D and 2.5D** ([flat2d.md](skills/game-forge/references/flat2d.md)): the same road and the same three showings; only the last step is another. `sprites` takes the frames from the model in movement, `draw` has them drawn over it in the drawn styles, `layers` makes a background of several planes from an accepted picture.

## 1.1.3 - 2027-01-02

**Your game exists already? "Improve my game with its own style, the people and the world."** The skill looks at it, says in one message what stays and what spoils the whole, cheapest first (light, line, colours and ground before any new model), makes one sample, a person and a corner of the world, before and after in the game itself, and only after your yes replaces in place, with a way back. `/game-forge:improve`, or just say it. [improve.md](skills/game-forge/references/improve.md)

**Everything with Python and nothing else.** From the sheet to the finished `.glb` no other 3D program is used or asked for: Python 3.9, [Pillow](https://pypi.org/project/pillow/), and [numpy](https://numpy.org) for dense models, relief and paint.

**Why some of it still looked polygonal and misshapen, and what was done about it** ([dense.md](skills/game-forge/references/dense.md)): first a dense model with its folds, thickness, seams and cracks; then a light one with the same outline; the relief of the first laid on the second; and the colour comes out of that relief.

New:
- **A complete anime person to begin from, in code that works**: `example person ID` (young, smiling, short tousled hair, dress, scarf, satchel) or `example person-90s ID`, then `build ID`. Everything that changes stands at its top, and each line says on which sheet it is read, in dots of the sheet.
- **Hair with volume** (`cel.tousled`, one round mass with its locks lying on it; `cel.hair(wide=)`), an open smile with teeth, blush, and `cel.against`: the face beside the one of its sheet, and which number to move.
- A skirt with real folds, flat tails for scarves and ribbons with chains of their own (`garb` `leaves`).
- **A corner of the open air**: `example corner ID` gives a house with its tiles, tree, bush, stones, flowers, fence and letter box; and `assets/three/put.js` puts people and scenery into a three.js game, all of a kind in one draw with its turn, size and tint, with paths and clouds.
- **A lighter dark line**, half of what it was, and the same person for afar: `build ID --faces 9000`. One table of what is sensible in a browser ([economy.md](skills/game-forge/references/economy.md#how-much-in-a-browser)); the budget of a person counts its line.
- **`/game-forge:make`, one thing quickly**, in three showings: its pictures; the model in grey, already moving with real clips, to be turned in 3D; and the same, painted. The fine work comes after you like it, not before.
- **Anime as a road of its own** ([cel.md](skills/game-forge/references/cel.md)): large eyes that lie on the face, hair in thick pointed locks, a dark line, and two tones of shade that the game works out by itself. `look --cel` draws it so, and the window too.
- **Anime by its decade, and clothes that are clothes.** `cel.head('nineties')` beside the modern one: sharp chin, tall eyes under a strong lash, angular spikes with a zigzag light. And `garb.py`: trunk with its arms, or hips with their legs, in one skin round the bones of the bank, cut into jacket, trousers, gloves and boots that end in a real edge and do not fold at armpit and groin; black wedges for the folds, which move with the cloth.
- **Four sheets for whatever has a body**: turnaround, large head, attitudes and hands. `beside` puts the clay under each of them, in the same views and attitudes, for one look before it moves.
- `instead OLD NEW`: can the new model take the place of the old one in the game? Height, feet, names of bones and clips, how long each clip lasts, weight. `scan` says what a game's code asks for by name, and what seems poor in it.
- **Skin**: one field of heights over the body gives both its light and its colour (`dense.muscles`, `Finish.skin`): warm in the hollows, blood at knees and knuckles.
- **Painted over its own clay**: `clay` draws the finished model without light, the painter paints over each picture, and it is laid back on the net. For face, eyes, hair, marks, patterns, and cloth full of detail. What was painted once can be carried to another body with the same bones.
- A net made light keeps its outline, its seams, the borders of its picture and the shares of its bones. Relief is read from a dense piece or from heights told with words like `fold`, `ridge` and `swell`, with a mask for where there must be none. Nets are unfolded by themselves, along seams that you name.
- `finish`: leather, oilcloth, cloth, wool, iron, brass, wood, bone and stone, painted from the shape: worn on the edges, dark in the hollows, dust from above, dirt from the ground. `tones` reads the colours of each from the sheet, and with `--light` says the ones to paint so that they look like that in the light of your game, which darkens them.
- `wear`: each garment takes its movement from the flesh under it, not from the nearest bone.
- **`maker`, an agent of the plugin that runs on Sonnet**: the main model decides and judges, the cheaper one makes each step whose sheet is approved.
- `joints` without a clip: do the bones of the model stand where those of its bank do? Shoulders a hand too wide are told before anything moves. It also sees a wrist that no real clip has.
- **Nobody animates**: real movements are put on the model as they are.
- **The clay moves before it is painted**: bones and movements come before the colour, and a weapon is held before it is painted.
- `facets` measures whether something looks polygonal at the size it is played, and whether the light finds anything on its skin.
- **Bodies against the measures of a real one**: length of arms, hands, legs and feet, and how much flesh the joints lose when they bend. Things worn are measured against the centimetres written before.
- `stone`: rock made of blocks that broke, and without the faces that nobody sees.
- Places have a step in clay, as people have.
- **A person that is in the game already stays that person**: the first sheet is painted from what the game shows today (`"today"` in thing.json, or found by its name).
- A skirt that the knees push and do not come through (`garb` `skirt`, `swing`), and a calm way of waiting (`rig.calm`), in the recipe itself.
- Saving says it in one line when a person is heavier than the game's budget, and how much of that is its dark line.
- **The eyes of a reviewer, written down** ([review.md](skills/game-forge/references/review.md)): what makes an animal or a house look wrong, what to mend before the painter sees it, what to look at once it stands in the game beside the old one, and how a correction is written.
- Guides: the wait before the game; effects in two rounds; the movements that are seen most chosen from two or three recordings side by side.

- `scan` reads whether a game is **2D, 2.5D or 3D**, and asks it first if nothing says it. In 2D it says what can be made today; frames of movement are not there yet.

Mended:
- `instead OLD NEW --game .` stopped with an error.
- `orders` stopped when a hero had no list of expressions, and the `"sheets"` written in `thing.json` were not read. After the first sheet was accepted, `status` skipped the others that a body needs.
- The order of a place asked to keep somebody's face and hair; that of one sheet told a painter by hand how to use Codex.
- Sheets with two rows of figures, or with two that touch, were counted wrong. `cel.against` took the nose for the mouth; it also tells its answer in dots of the sheet.
- The guide of costs tells what goes wrong in the levels for afar, and the one of review how hands are judged on the weapons of the game.
- By hand, `orders` gives first what the others are painted from, and then all the rest together; `order` names the picture that goes with it. A thing whose three showings were accepted is finished for `status`.
- The example house has its roof with two slopes too (`GABLE`), and the sun no longer comes through its tiles.
- After a thing was finished, `status` asked again for sheets that were accepted already.
- `calm` left the hands inside a wide skirt or a bag: it looks at what is worn.
- A skirt opened like an umbrella when somebody landed from a jump, and a belt sank into the cloth of a runner (`garb` `tied`).
- `thin` mixed up which bone moves each corner of a piece that had its shares already.
- `join --fixed` says it when hardly any skin was hidden, and why that is right.
- A flat engine (Phaser, PixiJS...) was taken for pixel art. Now the look is asked, unless the game says pixels.
- Colours written as `0x9fd8ff` and a height written in the code are read, and win over those of the family; what was only proposed says so.
- `fit` takes `shin` or `calf`, whichever the bank says.
- Drawn hair weighed most of a person: a third of it gives the same outline.
- An engine copied into the folder (`lib/three.module.js`) was read as the game's own code.
- Hands: round fingertips, a ball to the thumb, knuckles, and a wrist that fits the arm. The free mannequins bring them about a fifth too long: they are brought to a real length.
- `through` also tells skin that comes out of close clothes (a note: it holds nothing up), and finds a hand that is wholly inside a thigh, which it could miss when the arm came in from above.
- A piece could be given the bones of another one that was gone, by chance.
- `measure` works on things without bones.
- Files with bones weigh about a third less, with the same in them.
- `shade` reaches as far as the size of the thing asks; on a house it was not seen. `lathe(caps=False)` leaves the ends open.
- The example of the lighthouse is gone; another will take its place.

## 1.1.2 - 2027-01-01

What a second round with the same character showed.

**Licence: from this version on, Apache 2.0** with a [notice](NOTICE), instead of MIT. It can still be used for any game, also one that is sold.

New:
- **Nothing goes through the body**: `through` follows every clip against the real triangles. It names hand, foot, leg or weapon that goes into something, where, when and how deep, and how much flesh shoulders, elbows, seat and knees lose where they bend. A picture of the worst moments. What was not looked at is said, not passed. Use it on the clay already, with the game's own movements.
- `gate` passes the bones and the clips of a body only after that was asked, and page 2 waits for it. What is meant is said with its reason (`--meant`).
- **Four lights**: `lights` shows a thing at noon, against the sun, in the shade and by a fire.
- [living.md](skills/game-forge/references/living.md): hair, fur, grass, leaves, moss and skin worked out by the graphics card from a few numbers, when that pays, what it costs, and what to keep to.
- [light.md](skills/game-forge/references/light.md): sun, shadows, materials, halo, rays, reflections, colour of the whole. The skill proposes two to four in plain words, with before, after and their cost; nobody has to know their names.
- The premise on the first page: true to life, for little.

Mended:
- `bake.behind` filled the whole memory with a piece measured in pixels (`hand_sheet`). Cloth taken from beside comes whole and no longer like a mosaic, and the margin is wide enough.
- `sway(closed=...)` asks once for each leg, and no longer centimetre by centimetre.
- `bend`: the weight on one leg (`weight`), and a resting thumb beside the forefinger.
- `reach` keeps what the hand holds as it was held.
- `joints` compares a bent clip with the bank's own clip bent the same way.
- `versus` accuses only the pieces whose own patch of a shared picture changed.
- The guide: keys before a coat, and hair with fewer faces instead of fewer locks.

## 1.1.1 - 2027-01-01

What the first whole character made with the plugin showed.

Mended:
- `film` works on a bank without a body, such as the one that comes with the plugin: it draws the bones as sticks. An unknown clip is named, with the list of those there are.
- `look` and `versus` show pictures in .webp, which came out white. `look` draws glass and what shines.
- `versus` sees what was only repainted, given another matter or another clip, where it used to say that nothing had changed.
- `sway(closed=...)`: the strips of a closed coat or skirt move together, and no knee comes out between them. What hangs is already hanging when a clip begins (`settle`), and straight down with `stiff=0`.
- `joints` names the bones that differ, fingers apart; `--meant` for those that were bent on purpose.
- `gate` takes the verdict of an extra sheet.

New:
- `forge.hair`: beards, moustaches and long hair as hundreds of pointed locks in three layers that follow the fall, short at their edge and long below. The `locks` sheet asks for straight dense locks, and is no longer needed for common hair.
- `body.ears`: whole ears in one skin, with their lobe.
- `bend`: fits the stance of a clip to the character with a few numbers. `gesture`: whether a gesture is at the height that its purpose asks, and read by its silhouette. `rig.reach` takes the hand there.
- Glass (`part.clear`) and flames with their own colour (`part.glow_tone`). A piece that glows without a tone now shines in its own colour instead of white.
- `bake.behind`: keeps off the cloth what lay over it on the sheet.
- Page 2 shows the face from near and the gesture at its height; for people and creatures it is not complete without them (`"looks"` in trial.json).

## 1.1.0 - 2027-01-01

- ChatGPT and Gemini can paint by themselves in the browser you have open (Chrome, Brave, Edge), through its own remote debugging: `painter browser --mode debug`. It asks once for each game, with what the terms say and what remote debugging opens. The ways of before, together and by hand, are still there.
- `browser`: whether each browser is ready and, if not, the steps, in English and Spanish. `browser --ask`: the question itself.
- `paint --all`: the next batch, one after another. With a browser, over one connection, so that it is allowed once.
- It keeps to tabs it opened, at the two addresses, in a temporary chat. It stops at a login, a human check, a limit or anything that costs.
- The answer is found by our own order on the page, not by the names of the page's parts, which change.
- ChatGPT does not paint in temporary chats: it says so and stops. Normal chats only with a yes of their own (`--normal-chats`).
- `paint` keeps the sheet that was there, and its order, as `take` did.
- The turnaround asks for three large figures instead of four small ones. The head sheet asks for a bare neck and no painted shadow.
- New sheet `locks`, and any other view by a name of its own (`"extra"` in thing.json).
- Page 1 shows the head sheet too, and in a realistic game it waits for it. For one or two pieces it no longer speaks of a whole game.
- A rule can hold for one sheet of one thing: `learn keeper.head "..."`.

## 1.0.0 - 2027-01-01

First public version.

- A start that reads the project and asks only what it does not answer.
- Four ways to have the sheets painted: Codex, a connected image tool, ChatGPT or Gemini in the user's own browser (asked first), or by copying each order.
- A dated table of every real way to get bones and movements, and a rule that chooses among them. Two small CC0 banks inside, so that the trial needs no download.
- Two pages to say yes or again to: the general idea, and a trial in 3D. Served from this computer only. English and Spanish.
- A memory of what was approved, what was refused and the rule each refusal left, which goes inside every order.
- The amount of work, told before it is begun.
- Salt Lantern, a made-up game that shows both pages without an account.
