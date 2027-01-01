# 2D and 2.5D

Same flow as 3D, and the same **three showings**: (1) the sheets, and one picture of how the game will look, for a yes; (2) the model in grey, ALREADY MOVING (`sprites --clay`); (3) the same, painted. Only the last step differs: the finished model is drawn as frames. Nothing seen is made out of code alone, without a sheet.

| Way | For | How |
|---|---|---|
| **Frames out of the model** | whoever moves: many movements, directions, changes of clothes | `sprites FILE.glb` |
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

## The painted background

Accepted picture first: one whole screen as the game will look. Then `$F layers art/back --from accepted.png`, fill in `layers.json` **piece by piece** (what stays, what disappears; read each order as somebody who obeys it to the letter and a little too much), `$F layers art/back --paint`. Sky, far, middle, play strip, front, on magenta or green, cut, each with its speed; things that stand alone are rows with `"piece": true`. Layers painted apart do not line up by themselves: place each one over the accepted picture. The strip comes level, and a step is two heights of the same strip.

## 2.5D

Flat figures in a place with depth, or 3D figures seen from a fixed side.
Figures from `sprites --views 8 --pitch 30` on a 3D ground: pick the direction from the way the figure goes.
Or the 3D model itself with a camera that keeps its angle: nothing here changes.
Scenery: `layers` stood at different depths, or the same models.
One light and one line for both, or the figures look pasted on.

## In the game

A canvas with no library (Phaser: `this.load.multiatlas('hana', 'hana2d.json', 'art/2d/hana/')`, then `sprite.setFrame('Jog/right/00')` with `setOrigin(feet / cell)`):

```js
const data = await (await fetch('art/2d/hana/hana2d.json')).json(), cells = {};
for (const t of data.textures) {
  const image = new Image(); image.src = 'art/2d/hana/' + t.image; await image.decode();
  for (const f of t.frames) cells[f.filename] = [image, f.frame.x, f.frame.y, f.frame.w, f.frame.h];
}
const [feetX, feetY] = data.meta.feet;
function draw(g, clip, way, seconds, x, y) {                    // x, y: where its feet stand
  const c = data.clips[clip], d = c.directions[way], flip = d.flip;
  const names = data.animations[`${clip}/${flip || way}`];
  const i = c.loop ? Math.floor(seconds * c.fps) % names.length : Math.min(names.length - 1, Math.floor(seconds * c.fps));
  const [image, sx, sy, w, h] = cells[names[i]];
  g.save(); g.translate(x, y); if (flip) g.scale(-1, 1);
  g.drawImage(image, sx, sy, w, h, -feetX, -feetY, w, h); g.restore();
}
```

PixiJS: for each of `textures`, `new PIXI.Spritesheet(texture, {frames: Object.fromEntries(t.frames.map(f => [f.filename, f])), meta: {scale: 1}})`, then `await sheet.parse()`.

## Refuse it if

A frame trembles · feet slide or float over the ground · the line of the figure is thinner than the scenery's · a fringe of magenta · a layer lit from another side · a seam where a layer repeats · the jump is the run held still.
