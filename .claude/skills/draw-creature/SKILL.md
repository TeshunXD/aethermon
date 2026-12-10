---
name: draw-creature
description: Use when adding a new Aethermon, redesigning one, or adding a pose (sleep, back view) - all creature art is pixel art drawn in code in tools/creatures.py (renderer tools/pixel.py), no AI image generation.
---

# Drawing an Aethermon

The spec is `docs/STYLE_FROM_REFS.md` (taken from the screenshots in `refs/`). Read it first.
Every creature is a Python function in `tools/creatures.py` that places shapes on a
`pixel.Sprite`; `tools/pixel.py` turns them into pixel art.
`python3 tools/creatures.py <out_dir>` writes every creature, pose and back view at 8x for review.

## The grid and the renderer

- Art grid 50 x 55 (`pixel.GW`, `GH`), feet on row `GROUND` (50), facing **left** in
  three-quarter view. `build.py` scales it 8x (nearest neighbour) to the 400 x 440 costumes,
  so one art pixel is 2.5 stage px on the enemy side (62%) and 4 on the player side.
- `s.poly(pts, mat)` and `s.oval(...)` add parts back to front. Each part gets one hard shade
  step on its lower right (`depth`, default 30% of its smaller side), and a 1 px outline in
  its own material's outline colour where it meets the background or a different material.
  `line=True` also draws the inner line where it overlaps earlier parts.
- A material is `Mat(base, shade, deep, outline)`: hue-shifted, never pure black or grey.
  Far limbs use a one-step-darker material (`FURF`, `AQUAF`...).
- `s.px` / `s.pattern` draw single pixels on top: eyes, mouths, catchlights.
  Eyes are 4-6 art px with one catchlight (`eyes()`, `shut()` for sleep). No blush, no gloss.

## Rules

- Build anatomy from a real animal (fox, axolotl, jerboa...): each creature needs its own
  silhouette, readable as a black shape at icon size.
- Type shows through one strong feature (flame tuft, gill fronds, leaf sprout, bolt tail...).
- Every creature takes `sleep=False`. Starters (the player can own them) also need a back view
  `<name>_back()` in `BACKS`: seen from behind, drawn down to row 54 so the bottom of the
  stage cuts it off, like the player's creature in the refs.

## Adding a creature

1. Write `def name(sleep=False)` and add it to `PIXEL` (and a back view to `BACKS` if the
   player can own it).
2. Render, then look at it on a contact sheet next to the others, at 3x zoom and at icon size.
   Check joints (leg tops, where the head meets the body) for stray outlines.
3. In `build.py`, add it to `MONS` (its position is its icon number `mon<k>`/`big<k>`), and make
   sure `BMonE` / `BMonP` / `Starters` have a costume of that name in `base.sb3`:
   `install_creature_art` only replaces existing costumes.
4. Rebuild and preview it in the TurboWarp editor (playtest skill, "Editor preview").
