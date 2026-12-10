# Aethermon

A creature-taming RPG for [TurboWarp](https://turbowarp.org), built from code: a custom
physics/camera engine as a TurboWarp extension, plus a generated world, main menu and
hand-drawn vector creatures.

## Build

Requirements: Python 3.10+ with `pillow numpy opencv-python`, Node 18+, and `rsvg-convert`
(`brew install librsvg` / `apt install librsvg2-bin`).

```
./build.sh                      # -> out/AETHERMON.sb3
```

Open `out/AETHERMON.sb3` in TurboWarp (desktop or turbowarp.org). It uses an unsandboxed
extension, so allow it when TurboWarp asks.

## Playtest headlessly

```
cd harness && npm install && cd ..
pip install playwright && playwright install chromium
python3 harness/run.py out/AETHERMON.sb3 harness/scenarios/battle.json shots/battle
```

## Working on it with Claude Code

Run `claude` in this folder. `CLAUDE.md` explains the architecture and the rules, and the
project skills in `.claude/skills/` (build, playtest, draw a creature, debugging, verification)
load automatically when they apply.

Optional: the full [superpowers](https://github.com/obra/superpowers) skill library, from which
two skills are vendored here:

```
/plugin marketplace add obra/superpowers-marketplace
/plugin install superpowers@superpowers-marketplace
```

## Layout

```
engine/aether_engine.js   the engine extension
build.py                  base.sb3 -> out/AETHERMON.sb3
tools/                    world_art, geometry, menu_art, creatures, sb (project.json editing), sbdump
tests/                    engine tests (node)
harness/                  headless TurboWarp player + scenarios
base.sb3                  the original hand-made project (story, UI, sounds)
```
