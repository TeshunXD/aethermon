// Drive the running TurboWarp desktop editor (attached over CDP) through playtest steps.
// usage: NODE_PATH=$(npm root -g) node harness/editor/drive.js steps.json shots/prefix
const { chromium } = require('playwright');
const fs = require('fs');
const { execSync } = require('child_process');
(async () => {
  const steps = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const prefix = process.argv[3];
  const browser = await chromium.connectOverCDP('http://127.0.0.1:9222');
  const page = browser.contexts().flatMap(c => c.pages()).find(p => p.url().includes('gui.html'));
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  const results = {};
  // stage coordinates (-240..240 x, -180..180 y) -> screen point on the stage canvas
  const stagePoint = async (x, y) => {
    const b = await page.locator('canvas').first().boundingBox();
    return [b.x + (x + 320) / 640 * b.width, b.y + (240 - y) / 480 * b.height];
  };
  for (const s of steps) {
    const [op, a, b] = s;
    if (op === 'allowext') {          // the 'Extension Security' prompt: tick 'Run without sandbox', then Allow
      const modal = page.locator('.ReactModal__Content');
      await modal.locator('input[type=checkbox]').check({ timeout: 60000 });
      await modal.getByRole('button', { name: 'Allow' }).click();
      await page.waitForFunction(() => vm.runtime.targets.length > 1, null, { timeout: 120000 });
    } else if (op === 'flag') await page.evaluate(() => vm.greenFlag());
    else if (op === 'wait') await page.waitForTimeout(a * 1000);
    else if (op === 'key') await page.evaluate(([k, d]) => vm.postIOData('keyboard', { key: k, isDown: d }), [a, b]);
    else if (op === 'click') { const [x, y] = await stagePoint(a, b); await page.mouse.click(x, y); }
    else if (op === 'vmclick') {      // mouse straight into the VM at stage (x, y): what Scratch's mouse blocks read
      const at = (down) => page.evaluate(([x, y, d]) => vm.postIOData('mouse',
        { x: x + 320, y: 240 - y, canvasWidth: 640, canvasHeight: 480, isDown: d }), [a, b, down]);
      await at(false); await page.waitForTimeout(100); await at(true); await page.waitForTimeout(150); await at(false);
    }
    else if (op === 'xclick') execSync(`DISPLAY=:99 xdotool mousemove ${a} ${b} click 1`);
    else if (op === 'eval') results[a] = await page.evaluate(b);
    else if (op === 'shot') execSync(`DISPLAY=:99 import -window root ${prefix}_${a}.png`);
    else if (op === 'stageshot') {
      const b2 = await page.locator('canvas').first().boundingBox();
      await page.screenshot({ path: `${prefix}_${a}.png`, clip: b2 });
    }
  }
  results.errors = errors;
  fs.writeFileSync(`${prefix}_result.json`, JSON.stringify(results, null, 1));
  console.log(JSON.stringify(results));
  process.exit(0);
})();
