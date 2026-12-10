"""Paint the main menu as pixel art (rules: docs/STYLE.md, "Main menu").

The scene is painted on a 320x240 art grid with a fixed palette and scaled 4x nearest-neighbour to the
1280x960 costume (stage 640x480 at resolution 2). The flat UI (logo, buttons, panels, plate) is drawn on
top at full resolution with hard-edged shapes. Every state is a full costume; button art sits inside the
exact hit rectangles the MainMenu scripts test, so the menu logic is unchanged.
"""
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

OUT = sys.argv[1] if len(sys.argv) > 1 else 'art_menu'
W, H = 1280, 960
AW, AH = 320, 240                             # art grid
K = W // AW                                   # costume px per art px
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts') + os.sep


def hexc(h, a=255):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


# ---------------------------------------------------------------- palette (docs/STYLE.md)
SKY_TOP, SKY = hexc('#000000'), hexc('#05060c')
CLOUD, RIDGE, STAR = hexc('#1e1e20'), hexc('#151318'), hexc('#5c5f78')
ROCK = dict(light=hexc('#5c4948'), base=hexc('#38221d'), shadow=hexc('#2a1a11'), line=hexc('#100804'))
CONC = dict(light=hexc('#a7a8ae'), base=hexc('#7c7e86'), shadow=hexc('#4a4b52'), line=hexc('#1e1e24'))
TUNNEL = hexc('#10101a')
CRYS = dict(light=hexc('#9ab4ff'), base=hexc('#5878e8'), shadow=hexc('#2f4cc8'), line=hexc('#141c4a'))
GROUND, GROUND_DARK, HAZE = hexc('#2a1c24'), hexc('#181313'), hexc('#351f34')
WOOD = dict(light=hexc('#7a4a26'), base=hexc('#5a3418'), shadow=hexc('#3c220e'), line=hexc('#1c0e04'))
LAMP = dict(light=hexc('#f1e3a3'), base=hexc('#d3c383'), shadow=hexc('#937b23'), line=hexc('#2a2410'))
HAZARD_BLACK = hexc('#1a1410')

# UI colours (from refs/main_menu.png)
BTN, BTN_HOVER, BTN_EDGE = hexc('#1d7a7f'), hexc('#2a9a9f'), hexc('#1d4848')
WHITE, TEXT_OFF = hexc('#ffffff'), hexc('#6eb3b7')
PANEL, PANEL_HEAD, PANEL_TEXT, THUMB = hexc('#202020', 240), hexc('#333333'), hexc('#a2a2a2'), hexc('#5a5a5a')
LOGO_BANDS = [(0.30, hexc('#fac120')), (0.70, hexc('#f2a127')), (1.01, hexc('#dd9b2c'))]
LOGO_EXTRUDE, LOGO_LINE, LOGO_RING = hexc('#b07624'), hexc('#1a272b'), hexc('#285a59')
MINT, MINT_LINE = hexc('#cefdf8'), hexc('#1e5955')
SIGN = dict(fill=hexc('#312032'), stripe=hexc('#1d1321'), border=hexc('#9f8696'), top=hexc('#b0628e'), face=hexc('#784d69'))
MOTES = (hexc('#9ab4ff'), hexc('#cfb8ff'))


def russo(size):
    return ImageFont.truetype(FONTS + 'RussoOne-Regular.ttf', int(size))


def saira(size, weight=600, width=100):
    f = ImageFont.truetype(FONTS + 'Saira[wdth,wght].ttf', int(size))
    f.set_variation_by_axes([weight, width])
    return f


def stage_to_px(x, y):
    return (x + 320) * 2, (240 - y) * 2


# Button hit rectangles from MainMenu.ComputeHover (stage units): (top, bottom)
ROWS = {'continue': (90, 50), 'adventures': (44, 14), 'new': (8, -22), 'credits': (-28, -58), 'rtd': (-64, -94)}
BTN_RIGHT = -165


# ---------------------------------------------------------------- pixel helpers (art grid)
def layer():
    return Image.new('RGBA', (AW, AH), (0, 0, 0, 0))


def outline(lay, colour):
    """1 art px outline (4-neighbour) around everything drawn on a prop layer."""
    a = np.array(lay.getchannel('A')) > 0
    ring = np.zeros_like(a)
    ring[1:, :] |= a[:-1, :]
    ring[:-1, :] |= a[1:, :]
    ring[:, 1:] |= a[:, :-1]
    ring[:, :-1] |= a[:, 1:]
    ring &= ~a
    out = lay.copy()
    px = np.array(out)
    px[ring] = colour
    return Image.fromarray(px)


def prop(img, draw_fn, line):
    lay = layer()
    draw_fn(ImageDraw.Draw(lay))
    img.alpha_composite(outline(lay, line))


def paint_scene():
    rng = random.Random(7)
    img = Image.new('RGBA', (AW, AH), SKY)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, AW, 34], fill=SKY_TOP)
    for x0, x1, y in ((10, 120, 52), (40, 70, 54), (180, 300, 44), (230, 262, 46), (200, 316, 82), (6, 64, 90)):
        d.rectangle([x0, y, x1, y + 1], fill=CLOUD)                          # thin night-cloud streaks
        d.rectangle([x0 + 6, y - 1, x1 - 10, y - 1], fill=CLOUD)
    for _ in range(26):
        d.point((rng.randrange(AW), rng.randrange(2, 92)), fill=STAR)

    # far ridge: stepped silhouette, flat colour
    pts, x, y = [(0, AH)], 0, 102
    while x <= AW:
        pts.append((x, y))
        x += rng.choice((6, 8, 10, 12))
        y = max(94, min(112, y + rng.choice((-3, -2, -1, 1, 2, 3))))
        pts.append((x, y))
    pts.append((AW, AH))
    d.polygon(pts, fill=RIDGE)

    # framing rock masses (terrain: no outline, light only on the faces turned to the centre)
    left = [(0, 66), (18, 60), (34, 64), (52, 76), (66, 92), (76, 112), (82, 140), (84, 176), (0, 176)]
    right = [(320, 76), (302, 70), (286, 80), (272, 98), (262, 122), (256, 150), (254, 176), (320, 176)]
    d.polygon(left, fill=ROCK['shadow'])
    d.polygon(right, fill=ROCK['shadow'])
    d.line([(52, 77), (66, 93), (76, 113), (82, 141), (84, 175)], fill=ROCK['base'], width=3)
    d.line([(286, 81), (272, 99), (262, 123), (256, 151), (254, 175)], fill=ROCK['base'], width=3)

    # the cliff that holds the cave: jagged top, base tone, a few long cracks
    top, x = [], 84
    while x < 256:
        top.append((x, rng.randint(98, 106)))
        x += rng.choice((6, 8, 10))
    top.append((256, 104))
    cliff = [(80, 178)] + [(84, 120), (88, 106)] + top + [(250, 116), (254, 178)]
    d.polygon(cliff, fill=ROCK['base'])
    for x0, x1 in ((84, 112), (208, 254)):                                  # sides turn away from the light
        mask = Image.new('L', (AW, AH), 0)
        ImageDraw.Draw(mask).polygon(cliff, fill=255)
        side = Image.new('L', (AW, AH), 0)
        ImageDraw.Draw(side).rectangle([x0, 0, x1, AH], fill=255)
        img.paste(Image.new('RGBA', (AW, AH), ROCK['shadow']), (0, 0), Image.fromarray(np.minimum(np.array(mask), np.array(side))))
    d = ImageDraw.Draw(img)
    for crack in (((112, 108), (116, 118), (114, 128), (119, 140)), ((206, 110), (203, 124), (208, 134)),
                  ((96, 140), (101, 152), (99, 164)), ((232, 128), (228, 146), (233, 160))):
        d.line(crack, fill=ROCK['line'], width=1)

    # ground: base, a purple band, a darker foreground step
    d.rectangle([0, 176, AW, AH], fill=GROUND)
    d.rectangle([0, 214, AW, AH], fill=GROUND_DARK)
    band = [(0, 198)]
    for x in range(0, AW + 1, 16):
        band.append((x, 196 + rng.choice((0, 2, 4))))
    band += [(AW, 206), (AW, 210)] + [(x, 208 + rng.choice((0, 2, 4))) for x in range(AW, -1, -16)]
    d.polygon(band, fill=HAZE)
    for lx in (100, 220):                                                   # flat lamp pools
        d.ellipse([lx - 20, 176, lx + 20, 186], fill=HAZE)
    for _ in range(40):                                                     # gravel
        x, y = rng.randrange(AW), rng.randrange(180, AH)
        d.point((x, y), fill=ROCK['shadow'] if y < 214 else ROCK['base'])

    # lit rock around the arch (it faces the crystal), then the concrete portal and the tunnel
    cx = 160

    def arch(dr, half, top, colour):
        """Round-topped opening standing on the ground at y 178 (only the top corners are round)."""
        dr.ellipse([cx - half, top, cx + half, top + 2 * half], fill=colour)
        dr.rectangle([cx - half, top + half, cx + half, 178], fill=colour)

    arch(d, 40, 92, ROCK['light'])
    arch(d, 38, 94, ROCK['base'])

    def portal(dr):
        arch(dr, 36, 96, CONC['shadow'])
        arch(dr, 33, 99, CONC['base'])
        arch(dr, 29, 103, CONC['light'])
        arch(dr, 27, 105, (0, 0, 0, 0))
        dr.rectangle([cx - 7, 91, cx + 7, 101], fill=CONC['base'])                 # keystone
        dr.rectangle([cx - 7, 91, cx + 7, 92], fill=CONC['light'])
        dr.rectangle([cx + 5, 93, cx + 7, 101], fill=CONC['shadow'])
        for side in (-1, 1):
            for by in range(136, 176, 8):
                dr.point((cx + side * 34, by), fill=CONC['line'])                   # bolts
            dr.rectangle([cx + side * 36 - 3, 172, cx + side * 36 + 3, 178], fill=CONC['shadow'])   # footings
    lay = layer()
    portal(ImageDraw.Draw(lay))
    tunnel = layer()
    arch(ImageDraw.Draw(tunnel), 27, 105, TUNNEL)
    img.alpha_composite(tunnel)
    img.alpha_composite(outline(lay, CONC['line']))
    d = ImageDraw.Draw(img)
    for x, y in ((138, 176), (141, 175), (180, 176), (183, 175), (150, 177)):          # rubble on the tunnel floor
        d.point((x, y), fill=ROCK['base'])

    # crystal cluster (centre art 160,149 = stage 0,-58): flat-cut shards, lit face left, shade right
    def shard(dr, x, base_y, height, half, lean):
        tip = (x + lean, base_y - height)
        shoulder = base_y - height + half + 2
        dr.polygon([tip, (x - half, shoulder), (x - half, base_y), (x, base_y), (x, shoulder - 1)], fill=CRYS['base'])
        dr.polygon([tip, (x, shoulder - 1), (x, base_y), (x + half, base_y), (x + half, shoulder)], fill=CRYS['shadow'])
        dr.line([tip, (x - half, shoulder), (x - half, base_y - 2)], fill=CRYS['light'])
    def crystals(dr):
        for x, h, hw, lean in ((146, 16, 4, -3), (174, 13, 4, 3), (151, 26, 5, -2), (169, 22, 5, 2), (160, 40, 7, 0)):
            shard(dr, x, 177, h, hw, lean)
    prop(img, crystals, CRYS['line'])

    # rock ledges on the cliff face: a lit top line, a shadow under it
    for x0, x1, y in ((96, 118, 124), (200, 226, 118), (104, 116, 150), (214, 240, 142), (90, 106, 98 + 12)):
        d.line([(x0, y), (x1, y)], fill=ROCK['light'])
        d.line([(x0 + 1, y + 1), (x1 - 2, y + 1)], fill=ROCK['line'])

    # hazard barriers either side of the entrance
    def barriers(dr):
        for x0 in (104, 196):
            dr.rectangle([x0, 168, x0 + 20, 172], fill=LAMP['base'])
            for k in range(0, 20, 6):
                dr.polygon([(x0 + k, 172), (x0 + k + 3, 168), (x0 + k + 5, 168), (x0 + k + 2, 172)], fill=HAZARD_BLACK)
            for lx in (x0 + 2, x0 + 18):
                dr.rectangle([lx, 173, lx + 1, 177], fill=CONC['shadow'])
    prop(img, barriers, LAMP['line'])

    # work lamps on poles
    def lamps(dr):
        for lx in (100, 220):
            dr.rectangle([lx, 152, lx + 1, 177], fill=CONC['shadow'])
            dr.rectangle([lx - 4, 147, lx + 5, 151], fill=LAMP['light'])
            dr.rectangle([lx - 4, 151, lx + 5, 152], fill=LAMP['shadow'])
    prop(img, lamps, LAMP['line'])

    # stacked crates, left of the entrance
    def crate(dr, x, y, s):
        dr.rectangle([x, y, x + s, y + s], fill=WOOD['base'])
        dr.rectangle([x, y, x + s, y + 1], fill=WOOD['light'])                         # top catches the lamp
        dr.rectangle([x + s - 1, y + 2, x + s, y + s], fill=WOOD['shadow'])
        dr.line([(x + 2, y + s - 2), (x + s - 3, y + 3)], fill=WOOD['shadow'])
    prop(img, lambda dr: (crate(dr, 82, 164, 13), crate(dr, 96, 167, 10), crate(dr, 85, 152, 10)), WOOD['line'])

    # generator, bottom left (the ref's yellow machine)
    def generator(dr):
        dr.rectangle([28, 200, 60, 224], fill=LAMP['base'])
        dr.polygon([(28, 200), (34, 194), (66, 194), (60, 200)], fill=LAMP['light'])
        dr.polygon([(61, 200), (66, 195), (66, 218), (61, 224)], fill=LAMP['shadow'])
        for vy in range(204, 214, 3):
            dr.line([(32, vy), (46, vy)], fill=HAZARD_BLACK)
        dr.rectangle([50, 204, 56, 210], fill=HAZARD_BLACK)
        dr.point((52, 206), fill=hexc('#e05030'))
        for k in range(28, 60, 6):
            dr.polygon([(k, 224), (k + 3, 219), (k + 5, 219), (k + 2, 224)], fill=HAZARD_BLACK)
    prop(img, generator, LAMP['line'])
    d = ImageDraw.Draw(img)
    d.line([(66, 210), (78, 200), (92, 190), (100, 178)], fill=HAZARD_BLACK)           # cable to the lamp

    # dead tree, right, silhouette against the cliff
    def tree(dr):
        dr.line([(236, 178), (237, 160), (235, 146), (238, 132)], fill=WOOD['shadow'], width=3)
        for branch in (((236, 152), (226, 140), (222, 128)), ((237, 142), (246, 132), (249, 122)),
                       ((238, 134), (234, 122)), ((226, 140), (218, 136)), ((246, 132), (254, 130))):
            dr.line(branch, fill=WOOD['shadow'], width=1)
    prop(img, tree, WOOD['line'])

    return img.resize((W, H), Image.NEAREST)


# ---------------------------------------------------------------- logo and chapter plate
def disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r + r


def grow(mask, r):
    """Dilate an anti-aliased mask (0..255 array) by a round brush of radius r."""
    return ndimage.grey_dilation(mask, footprint=disk(r))


def fill(img, mask, colour):
    img.paste(Image.new('RGBA', img.size, colour), (0, 0), Image.fromarray(mask.astype(np.uint8)))


def paint_logo():
    w, h = 900, 270
    title, sub = russo(112), russo(40)
    bounce = [0, -4, 2, -6, 0, 4, -2, 3, -3]                                # the ref's letters do not sit on one line
    letters = 'AETHERMON'
    widths = [title.getlength(c) for c in letters]
    total = sum(widths) - 4 * (len(letters) - 1)
    face = Image.new('L', (w, h), 0)
    fd = ImageDraw.Draw(face)
    x = (w - total) / 2
    for c, cw, dy in zip(letters, widths, bounce):
        fd.text((x, 14 + dy), c, font=title, fill=255)
        x += cw - 4
    face = np.array(face).astype(np.int32)
    ys = np.where(face.max(axis=1) > 0)[0]
    top, bottom = ys.min(), ys.max()

    extr = face.copy()
    for k in range(1, 7):
        extr[k:, :] = np.maximum(extr[k:, :], face[:-k, :])
    body = np.maximum(face, extr)
    line = grow(body, 6)

    subm = Image.new('L', (w, h), 0)
    sd = ImageDraw.Draw(subm)
    label = 'LEGENDS OF RORIA'
    sw = [sub.getlength(c) for c in label]
    sx = (w - (sum(sw) + 10 * (len(label) - 1))) / 2
    for c, cw in zip(label, sw):
        sd.text((sx, 196), c, font=sub, fill=255)
        sx += cw + 10
    subm = np.array(subm).astype(np.int32)
    swoosh = Image.new('L', (w, h), 0)
    ImageDraw.Draw(swoosh).ellipse([150, 150, w - 150, 190], fill=255)
    ImageDraw.Draw(swoosh).ellipse([150, 146, w - 150, 186], fill=0)
    swoosh = np.array(swoosh).astype(np.int32)
    sub_line = grow(np.maximum(subm, swoosh), 4)
    ring = grow(np.maximum(line, sub_line), 8)

    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    fill(im, ring, LOGO_RING)
    fill(im, line, LOGO_LINE)
    fill(im, sub_line, MINT_LINE)
    fill(im, extr, LOGO_EXTRUDE)
    rows = np.arange(h)[:, None]
    prev = top
    for frac, colour in LOGO_BANDS:
        edge = top + (bottom - 6 - top) * frac
        band = np.where((rows >= prev) & (rows < edge), face, 0)
        fill(im, band, colour)
        prev = edge
    fill(im, swoosh, MINT)
    fill(im, subm, MINT)
    return im


def paint_chapter_plate():
    w, h = 400, 190
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    plate = [(14, 30), (250, 14), (386, 26), (372, 130), (386, 176), (24, 176), (30, 110)]
    d.polygon(plate, fill=SIGN['fill'])
    mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask).polygon(plate, fill=255)
    stripes = Image.new('L', (w, h), 0)
    for y in range(0, h, 8):
        ImageDraw.Draw(stripes).rectangle([0, y, w, y + 3], fill=255)
    im.paste(Image.new('RGBA', (w, h), SIGN['stripe']), (0, 0), Image.fromarray(np.minimum(np.array(mask), np.array(stripes))))
    d.line(plate + [plate[0]], fill=SIGN['border'], width=4)
    f = saira(64, 900, 62.5)
    for text, ty in (('SHATTERED', 26), ('RUNES', 92)):
        m = Image.new('L', (w, h), 0)
        md = ImageDraw.Draw(m)
        md.text(((w - md.textlength(text, font=f)) / 2, ty), text, font=f, fill=255)
        arr = np.array(m)
        rows = np.where(arr.max(axis=1) > 0)[0]
        split = rows.min() + (rows.max() - rows.min()) * 0.55
        fill(im, np.where(np.arange(h)[:, None] < split, arr, 0), SIGN['top'])
        fill(im, np.where(np.arange(h)[:, None] >= split, arr, 0), SIGN['face'])
    return im


# ---------------------------------------------------------------- UI pieces
def panel(size, head=56, radius=10):
    w, h = size
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=PANEL)
    d.rounded_rectangle([0, 0, w - 1, head], radius=radius, fill=PANEL_HEAD)
    d.rectangle([0, head - radius, w - 1, head], fill=PANEL_HEAD)
    return im


def slab(d, box, hover):
    """A menu button: flat teal, a dark bottom edge, right corners rounded."""
    x0, y0, x1, y1 = box
    colour = BTN_HOVER if hover else BTN
    d.rounded_rectangle([x0 - 20, y0, x1, y1], radius=8, fill=BTN_EDGE)
    d.rounded_rectangle([x0 - 20, y0, x1, y1 - 4], radius=8, fill=colour)
    d.rectangle([x1 - 8, y1 - 8, x1 - 1, y1 - 4], fill=colour)
    if hover:
        d.rectangle([max(0, x0), y0, max(0, x0) + 5, y1], fill=WHITE)


def draw_button(img, row, label, enabled, hover, subtitle=None):
    top, bottom = ROWS[row]
    x0, y0 = stage_to_px(-320, top - 1)
    x1, y1 = stage_to_px(BTN_RIGHT, bottom + 1)
    d = ImageDraw.Draw(img)
    slab(d, (x0, y0, x1 - 1, y1 - 1), hover)
    colour = WHITE if enabled else TEXT_OFF
    f = russo(30)
    if subtitle:
        d.text((x0 + 24, y0 + 8), label, font=f, fill=colour)
        d.text((x0 + 25, y0 + 46), subtitle, font=saira(19, 700), fill=colour)
    else:
        d.text((x0 + 24, (y0 + y1) / 2), label, font=f, fill=colour, anchor='lm')


UPDATES = [('v0.2 - Aether Engine', True),
           ('Smooth camera', False),
           ('Vector collision', False),
           ('Same speed at any FPS', False),
           ('Route 1 + Mitis Town', False),
           ('Roriawatch team + bag', False),
           ('v0.1 - Alpha', True),
           ('Mitis Town and the lab', False),
           ('Your first battle', False)]


def draw_updates(img):
    x0, y0 = stage_to_px(180, 112)
    x1, y1 = stage_to_px(316, -30)
    w, h = int(x1 - x0), int(y1 - y0)
    img.alpha_composite(panel((w, h)), (int(x0), int(y0)))
    d = ImageDraw.Draw(img)
    d.text((x0 + w / 2, y0 + 29), 'Updates', font=russo(34), fill=WHITE, anchor='mm')
    y = y0 + 66
    for i, (text, head) in enumerate(UPDATES):
        if head and i:
            y += 8
        d.text((x0 + (14 if head else 22), y), text, font=saira(19 if head else 18, 700), fill=WHITE if head else PANEL_TEXT)
        y += 25 if head else 23
    d.rounded_rectangle([x1 - 14, y0 + 68, x1 - 8, y0 + 128], radius=3, fill=THUMB)


def compose(scene, logo, plate, state):
    img = scene.copy()
    img.alpha_composite(logo, ((W - logo.width) // 2, 30))
    img.alpha_composite(plate, ((W - plate.width) // 2, 740))
    draw_updates(img)
    has_save = state.get('save', False)
    hover = state.get('hover')
    draw_button(img, 'continue', 'Continue', has_save, hover == 'continue', 'Saved game' if has_save else 'No save yet')
    draw_button(img, 'adventures', 'Adventures', False, False)
    draw_button(img, 'new', 'New Game', True, hover == 'new')
    draw_button(img, 'credits', 'Credits', True, hover == 'credits')
    draw_button(img, 'rtd', 'RTD', False, False)
    return img


def dim(img):
    out = img.copy()
    out.alpha_composite(Image.new('RGBA', img.size, (0, 0, 0, 153)))           # flat 60% black, no blur
    return out


def compose_credits(scene, logo, plate):
    img = dim(compose(scene, logo, plate, {}))
    img.alpha_composite(logo, ((W - logo.width) // 2, 30))
    pw, ph = 620, 560
    px, py = (W - pw) // 2, 290
    img.alpha_composite(panel((pw, ph), 76), (px, py))
    d = ImageDraw.Draw(img)
    mid = px + pw / 2
    d.text((mid, py + 38), 'Credits', font=russo(44), fill=WHITE, anchor='mm')
    y = py + 108
    for role, name in (('Developed by', 'Jockstar Games'), ('Game Design & Programming', 'Teshun'), ('Engine', 'Aether Engine')):
        d.text((mid, y), role, font=saira(22, 700), fill=TEXT_OFF, anchor='mt')
        d.text((mid, y + 30), name, font=russo(30), fill=WHITE, anchor='mt')
        y += 96
    d.text((mid, y + 6), 'Fan project inspired by Loomian Legacy.', font=saira(21, 700), fill=PANEL_TEXT, anchor='mt')
    d.text((mid, y + 34), 'Not affiliated with Loomian Legacy or Roblox.', font=saira(21, 700), fill=PANEL_TEXT, anchor='mt')
    d.text((mid, y + 84), 'Click or press Space to go back', font=saira(22, 700), fill=LAMP['base'], anchor='mt')
    return img


def compose_confirm(scene, logo, plate, sel):
    img = dim(compose(scene, logo, plate, {'save': True}))
    x0, y0 = stage_to_px(-60, 232)
    x1, y1 = stage_to_px(216, 134)
    img.alpha_composite(panel((int(x1 - x0), int(y1 - y0)), 60), (int(x0), int(y0)))
    d = ImageDraw.Draw(img)
    d.text((x0 + 22, y0 + 30), 'Start a new game?', font=russo(28), fill=WHITE, anchor='lm')
    d.text((x0 + 22, y0 + 78), 'Your saved progress', font=saira(21, 700), fill=PANEL_TEXT)
    d.text((x0 + 22, y0 + 104), 'will be replaced.', font=saira(21, 700), fill=PANEL_TEXT)
    for label, (top, bottom), key in (('Yes', (220, 184), 1), ('No', (182, 146), 2)):
        bx0, by0 = stage_to_px(122, top - 1)
        bx1, by1 = stage_to_px(202, bottom + 1)
        on = sel == key
        colour = BTN_HOVER if on else BTN
        d.rounded_rectangle([bx0, by0, bx1 - 1, by1 - 1], radius=8, fill=BTN_EDGE)
        d.rounded_rectangle([bx0, by0, bx1 - 1, by1 - 5], radius=8, fill=colour)
        if on:
            d.rectangle([bx0, by0 + 6, bx0 + 5, by1 - 10], fill=WHITE)
        d.text(((bx0 + bx1) / 2, (by0 + by1) / 2 - 2), label, font=russo(28), fill=WHITE, anchor='mm')
    return img


# ---------------------------------------------------------------- MenuFX costumes (resolution 1: 1 px = 1 stage px)
def fx_glow():
    """Stepped halo around the crystal: 3 rings, 2x2-px blocks so it sits on the art grid."""
    r = 32                                                                  # art px
    im = Image.new('RGBA', (2 * r, 2 * r), (0, 0, 0, 0))
    px = im.load()
    base = CRYS['base'][:3]
    for y in range(2 * r):
        for x in range(2 * r):
            dist = ((x - r + 0.5) ** 2 + ((y - r + 0.5) * 1.25) ** 2) ** 0.5
            for edge, alpha in ((12, 64), (22, 38), (32, 20)):
                if dist < edge:
                    px[x, y] = base + (alpha,)
                    break
    return im.resize((4 * r, 4 * r), Image.NEAREST)


def fx_mote(colour, plus):
    im = Image.new('RGBA', (6, 6), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([2, 2, 3, 3], fill=colour)
    if plus:
        d.rectangle([0, 2, 5, 3], fill=colour[:3] + (110,))
        d.rectangle([2, 0, 3, 5], fill=colour[:3] + (110,))
        d.rectangle([2, 2, 3, 3], fill=colour)
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    scene = paint_scene()
    scene.save(os.path.join(OUT, '_scene.png'))
    logo, plate = paint_logo(), paint_chapter_plate()
    states = {
        'base_0': {}, 'base_1': {'save': True}, 'hover_continue': {'save': True, 'hover': 'continue'},
        'hover_new_0': {'hover': 'new'}, 'hover_new_1': {'save': True, 'hover': 'new'},
        'hover_credits_0': {'hover': 'credits'}, 'hover_credits_1': {'save': True, 'hover': 'credits'},
    }
    for name, st in states.items():
        compose(scene, logo, plate, st).save(os.path.join(OUT, name + '.png'))
    compose_credits(scene, logo, plate).save(os.path.join(OUT, 'credits.png'))
    for name, sel in (('confirm_0', 0), ('confirm_yes', 1), ('confirm_no', 2)):
        compose_confirm(scene, logo, plate, sel).save(os.path.join(OUT, name + '.png'))
    fx_glow().save(os.path.join(OUT, 'fx_glow.png'))
    fx_mote(MOTES[0], False).save(os.path.join(OUT, 'fx_mote.png'))
    fx_mote(MOTES[1], True).save(os.path.join(OUT, 'fx_mote2.png'))
    print('menu art written to', OUT)


if __name__ == '__main__':
    main()
