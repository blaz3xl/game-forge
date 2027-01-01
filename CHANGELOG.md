# Changelog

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
