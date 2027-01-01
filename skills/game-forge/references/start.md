# The start: look, ask little, propose everything

`$F scan` reads the project and prints what is already decided and where it saw it: engine and version, axes, whether it is 2D, 2.5D or 3D, camera, colours, the words the notes use for the look, models with their faces, bones, clips and height, and the questions that are left. It only reads; it keeps out of secrets and of what was installed.

What a script cannot see, you look at: open two or three of its pictures and the models (`$F look FILE.glb`), read the notes it names, above all what was **refused**.

## Asking

- **One message, all the questions, each with its proposal**, so that "yes to all" is a complete answer. Leave out whatever the project answers.
- The six that can be open: 2D, 2.5D or 3D, if it was not read or two places say different things, with the kind of game and its camera; how realistic or how cartoon; colours and mood; references, and what they hate; engine and device; how heavy a model may be.
- **Python**: 3.9 or newer, with Pillow for pictures and numpy for dense models, relief and paint. If one is missing say it in the same message: `python3 -m pip install pillow numpy`. Nothing else is needed.
- If they answer "whatever you think", decide, say it in one line and go on. Do not ask twice.
- The language of the two pages is the one they write in: `--lang`.

**2D** is flat drawings; **2.5D**, drawings or models always seen from one fixed side; **3D**, a world one goes round. What was read is applied and not asked, and it is `kind` in `style.json`. A flat engine says 2D and never says a look: pixels only if the game says pixels. In 2D the road is the same, and only its last step differs: the finished model is drawn as frames and the background painted in layers ([flat2d.md](flat2d.md)); never go on as if it were 3D.

## An empty folder

Say in two lines what will happen (a few questions, one page to approve, one trial, then the rest), ask the six questions, and propose the smallest set that can be PLAYED: one hero, one enemy, one weapon or tool, one place. The defaults hold together: three.js in the browser, seen from above at an angle, toon, 12,000 faces a person.

## Writing it down

`$F init --lang es --family toon --game "Name"` writes `forge/style.json` from what was found and, for the rest, from the family: `toon cel lowpoly painted "dark fantasy" realistic pixel`. Its list `assumed` says what nobody has confirmed: go through it with the user's answers, correct, and empty it. [style.md](style.md) says how each field is written.

`camera_pitch` (degrees), `person_pixels` (height of a person on the screen) and `person` (metres) are used by the trial page to show the piece exactly as large as it will be played.

## Coming back another day

`$F status` ends with `NEXT [...]`: that is where it goes on. Read `forge/memory.md`. Do not ask again what `style.json` already says.
