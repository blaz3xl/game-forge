# The plan: what the game needs, in which order

A plan saves the most expensive mistake: beautiful pieces that do not fit together, or that nobody can animate. It is short, it is written in `forge/plan.json`, and
the user agrees on it once, on [page 1](pages.md).

## 1. The inventory

Read the game's own data (items, enemies, skills, levels) and list what exists, what is a stand-in and what is missing. If the game is only an idea, propose the smallest
set that can be PLAYED: one hero, one weapon, two enemies, one boss, one place, their sounds, one bar of life. Grow from there.

For each thing write in `plan.json`: `{"id": "keeper", "kind": "person", "name": "The keeper", "why": "one sentence, in the user's language", "level": "hero", "sample": true}`. Kinds: `person outfit creature object skill place hud music`. `sample` marks the one of each
kind that is painted for page 1. A thing that needs other steps than those of its kind says so: `"steps": ["object", "clay", "paint"]`.

`bank` says where the bones come from, and the page shows it: `{"file": "bank/bank.glb", "from": "Mesh2Motion", "licence": "CC0", "url": "...", "why": "..."}`.

Give each one a level of care, because time is not endless:

- **hero**: seen close and always (player, bosses, main weapon): every sheet, every piece, own clips.
- **cast**: seen often (common enemies, merchants): turnaround and pieces, shared clips.
- **crowd**: seen many at once: one sheet for six, shared body, pieces and dyes changed by data.

## 2. The motion bank first

Choose it before drawing anybody ([animation.md](animation.md)). Its bones decide the pose of the sheet (A or T), where joints must be, and which moves cost nothing. One bank for all people: then every
clip, garment and weapon fits all of them.

## 3. The clips, by kind of thing

Write in `plan.json` → `clips` which clip of the bank serves each, or "to find". Rows marked * are what a game is unplayable without.

| Who | Moves | Fight | Reaction | Life |
|---|---|---|---|---|
| Player | idle* walk run* sprint jump fall land roll swim climb ride | per weapon family: guard, 2-4 blows that chain*, heavy, block, draw, put away; per kind of skill: charge, hold, release | light hit*, heavy hit, knocked down, get up, death* | talk, sit, eat, pick up, open, work |
| NPC | idle* walk | guards only | frightened, death if it can die | its trade, talk, sit, sleep |
| Monster | idle* walk* run | a clip per attack, each with a visible warning* | hit*, stagger, death* | sniff, eat, sleep, call others |
| Boss | the same + entrance, change of phase | 3-6 attacks, one per phase that is only its own, a moment of weakness | does not flinch at small blows; stagger when its bar breaks | ending |
| Weapon | - | trail from its working end | - | draw, put away or be summoned, lie on the ground |
| Object | - | - | breaks, opens, is picked up | glows if it matters |

Combos: the last pose of a blow is the first pose of the next. Alternate sides, change height, end with the heaviest. Write for each blow: when it strikes, when the next press is
accepted, when it can be abandoned by a dodge.

## 4. The skills, each with its card

Every skill gets a card BEFORE it gets a colour. Fill all fields; `$F skills` finds what is missing and which two are the same one repainted.

```json
{
  "id": "swarm_call", "who": "beekeeper", "idea": "one breath of smoke wakes a swarm that eats the enemy's shield",
  "element": "smoke", "mood": "dark", "motion": "squeezes the smoker upwards and opens the arm",
  "shape": "a ragged spiral that breaks into bees", "palette": ["#e8e2d0", "#6f6a86", "#2b2738", "#0d0b12"],
  "objects": ["bees", "wax"], "clip": "Spell_Simple_Shoot", "beats": {"windup": 0.35, "charge": 0.3, "strike": 0.05, "after": 1.4},
  "warning": "smoke is drawn back into the smoker", "impact": "the bees close on the target and fall as drops of wax", "mark": "drops of wax on the ground that cool and crack",
  "sound": "bellows, a low hum that climbs, one drop on stone", "foe": false
}
```

- `idea` is one sentence with a verb and a surprise. "A dark ball" is not an idea.
- **Light or dark** is not a colour: light skills open, rise, ring and leave things clean; dark ones close, fall, drag and leave remains.
- Two skills of the same person share a family (material, instrument, one colour) and differ in outline, movement and sound.
- An enemy's skill warns for at least `rules.warning` seconds, and the warning says WHAT is coming: where, how far, when.

## 5. The order

Style → bank → one sheet of each kind → **page 1** → one piece whole, with bones and three movements → **page 2** → its weapon → its first blow with effect and sound → one enemy → one place → the rest in batches of the same
kind, the cheap ones first. Look at each batch in the game, not only on sheets, and keep `$F gallery` up to date. Everything later in the list is cheaper once the earlier is approved.

## 6. Things to agree on now, not later

Budget of faces and textures (the target may be a phone), levels of detail, how many effects at once, whether garments are interchangeable, languages in the interface, what is allowed to be
downloaded and from where, what must never cost money.
