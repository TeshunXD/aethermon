"""Roriawatch, HUD, dialog and runtime-text art (docs/STYLE.md, 'Roriawatch, HUD and dialogs').

Every costume keeps the name, size and rotation centre the scripts expect; only the pictures change.
Flat palette fills with hard edges (only text is anti-aliased); icons are pixel art scaled 4x.

    python3 tools/watch_art.py base.sb3 OUT_DIR     # writes a contact sheet of everything to OUT_DIR
"""
import io
import json
import os
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from palette import C  # noqa: E402

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts') + os.sep
RES = 2                                     # costume px per stage unit

# screen colours (refs: party blue, bag gold)
PARTY, ITEMS, SETTINGS = C['sky'], C['amber'], C['night']
TAB_ON = {'1': (C['sky'], C['cobalt'], C['ink']), '2': (C['sun'], C['amber'], C['ink']),
          '3': (C['orchid'], C['plum'], C['white'])}
OUTLINE_OF = {}                             # palette colour -> darkest colour of its ramp (icon outlines)
for ramp, line in (('neutral', 'ink'), ('teal', 'abyss'), ('gold', 'soot'), ('red', 'maroon'), ('brown', 'soot'),
                   ('green', 'pine'), ('blue', 'ink'), ('purple', 'night')):
    from palette import RAMPS                # noqa: E402
    for name, _hex in RAMPS[ramp]:
        OUTLINE_OF[C[name]] = C[line]


def russo(size):
    return ImageFont.truetype(FONTS + 'RussoOne-Regular.ttf', int(size))


def saira(size, weight=700):
    f = ImageFont.truetype(FONTS + 'Saira[wdth,wght].ttf', int(size))
    f.set_variation_by_axes([weight, 100])
    return f


def canvas(w, h):
    return Image.new('RGBA', (w, h), (0, 0, 0, 0))


def box(d, xy, fill, border=C['ink'], bw=4, r=8):
    """A flat panel with an ink border."""
    x0, y0, x1, y1 = xy
    d.rounded_rectangle(xy, radius=r, fill=border)
    d.rounded_rectangle((x0 + bw, y0 + bw, x1 - bw, y1 - bw), radius=max(0, r - bw), fill=fill)


def button(d, xy, fill, edge, r=8, border=C['ink']):
    """Ink border, flat fill, a 4 px darker bottom edge (one ramp step down)."""
    x0, y0, x1, y1 = xy
    d.rounded_rectangle(xy, radius=r, fill=border)
    d.rounded_rectangle((x0 + 4, y0 + 4, x1 - 4, y1 - 4), radius=max(0, r - 4), fill=edge)
    d.rounded_rectangle((x0 + 4, y0 + 4, x1 - 4, y1 - 8), radius=max(0, r - 4), fill=fill)


def label(d, xy, s, font, fill, anchor='mm'):
    d.text(xy, s, font=font, fill=fill, anchor=anchor)


# ---------------------------------------------------------------- pixel icons
def pixel(grid, colours, scale=4):
    """grid: list of strings, one char per art px ('.' clear); colours: char -> palette colour.
    Adds the 1 art px outline (darkest colour of the neighbour's ramp) and scales up nearest-neighbour."""
    h, w = len(grid), max(len(r) for r in grid)
    a = np.zeros((h + 2, w + 2, 4), np.uint8)
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch != '.':
                a[y + 1, x + 1] = colours[ch]
    solid = a[..., 3] > 0
    out = a.copy()
    for y in range(h + 2):
        for x in range(w + 2):
            if solid[y, x]:
                continue
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < h + 2 and 0 <= xx < w + 2 and solid[yy, xx]:
                    out[y, x] = OUTLINE_OF.get(tuple(a[yy, xx]), C['ink'])
                    break
    im = Image.fromarray(out)
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


ICONS = {
    # Small Meds: a corked vial, coral tonic, a white cross on the glass, lit from the upper left
    'meds': (['......wwww......',
              '......wttw......',
              '.....gggggg.....',
              '.....gmmffg.....',
              '....gmmfffcg....',
              '...gmfffffffg...',
              '...gmfffffffg...',
              '...gmrrrrrrrg...',
              '...gmrrWWrrdg...',
              '...gmrWWWWrdg...',
              '...gmrWWWWrdg...',
              '...gmrrWWrrdg...',
              '...gmrrrrrrdg...',
              '...grrrrrrddg...',
              '....gddddddg....',
              '.....gggggg.....'],
             {'w': C['wood'], 't': C['tan'], 'g': C['foam'], 'm': C['mint'], 'f': C['white'], 'c': C['mint'],
              'r': C['coral'], 'd': C['red'], 'W': C['white']}),
    # Capture Disc: a disc seen from above at 3/4, cobalt face, sky lit edge, sun rune, iron rim below
    'disc': (['....ssssssss....',
              '..sssbbbbbbsss..',
              '.ssbbbbbbbbbbbs.',
              'ssbbbbbuubbbbbbs',
              'sbbbbbuyyubbbbbs',
              'sbbbbuyccyubbbbb',
              'sbbbbbuyyubbbbbb',
              '.sbbbbbuubbbbbb.',
              '..bbbbbbbbbbbb..',
              'iibbbbbbbbbbbbii',
              'iiiibbbbbbbbiiii',
              '.iiiiiiiiiiiiii.',
              '..llliiiiiilll..',
              '....llllllll....'],
             {'s': C['sky'], 'b': C['cobalt'], 'u': C['amber'], 'y': C['sun'], 'c': C['cream'], 'i': C['stone'],
              'l': C['iron']}),
    # Lab Key: brass key, bow ring on the left
    'key': (['.yyyy...........',
             'ycccay..........',
             'yc..ay..........',
             'yc..ayyyyyyyyyyy',
             'ya..aoooooooooao',
             '.aaao....o.o..o.',
             '..........o.o...',
             '...........o....'],
            {'y': C['sun'], 'c': C['cream'], 'a': C['amber'], 'o': C['ochre']}),
    # HUD: party (a disc), bag (satchel), settings (gear), lock
    'hud_party': (['...ssssss...',
                   '.ssbbbbbbss.',
                   'sbbbbuubbbbs',
                   'sbbbuyyubbbs',
                   'sbbbbuubbbbb',
                   '.sbbbbbbbbb.',
                   'iibbbbbbbbii',
                   '.iiiiiiiiii.',
                   '..llllllll..'],
                  {'s': C['sky'], 'b': C['cobalt'], 'u': C['amber'], 'y': C['sun'], 'i': C['stone'], 'l': C['iron']}),
    'hud_bag': (['....tttt....',
                 '...t....t...',
                 '..wwwwwwww..',
                 '.wttttttttw.',
                 'wttttyyttttw',
                 'wwwwwyywwwww',
                 'wttttttttttw',
                 'wttttttttttw',
                 'wwttttttttww',
                 '.wwwwwwwwww.'],
                {'t': C['tan'], 'w': C['wood'], 'y': C['sun']}),
    'hud_set': (['....ss....',
                 '.s.ssss.s.',
                 '.sssssssi.',
                 '..ss..si..',
                 'sss....sis',
                 'sss....iii',
                 '..si..ii..',
                 '.sssiiiii.',
                 '.i.iiii.i.',
                 '....ii....'],
                {'s': C['silver'], 'i': C['stone']}),
    'lock': (['..iiii..',
              '.i....i.',
              '.i....i.',
              'ssssssss',
              'sssiisss',
              'ssssisss',
              'sssssssl',
              'llllllll'],
             {'i': C['stone'], 's': C['silver'], 'l': C['stone']}),
    # settings rows
    'music': (['....bbbb',
               '....b..b',
               '....b..b',
               '....b..b',
               '.sbbb.sb',
               'sbbbbsbb',
               'bbbb.bbb',
               '.bb...b.'],
              {'b': C['sky'], 's': C['white']}),
    'sfx': (['....a...',
             '...aa.a.',
             'yyaaa..a',
             'yaaaa.a.',
             'yaaaa.a.',
             'yyaaa..a',
             '...aa.a.',
             '....a...'],
            {'a': C['amber'], 'y': C['sun']}),
    'talk': (['.llllll.',
              'llllllll',
              'lgllgllg',
              'llllllll',
              '.llllll.',
              '..ll....',
              '.l......'],
             {'l': C['lime'], 'g': C['grass']}),
    'speed': (['o...o...',
               'oo..oo..',
               'ooo.ooo.',
               'oooooooo',
               'ooo.ooo.',
               'oo..oo..',
               'o...o...'],
              {'o': C['orchid']}),
}


def icon(name, scale=4):
    grid, cols = ICONS[name]
    return pixel(grid, cols, scale)


def paste_centre(img, im, cx, cy):
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


# ---------------------------------------------------------------- Roriawatch window (1200 x 860, centre 600,430)
def st(x, y):
    """stage -> window costume px"""
    return (x + 300) * RES, (215 - y) * RES


TABS = [('1', 'Aethermon', (-126, -14)), ('2', 'Items', (-6, 106)), ('3', 'Settings', (114, 226))]


def window(body, tab, locked=False):
    img = canvas(1200, 860)
    d = ImageDraw.Draw(img)
    box(d, (6, 6, 1193, 853), body, r=12)
    d.rounded_rectangle((22, 22, 1178, 110), radius=8, fill=C['slate'])
    label(d, (44, 66), 'RORIAWATCH', russo(30), C['sun'], 'lm')
    for key, name, (x0, x1) in TABS:
        bx0, by0 = st(x0, 198)
        bx1, by1 = st(x1, 166)
        if locked and key != '3':
            button(d, (bx0, by0, bx1, by1), C['slate'], C['ink'])
            lk = icon('lock', 3)
            f = russo(24)
            tw = d.textlength(name, font=f)
            x = (bx0 + bx1 - tw - lk.width - 8) / 2
            img.alpha_composite(lk, (int(x), int((by0 + by1) / 2 - lk.height / 2 - 2)))
            label(d, (x + lk.width + 8, (by0 + by1) / 2 - 2), name, f, C['foam'], 'lm')
        elif key == tab:
            fill, edge, ink = TAB_ON[key]
            button(d, (bx0, by0, bx1, by1), fill, edge)
            label(d, ((bx0 + bx1) / 2, (by0 + by1) / 2 - 2), name, russo(26), ink)
        else:
            button(d, (bx0, by0, bx1, by1), C['iron'], C['slate'])
            label(d, ((bx0 + bx1) / 2, (by0 + by1) / 2 - 2), name, russo(26), C['white'])
    cx0, cy0 = st(238, 197)
    cx1, cy1 = st(294, 167)
    button(d, (cx0, cy0, min(cx1, 1176), cy1), C['red'], C['maroon'])
    label(d, ((cx0 + min(cx1, 1176)) / 2, (cy0 + cy1) / 2 - 2), 'Close', russo(26), C['white'])
    return img, d


CARD_CENTRES = [(-148, 104), (148, 80), (-148, -4), (148, -28), (-148, -112), (148, -136)]


def card_rect(cx, cy):
    x, y = st(cx, cy)
    return x - 288 + 4, y - 104 + 4, x + 288 - 4, y + 104 - 4


def w_party():
    img, d = window(PARTY, '1')
    for cx, cy in CARD_CENTRES:
        r = card_rect(cx, cy)
        box(d, r, C['cobalt'])
        label(d, ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2), 'Empty', saira(24), C['silver'])
    label(d, (600, 828), 'Click an Aethermon or press Enter to see its summary', saira(20), C['ink'])
    return img


def w_bag():
    img, d = window(ITEMS, '2')
    box(d, (16, 114, 412, 838), C['honey'])
    label(d, (214, 130), 'TEAM', saira(20), C['ink'])
    box(d, (436, 114, 1184, 624), C['honey'])
    label(d, (810, 130), 'BAG', saira(20), C['ink'])
    box(d, (436, 638, 1184, 838), C['ink'], border=C['ink'])
    d.rounded_rectangle((444, 646, 1176, 830), radius=4, fill=C['slate'])
    ux0, uy0 = st(192, -168)
    ux1, uy1 = st(284, -196)
    button(d, (ux0, uy0, ux1, uy1), C['grass'], C['moss'])
    label(d, ((ux0 + ux1) / 2, (uy0 + uy1) / 2 - 2), 'Use', russo(26), C['white'])
    return img


SET_ROWS = [('Music', 'music', 102), ('Sound FX', 'sfx', 48), ('Text sound', 'talk', -6), ('Text speed', 'speed', -60)]


def w_set(locked=False):
    img, d = window(SETTINGS, '3', locked)
    for name, ic, y in SET_ROWS:
        x0, y0 = st(-230, y + 21)
        x1, y1 = st(226, y - 21)
        box(d, (x0, y0, x1, y1), C['slate'])
        paste_centre(img, icon(ic), x0 + 40, (y0 + y1) / 2)
        label(d, (x0 + 76, (y0 + y1) / 2 - 2), name, russo(28), C['white'], 'lm')
        if ic != 'speed':
            for sx, glyph in ((-22, '-'), (214, '+')):
                bx, by = st(sx, y)
                button(d, (bx - 24, by - 24, bx + 24, by + 24), C['iron'], C['slate'], r=6)
                gw = 16
                d.rectangle((bx - gw / 2, by - 4, bx + gw / 2 - 1, by - 1), fill=C['white'])
                if glyph == '+':
                    d.rectangle((bx - 2, by - 2 - gw / 2 + 2, bx + 1, by - 2 + gw / 2 - 1), fill=C['white'])
    label(d, (st(-230, 0)[0], st(0, -111)[1]), 'Click or drag a slider  ·  W/S pick a row  ·  A/D adjust',
          saira(20), C['silver'], 'lm')
    rx0, ry0 = st(114, -101)
    rx1, ry1 = st(228, -121)
    button(d, (rx0, ry0 - 4, rx1, ry1 + 4), C['iron'], C['slate'], r=6)
    label(d, ((rx0 + rx1) / 2, (ry0 + ry1) / 2 - 2), 'Reset defaults', saira(20), C['white'])
    if locked:
        label(d, (600, 770), 'Aethermon and Items unlock after your first battle', saira(24), C['sun'])
    return img


STATS = [('Attack', C['coral']), ('Defense', C['coral']), ('Sp. Attack', C['sky']), ('Sp. Defense', C['sky']),
         ('Speed', C['lime'])]


def w_sum():
    img, d = window(PARTY, '1')
    button(d, (16, 116, 180, 178), C['cobalt'], C['ink'])
    label(d, (98, 145), '< Back', russo(24), C['white'])
    box(d, (196, 116, 1184, 182), C['cobalt'])
    box(d, (16, 198, 592, 838), C['ink'], border=C['ink'])
    d.rounded_rectangle((20, 202, 588, 834), radius=6, fill=C['slate'])
    label(d, (40, 230), 'Health', saira(24), C['white'], 'lm')
    label(d, (40, 330), 'Energy', saira(24), C['white'], 'lm')
    for i, (name, colour) in enumerate(STATS):
        y0 = 408 + 76 * i
        box(d, (32, y0, 576, y0 + 68), C['iron'], r=6)
        d.rectangle((52, y0 + 22, 75, y0 + 45), fill=C['ink'])
        d.rectangle((56, y0 + 26, 71, y0 + 41), fill=colour)
        label(d, (96, y0 + 32), name, saira(24), C['white'], 'lm')
    box(d, (608, 198, 1184, 838), C['ink'], border=C['ink'])
    d.rounded_rectangle((612, 202, 1180, 834), radius=6, fill=C['slate'])
    for y, s in ((602, 'Personality:'), (654, 'Met at:'), (706, 'Moves')):
        label(d, (636, y), s, saira(22), C['silver'], 'lm')
    return img


# ---------------------------------------------------------------- runtime pieces (Font sprite costumes)
def card():
    img = canvas(576, 208)
    box(ImageDraw.Draw(img), (4, 4, 571, 203), C['cobalt'])
    return img


def tile():
    img = canvas(232, 180)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((2, 2, 229, 177), radius=8, fill=C['ink'])
    d.rounded_rectangle((6, 6, 225, 173), radius=4, fill=C['foam'])
    d.rounded_rectangle((6, 6, 225, 169), radius=4, fill=C['mint'])
    return img


def lrow(selected=False):
    w, h = (388, 108) if selected else (380, 100)
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    if selected:
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=10, fill=C['white'])
        box(d, (4, 4, w - 5, h - 5), C['stone'], r=8)
    else:
        box(d, (4, 4, w - 5, h - 5), C['iron'], r=8)
    return img


def item_icon(name):
    img = canvas(96, 96)
    paste_centre(img, icon(name), 48, 48)
    return img


def bar(n, width, kind, chip):
    img = canvas(width, 36)
    d = ImageDraw.Draw(img)
    x0 = 0
    if chip:
        d.rounded_rectangle((0, 2, 58, 33), radius=6, fill=C['ink'])
        label(d, (29, 17), 'HP', saira(18), C['white'])
        x0 = 64
    d.rectangle((x0, 6, width - 1, 29), fill=C['ink'])
    d.rectangle((x0 + 2, 8, width - 3, 27), fill=C['slate'])
    inner = width - 3 - (x0 + 2)
    fill_w = round(inner * n / 20)
    if kind == 'en':
        colour, low = C['orchid'], C['plum']
    else:
        colour, low = (C['lime'], C['grass']) if n > 10 else (C['sun'], C['amber']) if n > 4 else (C['coral'], C['red'])
    if fill_w > 0:
        d.rectangle((x0 + 2, 8, x0 + 2 + fill_w - 1, 27), fill=colour)
        d.rectangle((x0 + 2, 24, x0 + 2 + fill_w - 1, 27), fill=low)
    return img


TYPES = {'Fire': ('red', 'maroon', 'white'), 'Water': ('sky', 'cobalt', 'ink'), 'Plant': ('grass', 'moss', 'white'),
         'Electric': ('sun', 'amber', 'ink'), 'Dark': ('night', 'ink', 'white'), 'Light': ('cream', 'sun', 'ink'),
         'Ice': ('mint', 'foam', 'ink'), 'Air': ('foam', 'lagoon', 'ink'), 'Bug': ('lime', 'grass', 'ink')}


def type_badge(t):
    fill, edge, ink = TYPES[t]
    img = canvas(200, 56)
    d = ImageDraw.Draw(img)
    button(d, (2, 2, 197, 53), C[fill], C[edge])
    label(d, (100, 26), t, russo(26), C[ink])
    return img


# ---------------------------------------------------------------- settings widgets, highlights
def slider(k):
    img = canvas(440, 52)
    d = ImageDraw.Draw(img)
    kx = round(36 + 36.8 * k)
    d.rectangle((18, 18, 421, 33), fill=C['ink'])
    d.rectangle((20, 20, 419, 31), fill=C['slate'])
    if kx > 20:
        d.rectangle((20, 20, kx, 31), fill=C['amber'])
        d.rectangle((20, 28, kx, 31), fill=C['honey'])
    box(d, (kx - 24, 10, kx + 24, 41), C['white'], r=6)
    label(d, (kx, 25), str(k * 10), saira(18), C['ink'])
    return img


SPEEDS = ['Slow', 'Normal', 'Fast', 'Instant']


def speed_pills(sel):
    img = canvas(480, 44)
    d = ImageDraw.Draw(img)
    for i, s in enumerate(SPEEDS):
        on = i + 1 == sel
        button(d, (i * 120 + 4, 0, i * 120 + 115, 43), C['amber'] if on else C['iron'],
               C['honey'] if on else C['slate'], r=6)
        label(d, (i * 120 + 60, 20), s, saira(20), C['ink'] if on else C['white'])
    return img


def highlight(w, h, r=12):
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=r, outline=C['white'], width=4)
    d.rectangle((0, r, 5, h - 1 - r), fill=C['white'])
    return img


# ---------------------------------------------------------------- HUD: left MENU strip (stage x -320..-248)
HUD_W, HUD_H = 144, 368              # costume px; centre (72, 184) sits at stage (-284, 0)
HUD_X, HUD_Y = -284, 0
HUD_BUTTONS = [('Aethermon', 'hud_party', 58), ('Items', 'hud_bag', 0), ('Settings', 'hud_set', -58)]   # stage y
HUD_BTN = 20                          # half size of a button, stage px (button centre x = -292)
HUD_BTN_X = -292
HUD_STRIP_RIGHT = -260                # the strip body ends here, then the MENU tab to -248


def hud(hover, locked):
    img = canvas(HUD_W, HUD_H)
    d = ImageDraw.Draw(img)

    def px(x, y):
        return (x - HUD_X) * RES + HUD_W / 2, (HUD_Y - y) * RES + HUD_H / 2

    # strip body (runs off the left edge) and the MENU tab on its right side
    sx1 = px(HUD_STRIP_RIGHT, 0)[0]
    box(d, (-20, 4, sx1, HUD_H - 5), C['cobalt'], r=10)
    tx0, tx1 = sx1 - 4, HUD_W - 1
    box(d, (tx0, 64, tx1, HUD_H - 65), C['sky'], r=8)
    f = russo(20)
    word = canvas(240, 40)
    ImageDraw.Draw(word).text((120, 20), 'MENU', font=f, fill=C['ink'], anchor='mm')
    word = word.rotate(-90, expand=True).crop(word.rotate(-90, expand=True).getbbox())
    img.alpha_composite(word, (int((tx0 + tx1) / 2 - word.width / 2 + 2), int(HUD_H / 2 - word.height / 2)))
    for i, (name, ic, y) in enumerate(HUD_BUTTONS):
        off = locked and i < 2
        cx, cy = px(HUD_BTN_X, y + 6)
        b = HUD_BTN * RES
        on = hover == i + 1 and not off
        if off:
            button(d, (cx - b, cy - b, cx + b, cy + b - 6), C['slate'], C['ink'], r=6)
            paste_centre(img, icon('lock', 3), cx, cy - 4)
        else:
            button(d, (cx - b, cy - b, cx + b, cy + b - 6), C['sky'] if on else C['iron'],
                   C['cobalt'] if on else C['slate'], r=6)
            if on:
                d.rectangle((cx - b + 4, cy - b + 4, cx - b + 9, cy + b - 14), fill=C['white'])
            paste_centre(img, icon(ic, 3), cx, cy - 4)
        label(d, (cx, cy + b + 6), name, saira(18), C['foam'] if off else C['white'])
    return img


def hud_hit(i):
    """Stage rectangle of HUD button i (1-3): x0, x1, y0, y1 (the icon square plus its label)."""
    y = HUD_BUTTONS[i - 1][2]
    return HUD_BTN_X - HUD_BTN, HUD_BTN_X + HUD_BTN, y - 26, y + 26


# ---------------------------------------------------------------- watch device (1280 x 960 at the stage centre)
DEV = (364, 210, 909, 791)
SCREEN = (420, 266, 853, 735)


def device(screen_fill):
    img = canvas(1280, 960)
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = DEV
    for k, (y, h) in enumerate(((470, 24), (510, 24))):
        d.rectangle((x0 - 14, y - h / 2, x0 + 4, y + h / 2), fill=C['ink'])
        d.rectangle((x0 - 10, y - h / 2 + 4, x0 + 4, y + h / 2 - 4), fill=C['sky'])
    d.rectangle((x1 - 4, 432, x1 + 18, 484), fill=C['ink'])
    d.rectangle((x1 - 4, 436, x1 + 14, 480), fill=C['stone'])
    d.rectangle((x1 - 4, 436, x1 + 14, 446), fill=C['silver'])
    d.rounded_rectangle(DEV, radius=56, fill=C['ink'])
    d.rounded_rectangle((x0 + 4, y0 + 4, x1 - 4, y1 - 4), radius=52, fill=C['stone'])
    d.rounded_rectangle((x0 + 4, y0 + 4, x1 - 12, y1 - 12), radius=52, fill=C['silver'])
    d.rounded_rectangle((SCREEN[0] - 8, SCREEN[1] - 8, SCREEN[2] + 8, SCREEN[3] + 8), radius=36, fill=C['ink'])
    d.rounded_rectangle(SCREEN, radius=30, fill=screen_fill)
    return img, d


def wordmark(img, d, cx, cy):
    """The Roriawatch mark: a sun chevron over a short bar (pixel art)."""
    mark = pixel(['yyyyyyyy',
                  'yyyyyyyy',
                  '.yyyyyy.',
                  '..yyyy..',
                  '...yy...'], {'y': C['sun']}, 6)
    paste_centre(img, mark, cx, cy)


def boot(step):
    img, d = device(C['ink'])
    cx, cy = (SCREEN[0] + SCREEN[2]) / 2, (SCREEN[1] + SCREEN[3]) / 2
    wordmark(img, d, cx, cy - 30)
    d.rectangle((cx - 60, cy + 40, cx + 59, cy + 47), fill=C['slate'])
    if step:
        d.rectangle((cx - 60, cy + 40, cx - 60 + 40 * step - 1, cy + 47), fill=C['sun'])
    return img


def welcome():
    img, d = device(C['ink'])
    cx = (SCREEN[0] + SCREEN[2]) / 2
    label(d, (cx, 356), 'Welcome', russo(44), C['white'])
    label(d, (cx, 400), 'Enter your name', saira(22), C['silver'])
    d.rectangle((cx - 144, 478, cx + 143, 481), fill=C['stone'])
    return img


def dark():
    return device(C['ink'])[0]


def id_card(player):
    img, d = device(C['white'])
    # header band (stage y 34..12, x -94..94); the player's name is drawn at (48, 23) in white
    d.rectangle((452, 412, 829, 456), fill=C['coral'])
    d.rectangle((452, 452, 829, 456), fill=C['red'])
    label(d, (472, 434), 'Roria ID', russo(26), C['white'], 'lm')
    rows = ['ID:', 'Coins:', '', '', '', '']
    for i, s in enumerate(rows):
        y0 = 476 + 26 * i
        d.rectangle((468, y0, 669, y0 + 20), fill=C['ink'])
        d.rectangle((470, y0 + 2, 667, y0 + 18), fill=C['slate'] if s else C['iron'])
        if s:
            label(d, (476, y0 + 10), s, saira(18), C['white'], 'lm')
    label(d, (661, 476 + 26 + 10), '0', saira(18), C['white'], 'rm')
    pl = player.crop(player.getbbox())
    pl = pl.resize((pl.width * 2 // 2, pl.height * 2 // 2), Image.NEAREST)
    paste_centre(img, pl, 760, 560)
    d.rectangle((452, 688, 829, 744), fill=C['coral'])
    d.rectangle((452, 688, 829, 691), fill=C['red'])
    label(d, (466, 718), 'Medals', saira(20), C['white'], 'lm')
    for k in range(8):
        x = 540 + 36 * k
        d.rectangle((x, 702, x + 27, 731), fill=C['red'])
        d.rectangle((x + 2, 704, x + 25, 729), fill=C['maroon'])
    return img


def cover():
    img, d = device(C['amber'])
    cx, cy = (SCREEN[0] + SCREEN[2]) / 2, (SCREEN[1] + SCREEN[3]) / 2
    box(d, (cx - 170, cy - 150, cx + 170, cy + 150), C['ink'], r=12)
    globe = pixel(['...ssss...',
                   '.ssbsbss..',
                   'sbbssbbbs.',
                   'sssssssss.',
                   'bbsbbbsbb.',
                   'sssssssss.',
                   'sbbbsbbbs.',
                   '.ssbsbss..',
                   '...ssss...'], {'s': C['sun'], 'b': C['ochre']}, 10)
    paste_centre(img, globe, cx, cy)
    return img


# ---------------------------------------------------------------- dialogs, call card, objective, title card
def dialog(kind, arrow=None):
    img = canvas(1280, 960)
    d = ImageDraw.Draw(img)
    if kind == 'box':
        box(d, (180, 28, 1100, 156), C['cream'], r=12)
        if arrow is not None:
            ay = 112 + arrow
            d.polygon([(1046, ay), (1074, ay), (1060, ay + 16)], fill=C['coral'])
            d.rectangle((1046, ay + 16, 1074, ay + 19), fill=(0, 0, 0, 0))
    else:
        box(d, (192, 28, 848, 204), C['cream'], r=12)
        box(d, (872, 28, 1064, 184), C['cream'], r=12)
        for i, s in enumerate(('Yes', 'No')):
            y = 72 + 68 * i
            on = (arrow == 'yes' and i == 0) or (arrow == 'no' and i == 1)
            label(d, (968, y), s, russo(30), C['ink'] if on else C['stone'])
            if on:
                d.polygon([(900, y - 12), (900, y + 12), (916, y)], fill=C['coral'])
    return img


def call_card():
    img = canvas(532, 160)
    d = ImageDraw.Draw(img)
    box(d, (4, 4, 527, 155), C['ink'], border=C['cream'], r=12)
    box(d, (28, 32, 124, 128), C['sea'], r=8)
    label(d, (76, 78), 'M', russo(52), C['white'])
    label(d, (148, 56), 'Roriawatch call', saira(20), C['silver'], 'lm')
    label(d, (148, 96), 'Mom', russo(38), C['white'], 'lm')
    d.rectangle((464, 64, 487, 87), fill=C['pine'])
    d.rectangle((468, 68, 483, 83), fill=C['lime'])
    return img


OBJECTIVES = {'dig': 'Go to the Mitis Dig Site', 'lab': 'Go to the Aethermon Laboratory', 'gale': 'Travel to Gale Forest'}


def objective(key):
    img = canvas(600, 108)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 589, 91), fill=C['ink'])
    d.rectangle((4, 4, 585, 87), fill=C['slate'])
    d.rectangle((4, 4, 15, 87), fill=C['coral'])
    label(d, (36, 27), 'OBJECTIVE', saira(20), C['sun'], 'lm')
    label(d, (36, 60), OBJECTIVES[key], russo(30), C['white'], 'lm')
    return img


TITLES = {'mitis_town': 'MITIS TOWN', 'mitis_dig': 'MITIS DIG SITE'}


def title_card(key):
    img = canvas(720, 160)
    d = ImageDraw.Draw(img)
    f = russo(72)
    s = TITLES[key]
    d.text((40, 84), s, font=f, fill=C['ink'], anchor='lm')          # 6 px drop, straight down
    d.text((40, 78), s, font=f, fill=C['cream'], anchor='lm')
    w = d.textlength(s, font=f)
    d.rectangle((40, 128, 40 + w, 135), fill=C['ink'])
    d.rectangle((40, 128, 40 + w, 131), fill=C['sun'])
    return img


# ---------------------------------------------------------------- glyphs (Font sprite, 52 px tall, centre (3, 26))
GLYPHS = list('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789') + \
    ['.', ',', '!', '?', "'", '"', '-', ':', ';', '(', ')', '/', '&', '%', '+', '*', '#', '@', '~', '_', '=', '<', '>',
     '[', ']']
GLYPH_EM, GLYPH_BASE, GLYPH_H = 32, 36, 52


def glyphs():
    """name -> (image, advance in stage px)"""
    f = saira(GLYPH_EM, 700)
    out = {}
    for ch in GLYPHS:
        adv = f.getlength(ch)
        w = int(np.ceil(adv)) + 8
        img = canvas(w, GLYPH_H)
        ImageDraw.Draw(img).text((3, GLYPH_BASE), ch, font=f, fill=C['ink'], anchor='ls')
        out[ch] = (img, round(adv / RES + 0.25, 3))       # +0.25 stage px tracking
    return out


# ---------------------------------------------------------------- everything, by target
def all_costumes(player):
    """[(target, costume name, image, rotation centre)]; all at bitmap resolution 2."""
    out = []
    add = lambda t, n, im, c: out.append((t, n, im, c))   # noqa: E731
    for n, im in (('w_party', w_party()), ('w_bag', w_bag()), ('w_set', w_set()), ('w_set_lk', w_set(True)),
                  ('w_sum', w_sum())):
        add('WatchUI2', n, im, (600, 430))
    add('RowHL', 'hls', highlight(928, 92), (464, 46))
    add('RowHL', 'hlc', highlight(588, 220), (294, 110))
    add('RowHL', 'hlt', highlight(252, 200), (126, 100))
    for t in ('SetS1', 'SetS2', 'SetS3'):
        for k in range(11):
            add(t, f's{k}', slider(k), (220, 26))
    for k in range(1, 5):
        add('SetS4', f'sp{k}', speed_pills(k), (240, 22))
    for locked in (False, True):
        for hv in range(4):
            add('HudBar', f'hud{hv}' + ('L' if locked else ''), hud(hv, locked), (HUD_W // 2, HUD_H // 2))
    add('Font', 'card', card(), (288, 104))
    add('Font', 'tile', tile(), (116, 90))
    add('Font', 'lrow', lrow(), (190, 50))
    add('Font', 'lrowsel', lrow(True), (194, 54))
    for i, n in enumerate(('meds', 'disc', 'key'), 1):
        add('Font', f'it{i}', item_icon(n), (48, 48))
    for n in range(21):
        add('Font', f'hp{n}', bar(n, 408, 'hp', True), (204, 18))
        add('Font', f'bh{n}', bar(n, 548, 'hp', False), (274, 18))
        add('Font', f'be{n}', bar(n, 548, 'en', False), (274, 18))
    for t in TYPES:
        add('Font', f'ty_{t}', type_badge(t), (100, 28))
    for k in range(3):
        add('WatchUI', f'boot{k}', boot(k), (640, 480))
    add('WatchUI', 'welcome', welcome(), (640, 480))
    add('WatchUI', 'dark', dark(), (640, 480))
    add('WatchUI', 'id', id_card(player), (640, 480))
    add('WatchUI', 'cover', cover(), (640, 480))
    add('Dialog', 'box', dialog('box'), (640, 480))
    add('Dialog', 'box_a', dialog('box', 0), (640, 480))
    add('Dialog', 'box_b', dialog('box', 4), (640, 480))
    for n, a in (('ask', None), ('ask_yes', 'yes'), ('ask_no', 'no')):
        add('Dialog', n, dialog('ask', a), (640, 480))
    add('CallCard', 'call', call_card(), (266, 80))
    for k in OBJECTIVES:
        add('Objective', k, objective(k), (300, 54))
    for k in TITLES:
        add('TitleCard', k, title_card(k), (360, 80))
    return out


def player_image(sb3):
    z = zipfile.ZipFile(sb3)
    p = json.loads(z.read('project.json'))
    c = next(t for t in p['targets'] if t['name'] == 'Player')['costumes'][0]
    return Image.open(io.BytesIO(z.read(c['md5ext']))).convert('RGBA')


def main(sb3, out):
    os.makedirs(out, exist_ok=True)
    costumes = all_costumes(player_image(sb3))
    g = glyphs()
    pics = []
    for t, n, im, _c in costumes:
        if t in ('SetS2', 'SetS3') or (t == 'Font' and n[:2] in ('hp', 'bh', 'be') and n[2:] not in ('20', '8', '3')):
            continue
        pics.append(im.crop(im.getbbox()) if im.getbbox() else im)
    word = canvas(sum(im.width for im, _a in g.values()), GLYPH_H)
    x = 0
    for im, _a in g.values():
        word.alpha_composite(im, (x, 0))
        x += im.width
    pics.append(word)
    place, x, y, rowh, W = [], 10, 10, 0, 2400
    for pic in pics:
        if x + pic.width > W - 10:
            x, y, rowh = 10, y + rowh + 10, 0
        place.append((pic, x, y))
        x, rowh = x + pic.width + 10, max(rowh, pic.height)
    sheet = Image.new('RGBA', (W, y + rowh + 10), C['grass'])
    for pic, x, y in place:
        sheet.alpha_composite(pic, (x, y))
    sheet.save(os.path.join(out, 'watch_sheet.png'))
    print(f'{len(costumes)} costumes, {len(g)} glyphs -> {out}/watch_sheet.png')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
