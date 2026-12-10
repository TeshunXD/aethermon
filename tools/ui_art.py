"""Battle menu and starter-card art, drawn in code (style notes: docs/STYLE_FROM_REFS.md).

Battle menu (BMenuUI): one costume per highlighted state, all the same size so the sprite can sit
at one place for both menus.
  m1..m4      command cluster: Fight / Items / Aethermon / Run, highlighted 1..4
  mv<s>_<k>   moves for starter s: 4 moves in a 2 x 2 grid over Wait / Rest / Cancel, highlighted k
Button rectangles live in COMMANDS / MOVES (stage units, relative to the menu sprite's centre);
build.py uses the same numbers for the mouse hit boxes.

Starter cards (StarterCard card1..card7): name, type badge, description, moves and Choose button.

Info panels like the refs: a dark slate slanted panel with a type-colour stripe, the name, HP / EN
tags (PanelE <enemy>, PanelP p1..p7); the bars (hp0..hp40, en0..en40) and the level text
(lv1..lv30) are separate sprites that ride on the panel at fixed offsets (see build.py).
Items menu (BItemsUI bi1..bi3): three buttons on the rows the Director's hit boxes use.

usage: ui_art.py <out_dir>
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, '..', 'fonts')
BOLD = os.path.join(FONTS, 'Poppins-Bold.ttf')
BODY = os.path.join(FONTS, 'Montserrat[wght].ttf')

RES = 2                       # costume pixels per stage unit
SS = 2                        # supersampling for smooth edges
MENU_W, MENU_H = 420, 150     # stage units
OUTLINE = (24, 28, 44)

# (label, colour) and rectangles (cx, cy, w, h) relative to the menu centre, in stage units
# honeycomb like the refs: Fight above Run, Items and Aethermon tucked into the gaps at the sides
COMMANDS = [('Fight', '#e04a4a', (0, 22, 140, 40)), ('Items', '#e0902c', (-128, 0, 140, 40)),
            ('Aethermon', '#3a78c8', (128, 0, 140, 40)), ('Run', '#2e9a7a', (0, -22, 140, 40))]
MOVES = [(-84, 46, 160, 36), (84, 46, 160, 36), (-84, 6, 160, 36), (84, 6, 160, 36),
         (-112, -36, 104, 30), (0, -36, 104, 30), (112, -36, 104, 30)]
EXTRA = [('Wait', '#7a52c0'), ('Rest', '#7a52c0'), ('Cancel', '#5f6478')]
COSTS = [5, 10, 14, 8]

STARTERS = [   # name, type, card colour, accent, title colour, description, moves
    ('Cindrel', 'FIRE', '#f8a082', '#e2563c', '#452c24',
     'Its tail never stops smoldering. Cindrel curls up beside its trainer on cold nights and keeps the whole camp warm.',
     ['Scratch', 'Ember Strike', 'Flame Tail', 'Cinder Guard']),
    ('Dripling', 'WATER', '#78dee2', '#1e8cc4', '#213e3f',
     'Dripling loves company and blows bubbles when it is happy. It can spend a whole day splashing in puddles.',
     ['Splash', 'Bubble Burst', 'Tidal Slam', 'Mist Veil']),
    ('Sproutle', 'PLANT', '#84dc96', '#349654', '#243d2a',
     'Sproutle naps in the sun to soak up energy. At night the sprout on its head glows softly and it turns lively.',
     ['Vine Whip', 'Leaf Cutter', 'Seed Bomb', 'Bark Guard']),
    ('Zaprat', 'ELECTRIC', '#f8e096', '#d6a014', '#453e2a',
     'Static crackles along its huge ears whenever it gets excited. Zaprat stores sparks in its tail and lets them out in a burst.',
     ['Spark', 'Static Bolt', 'Thunder Fang', 'Static Shell']),
    ('Dusklet', 'DARK', '#b0a0ec', '#6446be', '#312c42',
     'A curious little thief of the night. Dusklet loves shiny things and tucks them away in its secret hideout.',
     ['Nip', 'Shadow Claw', 'Night Dive', 'Dark Veil']),
    ('Glimmo', 'LIGHT', '#e2e4e8', '#969aa8', '#3f3f40',
     "Glimmo's ears gleam like lanterns. Lost travelers say its glow has guided them back to the path more than once.",
     ['Gleam', 'Prism Beam', 'Radiant Burst', 'Halo Guard']),
    ('Frostle', 'ICE', '#b0defa', '#46a0dc', '#313e46',
     'Its thick fur stays cold even in summer. Frostles roll down snowy slopes in tumbling bundles, chasing each other.',
     ['Frost Nip', 'Ice Shard', 'Blizzard Roll', 'Snow Coat']),
]


def rgb(h, a=255):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def mix(c, d, t):
    return tuple(round(a + (b - a) * t) for a, b in zip(c, d))


def font(path, size, weight=None):
    f = ImageFont.truetype(path, size)
    if weight:
        f.set_variation_by_axes([weight])
    return f


class Canvas:
    """Draws in stage units; y grows upward from the centre, like Scratch."""
    def __init__(self, w, h):
        self.w, self.h, self.k = w, h, RES * SS
        self.im = Image.new('RGBA', (w * self.k, h * self.k), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def pt(self, x, y):
        return ((x + self.w / 2) * self.k, (self.h / 2 - y) * self.k)

    def hexagon(self, cx, cy, w, h, fill, selected=False):
        k, i = self.k, h * 0.42
        def poly(grow, dy=0):
            x0, x1, y0, y1 = cx - w / 2 - grow, cx + w / 2 + grow, cy + h / 2 + grow + dy, cy - h / 2 - grow + dy
            return [self.pt(*p) for p in ((x0 + i, y0), (x1 - i, y0), (x1, cy + dy), (x1 - i, y1), (x0 + i, y1), (x0, cy + dy))]
        base = rgb(fill)
        if selected:
            base = mix(base, (255, 255, 255, 255), 0.18)
        self.d.polygon(poly(1.5, -3), fill=(10, 12, 24, 110))                       # drop shadow
        self.d.polygon(poly(2.5 if selected else 1.5), fill=(255, 255, 255, 255) if selected else rgb('#181c2c'))
        self.d.polygon(poly(0), fill=mix(base, (0, 0, 0, 255), 0.12))              # lower half: shade
        top = poly(0)
        top = [top[0], top[1], top[2], top[5]]
        self.d.polygon(top, fill=base)                                              # upper half: base
        self.d.line([top[3], top[2]], fill=mix(base, (255, 255, 255, 255), 0.25), width=k)

    def text(self, x, y, s, path, size, fill='#ffffff', stroke=0, weight=None, anchor='mm'):
        f = font(path, round(size * self.k), weight)
        self.d.text(self.pt(x, y), s, font=f, fill=rgb(fill) if isinstance(fill, str) else fill, anchor=anchor,
                    stroke_width=round(stroke * self.k), stroke_fill=OUTLINE)

    def circle(self, x, y, r, fill, ring=None):
        (px, py), k = self.pt(x, y), self.k
        if ring:
            self.d.ellipse((px - (r + 1.5) * k, py - (r + 1.5) * k, px + (r + 1.5) * k, py + (r + 1.5) * k), fill=rgb(ring))
        self.d.ellipse((px - r * k, py - r * k, px + r * k, py + r * k), fill=rgb(fill))

    def image(self):
        return self.im.resize((self.w * RES, self.h * RES), Image.LANCZOS)


def command_menu(sel):
    c = Canvas(MENU_W, MENU_H)
    for k, (label, colour, (x, y, w, h)) in enumerate(COMMANDS, 1):
        c.hexagon(x, y, w, h, colour, selected=k == sel)
        c.text(x, y + 1, label, BOLD, 17, stroke=1.6)
    return c.image()


def move_menu(starter, sel):
    name, typ, _card, accent, _title, _desc, moves = STARTERS[starter - 1]
    c = Canvas(MENU_W, MENU_H)
    for k, (x, y, w, h) in enumerate(MOVES, 1):
        if k <= 4:
            c.hexagon(x, y, w, h, accent, selected=k == sel)
            c.circle(x - w / 2 + 25, y, 10, '#1c2236', ring='#ffffff')
            c.text(x - w / 2 + 25, y + 0.5, str(COSTS[k - 1]), BOLD, 11)
            c.text(x + 10, y + 1, moves[k - 1], BOLD, 14, stroke=1.4)
        else:
            label, colour = EXTRA[k - 5]
            c.hexagon(x, y, w, h, colour, selected=k == sel)
            c.text(x, y + 1, label, BOLD, 13, stroke=1.3)
    return c.image()


ENEMIES = {'bramblor': ('Bramblor', '#349654'), 'pipsqueet': ('Pipsqueet', '#4088c8'),
           'grubbit': ('Grubbit', '#7ab83c'), 'mothmallow': ('Mothmallow', '#9e7ccc')}
SLATE, SLATE_TOP, SLATE_EDGE = '#3a3f4e', '#474d5e', '#1c1f28'
BAR_W, BAR_H = 180, 9                                       # stage units, centred on the sprite
HP_COLOURS = [(5, '#e85a46'), (10, '#ecbc3c'), (40, '#4fd66a')]   # last frame of each band, as before


def panel(name, accent):
    """240 x 70 stage units; bars at (+10, +2) and (+10, -13), level text at (+88, +19)."""
    c = Canvas(240, 70)
    k = c.k
    pts = lambda grow: [c.pt(-117 - grow, 33 + grow), c.pt(117 + grow, 33 + grow), c.pt(103 + grow, -33 - grow),
                        c.pt(-117 - grow, -33 - grow)]
    c.d.polygon([(x + 2 * k, y + 3 * k) for x, y in pts(1.5)], fill=(10, 12, 20, 90))          # drop shadow
    c.d.polygon(pts(1.5), fill=rgb(SLATE_EDGE))
    c.d.polygon(pts(0), fill=rgb(SLATE))
    top = pts(0)
    c.d.polygon([top[0], top[1], c.pt(110, 6), c.pt(-117, 6)], fill=rgb(SLATE_TOP))          # lit upper half
    c.d.line([c.pt(-117, 32), c.pt(116, 32)], fill=rgb('#6a7186'), width=k)
    c.d.rectangle((*c.pt(-117, 33), *c.pt(-109, -33)), fill=rgb(accent))                     # type stripe
    c.text(-100, 19, name, BOLD, 16, anchor='lm', stroke=1.2)
    for y, label, fill in ((2, 'HP', '#d8dce6'), (-13, 'EN', '#c8b4f4')):
        x0, x1 = c.pt(-99, y + 5)[0], c.pt(-82, y - 5)[0]
        c.d.rounded_rectangle((x0, c.pt(0, y + 5)[1], x1, c.pt(0, y - 5)[1]), 3 * k, fill=rgb(fill))
        c.text(-90.5, y, label, BOLD, 7.5, fill=SLATE_EDGE)
    return c.image()


def bar(kind, n):
    """hp<n> / en<n>, n of 40 filled: dark track, bright fill with a light top edge."""
    c = Canvas(BAR_W, BAR_H)
    k = c.k
    fill = '#a66ef0' if kind == 'en' else next(col for top, col in HP_COLOURS if n <= top)
    box = lambda x0, y0, x1, y1: (*c.pt(x0, y0), *c.pt(x1, y1))
    c.d.rounded_rectangle(box(-90, 4.5, 90, -4.5), 4.5 * k, fill=rgb(SLATE_EDGE))
    c.d.rounded_rectangle(box(-88.5, 3, 88.5, -3), 3 * k, fill=rgb('#262a36'))
    if n:
        w = 177 * n / 40
        c.d.rounded_rectangle(box(-88.5, 3, -88.5 + max(w, 6), -3), 3 * k, fill=rgb(fill))
        c.d.rounded_rectangle(box(-87.5, 2, -88.5 + max(w, 6) - 1, 0.5), 1.5 * k,
                              fill=mix(rgb(fill), (255, 255, 255, 255), 0.45))
    return c.image()


def badge(lv):
    """30 x 18 stage units: 'Lv. N' in white, right-aligned, like the refs."""
    c = Canvas(30, 18)
    c.text(14, 0, f'Lv.{lv}', BOLD, 12, anchor='rm', stroke=1.1)
    return c.image()


ITEMS = [('Small Meds', '#3fa86a'), ('Capture Disc', '#3a78c8'), ('Cancel', '#5f6478')]
ITEM_ROWS = [(0, 33, 236, 32), (0, -5, 236, 32), (0, -43, 236, 32)]   # Director hit boxes, sprite at (175, -60)


def items_menu(sel):
    """276 x 146 stage units. The counts ('x3') are drawn by the Font sprite at x 262 (+87 here)."""
    c = Canvas(276, 146)
    for k, ((label, colour), (x, y, w, h)) in enumerate(zip(ITEMS, ITEM_ROWS), 1):
        c.hexagon(x, y, w, h, colour, selected=k == sel)
        c.text(x - 92, y + 1, label, BOLD, 15, anchor='lm', stroke=1.4)
    return c.image()


def wrap(draw, s, f, width):
    lines, line = [], ''
    for word in s.split():
        test = (line + ' ' + word).strip()
        if draw.textlength(test, font=f) <= width:
            line = test
        else:
            lines.append(line)
            line = word
    return lines + [line]


def card(starter):
    """452 x 592 px (226 x 296 stage units at resolution 2), like the hand-made cards it replaces."""
    name, typ, bg, accent, title, desc, _moves = STARTERS[starter - 1]
    k = SS
    W, H = 452 * k, 592 * k
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bgc, acc = rgb(bg), rgb(accent)
    d.rounded_rectangle((14 * k, 18 * k, W - 10 * k, H - 6 * k), 30 * k, fill=(20, 24, 40, 70))          # shadow
    d.rounded_rectangle((8 * k, 8 * k, W - 16 * k, H - 16 * k), 30 * k, fill=mix(bgc, acc, 0.55))         # rim
    d.rounded_rectangle((16 * k, 16 * k, W - 24 * k, H - 24 * k), 24 * k, fill=bgc)
    d.rounded_rectangle((26 * k, 26 * k, W - 34 * k, H - 34 * k), 18 * k, outline=mix(bgc, (255, 255, 255, 255), 0.45),
                        width=3 * k)
    # type icon: white disc with an accent drop
    d.ellipse((46 * k, 48 * k, 94 * k, 96 * k), fill=acc)
    d.ellipse((51 * k, 53 * k, 89 * k, 91 * k), fill=(255, 255, 255, 255))
    d.ellipse((60 * k, 66 * k, 80 * k, 86 * k), fill=acc)
    d.polygon([(62 * k, 72 * k), (70 * k, 56 * k), (78 * k, 72 * k)], fill=acc)
    d.text((110 * k, 72 * k), name, font=font(BOLD, 46 * k), fill=rgb(title), anchor='lm')
    # type badge
    bf = font(BOLD, 17 * k)
    bw = d.textlength(typ, font=bf) + 28 * k
    d.rounded_rectangle((46 * k, 116 * k, 46 * k + bw, 146 * k), 15 * k, fill=acc)
    d.text((60 * k, 131 * k), typ, font=bf, fill=(255, 255, 255, 255), anchor='lm')
    # moves, as small chips under the description
    mf = font(BOLD, 18 * k)
    for i, mv in enumerate(_moves):
        x0, y0 = (46 + (i % 2) * 182) * k, (338 + (i // 2) * 44) * k
        d.rounded_rectangle((x0, y0, x0 + 172 * k, y0 + 36 * k), 10 * k, fill=mix(bgc, (255, 255, 255, 255), 0.5),
                            outline=mix(bgc, acc, 0.6), width=2 * k)
        d.text((x0 + 86 * k, y0 + 18 * k), mv, font=mf, fill=rgb(title), anchor='mm')
    # description
    tf = font(BODY, 22 * k, weight=500)
    y = 162 * k
    for line in wrap(d, desc, tf, 360 * k):
        d.text((50 * k, y), line, font=tf, fill=rgb(title))
        y += 36 * k
    # Choose button
    d.rounded_rectangle((70 * k, 452 * k, 362 * k, 514 * k), 16 * k, fill=mix(acc, (0, 0, 0, 255), 0.25))
    d.rounded_rectangle((70 * k, 446 * k, 362 * k, 506 * k), 16 * k, fill=(255, 255, 255, 255),
                        outline=mix(acc, (0, 0, 0, 255), 0.25), width=3 * k)
    d.text((216 * k, 476 * k), 'Choose', font=font(BOLD, 25 * k), fill=mix(acc, (0, 0, 0, 255), 0.25), anchor='mm')
    return im.resize((452, 592), Image.LANCZOS)


def all_costumes():
    """name -> (sprite or sprites, image, rotation centre in costume px)."""
    out = {}
    for k in range(1, 5):
        out[f'm{k}'] = ('BMenuUI', command_menu(k), (MENU_W, MENU_H))
    for s in range(1, 8):
        for k in range(1, 8):
            out[f'mv{s}_{k}'] = ('BMenuUI', move_menu(s, k), (MENU_W, MENU_H))
        out[f'card{s}'] = ('StarterCard', card(s), (226, 296))
        out[f'p{s}'] = ('PanelP', panel(STARTERS[s - 1][0], STARTERS[s - 1][3]), (240, 70))
    for key, (name, accent) in ENEMIES.items():
        out[key] = ('PanelE', panel(name, accent), (240, 70))
    for n in range(41):
        hp, en = bar('hp', n), bar('en', n)
        out[f'hp{n}'] = (('BarEH', 'BarPH'), hp, (BAR_W, BAR_H))
        out[f'en{n}'] = (('BarEE', 'BarPE'), en, (BAR_W, BAR_H))
    for lv in range(1, 31):
        out[f'lv{lv}'] = (('LvBadgeE', 'LvBadgeP'), badge(lv), (30, 18))
    for k in range(1, 4):
        out[f'bi{k}'] = ('BItemsUI', items_menu(k), (276, 146))
    return out


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    for n, (_sprite, im, _c) in all_costumes().items():
        im.save(os.path.join(sys.argv[1], n + '.png'))
    print('wrote', len(all_costumes()), 'costumes')
