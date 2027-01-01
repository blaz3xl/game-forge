# The two pages

They are all that the user has to look at before the whole game's art is made. Show them finished, not as drafts: `$F show PAGE --check` says what is missing, and a page with holes is not shown.

`$F show idea|trial --open` serves the page from this computer only (127.0.0.1, under an address with a key), waits, and ends by printing the answer. **Run it in the background** and go on when it ends; tell the user the address in case the browser did not open. If they answer in the chat, write it with `$F answer`: the page closes by itself.
If the browser is on another device the page cannot be reached, and must not be: show pictures and take the answer in the chat.

## Page 1: the general idea

It is made from `style.json`, `plan.json`, the sheets of the samples, the painter agreed and the cost. You add `forge/pages/idea.json`:

```json
{"words": "one sentence that opens the page; the style's `look` if you leave it out", "doubts": ["what you are least sure of, in plain words"], "money": "only if something costs: what, and how much"}
```

Names and reasons of the things come from `name` and `why` in `plan.json`: write them in the user's language, as one would tell a friend, not as file names. `accent` in the style gives the page its one colour; leave it empty and the liveliest of the palette is taken.

One yes covers everything on the list. What is added later to the plan is made the same way, but tell them; if the style changes after the yes, `status` asks you to show it again.

## Page 2: the trial

One person or creature that moves, two at most, **finished for real**: the same file that will go into the game. Three or four movements: at rest, walk, and the one that is most its own. `forge/pages/trial.json`:

```json
{
  "words": "The keeper, as he will be in the game.",
  "pieces": [{
    "thing": "keeper", "file": "things/keeper/out/keeper.glb", "words": "one or two sentences: what to look at",
    "clips": [{"name": "Idle", "label": "At rest"}, {"name": "Walk", "label": "Walk"}, {"name": "Raise", "label": "Raises the lantern"}],
    "looks": [{"of": "face", "clip": "Idle", "at": 0.6}, {"of": "gesture", "clip": "Raise", "at": 1.4}],
    "with": [{"file": "things/lantern/out/lantern.glb", "hold": "things/lantern/hold.json"}],
    "film": "things/keeper/walk_film.webp"
  }],
  "light": {"cave": {"label": "Cave", "back": "#14161c", "sky": "#6f7fa8", "soil": "#2a2622", "sun": "#ffb060", "power": 1.4, "fill": 0.9, "from": [-2, 3, 3], "floor": "#3a3530"}},
  "doubts": ["the faults that you still see"]
}
```

`looks` are two still pictures under the model, taken by the page itself: **the face from near, and the gesture at its height**. Nobody can judge a beard, an ear or a lifted arm on a whole figure that turns, and what the user could not see they will send back later. People and creatures must have both; `at` is the second of the clip (`gesture` says which is its highest), `yaw` the degrees it is turned, `label` other words, `near` the metres that fit in the height. More may be added.

`light` adds the game's own lights to day, dusk and night, or replaces them by the same name. `film` is shown where the browser has no 3D. `"hang": true` in `hold.json` makes the thing hang straight down from the hand. "As in the game" uses the camera and sizes of the style.

Before showing it: `joints` and `film` of every clip, `gesture` of the one that is most its own, `look` beside the sheet, the three worst faults corrected. The faults that stay go to `doubts`, said plainly: finding them there gives trust, finding them alone takes it away.

**One thing alone never goes by these two pages**: it has one window, `$F show sheets|clay|done ID` ([quick.md](quick.md#5-show-it-one-window-each-time)), which is also how the grey model of anything is shown. Within a whole game the grey one is shown there too, for a yes on page 2 is a yes to making all the rest.

## Yes, and again

- **Yes**: go on to the end without asking more. With words, they are a wish: obey it, and if it is a rule for everything, `learn` it too.
- **Again**: their words are in `forge/memory.md` under "Still to learn". Turn them into a rule a painter would understand ("bigger" → "a light carried in the hand is a third of the forearm at least"), `$F learn WHERE "rule"`, remake only what it touches, show the page again. It shows their words and what you did about them. If the words can be read two ways, ask one question before remaking.
- **Again on page 1 three times**: stop painting whole sheets. Show three small samples of the SAME thing in different styles and let them point.

## Other languages

English and Spanish are in `assets/pages/words.json`. For any other, translate its texts into `forge/words.<language>.json` (the same names; keep what is between braces) and use that language in the style.

## Without a browser, or without the two pages

Everything works from the chat: pictures, one sentence each, and `$F answer`.
