"""Drive the real TurboWarp runtime in headless Chrome. usage: run.py <sb3> <script.json> <outprefix>
Uses Playwright's bundled Chromium, or the browser in $CHROME if set."""
import json, sys, threading, http.server, functools, os, shutil, time
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.abspath(__file__))
def serve():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    class Q(h.func):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8765), functools.partial(Q, directory=ROOT)); srv.serve_forever()
def main(sb3, steps, out):
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    shutil.copy(sb3, os.path.join(ROOT, 'game.sb3'))
    threading.Thread(target=serve, daemon=True).start(); time.sleep(0.5)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])
        pg = b.new_page(viewport={'width': 640, 'height': 480}, device_scale_factor=2)
        logs = []; pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}'))
        pg.goto('http://127.0.0.1:8765/index.html'); pg.wait_for_function('window.vm')
        pg.evaluate("loadSb3('game.sb3')"); pg.wait_for_function('window.loaded === true', timeout=180000)
        res = {}
        for st in steps:
            k = st[0]
            if k == 'flag': pg.evaluate('vm.greenFlag(); vm.start()')
            elif k == 'wait': pg.wait_for_timeout(int(st[1] * 1000))
            elif k == 'shot': pg.locator('#project').screenshot(path=f'{out}_{st[1]}.png')
            elif k == 'key': pg.evaluate(f"vm.postIOData('keyboard', {{key: {json.dumps(st[1])}, isDown: {str(st[2]).lower()}}})")
            elif k == 'click':
                x, y = st[1], st[2]
                pg.evaluate(f"vm.postIOData('mouse', {{x: {x + 320}, y: {240 - y}, canvasWidth: 640, canvasHeight: 480, isDown: true}})"); pg.wait_for_timeout(120)
                pg.evaluate(f"vm.postIOData('mouse', {{x: {x + 320}, y: {240 - y}, canvasWidth: 640, canvasHeight: 480, isDown: false}})")
            elif k == 'hover':
                pg.evaluate(f"vm.postIOData('mouse', {{x: {st[1] + 320}, y: {240 - st[2]}, canvasWidth: 640, canvasHeight: 480}})")
            elif k == 'eval': res[st[1]] = pg.evaluate(st[2])
            elif k == 'fps': pg.evaluate(f'vm.setFramerate({st[1]})')
        res['errors'] = pg.evaluate('window.errors'); res['console'] = [l for l in logs if not l.startswith('log: ')][-12:]
        b.close()
    json.dump(res, open(f'{out}_result.json', 'w'), indent=1)
    print(json.dumps(res)[:1500])
if __name__ == '__main__':
    main(sys.argv[1], json.loads(open(sys.argv[2]).read()), sys.argv[3])
