#!/bin/bash
# Start TurboWarp desktop on :99 with the given .sb3 and debug port 9222 (drive.js attaches there).
# A project with the extension (the full game) shows a prompt: start drive.js steps with ["allowext"].
pkill -f /opt/TurboWarp/turbowarp-desktop; sleep 1
cp "$1" /home/tw/AETHERMON.sb3 && chown tw /home/tw/AETHERMON.sb3
pgrep Xvfb >/dev/null || (Xvfb :99 -screen 0 1280x900x24 >/dev/null 2>&1 &); sleep 1
su tw -c 'DISPLAY=:99 /opt/TurboWarp/turbowarp-desktop --remote-debugging-port=9222 --ignore-gpu-blocklist --use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader /home/tw/AETHERMON.sb3' >/dev/null 2>&1 &
for i in $(seq 40); do curl -s -m 2 localhost:9222/json | grep -q gui.html && break; sleep 1; done; sleep 4
true
