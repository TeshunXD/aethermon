---
name: playtest
description: Use after any build to see the game actually running - drives the real .sb3 in headless TurboWarp, jumps to scenes, presses keys, reads variables and takes screenshots. Use before saying anything visual or gameplay-related is fixed.
---

# Playtesting in headless TurboWarp

`harness/run.py` loads the built `.sb3` into TurboWarp's real player (scaffolding) in headless
Chromium and runs a list of steps.

```
cd harness && npm install            # once; also copies scaffolding-min.js
pip install playwright && playwright install chromium   # once (or set $CHROME to a Chrome binary)
python3 harness/run.py out/AETHERMON.sb3 harness/scenarios/battle.json shots/battle
```

Results: `shots/battle_<name>.png` for each `shot`, and `shots/battle_result.json` with every
`eval` result, runtime `errors` and recent console warnings. `errors` must be `[]`.

## Steps

`["flag"]`, `["wait", s]`, `["shot", name]`, `["key", "q", true|false]` (press and release
separately, with a wait between), `["click", x, y]` and `["hover", x, y]` in stage coordinates
(-320..320, -240..240), `["eval", name, js]` (has `vm`), `["fps", n]`.

After `flag`, click New Game at about `(-240, -7)` and wait 2.5 s before jumping.

## Editor preview (fast art check)

To look at art without playing up to a scene, pose the sprites in the real TurboWarp desktop
editor. `harness/editor/preview_sb3.py` cuts the built game down to the battle, yard and
Roriawatch sprites (no scripts), and `poses.py` places them where the game's scripts do, using
the layout numbers in `build.py`.

```
sudo apt-get install -y xvfb xdotool imagemagick   # once; TurboWarp desktop in /opt/TurboWarp, user tw
python3 harness/editor/preview_sb3.py out/AETHERMON.sb3 /tmp/preview.sb3
python3 harness/editor/poses.py /tmp/steps.json battle 1 bramblor     # or: yard 4 / icons 7
bash harness/editor/start.sh /tmp/preview.sb3
NODE_PATH=$(npm root -g) node harness/editor/drive.js /tmp/steps.json shots/cindrel
```

`battle` shoots the command menu and the move menu, `items` the Items list, `intro <trainer>`
the trainer intro, `yard` the starter card, `icons` the Roriawatch party icons. This checks placement and art only; scripts do not run.

drive.js also runs the full game in the editor (to test scripts): start the steps with
`["allowext"]` (answers the extension prompt), `["flag"]`, then instead of clicking New Game
(page clicks do not reach the stage there) broadcast `dev start`, wait 3 s and use the dev
jumps below. Keys go through `["key", "ArrowRight", true]` / `false`; clicks through
`["vmclick", x, y]` in stage coordinates (sent straight to the VM's mouse).

## Dev jumps

Set stage variable `DevGo`, then broadcast `dev jump`:

```js
(()=>{const s=vm.runtime.getTargetForStage(); s.lookupVariableByNameAndType('DevGo','').value=3;
vm.runtime.startHats('event_whenbroadcastreceived',{BROADCAST_OPTION:'dev jump'}); return 1})()
```

| DevGo | Scene |
|---|---|
| 1 | lab, talking with Mom |
| 2 | yard, starter selection (set `StarterMode` = 1 to show the card) |
| 3 | battle vs Mom (press space to advance text) |
| 4 | after the battle |
| 5 | lab with key, quest 4 (backroom) |
| 6 / 7 | Mitis at the Route 1 edge (7 = Mom calls) |
| 8 | Mitis town, free roam; `q` opens the Roriawatch |

Overworld shots: after DevGo 8, move with the eval `(engine.teleport({X: x, Y: y}), 1)` and wait
1.5 s. Going west of town onto Route 1 starts Mom's call; press space ~110 times (0.75 s apart)
before shooting there. The night tint (20% dark) is part of the scene: judge contrast with it on.

Read a variable: `vm.runtime.getTargetForStage().lookupVariableByNameAndType('BOn','').value`.

## Looking at screenshots

The user has rejected work several times for things that were visible in a screenshot that
was not looked at closely. So:
- Open every screenshot you take. For seams, lines, alignment or "greyed out" problems, crop
  the area, scale it up 3x and boost contrast before judging.
- Compare against the previous build when fixing a visual bug, and send the user the
  before/after.
- A scene that loaded is not a scene that works: also check the eval values (position,
  `BOn`, dialogue text) and that `errors` is empty.
