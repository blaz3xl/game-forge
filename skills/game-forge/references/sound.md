# Sound: told to the second, made to be cut

Sound is half of the weight of a blow. It is made last, over the finished film, because it has to obey it.

## 1. Look, and write what is seen

Take the final film (`$F strip shots`, with its seconds) and the sheet of who does it. Write `sounds.json`, in English, moment by moment: what the body does, which effect appears, what must be heard.

```json
{
  "genre": "dark fantasy action game", "world": "Cold stone crypt, close and dry.", "gap": 0.7,
  "cues": [
    {"id": "hammer_swing", "at": 0.40, "for": 0.35, "seen": "he swings the war hammer from right to left with the whole body", "effect": "an amber trail follows its head", "sound": "a heavy, low whoosh of iron and wood, rising and cut short"},
    {"id": "hammer_hit", "at": 0.74, "for": 0.9, "seen": "the head lands on the flagstones", "effect": "cracks open, glow and go out; stones fly", "sound": "a dull iron blow, stone splitting under it, then grit falling"},
    {"id": "cracks_cool", "at": 1.5, "for": 1.2, "seen": "the glow dies", "sound": "quiet ticking of stone that cools"}
  ]
}
```

A good description names **material against material, size, distance, beginning, body, tail**. Not "epic impact" but "a dull iron blow on wet stone, short, very low, with grit falling after it".

## 2. Three ways to get it, in this order

1. **Find it.** Free libraries, one licence per file; note it in `forge/sources.md`: Kenney (CC0), OpenGameArt (choose CC0 or CC BY), Sonniss GDC bundles (free for commercial use), Freesound (CC0, or CC BY with credit; never NC). Search by the material ("iron stone hit"), not by the game's word ("hammer skill").
   Two or three layered recordings beat one perfect one: something low (weight), something in the middle (matter), something high (detail).
2. **Order it** from a generator, if the user has one. `$F tell sounds.json` prints the whole scene second by second **with silence between one sound and the next**, so that the long take can be cut: `$F cut take.wav sounds.json out/`. Order two takes and choose. `--as-played` gives the scene without the gaps.
3. **Make it** here, for blows through the air, thumps, magic, clicks, simple growls: give the cue `layers` and `$F make sounds.json out/`:

```json
"layers": [{"kind": "thump", "for": 0.4, "from": 170, "to": 38}, {"kind": "ring", "for": 0.5, "pitch": 310, "gain": 0.35}, {"kind": "crack", "at": 0.03, "for": 0.6, "grains": 90}]
```

`air` (from, to, q) · `thump` (from, to) · `ring` (pitch, many, bright) · `crack` (grains, from, to) · `growl` (pitch, from, to, rough) · `hum` (pitch, wobble) · `glitter` (from, to, many) · `click`; all take `at`, `for`, `in`, `out`, `gain`.
Honest limit: made sounds are good for magic, air, weight and drawn styles; for realistic steel, cloth, water and voices, a recording is better. Say so.

## 3. Judge it

- `$F hear out/*.wav`: length, loudness, pitch and faults (clipped, too quiet, silence at the start: a sound that starts 40 ms late feels like a slow game).
- `$F make` also lays them all in time in `scene.wav`: put it under the film and look at both together. You cannot hear: what you can check are the numbers and the shape. **Say so to the user and give them the sounds to listen to**, in the gallery.
- Against the others of the game: the same loudness by kind (own blows > enemies > steps > ambience); different pitch for different danger. A player with eyes closed should know who attacks.
- Three to five variants of what repeats (steps, blows), or pitch moved by ±6 % and loudness by ±2 dB each time. The same step twice is a machine.

## 4. Voices and monsters

Each creature six sounds: idle, notices, warns, strikes, is hit, dies. Throat by size: large = low, slow, long; small = high, quick. Its matter: a skeleton does not growl, it rattles; a golem grinds; a ghost breathes in. Free recordings of animals, slowed to 60-80 % and mixed in two layers, make the best monsters.
People: short breaths and efforts for blows, not words, unless the game has actors. Never imitate a real person's voice.

## 5. Music

First look at what the game has. If there is music: list it, say where it fits and where it is missing, and ASK: keep it, extend it, or propose something else. Do not replace what the user likes.
If there is none, write a page: instruments, scale, speed, what each place and state sounds like (calm, danger, boss, death), one short motif of its own that returns everywhere. Then free pieces by licence, a generator of the user, or simple own ones written as notes and played with free instrument samples (CC0).
Layers that enter with danger (drums over the same calm piece) serve better than changing the song. Never a melody of somebody else.

## 6. In the game

At most as many voices as can be told apart (12 to 24); nearest first. Sound of a blow at the strike, not at the press of the key. Lower the music by 3 to 6 dB while something important speaks. Reverb by place in the engine, not in the files.
