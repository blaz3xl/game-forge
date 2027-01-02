# Who paints the sheets

`$F painters` says which of these is ready on this computer. Take the first that is, and write it down with `$F painter WAY`. Read on 1 January 2027: prices and terms change, look again before quoting them.

| | Way | Ready when | Costs | How |
|---|---|---|---|---|
| 1 | `codex` | the Codex CLI is signed in with a ChatGPT plan | comes out of the plan's limits, 3 to 5 times faster than text; the free plan has no pictures. Signed in with an API key it charges each one: ask first. [pricing](https://developers.openai.com/codex/pricing) | `$F paint ID SHEET` |
| 2 | `tool` | an image tool is connected to Claude Code (Higgsfield or any MCP or command): look in your own list of tools | nearly always credits: ask, with the amount | `$F order ID SHEET`, give the text and the reference to the tool, then `$F take` |
| 3 | `browser` | the user has Chrome, Brave or Edge, and **says yes** | their own plan of ChatGPT or Gemini; the terms of both speak against it | `$F browser`, `$F paint ID SHEET`: all of it, and the question to ask first, in [painters-browser.md](painters-browser.md) |
| 4 | `hand` | always | nothing | `$F orders` opens a page with every order and a button to copy it; the pictures go to `forge/inbox`, then `$F take` |

Do not ask about a way that is not needed: if the first is ready, use it and say so in one line.

## Codex

`paint` runs it shut in an empty folder, read-only, without the user's configuration. It gets game content only. When it says that there is no quota left, the next painter agreed goes on ([below](#several-that-relieve-one-another)); with none, go on with what does not need pictures and say when it comes back. It paints and can write code; it does not make 3D models.

## Several that relieve one another

Only Codex and the browser in the mode `debug`, in the order agreed, each by their own yes. Ask for both at once: `$F browser --ask --service gemini --after codex` begins «Codex paints; when it has no quota left, may Gemini go on in your browser?» (`--then codex`: the other way round).

```
$F painter codex --words "their words"
$F painter browser --service gemini --mode debug --words "their words" --then
```

When one says it has no quota, the hour is written down and the **same** pictures that are left go to the next at once; when its hour comes it takes its turn back. With none, one line with the hours: say it and go on with what needs no picture. It is no way round a limit: each painter's own is waited for. ChatGPT and Codex are one account and one plan: ChatGPT relieves only with its own yes to [one normal chat](painters-browser.md#chatgpt-one-chat-always-the-same).

## An order that comes back pixel over pixel

For what is painted over our own picture of a thing (clay, a grey render, a relief), say, in this order:

1. **what it is**;
2. **what stays**: the same canvas, every shape in its place, the same outline and crop;
3. **what has thickness**, in millimetres: «the planks stand 15 mm proud, the joints 5 mm deep»;
4. **what is left out**, ending with «nothing is added that is not in the first picture»;
5. **light**;
6. **what it is for**.

When a part is cut from its body for a view (a head, a leg), cut it straight or let it run out of the frame. What is mended in our own picture before it is ordered: [review.md](review.md#mend-before-the-painter-not-after).

A picture of 1248 x 832 takes half a minute with Gemini, one to one and a half with Codex.

## Taking a picture

Name it `<thing>.<sheet>.png` and put it in `forge/inbox`; `$F take` puts all of them in their place and measures them. Or one by one: `$F take FILE ID SHEET`. The sheet that was there is kept beside it as `.before-1.png`.

Painters may leave data about where a picture comes from inside the file (Codex does: a C2PA record that names OpenAI). `paint` with Codex keeps the file as it came; `take` and the browser save the picture anew, and the record is not in the new file. Nothing is taken out on purpose and no credit is added: if they publish the sheets or the textures, tell them, and it is theirs to decide.

Whatever painted it, the sheet is judged the same way: [sheets.md](sheets.md#what-comes-back).
