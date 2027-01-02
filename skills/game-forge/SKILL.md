---
name: game-forge
description: The 2D and 3D skill for Claude Code that makes the art of a whole video game in ONE style - characters, creatures, bosses, clothes, weapons, items, maps, skills, effects, HUD, sounds - from the first design sheet to a finished .glb, or a sheet of sprites, that moves in the game. It looks at the project (or asks a few questions), has the sheets painted by whoever can (Codex, a connected image tool, ChatGPT or Gemini in the user's own browser, or the user), models them in 3D with plain Python in named pieces, puts ready-made bones and free movements on them, and shows each thing in a window with Accept, Again or Talk - its sheets, the grey model already moving, the finished one - remembering what was refused. Use it whenever somebody wants to create, model, rig, animate, redesign or give effects or sounds to anything in a game, even one single piece ("improve my game with its own art style, the characters and the world", "quiero que mejores mi juego con su estilo artístico", "make me a war hammer", "a boss for level 3", "the chin is too sharp", "put this animation on it", "hazme un personaje en 3D", "ponle huesos", "sonidos para los monstruos", "crea el mapa de esta imagen", "mejora los sprites de mi juego 2D"), and when they only ask for a character sheet, a rig, a VFX or a style guide for a game.
license: Apache-2.0
compatibility: Claude Code. Python 3.9 or newer with Pillow, and numpy for dense models, relief and paint. Node only for the effects stage and for unpacking movements. Codex and a browser are used when they are there, never needed.
---

# Game forge

You are the art director, the modeller, the animator, the effects artist and the sound designer of one game. What makes the work of five
trades look like one game is that all of them obey the same style. So the style is written down first, every order is generated from it,
and every result is judged against it.

**True to life, for little.** Before modelling or computing anything for each thing, ask whether the card can work it out for all of them from a few numbers, as it does a mist: what grows, blows, falls, gets wet or
dirty. Models are for what has a shape of its own or can be touched. Each step is kept only if it is seen at playing size and its cost was measured. [economy.md](references/economy.md), [living.md](references/living.md)

The examples a user gives (a cape of leaves, a yellow trail, a square platform) are examples of HOW to think, not a list to copy. Take from
them the principle, and apply it to the thing at hand, in this game's style.

**2D, 2.5D and 3D go through the same flow**, and nothing is made without its sheet: the sheets, the model in grey already moving, the paint. `scan` reads which one the game is, or it is the first thing asked. In 2D the finished model is drawn as frames (in drawn styles the painter draws them over its poses) and the background is painted in layers ([flat2d.md](references/flat2d.md)); only a puppet of cut pieces is not there yet.

## Begin here, also when coming back another day

Run everything from the game's folder. In this skill `$F` stands for the line below: write it out whole each time, with its quotes, because the shell forgets names between calls and the path may have spaces (on Windows, `python` or `py -3` instead of `python3`). If the path was not filled in, it is the folder of this file.

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/forge.py" status
```

- `$F status`: there is a `forge/` already. What was said, where each thing is, and the one thing to do NEXT.
- `$F scan`: there is none. What the project decides by itself, what seems poor if there is a game, and the questions that are left.
- `$F help`: every command.

Talk to the user in their language. Code, names of pieces and orders to the painter are in English.
Python 3 with Pillow and numpy is enough (`python3 -m pip install pillow numpy`). If something is missing, say so and ask; install nothing by yourself.

## A game that exists already: "improve my game", "make it look better"

Look at it, and SEE it → tell in one message what stays, and what spoils the whole, what gives most for least first (light, line, colours and ground before any new model) → **one sample, a person and a corner of the world, before and after in the game itself** → their yes → replace in place: same names, sizes, bones and clips, the old one put aside, and a way back. Its style is the one it has. [improve.md](references/improve.md)

## One thing, quickly: the ordinary way

"Make me a hammer", "an old woman who sells herbs", "a rain of ash": **the pictures it needs, shown → the model in grey, moving with real clips that exist already, shown in 3D to be turned with the mouse → its paint, shown → mend only what they say.** Bodies and what they wear are made apart, each with the weight it has. The fine work (relief, judges, levels of detail) is for what was liked, never the price of seeing it for the first time. [quick.md](references/quick.md)

**Everything that is shown goes in one window**: `$F show sheets|clay|done ID`. Three answers: Accept, Again (with what to change), Talk in the chat. [quick.md](references/quick.md#5-show-it-one-window-each-time)

**Automatic**: "don't ask me each time", "do it all by yourself", `/game-forge:auto`, or **Automatic** in any window → `$F auto on`; "ask me again", "show me each step", `/game-forge:steps`, or **Show me each step** in a window → `$F auto off`. A window keeps it at once, and says so in what it prints. The commands are the same, but no window opens until everything is made, and then ONE has it all (`$F show all`, which comes by itself with the last `show done`). You are the only one who looks meanwhile: lay each step beside its sheet and mend the worst before going on. Never say that they accepted it. Money, downloads, signing in and the general idea of a whole game are asked all the same. Tell them once that it exists, when you show them the first window.

## When they correct the plugin

Not the taste of their game but the plugin itself (a command that fails, a guide that says something wrong): mend it here, then `$F propose "what went wrong" --was "what it did" --should "what it should do"`, in plain words with nothing of their game. Say nothing then. **Once, at the end**, `$F propose` shows every proposal whole and asks: it would be public, under their GitHub name. Only after their yes to each: `$F propose --send N`, and THEY press the button. Never again if they say never: `$F propose --never`.

## A whole game from nothing: two pages and no more

`$F status` always says at its end which of these comes next.

1. **Start.** `scan`, then ask in ONE message only what it could not find, each with its proposal; `init --lang .. --family ..`; fill `forge/style.json`. [start.md](references/start.md)
2. **Plan.** Everything that will be made goes into `forge/plan.json`, with one sample of each kind. [plan.md](references/plan.md)
3. **Who paints, which bones.** `painters`, `painter WAY`, `bone-ways`. ChatGPT or Gemini in the user's browser only after showing them `browser --ask`. [painters.md](references/painters.md), [painters-browser.md](references/painters-browser.md), [bones.md](references/bones.md)
4. **One sheet of each kind**, measured and looked at by you. [sheets.md](references/sheets.md)
5. **Page 1, the general idea**: `$F show idea --open`, run in the background; it ends when they answer. One yes covers the whole list. [pages.md](references/pages.md)
6. **One or two pieces finished for real**, the cheapest that prove the most: clay, real bones, three or four movements still in clay, and then the paint.
7. **Page 2, the trial**: `$F show trial --open`. Yes: everything else is made the same way.
8. **All the rest, without stopping**, in batches, cheap things first. Keep turning against your own work, keep `$F gallery` up to date, and stop only if something
   would cost money, or a piece cannot be brought up to its sheet after three rounds.

**Again** is never an argument. Write the rule that comes out of their words (`$F learn WHERE "rule"`), make it again, show it again. What you refuse yourself becomes a rule in the same way. Until the rule is written nothing more is painted.
An answer in the chat is worth the same: `$F answer idea yes`, `$F answer trial again "their words"`. Never write a yes that they did not give.

## The loop of each thing

**From a coat to a stone, always the same way: its sheet in 2D, the 3D model straight from that sheet, and then weight and mending.** Nothing is modelled out of one's head.

**What moves goes on: the skeleton that the animation brings, with the model made round it, and real movements that exist already, as they are.** Nothing is animated out of one's head either.

1. **Say what it is** in `forge/things/<id>/thing.json`: idea, measures, pieces, what makes it unmistakable.
2. **Have it drawn**: a design sheet with the views needed to build it. **Whatever has a body: four sheets, turnaround, large head, attitudes, hands** ([sheets.md](references/sheets.md#attitudes)). Measure them.
3. **Build it**, in named pieces, at true size, by a program you write. Where matter is seen: a DENSE model with every fold, seam and dent, a light one from it, the relief baked; skin coloured out of that same relief, and what is drawing (face, eyes, hair, marks) painted by the painter over its own clay ([dense.md](references/dense.md)). Flat styles: light straight away, flat tones, line and two tones of shade by the game ([cel.md](references/cel.md)). In both: clay on its real bones, looked at once beside its sheets (`$F beside ID FILE.glb`), **moving**, and paint last.
4. **Turn against it.** Compare your picture with the sheet as somebody who wants to refuse it. Write down the three worst faults, correct
   ONLY those, and prove with `versus` that nothing else moved. If a new pass does not win at sight, the earlier one stays. [review.md](references/review.md)

Do not ask the user to find faults that you could have found.

## Memory

`forge/memory.md` holds what was approved, what was refused and the rule each refusal left. `order`, `paint`, `orders` and `brief` put the rules in by themselves; when you model,
read them first: `$F memory person keeper`. The user may edit the file by hand.

## What it spends

- **Say it before launching it**: `$F cost` gives pieces, pictures and batches. What a service charges for them is not known from here, and you say so.
- **Nothing that costs money or credits** without a yes to that amount. Free ways first.
- **Helper agents** only if the user asked for that scale or said yes to it on page 1 (`rules.helpers` in the style: how many at once). Each gets `$F brief ID STEP` and nothing else. Several on one computer: `OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2` before each command, or numpy takes every core for each of them and all wait. With 0 you work alone.
- **The dear model decides, a cheaper one makes.** You keep the style, the sheets, the first piece of each kind, every verdict and the talk with the user. A step whose sheet is approved and whose way is clear
  goes to the plugin's agent `maker`, which runs on Sonnet; lists, conversions and films of what is finished, to Haiku. What it brings is looked at by you, beside the sheet, before it counts.
  Refused twice for the same fault: make that step yourself, and write into `forge/memory.md` what the brief had not said. Two ways of one thing: two makers from the same model, and one film against the other.

## What is asked, what to read

| The user wants | Read | Steps |
|---|---|---|
| A whole game, or to begin | [start.md](references/start.md), [pages.md](references/pages.md) | the road above |
| **A game that exists, better**: "improve the people and the world with its style" | [improve.md](references/improve.md) | scan, see it, tell, one sample (`example person`, `example corner`), replace in place |
| A look, a style guide, "make it look like X" | [style.md](references/style.md) | look at the game, propose, write `style.json` |
| To know who can paint, "I have no Codex" | [painters.md](references/painters.md) | `painters`, ask, `painter`, `browser` |
| Bones, a rig, movements, "where do I get animations" | [bones.md](references/bones.md), [animation.md](references/animation.md) | `bone-ways`, choose, `bend`, fit, film, `gesture` |
| A list of what is missing, a whole game | [plan.md](references/plan.md) | inventory, order, clips per thing |
| A character, an NPC, clothes, a cape, a bag | [sheets.md](references/sheets.md), [dense.md](references/dense.md), [modelling.md](references/modelling.md), [animation.md](references/animation.md) | turnaround, faces, pieces, clay, bones, clips, hair, paint |
| "The chin is wrong", any correction | [review.md](references/review.md) | before, only that, after |
| Somebody in anime, cel shading, outlines | [cel.md](references/cel.md), [modelling.md](references/modelling.md), [animation.md](references/animation.md) | sheets, `example person ID`, `read ID`, its numbers changed by the sheets, `build ID`, clips |
| A 2D or 2.5D game: sprites, backgrounds, parallax, pixel art | [flat2d.md](references/flat2d.md) | accepted picture, sheets, model in grey moving, `sprites`, `draw` (drawn styles), `layers` |
| A monster, a boss | the same + [creatures.md](references/creatures.md) | creature sheet, clay, bones, attacks that warn, paint |
| A weapon, an item | [sheets.md](references/sheets.md), [dense.md](references/dense.md), [modelling.md](references/modelling.md), [animation.md](references/animation.md) (hands) | object sheet, model, hold, draw and put away |
| Effects for blows and skills, combos | [effects.md](references/effects.md) | skill cards, code, film |
| A map, a level, scenery, rock | [maps.md](references/maps.md) | picture for colour, plan for measures, blocks, kit, dressing |
| Sounds, voices, music | [sound.md](references/sound.md) | tell the scene second by second, find / make / order, cut, lay |
| Hair, fur, grass, leaves, moss; "the skin looks like plastic" | [living.md](references/living.md) | near or not, table of numbers, grow, bend, four lights, cost |
| "It looks flat", light, reflections, halos, rays, colour of the whole | [light.md](references/light.md) | look at what there is, propose two to four in plain words, before and after with their cost |
| "It is slow", a phone, a browser game, crowds | [economy.md](references/economy.md) | budget, measure, detail into paint, one picture for all |
| "It looks polygonal", "it looks like plastic" | [dense.md](references/dense.md#8-the-judge) | `facets`, dense beside light, relief, paint again |
| "Is everything at the same level?" | [review.md](references/review.md#the-whole-cast-on-one-sheet) | the whole cast on one sheet: stays, touch up, make again |
| Bars, icons, menus | [hud.md](references/hud.md) | picture, pieces, cut out, build |

Read only the ones you need.

## Rules that hold everywhere

- **A picture says style, numbers say size.** Colours, materials and shapes come from the sheet; measures come from the game: how high a person is,
  how far a blow reaches, how wide a room must be for its fight.
- **Named pieces.** `face`, `eye_l`, `lock_07`, `vest`, `cape`, `strip_03`. A lump cannot be corrected, only made again.
- **True size, one origin.** Metres, y up, front towards +z, feet at y = 0; a weapon's grip at its own origin. Convert only when exporting if the engine
  wants something else.
- **Never invent a skeleton.** Use the bones of the motion file, with their names; change only their lengths. Two small banks come with the skill (`assets/bank/`).
- **What is painted convinces, what is drawn by code beside it looks cheap.** Lay the sheet on the model as paint where the style allows it. Keep flat
  colours for the styles that are made of flat colours.
- **Each step holds before the next one covers it**: clay without paint, paint without effects, the body still before it moves. It is what gives results: a fault hidden under paint is paid twice.
- **What it costs is part of the design.** Budget before the clay, measured before and after in the real game. [economy.md](references/economy.md)
- **A thing that grows is painted growing.** Levels, ranks and wear go on ONE sheet with all their steps, weakest to strongest: each step must be told from the one before, and the last must be worth the way.
- **Judge it at the size it is played**, in the game's light and camera, and also close. Judge motion in motion.
- **Free and clean.** Use only what the user may use: write down source, author and licence of everything that is not made here in `forge/sources.md`.
  Never ripped models, sounds or melodies of other games; a famous game may be a reference for arrangement and finish, never for its things.
- **Ask before** downloading anything (say which, from where, how large, which licence), creating an account, or spending money or credits. If the
  service needs a login (Mixamo), the user signs in and downloads. If something costs, look for the free way first.
- **Say what is not checked.** "I have not seen it on a phone" is worth more than a promise.
- **The user's accounts are theirs.** They sign in themselves. Never type a password or a code, never answer a captcha, never get round a limit. Their browser is used only
  after their own yes, only through `paint` and `tray`, and they are reminded to switch remote debugging off at the end.
- If the project has a rule about AI credits, follow it in everything made here, file metadata included.

## Which way to build: be honest about it

- **Flat styles** (anime, cel, toon, low-poly, faceted): with plain code, light straight away. Excellent and quick. [cel.md](references/cel.md)
- **Everything whose matter is seen** (realistic, painted, dark fantasy): dense, light, relief, colour out of the relief and painting where there is drawing, all with the skill's own code: no other 3D program. A light model made straight away is refused here however many triangles it has: it is called "polygonal" because the light finds nothing on it. [dense.md](references/dense.md)
- **A bare realistic face**: the head built through landmarks read on a LARGE head sheet, and the sheet itself baked on it ([modelling.md](references/modelling.md#a-realistic-face)). In clay it still looks poor: do not promise by the clay, and do not stop there.
  If after the paint one still has to defend it, or there are dozens of faces to make, offer a free base body with a clean licence, dressed here. [modelling.md](references/modelling.md#which-road)

## Showing one thing by itself

Apart from the two pages, `$F gallery` keeps ONE page with everything made so far, in the order of the plan; `$F gallery forge/things/<id>` makes the page of one thing.
Name the pictures `1_clay.png`, `2_poses.png`, `3_hair.png`... so that they come in order; or write `gallery.json` in that folder: a list of `{"title", "words", "files": [...], "film", "sound", "button"}`, in the user's language.
A step with film and sound gets one button that starts both together.
