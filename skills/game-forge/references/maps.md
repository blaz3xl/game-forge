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

## 5. Dress it

1. **Kit**: each piece modelled once with `shape.py` at the size of the cell, its origin at the middle of its foot, borders that fit on all four sides; two or three variants of what repeats most. `plan.blocks(level, kit={'wall': my_wall, ...})` puts yours in the place of the grey ones.
2. **Break the grid**: turn, tilt, sink and leave out one of every five; heaps against walls; what falls gathers in corners.
3. **Three scales**: one large thing that is seen from afar and says where one is; middle ones that make the ways; small ones only where one stops.
4. **Traces of somebody**: a table with a dinner half eaten says more than ten columns.
5. **Light** ([light.md](light.md)): leads the way. The brightest is the goal or the danger. One warm source against cold surroundings is enough for a dark place.
6. **Paint** `shade` over the whole: corners and feet of walls darker, tops lighter. This is what joins separate pieces into one place.

## 6. Check

Reachable (again, with the real collisions), no gaps to see the sky through, no place one cannot leave, seen by day and by night, from the lowest and highest camera; how many draws, how many faces, on the weakest machine. Repeated pieces drawn as instances. Grass, moss and leaves: [living.md](living.md).

Open country is made the same way with another plan: heights as numbers per cell instead of letters, what is seen from each high point (something should call from every one), and a place worth stopping at every minute of walking.
