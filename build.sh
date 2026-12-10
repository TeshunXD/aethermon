#!/usr/bin/env bash
# Full rebuild: generated art -> collision -> game -> tests. Output: out/AETHERMON.sb3
set -euo pipefail
cd "$(dirname "$0")"
python3 tools/world_art.py base.sb3 art_world
python3 tools/geometry.py base.sb3 levels.json art_world
python3 tools/menu_art.py art_menu
python3 build.py base.sb3 out/AETHERMON.sb3
node tests/engine_test.js
