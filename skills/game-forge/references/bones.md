# Bones: every real way to get them

Looked up on **1 January 2027**, at the address of each row. Licences and prices change: read the page again before downloading or paying, and write what was taken in `forge/sources.md`. "Not verified" means that the page could not be read that day: do not repeat it as a fact.

A skeleton is never invented: it comes from one of these, with its names, and only the lengths of its bones change.

## Choosing, short

`$F bone-ways` applies this to the plan and to this computer.

1. The game has bones already → those. Everything new fits them.
2. Nothing yet → the two **starter** banks inside the skill, enough for the trial without downloading anything.
3. People → **Mesh2Motion**, then **Quaternius**; **KayKit** for short, chunky figures. All CC0, GLB, in any kind of game.
4. Beasts → **Mesh2Motion** if it has that body (fox, horse, dragon, bird, spider, snake, shark, great beast). If not: **Rigify** by script when Blender is there; **UniRig** or **SkinTokens** when the graphics card can.
5. A body from elsewhere without bones → an automatic rigger: **Mesh2Motion**'s page, **AccuRIG** on Windows, **Mixamo** if the game is not a web page.
6. A gesture that no bank has → a text or a film of ten seconds ([below](#movement-out-of-a-text-or-a-video)).
7. Paid ones only if the user has them or says yes to the amount.

**The question that decides is not "is it free?" but "may the clip travel in a file that anybody can download?"** A browser game hands out its `.glb` to whoever asks. CC0 may. Mixamo's terms, and those of most shops, forbid passing on the raw files: for a compiled game they serve, for a web game leave them.

## Banks: skeleton and movements together

| | Gives | Asks for | In a game that is sold | Price |
|---|---|---|---|---|
| `starter` in `assets/bank/` | person: 66 joints with fingers, 10 clips; eight legs: 57 joints, 6 clips. No face | nothing | yes, CC0, in any file | free |
| `mesh2motion` [repository](https://github.com/Mesh2Motion/mesh2motion-app) · [page](https://app.mesh2motion.org) | people: 250 clips, 66 joints, collar bones, neck, fingers, no face. Fox 21, horse 14, dragon 12, spider 11, great beast 10, bird 9, snake 8, shark 7 | nothing; the GLB are packed: `node scripts/unpack.mjs` | yes, art CC0, code MIT | free |
| `quaternius` [library 1](https://quaternius.itch.io/universal-animation-library) · [library 2](https://quaternius.itch.io/universal-animation-library-2) | one person with fingers; 45 clips in the free file of the first, 42 in the second; over 120 and 130 in the paid ones | nothing | yes, CC0 | free; whole: 9.99 to 14.99 $ |
| `kaykit` [page](https://kaylousberg.itch.io/kaykit-character-animations) | 161 clips, two chunky skeletons (medium, large), GLTF and FBX | nothing | yes, CC0 | free; sources 14.99 $ |
| `mixamo` [page](https://www.mixamo.com) | thousands of clips, and a rigger for two-legged bodies, with fingers; FBX | an Adobe account: the USER signs in and downloads | yes inside the game, **not as raw files**: not for web games ([FAQ](https://community.adobe.com/questions-696/mixamo-faq-licensing-royalties-ownership-eula-and-tos-589400)) | free |
| CMU mocap, [repacked by RancidMilk](https://rancidmilk.itch.io/free-character-animations) | over 2,000 real movements, GLTF 764 MB. No fingers, feet to be cleaned | nothing | yes, also modified; not to be sold as animations | free |
| [100STYLE](https://www.ianxmason.com/100style/) | walking and running in 100 manners, BVH at 60 pictures a second | work: BVH has to be brought to the bones | yes, CC BY 4.0: name the author | free |
| [Poly Haven](https://polyhaven.com), OpenGameArt, itch.io, Sketchfab | loose things and creatures | look at each one | one licence per thing: CC0 or CC BY; never NC | mostly free |

| `paid` [AnimBank](https://animbank.com) | over 25,000 clips, found by a sentence in any language (how it begins, what it does, how it ends); GLB | nothing | its page says yes, and no reselling of the files; what it says of a web game was not read: ask them | 10 credits a clip, by plan |
| [Cinevva](https://app.cinevva.com/tools/animations) | 260 clips for people, gathered from open banks | a browser | CC0, by its own page | free, by one of its pages; another asks for a plan to export |

**Not for a game that earns:** LaFAN1 (CC BY-NC-ND), Bandai Namco's set (CC BY-NC). **With conditions that a web game cannot meet:** MoCap Online (the clips must not be extractable), ActorCore's movements.

## Automatic riggers: bones for a body that has none

| | Gives | System | In a game that is sold | Price |
|---|---|---|---|---|
| Mesh2Motion, its [page](https://app.mesh2motion.org) | its own skeletons put inside a GLB, people and beasts | any browser; no account | yes | free |
| Mixamo | 2 legs only, up to 65 joints with fingers | any browser, Adobe account | as above | free |
| `accurig` [AccuRIG 2](https://actorcore.reallusion.com/auto-rig) | 19 joints of body and the fingers, no face; FBX, USD | Windows 8 or newer, free account | licence of the result: not verified | free |
| `rigify` [Blender](https://www.blender.org) with Rigify | person with fingers and face; cat, wolf, horse, bird, shark; any other body by its parts | Blender, any system; works without a window, by script | yes: what one makes with Blender is one's own | free |
| `paid` [Auto-Rig Pro](https://superhivemarket.com/products/auto-rig-pro) | person by a few points, fingers, face; beasts by parts; GLTF and FBX for the engines | Blender | yes | 25 to 50 $ |
| `paid` [Meshy](https://www.meshy.ai) | people and four legs, with clips | web; by program from the Pro plan | free plan: what it makes is CC BY 4.0. Its pages disagree on what rigging costs | 100 free credits a month; then a plan |
| `paid` [Tripo](https://www.tripo3d.ai) | automatic bones | web | price and licence: not verified | credits |

## On this computer, with an open model

| | Gives | Needs | Licence |
|---|---|---|---|
| `unirig` [UniRig](https://github.com/VAST-AI-Research/UniRig) | bones and weights for any shape; takes OBJ, FBX, GLB, VRM, gives FBX | NVIDIA with more than 8 GB, Linux | MIT, code and weights |
| `skintokens` [SkinTokens](https://github.com/VAST-AI-Research/SkinTokens) | the same, newer | NVIDIA with 14 GB or more | MIT |
| [Puppeteer](https://github.com/Seed3D/Puppeteer) | bones, weights and movement out of a video | NVIDIA; memory not stated | Apache 2.0 |
| [Make-It-Animatable](https://github.com/jasongzy/Make-It-Animatable) | people, with Mixamo's bones | NVIDIA | MIT |
| [MagicArticulate](https://github.com/Seed3D/MagicArticulate) | bones for any shape | NVIDIA | Apache 2.0 |

Anymate has no licence and RigAnything's is for research only: leave them. (Blender has free rigs to learn from, such as BlenRig and GameRig: their code is GPL, which binds who passes the add-on on, not what one makes with it. Look how they share the skin of a shoulder; a browser game needs few bones, not theirs.) Installing any of these is several gigabytes: ask first. What comes out has names like `bone_12`: rename them, and check each clip, because no bank fits them directly.

## Movement out of a text or a video

| | Gives | Needs | In a game that is sold |
|---|---|---|---|
| [Kimodo](https://github.com/nv-tlabs/kimodo) | movement from a sentence, 77 joints | NVIDIA, 17 GB, or under 3 GB with the text read by the processor; Linux, or Windows with Docker | code Apache 2.0, weights NVIDIA Open Model License |
| [GEM-X](https://github.com/NVlabs/GEM-X) | body and hands of one person in a film | NVIDIA, Linux | code Apache 2.0, model under NVIDIA's own licence: read it |
| [Cascadeur](https://cascadeur.com) | poses and physics by hand; movement from text or video in the paid plans | Windows, Linux, macOS | the free plan is not for earning and does not export FBX; Indie from about 8 € a month |
| [Rokoko Vision](https://www.rokoko.com/products/vision) | a film to FBX or BVH | web, account | 30 free seconds a month; commercial terms not verified |
| [FreeMoCap](https://freemocap.org) | several cameras to movement | Python | program AGPL; the movement is yours |

**Not for a game that earns**, whatever the programs around them say: GVHMR and GENMO (research only), WHAM (rests on SMPL bodies, research only). **HY-Motion** and what is built on it: its licence does not hold in the European Union, the United Kingdom or South Korea.
DeepMotion, Move AI, QuickMagic and Plask exist and charge; their prices and terms were not verified.

The film must be the user's own or with leave. It stays on their computer unless they choose a service.

## FBX to GLB

The forge reads `.glb`. [FBX2glTF](https://github.com/godotengine/FBX2glTF), Blender (`--background`), or the engine's own importer. Then `$F bones FILE.glb` lists what came.

Next: fitting it, filming it, hanging cloth and holding weapons: [animation.md](animation.md).
