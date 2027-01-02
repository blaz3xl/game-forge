# What grows, and what has skin

Hair, beards, manes, fur, grass, needles, moss: thousands of thin things, all alike and no two the same. Modelled, they are strips of paper that weigh as much as the body. Worked out by the card from a few numbers, they are fine from near, cost little from afar and bring nothing down the line. Skin is the same idea: pores, sweat and dirt are too small and too changeable to be painted once.

## When it pays

| | Who makes it |
|---|---|
| Body, face, gestures; weapons, armour, walls, rocks; trunk and boughs; whatever is struck, climbed or touched | **a model**: it has an outline and something to collide with |
| What is thin and many, what is small on a surface, what changes with weather, blows or haste | **the card**, out of numbers |
| What never changes and is seen only from afar | **a picture** |

Hair of a figure in cel or toon style is not this: there a lock is a drawn shape ([modelling.md](modelling.md#4-hair)). This is for realistic and dark painted styles in a real-time engine, and only for what is really seen from near. Ask first how near the camera comes.

## Growth

1. **A tuft, not a strand.** Some thousands per head, a few per square metre of meadow. Each is a line of a dozen points from its root, and becomes one strip that turns to whoever looks.
2. **Grown once**, when it is first needed, from a table of numbers and the surface itself: how many and where (never an even edge: short fine ones along it), which way they are combed, how long, how much they stand off, how soon they fall, how many gather round a leading one, how wild. Another cut, a mane or a meadow is another table, never other code.
3. **Kept in two small pictures**: the points of each tuft, and its way out and the light that reaches it. Everybody with that cut shares them.
4. **Bent in the vertex shader**: wind, the lag behind a head that turns, blows, steps; never longer than it was (it is blown aside, not drawn out) and never through what it grows on.
5. **Cut into fibres in the fragment shader**: six to ten in each strip, each with its own length, tone and shine, with ragged ends. The shine of hair lies in two bands across it, one white and one of its own colour; light from behind comes through.
6. **Levels by size on the screen**: far away fewer are drawn, and wider, so that it covers the same. All those with the same cut at the same distance are one draw.

Shells (the same skin drawn many times, each a little further out) do for a carpet seen from above. From the side their layers show, and they cannot do anything long.

**Grass** is the same table spread over the ground round the hero. What bends it is the picture of who went by ([economy.md](economy.md#the-trick-of-the-mist)), and waves of wind are another that slides over it. **Trees**: trunk and boughs are modelled; leaves and needles go in clusters on a few cards, lit as if the whole crown were one ball, moved by the same wind; the far ones are a picture. **Moss and frost** are numbers on the surface: how much it looks up, how much it is in shade, how wet the place is.

## Cloth that moves

A cape, a banner, a skirt, a sail. It is made three times over, like everything that is worn ([dense.md](dense.md)), and the movement is the last and the smallest part:

1. **It hangs first.** Shape it from its sheet on the body, as it hangs by its weight: where the folds begin, how they run, how the hem bends. A cape that hangs badly standing still is not saved by any movement.
2. **The outline is a smooth surface through few points**: about 5 across and 6 down, moved by the processor (weight, wind, the haste of the body, kept off the back, the legs and what is carried). The card draws a fine net through them, rounded: straight pieces at the hem are seen at once.
3. **The folds are two pictures**: the relief of the hanging cloth, and a second one of the cloth drawn back by wind. The card mixes them by how fast it moves, and lets small folds run down when it turns. Nobody computes a fold.
4. **Thickness** at the hem, and its own inner side.

Write before the first try how far a real one stands off the back: standing, walking, running. Then measure yours with numbers **and** look at it from the side. If it hung perfectly and it would still look poor, the fault is the cloth, not its movement.

## Skin

The form, the bones and the painted sheet stay as they are; from near the shader adds:

- **grain** that depends on the place: pores on the nose, lines on lips and knuckles, nothing on the lids;
- **light through** ears, nostrils and fingers, and a softer, redder edge of every shadow;
- **states, one number each**, that begin where they would in life: sweat on forehead and neck, cold on nose and ears, dust from below, blood from the wound, wet from above;
- **eyes** with a wet edge and the shade of the lid. They say more than all the pores.

Little of each. Too much grain is dirt, too much light inside is wax, too much shine is plastic.

## Lessons already paid for

- A fibre finer than a dot of the screen must fade into the mean colour of its neighbours. Drawn or left out one by one they weave a pattern that crawls.
- Paint what is under it close to its own colour. Black gaps turn short hair into thatch; pale ones, into a wig.
- Judge it from behind in full sun, against the light, in the shade before a bright sky, and turning. From the front everything passes.
- Work the growth out beforehand or in a worker: a second or two on the main thread is a jerk. Compile the shaders of every level while loading, or people are bald for a moment.
- **Hair that shines white** has one of three causes: its roughness is read from the picture that cuts it out, and is nothing at the rim (give it one of its own); its strips look upwards and mirror the sky (mark what is hair and feathers, and turn its normal to who looks); the cold edge of the night follows each hair and not the shape of the body. Torn cloth glitters for the first reason: make it rough where the shine changes at once (`fwidth`).
- Dark hair beside a fire turns blond if it takes the whole light of it. Half is its own colour, and still warm.
- See-through layers one over another are what stops a phone. Cut with a hard edge, and smooth it with what the engine has.
- Whoever wears a hood needs to be told which hair to hide, and a beard needs to be kept off the chest.

## What it costs

Measured in one browser game (a laptop with a strong card, 1600 x 900, best quality), against strips of mesh: one head from near, 0.35 to 1.4 ms of card more by the cut; 25 people at playing distance, about 0.5 ms more; the processor about the same; nothing to download. At 60 pictures a second there are 16.7 ms for everything.

So one thing fits, and **everything at its best at the same time does not**. Therefore:

1. **One ceiling in milliseconds for all living things together**, written in the style's `budget` before the first is made.
2. Fine detail only near, and by size on the screen, not by metres.
3. Measure with one, ten and twenty-five, before and after. If a step does not show at playing size, take it out.
4. On a weak machine it is the first thing to go down; the game has to look right without it.
