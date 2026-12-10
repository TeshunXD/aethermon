"""Paint the merged Route 1 + Mitis Town world (floor, canopy roof, collision) at 1 px per world unit.

Route 1 is drawn in Mitis Town's own style so the two read as one place:
  * the road uses the town road's exact width and colour bands (77 units across),
  * the grass uses the town's grass colour,
  * trees are single round canopies with a clover highlight plus spiky pines, the same size as the
    town's, placed with a minimum spacing (no stacked circles) and kept clear of the town's border.
The town itself is pasted in from the game's TownHD / TownRoofHD art and its original collision.

usage: world_art.py <base.sb3> <out_dir>
"""
import io
import json
import math
import os
import random
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

Image.MAX_IMAGE_PIXELS = None

W, H = 5280, 2400
MX0, MY0 = 3680, 1177                     # Mitis Town's top-left corner (its area is 1600 x 1000)
MX1, MY1 = MX0 + 1600, MY0 + 1000
OX, OY = MX0 + 800, MY0 + 500             # world origin = town centre
S = 1.5                                   # supersampling while painting
POPB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts', 'Poppins-Bold.ttf')

# Town road bands (measured from the town art): outer verge, mid band, surface.
ROAD = [(77, (153, 118, 80)), (63, (190, 154, 106)), (53, (202, 168, 120))]
SIDE_ROAD = [(56, (153, 118, 80)), (44, (190, 154, 106)), (36, (202, 168, 120))]
GRASS = (78, 140, 58)                       # the town's open-grass colour
TUFT = (64, 128, 50)
TUFT_LIGHT = (100, 168, 74)
BLEND = 32                                  # units of grass cross-fade inside the town's west edge
SHADOW = (14, 44, 20)

GREENS = [(40, 114, 50), (42, 120, 53), (45, 127, 69), (34, 108, 56)]   # sampled from the town's canopies
AUTUMN = [(204, 64, 56), (230, 146, 50), (236, 194, 70), (194, 90, 48)]
PINE = ((30, 98, 58), (48, 124, 72))


def U(v):
    return int(round(v * S))


def noise(w, h, cell, seed):
    rng = np.random.RandomState(seed)
    small = rng.rand(h // cell + 3, w // cell + 3).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8)).resize((w + cell * 2, h + cell * 2), Image.BICUBIC)
    return np.asarray(im.crop((0, 0, w, h))).astype(np.float32) / 255.0


# ---------------------------------------------------------------- route layout (unchanged from the game's map)
P = [(3680, 1700), (2700, 1700), (2300, 1560), (1500, 1560), (1150, 1300), (1150, 900), (1500, 620), (2400, 620),
     (2800, 420), (3300, 420), (3500, 200), (3500, 0)]


def chaikin(pts, n=3):
    for _ in range(n):
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            out += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
        out.append(pts[-1])
        pts = out
    return pts


def dense(pts, step=6):
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(n):
            out.append((x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n))
    out.append(pts[-1])
    return out


DP = dense([(MX0 + 30, 1700)] + chaikin(P, 3))
DPA = np.array(DP)
SIDE = [(2900, 1700), (2900, 2180)]
DSIDE = np.array(dense(SIDE))
BRIAR = (2900, 1960)
SEEDS = [[(3120, 1810, 70), (3240, 1840, 84), (3365, 1806, 62)], [(2440, 1452, 66), (2552, 1474, 58)],
         [(1022, 1010, 58), (1004, 1120, 68), (1036, 1226, 54)], [(1286, 820, 56), (1316, 930, 52)],
         [(1960, 508, 58), (2070, 486, 70), (2190, 506, 58)], [(3070, 508, 54), (3180, 526, 64)]]
TRAINERS = [(2000, 1486), (1752, 694), (3000, 346)]
GUARD = (3500, 70)
SIGNS = [(3392, 160, 'CHESHMA TOWN', 86), (2790, 1748, 'BRIARS', 52)]


def dist_path(x, y):
    return float(np.min(np.hypot(DPA[:, 0] - x, DPA[:, 1] - y)))


def dist_side(x, y):
    return float(np.min(np.hypot(DSIDE[:, 0] - x, DSIDE[:, 1] - y)))


def grass_circles():
    out = []
    for patch in SEEDS:
        for (cx, cy, r) in patch:
            for _ in range(80):
                if dist_path(cx, cy) >= r + 50:
                    break
                i = int(np.argmin(np.hypot(DPA[:, 0] - cx, DPA[:, 1] - cy)))
                px, py = DP[i]
                vx, vy = cx - px, cy - py
                length = math.hypot(vx, vy) or 1
                cx, cy = cx + vx / length * 4, cy + vy / length * 4
            out.append((round(cx), round(cy), r))
    return out


CIRC = grass_circles()


def in_grass(x, y, m=0):
    return any(math.hypot(x - cx, y - cy) < r + m for cx, cy, r in CIRC)


def near_town(x, y, pad):
    return MX0 - pad < x < MX1 + pad and MY0 - pad < y < MY1 + pad


# ---------------------------------------------------------------- tree art
def round_tree(radius, color, rng, k=4):
    """Town-style canopy: one outlined circle, darker rim, clover highlight to the upper left."""
    size = int(radius * 2 + 6)
    im = Image.new('RGBA', (size * k, size * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size * k / 2
    r = radius * k
    rim = tuple(int(v * 0.62) for v in color)
    d.ellipse([c - r, c - r, c + r, c + r], fill=rim + (255,))
    d.ellipse([c - r * 0.9, c - r * 0.9, c + r * 0.9, c + r * 0.9], fill=color + (255,))
    light = tuple(min(255, int(v * 1.22 + 14)) for v in color)
    hx, hy = c - r * 0.22, c - r * 0.18
    for ang in (0.2, 2.3, 4.3):
        a = ang + rng.uniform(-0.3, 0.3)
        bx, by, br = hx + math.cos(a) * r * 0.2, hy + math.sin(a) * r * 0.2, r * rng.uniform(0.2, 0.26)
        d.ellipse([bx - br, by - br, bx + br, by + br], fill=light + (235,))
    return im.resize((int(size * S), int(size * S)), Image.LANCZOS)


def pine(radius, rng, k=4, points=9):
    size = int(radius * 2 + 6)
    im = Image.new('RGBA', (size * k, size * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size * k / 2
    turn = rng.uniform(0, math.pi)

    def star(rad, inner, color):
        pts = []
        for i in range(points * 2):
            rr = rad if i % 2 == 0 else rad * inner
            a = turn + i * math.pi / points
            pts.append((c + math.cos(a) * rr, c + math.sin(a) * rr))
        d.polygon(pts, fill=color + (255,))

    star(radius * k, 0.62, tuple(int(v * 0.65) for v in PINE[0]))
    star(radius * k * 0.86, 0.62, PINE[0])
    star(radius * k * 0.45, 0.6, PINE[1])
    return im.resize((int(size * S), int(size * S)), Image.LANCZOS)


def route_free():
    """Where the player can walk on Route 1: the road corridor, side trail, meadows and trainer spots."""
    free = Image.new('L', (W, H), 0)
    fd = ImageDraw.Draw(free)

    def fthick(pts, wdt):
        fd.line([(x, y) for x, y in pts], fill=255, width=int(wdt), joint='curve')
        for x, y in pts[::2]:
            fd.ellipse([x - wdt / 2, y - wdt / 2, x + wdt / 2, y + wdt / 2], fill=255)

    fthick(DP, 236)
    fthick(dense(SIDE), 104)
    for (cx, cy, r) in CIRC:
        fd.ellipse([cx - r - 20, cy - r - 20, cx + r + 20, cy + r + 20], fill=255)
    for (tx, ty) in TRAINERS:
        fd.ellipse([tx - 50, ty - 50, tx + 50, ty + 50], fill=255)
    return free


# What the camera can show (engine: stage 640 x 480 at 140 %, look-ahead 22, clamped to the map).
VIEW_HALF_W = 320 / 1.4
VIEW_HALF_H = 240 / 1.4
LOOKAHEAD = 22
SIGHT_MARGIN = 30           # keep trees whose canopy pokes into view
SIGHT_STEP = 4              # mask resolution (world units per cell)


def sight_mask(town_walkable):
    """Boolean grid (H/SIGHT_STEP x W/SIGHT_STEP): True where any camera position the player can cause shows."""
    import cv2
    k = SIGHT_STEP
    walk = np.asarray(route_free().resize((W // k, H // k), Image.BILINEAR)) > 0
    tw = np.asarray(town_walkable.resize((1600 // k, 1000 // k), Image.BILINEAR)) > 127
    walk[MY0 // k:MY0 // k + tw.shape[0], MX0 // k:MX0 // k + tw.shape[1]] |= tw
    la = int(LOOKAHEAD / k) * 2 + 1
    centres = cv2.dilate(walk.astype(np.uint8), np.ones((la, la), np.uint8)) > 0
    # the camera is clamped inside the map, so positions near an edge are pushed inward
    hw, hh = int(VIEW_HALF_W / k), int(VIEW_HALF_H / k)
    gh, gw = centres.shape
    clamped = centres.copy()
    clamped[:hh, :] = False
    clamped[gh - hh:, :] = False
    clamped[:, :hw] = False
    clamped[:, gw - hw:] = False
    clamped[hh, :] |= centres[:hh + 1, :].any(0)
    clamped[gh - hh - 1, :] |= centres[gh - hh - 1:, :].any(0)
    clamped[:, hw] |= centres[:, :hw + 1].any(1)
    clamped[:, gw - hw - 1] |= centres[:, gw - hw - 1:].any(1)
    clamped[hh:gh - hh, hw:gw - hw] |= centres[hh:gh - hh, hw:gw - hw]
    m = int(SIGHT_MARGIN / k)
    kernel = np.ones((2 * (hh + m) + 1, 2 * (hw + m) + 1), np.uint8)
    return cv2.dilate(clamped.astype(np.uint8), kernel) > 0


def place_trees(rng, visible=None):
    """Even forest: jittered candidates, accepted only with clear space around them."""
    cell = 26
    grid = {}
    trees = []

    def fits(x, y, r):
        gx, gy = int(x // cell), int(y // cell)
        for i in range(gx - 3, gx + 4):
            for j in range(gy - 3, gy + 4):
                for (tx, ty, tr) in grid.get((i, j), ()):
                    if math.hypot(x - tx, y - ty) < (r + tr) * 0.74:
                        return False
        return True

    cands = [(x + rng.uniform(-8, 8), y + rng.uniform(-8, 8)) for x in range(-10, W + 20, 18) for y in range(-10, H + 20, 18)]
    rng.shuffle(cands)
    for (x, y) in cands:
        r = rng.uniform(16, 27)
        if visible is not None:
            gx, gy = int(x // SIGHT_STEP), int(y // SIGHT_STEP)
            if not (0 <= gy < visible.shape[0] and 0 <= gx < visible.shape[1]) or not visible[gy, gx]:
                continue
        if near_town(x, y, r + 2):
            continue
        edge = 98 + rng.uniform(0, 26)                       # ragged forest edge along the road
        near = min(1.0, max(0.0, (x - (MX0 - 260)) / 260))    # by the town the trees come closer, like the town's own
        near = near * near * (3 - 2 * near)
        edge = edge * (1 - near) + (70 + rng.uniform(0, 12)) * near
        if dist_path(x, y) < edge or (dist_side(x, y) < 66 and y < BRIAR[1] + 40):
            continue
        if in_grass(x, y, r + 18):
            continue
        if any(math.hypot(x - tx, y - ty) < 62 for tx, ty in TRAINERS) or math.hypot(x - GUARD[0], y - GUARD[1]) < 90:
            continue
        if any(math.hypot(x - sx, (y - sy) * 1.3) < 80 for sx, sy, _, _ in SIGNS) or math.hypot(x - BRIAR[0], y - BRIAR[1]) < 70:
            continue
        if not fits(x, y, r):
            continue
        trees.append((x, y, r))
        grid.setdefault((int(x // cell), int(y // cell)), []).append((x, y, r))
    return trees


class Groves:
    """Low-frequency fields so autumn colour comes in groves of one hue, not scattered per tree."""
    def __init__(self, seed=8, cell=340):
        r = np.random.RandomState(seed)
        self.cell = cell
        self.amount = r.rand(H // cell + 3, W // cell + 3)
        self.hue = r.randint(0, len(AUTUMN), (H // cell + 3, W // cell + 3))

    def _sample(self, grid, x, y):
        gx, gy = x / self.cell, y / self.cell
        i, j = int(gx), int(gy)
        fx, fy = gx - i, gy - j
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        top = grid[j, i] * (1 - fx) + grid[j, i + 1] * fx
        bottom = grid[j + 1, i] * (1 - fx) + grid[j + 1, i + 1] * fx
        return top * (1 - fy) + bottom * fy

    def kind(self, x, y, rng):
        if rng.random() < 0.2:
            return 'pine', None
        toward_town = min(1.0, max(0.0, (x - 600) / (MX0 - 600)))
        threshold = 0.6 + 0.3 * toward_town                    # fewer, smaller groves near the green town
        f = (self._sample(self.amount, max(0, x), max(0, y)) - threshold + 0.1) / 0.24
        f = min(1.0, max(0.0, f))
        if rng.random() < 0.05 + 0.7 * f * f * (3 - 2 * f):      # soft grove edges plus a light scatter
            hue = self.hue[int(max(0, y) / self.cell + 0.5), int(max(0, x) / self.cell + 0.5)]
            return 'round', AUTUMN[hue]
        return 'round', rng.choice(GREENS)


# ---------------------------------------------------------------- painting
def paint(base_sb3):
    rng = random.Random(19)
    w, h = U(W), U(H)
    n = noise(w // 6, h // 6, 24, 3) * 0.6 + noise(w // 6, h // 6, 6, 5) * 0.4
    shade = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32) / 255
    fa = np.empty((h, w, 3), np.uint8)
    for r0 in range(0, h, 600):
        m = (0.95 + 0.09 * shade[r0:r0 + 600])[..., None]
        fa[r0:r0 + 600] = np.clip(np.array(GRASS, np.float32) * m, 0, 255).astype(np.uint8)
    floor = Image.fromarray(fa)
    del fa, shade, n
    d = ImageDraw.Draw(floor)
    for _ in range(26000):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        if near_town(x, y, 0):
            continue
        d.line([U(x), U(y), U(x + rng.uniform(-2, 2)), U(y - rng.uniform(3, 7))], fill=TUFT if rng.random() < 0.6 else TUFT_LIGHT, width=U(1))

    def thick(pts, wdt, col):
        d.line([(U(x), U(y)) for x, y in pts], fill=col, width=U(wdt), joint='curve')
        rr = wdt / 2
        for x, y in pts[::3]:
            d.ellipse([U(x - rr), U(y - rr), U(x + rr), U(y + rr)], fill=col)

    for wdt, col in SIDE_ROAD:
        thick(SIDE, wdt, col)
    for wdt, col in ROAD:
        thick(DP, wdt, col)
    for _ in range(2600):
        px, py = rng.choice(DP)
        px += rng.uniform(-22, 22)
        py += rng.uniform(-22, 22)
        r = rng.uniform(1, 2.6)
        d.ellipse([U(px - r), U(py - r * .7), U(px + r), U(py + r * .7)], fill=rng.choice([(184, 150, 105), (220, 188, 139)]))

    # tall grass meadows
    gm = Image.new('L', (w, h), 0)
    gd = ImageDraw.Draw(gm)
    for (cx, cy, r) in CIRC:
        gd.polygon([(U(cx + r * (0.92 + 0.12 * rng.random()) * math.cos(k / 36 * 6.283)),
                     U(cy + r * (0.92 + 0.12 * rng.random()) * 0.86 * math.sin(k / 36 * 6.283))) for k in range(36)], fill=255)
    floor.paste((38, 96, 46), (0, 0), gm.filter(ImageFilter.MaxFilter(9)))
    floor.paste((58, 128, 60), (0, 0), gm)
    gma = np.asarray(gm)
    for (cx, cy, r) in CIRC:
        for _ in range(int(r * r / 9)):
            a = rng.uniform(0, 6.283)
            rr = r * math.sqrt(rng.random()) * 0.95
            x, y = cx + rr * math.cos(a), cy + rr * 0.86 * math.sin(a)
            if gma[min(h - 1, U(y)), min(w - 1, U(x))] == 0:
                continue
            for k in (-3, 0, 3):
                d.polygon([(U(x + k - 2), U(y)), (U(x + k + rng.uniform(-2, 2)), U(y - rng.uniform(9, 14))), (U(x + k + 2), U(y))],
                          fill=rng.choice([(74, 156, 68), (92, 176, 78), (60, 136, 60)]))
    del gma, gm

    # flower patches and the briar clump
    for _ in range(80):
        cx, cy = rng.uniform(80, MX0 - 40), rng.uniform(80, H - 80)
        if dist_path(cx, cy) < 70 or in_grass(cx, cy, 24):
            continue
        for _ in range(24):
            x, y = cx + rng.gauss(0, 14), cy + rng.gauss(0, 9)
            r = rng.uniform(1.6, 2.6)
            d.ellipse([U(x - r), U(y - r), U(x + r), U(y + r)], fill=rng.choice([(255, 236, 120), (255, 150, 170), (255, 255, 255), (250, 120, 70)]))
    for _ in range(34):
        bx, by = BRIAR[0] + rng.uniform(-58, 58), BRIAR[1] + rng.uniform(-16, 16)
        d.ellipse([U(bx - 15), U(by - 11), U(bx + 15), U(by + 11)], fill=(92, 60, 70), outline=(50, 30, 40), width=U(1.4))
        for _ in range(5):
            a = rng.uniform(0, 6.28)
            d.line([U(bx), U(by), U(bx + 17 * math.cos(a)), U(by + 12 * math.sin(a))], fill=(140, 96, 100), width=U(1.2))

    # gate and signs
    gx = GUARD[0]
    d.rectangle([U(gx - 70), U(0), U(gx + 70), U(18)], fill=(206, 206, 216), outline=(90, 96, 110), width=U(2))
    for px in (gx - 70, gx + 60):
        d.rectangle([U(px), U(0), U(px + 10), U(46)], fill=(170, 172, 184), outline=(80, 86, 100), width=U(1.6))
    for k in range(8):
        d.line([U(gx - 60 + k * 17), U(10), U(gx - 60 + k * 17), U(44)], fill=(90, 96, 112), width=U(2))
    d.line([U(gx - 62), U(26), U(gx + 62), U(26)], fill=(90, 96, 112), width=U(3))
    font = ImageFont.truetype(POPB, U(9))
    for (x, y, text, wdt) in SIGNS:
        d.rectangle([U(x - 2), U(y), U(x + 2), U(y + 18)], fill=(110, 76, 48))
        d.rounded_rectangle([U(x - wdt / 2), U(y - 18), U(x + wdt / 2), U(y)], radius=U(3), fill=(176, 130, 82), outline=(90, 60, 38), width=U(1.6))
        d.text((U(x), U(y - 9)), text, font=font, fill=(60, 36, 20), anchor='mm')

    # trees: soft shadows on the floor, canopies on the roof
    z = zipfile.ZipFile(base_sb3)
    project = json.loads(z.read('project.json'))
    t = {x['name']: x for x in project['targets']}
    old_collision = next(c for c in t['Map']['costumes'] if c['name'] == 'mitis')
    town_coll = Image.open(io.BytesIO(z.read(old_collision['md5ext']))).getchannel('A').crop((MX0, MY0, MX1, MY1))
    visible = sight_mask(Image.eval(town_coll, lambda v: 255 - v))
    trees = sorted(place_trees(rng, visible), key=lambda t: t[1])
    shadows = Image.new('L', (w, h), 0)
    sd = ImageDraw.Draw(shadows)
    roof = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    groves = Groves()
    for (x, y, r) in trees:
        sd.ellipse([U(x - r * 0.95 + 5), U(y - r * 0.55 + 7), U(x + r * 0.95 + 5), U(y + r * 0.75 + 7)], fill=88)
        kind, color = groves.kind(x, y, rng)
        patch = pine(r, rng) if kind == 'pine' else round_tree(r, color, rng)
        roof.alpha_composite(patch, (U(x) - patch.width // 2, U(y) - patch.height // 2))
    floor.paste(SHADOW, (0, 0), shadows.filter(ImageFilter.GaussianBlur(U(6))))
    del shadows

    # ---------------------------------------------------------------- collision
    free = route_free()
    coll = Image.eval(free, lambda v: 255 - v)
    cd = ImageDraw.Draw(coll)
    cd.rectangle([0, 0, W, 10], fill=255)
    cd.rectangle([0, H - 10, W, H], fill=255)
    cd.rectangle([0, 0, 10, H], fill=255)
    cd.rectangle([GUARD[0] - 72, 0, GUARD[0] + 72, 40], fill=255)
    cd.rectangle([BRIAR[0] - 70, BRIAR[1] - 24, BRIAR[0] + 70, BRIAR[1] + 24], fill=255)
    for (x, y, _, _) in SIGNS:
        cd.rectangle([x - 16, y - 6, x + 16, y + 14], fill=255)
    trunks = 0
    for (x, y, r) in trees:                                   # trees standing on open ground block their trunk
        if 0 <= x < W and 0 <= y < H and free.getpixel((int(x), int(y))) > 0:
            cd.ellipse([x - 7, y - 5, x + 7, y + 7], fill=255)
            trunks += 1

    # ---------------------------------------------------------------- reduce and paste the town
    floor = floor.resize((W, H), Image.LANCZOS)
    roof = roof.resize((W, H), Image.LANCZOS)
    town_floor = Image.open(io.BytesIO(z.read(t['TownHD']['costumes'][0]['md5ext']))).convert('RGB').resize((1600, 1000), Image.LANCZOS)
    town_roof = Image.open(io.BytesIO(z.read(t['TownRoofHD']['costumes'][0]['md5ext']))).convert('RGBA').resize((1600, 1000), Image.LANCZOS)
    # cross-fade grass and road over the first BLEND units of the town's west edge (fences and signs stay
    # crisp), and record the same weights so the sharp town overlay fades in at the same place
    route_under = np.asarray(floor.crop((MX0, MY0, MX1, MY1))).astype(np.float32)
    town_px = np.asarray(town_floor).astype(np.float32)
    green = (town_px[..., 1] > town_px[..., 0] + 18) & (town_px[..., 1] > town_px[..., 2] + 18)
    ramp = np.clip((np.arange(1600) + 0.5) / BLEND, 0, 1)
    ramp = ramp * ramp * (3 - 2 * ramp)
    road_rows = (np.abs(np.arange(1000) - (1700 - MY0)) <= 38)[:, None]
    weight = np.where(green | road_rows, ramp[None, :], 1.0)
    weight = np.asarray(Image.fromarray((weight * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255
    blended = route_under * (1 - weight[..., None]) + town_px * weight[..., None]
    town_alpha = Image.fromarray((weight * 255).astype(np.uint8))
    floor.paste(Image.fromarray(blended.astype(np.uint8)), (MX0, MY0))
    roof.paste((0, 0, 0, 0), (MX0, MY0, MX1, MY1))
    roof.alpha_composite(town_roof, (MX0, MY0))
    coll.paste(town_coll, (MX0, MY0))
    ImageDraw.Draw(coll).rectangle([MX0 - 20, 1660, MX0 + 40, 1740], fill=0)

    cover = Image.new('L', (1600, 1000), 0)
    plan = finish_cut_town_trees(town_roof, rng)
    edge_shadows = Image.new('L', (W, H), 0)
    esd = ImageDraw.Draw(edge_shadows)
    for (x, y, r, colour) in plan:
        if not (x < MX0 + 2 or y < MY0 + 2 or y > MY1 - 3):
            continue
        esd.ellipse([x - r * 0.95 + 5, y - r * 0.55 + 7, x + r * 0.95 + 5, y + r * 0.75 + 7], fill=88)
    edge_shadows = edge_shadows.filter(ImageFilter.GaussianBlur(6))
    outside = Image.new('L', (W, H), 255)
    ImageDraw.Draw(outside).rectangle([MX0, MY0, MX1 - 1, MY1 - 1], fill=0)          # town floor already has its shadows
    floor.paste(SHADOW, (0, 0), Image.fromarray(np.minimum(np.asarray(edge_shadows), np.asarray(outside))))
    for (x, y, r, colour) in plan:
        patch = round_tree(r, colour, rng)
        small = patch.resize((int(patch.width / S), int(patch.height / S)), Image.LANCZOS)
        at = (int(x - small.width / 2), int(y - small.height / 2))
        roof.alpha_composite(small, at)
        cover.paste(255, (at[0] - MX0, at[1] - MY0), small.getchannel('A').point(lambda v: 255 if v > 8 else 0))
    return floor, roof, coll, cover, town_alpha, {'visible_share': round(float(visible.mean()), 3), 'trees': len(trees), 'trunk_blockers': trunks, 'town_edge_trees': len(plan)}


def finish_cut_town_trees(town_roof, rng):
    """The town picture cuts some of its own trees at its west, top and bottom edges. Find every run of
    canopy touching those edges and plan a whole tree of the same colour centred on the edge over it."""
    a = np.asarray(town_roof).astype(np.int32)
    solid = a[..., 3] > 128
    plan = []

    def runs(mask):
        out, start = [], None
        for i, v in enumerate(list(mask) + [False]):
            if v and start is None:
                start = i
            elif not v and start is not None:
                if i - start >= 4:
                    out.append((start, i))
                start = None
        return out

    edges = [('west', solid[:, 0], lambda k: (0, k), lambda k: a[k, 0:3])]
    edges += [('top', solid[0, :], lambda k: (k, 0), lambda k: a[0:3, k]),
              ('bottom', solid[-1, :], lambda k: (k, a.shape[0] - 1), lambda k: a[-3:, k])]
    for name, mask, at, sample in edges:
        for (s0, s1) in runs(mask):
            chord = s1 - s0
            pieces = max(1, int(round(chord / 52)))
            for p in range(pieces):
                c0 = s0 + chord * p / pieces
                c1 = s0 + chord * (p + 1) / pieces
                mid = int((c0 + c1) / 2)
                px = [sample(k) for k in range(int(c0), int(c1))]
                px = np.concatenate([q.reshape(-1, 4) for q in px])
                px = px[px[:, 3] > 200][:, :3]
                bright = px[px.sum(1) > np.percentile(px.sum(1), 40)] if len(px) else px
                colour = tuple(int(v) for v in np.median(bright, 0)) if len(bright) else GREENS[0]
                lx, ly = at(mid)
                plan.append((MX0 + lx, MY0 + ly, max(16.0, (c1 - c0) / 2 + 4), colour))
    return plan


def main(base_sb3, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    floor, roof, coll, cover, town_alpha, stats = paint(base_sb3)
    cover.save(os.path.join(out_dir, 'town_cover.png'))
    town_alpha.save(os.path.join(out_dir, 'town_floor_alpha.png'))
    floor.save(os.path.join(out_dir, 'world_floor.jpg'), quality=90, subsampling=0)
    roof.save(os.path.join(out_dir, 'world_roof.png'), optimize=True)
    white = Image.new('L', (W, H), 255)
    Image.merge('RGBA', (white, white, white, coll)).save(os.path.join(out_dir, 'world.png'), optimize=True)
    preview = floor.convert('RGBA')
    preview.alpha_composite(roof)
    preview.convert('RGB').save(os.path.join(out_dir, '_preview_full.jpg'), quality=88)
    print('world art:', stats)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
