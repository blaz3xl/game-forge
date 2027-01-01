# Who paints the sheets

`$F painters` says which of these is ready on this computer. Take the first that is, and write it down with `$F painter WAY`. Read on 1 January 2027: prices and terms change, look again before quoting them.

| | Way | Ready when | Costs | How |
|---|---|---|---|---|
| 1 | `codex` | the Codex CLI is signed in with a ChatGPT plan | comes out of the plan's limits, 3 to 5 times faster than text; the free plan has no pictures. Signed in with an API key it charges each one: ask first. [pricing](https://developers.openai.com/codex/pricing) | `$F paint ID SHEET` |
| 2 | `tool` | an image tool is connected to Claude Code (Higgsfield or any MCP or command): look in your own list of tools | nearly always credits: ask, with the amount | `$F order ID SHEET`, give the text and the reference to the tool, then `$F take` |
| 3 | `browser` | the user has Chrome, Brave or Edge, and **says yes** | their own plan of ChatGPT or Gemini; the terms of both speak against it | `$F browser`, `$F paint ID SHEET`: below |
| 4 | `hand` | always | nothing | `$F orders` opens a page with every order and a button to copy it; the pictures go to `forge/inbox`, then `$F take` |

Do not ask about a way that is not needed: if the first is ready, use it and say so in one line.

## Codex

`paint` runs it shut in an empty folder, read-only, without the user's configuration. It gets game content only. When it says that there is no quota left, go on with what does not need pictures, and say when it comes back if it says so. It paints and can write code; it does not make 3D models.

## ChatGPT or Gemini, in the user's own browser

**Ask before anything**, once for each game. `$F browser --ask --service chatgpt|gemini` prints the question ready to be shown, in the language of the style: show it whole. It says what you would do, what the terms say and where, that the account is theirs, and what remote debugging opens. Nothing of it is to be softened or left out:

- OpenAI lists under what one cannot do: «Automatically or programmatically extract data or Output», and to «circumvent any rate limits or restrictions or bypass any protective measures». https://openai.com/policies/row-terms-of-use/ (Europe: https://openai.com/policies/eu-terms-of-use/)
- Google does not allow «using automated means to access content from any of our services in violation of the machine-readable instructions on our web pages (for example, robots.txt files…)», and https://gemini.google.com/robots.txt says `Disallow: /app/`. https://policies.google.com/terms
- So the service may limit or close the account, and it is the user's. Use one they can do without, or choose another way, if that matters to them.

Three answers, and all three are good ones:

| They say | Write down | Then |
|---|---|---|
| Yes, by yourself | `$F painter browser --service chatgpt --mode debug --words "their words"` | `$F browser`, then `$F paint` |
| Together | `$F painter browser --service chatgpt --mode together --words "their words"` | you write the order and attach the reference, **they** press send and save the picture into `forge/inbox`, then `$F take` |
| No | `$F painter hand` | `$F orders`: the same work with a copy button |

Propose `debug` first when a browser is there. Their words are what they said, never what you suppose. Without them the command refuses; a `painter.json` that came from another computer or folder does not count as a yes either.

### By itself: `--mode debug`

1. `$F browser` says of each Chrome, Brave and Edge whether it is ready and, if not, the steps, in the user's language. They tick the box themselves, in `chrome://inspect/#remote-debugging` (`brave://`, `edge://`).
2. `$F paint ID SHEET` for one, `$F paint --all` for the next six (`--many N`; or name the things). Run it in the background and tell them that the browser is about to ask: **they** press Allow, once for each command, because one connection serves the whole batch. So order in batches, not one by one.
3. Look at each picture before going on, as with any painter. What is refused is ordered again by its name.
4. When the sheets are done, **remind them to switch remote debugging off**, in the same place. While it is on, whoever they allow to connect reaches the whole of that browser.

For each order it opens a temporary chat in a tab of its own, attaches the reference, writes, sends, waits for the picture at its full size, keeps the original file and closes the tab. The code refuses everything else: other tabs, other addresses (looked at again before every action), cookies, other chats. If it cannot see that the chat is temporary, nothing is sent.

What it prints, and what you do:

| It says | You |
|---|---|
| `the user has to sign in` / `answer the human check` / `close the window` | tell them at once; it waits ten minutes. Never do it for them |
| `no more pictures for now` | a limit is a limit. Say when it ends if it says so, and go on with what needs no picture. It refuses that service for an hour and the other for a day: do not delete `browser-pause.json`, change account or open the other service to get round it |
| `step not found: ...` | the page changed. That picture goes by `$F orders ID`, together or by hand. Two in a row end the batch: do not run it again and again. `forge/browser-notes.jsonl` keeps the name of the step and nothing else |
| `nobody pressed Allow`, `no browser with remote debugging` | `$F browser`, and show them its steps |

Never drive these two services in any other way (your own script, another browser tool, a changed `browser.py`) to do what it refuses. It does not hide that it is a program, and neither do you.

Tried against imitations of both pages in a headless Chromium on Linux, and through the bridge from WSL. Chrome and Edge, macOS, and Claude Code on Windows itself use the folders those browsers document, but have not been tried: if `$F browser` does not see a browser that is there, say so and use another way.

### Together: `--mode together`

Claude Code needs the Claude in Chrome extension and `claude --chrome` or `/chrome`; it works in Chrome, Edge, Brave and others, and **not from WSL**: there, open Claude Code on Windows itself, or use `hand`. https://code.claude.com/docs/en/chrome In this mode you never press send nor save the picture. If they would rather have you do it, that is the other mode, with its question.

### In both, always

- The user signs in. Never type, read or ask for a password, a code or a payment detail. A login page, a captcha or "are you human" is theirs.
- Nothing that costs: no upgrade, no credits, no trial, no "continue with Plus".
- Only the order and the sheets of this game go out. No names of people, no code, no other files.
- Do not touch their other chats, their settings or their memory. One order at a time.

## Taking a picture

Name it `<thing>.<sheet>.png` and put it in `forge/inbox`; `$F take` puts all of them in their place and measures them. Or one by one: `$F take FILE ID SHEET`. The sheet that was there is kept beside it as `.before-1.png`.

Whatever painted it, the sheet is judged the same way: [sheets.md](sheets.md#what-comes-back).
