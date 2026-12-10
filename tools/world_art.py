"""Paint Route 1 + Mitis Town as one pixel-art world (rules: docs/STYLE.md, "Overworld").

The world is 5280 x 2400 units. It is painted on an art grid of 2 units per art pixel (2640 x 1200)
with the 32-colour master palette only, and shipped at that size (bitmap resolution 1/2), so the GPU
texture holds each art pixel once.

How it is built:
  1. A material map (grass, dirt road, asphalt, water, waterfall, cliff, plaza, paving, bridge, tall
     grass) covers the whole world. Route 1's road and meadows come from the route layout below;
     the town's materials are read from the layout of the game's original town picture
     (base.sb3 TownHD), so roads, river and cliffs stay where the town's collision expects them.
  2. One renderer textures each material the same way everywhere, so Route 1 and the town meet
     without a seam.
  3. Houses, fences, the lab and props are drawn from the town's collision shapes, so walls match
     what blocks the player exactly.
  4. Trees go on the roof layer, only where the camera can see them; each one is drawn from its own
     random lumps, so no two are alike.
The collision mask is built exactly as before (route corridor, signs, briars, gate, tree trunks, the
town's own mask); tools/route1_trees.json fixes the Route 1 tree positions it depends on.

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
from PIL import Image, ImageDraw
from scipy import ndimage

from palette import C, RAMPS

Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__))

W, H = 5280, 2400
G = 2                                     # world units per art pixel
AW, AH = W // G, H // G
MX0, MY0 = 3680, 1177                     # Mitis Town's top-left corner (its area is 1600 x 1000)
MX1, MY1 = MX0 + 1600, MY0 + 1000

# ---------------------------------------------------------------- palette as indices (the canvas is an 'L' image of indices)
NAMES = list(C)
IDX = {n: i for i, n in enumerate(NAMES)}
CLEAR = 255                               # transparent, roof layer only
LUT = np.zeros((256, 4), np.uint8)
for n, i in IDX.items():
    LUT[i] = C[n]


def down(name, steps=1):
    """One step darker on the colour's ramp (used for shade and cast shadows)."""
    for ramp in RAMPS.values():
        names = [n for n, _ in ramp]
        if name in names:
            return names[min(len(names) - 1, names.index(name) + steps)]
    return name


SHADOW_LUT = np.arange(256, dtype=np.uint8)
for n, i in IDX.items():
    SHADOW_LUT[i] = IDX[down(n)]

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


def visible_at(visible, x, y):
    gx, gy = int(x // SIGHT_STEP), int(y // SIGHT_STEP)
    return 0 <= gy < visible.shape[0] and 0 <= gx < visible.shape[1] and visible[gy, gx]


# ---------------------------------------------------------------- the town's layout, read from the original picture
GRASS, DIRT, ASPH, DASH, WATER, FALL, CLIFF, PLAZA, PATH, BRIDGE, MEADOW, FLOWER = range(12)


def town_materials(town_rgb):
    """Material label per town unit (1600 x 1000) from the colours of the original town picture."""
    a = town_rgb.astype(np.int32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lab = np.full(r.shape, GRASS, np.uint8)
    grey = (abs(r - g) < 14) & (abs(g - b) < 18)
    lab[grey & (r > 45) & (r < 90)] = ASPH
    lab[(r > 200) & (g > 190) & (b < 175) & (r - b > 40)] = DASH
    lab[(r > 150) & (r > g) & (g > b) & (r - b > 45) & (g > 110)] = DIRT
    lab[(r > 150) & (r - b < 40) & (r - b > 5) & (g > 140) & ~grey] = PATH
    # the lab plaza: big light-grey/blue-grey paving (thin white outlines and kerbs are not plaza)
    pale = (r > 165) & (abs(r - g) < 18) & (b >= r - 4) & (b - r < 34)
    lab[ndimage.binary_opening(pale, structure=np.ones((11, 11)))] = PLAZA
    water = (b > 150) & (b > r + 60) & (b > g + 15)
    # small blue specks are the flower bed under the lab sign, not water
    cc, n = ndimage.label(water)
    size = ndimage.sum(water, cc, range(1, n + 1))
    specks = np.isin(cc, 1 + np.where(size < 400)[0]) & water
    lab[water & ~specks] = WATER
    lab[ndimage.binary_dilation(specks, structure=np.ones((3, 3))) & (lab == GRASS)] = FLOWER
    lab[(b > 200) & (r > 150) & (b >= g) & (g > r)] = FALL
    brown = (r > g + 12) & (g > b) & (r < 165) & (r > 70)
    # cliffs are the big brown areas; thin brown things (fences, posts) are not
    big = ndimage.binary_opening(brown, structure=np.ones((9, 9)))
    lab[ndimage.binary_dilation(big, structure=np.ones((5, 5))) & brown] = CLIFF
    lab[ndimage.binary_closing(lab == CLIFF, structure=np.ones((7, 7)))] = CLIFF
    # the dig-site sand bowl: its shaded half is as brown as the cliff, so take back everything
    # brown inside the filled outline of the lit sand
    sand = ndimage.binary_opening(lab == DIRT, structure=np.ones((5, 5)))
    cc, n = ndimage.label(sand)
    low = [k + 1 for k in range(n) if np.where(cc == k + 1)[0].mean() > r.shape[0] * 0.75]
    if low:
        bowl = cc == max(low, key=lambda k: (cc == k).sum())
        hull = ndimage.binary_fill_holes(ndimage.binary_closing(bowl, structure=np.ones((31, 31))))
        lab[hull & ((lab == CLIFF) | brown)] = DIRT
    # grass shut inside the cliff is the original's sign box and cave glow: cliff face there
    lab[ndimage.binary_fill_holes(lab == CLIFF) & (lab == GRASS)] = CLIFF
    return lab


def bridge_box(town_rgb):
    """The plank bridge: the bright brown block where the dirt road meets the asphalt."""
    a = town_rgb.astype(np.int32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    planks = (abs(r - 0x98) < 24) & (abs(g - 0x67) < 22) & (abs(b - 0x38) < 22)
    planks[:, :150] = False
    planks[:, 360:] = False
    planks[:420] = False
    planks[620:] = False
    ys, xs = np.where(ndimage.binary_opening(planks, structure=np.ones((5, 5))))
    return xs.min(), ys.min(), xs.max(), ys.max()


# ---------------------------------------------------------------- pixel font (signs)
FONT = {
    'A': ['010', '101', '111', '101', '101'], 'B': ['110', '101', '110', '101', '110'], 'C': ['011', '100', '100', '100', '011'],
    'D': ['110', '101', '101', '101', '110'], 'E': ['111', '100', '110', '100', '111'], 'G': ['011', '100', '101', '101', '011'],
    'H': ['101', '101', '111', '101', '101'], 'I': ['111', '010', '010', '010', '111'], 'L': ['100', '100', '100', '100', '111'],
    'M': ['10001', '11011', '10101', '10001', '10001'], 'N': ['1001', '1101', '1011', '1001', '1001'],
    'O': ['010', '101', '101', '101', '010'], 'R': ['110', '101', '110', '101', '101'], 'S': ['011', '100', '010', '001', '110'],
    'T': ['111', '010', '010', '010', '010'], 'U': ['101', '101', '101', '101', '111'], 'W': ['10001', '10001', '10101', '11011', '10001'],
    'Y': ['101', '101', '010', '010', '010'], 'F': ['111', '100', '110', '100', '100'], 'P': ['110', '101', '110', '100', '100'],
    '1': ['010', '110', '010', '010', '111'], ' ': ['00', '00', '00', '00', '00'],
}


def text_width(text):
    return sum(len(FONT[c][0]) + 1 for c in text) - 1


def draw_text(d, x, y, text, colour):
    for c in text:
        for j, row in enumerate(FONT[c]):
            for i, bit in enumerate(row):
                if bit == '1':
                    d.point((x + i, y + j), fill=IDX[colour])
        x += len(FONT[c][0]) + 1


# ---------------------------------------------------------------- helpers on index canvases
def outline_mask(mask):
    """4-neighbour ring just outside a boolean mask."""
    ring = np.zeros_like(mask)
    ring[1:, :] |= mask[:-1, :]
    ring[:-1, :] |= mask[1:, :]
    ring[:, 1:] |= mask[:, :-1]
    ring[:, :-1] |= mask[:, 1:]
    return ring & ~mask


def edge_in(mask):
    """Pixels of the mask that touch something outside it (4-neighbour)."""
    return mask & outline_mask(~mask)


class Sprite:
    """A small index canvas for a prop: draw parts, then outline it (the material's darkest colour)."""
    def __init__(self, w, h):
        self.im = Image.new('L', (w, h), CLEAR)
        self.d = ImageDraw.Draw(self.im)

    def a(self):
        return np.array(self.im)

    def outline(self, colour):
        a = self.a()
        ring = outline_mask(a != CLEAR)
        a[ring] = IDX[colour]
        self.im = Image.fromarray(a)
        self.d = ImageDraw.Draw(self.im)
        return self


def stamp(canvas, spr, x, y):
    """Paste a sprite (index image, CLEAR = transparent) into a canvas array at art (x, y)."""
    a = spr.a() if isinstance(spr, Sprite) else spr
    h, w = a.shape
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(canvas.shape[1], x + w), min(canvas.shape[0], y + h)
    if x1 <= x0 or y1 <= y0:
        return
    sub = a[y0 - y:y1 - y, x0 - x:x1 - x]
    view = canvas[y0:y1, x0:x1]
    view[sub != CLEAR] = sub[sub != CLEAR]


def shade_under(canvas, mask_img, x, y):
    """Cast a hard shadow: canvas pixels under the mask go one step down their ramp."""
    m = np.array(mask_img) > 0
    h, w = m.shape
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(canvas.shape[1], x + w), min(canvas.shape[0], y + h)
    if x1 <= x0 or y1 <= y0:
        return
    sub = m[y0 - y:y1 - y, x0 - x:x1 - x]
    view = canvas[y0:y1, x0:x1]
    view[sub] = SHADOW_LUT[view[sub]]


# ---------------------------------------------------------------- materials -> pixels
def render_ground(lab, rng):
    """Texture every material the same way everywhere (no seams between the route and the town)."""
    F = np.full(lab.shape, IDX['grass'], np.uint8)
    noise = rng.rand(*lab.shape)
    ys, xs = np.mgrid[0:lab.shape[0], 0:lab.shape[1]]

    # grass: flat, with small tufts (a moss V and, sometimes, a lime tip) scattered on a jittered grid
    g = lab == GRASS
    tuft = g & (noise < 0.022)
    tuft[:2] = tuft[-2:] = False
    tuft[:, :2] = tuft[:, -2:] = False
    ty, tx = np.where(tuft)
    for y, x in zip(ty, tx):
        F[y, x] = IDX['moss']
        F[y - 1, x - 1] = F[y - 1, x + 1] = IDX['moss'] if g[y - 1, x - 1] and g[y - 1, x + 1] else F[y - 1, x]
        if noise[y, x] < 0.006 and g[y - 2, x]:
            F[y - 2, x] = IDX['lime']
    # tall grass meadows: staggered rows of blades (lime tip, grass stem) over moss, a pine rim
    m = lab == MEADOW
    F[m] = IDX['moss']
    row = (ys % 4 == 0)
    tip = m & row & (((xs + (ys // 4) * 2) % 4) == 0)
    F[tip] = IDX['lime']
    F[np.roll(tip, 1, 0) & m] = IDX['grass']
    F[np.roll(tip, 1, 1) & m & ~tip] = IDX['grass']
    F[np.roll(tip, 2, 0) & m] = IDX['pine']
    F[edge_in(m)] = IDX['pine']

    # dirt road: ochre surface, pebbles in 2 px clusters (honey on top, tan under), a tan rim, moss outside
    d = (lab == DIRT)
    F[d] = IDX['ochre']
    peb = d & (noise > 0.992)
    F[peb] = IDX['honey']
    F[np.roll(peb, 1, 1) & d] = IDX['honey']
    F[np.roll(peb, 1, 0) & d & ~peb] = IDX['tan']
    F[np.roll(np.roll(peb, 1, 0), 1, 1) & d] = IDX['tan']
    rut = d & (noise < 0.006)
    F[rut | (np.roll(rut, 1, 1) & d) | (np.roll(rut, 2, 1) & d)] = IDX['tan']
    F[edge_in(d)] = IDX['tan']
    F[outline_mask(d) & (lab == GRASS)] = IDX['moss']

    # asphalt: slate, stone kerb on its edges, cream centre dashes where the town had them
    a = (lab == ASPH) | (lab == DASH)
    F[a] = IDX['slate']
    F[a & (noise < 0.015)] = IDX['iron']
    F[edge_in(a)] = IDX['stone']
    F[lab == DASH] = IDX['cream']

    # paving (house paths) and the lab plaza: tiles with grout lines
    pv = lab == PATH
    F[pv] = IDX['silver']
    F[pv & (((xs % 5) == 0) | ((ys + (xs // 5) * 2) % 5 == 0))] = IDX['stone']
    pl = lab == PLAZA
    F[pl] = IDX['silver']
    F[pl & (((xs % 8) == 0) | ((ys % 8) == 0))] = IDX['stone']
    F[edge_in(pv | pl)] = IDX['stone']
    # flower bed: grass with sky/cobalt blooms on a 3 px lattice
    fl = lab == FLOWER
    F[fl] = IDX['grass']
    bloom = fl & ((xs + (ys // 2) * 2) % 3 == 0) & (ys % 2 == 0)
    F[bloom] = IDX['sky']
    F[np.roll(bloom, -1, 0) & fl] = IDX['cobalt']

    # water: sea, short lagoon ripples, a few foam glints, an abyss bank line
    w = lab == WATER
    F[w] = IDX['sea']
    rip = w & (noise < 0.03)
    for k in range(1, 4):
        rip |= np.roll(rip, 1, 1) & w
    F[rip] = IDX['lagoon']
    F[w & (noise > 0.996)] = IDX['foam']
    F[edge_in(w)] = IDX['abyss']
    # waterfall: vertical stripes of white, mint and foam
    f = lab == FALL
    F[f] = IDX['mint']
    F[f & ((xs + (ys // 6)) % 5 == 0)] = IDX['white']
    F[f & ((xs + (ys // 4)) % 7 == 3)] = IDX['foam']

    # cliffs (terrain, no outline): earth face, long soot strata, lit tan top rim, soot foot
    c = lab == CLIFF
    F[c] = IDX['earth']
    wob = (np.sin(xs / 9.0 + (ys // 7)) * 1.5).astype(np.int32)
    strata = c & (((ys + wob) % 7) == 0)
    F[strata & (noise < 0.85)] = IDX['soot']
    F[c & (((ys + wob) % 7) == 1) & (noise < 0.25)] = IDX['wood']
    top = c & ~np.roll(c, 1, 0)
    F[top | (np.roll(top, 1, 0) & c)] = IDX['tan']
    foot = c & ~np.roll(c, -1, 0)
    F[foot] = IDX['soot']
    return F


def bridge_sprite(w, h):
    s = Sprite(w, h)
    s.d.rectangle([0, 0, w - 1, h - 1], fill=IDX['tan'])
    for x in range(2, w, 3):
        s.d.line([(x, 0), (x, h - 1)], fill=IDX['wood'])
    for y in (0, h - 1):
        s.d.line([(0, y), (w - 1, y)], fill=IDX['wood'])
        for x in range(1, w, 7):
            s.d.rectangle([x, y - 1, x + 1, y], fill=IDX['earth'])
    return s.outline('soot')


# ---------------------------------------------------------------- buildings and props
WALLS = [('sea', 'lagoon', 'abyss'), ('cobalt', 'sky', 'ink'), ('honey', 'sun', 'ochre'),
         ('plum', 'orchid', 'night'), ('red', 'coral', 'maroon'), ('orchid', 'coral', 'plum')]


def house_sprite(w, h, walls, door_x, door_south, rng):
    """3/4 view: a dark shingle roof over a coloured front wall with white trim, windows and a door."""
    base, light, dark = walls
    s = Sprite(w, h)
    d = s.d
    roof_h = int(h * 0.58)
    # wall
    d.rectangle([1, roof_h, w - 2, h - 1], fill=IDX[base])
    d.rectangle([1, roof_h, w - 2, roof_h + 1], fill=IDX[dark])                    # shade under the eave
    d.rectangle([1, roof_h, 2, h - 1], fill=IDX['white'])                          # trim at the corners
    d.rectangle([w - 3, roof_h, w - 2, h - 1], fill=IDX['white'])
    d.rectangle([1, h - 2, w - 2, h - 1], fill=IDX['stone'])                       # footing
    # windows with red awnings (as on the refs' houses)
    for wx in [x for x in (6, w // 2 - 14, w // 2 + 8, w - 16) if abs(x + 5 - door_x) > 9]:
        y0 = roof_h + 5
        d.rectangle([wx, y0, wx + 9, y0 + 7], fill=IDX['white'])
        d.rectangle([wx + 1, y0 + 1, wx + 8, y0 + 6], fill=IDX['sky'])
        d.point((wx + 2, y0 + 2), fill=IDX['mint'])
        d.line([(wx + 5, y0 + 1), (wx + 5, y0 + 6)], fill=IDX['white'])
        d.rectangle([wx - 1, y0 - 2, wx + 10, y0 - 1], fill=IDX['coral'])
        for k in range(0, 12, 2):
            d.point((wx - 1 + k, y0 - 1), fill=IDX['red'])
    if door_south:
        d.rectangle([door_x - 4, h - 13, door_x + 4, h - 2], fill=IDX['white'])
        d.rectangle([door_x - 3, h - 12, door_x + 3, h - 2], fill=IDX['wood'])
        d.rectangle([door_x - 2, h - 11, door_x + 2, h - 7], fill=IDX['tan'])
        d.point((door_x + 2, h - 6), fill=IDX['sun'])
    # roof: lit upper slope, shaded lower slope with shingle rows, a stone ridge, a chimney
    ridge = roof_h * 2 // 5
    d.rectangle([0, 0, w - 1, roof_h], fill=IDX['iron'])
    d.rectangle([0, 0, w - 1, ridge], fill=IDX['stone'])
    for y in range(ridge + 3, roof_h, 3):                                         # shingle rows, staggered joints
        off = (y // 3) % 2 * 3
        d.line([(0, y), (w - 1, y)], fill=IDX['slate'])
        for x in range(off, w, 6):
            d.point((x, y - 1), fill=IDX['slate'])
    for y in range(3, ridge, 3):
        off = (y // 3) % 2 * 3
        d.line([(0, y), (w - 1, y)], fill=IDX['iron'])
        for x in range(off, w, 6):
            d.point((x, y - 1), fill=IDX['iron'])
    d.line([(0, ridge), (w - 1, ridge)], fill=IDX['stone'])
    d.line([(0, roof_h), (w - 1, roof_h)], fill=IDX['white'])                     # fascia
    cx = rng.choice((6, w - 12))
    d.rectangle([cx, 1, cx + 5, ridge - 1], fill=IDX['red'])
    d.rectangle([cx, 1, cx + 5, 2], fill=IDX['coral'])
    d.rectangle([cx + 1, 3, cx + 4, 3], fill=IDX['maroon'])
    if not door_south:                       # the door is on the far (north) wall: a striped awning over it
        d.rectangle([door_x - 6, 0, door_x + 6, 4], fill=IDX['white'])
        for x in range(door_x - 6, door_x + 7, 4):
            d.rectangle([x, 0, x + 1, 4], fill=IDX[base])
        for x in range(door_x - 6, door_x + 7, 2):
            d.point((x, 5), fill=IDX[dark])
    return s.outline('ink')


def lab_sprite(w, h, door_x):
    s = Sprite(w, h)
    d = s.d
    roof_h = int(h * 0.55)
    # flat roof with solar panels and two vents
    d.rectangle([0, 0, w - 1, roof_h], fill=IDX['silver'])
    d.rectangle([0, roof_h - 2, w - 1, roof_h], fill=IDX['stone'])
    px0, py0 = 8, 5
    for j in range(3):
        for i in range(8):
            x, y = px0 + i * 9, py0 + j * 9
            d.rectangle([x, y, x + 7, y + 7], fill=IDX['cobalt'])
            d.line([(x, y), (x + 7, y)], fill=IDX['sky'])
            d.line([(x, y), (x, y + 7)], fill=IDX['sky'])
            d.point((x + 6, y + 6), fill=IDX['ink'])
    for vx in (w - 38, w - 22):
        d.rectangle([vx, 8, vx + 11, 18], fill=IDX['stone'])
        d.rectangle([vx, 8, vx + 11, 9], fill=IDX['white'])
        for k in range(11, 18, 2):
            d.line([(vx + 2, k), (vx + 9, k)], fill=IDX['iron'])
    # front: a cobalt block with a white stripe on the left, glass curtain wall, the door
    d.rectangle([0, roof_h + 1, w - 1, h - 1], fill=IDX['white'])
    d.rectangle([0, roof_h + 1, 26, h - 1], fill=IDX['cobalt'])
    d.rectangle([0, roof_h + 1, 26, roof_h + 2], fill=IDX['sky'])
    d.rectangle([16, roof_h + 1, 19, h - 1], fill=IDX['white'])
    d.rectangle([30, roof_h + 5, w - 6, h - 6], fill=IDX['sky'])
    for x in range(30, w - 5, 10):
        d.line([(x, roof_h + 5), (x, h - 6)], fill=IDX['silver'])
    d.line([(30, roof_h + 5), (w - 6, roof_h + 5)], fill=IDX['silver'])
    for x in range(33, w - 8, 10):
        d.line([(x, roof_h + 7), (x + 3, roof_h + 7)], fill=IDX['mint'])
    d.rectangle([door_x - 7, h - 16, door_x + 7, h - 1], fill=IDX['iron'])
    d.rectangle([door_x - 6, h - 15, door_x + 6, h - 1], fill=IDX['mint'])
    d.line([(door_x, h - 15), (door_x, h - 1)], fill=IDX['iron'])
    d.rectangle([door_x - 8, h - 21, door_x + 8, h - 17], fill=IDX['cobalt'])
    draw_text(d, door_x - 5, h - 22, 'LAB', 'white')
    d.rectangle([0, h - 2, w - 1, h - 1], fill=IDX['stone'])
    return s.outline('ink')


def sign_sprite(text, wood=True):
    lines = text.split('\n')
    w, h = max(map(text_width, lines)) + 6, 3 + 6 * len(lines)
    s = Sprite(w, h + 4)
    face, dark = ('tan', 'wood') if wood else ('slate', 'ink')
    s.d.rectangle([w // 2 - 1, h - 1, w // 2, h + 3], fill=IDX['wood' if wood else 'iron'])
    s.d.rectangle([0, 0, w - 1, h - 1], fill=IDX[face])
    s.d.line([(0, h - 1), (w - 1, h - 1)], fill=IDX[dark])
    for k, line in enumerate(lines):
        draw_text(s.d, (w - text_width(line)) // 2, 2 + 6 * k, line, 'cream' if wood else 'white')
    return s.outline('soot' if wood else 'ink')


def crate(n):
    s = Sprite(n, n)
    s.d.rectangle([0, 0, n - 1, n - 1], fill=IDX['wood'])
    s.d.rectangle([0, 0, n - 1, 1], fill=IDX['tan'])
    s.d.line([(1, n - 2), (n - 2, 2)], fill=IDX['earth'])
    s.d.rectangle([n - 2, 2, n - 1, n - 1], fill=IDX['earth'])
    return s.outline('soot')


def lamp():
    s = Sprite(5, 12)
    s.d.rectangle([2, 4, 2, 11], fill=IDX['iron'])
    s.d.rectangle([0, 0, 4, 3], fill=IDX['cream'])
    s.d.rectangle([0, 3, 4, 3], fill=IDX['ochre'])
    return s.outline('ink')


# ---------------------------------------------------------------- trees (roof layer)
TREE_SETS = {
    'green': ('lime', 'grass', 'moss', 'pine'),
    'gold': ('sun', 'amber', 'ochre', 'soot'),
    'red': ('coral', 'red', 'maroon', 'soot'),
}


def broadleaf(r, colours, rng):
    """A canopy of 5-8 random leaf clumps over a core disc. Each clump gets a shade crescent on its lower right and,
    on the side facing the light (upper left), a lit crescent; clumps lower down overlap those above."""
    light, base, shade, line = colours
    size = int(r * 2.6) + 4
    c = size / 2
    ys, xs = np.mgrid[0:size, 0:size]
    lumps = [(c, c, r * 0.62)]        # a core under the clumps, so the canopy has no bitten-out notches
    for _ in range(rng.randint(5, 8)):
        a = rng.uniform(0, 6.283)
        dist = rng.uniform(0, r * 0.5)
        lumps.append((c + math.cos(a) * dist, c + math.sin(a) * dist * 0.85, rng.uniform(r * 0.45, r * 0.7)))
    lumps.sort(key=lambda l: l[1] + l[0] * 0.3)
    a = np.full((size, size), CLEAR, np.uint8)
    m = np.zeros((size, size), bool)
    for (cx, cy, rr) in lumps:
        disc = (xs - cx) ** 2 + (ys - cy) ** 2 <= rr * rr
        inner = (xs - cx + 2) ** 2 + (ys - cy + 2) ** 2 <= rr * rr          # the disc moved up-left
        lit = (xs - cx - 3) ** 2 + (ys - cy - 3) ** 2 <= rr * rr            # the disc moved down-right
        before = m.copy()
        a[disc] = IDX[base]
        a[disc & ~inner] = IDX[shade]
        a[disc & ~lit & ((xs - cx) + (ys - cy) < -rr * 0.3)] = IDX[light]
        a[outline_mask(disc) & before & ((xs - cx) + (ys - cy) < 0)] = IDX[shade]   # where this clump overlaps
        m |= disc
    a[outline_mask(m)] = IDX[line]
    return a, m


def pine_tree(r, rng):
    """Top-down pine: jagged star tiers, grass outside and lime above, with a moss core where the tiers stack.
    The outer tier is never moss: on grass ground that reads as a hole in the canopy."""
    size = int(r * 2.4) + 4
    c = size / 2
    im = Image.new('L', (size, size), CLEAR)
    d = ImageDraw.Draw(im)
    turn = rng.uniform(0, math.pi)
    pts_n = rng.choice((7, 8, 9))
    for rad, colour in ((r, 'grass'), (r * 0.72, 'lime'), (r * 0.3, 'moss')):
        pts = []
        for i in range(pts_n * 2):
            rr = rad * (1 if i % 2 == 0 else rng.uniform(0.55, 0.68))
            ang = turn + i * math.pi / pts_n
            pts.append((c + math.cos(ang) * rr, c + math.sin(ang) * rr))
        d.polygon(pts, fill=IDX[colour])
        turn += 0.3
    a = np.array(im)
    m = a != CLEAR
    a[outline_mask(m)] = IDX['pine']
    return a, m


def tree_kind(x, y, rng, autumn):
    if rng.random() < 0.2:
        return 'pine'
    return autumn(x, y, rng)


# ---------------------------------------------------------------- painting
def paint(base_sb3):
    rng = random.Random(19)
    nrng = np.random.RandomState(4)
    z = zipfile.ZipFile(base_sb3)
    project = json.loads(z.read('project.json'))
    t = {x['name']: x for x in project['targets']}
    town_rgb = np.asarray(Image.open(io.BytesIO(z.read(t['TownHD']['costumes'][0]['md5ext']))).convert('RGB')
                          .resize((1600, 1000), Image.NEAREST))
    town_roof = np.asarray(Image.open(io.BytesIO(z.read(t['TownRoofHD']['costumes'][0]['md5ext']))).convert('RGBA')
                           .resize((1600, 1000), Image.NEAREST))
    old_collision = next(c for c in t['Map']['costumes'] if c['name'] == 'mitis')
    town_coll = Image.open(io.BytesIO(z.read(old_collision['md5ext']))).getchannel('A').crop((MX0, MY0, MX1, MY1))
    coll_t = np.asarray(town_coll) > 127

    # ------------------------------------------------ material map on the art grid
    lab = np.full((AH, AW), GRASS, np.uint8)
    lim = Image.fromarray(lab)
    ld = ImageDraw.Draw(lim)

    def thick(pts, wdt, value):
        q = [(x / G, y / G) for x, y in pts]
        ld.line(q, fill=value, width=int(wdt / G), joint='curve')
        rr = wdt / G / 2
        for x, y in q[::3]:
            ld.ellipse([x - rr, y - rr, x + rr, y + rr], fill=value)

    for (cx, cy, r) in CIRC:
        ld.polygon([((cx + r * (0.92 + 0.12 * rng.random()) * math.cos(k / 36 * 6.283)) / G,
                     (cy + r * (0.92 + 0.12 * rng.random()) * 0.86 * math.sin(k / 36 * 6.283)) / G) for k in range(36)], fill=MEADOW)
    thick(SIDE, 56, DIRT)
    thick(DP, 76, DIRT)
    lab = np.array(lim)

    # the town: sample its material map at every art pixel's centre; below the town the river and cliffs carry on
    tl = town_materials(town_rgb)
    tl = ndimage.median_filter(tl, size=3)
    ay0, ay1, ax0 = MY0 // G, AH, MX0 // G
    yy = np.clip(((np.arange(ay0, ay1) * G + 1) - MY0), 0, 999)
    xx = np.clip(((np.arange(ax0, AW) * G + 1) - MX0), 0, 1599)
    lab[ay0:ay1, ax0:] = tl[yy][:, xx]
    lab[lab == PATH] = GRASS                 # house paths are drawn as straight strips with the houses
    # west of the bridge the town's dirt road is Route 1's road: draw it with the route's band so there is no step
    bx0, by0, bx1, by1 = bridge_box(town_rgb)
    west = lab[:, ax0:(MX0 + bx0) // G + 1]
    west[west == DIRT] = GRASS
    lim = Image.fromarray(lab)
    ld = ImageDraw.Draw(lim)
    rows = np.where(lab[(1700 - 60) // G:(1700 + 60) // G, (MX0 - 300) // G] == DIRT)[0] + (1700 - 60) // G   # the route band's rows
    ld.rectangle([(MX0 - 300) // G, rows.min(), (MX0 + bx0) // G + 1, rows.max()], fill=DIRT)
    lab = np.array(lim)
    # above the town the cliff and the waterfall's stream rise a ragged few pixels into Route 1's grass
    top = tl[0][xx]
    lift = (4 + 5 * np.abs(np.sin(np.arange(len(xx)) / 7.0)) + nrng.randint(0, 3, len(xx))).astype(int)
    for i, (m, k) in enumerate(zip(top, lift)):
        if m in (CLIFF, FALL, WATER):
            col = ax0 + i
            fill = WATER if m != CLIFF else CLIFF
            lab[max(0, ay0 - (k if m == CLIFF else 22)):ay0, col] = fill

    # ------------------------------------------------ ground
    F = render_ground(lab, nrng)
    floor = F

    # bridge (from the original picture's plank block)
    bs = bridge_sprite((bx1 - bx0) // G + 1, (by1 - by0) // G + 1)
    stamp(floor, bs, (MX0 + bx0) // G, (MY0 + by0) // G)

    # flower patches on Route 1 and the briar clump
    for _ in range(80):
        cx, cy = rng.uniform(80, MX0 - 40), rng.uniform(80, H - 80)
        ax, ay = int(cx / G), int(cy / G)
        if lab[ay, ax] != GRASS or dist_path(cx, cy) < 70:
            continue
        colour = rng.choice(('sun', 'coral', 'white', 'orchid'))
        for _ in range(9):
            x, y = int(ax + rng.gauss(0, 6)), int(ay + rng.gauss(0, 4))
            if 0 <= x < AW and 0 <= y < AH and lab[y, x] == GRASS:
                floor[y, x] = IDX[colour]
                if y + 1 < AH:
                    floor[y + 1, x] = IDX['moss']
    briar = Sprite(76, 30)
    for _ in range(26):
        x, y = rng.uniform(8, 66), rng.uniform(6, 22)
        briar.d.ellipse([x - 7, y - 5, x + 7, y + 5], fill=IDX['plum'])
        briar.d.ellipse([x - 5, y - 4, x + 3, y + 1], fill=IDX['orchid'])
    a = briar.a()
    bm = a != CLEAR
    a[bm & (nrng.rand(*a.shape) < 0.12)] = IDX['maroon']                         # thorns
    a[outline_mask(bm)] = IDX['night']
    stamp(floor, a, BRIAR[0] // G - 38, BRIAR[1] // G - 15)

    # the north gate to Cheshma Town
    gx = GUARD[0] // G
    gate = Sprite(74, 25)
    gate.d.rectangle([0, 0, 73, 8], fill=IDX['silver'])
    gate.d.rectangle([0, 0, 73, 1], fill=IDX['white'])
    for k in range(5, 70, 8):
        gate.d.line([(k, 9), (k, 21)], fill=IDX['iron'])
    gate.d.line([(4, 13), (69, 13)], fill=IDX['iron'])
    for px in (0, 66):
        gate.d.rectangle([px, 0, px + 7, 24], fill=IDX['stone'])
        gate.d.rectangle([px, 0, px + 7, 1], fill=IDX['silver'])
    stamp(floor, gate.outline('ink').a(), gx - 37, 0)
    for (x, y, text, _) in SIGNS:
        s = sign_sprite(text)
        stamp(floor, s.a(), x // G - s.im.width // 2, (y - 18) // G)

    # ------------------------------------------------ the town's buildings and props, on its collision shapes
    comps, n = ndimage.label(coll_t)
    boxes = ndimage.find_objects(comps)
    pieces = []
    for i, sl in enumerate(boxes):
        x0, y0, x1, y1 = sl[1].start, sl[0].start, sl[1].stop, sl[0].stop
        pieces.append((x0, y0, x1, y1, i + 1))

    def art(tx, ty):
        return (MX0 + tx) // G, (MY0 + ty) // G

    houses = sorted([p for p in pieces if 120 < p[2] - p[0] < 160 and 90 < p[3] - p[1] < 110], key=lambda p: (p[1] > 500, p[0]))
    fences = [p for p in pieces if 170 < p[2] - p[0] < 200 and 150 < p[3] - p[1] < 170]
    # fences: wood rails on the exact collision pixels, posts every 6 px
    fence_mask = np.zeros_like(coll_t)
    for (x0, y0, x1, y1, i) in fences:
        fence_mask[y0:y1, x0:x1] |= comps[y0:y1, x0:x1] == i
    fy, fx = np.where(fence_mask)
    fa = np.zeros((AH, AW), bool)
    fa[(MY0 + fy) // G, (MX0 + fx) // G] = True
    # draw a 2 px rail down the middle of each collision line, posts every 6 px, a shadow below
    ys_a, xs_a = np.mgrid[0:AH, 0:AW]
    core = ndimage.binary_erosion(fa, structure=np.ones((3, 3)))
    rail = core | (fa & ~ndimage.binary_dilation(~fa, structure=np.ones((3, 3))))
    rail = rail if rail.any() else fa
    shadow = np.roll(rail, 1, 0) & ~rail
    floor[shadow] = SHADOW_LUT[floor[shadow]]
    floor[rail] = IDX['tan']
    floor[rail & ~np.roll(rail, 1, 0)] = IDX['tan']
    floor[rail & np.roll(rail, 1, 0) & np.roll(rail, -1, 0) & np.roll(rail, 1, 1) & np.roll(rail, -1, 1)] = IDX['wood']
    horiz = rail & (np.roll(rail, 1, 1) | np.roll(rail, -1, 1)) & ~(np.roll(rail, 2, 0) & np.roll(rail, -2, 0))
    posts = (horiz & (xs_a % 6 == 0)) | (rail & ~horiz & (ys_a % 6 == 0))
    yy_, xx_ = np.where(posts)
    for y, x in zip(yy_, xx_):
        floor[y - 1:y + 2, x:x + 2] = IDX['wood']
        floor[y - 1, x:x + 2] = IDX['tan']

    # houses: the door faces the gate in the fence (the paved path), walls keep the original's colour per house
    path_t = tl == PATH
    for k, (x0, y0, x1, y1, i) in enumerate(houses):
        south = y0 < 500
        band = path_t[y1:y1 + 30, x0:x1] if south else path_t[max(0, y0 - 30):y0, x0:x1]
        cols = np.where(band.any(0))[0]
        door_tx = x0 + (int(cols.mean()) if len(cols) else (x1 - x0) // 2)
        ax, ay = art(x0, y0)
        w, h = (x1 - x0) // G, (y1 - y0) // G
        hs = house_sprite(w, h, WALLS[k % len(WALLS)], (door_tx - x0) // G, south, rng)
        sh = Image.new('L', (w + 3, h + 3), 0)
        ImageDraw.Draw(sh).rectangle([3, 3, w + 2, h + 2], fill=255)
        shade_under(floor, sh, ax, ay)
        if not south:                        # stone step and doormat where the path meets the back door
            dx = ax + (door_tx - x0) // G
            st = Sprite(11, 6)
            st.d.rectangle([0, 0, 10, 5], fill=IDX['silver'])
            st.d.line([(0, 2), (10, 2)], fill=IDX['stone'])
            st.d.rectangle([3, 3, 7, 5], fill=IDX['red'])
            stamp(floor, st.outline('ink').a(), dx - 6, ay - 6)
        # a straight flagstone path from the door to the gate
        rows = np.where(band.any(1))[0]
        gate_ty = (y1 + rows.max()) if south and len(rows) else (y0 - 30 + rows.min()) if len(rows) else y0 - 20
        py0, py1 = sorted(((MY0 + gate_ty) // G, ay + h if south else ay))
        dx = ax + (door_tx - x0) // G
        floor[py0:py1, dx - 3:dx + 3] = IDX['silver']
        floor[py0:py1, dx - 3] = floor[py0:py1, dx + 2] = IDX['stone']
        floor[py0:py1:3, dx - 3:dx + 3] = IDX['stone']
        stamp(floor, hs, ax, ay)
        # flower bed and two shrubs along the front, a mailbox by the gate
        fy0 = ay + h + 1 if south else ay - 4
        for x in range(ax + 2, ax + w - 2):
            if abs(x - (ax + (door_tx - x0) // G)) > 4 and lab[fy0 + 1, x] == GRASS:
                floor[fy0 + 1, x] = IDX[rng.choice(('coral', 'sun', 'white', 'orchid', 'moss', 'lime', 'moss'))]
        mb = Sprite(4, 7)
        mb.d.rectangle([1, 3, 2, 6], fill=IDX['wood'])
        mb.d.rectangle([0, 0, 3, 3], fill=IDX[('red', 'cobalt', 'sun', 'plum', 'coral', 'orchid')[k]])
        stamp(floor, mb.outline('ink').a(), ax + (door_tx - x0) // G + 6, (MY0 + gate_ty) // G - (7 if south else 0))

    # the lab, its dish, the sign; the satellite dish is the round piece east of the lab
    lab_p = max(pieces[1:], key=lambda p: (p[2] - p[0]) * (p[3] - p[1]) if p[2] - p[0] < 400 else 0)
    x0, y0, x1, y1, _ = lab_p
    ax, ay = art(x0, y0)
    w, h = (x1 - x0) // G, (y1 - y0) // G
    sh = Image.new('L', (w + 4, h + 4), 0)
    ImageDraw.Draw(sh).rectangle([4, 4, w + 3, h + 3], fill=255)
    shade_under(floor, sh, ax, ay)
    stamp(floor, lab_sprite(w, h, 21), ax, ay)
    for (x0, y0, x1, y1, i) in pieces:
        bw, bh = x1 - x0, y1 - y0
        ax, ay = art(x0, y0)
        if 45 < bw < 60 and 45 < bh < 60:                                            # satellite dish
            r = bw // G // 2
            s = Sprite(2 * r + 1, 2 * r + 1)
            s.d.ellipse([0, 0, 2 * r, 2 * r], fill=IDX['silver'])
            s.d.ellipse([3, 3, 2 * r - 3, 2 * r - 3], fill=IDX['white'])
            s.d.line([(r, r), (r + r - 4, r - r + 4)], fill=IDX['stone'])
            s.d.rectangle([r - 1, r - 1, r + 1, r + 1], fill=IDX['iron'])
            stamp(floor, s.outline('ink').a(), ax, ay)
        elif 150 < bw < 165 and 28 < bh < 34:                                        # lab sign
            s = Sprite(bw // G, bh // G)
            s.d.rectangle([0, 0, bw // G - 1, bh // G - 1], fill=IDX['slate'])
            s.d.rectangle([0, bh // G - 3, bw // G - 1, bh // G - 1], fill=IDX['cobalt'])
            s.d.polygon([(3, 2), (10, 2), (10, 7), (6, 11), (3, 7)], fill=IDX['sun'])
            s.d.rectangle([7, 2, 10, 5], fill=IDX['cobalt'])
            s.d.rectangle([3, 6, 6, 8], fill=IDX['cobalt'])
            draw_text(s.d, 14, 3, 'AETHERMON LAB', 'white')
            stamp(floor, s.outline('ink').a(), ax, ay)
        elif 35 < bw < 45 and 20 < bh < 26:                                          # ROUTE 1 sign
            s = sign_sprite('ROUTE 1')
            stamp(floor, s.a(), ax + bw // G // 2 - s.im.width // 2, ay - 2)
        elif 40 < bw < 50 and 30 < bh < 36:                                          # picnic table by the river
            s = Sprite(bw // G, bh // G)
            s.d.rectangle([0, 3, bw // G - 1, bh // G - 4], fill=IDX['tan'])
            for y in range(4, bh // G - 4, 3):
                s.d.line([(1, y), (bw // G - 2, y)], fill=IDX['wood'])
            s.d.rectangle([2, 0, bw // G - 3, 1], fill=IDX['wood'])
            s.d.rectangle([2, bh // G - 2, bw // G - 3, bh // G - 1], fill=IDX['wood'])
            stamp(floor, s.outline('soot').a(), ax, ay)
        elif 50 < bw < 65 and 38 < bh < 48 and y0 > 800:                             # tent
            tw_, th_ = bw // G, bh // G
            s = Sprite(tw_, th_)
            s.d.polygon([(tw_ // 2, 0), (tw_ - 1, th_ - 1), (0, th_ - 1)], fill=IDX['cream'])
            s.d.polygon([(tw_ // 2, 0), (tw_ - 1, th_ - 1), (tw_ // 2, th_ - 1)], fill=IDX['honey'])
            s.d.polygon([(tw_ // 2, 4), (tw_ // 2 + 4, th_ - 1), (tw_ // 2 - 4, th_ - 1)], fill=IDX['earth'])
            stamp(floor, s.outline('soot').a(), ax, ay)
        elif 60 < bw < 75 and 38 < bh < 48 and y0 > 800:                             # dig pit with a ladder
            s = Sprite(bw // G, bh // G)
            s.d.rectangle([0, 0, bw // G - 1, bh // G - 1], fill=IDX['earth'])
            s.d.rectangle([2, 3, bw // G - 3, bh // G - 3], fill=IDX['soot'])
            for x in (12, 18):
                s.d.line([(x, 0), (x, bh // G - 4)], fill=IDX['tan'])
            for y in range(2, bh // G - 4, 3):
                s.d.line([(12, y), (18, y)], fill=IDX['tan'])
            stamp(floor, s.outline('soot').a(), ax, ay)
        elif 20 < bw < 30 and 18 < bh < 30 and y0 > 800:                             # crates
            stamp(floor, crate(min(bw, bh) // G).a(), ax, ay)
        elif 15 < bw < 22 and 15 < bh < 22 and y0 > 800:                             # barrel
            s = Sprite(bw // G, bh // G)
            s.d.ellipse([0, 0, bw // G - 1, bh // G - 1], fill=IDX['wood'])
            s.d.ellipse([2, 2, bw // G - 3, bh // G - 3], fill=IDX['tan'])
            s.d.ellipse([4, 4, bw // G - 5, bh // G - 5], fill=IDX['wood'])
            stamp(floor, s.outline('soot').a(), ax, ay)
        elif 40 < bw < 50 and bh < 14 and y0 > 800:                                  # short fence by the pit
            s = Sprite(bw // G, bh // G)
            s.d.rectangle([0, 1, bw // G - 1, 2], fill=IDX['tan'])
            for x in range(0, bw // G, 5):
                s.d.rectangle([x, 0, x + 1, bh // G - 1], fill=IDX['wood'])
            stamp(floor, s.outline('soot').a(), ax, ay)
    # dig site lamps and the cave mouth (positions from the original town picture)
    # lamp posts: the collision dots with no canopy over them (kerb lamps, lab door, dig mound), and the
    # two by the cave, which have no collision dot
    lamps = [((x0 + x1) // 2, (y0 + y1) // 2) for (x0, y0, x1, y1, i) in pieces if (x1 - x0) * (y1 - y0) < 200
             and town_roof[(y0 + y1) // 2 - 15:(y0 + y1) // 2 + 15, (x0 + x1) // 2 - 15:(x0 + x1) // 2 + 15, 3].mean() < 50]
    for (tx, ty) in lamps + [(811, 927), (910, 927)]:
        ax, ay = art(tx, ty)
        stamp(floor, lamp().a(), ax - 3, ay - 10)
    ax, ay = art(826, 915)
    cave = Sprite(36, 28)
    cave.d.rounded_rectangle([0, 0, 35, 27], radius=12, fill=IDX['stone'])
    cave.d.rounded_rectangle([3, 3, 32, 27], radius=10, fill=IDX['iron'])
    cave.d.rounded_rectangle([6, 6, 29, 27], radius=8, fill=IDX['ink'])
    cave.d.rounded_rectangle([9, 11, 26, 27], radius=5, fill=IDX['cobalt'])
    cave.d.rounded_rectangle([11, 13, 24, 27], radius=4, fill=IDX['sky'])
    cave.d.line([(13, 15), (18, 15)], fill=IDX['mint'])
    stamp(floor, cave.outline('ink').a(), ax, ay)
    s = sign_sprite('MITIS\nDIG SITE', wood=False)
    ax, ay = art(766, 940)                  # centred in the gap west of the cave, as in the original
    stamp(floor, s.a(), ax - s.im.width // 2, ay)

    # ------------------------------------------------ trees: Route 1 (fixed positions) and the town's (its trunk dots)
    visible = sight_mask(Image.eval(town_coll, lambda v: 255 - v))
    route_trees = [tuple(v) for v in json.load(open(os.path.join(HERE, 'route1_trees.json')))]
    groves = np.random.RandomState(8).rand(H // 340 + 3, W // 340 + 3)
    grove_hue = np.random.RandomState(9).randint(0, 2, groves.shape)

    def autumn(x, y, r_):
        gx, gy = int(max(0, x) / 340), int(max(0, y) / 340)
        toward_town = min(1.0, max(0.0, (x - 600) / (MX0 - 600)))
        if groves[gy, gx] > 0.55 + 0.35 * toward_town and r_.random() < 0.8:
            return ('gold', 'red')[grove_hue[gy, gx]]
        return 'red' if r_.random() < 0.04 else 'gold' if r_.random() < 0.04 else 'green'

    plan = [(x, y, r, tree_kind(x, y, rng, autumn)) for (x, y, r) in route_trees]
    dots = [(x0, y0, x1, y1) for (x0, y0, x1, y1, i) in pieces if (x1 - x0) * (y1 - y0) < 200]
    for (x0, y0, x1, y1) in dots:
        tx, ty = (x0 + x1) / 2, (y0 + y1) / 2
        if town_roof[int(ty) - 15:int(ty) + 15, int(tx) - 15:int(tx) + 15, 3].mean() < 50:
            continue                         # no canopy over it in the original: a lamp post, drawn with the props
        rgb = town_roof[int(ty), int(tx), :3].astype(int)
        size = {5: 11, 7: 15, 11: 19}.get(x1 - x0, 14)        # canopy as wide as the original's
        if rgb[0] > rgb[1] + 40:
            kind = 'red' if rgb[1] < 120 else 'gold'
        else:
            kind = 'pine' if rng.random() < 0.25 else 'green'
        plan.append((MX0 + tx, MY0 + ty, size, kind))
    plan = [p for p in plan if visible_at(visible, p[0], p[1])]
    plan.sort(key=lambda p: p[1])

    roof = np.full((AH, AW), CLEAR, np.uint8)
    for (x, y, r, kind) in plan:
        trng = random.Random(hash((round(x), round(y))) & 0xffffffff)
        rr = r / G
        a, m = pine_tree(rr, trng) if kind == 'pine' else broadleaf(rr, TREE_SETS[kind], trng)
        hgt, wid = a.shape
        ax, ay = int(x / G - wid / 2), int(y / G - hgt / 2)
        sh = Image.fromarray((m * 255).astype(np.uint8))
        shade_under(floor, sh, ax + 2, ay + 3)
        stamp(roof, a, ax, ay)

    # ------------------------------------------------ collision (unchanged)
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
    for (x, y, r) in route_trees:
        if 0 <= x < W and 0 <= y < H and free.getpixel((int(x), int(y))) > 0:
            cd.ellipse([x - 7, y - 5, x + 7, y + 7], fill=255)
            trunks += 1
    coll.paste(town_coll, (MX0, MY0))
    ImageDraw.Draw(coll).rectangle([MX0 - 20, 1660, MX0 + 40, 1740], fill=0)
    return floor, roof, coll, {'visible_share': round(float(visible.mean()), 3), 'trees': len(plan), 'trunk_blockers': trunks}


def to_rgba(index_canvas):
    """The art grid itself (1 px per art pixel); build.py ships it at bitmap resolution 1/G."""
    return Image.fromarray(LUT[index_canvas])


def main(base_sb3, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    floor, roof, coll, stats = paint(base_sb3)
    fl = to_rgba(floor).convert('RGB')
    rf = to_rgba(roof)
    fl.save(os.path.join(out_dir, 'world_floor.png'), optimize=True)
    rf.save(os.path.join(out_dir, 'world_roof.png'), optimize=True)
    white = Image.new('L', (W, H), 255)
    Image.merge('RGBA', (white, white, white, coll)).save(os.path.join(out_dir, 'world.png'), optimize=True)
    preview = fl.convert('RGBA')
    preview.alpha_composite(rf)
    preview.convert('RGB').resize((W, H), Image.NEAREST).save(os.path.join(out_dir, '_preview_full.png'))
    print('world art:', stats)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
