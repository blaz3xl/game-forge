"""The brass lantern the game is named after. Its grip is at its origin, so that it hangs from a hand."""
import math

from forge import glb
from forge.shape import lathe, shade, thin, tube

BRASS, DARK, LIT = '#b98a3a', '#7d5a26', '#ffd583'


def build(out, faces=3000):
    d = .318                                                                        # the handle hangs this far under the hand
    parts = [lathe('foot', [(0, 0), (.070, 0), (.076, .006), (.076, .018), (.062, .028), (.050, .046), (.056, .054), (0, .054)], 26, BRASS),
             lathe('glass', [(0, .050), (.046, .053), (.060, .085), (.060, .120), (.046, .155), (0, .157)], 26, LIT).set(rough=.3, glow=.75),
             lathe('hood', [(0, .152), (.062, .152), (.067, .159), (.060, .172), (.036, .196), (.022, .202), (.022, .214), (.030, .220), (.022, .228), (0, .230)], 26, BRASS)]
    for i in range(4):
        a = math.tau * (i + .5) / 4
        parts.append(tube(f'bar_{i + 1}', [(math.cos(a) * .060, .046, math.sin(a) * .060), (math.cos(a) * .072, .102, math.sin(a) * .072), (math.cos(a) * .060, .160, math.sin(a) * .060)], .0052, 7, 4, tone=DARK))
    parts.append(tube('handle', [(-.062, .164, 0), (-.084, .214, 0), (-.062, .284, 0), (0, .318, 0), (.062, .284, 0), (.084, .214, 0), (.062, .164, 0)], .0058, 8, 4, tone=DARK))
    parts.append(tube('grip', [(-.036, .307, 0), (0, .319, 0), (.036, .307, 0)], .0115, 10, 3, tone='#5a3b28').set(rough=.9))
    for p in parts:
        if p.name not in ('glass', 'grip'): p.set(metal=.55, rough=.38)
    for p in parts: p.move(0, -d, 0)
    parts = thin(parts, faces)
    shade(parts, strength=.5, dark=(.50, .40, .46), reach=.05, cell=.006)
    glb.write(out, parts, None, None, 'lantern')
    return parts
