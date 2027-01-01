# Game Forge, a 3D skill for Claude Code

**Describe your game. Say yes twice. Get its art: design sheets, 3D models, bones, movements, effects and sounds, all in one style.**

![The first page: palette, one sheet of each kind, and two buttons](docs/page-1.png)

Most of what makes a game look amateur is not one bad model. It is twenty good ones that do not belong together. Game Forge writes the style down first, makes every order from it, judges every piece against it, and remembers what you refused.

[En español](README.es.md)

## Install

In Claude Code:

```
/plugin marketplace add blaz3xl/game-forge
/plugin install game-forge@game-forge
```

Then, in the folder of your game (or in an empty one):

```
/game-forge:start a lighthouse keeper whose light has gone out
```

or just ask: *"make me a boss for level 3"*, *"put bones on this"*, *"the chin is too sharp"*. It needs Python 3.9 or newer with [Pillow](https://pypi.org/project/pillow/). Nothing else has to be installed.

Only the skill, without the plugin: copy `skills/game-forge` into `.claude/skills/` of your project.

## How it goes

1. **It looks before it asks.** Engine, scale, camera, colours, models and notes are read from your project. You get one message with the few questions that are left, each with an answer already proposed.
2. **Page one: the general idea.** Palette, one sheet of each kind, the list of everything that will be made, the bones, the weight of the files and the amount of work. You press *Yes* or *Again*, and say what.
3. **Page two: the trial.** One or two pieces finished for real, turning in 3D on their real bones, in your game's light and at the size they will be played.
4. **Then it goes on alone**, in batches, criticising its own work, with one gallery kept up to date. It stops only if something would cost money or a piece does not reach its sheet.

![The second page: the finished piece, moving](docs/page-2.png)

*Again* is never lost: your words become a rule in `forge/memory.md`, and that rule goes inside every later order. Come back another day and it goes on from there: `/game-forge:resume`.

## Who paints the sheets

Whoever you have, in this order:

| | |
|---|---|
| **Codex CLI** | signed in with your ChatGPT plan |
| **An image tool connected to Claude Code** | Higgsfield or any other; if it spends credits, it asks first |
| **ChatGPT or Gemini in your own Chrome or Brave** | only if you say yes. The terms of both speak against automation, so it shows you what they say, writes the order in the box, and *you* press send and save the picture |
| **You** | a page with every order and a button to copy it; drop the pictures in a folder |

It never types a password, never touches a captcha, never buys anything, never gets round a limit.

## Where the bones come from

Never invented. Two small CC0 banks come inside, so that the trial needs no download. For the rest there is [a dated table of every real way](skills/game-forge/references/bones.md): free banks, automatic riggers, Blender, models that run on your own graphics card, paid services, movement out of a sentence or a video; with what each gives, its licence, its price, and whether its clips may travel in a game that you sell.

## See it without an account

```
git clone https://github.com/blaz3xl/game-forge
cd game-forge
python3 examples/salt-lantern/make.py
```

It builds *Salt Lantern*, a small made-up game, and prints the command that opens its page. Nothing was painted for it: its sheets are drawn from its own models, by the same few scripts, so that the example works for anybody.

## What it is good at, and what it is not

Good: toon, cel, low-poly and chunky painted styles; armour, weapons, props, buildings, creatures of shell or stone, hooded and helmeted people. Models are made with plain Python in named pieces, so *"the jaw a little wider"* is one number and nothing else moves.

Harder: bare realistic faces. It says so, and offers a free base body instead of promising.

It makes `.glb` files, with sizes for three.js, Babylon.js, PlayCanvas, Godot, Unity, Unreal and Bevy. The effects are written for three.js; for other engines it explains how to carry them over.

Tried on Linux. Windows and macOS should work, and have not been tried yet: [tell me](https://github.com/blaz3xl/game-forge/issues) if something does not.

## What is inside

```
skills/game-forge/   the skill: SKILL.md, references, scripts, two banks of bones, pinned three.js
commands/            /game-forge:start and /game-forge:resume
examples/            Salt Lantern
evals/               cases to measure the skill with "claude plugin eval"
tests/               python3 -m unittest discover tests
```

## Licence

[MIT](LICENSE). What was made by others keeps its own, written in [vendor](skills/game-forge/vendor/README.md): three.js (MIT), Archivo (SIL OFL), the bones of Mesh2Motion (CC0). What you make with it is yours.
