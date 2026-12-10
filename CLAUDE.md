# Aethermon

A creature-taming RPG (Loomian Legacy / Brick Bronze style) for TurboWarp, 640x480.
The playable file is `out/AETHERMON.sb3`, built from this repo by `./build.sh`.

## How it is built

`base.sb3` is the last hand-made Scratch build (story, dialogue, UI, sounds). The build
replaces its tile engine with the Aether Engine and regenerates the art:

1. `tools/world_art.py`: paints Route 1 + Mitis Town as one 5280x2400 world in pixel art on a
   2640x1200 grid (ground, props, trees culled to what the camera can see, collision mask; tree
   positions in `tools/route1_trees.json`). Rules: `docs/STYLE.md`, Overworld.
2. `tools/geometry.py`: traces collision masks into polygons -> `levels.json`.
3. `tools/menu_art.py`: paints the main menu costumes.
4. `build.py`: engine scripts, world/menu/creature art, script patches, embeds
   `engine/aether_engine.js` (with `levels.json`) as an unsandboxed extension, prunes, checks
   integrity, writes the `.sb3`.
5. `tests/engine_test.js`: frame-rate independence and wall collision.

Roriawatch, HUD strip, dialogs and the text glyphs: `tools/watch_art.py` (`docs/STYLE.md`, Roriawatch section).
Creature art: `tools/creatures.py`, pixel art drawn in code (`tools/pixel.py`), with back views for the
player side. Battle UI (menus, panels, bars, Items list) and starter cards:
`tools/ui_art.py`; battle trainers: `tools/trainers.py`. Both follow `docs/STYLE_FROM_REFS.md`,
which is taken from the screenshots in `refs/`.
The main menu (`tools/menu_art.py`, pixel scene + flat UI, fonts Russo One and Saira) follows
`docs/STYLE.md`, the art-direction rules for the whole game. All colours come from the 32-colour
master palette in `tools/palette.py`; `python3 tools/palette_sheet.py art_menu docs/palette_sheet.png`
redraws the palette sheet and audits the menu for off-palette pixels.

## Engine contract (`engine/aether_engine.js`, extension id `aether`)

- Fixed 120 Hz physics with an accumulator and interpolated rendering; walk speed 130 units/s
  at any frame rate. Player is a circle of radius 5 against polygon edges plus NPC boxes.
- Camera: damped follow with look-ahead, world scale 140%, clamped to level bounds.
- Reads stage vars `game?`, `PMode`, `DlgActive`, `CamMode`/`CamX`/`CamY`. Owns `PlX`/`PlY`
  while the player has control (any other write is a teleport). Writes `global x`,
  `global y`, `size`; the `Engine` sprite broadcasts `movetick`.
- World coordinates: the town centre (image px 4480,1677) is (0,0); the main road is y = -23.

## Rules for working here

- **Look before you claim.** For anything visual, run the `playtest` skill, open the
  screenshots, and zoom/contrast-check the exact area. Say "fixed" only with a screenshot or a
  test output that shows it, and send the user before/after images.
- **Fix the generator, not the output.** Never patch `out/*.sb3` or `base.sb3` by hand (see
  the `build-game` skill for which file owns what).
- **No bloat.** Nothing off-screen that the player can never see, no unused costumes,
  variables or helper layers, no speculative options. `prune()` in `build.py` removes unused
  variables and broadcasts; keep it passing.
- **No AI-generated art.** Creatures, world and menu are drawn in code (see `draw-creature`).
- When a bug survives one fix attempt, switch to the `systematic-debugging` skill instead of
  trying another patch.

## Skills (`.claude/skills/`)

- `build-game`: which file owns which part of the game, and how to rebuild.
- `playtest`: headless TurboWarp runs, dev-jump table, screenshot checks, and the fast editor
  preview (`harness/editor/`).
- `draw-creature`: the creature art style and how to add one.
- `systematic-debugging`, `verification-before-completion`: vendored from
  [obra/superpowers](https://github.com/obra/superpowers) (MIT, see LICENSE in each folder).
