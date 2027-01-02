# Game Forge, a 2D and 3D skill for Claude Code

<p align="center"><a href="docs/examples.md"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/portada.webp" width="720" alt="An anime girl running, an old house turning and a man walking: they go from painted to grey and back"></a></p>

**Describe your game. See every step and say yes. Get its art: design sheets, 3D models or 2D sprites, bones, movements, effects and sounds, all in one style.**

Most of what makes a game look amateur is not one bad model. It is twenty good ones that do not belong together. Game Forge writes the style down first, makes every order from it, judges every piece against it, and remembers what you refused.

[En español](README.es.md) · **[Examples, with pictures and films](docs/examples.md)**

> **The official art plugin of [Bellum Online](https://www.bellumonline.com)**, a dark fantasy MMORPG that is played in the browser. It was made to make that game, and everybody may use it for theirs. Nothing of the game's own art is inside.

**Made with it, free for your game:** [Bellum Models](https://github.com/blaz3xl/bellum-models), the beasts of Bellum Online, painted, with bones and movements (CC BY 4.0).

## What comes out of it

<table>
<tr>
<td width="50%" valign="top"><a href="docs/examples.md#a-whole-game-bellum-online"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-goblins.webp" alt="A goblin in grey that is painted little by little, then runs and strikes"></a><br><b>A whole game</b>: Bellum Online, its beasts, its people and its places</td>
<td width="50%" valign="top"><a href="docs/examples.md#an-anime-character"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/chica-pintada.webp" alt="An anime girl standing, walking, running and striking"></a><br><b>Anime in 3D</b>, in the style of the nineties</td>
</tr>
<tr>
<td width="50%" valign="top"><a href="docs/examples.md#the-same-game-in-2d"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/2d-juego.webp" alt="Hana runs and jumps in a game seen from the side"></a><br><b>Anime in 2D</b>: frames drawn over a movement already made</td>
<td width="50%" valign="top"><a href="docs/examples.md#an-old-house"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/casa-pintada.webp" alt="An old wooden house with moss on its roof, turning"></a><br><b>An old house</b>, shingle by shingle</td>
</tr>
<tr>
<td width="50%" valign="top"><a href="docs/examples.md#a-game-you-already-have-made-better"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/mejora-antes.webp" alt="An empty island with cones for trees and boxes for houses"></a><br><b>A game that existed already</b>, before…</td>
<td width="50%" valign="top"><a href="docs/examples.md#a-game-you-already-have-made-better"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/mejora-despues.webp" alt="The same island with paths, flowers and tiled houses"></a><br>…and after, asked for in one sentence</td>
</tr>
</table>

**[All the examples, step by step, beside what comes out without the plugin](docs/examples.md)**: sheets, models in grey, films, what each thing weighs and what went wrong.

## Install

In Claude Code:

```
/plugin marketplace add blaz3xl/game-forge
/plugin install game-forge@game-forge
```

Then, in the folder of your game (or in an empty one):

```
/game-forge:start a blacksmith who lost an arm
```

**A game that exists already**: `/game-forge:improve`, or say *"improve my game with its own style, the people and the world"*. It looks at it, tells you what stays and what it would change first, and shows one person and one corner of your world, before and after, before touching anything else. Your file names, bones, movements and collisions stay, and there is a way back.

**Is your game in 2D?** The same words serve. Its heroes come as sheets of frames, drawn over real movements, and its backgrounds in planes that move at their own speed; in pixel art only if your game is pixel art. Phaser and PixiJS atlases are written for you (loading them there has not been tried yet); on a plain canvas it has.

One thing, quickly: `/game-forge:make a war hammer with a raven on it`. Its pictures, its model, its movement, and you turn it in 3D and say what you do not like.

Or just ask: *"make me a boss for level 3"*, *"put bones on this"*, *"the chin is too sharp"*. It needs Python 3.9 or newer with [Pillow](https://pypi.org/project/pillow/) and [numpy](https://numpy.org): `python3 -m pip install pillow numpy`. Nothing else: no other 3D program.

Only the skill, without the plugin: copy `skills/game-forge` into `.claude/skills/` of your project.

## How it goes

1. **It looks before it asks.** Engine, scale, camera, colours, models and notes are read from your project. You get one message with the few questions that are left, each with an answer already proposed.
2. **First you see its sheets**: the drawings, from every side. Nothing is modelled before your yes.
3. **Then the model in grey, already moving** on real bones, to be turned in 3D with the mouse. What is wrong is found here, while it costs little to mend.
4. **Then the same, painted**, in your game's light and at the size it will be played.

Each of the three comes in one window with three buttons: **Accept**, **Again** (you write what you would change) and **Talk in the chat**.

### Automatic: do not ask me each time

| Write | What it does |
|---|---|
| `/game-forge:auto` | **Automatic on.** Nothing is asked at each step. Everything is made without stopping and shown to you once, at the end, in one window. |
| `/game-forge:steps` | **Each step.** Each thing is shown to you: sheets, grey and finished, and you say yes or no. This is how it comes. |

Every window has the same two at the bottom, **Show me each step** and **Automatic**: press one and it is kept at once, and remembered another day. Even in automatic it stops if something costs money, has to be downloaded or needs you to sign in. A whole game from nothing also shows you its general idea once, at the beginning.

**A whole game from nothing** begins with two pages more: the general idea (palette, one sheet of each kind, the list of everything that will be made, the bones, the weight and the work) and a trial with one or two pieces finished for real. With your yes to both it goes on alone, in batches, criticising its own work. It stops only if something would cost money or a piece does not reach its sheet.

*Again* is never lost: your words become a rule in `forge/memory.md`, and that rule goes inside every later order. Come back another day and it goes on from there: `/game-forge:resume`.

## In the style you say

Say it in your own words, when you begin or whenever you like:

```
/game-forge:start a one-armed blacksmith, realistic, dark and worn
/game-forge:start the same blacksmith in anime: fine line, flat colours, two tones of shadow
```

It knows realistic, dark fantasy, hand-painted, anime, toon, low-poly and pixel art, and it can take the style out of pictures of yours or out of the game you already have. If you have no idea yet, ask it to show you the same thing in three styles and choose with your eyes. From then on everything obeys it: sheets, models, light, effects and sounds.

## Who paints the sheets

Whoever you have, in this order:

| | |
|---|---|
| **Codex CLI** | signed in with your ChatGPT plan |
| **An image tool connected to Claude Code** | Higgsfield or any other; if it spends credits, it asks first |
| **ChatGPT or Gemini in your own Chrome or Brave** | only if you say yes. It opens a temporary chat in a tab of its own, sends the order, keeps the picture and closes the tab. ChatGPT does not paint in temporary chats: with it, only if you also say yes to one normal chat, always the same, deleted when it is full. Codex and the browser can relieve one another when a quota runs out. Or together: it writes, *you* press send and save |
| **You** | a page with every order and a button to copy it; drop the pictures in a folder |

It never types a password, never touches a captcha, never buys anything, never gets round a limit.

**Before you let it use your browser**, two things that it will also tell you, once for each game:

- The [terms of OpenAI](https://openai.com/policies/row-terms-of-use/) and [of Google](https://policies.google.com/terms) speak against automatic use. The account that could be limited or closed is yours.
- It works through your browser's remote debugging, which you switch on yourself (`chrome://inspect/#remote-debugging`, and the same in Brave and Edge). While it is on, a program that you allow to connect can reach that whole browser. This one keeps to the tabs it opens, at those two addresses, and [the code that says so](skills/game-forge/scripts/forge/browser.py) is short. Switch it off when you finish.

Tried for real on 1 January 2027, in Brave on Windows from WSL: Gemini painted a sheet of four views from a small drawing, from the order to the file, without a hand on it. ChatGPT opened the temporary chat and took the order, and answered that it does not paint there; its normal chats have not been tried. Chrome, Edge, macOS and Windows without WSL have not been tried: tell me how it went.

## Where the bones come from

Never invented. Two small CC0 banks come inside, so that the trial needs no download. For the rest there is [a dated table of every real way](skills/game-forge/references/bones.md): free banks, automatic riggers, models that run on your own graphics card, paid services, movement out of a sentence or a video; with what each gives, its licence, its price, and whether its clips may travel in a game that you sell.

## What it is good at, and what it is not

It builds in two ways, and chooses by your style:

| Your style | How it is built |
|---|---|
| **Flat**: cel, toon, low-poly, anime | straight away. In anime: large painted eyes on the face, hair in pointed locks, a dark line, and two tones of shade worked out by your game. Excellent and quick |
| **Where matter is seen**: realistic, painted, dark fantasy | first a **dense model** with every fold, seam and dent; from it a **light one** with the same outline; the relief of the first is laid on the second; and the colour comes out of that relief: worn on the edges, dark and warm in the hollows. Where there is drawing (face, hair, patterns) the painter paints over the model's own clay |

In both, whatever has a body is made from four sheets (turnaround, head, attitudes, hands), and you see it in grey, already moving, before it is painted; and a thing is made of named pieces, so *"the jaw a little wider"* is one number and nothing else moves. And nobody judges by eye alone: sizes are measured against a real body, outlines against the size at which they are played, and every movement against what goes through what.

Harder: bare realistic faces. It builds them from a large sheet of the head, painted onto the model, and judges them at playing size. If that does not hold, it says so and offers to start from a free base body.

Not offered: cloth that falls by simulation. Folds are shaped from the sheet.

It makes `.glb` files, with sizes for three.js, Babylon.js, PlayCanvas, Godot, Unity, Unreal and Bevy. The effects are written for three.js; for other engines it explains how to carry them over.

Tried on Linux. Windows and macOS should work, and have not been tried yet: [tell me](https://github.com/blaz3xl/game-forge/issues) if something does not.

## What is inside

```
skills/game-forge/   the skill: SKILL.md, references, scripts, two banks of bones, pinned three.js
commands/            /game-forge:start, :improve, :make, :resume and :auto
evals/               cases to measure the skill with "claude plugin eval"
tests/               python3 -m unittest discover tests   (GAME_FORGE_CHROME=/path/to/a/headless/chromium for the browser protocol)
```

## When you correct the plugin, and your privacy

If what you correct is the plugin itself (something in it is wrong), it mends it for you and, once, at the end, offers to send it to its maker as a proposal. You read it whole first: words only, with no name of your game, no pictures, paths, code or e-mail. It would be a **public** issue under your own GitHub name; with your yes your browser opens with it written, and **you** press the button. Say never and it is remembered. Nothing is ever sent by itself, and the plugin collects no data.

## Licence

[Apache 2.0](LICENSE): use it for any game, also one that is sold. If you pass it on, changed or not, the [notice](NOTICE) goes with it. Versions up to 1.1.1 were MIT. What was made by others keeps its own, written in [vendor](skills/game-forge/vendor/README.md): three.js (MIT), Archivo (SIL OFL), the bones of Mesh2Motion (CC0). What you make with it is yours.
