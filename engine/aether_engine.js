// Aether Engine — overworld engine for Aethermon (TurboWarp, unsandboxed).
//
// Owns: player movement, collision, camera and the world render layers.
// Physics runs on a fixed 120 Hz step with an accumulator, so movement speed is the
// same at any frame rate; rendering interpolates between the last two physics states.
// Collision is vector geometry (polygon edges + box obstacles), never pixel tests.
//
// Contract with the Scratch side (all stage variables):
//   reads   game?  PMode  DlgActive  CamMode  CamX  CamY  PlX  PlY
//   writes  PlX  PlY (while the player has control)   global x  global y  size
// Anything else that writes PlX/PlY (cutscenes, dev jumps) is treated as a teleport.
(function (Scratch) {
  'use strict';

  if (!Scratch.extensions.unsandboxed) {
    throw new Error('Aether Engine needs to run unsandboxed.');
  }

  const vm = Scratch.vm;
  const runtime = vm.runtime;

  // Level geometry, generated from the collision masks by tools/geometry.py.
  const LEVELS = /*@LEVELS@*/ {};

  const PHYSICS_HZ = 120;
  const STEP = 1 / PHYSICS_HZ;
  const MAX_FRAME_TIME = 0.25;      // longer stalls are dropped rather than simulated
  const PLAYER_RADIUS = 5;
  const WALK_SPEED = 130;           // world units per second
  const ACCEL_RATE = 22;            // how quickly velocity reaches its target (per second)
  const CAMERA_RATE = 9;            // camera follow responsiveness (per second)
  const LOOKAHEAD_TIME = 0.16;      // seconds of velocity the camera looks ahead
  const LOOKAHEAD_MAX = 22;
  const GRID_CELL = 48;
  const SOLVER_ITERATIONS = 3;

  const FACE_DOWN = 1;
  const FACE_LEFT = 2;
  const FACE_RIGHT = 3;
  const FACE_UP = 4;

  // ---------------------------------------------------------------- stage variables

  class Vars {
    constructor () {
      this.cache = new Map();
      runtime.on('PROJECT_LOADED', () => this.cache.clear());
    }

    lookup (name) {
      let variable = this.cache.get(name);
      if (!variable) {
        const stage = runtime.getTargetForStage();
        variable = stage && stage.lookupVariableByNameAndType(name, '');
        if (variable) this.cache.set(name, variable);
      }
      return variable;
    }

    num (name, fallback = 0) {
      const variable = this.lookup(name);
      if (!variable) return fallback;
      const n = Number(variable.value);
      return Number.isFinite(n) ? n : fallback;
    }

    str (name) {
      const variable = this.lookup(name);
      return variable ? String(variable.value) : '';
    }

    set (name, value) {
      const variable = this.lookup(name);
      if (variable) variable.value = value;
    }
  }

  // ---------------------------------------------------------------- collision geometry

  class CollisionMap {
    constructor (level) {
      this.bounds = level.bounds;
      const segs = [];
      this.polys = level.polys;
      for (const poly of level.polys) {
        const n = poly.length / 2;
        for (let i = 0; i < n; i++) {
          const j = (i + 1) % n;
          segs.push(poly[i * 2], poly[i * 2 + 1], poly[j * 2], poly[j * 2 + 1]);
        }
      }
      this.segs = Float64Array.from(segs);
      this.segCount = segs.length / 4;
      this.stamp = new Uint32Array(this.segCount);
      this.stampId = 0;
      this.grid = new Map();
      for (let s = 0; s < this.segCount; s++) {
        const o = s * 4;
        const x0 = Math.floor(Math.min(this.segs[o], this.segs[o + 2]) / GRID_CELL);
        const x1 = Math.floor(Math.max(this.segs[o], this.segs[o + 2]) / GRID_CELL);
        const y0 = Math.floor(Math.min(this.segs[o + 1], this.segs[o + 3]) / GRID_CELL);
        const y1 = Math.floor(Math.max(this.segs[o + 1], this.segs[o + 3]) / GRID_CELL);
        for (let gx = x0; gx <= x1; gx++) {
          for (let gy = y0; gy <= y1; gy++) {
            const key = gx * 73856093 ^ gy * 19349663;
            let cell = this.grid.get(key);
            if (!cell) this.grid.set(key, (cell = []));
            cell.push(s);
          }
        }
      }
    }

    // Calls visit(segmentIndex) once for every segment whose cell overlaps the circle.
    forNearby (x, y, r, visit) {
      if (++this.stampId === 0xffffffff) {
        this.stamp.fill(0);
        this.stampId = 1;
      }
      const id = this.stampId;
      const x0 = Math.floor((x - r) / GRID_CELL);
      const x1 = Math.floor((x + r) / GRID_CELL);
      const y0 = Math.floor((y - r) / GRID_CELL);
      const y1 = Math.floor((y + r) / GRID_CELL);
      for (let gx = x0; gx <= x1; gx++) {
        for (let gy = y0; gy <= y1; gy++) {
          const cell = this.grid.get(gx * 73856093 ^ gy * 19349663);
          if (!cell) continue;
          for (let k = 0; k < cell.length; k++) {
            const s = cell[k];
            if (this.stamp[s] === id) continue;
            this.stamp[s] = id;
            visit(s);
          }
        }
      }
    }

    // Pushes a circle out of every edge it overlaps. Returns true if anything moved it.
    resolveCircle (body, r) {
      let moved = false;
      const segs = this.segs;
      const r2 = r * r;
      this.forNearby(body.x, body.y, r, (s) => {
        const o = s * 4;
        const ax = segs[o];
        const ay = segs[o + 1];
        const dx = segs[o + 2] - ax;
        const dy = segs[o + 3] - ay;
        const len2 = dx * dx + dy * dy;
        let t = len2 > 0 ? ((body.x - ax) * dx + (body.y - ay) * dy) / len2 : 0;
        t = t < 0 ? 0 : (t > 1 ? 1 : t);
        const cx = body.x - (ax + dx * t);
        const cy = body.y - (ay + dy * t);
        const d2 = cx * cx + cy * cy;
        if (d2 < r2 && d2 > 1e-12) {
          const d = Math.sqrt(d2);
          const push = (r - d) / d;
          body.x += cx * push;
          body.y += cy * push;
          moved = true;
        }
      });
      return moved;
    }

    // Even-odd point-in-polygon over every polygon (holes included).
    isSolid (x, y) {
      let inside = false;
      for (const poly of this.polys) {
        const n = poly.length / 2;
        for (let i = 0, j = n - 1; i < n; j = i++) {
          const xi = poly[i * 2];
          const yi = poly[i * 2 + 1];
          const xj = poly[j * 2];
          const yj = poly[j * 2 + 1];
          if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
        }
      }
      return inside;
    }
  }

  // Axis-aligned box obstacle (an NPC); positions come from stage variables.
  function resolveCircleBox (body, r, cx, cy, hw, hh) {
    const nx = Math.max(cx - hw, Math.min(body.x, cx + hw));
    const ny = Math.max(cy - hh, Math.min(body.y, cy + hh));
    let dx = body.x - nx;
    let dy = body.y - ny;
    const d2 = dx * dx + dy * dy;
    if (d2 >= r * r) return;
    if (d2 > 1e-12) {
      const d = Math.sqrt(d2);
      body.x += (dx / d) * (r - d);
      body.y += (dy / d) * (r - d);
      return;
    }
    // centre is inside the box: leave along the shallowest axis
    const left = body.x - (cx - hw);
    const right = cx + hw - body.x;
    const down = body.y - (cy - hh);
    const up = cy + hh - body.y;
    const m = Math.min(left, right, down, up);
    if (m === left) body.x = cx - hw - r;
    else if (m === right) body.x = cx + hw + r;
    else if (m === down) body.y = cy - hh - r;
    else body.y = cy + hh + r;
  }

  // ---------------------------------------------------------------- engine

  class AetherEngine {
    constructor () {
      this.vars = new Vars();
      this.levelName = '';
      this.map = null;
      this.scale = 1.4;
      this.layers = [];          // { sprite, suffix } — follow the camera, costume = level + suffix
      this.overlays = [];        // { sprite, level } — follow the camera, shown only on one level
      this.obstacles = [];       // { vis, x, y, hw, hh, levels: Set | null }

      this.body = { x: 0, y: 0 };
      this.prev = { x: 0, y: 0 };
      this.vel = { x: 0, y: 0 };
      this.render = { x: 0, y: 0 };
      this.faceDir = FACE_DOWN;
      this.moving = false;
      this.written = { x: NaN, y: NaN };

      this.cam = { x: 0, y: 0 };
      this.accumulator = 0;
      this.lastTime = null;      // seconds; null until the first frame after a load
      this.fps = 0;
      this.debug = false;
      this.overlayCanvas = null;

      runtime.on('PROJECT_STOP_ALL', () => { this.lastTime = null; });
    }

    getInfo () {
      return {
        id: 'aether',
        name: 'Aether Engine',
        color1: '#2f8f98',
        color2: '#24727a',
        color3: '#1a5359',
        blocks: [
          { blockType: Scratch.BlockType.LABEL, text: 'Setup' },
          { opcode: 'setWorldScale', blockType: Scratch.BlockType.COMMAND, text: 'set world scale to [SCALE] %', arguments: { SCALE: { type: Scratch.ArgumentType.NUMBER, defaultValue: 140 } } },
          { opcode: 'bindLayer', blockType: Scratch.BlockType.COMMAND, text: 'draw level layer [SUFFIX] with sprite [SPRITE]', arguments: { SUFFIX: { type: Scratch.ArgumentType.STRING, defaultValue: '_floor' }, SPRITE: { type: Scratch.ArgumentType.STRING, defaultValue: 'World' } } },
          { opcode: 'bindOverlay', blockType: Scratch.BlockType.COMMAND, text: 'draw sprite [SPRITE] on level [LEVEL] only', arguments: { SPRITE: { type: Scratch.ArgumentType.STRING, defaultValue: 'TownHD' }, LEVEL: { type: Scratch.ArgumentType.STRING, defaultValue: 'mitis' } } },
          { opcode: 'addObstacle', blockType: Scratch.BlockType.COMMAND, text: 'add obstacle: shown [VIS] x [X] y [Y] half size [HW] by [HH] on levels [LEVELS]', arguments: { VIS: { type: Scratch.ArgumentType.STRING, defaultValue: 'MomVis' }, X: { type: Scratch.ArgumentType.STRING, defaultValue: 'MomX' }, Y: { type: Scratch.ArgumentType.STRING, defaultValue: 'MomY' }, HW: { type: Scratch.ArgumentType.NUMBER, defaultValue: 11 }, HH: { type: Scratch.ArgumentType.NUMBER, defaultValue: 7 }, LEVELS: { type: Scratch.ArgumentType.STRING, defaultValue: '*' } } },
          { opcode: 'clearBindings', blockType: Scratch.BlockType.COMMAND, text: 'clear layers and obstacles' },
          { blockType: Scratch.BlockType.LABEL, text: 'Running' },
          { opcode: 'loadLevel', blockType: Scratch.BlockType.COMMAND, text: 'load level [LEVEL] with player at x [X] y [Y]', arguments: { LEVEL: { type: Scratch.ArgumentType.STRING, defaultValue: 'mitis' }, X: { type: Scratch.ArgumentType.NUMBER, defaultValue: 0 }, Y: { type: Scratch.ArgumentType.NUMBER, defaultValue: 0 } } },
          { opcode: 'tick', blockType: Scratch.BlockType.COMMAND, text: 'run engine frame' },
          { opcode: 'teleport', blockType: Scratch.BlockType.COMMAND, text: 'move player to x [X] y [Y]', arguments: { X: { type: Scratch.ArgumentType.NUMBER, defaultValue: 0 }, Y: { type: Scratch.ArgumentType.NUMBER, defaultValue: 0 } } },
          { opcode: 'snapCamera', blockType: Scratch.BlockType.COMMAND, text: 'snap camera to its target' },
          { opcode: 'setDebug', blockType: Scratch.BlockType.COMMAND, text: 'show collision [STATE]', arguments: { STATE: { type: Scratch.ArgumentType.STRING, menu: 'onOff', defaultValue: 'on' } } },
          { blockType: Scratch.BlockType.LABEL, text: 'State' },
          { opcode: 'playerX', blockType: Scratch.BlockType.REPORTER, text: 'player x' },
          { opcode: 'playerY', blockType: Scratch.BlockType.REPORTER, text: 'player y' },
          { opcode: 'isMoving', blockType: Scratch.BlockType.BOOLEAN, text: 'player walking?' },
          { opcode: 'facing', blockType: Scratch.BlockType.REPORTER, text: 'player facing (1 down 2 left 3 right 4 up)' },
          { opcode: 'cameraX', blockType: Scratch.BlockType.REPORTER, text: 'camera x' },
          { opcode: 'cameraY', blockType: Scratch.BlockType.REPORTER, text: 'camera y' },
          { opcode: 'currentLevel', blockType: Scratch.BlockType.REPORTER, text: 'current level' },
          { opcode: 'isSolid', blockType: Scratch.BlockType.BOOLEAN, text: 'solid at x [X] y [Y]?', arguments: { X: { type: Scratch.ArgumentType.NUMBER, defaultValue: 0 }, Y: { type: Scratch.ArgumentType.NUMBER, defaultValue: 0 } } },
          { opcode: 'framesPerSecond', blockType: Scratch.BlockType.REPORTER, text: 'frames per second' }
        ],
        menus: {
          onOff: { acceptReporters: false, items: ['on', 'off'] }
        }
      };
    }

    // ---------------------------------------------------------------- setup blocks

    setWorldScale ({ SCALE }) {
      const s = Scratch.Cast.toNumber(SCALE) / 100;
      if (s > 0) this.scale = s;
    }

    bindLayer ({ SUFFIX, SPRITE }) {
      const sprite = Scratch.Cast.toString(SPRITE);
      this.layers = this.layers.filter((l) => l.sprite !== sprite);
      this.layers.push({ sprite, suffix: Scratch.Cast.toString(SUFFIX) });
    }

    bindOverlay ({ SPRITE, LEVEL }) {
      const sprite = Scratch.Cast.toString(SPRITE);
      this.overlays = this.overlays.filter((o) => o.sprite !== sprite);
      this.overlays.push({ sprite, level: Scratch.Cast.toString(LEVEL) });
    }

    addObstacle ({ VIS, X, Y, HW, HH, LEVELS: levels }) {
      const list = Scratch.Cast.toString(levels).split(',').map((s) => s.trim()).filter(Boolean);
      this.obstacles.push({
        vis: Scratch.Cast.toString(VIS),
        x: Scratch.Cast.toString(X),
        y: Scratch.Cast.toString(Y),
        hw: Scratch.Cast.toNumber(HW),
        hh: Scratch.Cast.toNumber(HH),
        levels: list.includes('*') || list.length === 0 ? null : new Set(list)
      });
    }

    clearBindings () {
      this.layers = [];
      this.overlays = [];
      this.obstacles = [];
    }

    // ---------------------------------------------------------------- running blocks

    loadLevel ({ LEVEL, X, Y }) {
      const name = Scratch.Cast.toString(LEVEL);
      const level = LEVELS[name];
      if (!level) {
        console.warn(`Aether Engine: no level named "${name}"`);
        return;
      }
      this.levelName = name;
      this.map = new CollisionMap(level);
      this.placePlayer(Scratch.Cast.toNumber(X), Scratch.Cast.toNumber(Y));
      this.writePosition(this.body.x, this.body.y);
      this.lastTime = performance.now() / 1000;
      this.cameraTarget(this.cam);
      this.clampCamera();
      this.publish();
      this.drawLayers(true);
    }

    tick () {
      if (!this.map) return;
      const now = performance.now() / 1000;
      let dt = this.lastTime === null ? STEP : now - this.lastTime;
      this.lastTime = now;
      if (dt > MAX_FRAME_TIME) dt = MAX_FRAME_TIME;
      if (dt > 0) this.fps += (1 / dt - this.fps) * 0.1;

      this.adoptExternalPosition();

      if (this.hasControl()) {
        this.accumulator += dt;
        const input = this.readInput();
        const start = { x: this.body.x, y: this.body.y };
        while (this.accumulator >= STEP) {
          this.prev.x = this.body.x;
          this.prev.y = this.body.y;
          this.step(input);
          this.accumulator -= STEP;
        }
        const alpha = this.accumulator / STEP;
        this.render.x = this.prev.x + (this.body.x - this.prev.x) * alpha;
        this.render.y = this.prev.y + (this.body.y - this.prev.y) * alpha;
        const travelled = Math.hypot(this.body.x - start.x, this.body.y - start.y);
        this.moving = input.active && travelled > WALK_SPEED * dt * 0.15;
        if (input.active) this.faceDir = input.facing;
        this.writePosition(this.render.x, this.render.y);
      } else {
        this.accumulator = 0;
        this.vel.x = this.vel.y = 0;
        this.moving = false;
      }

      this.updateCamera(dt);
      this.publish();
      this.drawLayers(false);
      if (this.debug) this.drawDebug();
    }

    teleport ({ X, Y }) {
      this.placePlayer(Scratch.Cast.toNumber(X), Scratch.Cast.toNumber(Y));
      this.writePosition(this.body.x, this.body.y);
    }

    snapCamera () {
      this.cameraTarget(this.cam);
      this.clampCamera();
      this.publish();
      this.drawLayers(false);
    }

    setDebug ({ STATE }) {
      this.debug = Scratch.Cast.toString(STATE) === 'on';
      if (!this.debug && this.overlayCanvas) {
        this.overlayCanvas.remove();
        this.overlayCanvas = null;
      }
    }

    // ---------------------------------------------------------------- reporters

    playerX () { return Math.round(this.render.x * 100) / 100; }
    playerY () { return Math.round(this.render.y * 100) / 100; }
    isMoving () { return this.moving; }
    facing () { return this.faceDir; }
    cameraX () { return Math.round(this.cam.x * 100) / 100; }
    cameraY () { return Math.round(this.cam.y * 100) / 100; }
    currentLevel () { return this.levelName; }
    framesPerSecond () { return Math.round(this.fps); }
    isSolid ({ X, Y }) {
      return this.map ? this.map.isSolid(Scratch.Cast.toNumber(X), Scratch.Cast.toNumber(Y)) : false;
    }

    // ---------------------------------------------------------------- internals

    hasControl () {
      const v = this.vars;
      return v.num('game?') === 1 && v.num('PMode') === 1 && v.num('DlgActive') === 0;
    }

    placePlayer (x, y) {
      this.body.x = this.prev.x = this.render.x = x;
      this.body.y = this.prev.y = this.render.y = y;
      this.vel.x = this.vel.y = 0;
      this.accumulator = 0;
    }

    writePosition (x, y) {
      const rx = Math.round(x * 100) / 100;
      const ry = Math.round(y * 100) / 100;
      this.vars.set('PlX', rx);
      this.vars.set('PlY', ry);
      this.written.x = rx;
      this.written.y = ry;
    }

    // If a script moved the player (cutscene, dev jump), the engine follows it.
    adoptExternalPosition () {
      const x = this.vars.num('PlX', this.body.x);
      const y = this.vars.num('PlY', this.body.y);
      if (x !== this.written.x || y !== this.written.y) {
        this.placePlayer(x, y);
        this.written.x = x;
        this.written.y = y;
      }
    }

    readInput () {
      const kb = runtime.ioDevices.keyboard;
      const down = (a, b) => kb.getKeyIsDown(a) || kb.getKeyIsDown(b);
      let x = (down('d', 'right arrow') ? 1 : 0) - (down('a', 'left arrow') ? 1 : 0);
      let y = (down('w', 'up arrow') ? 1 : 0) - (down('s', 'down arrow') ? 1 : 0);
      const active = x !== 0 || y !== 0;
      let facing = this.faceDir;
      if (active) {
        if (Math.abs(x) >= Math.abs(y) && x !== 0) facing = x > 0 ? FACE_RIGHT : FACE_LEFT;
        else facing = y > 0 ? FACE_UP : FACE_DOWN;
        const len = Math.hypot(x, y);
        x /= len;
        y /= len;
      }
      return { x, y, active, facing };
    }

    step (input) {
      const blend = 1 - Math.exp(-ACCEL_RATE * STEP);
      this.vel.x += (input.x * WALK_SPEED - this.vel.x) * blend;
      this.vel.y += (input.y * WALK_SPEED - this.vel.y) * blend;
      if (!input.active && Math.abs(this.vel.x) + Math.abs(this.vel.y) < 1) this.vel.x = this.vel.y = 0;

      const beforeX = this.body.x;
      const beforeY = this.body.y;
      this.body.x += this.vel.x * STEP;
      this.body.y += this.vel.y * STEP;
      this.resolveCollisions();

      // Velocity follows what actually happened, so walls absorb momentum instead of storing it.
      this.vel.x = (this.body.x - beforeX) / STEP;
      this.vel.y = (this.body.y - beforeY) / STEP;
    }

    resolveCollisions () {
      const obstacles = this.activeObstacles();
      for (let i = 0; i < SOLVER_ITERATIONS; i++) {
        let moved = this.map.resolveCircle(this.body, PLAYER_RADIUS);
        for (const o of obstacles) {
          const bx = this.body.x;
          const by = this.body.y;
          resolveCircleBox(this.body, PLAYER_RADIUS, o.x, o.y, o.hw, o.hh);
          if (bx !== this.body.x || by !== this.body.y) moved = true;
        }
        if (!moved) break;
      }
    }

    activeObstacles () {
      const out = [];
      const v = this.vars;
      for (const o of this.obstacles) {
        if (o.levels && !o.levels.has(this.levelName)) continue;
        if (v.num(o.vis) !== 1) continue;
        out.push({ x: v.num(o.x), y: v.num(o.y), hw: o.hw, hh: o.hh });
      }
      return out;
    }

    cameraTarget (out) {
      const v = this.vars;
      if (v.num('CamMode') === 1) {
        out.x = v.num('CamX');
        out.y = v.num('CamY');
      } else {
        const lead = (n) => Math.max(-LOOKAHEAD_MAX, Math.min(LOOKAHEAD_MAX, n * LOOKAHEAD_TIME));
        out.x = this.render.x + lead(this.vel.x);
        out.y = this.render.y + lead(this.vel.y);
      }
      return out;
    }

    updateCamera (dt) {
      const target = this.cameraTarget({ x: 0, y: 0 });
      if (this.vars.num('CamMode') === 1) {
        this.cam.x = target.x;
        this.cam.y = target.y;
      } else {
        const blend = 1 - Math.exp(-CAMERA_RATE * dt);
        this.cam.x += (target.x - this.cam.x) * blend;
        this.cam.y += (target.y - this.cam.y) * blend;
      }
      this.clampCamera();
    }

    clampCamera () {
      if (!this.map) return;
      const [x0, y0, x1, y1] = this.map.bounds;
      const halfW = runtime.stageWidth / 2 / this.scale;
      const halfH = runtime.stageHeight / 2 / this.scale;
      this.cam.x = x1 - x0 <= halfW * 2 ? (x0 + x1) / 2 : Math.max(x0 + halfW, Math.min(x1 - halfW, this.cam.x));
      this.cam.y = y1 - y0 <= halfH * 2 ? (y0 + y1) / 2 : Math.max(y0 + halfH, Math.min(y1 - halfH, this.cam.y));
    }

    publish () {
      const v = this.vars;
      v.set('global x', -this.cam.x * this.scale);
      v.set('global y', -this.cam.y * this.scale);
      v.set('size', this.scale * 100);
    }

    // Moves the bound world sprites with the camera. Size is applied directly because
    // Scratch would otherwise clamp a map-sized costume down to fit the stage.
    drawLayers (levelChanged) {
      const gx = -this.cam.x * this.scale;
      const gy = -this.cam.y * this.scale;
      const size = this.scale * 100;
      const place = (target, costumeName) => {
        if (costumeName !== null) {
          const index = target.getCostumeIndexByName(costumeName);
          if (index >= 0 && index !== target.currentCostume) target.setCostume(index);
        }
        if (target.size !== size) {
          target.size = size;
          target.updateAllDrawableProperties();
        }
        target.setXY(gx, gy, true);
      };
      for (const layer of this.layers) {
        const target = runtime.getSpriteTargetByName(layer.sprite);
        if (!target) continue;
        const name = this.levelName + layer.suffix;
        const exists = target.getCostumeIndexByName(name) >= 0;
        if (levelChanged || target.visible !== exists) target.setVisible(exists);
        if (exists) place(target, name);
      }
      for (const overlay of this.overlays) {
        const target = runtime.getSpriteTargetByName(overlay.sprite);
        if (!target) continue;
        const show = this.levelName === overlay.level;
        if (target.visible !== show) target.setVisible(show);
        if (show) place(target, null);
      }
    }

    drawDebug () {
      const stageCanvas = vm.renderer && vm.renderer.canvas;
      if (!stageCanvas || !stageCanvas.parentElement) return;
      if (!this.overlayCanvas) {
        const c = document.createElement('canvas');
        c.style.position = 'absolute';
        c.style.pointerEvents = 'none';
        c.style.zIndex = '10';
        stageCanvas.parentElement.appendChild(c);
        this.overlayCanvas = c;
      }
      const c = this.overlayCanvas;
      const w = stageCanvas.clientWidth;
      const h = stageCanvas.clientHeight;
      if (c.width !== w || c.height !== h) {
        c.width = w;
        c.height = h;
      }
      c.style.left = stageCanvas.offsetLeft + 'px';
      c.style.top = stageCanvas.offsetTop + 'px';
      c.style.width = w + 'px';
      c.style.height = h + 'px';
      const ctx = c.getContext('2d');
      const k = (w / runtime.stageWidth) * this.scale;
      const sx = (x) => w / 2 + (x - this.cam.x) * k;
      const sy = (y) => h / 2 - (y - this.cam.y) * k;
      ctx.clearRect(0, 0, w, h);
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = 'rgba(255, 70, 70, 0.9)';
      for (const poly of this.map.polys) {
        ctx.beginPath();
        for (let i = 0; i < poly.length; i += 2) ctx[i ? 'lineTo' : 'moveTo'](sx(poly[i]), sy(poly[i + 1]));
        ctx.closePath();
        ctx.stroke();
      }
      ctx.strokeStyle = 'rgba(255, 200, 40, 0.95)';
      for (const o of this.activeObstacles()) ctx.strokeRect(sx(o.x - o.hw), sy(o.y + o.hh), o.hw * 2 * k, o.hh * 2 * k);
      ctx.strokeStyle = 'rgba(80, 220, 255, 1)';
      ctx.beginPath();
      ctx.arc(sx(this.render.x), sy(this.render.y), PLAYER_RADIUS * k, 0, Math.PI * 2);
      ctx.stroke();
    }
  }

  Scratch.extensions.register(new AetherEngine());
})(Scratch);
