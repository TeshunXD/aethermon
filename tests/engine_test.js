// Deterministic tests for the Aether Engine: same movement at any frame rate, never inside walls.
// Run: node tests/engine_test.js
'use strict';
const fs = require('fs');
const path = require('path');
const assert = require('assert');

const root = path.join(__dirname, '..');
const source = fs.readFileSync(path.join(root, 'engine', 'aether_engine.js'), 'utf8')
  .replace('/*@LEVELS@*/ {}', fs.readFileSync(path.join(root, 'levels.json'), 'utf8'));

function makeEngine () {
  const vars = new Map(Object.entries({ 'game?': 1, PMode: 1, DlgActive: 0, CamMode: 0, CamX: 0, CamY: 0, PlX: 0, PlY: 0, 'global x': 0, 'global y': 0, size: 140,
    MomVis: 0, MomX: 0, MomY: 0 }).map(([k, v]) => [k, { value: v }]));
  const keys = new Set();
  const runtime = {
    stageWidth: 640,
    stageHeight: 480,
    on () {},
    getTargetForStage: () => ({ lookupVariableByNameAndType: (n) => vars.get(n) }),
    getSpriteTargetByName: () => null,
    ioDevices: { keyboard: { getKeyIsDown: (k) => keys.has(k) } }
  };
  let engine;
  const Scratch = {
    extensions: { unsandboxed: true, register: (e) => { engine = e; } },
    vm: { runtime },
    BlockType: {},
    ArgumentType: {},
    Cast: { toNumber: Number, toString: String }
  };
  new Function('Scratch', source)(Scratch);
  return { engine, vars, keys };
}

let clock = 0;
global.performance = { now: () => clock * 1000 };

function run (frameTimes, level, x, y, key) {
  clock = 0;
  const { engine, vars, keys } = makeEngine();
  engine.loadLevel({ LEVEL: level, X: x, Y: y });
  keys.add(key);
  let insideWall = 0;
  for (const dt of frameTimes) {
    clock += dt;
    engine.tick();
    if (engine.map.isSolid(engine.body.x, engine.body.y)) insideWall++;
  }
  keys.clear();
  for (let i = 0; i < 60; i++) { clock += 1 / 60; engine.tick(); }   // let it coast to a stop
  return { x: engine.body.x, y: engine.body.y, insideWall, plx: vars.get('PlX').value };
}

const seconds = (total, dt) => Array.from({ length: Math.round(total / dt) }, () => dt);
let seed = 7;
const rand = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const jitter = [];
for (let t = 0; t < 2; ) { const dt = Math.min(0.008 + rand() * 0.045, 2 - t); jitter.push(dt); t += dt; }

// 1. Same distance at 30, 60, 144 fps and with uneven frame times (open road, walking west).
const results = {
  '30 fps': run(seconds(2, 1 / 30), 'mitis', -920, -23, 'a'),
  '60 fps': run(seconds(2, 1 / 60), 'mitis', -920, -23, 'a'),
  '144 fps': run(seconds(2, 1 / 144), 'mitis', -920, -23, 'a'),
  'jittery 8-53 ms': run(jitter, 'mitis', -920, -23, 'a')
};
const distances = Object.fromEntries(Object.entries(results).map(([k, r]) => [k, +(-920 - r.x).toFixed(2)]));
console.log('distance walked in 2 s:', distances);
const values = Object.values(distances);
// Fixed-step physics resolves time in 1/120 s steps, so totals can differ by at most one step of walking (130/120 units).
assert(Math.max(...values) - Math.min(...values) <= 130 / 120 + 1e-6, 'distance must not depend on frame rate');

// 2. Walking into a wall for 3 s never ends up inside solid geometry, at any frame rate.
for (const [label, frames] of [['30 fps', seconds(3, 1 / 30)], ['144 fps', seconds(3, 1 / 144)], ['jittery', jitter.concat(jitter)]]) {
  const r = run(frames, 'mitis', -920, -23, 'w');
  console.log(`north into the forest (${label}): stopped at y=${r.y.toFixed(1)}, frames inside a wall: ${r.insideWall}`);
  assert.strictEqual(r.insideWall, 0);
}

// 3. Indoors: walk into the house's walls in every direction.
for (const key of ['w', 'a', 's', 'd']) {
  const r = run(seconds(4, 1 / 30), 'house', 120, -160, key);
  console.log(`house, holding ${key}: stopped at (${r.x.toFixed(1)}, ${r.y.toFixed(1)}), frames inside a wall: ${r.insideWall}`);
  assert.strictEqual(r.insideWall, 0);
}

// 4. A 2-second stall is clamped, not simulated as a giant step through a wall.
const stall = run([1 / 30, 2.0, 1 / 30], 'house', 120, -160, 'd');
console.log(`after a 2 s stall: x=${stall.x.toFixed(1)} (clamped to 0.25 s of movement), inside a wall: ${stall.insideWall}`);
assert.strictEqual(stall.insideWall, 0);

console.log('all engine tests passed');
