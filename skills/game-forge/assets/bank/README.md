# Bones to begin with

Two small banks, so that the first piece can move before anything is downloaded. They are not the whole offer: see `references/bones.md`.

| File | Bones | Clips |
|---|---|---|
| `starter-human.glb` | a person with neck, collar bones and five fingers (names of Unreal's mannequin), resting in a T | Idle, Idle_Lantern, Walk, Run, Jog (a light upright run), Jump_Start, Jump_Air, Jump_Land, Greet, Attack_1H, Attack_2H_Slam, Attack_Spear, Hit, Death |
| `starter-manylegs.glb` | eight legs of three joints, two jaws, a tail: spiders, crabs, beetles, machines | Idle, Walk, Attack, Warn, Hit, Death |

Source: Mesh2Motion, https://github.com/Mesh2Motion/mesh2motion-app, `static/assets/human` and `static/assets/spider`, commit 342da149.
Licence, in its authors' words: «The art assets (3d models, rigs, animations) are all licensed under CC0.» They may go inside a game that is sold, and in a file that anybody can download.
Added later, same licence, from `static/assets/human/animations` at commit d639e788: `run-female` (here **Jog**), `jump-start`, `jump-air`, `jump-land` (here Jump_Start, Jump_Air, Jump_Land). A game holds Jump_Air for as long as the body is in the air.
Changed here: unpacked (the originals are compressed with meshopt), several clips joined in one file and renamed, what does not move written once. No clip was altered.
