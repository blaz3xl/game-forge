# 2D and 2.5D

Same flow as 3D, and the same **three showings**: (1) the sheets, and one picture of how the game will look, for a yes; (2) the model in grey, ALREADY MOVING (`sprites --clay`); (3) the same, drawn and finished. Only the last step differs. Nothing seen is made out of code alone, without a sheet.

**In every drawn style (anime, cartoon, painted) the frames are DRAWN** (`sprites`, then `draw`), because photographed off the model a drawing loses what made it one: hair like a helmet, a face in shade, stiff cloth. Photographed only (`sprites` alone) for a pixel art or 3D-looking game, or with no painter at hand.

| Way | For | How |
|---|---|---|
| **Frames drawn over the model** | whoever moves, in a drawn style | `sprites FILE.glb`, `draw DIR` |
| **Frames out of the model** | pixel art, 3D-looking games, changes of clothes by the hundred | `sprites FILE.glb` |
| **Puppet of cut pieces** | very large figures, bosses that only sway | **not in the skill yet**: say so, and use frames |
| **Painted straight** | backgrounds, things, icons, effects | `layers DIR`, [sheets.md](sheets.md) |

## Frames

```bash
$F sprites hana.glb --clips Idle@8,Jog,Jump_Start@12/0-0.75,Jump_Air@6,Jump_Land@12/0.1-0.9 --views side --ppm 152 --line 2.8 --out art/2d/hana
```

- `--views side` (right and left), `4`, `8` or names. `--pitch 30` for a view from above at a slant. Seen from the side the figure is turned a little to who plays (`--turn`), so that the face is seen.
- `--ppm`: dots for a metre, **the same number for all that shares a screen**; `--cell PX` gives instead the height of the cell. Read the size off the accepted picture.
- `--line`: the dark line, in dots of the screen. As thick as the scenery's.
- Symmetrical figures are drawn once and turned round for the left; with a bag or a sword on one side both are drawn (`--mirror`, `--real` to say it).
- A jump is three pieces: the game plays the start, **holds the one in the air for as long as it is in the air**, then the landing. `/0.1-0.9` takes those seconds of a clip.
- Move the figure at the `groundSpeed` of the json and its feet do not slide. Draw it with the spot `feet` on the ground.
- Pixel art, only for a pixel art game: `--pixel 48,24` (height, colours). A file with no bones gives one picture for each view: `--only mail,flag` takes some of its pieces.

## Drawn frames

```bash
$F draw art/2d/hana                              # after sprites, in colour (never --clay)
$F draw art/2d/hana --again Jog:3 --say "her eye is another one"
```

The model says the pose; **the drawing comes from the accepted sheet** (`things/ID/sheets/turnaround.png`). A few frames of each movement are picked (`--keys Jog=0,2,4` to choose them): a run whole, up to 10; standing 2, held; a jump about 8. They are laid ten to a sheet, the first sheet is painted alone and the rest at once with the first attached, each figure is cut out and laid on its real frame (feet on the same line), and the atlas is written with **the same names and the same json**: a frame without a drawing of its own shows the nearest one, and `clips.NAME.drawings` says which are drawn and for how long each is held.

- Say in `thing.json` how it is drawn; it is what keeps the face the same: `"draw": {"who": "the face, hair and clothes, piece by piece", "later": "what moves after the body: locks, scarf tails, skirt", "mend": "what the mannequin does wrong"}`. Without it the `brief` is used.
- The drawings are larger than the frames of `sprites`, to stay sharp on a large screen: **draw them `meta.scale` as large** (about 0.6). `.webp`, about half a megabyte for a run, standing and a jump.
- From the side, the left is the right turned round (`directions.left.flip`), so a bag or a sword shows on both: the convention of the genre. `--real` draws both.
- A drawing that is out is painted again by itself (`--again CLIP:FRAME`), never the whole sheet. What was painted stays in `things/ID/drawn/`; running `draw` again only cuts it anew. The photographed frames are in `DIR/plain/`.
- No painter agreed: the orders and guide pictures are written there to be painted by hand.
- `--like PICTURE`: the accepted picture of the character in the game, attached to the first sheet.

## The painted background

Accepted picture first: one whole screen as the game will look. Then `$F layers art/back --from accepted.png`, fill in `layers.json` **piece by piece** (what stays, what disappears; read each order as somebody who obeys it to the letter and a little too much), `$F layers art/back --paint`. Sky, far, middle, play strip, front, on magenta or green, cut, each with its speed; things that stand alone are rows with `"piece": true`. Layers painted apart do not line up by themselves: place each one over the accepted picture. The strip comes level, and a step is two heights of the same strip.

## 2.5D

Flat figures in a place with depth, or 3D figures seen from a fixed side.
Figures from `sprites --views 8 --pitch 30` on a 3D ground: pick the direction from the way the figure goes.
Or the 3D model itself with a camera that keeps its angle: nothing here changes.
Scenery: `layers` stood at different depths, or the same models.
One light and one line for both, or the figures look pasted on.

## In the game

A canvas with no library:

```js
const data = await (await fetch('art/2d/hana/hana2d.json')).json(), cells = {};
for (const t of data.textures) {
  const image = new Image(); image.src = 'art/2d/hana/' + t.image; await image.decode();
  for (const f of t.frames) cells[f.filename] = [image, f.frame.x, f.frame.y, f.frame.w, f.frame.h];
}
const [feetX, feetY] = data.meta.feet, k = data.meta.scale || 1;        // drawn frames are larger than shown
function draw(g, clip, way, seconds, x, y) {                    // x, y: where its feet stand
  const c = data.clips[clip], flip = c.directions[way].flip;
  const names = data.animations[`${clip}/${flip || way}`];
  const i = c.loop ? Math.floor(seconds * c.fps) % names.length : Math.min(names.length - 1, Math.floor(seconds * c.fps));
  const [image, sx, sy, w, h] = cells[names[i]];
  g.save(); g.translate(x, y); g.scale(flip ? -k : k, k);
  g.drawImage(image, sx, sy, w, h, -feetX, -feetY, w, h); g.restore();
}                                                               // move it at c.groundSpeed * k
```

Phaser: `this.load.multiatlas('hana', 'hana2d.json', 'art/2d/hana/')`, then `setFrame('Jog/right/00')`, `setOrigin(feet / cell)`, `setScale(meta.scale || 1)`, `setFlipX` for the left. PixiJS: for each of `textures`, `new PIXI.Spritesheet(texture, {frames: Object.fromEntries(t.frames.map(f => [f.filename, f])), meta: {scale: 1}})`, then `await sheet.parse()`. **Loading in Phaser and PixiJS has not been tried**: try it in the game before saying it works.

## Refuse it if

The face or the size of a thing changes from drawing to drawing · a drawing with two of one thing · a frame trembles · feet slide or float over the ground · the line of the figure is thinner than the scenery's · a fringe of magenta · a layer lit from another side · a seam where a layer repeats · the jump is the run held still.
