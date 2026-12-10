---
name: draw-creature
description: Use when adding a new Aethermon, redesigning one, or adding a pose (sleep, attack) - all creature art is hand-built SVG in tools/creatures.py, no AI image generation.
---

# Drawing an Aethermon

Every creature is a Python function in `tools/creatures.py` that writes SVG shapes.
`python3 tools/creatures.py art_mons` renders all of them (SVG + PNG) for review.

## Style rules (keep every creature consistent)

- Canvas 400 x 440, feet on `GROUND` (y = 400), facing **left** in three-quarter view.
  The player-side battle sprite is mirrored automatically.
- Light from the upper left. Use `shape(svg, d, base, shade, light=...)`: it fills the
  shade colour, then the base colour shifted up-left and clipped, which gives the cel shadow
  on the lower right. One outline colour and weight (`OUTLINE`, `LINE`) for everything.
- Draw back to front: far limbs/wings/ears in the shade colour, then the tail, near legs
  (`leg()` before the body so the body's outline covers the leg tops), body, belly, head,
  near ear, face.
- Build anatomy from a real animal (fox, axolotl, jerboa...), not a shared bean template:
  each creature needs its own silhouette, readable as a black shape at 60 px.
- Eyes come from `eye()` with per-species iris colour, pupil (`round`/`slit`/`none`),
  tilt and lid. Every creature takes `sleep=False` and uses `closed=True` eyes when asleep.
- Type is shown through one strong feature (flame tuft, gill fronds, leaf sprout, bolt
  tail...), not by recolouring.

## Adding a creature

1. Write `def name(svg, sleep=False)` and add it to `CREATURES`.
2. Render, then look at it next to the others on a contact sheet and at 60 px. Zoom into
   joints (leg tops, paws, where the head meets the body) for stray outlines or fills.
3. In `build.py`, add it to `MONS` (its position is its icon number `mon<k>`/`big<k>`),
   and make sure the battle sprites (`BMonE`/`BMonP`) and `Starters` have a costume of
   that name in `base.sb3`. `install_creature_art` only replaces existing costumes.
4. Rebuild and run the playtest skill (yard, battle and Roriawatch screens).
