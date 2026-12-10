"""Trace each level's collision mask (opaque = solid) into simplified vector polygons.

Output: levels.json  { level: { "bounds": [x0, y0, x1, y1], "polys": [[x, y, x, y, ...], ...] } }
World units: x right, y up, origin at the costume's rotation centre (same space as PlX/PlY).
"""
import io
import json
import sys
import zipfile

import cv2
import numpy as np
from PIL import Image

LEVELS = ['mitis', 'house', 'lab', 'backroom', 'cave', 'cave2']
EPSILON = 0.9          # polygon simplification tolerance, in world units
MIN_AREA = 6.0         # drop specks smaller than this (world units squared)


def trace(mask, res, rcx, rcy):
    solid = (mask > 127).astype(np.uint8)
    contours, _ = cv2.findContours(solid, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    polys = []
    for c in contours:
        if cv2.contourArea(c) / (res * res) < MIN_AREA:
            continue
        approx = cv2.approxPolyDP(c, EPSILON * res, True).reshape(-1, 2)
        if len(approx) < 3:
            continue
        flat = []
        for px, py in approx:
            # pixel corners: contour points sit on pixel centres, so offset by half a pixel outward is negligible
            flat += [round((px + 0.5 - rcx) / res, 1), round((rcy - py - 0.5) / res, 1)]
        polys.append(flat)
    return polys


def main(sb3, out, overrides=None):
    """overrides: {level: (png_path, (centre_x, centre_y))} for collision masks generated outside the project"""
    z = zipfile.ZipFile(sb3)
    project = json.loads(z.read('project.json'))
    world = next(t for t in project['targets'] if t['name'] == 'Map')
    costumes = {c['name']: c for c in world['costumes']}
    data = {}
    for name in LEVELS:
        c = costumes[name]
        res = c.get('bitmapResolution', 1)
        rcx, rcy = c['rotationCenterX'] * res, c['rotationCenterY'] * res
        if overrides and name in overrides:
            path, (rcx, rcy) = overrides[name]
            img = Image.open(path).convert('RGBA')
        else:
            img = Image.open(io.BytesIO(z.read(c['md5ext']))).convert('RGBA')
        alpha = np.asarray(img)[:, :, 3]
        h, w = alpha.shape
        polys = trace(alpha, res, rcx, rcy)
        bounds = [round(-rcx / res, 1), round((rcy - h) / res, 1), round((w - rcx) / res, 1), round(rcy / res, 1)]
        data[name] = {'bounds': bounds, 'polys': polys}
        print(f'{name:9} {w}x{h}px res{res}  polygons {len(polys):4}  vertices {sum(len(p) // 2 for p in polys):6}  bounds {bounds}')
    json.dump(data, open(out, 'w'), separators=(',', ':'))
    print('wrote', out, len(open(out).read()) // 1024, 'KB')


if __name__ == '__main__':
    # optional third argument: the generated world folder (tools/world_art.py) whose world.png replaces 'mitis'
    extra = {'mitis': (sys.argv[3] + '/world.png', (4480, 1677))} if len(sys.argv) > 3 else None
    main(sys.argv[1], sys.argv[2], extra)
