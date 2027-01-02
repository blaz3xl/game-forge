# Places: the picture gives the colour, the plan gives the size

A concept picture lies about measures: rooms that look large in it are too small for a fight, stairs are for giants, paths lead nowhere. So two things are made apart and joined later: a **picture** (mood, matter, light) and a **plan** (metres, floors, ways).

## 1. What the place is for

One sentence: what happens here and how it should feel. Then the list: entrance, goal, fights and with whom, what is found, what is told, what is learned, what can be done in another way, how one leaves. If nothing happens in a room, it does not exist.

## 2. The picture

`thing.json` of kind `place` (brief, camera). `$F paint tower place`. Approve colour and matter with the user. Then `kit`: the building pieces one by one (wall, corner, arch, column, stair, door, floor slab, roof piece, two or three props).

## 3. The plan, in letters

`level.json`, one letter per cell, one drawing per floor:

```json
{
  "cell": 2, "wall": 3.2, "storey": 3.6, "path": 2, "fight_room": 10, "camera_pitch": 42, "person": 1.8,
  "legend": {"o": "prop:column"},
  "floors": {"0": ["###########", "#S....#..^#", "#.....D...#", "###########"], "1": ["###########", "#E.AAA...v#", "#..AAA....#", "###########"]}
}
```

`#` wall, `.` floor, `S` start, `E` goal, `A` fight, `D` door, `~` water, `^` up, `v` down (put it on the same cell of the floor above), space = nothing. Every other letter is a thing of your own.

`$F place level.json --blocks out/blocks.glb` says whether everything can be reached, whether passages are wide enough, whether each fight has its room, whether walls hide the character from this camera; and makes the grey blocks.

Measures that work: a passage for one, 2 m; for a fight, 4; a door 1.6 × 2.4; a room for a group, 12 × 12; for a boss, at least 4 times its reach each way; steps of 0.2 × 0.3 or a ramp under 35 degrees. For a camera from above: low walls to the south, or walls that are cut, or a camera that comes in; nothing tall between it and the fight.

## 4. Walk it in grey

Put the blocks in the game and walk: from the entrance to the goal, at running speed, with a fight in each `A`. Is it boring to cross? Does one get lost? Is the goal seen from afar? Correct the letters, not the art. **This is what the user has to try before anything is dressed**: afterwards it is ten times dearer.

## 5. The whole in clay

The kit in its place, in one grey, with the light of the game and nothing painted: the step `clay` of a place. Look at it from where the player stands and from the highest point. What is refused here costs minutes; after the paint it costs the paint too. Ask of it:

- **Does the outline say what it is** with the eyes half closed? A rock that reads as a loaf, a tower that reads as a can, are wrong now and not later.
- **Is rock broken or kneaded?** What breaks leaves flat faces and hard edges. But **a cliff is one mass and not a heap of boxes**: beds that all lean the same way, split by cracks, round where water beats and sharp where it broke. Model that mass dense, thin it, lay its relief on it ([dense.md](dense.md)). `stone.py` (`prism`, `chip`: blocks cut by planes) is for what came loose: what lies at its foot, kerbs, steps, ruined walls.
- **Does everything carry weight?** Walls thicker below, posts that go into the ground, what hangs hangs from something.
- **Are the measures those of people?** A door, a step, a railing and a person of 1.8 m in the picture.

### Buildings are straight

- Ridge, eaves, sills and lintels level; posts, door frames and shutters plumb; each thing held by something one can point at: a hinge, a nail, a bracket, a wall. The crookedness that makes a concept picture charming is **not** copied as a measure: on a model it reads as a mistake.
- **Age is told by the matter, never by bending**: worn edges, chips, moss, fallen plaster with the laths behind it, one tile slipped. Nothing hangs loose.
- In realistic, painted and dark styles **order the WHOLE house sculpted**, not only its surfaces: `$F views house out/house.glb`, `paint house sculpt`, `carve house` ([dense.md](dense.md#5b-sculpted-by-the-painter-the-ordinary-way)). It is there that beams stand out from plaster, stones at the corner from the wall, and the joints fall where the sheet has them.
- What is repeated over many metres (planks, rubble, plaster, tiles) is matter: one square painted flat, the SAME square asked again as grey clay lit from the upper left, and `$F carve --surface clay.png colour.png --out textures/planks --tall 2 --deep 20`: normals, hollows, height and colour with borders that join, both cut along the same line. `--tall`: metres the square is high; `--deep`: millimetres from its deepest to its highest place.
- Save such pictures without loss, or look at the hollows afterwards: a badly saved one looks like weak relief.
- The one bend an old house may have is its ridge: 5 to 8 cm lower in the middle, with all that lies on it following (long pieces cut in eight, or they cannot bend).

### What makes it look old and not new

Judged beside what the game already has, by day, by night and at the door, this is what a well-built house still lacks:

- **Wood too pale, all of one tone.** Three to five tones from board to board, darks and lights far apart, worn edges paler, joints nearly black. Measure it beside the wood that looks good in the game (mean lightness and how much it varies): "darker" is not an order, a number is.
- **A box with a picture on it.** The frame on the gables, a base of separate stones that is high enough to be seen, rafters under a deep eave: those are SHAPE, and they go into the grey model. A house made in three minutes by code alone, with each beam and each stone a piece, had a better outline than one that took a night and had them painted. Shape first, picture over it.
- **Blurred from near.** One picture over a whole house has too few dots at the door. Lay over it a small repeated surface per matter (grain, lime, stone), as light, dark and relief only, that fades out at about 10 m. It costs next to nothing.
- **A roof in straight rows.** Each tile its own length, some tilted, one or two gone; each row casts a shade on the next; moss thickest at the eaves and on the side without sun, its border broken by noise. Both slopes from one picture look alike: tell the moss apart from the picture.
- **Walls that turn yellow by a fire.** Lime gives back more than wood: cap it, or wood and wall become one colour.
- **What has no view of its own** (chamfers, undersides, door leaves, the room behind) shows the colour of the wall. Give each a matter before the first picture.

A painter keeps the shape it is given: stones built as domes come back as eggs, and a seam between two pieces of wall comes back as a beam. One wall, one outline; stones as blocks.

### From one house to a street

One mesh of each part, drawn once for all the houses; from each house's name come its roof, dormer, tint and moss, and whether it is turned left for right (a mesh of its own: a negative size turns the faces inside out). Two or three roofs and two tints already make a street of which nobody says "the same house". Judge it with five in one picture, as it is walked.

## 6. Dress it

1. **Kit**: each piece modelled once with `shape.py` at the size of the cell, its origin at the middle of its foot, borders that fit on all four sides; two or three variants of what repeats most. `plan.blocks(level, kit={'wall': my_wall, ...})` puts yours in the place of the grey ones.
2. **Scenes first, and composed**: one large thing, small ones round it, one that leans, one that has fallen, and a reason (somebody mended a wheel here, and went to eat). Written as rows of data, set by hand where people pass. Scattering by rule only fills what is between them: alone, nobody sees it. Three scales: what calls from afar, what makes the ways, and small things only where one stops.
3. **Break the grid** of what is left: turn, tilt, sink and leave out one of every five; heaps against walls; what falls gathers in corners.
4. **Look at it from the height of the eyes too**, walking through, and not only from the camera of the game; and then from that camera, 480 dots wide, before and after: the change is seen at once or it has not been made. Scenes set by hand choose their level of detail as the game does, or one judges the far model from near.
5. **Take out what nobody sees**: `stone.unseen(blocks, floor)` drops the faces that lie inside a neighbour or under the water. In a heap of stones that is more than half.
6. **Light** ([light.md](light.md)): leads the way. The brightest is the goal or the danger. One warm source against cold surroundings is enough for a dark place.
7. **Paint** `shade` over the whole, which takes its reach from the size of the place: corners and feet of walls darker, tops lighter. This is what joins separate pieces into one place.

## 7. Check

Reachable (again, with the real collisions), no gaps to see the sky through, no place one cannot leave, seen by day and by night, from the lowest and highest camera; how many draws, how many faces, on the weakest machine. To know what one thing costs, draw the place with it and without it by turns, ten times each, in the same minute: two measures apart in time compare the heat of the machine. Repeated pieces drawn as instances. Grass, moss and leaves: [living.md](living.md).

Open country is made the same way with another plan: heights as numbers per cell instead of letters (a cell of 1 to 2 m is enough for the ground; cliffs are pieces laid on it, for a net of heights cannot be steep without stretching its picture), what is seen from each high point (something should call from every one), and a place worth stopping at every minute of walking.
