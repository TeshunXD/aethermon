"""Paint the main menu (reference layout: left button stack, centred logo, updates panel, chapter plate).

Every state is a full 1280x960 costume (stage 640x480 at resolution 2). Button artwork sits inside the
exact hit rectangles the MainMenu scripts test, so the menu logic is unchanged.
"""
import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OUT = sys.argv[1] if len(sys.argv) > 1 else 'art_menu'
W, H = 1280, 960
SS = 2                                        # supersampling for clean edges
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts') + os.sep


def font(size, weight='Bold', italic=False):
    f = ImageFont.truetype(FONTS + ('Montserrat-Italic[wght].ttf' if italic else 'Montserrat[wght].ttf'), int(size))
    f.set_variation_by_name((weight + ' Italic') if italic else weight)
    return f


def stage_to_px(x, y):
    return (x + 320) * 2, (240 - y) * 2


# Button hit rectangles from MainMenu.ComputeHover (stage units): (top, bottom)
ROWS = {'continue': (90, 50), 'adventures': (44, 14), 'new': (8, -22), 'credits': (-28, -58), 'rtd': (-64, -94)}
BTN_RIGHT = -165

TEAL = (44, 138, 148)
TEAL_HOVER = (58, 168, 178)
TEAL_DARK = (28, 96, 104)
TEXT = (255, 255, 255)
TEXT_OFF = (146, 196, 201)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def vgradient(w, h, stops):
    """stops: [(t, rgb(a)), ...] top to bottom"""
    im = Image.new('RGBA', (w, h))
    px = im.load()
    rows = []
    for y in range(h):
        t = y / max(1, h - 1)
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                k = (t - stops[i][0]) / max(1e-6, stops[i + 1][0] - stops[i][0])
                c = lerp(stops[i][1], stops[i + 1][1], k)
                break
        else:
            c = stops[-1][1]
        rows.append(c if len(c) == 4 else c + (255,))
    d = ImageDraw.Draw(im)
    for y, c in enumerate(rows):
        d.line([(0, y), (w, y)], fill=c)
    return im


def radial(size, color, inner_alpha=255, power=1.6):
    im = Image.new('RGBA', (size, size), color + (0,))
    a = Image.new('L', (size, size), 0)
    px = a.load()
    r = size / 2
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - r + 0.5, y - r + 0.5) / r
            if d < 1:
                px[x, y] = int(inner_alpha * (1 - d) ** power)
    im.putalpha(a)
    return im


def soft_shape(size, draw_fn, blur):
    m = Image.new('L', size, 0)
    draw_fn(ImageDraw.Draw(m))
    return m.filter(ImageFilter.GaussianBlur(blur)) if blur else m


def paste_color(base, mask, color):
    layer = Image.new('RGBA', base.size, color[:3] + (255,))
    if len(color) == 4:
        mask = mask.point(lambda v: v * color[3] // 255)
    base.paste(layer, (0, 0), mask)


# ---------------------------------------------------------------- the scene
def facet_fill(img, polygon, base, rng, density=90, light=(-0.6, -0.8), jitter=0.10, ss=SS):
    """Fill a polygon with low-poly triangles shaded by a fixed light direction (clean faceted rock)."""
    from scipy.spatial import Delaunay
    import numpy as np
    mask = Image.new('L', img.size, 0)
    ImageDraw.Draw(mask).polygon(polygon, fill=255)
    xs = [p[0] for p in polygon]
    ys = [p[1] for p in polygon]
    pts = list(polygon)
    area = (max(xs) - min(xs)) * (max(ys) - min(ys)) / (ss * ss)
    for _ in range(int(area / (density * density) * 12)):
        pts.append((rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys))))
    tri = Delaunay(np.array(pts))
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for t in tri.simplices:
        a, b, c = (pts[i] for i in t)
        nx = (b[1] - a[1]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[1] - a[1])
        shade = 1 + jitter * rng.uniform(-1, 1)
        cy = (a[1] + b[1] + c[1]) / 3
        top = min(ys)
        shade *= 1.12 - 0.42 * (cy - top) / max(1, max(ys) - top)      # lit from above
        dx = (a[0] + b[0] + c[0]) / 3 - (min(xs) + max(xs)) / 2
        shade *= 1 + light[0] * 0.10 * (dx / max(1, (max(xs) - min(xs)) / 2))
        col = tuple(max(0, min(255, int(v * shade))) for v in base)
        ld.polygon([a, b, c], fill=col + (255,), outline=col + (255,))
    img.paste(layer, (0, 0), mask)


def jagged(x0, x1, y, amp, step, rng, ss=SS):
    pts = []
    x = x0
    while x < x1:
        pts.append((x * ss, (y + rng.uniform(-amp, amp)) * ss))
        x += rng.uniform(step * 0.6, step * 1.3)
    pts.append((x1 * ss, (y + rng.uniform(-amp, amp)) * ss))
    return pts


def paint_scene():
    w, h = W * SS, H * SS
    rng = random.Random(42)
    S = lambda v: int(v * SS)
    img = vgradient(w, h, [(0.0, (8, 10, 26)), (0.35, (16, 18, 44)), (0.55, (30, 24, 50)), (1.0, (18, 14, 24))])
    d = ImageDraw.Draw(img)

    # stars
    for _ in range(260):
        x, y = rng.uniform(0, w), rng.uniform(0, h * 0.45)
        r = rng.choice([1, 1, 1, 1.5, 2]) * SS
        a = rng.randint(60, 220)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(220, 230, 255, a))
    for _ in range(9):
        x, y = rng.uniform(80, w - 80), rng.uniform(30, h * 0.32)
        g = radial(S(26), (180, 210, 255), 150)
        img.alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
    # thin drifting clouds across the stars
    clouds = Image.new('L', (w, h), 0)
    cd = ImageDraw.Draw(clouds)
    for _ in range(7):
        cx, cy = rng.uniform(0, w), rng.uniform(h * 0.08, h * 0.36)
        cd.ellipse([cx - S(260), cy - S(18), cx + S(260), cy + S(18)], fill=60)
    paste_color(img, clouds.filter(ImageFilter.GaussianBlur(S(22))), (60, 70, 110))

    # far ridges
    def ridge(base_y, amp, color, seed, step=40):
        r2 = random.Random(seed)
        pts = [(0, h)]
        x = 0
        while x <= w + step * SS:
            pts.append((x, S(base_y) + r2.uniform(-amp, amp) * SS))
            x += step * SS
        pts.append((w, h))
        d.polygon(pts, fill=color)
    ridge(470, 26, (22, 22, 42), 3, 60)
    ridge(520, 18, (26, 24, 40), 5, 50)

    # left and right rock masses framing the scene (faceted)
    left = [(0, S(250)), (S(120), S(170)), (S(250), S(214)), (S(330), S(300)), (S(400), S(440)), (S(390), S(700)), (S(330), S(960)), (0, S(960))]
    facet_fill(img, left, (44, 38, 46), rng, 70)
    right = [(w, S(290)), (S(1150), S(236)), (S(1040), S(300)), (S(960), S(420)), (S(950), S(700)), (S(990), S(960)), (w, S(960))]
    facet_fill(img, right, (42, 36, 44), rng, 70)

    # the cliff face holding the cave (jagged top, faceted)
    top_edge = jagged(372, 960, 392, 22, 54, rng)
    cliff = ([(S(250), S(728)), (S(282), S(610)), (S(318), S(500)), (S(350), S(430))] + top_edge +
             [(S(990), S(450)), (S(1020), S(560)), (S(1040), S(660)), (S(1060), S(728))])
    facet_fill(img, cliff, (96, 66, 54), rng, 54, jitter=0.12)
    d = ImageDraw.Draw(img)
    d.line(top_edge, fill=(150, 110, 90), width=S(3), joint='curve')                 # moonlit rim
    for i in range(6):                                                               # strata
        y = 470 + i * 38
        d.line(jagged(360, 980, y, 5, 70, rng), fill=(66, 44, 38), width=S(3), joint='curve')
    # cave mouth: dark interior, then the blue rune crystal glow
    cx, top, bw, bh = S(640), S(440), S(236), S(290)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([cx - bw // 2, top, cx + bw // 2, top + bh], radius=bw // 2, fill=(10, 9, 16))
    d.rectangle([cx - bw // 2, top + bw // 2, cx + bw // 2, top + bh], fill=(10, 9, 16))
    glow = radial(S(420), (60, 120, 255), 210, 1.5)
    img.alpha_composite(glow, (cx - glow.width // 2, top + S(175) - glow.height // 2))
    d = ImageDraw.Draw(img)
    for k, (dx, dy, s) in enumerate([(-22, 150, 60), (8, 140, 78), (34, 160, 50), (-4, 175, 40)]):
        x0, y0 = cx + S(dx), top + S(dy + 30)
        pts = [(x0, y0 - S(s)), (x0 + S(s * 0.32), y0 - S(s * 0.2)), (x0 + S(s * 0.22), y0 + S(s * 0.45)), (x0 - S(s * 0.22), y0 + S(s * 0.45)), (x0 - S(s * 0.32), y0 - S(s * 0.2))]
        d.polygon(pts, fill=[(90, 150, 255), (130, 190, 255), (70, 120, 240), (160, 210, 255)][k])
        d.line([pts[0], pts[2]], fill=(200, 230, 255), width=S(2))
    core = radial(S(160), (190, 225, 255), 200, 2.0)
    img.alpha_composite(core, (cx - core.width // 2, top + S(180) - core.height // 2))
    # steel support arch (two-tone, like a mine portal)
    arch = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ad = ImageDraw.Draw(arch)
    ow, iw = bw + S(56), bw
    ad.rounded_rectangle([cx - ow // 2, top - S(28), cx + ow // 2, top + bh + S(10)], radius=ow // 2, fill=(196, 200, 210))
    ad.rectangle([cx - ow // 2, top + ow // 2, cx + ow // 2, top + bh + S(10)], fill=(196, 200, 210))
    hole = soft_shape((w, h), lambda dd: (dd.rounded_rectangle([cx - iw // 2, top, cx + iw // 2, top + bh + S(30)], radius=iw // 2, fill=255), dd.rectangle([cx - iw // 2, top + iw // 2, cx + iw // 2, top + bh + S(30)], fill=255)), 0)
    arch.putalpha(ImageChops.subtract(arch.getchannel('A'), hole))
    shine = vgradient(w, h, [(0.0, (236, 240, 248)), (0.45, (186, 190, 202)), (0.62, (120, 124, 138)), (1.0, (90, 94, 108))])
    arch_rgb = Image.composite(shine, arch, arch.getchannel('A'))
    arch_rgb.putalpha(arch.getchannel('A'))
    img.alpha_composite(arch_rgb)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([cx - S(34), top - S(30), cx + S(34), top + S(8)], radius=S(8), fill=(150, 154, 166), outline=(90, 94, 108), width=S(3))
    for bx in (-1, 1):                            # bolts down both legs
        for by in range(5):
            x, y = cx + bx * (ow // 2 - S(14)), top + S(70 + by * 40)
            d.ellipse([x - S(5), y - S(5), x + S(5), y + S(5)], fill=(110, 114, 128))

    # contact shadow where the cliff meets the ground
    base_shadow = soft_shape((w, h), lambda dd: dd.ellipse([S(240), S(690), S(1070), S(760)], fill=170), S(18))
    paste_color(img, base_shadow, (12, 8, 10))

    # ground
    ground = [(0, S(700)), (S(300), S(690)), (S(1000), S(690)), (w, S(700)), (w, h), (0, h)]
    gm = soft_shape((w, h), lambda dd: dd.polygon(ground, fill=255), 0)
    img.paste(vgradient(w, h, [(0.0, (40, 30, 30)), (0.72, (40, 30, 30)), (0.85, (30, 22, 24)), (1.0, (16, 12, 16))]), (0, 0), gm)
    d = ImageDraw.Draw(img)
    path = [(cx - S(110), S(735)), (cx + S(110), S(735)), (cx + S(330), h), (cx - S(330), h)]
    d.polygon(path, fill=(58, 44, 40))
    for _ in range(220):                          # gravel
        x, y = rng.uniform(0, w), rng.uniform(S(705), h)
        r = rng.uniform(1.5, 4) * SS
        d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=rng.choice([(66, 50, 44), (30, 22, 22), (74, 58, 50)]))

    # light pools from the work lamps
    for lx in (S(470), S(810)):
        pool = radial(S(300), (255, 196, 110), 120, 1.8).resize((S(300), S(130)))
        img.alpha_composite(pool, (lx - pool.width // 2, S(735) - pool.height // 2))
    d = ImageDraw.Draw(img)

    # hazard barriers either side of the entrance
    for x0 in (S(505), S(720)):
        d.rectangle([x0, S(704), x0 + S(56), S(722)], fill=(250, 206, 48), outline=(40, 30, 20), width=S(2))
        for k in range(4):
            sx = x0 + S(4 + k * 14)
            d.polygon([(sx, S(722)), (sx + S(8), S(704)), (sx + S(14), S(704)), (sx + S(6), S(722))], fill=(36, 30, 26))
        for lx in (x0 + S(6), x0 + S(50)):
            d.rectangle([lx - S(3), S(722), lx + S(3), S(742)], fill=(60, 50, 44))

    # work lamps on poles
    for lx in (S(470), S(810)):
        d.rectangle([lx - S(3), S(620), lx + S(3), S(745)], fill=(52, 44, 40))
        d.rectangle([lx - S(14), S(608), lx + S(14), S(624)], fill=(230, 220, 190), outline=(60, 52, 46), width=S(2))
        bulb = radial(S(120), (255, 214, 140), 230, 1.4)
        img.alpha_composite(bulb, (lx - bulb.width // 2, S(616) - bulb.height // 2))
        d = ImageDraw.Draw(img)

    # stacked crates on the left
    def crate(x, y, s):
        d.rectangle([S(x), S(y), S(x + s), S(y + s)], fill=(140, 96, 60), outline=(70, 46, 28), width=S(3))
        d.rectangle([S(x + 6), S(y + 6), S(x + s - 6), S(y + s - 6)], outline=(104, 70, 42), width=S(2))
        d.line([(S(x + 6), S(y + 6)), (S(x + s - 6), S(y + s - 6))], fill=(104, 70, 42), width=S(3))
    crate(392, 660, 48)
    crate(442, 668, 40)
    crate(408, 618, 40)

    # generator (bottom left, like the reference's yellow machine): front face, top face, vents, hazard band
    front = [(S(240), S(800)), (S(410), S(788)), (S(420), S(890)), (S(236), S(900))]
    topf = [(S(240), S(800)), (S(410), S(788)), (S(440), S(760)), (S(272), S(770))]
    side = [(S(410), S(788)), (S(440), S(760)), (S(448), S(860)), (S(420), S(890))]
    d.polygon(side, fill=(176, 136, 26), outline=(36, 28, 20), width=S(3))
    d.polygon(front, fill=(236, 190, 40), outline=(36, 28, 20), width=S(3))
    d.polygon(topf, fill=(252, 218, 90), outline=(36, 28, 20), width=S(3))
    for k in range(5):
        y = S(812 + k * 9)
        d.line([(S(262), y), (S(330), y - S(1))], fill=(48, 40, 30), width=S(4))
    d.rounded_rectangle([S(346), S(810), S(398), S(846)], radius=S(4), fill=(40, 36, 32))
    d.ellipse([S(356), S(818), S(372), S(834)], fill=(250, 90, 60))
    for k in range(7):
        sx = S(240 + k * 26)
        d.polygon([(sx, S(872)), (sx + S(13), S(872)), (sx + S(4), S(888)), (sx - S(9), S(888))], fill=(30, 26, 22))
    d.line([(S(446), S(820)), (S(520), S(770)), (S(560), S(746))], fill=(20, 18, 18), width=S(4))

    # bare tree on the right (silhouette against the cliff glow)
    def branch(x, y, ang, length, width, depth):
        if depth == 0 or length < 8:
            return
        x2, y2 = x + math.cos(ang) * length * SS, y - math.sin(ang) * length * SS
        d.line([(x, y), (x2, y2)], fill=(104, 70, 50), width=max(SS, int(width * SS)))
        branch(x2, y2, ang + 0.42 + rng.uniform(-0.12, 0.12), length * 0.72, width * 0.66, depth - 1)
        branch(x2, y2, ang - 0.5 + rng.uniform(-0.12, 0.12), length * 0.66, width * 0.62, depth - 1)
    branch(S(1075), S(700), math.pi / 2 + 0.06, 120, 16, 6)

    # purple haze rolling along the bottom
    haze = soft_shape((w, h), lambda dd: [dd.ellipse([S(x) - S(260), S(y) - S(60), S(x) + S(260), S(y) + S(60)], fill=150)
                                          for x, y in ((380, 830), (640, 860), (920, 830), (200, 900), (1100, 900))], S(50))
    paste_color(img, haze, (116, 52, 150, 200))

    # vignette
    vig = Image.new('L', (w, h), 0)
    ImageDraw.Draw(vig).ellipse([-S(260), -S(220), w + S(260), h + S(260)], fill=255)
    vig = ImageChops.invert(vig.filter(ImageFilter.GaussianBlur(S(140))))
    paste_color(img, vig, (4, 4, 10, 210))
    return img.resize((W, H), Image.LANCZOS)


# ---------------------------------------------------------------- logo and chapter plate
def paint_logo():
    w, h = 900 * SS, 260 * SS
    S = lambda v: int(v * SS)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    title = font(118 * SS, 'Black', italic=True)
    text = 'AETHERMON'
    tw = ImageDraw.Draw(im).textlength(text, font=title)
    x, y = (w - tw) / 2, S(6)

    def text_mask(dx=0, dy=0, stroke=0):
        m = Image.new('L', (w, h), 0)
        ImageDraw.Draw(m).text((x + dx, y + dy), text, font=title, fill=255, stroke_width=stroke, stroke_fill=255)
        return m

    # cyan glow behind everything
    glow = text_mask(stroke=S(16)).filter(ImageFilter.GaussianBlur(S(16)))
    paste_color(im, glow, (40, 220, 235, 150))
    # extrusion (stacked darker copies)
    for k in range(S(9), 0, -1):
        paste_color(im, text_mask(0, k, S(6)), (90, 34, 10))
    paste_color(im, text_mask(stroke=S(6)), (110, 42, 12))
    # gold gradient face
    face = vgradient(w, h, [(0.0, (255, 236, 120)), (0.26, (255, 200, 60)), (0.48, (247, 150, 30)), (1.0, (230, 110, 20))])
    im.paste(face, (0, 0), text_mask())
    # glossy top highlight
    gloss = Image.new('L', (w, h), 0)
    ImageDraw.Draw(gloss).rectangle([0, 0, w, y + S(46)], fill=110)
    paste_color(im, ImageChops.multiply(text_mask(), gloss), (255, 255, 230))

    # swoosh and subtitle
    sw = Image.new('L', (w, h), 0)
    sd = ImageDraw.Draw(sw)
    sd.ellipse([S(90), S(150), w - S(90), S(196)], fill=255)
    sd.ellipse([S(110), S(156), w - S(110), S(204)], fill=0)
    paste_color(im, sw.filter(ImageFilter.GaussianBlur(S(2))), (200, 250, 255, 230))
    sub = font(40 * SS, 'ExtraBold')
    label = 'LEGENDS OF RORIA'
    spacing = S(9)
    widths = [ImageDraw.Draw(im).textlength(c, font=sub) for c in label]
    total = sum(widths) + spacing * (len(label) - 1)
    sm = Image.new('L', (w, h), 0)
    sdraw = ImageDraw.Draw(sm)
    cx = (w - total) / 2
    for c, cw in zip(label, widths):
        sdraw.text((cx, S(196)), c, font=sub, fill=255)
        cx += cw + spacing
    paste_color(im, sm.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(S(10))), (60, 230, 245, 170))
    paste_color(im, sm, (232, 251, 255))
    return im.resize((w // SS, h // SS), Image.LANCZOS)


def paint_chapter_plate():
    w, h = 400 * SS, 190 * SS
    S = lambda v: int(v * SS)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    plate = [(S(14), S(30)), (S(250), S(14)), (S(386), S(26)), (S(372), S(130)), (S(386), S(176)), (S(24), S(176)), (S(30), S(110))]
    pm = soft_shape((w, h), lambda dd: dd.polygon(plate, fill=255), 0)
    paste_color(im, pm.filter(ImageFilter.GaussianBlur(S(14))), (170, 70, 200, 120))
    im.paste(vgradient(w, h, [(0, (74, 36, 74)), (1, (44, 22, 50))]), (0, 0), pm)
    stripes = Image.new('L', (w, h), 0)
    sd = ImageDraw.Draw(stripes)
    for yy in range(0, h, S(7)):
        sd.rectangle([0, yy, w, yy + S(3)], fill=40)
    paste_color(im, ImageChops.multiply(stripes, pm), (255, 255, 255))
    ImageDraw.Draw(im).line(plate + [plate[0]], fill=(236, 220, 240), width=S(4), joint='curve')
    f = font(52 * SS, 'Black', italic=True)
    for line, ty in (('SHATTERED', S(30)), ('RUNES', S(92))):
        m = Image.new('L', (w, h), 0)
        md = ImageDraw.Draw(m)
        tw = md.textlength(line, font=f)
        md.text(((w - tw) / 2, ty), line, font=f, fill=255)
        im.paste(vgradient(w, h, [(0, (255, 170, 210)), (0.6, (214, 110, 190)), (1, (150, 80, 170))]), (0, 0), m)
        hl = ImageChops.multiply(m, stripes.point(lambda v: v * 3))
        paste_color(im, hl, (255, 230, 245, 120))
    return im.resize((w // SS, h // SS), Image.LANCZOS)


# ---------------------------------------------------------------- UI pieces
def panel(size, radius=16, fill=(28, 32, 44, 225), border=(255, 255, 255, 40)):
    w, h = size
    im = Image.new('RGBA', (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], radius=radius * SS, fill=fill, outline=border, width=2 * SS)
    return im.resize((w, h), Image.LANCZOS)


def draw_button(img, row, label, enabled, hover, subtitle=None):
    top, bottom = ROWS[row]
    x0, y0 = stage_to_px(-320, top - 1)
    x1, y1 = stage_to_px(BTN_RIGHT - (0 if hover else 6), bottom + 1)
    w, h = int(x1 - x0), int(y1 - y0)
    b = Image.new('RGBA', (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(b)
    color = TEAL_HOVER if hover else TEAL
    d.rounded_rectangle([-20 * SS, 0, w * SS - 1, h * SS - 1], radius=10 * SS, fill=color)
    d.rectangle([0, 0, w * SS, 4 * SS], fill=lerp(color, (255, 255, 255), 0.18))                       # top light
    d.rectangle([0, h * SS - 5 * SS, w * SS, h * SS], fill=TEAL_DARK)                                  # bottom shade
    if hover:
        d.rectangle([0, 0, 7 * SS, h * SS], fill=(255, 255, 255))
    big = font(26 * SS if row != 'continue' else 27 * SS, 'Bold')
    tx = 26 * SS
    ty = (h * SS - 30 * SS) / 2 if not subtitle else 6 * SS
    d.text((tx, ty), label, font=big, fill=TEXT if enabled else TEXT_OFF)
    if subtitle:
        d.text((tx, 44 * SS), subtitle, font=font(15 * SS, 'SemiBold'), fill=TEXT if enabled else TEXT_OFF)
    b = b.resize((w, h), Image.LANCZOS)
    if hover:
        halo = Image.new('RGBA', (w + 40, h + 40), (0, 0, 0, 0))
        ImageDraw.Draw(halo).rounded_rectangle([20, 20, w + 20, h + 20], radius=10, fill=(90, 220, 230, 140))
        halo = halo.filter(ImageFilter.GaussianBlur(10))
        img.alpha_composite(halo, (int(x0) - 20, int(y0) - 20))
    img.alpha_composite(b, (int(x0), int(y0)))


UPDATES = [('v0.2 - Aether Engine', True),
           ('Smooth scrolling camera', False),
           ('Vector collision', False),
           ('Same speed at any FPS', False),
           ('Route 1 joins Mitis Town', False),
           ('Roriawatch team + bag', False),
           ('', False),
           ('v0.1 - Alpha', True),
           ('Mitis Town and the lab', False),
           ('Your first battle', False)]


def draw_updates(img):
    x0, y0 = stage_to_px(180, 112)
    x1, y1 = stage_to_px(316, -30)
    w, h = int(x1 - x0), int(y1 - y0)
    img.alpha_composite(panel((w, h), 14), (int(x0), int(y0)))
    d = ImageDraw.Draw(img)
    hf = font(34, 'Bold')
    tw = d.textlength('Updates', font=hf)
    d.text((x0 + (w - tw) / 2, y0 + 10), 'Updates', font=hf, fill=(255, 255, 255))
    d.rounded_rectangle([x0 + 14, y0 + 58, x1 - 14, y1 - 12], radius=8, fill=(18, 21, 30, 200))
    y = y0 + 70
    for text, head in UPDATES:
        if text:
            d.text((x0 + (26 if head else 34), y), text, font=font(16 if head else 14, 'Bold' if head else 'SemiBold'),
                   fill=(255, 255, 255) if head else (210, 218, 232))
        y += 23 if head else 20
    d.rounded_rectangle([x1 - 22, y0 + 66, x1 - 18, y0 + 130], radius=2, fill=(170, 180, 200))        # scroll thumb


def compose(scene, logo, plate, state):
    img = scene.copy()
    img.alpha_composite(logo, ((W - logo.width) // 2, 34))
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


def dim(img, amount=150):
    out = img.filter(ImageFilter.GaussianBlur(4))
    out.alpha_composite(Image.new('RGBA', img.size, (6, 6, 14, amount)))
    return out


def compose_credits(scene, logo, plate):
    img = dim(compose(scene, logo, plate, {}), 170)
    img.alpha_composite(logo, ((W - logo.width) // 2, 34))
    pw, ph = 620, 560
    px, py = (W - pw) // 2, 290
    img.alpha_composite(panel((pw, ph), 18, (24, 28, 40, 240)), (px, py))
    d = ImageDraw.Draw(img)
    def centred(text, y, f, fill):
        tw = d.textlength(text, font=f)
        d.text((px + (pw - tw) / 2, y), text, font=f, fill=fill)
    centred('Credits', py + 24, font(46, 'Bold'), (255, 255, 255))
    d.rounded_rectangle([px + pw / 2 - 40, py + 90, px + pw / 2 + 40, py + 96], radius=3, fill=TEAL_HOVER)
    y = py + 128
    for role, name in (('Developed by', 'Jockstar Games'), ('Game Design & Programming', 'Teshun'), ('Engine', 'Aether Engine')):
        centred(role, y, font(22, 'SemiBold'), (120, 214, 222))
        centred(name, y + 30, font(32, 'Bold'), (255, 255, 255))
        y += 104
    centred('Fan project inspired by Loomian Legacy.', y + 6, font(19, 'Medium'), (190, 198, 214))
    centred('Not affiliated with Loomian Legacy or Roblox.', y + 32, font(19, 'Medium'), (190, 198, 214))
    centred('Click or press Space to go back', y + 78, font(22, 'Bold'), (255, 196, 90))
    return img


def compose_confirm(scene, logo, plate, sel):
    img = dim(compose(scene, logo, plate, {'save': True}), 170)
    x0, y0 = stage_to_px(-60, 232)
    x1, y1 = stage_to_px(216, 134)
    img.alpha_composite(panel((int(x1 - x0), int(y1 - y0)), 16, (24, 28, 40, 245)), (int(x0), int(y0)))
    d = ImageDraw.Draw(img)
    d.text((x0 + 22, y0 + 26), 'Start a new game?', font=font(30, 'Bold'), fill=(255, 255, 255))
    d.text((x0 + 22, y0 + 74), 'Your saved progress', font=font(19, 'Medium'), fill=(200, 208, 222))
    d.text((x0 + 22, y0 + 100), 'will be replaced.', font=font(19, 'Medium'), fill=(200, 208, 222))
    for label, (top, bottom), key in (('Yes', (220, 184), 1), ('No', (182, 146), 2)):
        bx0, by0 = stage_to_px(122, top - 1)
        bx1, by1 = stage_to_px(202, bottom + 1)
        on = sel == key
        d.rounded_rectangle([bx0, by0, bx1, by1], radius=10, fill=TEAL_HOVER if on else TEAL, outline=(255, 255, 255) if on else None, width=3)
        f = font(28, 'Bold')
        tw = d.textlength(label, font=f)
        d.text((bx0 + (bx1 - bx0 - tw) / 2, by0 + (by1 - by0 - 36) / 2), label, font=f, fill=(255, 255, 255))
    return img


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
    # ambient effects for the MenuFX sprite
    radial(64, (190, 150, 255), 220, 1.8).save(os.path.join(OUT, 'fx_mote.png'))
    radial(64, (120, 220, 255), 220, 1.8).save(os.path.join(OUT, 'fx_mote2.png'))
    radial(260, (90, 150, 255), 170, 1.6).save(os.path.join(OUT, 'fx_glow.png'))
    print('menu art written to', OUT)


if __name__ == '__main__':
    main()
