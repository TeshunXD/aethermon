---
name: build-game
description: Use when changing anything that ends up in AETHERMON.sb3 (engine, scripts, map, menu, creature art), or when asked to "rebuild", "repackage" or produce a new .sb3.
---

# Building AETHERMON.sb3

The `.sb3` is a build output. Never hand-edit `out/AETHERMON.sb3` or patch `base.sb3`;
change the generator that owns the thing and rebuild.

## Who owns what

| Change | Edit | Then run |
|---|---|---|
| Movement, collision, camera, physics | `engine/aether_engine.js` | `python3 build.py` + `node tests/engine_test.js` |
| Route 1 / Mitis ground, trees, roofs | `tools/world_art.py` | full `./build.sh` (collision depends on it) |
| Walls / collision shapes | the mask in `world_art.py` (or `geometry.py` for tracing) | full `./build.sh` |
| Main menu art | `tools/menu_art.py` | `python3 tools/menu_art.py art_menu && python3 build.py` |
| Creature art | `tools/creatures.py` (see the draw-creature skill) | `python3 build.py` |
| Battle menus, info panels, HP/EN bars, level text, Items list, starter cards | `tools/ui_art.py` | `python3 build.py` |
| Roriawatch (party, items, settings, summary), watch boot/ID screens, HUD MENU strip, dialog boxes, call card, objective, title cards, item icons, the Font glyphs (Saira Bold + `FontW`) | `tools/watch_art.py`; HUD hit tests in `patch_hud` (`build.py`) | `python3 build.py` |
| Battle trainers (Mom, T1-T3, player) | `tools/trainers.py` | `python3 build.py` |
| Battle layout (panels, menu, player creature, trainers, hit boxes) | the constants above `patch_battle_layout` in `build.py` | `python3 build.py` |
| Game scripts (Director, Player, UI sprites) | a patch function in `build.py`, using `tools/sb.py` | `python3 build.py` |

`./build.sh` runs every stage in order (about 25 s) and ends with the engine tests.

## Editing Scratch scripts

- Inspect scripts with `python3 tools/sbdump.py out/AETHERMON.sb3 <Sprite> "<hat filter>" <maxlines>`.
- Make changes as a function in `build.py` that edits `project.json` through `tools/sb.py`
  (`Script`, `Op`, `V`), and call it from `main()` in the right order. `check_integrity` runs
  before writing; a failure means a dangling block reference, so fix it rather than skip it.
- Keep costume names and rotation centres stable: scripts switch costumes by name.
- Font/UI clones respond to broadcasts too. Guard clone-only scripts (the existing `fC` pattern).

## Done means

1. The build prints `wrote out/AETHERMON.sb3` and `all engine tests passed`.
2. The playtest skill was run on the screens you touched, and you looked at the screenshots.
