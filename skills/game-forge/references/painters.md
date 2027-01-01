# Who paints the sheets

`$F painters` says which of these is ready on this computer. Take the first that is, and write it down with `$F painter WAY`. Read on 1 January 2027: prices and terms change, look again before quoting them.

| | Way | Ready when | Costs | How |
|---|---|---|---|---|
| 1 | `codex` | the Codex CLI is signed in with a ChatGPT plan | comes out of the plan's limits, 3 to 5 times faster than text; the free plan has no pictures. Signed in with an API key it charges each one: ask first. [pricing](https://developers.openai.com/codex/pricing) | `$F paint ID SHEET` |
| 2 | `tool` | an image tool is connected to Claude Code (Higgsfield or any MCP or command): look in your own list of tools | nearly always credits: ask, with the amount | `$F order ID SHEET`, give the text and the reference to the tool, then `$F take` |
| 3 | `browser` | the user has Chrome, Brave or Edge with Claude in Chrome, and **says yes** | their own plan of ChatGPT or Gemini | below |
| 4 | `hand` | always | nothing | `$F orders` opens a page with every order and a button to copy it; the pictures go to `forge/inbox`, then `$F take` |

Do not ask about a way that is not needed: if the first is ready, use it and say so in one line.

## Codex

`paint` runs it shut in an empty folder, read-only, without the user's configuration. It gets game content only. When it says that there is no quota left, go on with what does not need pictures, and say when it comes back if it says so. It paints and can write code; it does not make 3D models.

## ChatGPT or Gemini, in the user's own browser

**Ask before opening anything**, in their language, with these three things in it:

1. What it would be: their Chrome, Brave or Edge, their own account, a new chat, only the orders for this game.
2. **What the terms say, and the address**, because it is their account and their decision:
   - OpenAI lists under what one cannot do: «Automatically or programmatically extract data or Output», and to «circumvent any rate limits or restrictions or bypass any protective measures». https://openai.com/policies/row-terms-of-use/ (Europe: https://openai.com/policies/eu-terms-of-use/)
   - Google does not allow «using automated means to access content from any of our services in violation of the machine-readable instructions on our web pages (for example, robots.txt files…)», and https://gemini.google.com/robots.txt says `Disallow: /app/`. https://policies.google.com/terms
3. The choice:
   - **together** (propose this one): you write the order in the box and attach the reference; **they** press send and save the picture into `forge/inbox`.
   - **alone**: you also send and save. Read plainly, both terms are against it. Only if they say so in their own words after reading the above.
   - **no**: go to `hand`. It is the same work with a copy button, and it is a good answer.

Write it down with their words: `$F painter browser --service chatgpt --mode together --words "yes, together"`. Without their words the command refuses.

**How.** Claude Code needs the Claude in Chrome extension and `claude --chrome` or `/chrome`; it works in Chrome, Edge, Brave and others, and **not from WSL**: there, open Claude Code on Windows itself, or use `hand`. https://code.claude.com/docs/en/chrome

Rules, all of them always:

- The user signs in. Never type, read or ask for a password, a code or a payment detail. If a login page, a captcha or "are you human" appears, stop and leave it to them.
- Nothing that costs: no upgrade, no credits, no trial, no "continue with Plus".
- A limit is a limit. Do not wait in a loop, do not change accounts, do not open another service to get round it: say it and go on with other work.
- Only the order and the sheets of this game go out. No names of people, no code, no other files.
- A temporary chat where there is one (ChatGPT: "Temporary"). Do not touch their other chats, their settings or their memory.
- One order at a time. Look at each picture before asking for the next.

## Taking a picture

Name it `<thing>.<sheet>.png` and put it in `forge/inbox`; `$F take` puts all of them in their place and measures them. Or one by one: `$F take FILE ID SHEET`. The sheet that was there is kept beside it as `.before-1.png`.

Whatever painted it, the sheet is judged the same way: [sheets.md](sheets.md#what-comes-back).
