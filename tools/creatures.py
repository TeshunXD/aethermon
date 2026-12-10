"""Hand-built SVG art for every Aethermon.

Style rules (shared by every creature so they read as one game):
  * light comes from the upper left; every shape gets a cel shadow on its lower right,
    made by covering the shadow colour with the base colour shifted toward the light
    and clipping both to the shape (`Shape`).
  * one outline colour and weight (OUTLINE, LINE) drawn last, on top of the fills.
  * creatures stand on the ground line at y = GROUND, facing left in a three-quarter view;
    the far-side limbs are drawn first in their shade colour.
  * eyes are built per species (`eye`), never a shared template.

Canvas: 400 x 440 units (rendered at 200 x 220 stage pixels, rotation centre 100,110).
usage: creatures.py <out_dir>   writes <name>.svg and <name>.png for each creature
"""
import os
import subprocess
import sys

from pixel import Sprite, Mat

W, H = 400, 440
GROUND = 400
OUTLINE = '#2a1d2f'
LINE = 6
LIGHT = (-9, -11)          # where the lit copy of a shape is moved to, leaving the shadow bottom-right


class Svg:
    def __init__(self):
        self.defs = []
        self.body = []
        self.n = 0

    def uid(self, prefix):
        self.n += 1
        return f'{prefix}{self.n}'

    def add(self, s):
        self.body.append(s)

    def text(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W // 2}" height="{H // 2}" viewBox="0 0 {W} {H}">'
                f'<defs>{"".join(self.defs)}</defs>{"".join(self.body)}</svg>')


def shape(svg, d, base, shade=None, light=None, line=LINE, offset=LIGHT, outline=True, extra=''):
    """A filled path with cel shading and outline. light: optional highlight path (drawn inside the shape)."""
    cid = svg.uid('c')
    svg.defs.append(f'<clipPath id="{cid}"><path d="{d}"/></clipPath>')
    parts = []
    if shade:
        parts.append(f'<path d="{d}" fill="{shade}"/>')
        parts.append(f'<path d="{d}" fill="{base}" transform="translate({offset[0]} {offset[1]})" clip-path="url(#{cid})"/>')
    else:
        parts.append(f'<path d="{d}" fill="{base}"/>')
    if light:
        parts.append(f'<g clip-path="url(#{cid})"><path d="{light[0]}" fill="{light[1]}"/></g>')
    parts.append(extra)
    if outline:
        parts.append(f'<path d="{d}" fill="none" stroke="{OUTLINE}" stroke-width="{line}" stroke-linejoin="round" stroke-linecap="round"/>')
    svg.add(''.join(parts))


def stroke(svg, d, color=OUTLINE, width=LINE, cap='round'):
    svg.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="{cap}" stroke-linejoin="round"/>')


def fill(svg, d, color, opacity=1):
    svg.add(f'<path d="{d}" fill="{color}" opacity="{opacity}"/>')


def ground_shadow(svg, cx, w, h=22):
    svg.add(f'<ellipse cx="{cx}" cy="{GROUND + 4}" rx="{w / 2}" ry="{h / 2}" fill="#140c1c" opacity="0.22"/>')


def eye(svg, cx, cy, rx, ry, iris, look=(-3, 1), pupil='round', closed=False, tilt=0, lid=0.0, sclera='#ffffff', glow=False):
    """One eye. pupil: 'round' | 'slit' | 'none'. lid: 0..0.6 of the eye covered from the top (sleepy/fierce).
    closed: draws a lash curve instead (sleeping)."""
    g = [f'<g transform="rotate({tilt} {cx} {cy})">']
    if closed:
        g.append(f'<path d="M{cx - rx} {cy} Q{cx} {cy + ry * 0.9} {cx + rx} {cy}" fill="none" stroke="{OUTLINE}" stroke-width="{LINE - 1}" stroke-linecap="round"/>')
        g.append('</g>')
        svg.add(''.join(g))
        return
    cid = svg.uid('e')
    svg.defs.append(f'<clipPath id="{cid}"><ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}"/></clipPath>')
    g.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{sclera}"/>')
    g.append(f'<g clip-path="url(#{cid})">')
    ix, iy = cx + look[0], cy + look[1]
    irx, iry = rx * 0.78, ry * 0.86
    g.append(f'<ellipse cx="{ix}" cy="{iy}" rx="{irx}" ry="{iry}" fill="{iris}"/>')
    g.append(f'<ellipse cx="{ix + irx * 0.15}" cy="{iy + iry * 0.35}" rx="{irx * 0.8}" ry="{iry * 0.55}" fill="#ffffff" opacity="0.18"/>')
    if pupil == 'round':
        g.append(f'<ellipse cx="{ix}" cy="{iy}" rx="{irx * 0.5}" ry="{iry * 0.55}" fill="{OUTLINE}"/>')
    elif pupil == 'slit':
        g.append(f'<ellipse cx="{ix}" cy="{iy}" rx="{irx * 0.2}" ry="{iry * 0.78}" fill="{OUTLINE}"/>')
    if glow:
        g.append(f'<ellipse cx="{ix}" cy="{iy}" rx="{irx}" ry="{iry}" fill="#ffffff" opacity="0.25"/>')
    if lid > 0:
        g.append(f'<rect x="{cx - rx - 2}" y="{cy - ry - 2}" width="{rx * 2 + 4}" height="{ry * 2 * lid + 2}" fill="{OUTLINE}"/>')
    g.append('</g>')
    g.append(f'<ellipse cx="{ix - irx * 0.32}" cy="{iy - iry * 0.38}" rx="{max(2.5, rx * 0.24)}" ry="{max(2.5, ry * 0.2)}" fill="#ffffff"/>')
    g.append(f'<circle cx="{ix + irx * 0.3}" cy="{iy + iry * 0.3}" r="{max(1.5, rx * 0.1)}" fill="#ffffff"/>')
    g.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{OUTLINE}" stroke-width="{LINE - 1.5}"/>')
    g.append('</g>')
    svg.add(''.join(g))


# ---------------------------------------------------------------------------------------------- creatures

def leg(svg, x0, y0, x1, w0, w1, base, shade=None, toes=True, foot=None):
    """A tapered leg from the body (x0, y0) down to a rounded paw resting on the ground at x1.
    The top edge is left unoutlined so the leg grows out of the body instead of being pasted on."""
    g = GROUND - 2
    a = w1 * 0.42                     # ankle half-width
    pw, ph = w1 * 0.62, w1 * 0.42     # paw half-width / height
    sides = (f'M{x0 - w0 / 2} {y0} C{x0 - w0 / 2} {y0 + 40} {x1 - a} {g - 50} {x1 - a} {g - ph * 1.4} '
             f'C{x1 - pw - 2} {g - ph * 1.2} {x1 - pw - 4} {g} {x1 - pw + 6} {g} '
             f'L{x1 + pw - 6} {g} C{x1 + pw + 4} {g} {x1 + pw + 2} {g - ph * 1.2} {x1 + a} {g - ph * 1.4} '
             f'C{x1 + a} {g - 50} {x0 + w0 / 2} {y0 + 40} {x0 + w0 / 2} {y0}')
    sock = None
    if foot:
        cy = g - ph * 0.8
        sock = (f'M{x1 - pw - 8} {g + 4} C{x1 - pw - 8} {cy - ph} {x1 + pw + 8} {cy - ph} {x1 + pw + 8} {g + 4} Z', foot[0])
    shape(svg, sides + ' Z', base, shade, light=sock, outline=False)
    stroke(svg, sides)
    if toes:
        for k in (-1, 1):
            stroke(svg, f'M{x1 + k * pw * 0.34} {g - 1} L{x1 + k * pw * 0.3} {g - ph * 0.8}', width=3.5)


def tufts(cx, cy, rx, ry, n, depth, start=0.0, end=3.1416):
    """A closed fur outline: an ellipse whose rim breaks into n pointed tufts between two angles (radians)."""
    import math
    pts = []
    for i in range(n * 2 + 1):
        t = start + (end - start) * i / (n * 2)
        k = 1 + (depth if i % 2 else 0)
        pts.append((cx + math.cos(t) * rx * k, cy + math.sin(t) * ry * k))
    d = f'M{cx} {cy} L{pts[0][0]:.1f} {pts[0][1]:.1f} '
    for i in range(1, len(pts), 2):
        d += f'Q{pts[i][0]:.1f} {pts[i][1]:.1f} {pts[i + 1][0]:.1f} {pts[i + 1][1]:.1f} '
    return d + 'Z'


# --- pixel-art creatures (docs/STYLE_FROM_REFS.md) ---
FUR = Mat('#f7953f', '#d4703a', '#8a3a22', '#3e1a0e')
FURF = Mat('#cc6430', '#a84a26', '#8a3a22', '#3e1a0e')      # far limbs: one step darker
CREAM = Mat('#fbeccb', '#e2c79c', '#b7966c', '#5a3a1e')
SOCK = Mat('#6a3424', '#4e2418', '#3a180e', '#2a120a')
EAR = Mat('#8a3a22', '#6e2c1a', '#5a2214', '#3e1a0e')
RED = Mat('#e8401c', '#b8281a', '#8a1c12', '#4a120a')
YEL = Mat('#ffd23e', '#f3a51c', '#d8801a', '#4a120a')


def cindrel(sleep=False):
    """Fire. A fox kit: ember-tipped brush tail, flame tuft between the ears, ember spots. Pixel art."""
    s = Sprite()
    # far legs: darker fur, slim, set back from the near legs
    s.poly([(21, 37), (23, 37), (23, 46), (21, 46)], FURF)
    s.poly([(21, 46), (23, 46), (23, 49), (20, 49)], SOCK, depth=1)
    s.poly([(34, 36), (36, 37), (37, 46), (35, 46)], FURF)
    s.poly([(35, 46), (37, 46), (37, 49), (34, 49)], SOCK, depth=1)
    # tail: thick brush sweeping up behind the back, ember tip
    s.poly([(33, 34), (38, 31), (41, 26), (42, 19), (45, 14), (48, 17), (48, 25), (45, 32), (39, 37), (34, 38)], FUR)
    s.poly([(43, 17), (42, 11), (44, 7), (45, 2), (47, 6), (49, 4), (49, 12), (48, 18), (45, 18)], RED, depth=2)
    s.poly([(44, 16), (45, 10), (46, 12), (47, 9), (48, 16)], YEL, depth=1)
    # body: short and deep-chested, back sloping down to the rump
    s.poly([(17, 30), (22, 28), (30, 29), (35, 31), (38, 34), (37, 38), (33, 40), (22, 40), (18, 38)], FUR)
    # near back leg: haunch then slim shin
    s.poly([(31, 33), (35, 32), (38, 35), (37, 40), (35, 42), (35, 46), (32, 46), (32, 41), (30, 38)], FUR, line=True)
    s.poly([(32, 46), (35, 46), (35, 49), (31, 49)], SOCK, depth=1)
    # near front leg
    s.poly([(16, 36), (19, 36), (19, 46), (16, 46)], FUR, line=True, depth=1)
    s.poly([(16, 46), (19, 46), (19, 49), (15, 49)], SOCK, depth=1)
    # chest ruff: zig-zag tufts under the chin, no line against the fur
    s.poly([(11, 27), (21, 27), (23, 30), (21, 32), (20, 35), (18, 33), (16, 36), (14, 33), (12, 34)], CREAM)
    # far ear
    s.poly([(18, 14), (23, 4), (25, 16)], FUR)
    s.poly([(20, 13), (23, 7), (23, 13)], EAR, depth=1)
    # head: round skull, cheeks flaring out
    s.poly([(7, 16), (11, 12), (18, 12), (23, 15), (25, 20), (24, 25), (20, 29), (12, 29), (8, 26), (6, 21)], FUR, line=True)
    # muzzle: orange bridge, cream jaw and cheek, pointing left
    s.poly([(1, 22), (4, 20), (9, 20), (10, 23)], FUR, depth=1)
    s.poly([(1, 23), (9, 22), (13, 24), (15, 27), (11, 29), (5, 27), (1, 25)], CREAM, depth=1)
    # near ear
    s.poly([(7, 16), (6, 3), (13, 12)], FUR, line=True)
    s.poly([(8, 13), (7, 7), (11, 12)], EAR, depth=1)
    # flame tuft between the ears
    s.poly([(11, 13), (12, 8), (14, 10), (15, 4), (17, 9), (19, 7), (19, 13)], RED, line=True, depth=2)
    s.poly([(13, 12), (14, 10), (15, 11), (16, 8), (17, 12)], YEL, depth=1)
    # creases (deep shade, hand placed): under the jaw, behind the front leg
    for x in range(12, 20):
        s.px(x, 29, FUR.deep)
    for y in range(38, 42):
        s.px(20, y, FUR.deep)
    # cinder spots
    for x, y in ((25, 31), (26, 31), (28, 33), (29, 33)):
        s.px(x, y, '#e8401c')
    # face
    o, ir, w = '#2a120a', '#b8601a', '#ffffff'
    if sleep:
        s.pattern(10, 18, ['OOO'], {'O': o})
        s.pattern(18, 18, ['OO'], {'O': o})
    else:
        s.pattern(10, 16, ['OOO',
                           'OWI',
                           'OII',
                           ' OO'], {'O': o, 'I': ir, 'W': w})
        s.pattern(18, 16, ['OO',
                           'WO',
                           'IO',
                           'O '], {'O': o, 'I': ir, 'W': w})
    s.px(1, 22, o); s.px(2, 22, o); s.px(1, 23, o)       # nose
    s.px(5, 26, '#8a5a3a'); s.px(6, 26, '#8a5a3a')       # mouth
    return s


AQUA = Mat('#6cc6e8', '#3f9cc8', '#2a6e98', '#12405a')
AQUAF = Mat('#3f9cc8', '#2f80ac', '#2a6e98', '#12405a')
AQBELLY = Mat('#c4ecf6', '#94d0e4', '#6aaac8', '#1c4c66')
FIN = Mat('#a8e0f2', '#7cc4e0', '#5aa4c8', '#1c4c66')
GILL = Mat('#f08aa8', '#c85a80', '#9a3c5e', '#5a1a34')


def dripling(sleep=False):
    """Water. A young axolotl: wide flat head, three gill fronds a side, finned paddle tail, low stance."""
    s = Sprite()
    # far legs
    s.poly([(20, 41), (23, 41), (23, 48), (19, 48)], AQUAF, depth=1)
    s.poly([(33, 41), (36, 41), (37, 48), (33, 48)], AQUAF, depth=1)
    # tail: tall paddle, fin edge lighter
    s.poly([(34, 34), (40, 30), (46, 24), (49, 22), (49, 30), (46, 37), (40, 42), (34, 43)], FIN, depth=2)
    s.poly([(34, 36), (40, 33), (46, 28), (48, 27), (47, 33), (42, 39), (35, 42)], AQUA, depth=2)
    # body: long and low
    s.poly([(15, 33), (22, 31), (32, 31), (38, 33), (40, 38), (37, 43), (28, 45), (18, 45), (14, 41)], AQUA)
    s.poly([(17, 42), (28, 43), (36, 41), (33, 45), (19, 45)], AQBELLY, depth=1)
    # near legs: short, splayed toes
    s.poly([(15, 41), (19, 41), (19, 47), (21, 49), (13, 49), (15, 47)], AQUA, line=True, depth=1)
    s.poly([(30, 41), (34, 41), (34, 47), (36, 49), (28, 49), (30, 47)], AQUA, line=True, depth=1)
    # far gills, peeking over the head
    s.poly([(6, 20), (2, 15), (5, 14), (9, 18)], GILL, depth=1)
    s.poly([(10, 18), (8, 12), (11, 12), (13, 17)], GILL, depth=1)
    # head: wide and flat
    s.poly([(4, 25), (8, 20), (16, 18), (24, 19), (29, 23), (30, 29), (27, 34), (18, 36), (8, 35), (3, 31)], AQUA, line=True)
    s.poly([(6, 33), (12, 34), (20, 34), (25, 33), (22, 35), (16, 36), (9, 35)], AQBELLY, depth=1)
    # near gills: three fronds fanning back from behind the cheek
    s.poly([(25, 21), (30, 14), (33, 15), (29, 22)], GILL, line=True, depth=1)
    s.poly([(28, 24), (35, 20), (37, 22), (30, 27)], GILL, line=True, depth=1)
    s.poly([(29, 28), (36, 28), (36, 31), (29, 31)], GILL, line=True, depth=1)
    # face
    o, w = '#0c2a3a', '#ffffff'
    if sleep:
        s.pattern(9, 26, ['OO'], {'O': o})
        s.pattern(18, 25, ['OO'], {'O': o})
    else:
        s.pattern(9, 25, ['OO', 'WO'], {'O': o, 'W': w})
        s.pattern(18, 24, ['OO', 'WO'], {'O': o, 'W': w})
    for x, y in ((7, 29), (8, 30), (9, 30), (10, 30), (11, 30), (12, 29)):   # small axolotl smile
        s.px(x, y, '#1c4c66')
    return s


LEAF = Mat('#7cc850', '#4e9a38', '#357026', '#1c3a14')
LEAFF = Mat('#4e9a38', '#3e8030', '#357026', '#1c3a14')
SPROUT = Mat('#a8dc5c', '#6cb03c', '#4e9a38', '#1c3a14')
STEM = Mat('#5aa83a', '#3e8030', '#357026', '#1c3a14')
BELLY = Mat('#f2e6a0', '#d4c070', '#a89448', '#4a3e14')


def sproutle(sleep=False):
    """Plant. A small upright leaf-back lizard: two-leaf sprout on its head, leaf-shaped tail, leaf scales down its back."""
    s = Sprite()
    # far foot and arm
    s.poly([(24, 45), (29, 45), (30, 49), (23, 49)], LEAFF, depth=1)
    # tail: curls out behind, ends in a broad leaf
    s.poly([(27, 40), (34, 41), (39, 39), (42, 37), (43, 41), (38, 45), (30, 47), (26, 46)], LEAF)
    s.poly([(40, 38), (44, 31), (49, 28), (49, 34), (46, 39), (42, 41)], SPROUT, line=True, depth=2)
    # back leaf scales (behind the body)
    for x, y in ((28, 27), (31, 32), (32, 38)):
        s.poly([(x - 2, y), (x + 4, y - 3), (x + 2, y + 3)], SPROUT, depth=1)
    # body: upright, pot-bellied
    s.poly([(14, 29), (19, 26), (26, 26), (30, 30), (32, 37), (31, 43), (27, 47), (18, 47), (13, 43), (12, 36)], LEAF)
    s.poly([(15, 31), (22, 30), (25, 35), (24, 42), (20, 45), (16, 43), (14, 37)], BELLY, depth=2)
    # near foot and stubby arm
    s.poly([(13, 45), (19, 45), (20, 49), (11, 49)], LEAF, line=True, depth=1)
    s.poly([(11, 33), (15, 32), (16, 36), (12, 38), (10, 37)], LEAF, line=True, depth=1)
    # head: big and round
    s.poly([(8, 16), (13, 11), (21, 10), (27, 13), (30, 19), (28, 25), (22, 29), (13, 29), (8, 25), (7, 20)], LEAF, line=True)
    # sprout: stem and two leaves
    s.poly([(17, 11), (18, 5), (19, 5), (19, 11)], STEM, depth=1)
    s.poly([(18, 6), (12, 2), (8, 3), (11, 7), (16, 8)], SPROUT, line=True, depth=1)
    s.poly([(19, 6), (24, 1), (29, 2), (26, 6), (21, 8)], SPROUT, line=True, depth=1)
    # face
    o, ir, w = '#1c2a0c', '#6a4a1a', '#ffffff'
    if sleep:
        s.pattern(11, 19, ['OOO'], {'O': o})
        s.pattern(20, 19, ['OO'], {'O': o})
    else:
        s.pattern(11, 17, ['OOO', 'OWI', 'OII', ' OO'], {'O': o, 'I': ir, 'W': w})
        s.pattern(20, 17, ['OO', 'WO', 'IO', 'O '], {'O': o, 'I': ir, 'W': w})
    s.px(10, 24, '#1c3a14'); s.px(11, 25, '#1c3a14'); s.px(12, 25, '#1c3a14')    # small smile
    return s


ZAP = Mat('#f6d040', '#d8a428', '#a8781c', '#4a3008')
ZAPF = Mat('#d8a428', '#c08c20', '#a8781c', '#4a3008')
ZBELLY = Mat('#fff2c8', '#e8d090', '#c0a460', '#5a4214')
ZEAR = Mat('#f0a070', '#d07a50', '#a85a38', '#4a3008')
BOLT = Mat('#58b8f0', '#2878c0', '#1c5a98', '#0c2a5a')


def zaprat(sleep=False):
    """Electric. A jerboa: enormous ears, sitting up on long hind feet, whip tail ending in a lightning bolt."""
    s = Sprite()
    # whip tail: thin, from the rump out and up, bolt on the end
    s.poly([(26, 44), (33, 44), (39, 41), (42, 35), (42, 28), (43, 28), (44, 35), (41, 42), (34, 46), (26, 46)], ZAP, depth=1)
    s.poly([(41, 29), (44, 22), (40, 22), (45, 13), (49, 13), (46, 19), (49, 19), (43, 29)], BOLT, depth=1)
    # far ear
    s.poly([(17, 17), (19, 3), (22, 0), (25, 3), (24, 15), (21, 19)], ZAPF)
    s.poly([(20, 14), (21, 4), (23, 3), (23, 13)], ZEAR, depth=1)
    # far hind foot
    s.poly([(20, 46), (30, 46), (31, 49), (19, 49)], ZAPF, depth=1)
    # body: pear-shaped, sitting up
    s.poly([(13, 31), (18, 27), (24, 28), (28, 33), (30, 40), (28, 46), (20, 47), (13, 45), (11, 39)], ZAP, depth=3)
    s.poly([(13, 33), (19, 32), (22, 37), (21, 44), (16, 45), (13, 41)], ZBELLY, depth=2)
    # near haunch and long hind foot
    s.oval(19, 36, 29, 46, ZAP, line=True, depth=2)
    s.poly([(10, 46), (24, 45), (26, 49), (8, 49)], ZAP, line=True, depth=1)
    # tiny forepaws held up
    s.poly([(11, 33), (14, 33), (14, 35), (11, 36)], ZAP, line=True, depth=1)
    # head
    s.poly([(6, 22), (9, 18), (15, 16), (21, 17), (24, 21), (23, 27), (18, 30), (11, 30), (6, 27), (4, 24)], ZAP, line=True)
    # near ear: huge, tilted back
    s.poly([(10, 18), (8, 6), (10, 0), (14, 1), (17, 8), (16, 17)], ZAP, line=True)
    s.poly([(11, 15), (10, 6), (12, 3), (14, 7), (14, 15)], ZEAR, depth=1)
    # face
    o, ir, w = '#2a1a06', '#3a2a10', '#ffffff'
    if sleep:
        s.pattern(9, 22, ['OOO'], {'O': o})
        s.pattern(17, 22, ['OO'], {'O': o})
    else:
        s.pattern(9, 20, ['OOO', 'OWI', 'OII', ' OO'], {'O': o, 'I': ir, 'W': w})
        s.pattern(17, 20, ['OO', 'WO', 'IO', 'O '], {'O': o, 'I': ir, 'W': w})
    s.px(4, 24, o); s.px(5, 24, o)                       # nose
    for x, y in ((1, 23), (2, 23), (1, 26), (2, 25)):    # whiskers
        s.px(x, y, '#6a5220')
    s.px(7, 27, '#6a5220'); s.px(8, 27, '#6a5220')       # mouth
    return s


BAT = Mat('#7a5ab8', '#56408a', '#3e2c66', '#1e1236')
WING = Mat('#4a3478', '#342458', '#24183e', '#140a24')
BATEAR = Mat('#c87ab0', '#a05a8e', '#7a4068', '#1e1236')


def eyes(s, near, far, o, ir, w='#ffffff'):
    """Small two-eye face: near eye 3 px wide, far eye 2 px wide (three-quarter view)."""
    s.pattern(near[0], near[1], ['OOO', 'OWI', 'OII', ' OO'], {'O': o, 'I': ir, 'W': w})
    s.pattern(far[0], far[1], ['OO', 'WO', 'IO', 'O '], {'O': o, 'I': ir, 'W': w})


def shut(s, near, far, o):
    s.pattern(near[0], near[1] + 2, ['OOO'], {'O': o})
    s.pattern(far[0], far[1] + 2, ['OO'], {'O': o})


def dusklet(sleep=False):
    """Dark. A bat kit wrapped in its own wings like a cloak, tall pointed ears, glowing eyes and two small fangs."""
    s = Sprite()
    # open wing behind, spread to the right, scalloped trailing edge
    s.poly([(26, 24), (34, 18), (42, 14), (48, 16), (49, 22), (47, 28), (44, 26), (43, 32), (39, 30), (38, 36),
            (34, 33), (30, 36)], WING)
    for x0, y0, x1, y1 in ((34, 19, 44, 27), (33, 21, 40, 31)):      # wing finger bones
        for t in range(0, 9):
            s.px(round(x0 + (x1 - x0) * t / 8), round(y0 + (y1 - y0) * t / 8), '#5e4690')
    # feet
    s.poly([(16, 45), (20, 45), (20, 49), (15, 49)], BAT, depth=1)
    s.poly([(23, 45), (27, 45), (28, 49), (23, 49)], BAT, depth=1)
    # body
    s.poly([(12, 30), (17, 26), (25, 26), (30, 31), (31, 39), (28, 46), (14, 46), (11, 39)], BAT)
    # near wing wrapped over the body like a cloak
    s.poly([(11, 30), (17, 28), (22, 34), (23, 46), (19, 44), (16, 47), (13, 44), (10, 46), (9, 37)], WING, line=True)
    # ears
    s.poly([(10, 16), (8, 2), (16, 11)], BAT, line=True)
    s.poly([(10, 13), (9, 6), (13, 11)], BATEAR, depth=1)
    s.poly([(22, 12), (28, 1), (29, 15)], BAT)
    s.poly([(24, 12), (27, 5), (27, 13)], BATEAR, depth=1)
    # head
    s.poly([(9, 17), (13, 12), (23, 11), (29, 15), (30, 21), (27, 27), (20, 29), (13, 28), (9, 24)], BAT, line=True)
    o = '#140a24'
    if sleep:
        shut(s, (11, 17), (21, 17), o)
    else:                                                     # glowing yellow eyes, slit pupils
        s.pattern(11, 17, ['OOO', 'YYO', 'YKY', ' OO'], {'O': o, 'Y': '#ffd84a', 'K': o})
        s.pattern(21, 17, ['OO', 'YO', 'KY', 'O '], {'O': o, 'Y': '#ffd84a', 'K': o})
    for x in range(13, 18):
        s.px(x, 24, o)                                        # mouth
    s.px(14, 25, '#ffffff'); s.px(17, 25, '#ffffff')          # fangs
    return s


HARE = Mat('#fff6e0', '#e8d8b4', '#c8b48c', '#5a4428')
GOLD = Mat('#f4c848', '#d4a020', '#a87818', '#5a3c08')
PINK = Mat('#f6c4cc', '#e09aa8', '#c07888', '#5a4428')
ORB = Mat('#fffbd0', '#f6e27a', '#e8c850', '#8a6a18')


def glimmo(sleep=False):
    """Light. A small hare spirit: long gold-tipped ears, a halo ring floating above, a glowing orb for a tail."""
    s = Sprite()
    # glowing orb tail (behind)
    s.oval(28, 36, 36, 44, ORB, depth=2)
    # far ear
    s.poly([(18, 15), (20, 7), (23, 5), (25, 8), (23, 16)], HARE)
    s.poly([(20, 10), (22, 6), (24, 8), (23, 11)], GOLD, depth=1)
    # far foot
    s.poly([(20, 45), (28, 45), (29, 49), (19, 49)], HARE, depth=1)
    # body: sitting up, round
    s.poly([(12, 30), (17, 26), (24, 26), (29, 31), (31, 39), (29, 46), (14, 46), (11, 39)], HARE)
    # near haunch and long foot
    s.oval(19, 35, 29, 45, HARE, line=True, depth=2)
    s.poly([(10, 45), (22, 45), (24, 49), (8, 49)], HARE, line=True, depth=1)
    # forepaw
    s.poly([(11, 33), (15, 33), (15, 36), (11, 37)], HARE, line=True, depth=1)
    # star mark on the chest
    s.pattern(15, 37, [' G ', 'GGG', ' G '], {'G': '#e8b830'})
    # head
    s.poly([(7, 21), (10, 16), (17, 14), (23, 16), (25, 21), (23, 27), (17, 30), (11, 29), (7, 26)], HARE, line=True)
    # near ear: long, gold tip
    s.poly([(10, 17), (8, 9), (10, 4), (14, 5), (16, 10), (15, 16)], HARE, line=True)
    s.poly([(11, 14), (10, 10), (12, 8), (14, 10), (14, 14)], PINK, depth=1)
    s.poly([(9, 8), (10, 4), (14, 5), (15, 9), (12, 9)], GOLD, depth=1)
    # halo: a flat gold ring floating above the ear tips
    D, G, L = '#8a6a18', '#f4c848', '#fff3a8'
    for x in range(11, 23):
        s.px(x, 0, D); s.px(x, 1, L if x in (13, 14) else G); s.px(x, 2, D)
    s.px(10, 1, D); s.px(23, 1, D)
    o = '#3a2a10'
    if sleep:
        shut(s, (10, 19), (19, 19), o)
    else:
        eyes(s, (10, 19), (19, 19), o, '#8a5ab8')
    s.px(7, 23, '#c07888'); s.px(8, 24, o)                    # nose, mouth
    return s


SEAL = Mat('#dceef8', '#aacbe2', '#80a8c8', '#24405a')
ICE = Mat('#bfeaff', '#7ccaf0', '#4aa0d8', '#16426a')


def frostle(sleep=False):
    """Ice. A snow seal pup lying on its belly: ice-crystal crest, icicle whiskers, flippers."""
    s = Sprite()
    # tail flippers (behind)
    s.poly([(40, 40), (46, 35), (49, 36), (47, 42), (49, 47), (45, 48), (40, 45)], SEAL, depth=1)
    # ice crest: three crystal spikes on the crown
    s.poly([(9, 22), (10, 13), (12, 21)], ICE, depth=1)
    s.poly([(12, 21), (14, 9), (17, 21)], ICE, depth=1)
    s.poly([(17, 22), (20, 12), (21, 23)], ICE, depth=1)
    # body: long, lying flat, tapering to the tail
    s.poly([(10, 30), (18, 26), (28, 27), (36, 31), (42, 37), (43, 43), (38, 46), (24, 48), (12, 48), (8, 44)], SEAL)
    # head, raised
    s.poly([(4, 30), (6, 24), (12, 20), (20, 20), (25, 24), (26, 31), (22, 37), (14, 39), (7, 37), (3, 34)], SEAL, line=True)
    # front flipper
    s.poly([(14, 41), (20, 40), (24, 45), (22, 49), (12, 49), (11, 45)], SEAL, line=True, depth=1)
    o = '#16303e'
    if sleep:
        shut(s, (8, 26), (17, 26), o)
    else:
        eyes(s, (8, 26), (17, 26), o, '#4a78a8')
    s.px(3, 31, o); s.px(4, 31, o); s.px(3, 32, o)            # nose
    for x, y in ((0, 30), (1, 30), (0, 33), (1, 33), (5, 35), (6, 35)):   # icicle whiskers, mouth
        s.px(x, y, '#7ccaf0' if y != 35 else '#24405a')
    return s


HOG = Mat('#c08250', '#8e5a32', '#6a4024', '#3a200e')
HOGF = Mat('#8e5a32', '#7a4c2a', '#6a4024', '#3a200e')
BRAMBLE = Mat('#56963e', '#3a6e2a', '#2a521e', '#122810')


def bramblor(sleep=False):
    """Plant. A hedgehog whose back is a dome of tangled bramble: thorns, a few berries, a pointed snout."""
    s = Sprite()
    # far legs
    s.poly([(17, 42), (20, 42), (20, 49), (16, 49)], HOGF, depth=1)
    s.poly([(35, 42), (38, 42), (38, 49), (34, 49)], HOGF, depth=1)
    # body and pointed snout
    s.poly([(2, 33), (8, 28), (16, 26), (30, 26), (40, 30), (44, 36), (42, 43), (32, 45), (14, 45), (8, 41), (2, 35)], HOG)
    # near legs
    s.poly([(12, 41), (16, 41), (16, 49), (11, 49)], HOG, line=True, depth=1)
    s.poly([(30, 41), (34, 41), (34, 49), (29, 49)], HOG, line=True, depth=1)
    # bramble dome with thorny, jagged outline
    s.poly([(13, 30), (14, 24), (12, 21), (17, 20), (18, 15), (22, 17), (24, 12), (28, 15), (32, 12), (34, 17),
            (39, 16), (39, 21), (44, 22), (42, 27), (46, 30), (43, 34), (45, 38), (40, 38), (36, 36), (26, 35), (18, 34)],
           BRAMBLE, line=True)
    # thorns poking out and berries in the tangle
    for x, y in ((24, 11), (32, 11), (40, 15), (46, 29), (12, 20), (18, 14)):
        s.px(x, y, '#e8d8a0')
    for x, y in ((22, 22), (30, 19), (36, 25), (27, 29), (40, 31)):
        s.pattern(x, y, ['RR', 'Rr'], {'R': '#d8304a', 'r': '#8a1830'})
    o = '#2a1408'
    if sleep:
        s.pattern(9, 31, ['OOO'], {'O': o})
    else:
        s.pattern(9, 29, ['OOO', 'OWI', 'OII', ' OO'], {'O': o, 'I': '#5a3418', 'W': '#ffffff'})
    s.px(1, 33, o); s.px(2, 33, o); s.px(1, 34, o)            # nose
    s.px(5, 37, '#6a4024'); s.px(6, 37, '#6a4024')            # mouth
    return s


BIRD = Mat('#6ab4ec', '#4088c8', '#2c6aa4', '#142e5a')
BIRDF = Mat('#4088c8', '#3474b0', '#2c6aa4', '#142e5a')
BCREAM = Mat('#fff0d4', '#e4cfa4', '#c4ac7c', '#5a4428')
BEAK = Mat('#f6a838', '#d47c1c', '#a85a10', '#5a2c08')


def pipsqueet(sleep=False):
    """Air. A round fledgling: three-feather crest, one wing lifted, fan tail, thin legs."""
    s = Sprite()
    # fan tail (behind)
    s.poly([(34, 36), (42, 30), (47, 31), (44, 36), (48, 39), (43, 42), (35, 42)], BIRDF, depth=1)
    # thin legs and toes
    for x in (17, 25):
        for y in range(42, 49):
            s.px(x, y, '#d47c1c')
        s.pattern(x - 2, 48, ['OOOOO'], {'O': '#a85a10'})
    # crest: three feathers
    s.poly([(17, 13), (15, 4), (19, 11)], BIRD, depth=1)
    s.poly([(19, 12), (21, 2), (23, 11)], BIRD, depth=1)
    s.poly([(23, 12), (28, 4), (26, 13)], BIRD, depth=1)
    # round body
    s.oval(9, 11, 37, 43, BIRD)
    s.poly([(12, 28), (20, 26), (27, 30), (29, 37), (24, 42), (15, 42), (11, 37)], BCREAM, depth=2)
    # lifted wing
    s.poly([(28, 22), (34, 14), (40, 11), (44, 13), (42, 19), (38, 24), (33, 29), (28, 30)], BIRD, line=True)
    s.poly([(36, 16), (42, 13), (40, 18), (36, 21)], BIRDF, depth=1)
    # beak
    s.poly([(4, 24), (11, 21), (12, 27), (6, 26)], BEAK, line=True, depth=1)
    o = '#0e1e36'
    if sleep:
        shut(s, (12, 18), (21, 18), o)
    else:
        eyes(s, (12, 18), (21, 18), o, '#2a4a7a')
    return s


GRUB = Mat('#94d052', '#62a032', '#467824', '#1e3a10')
HELM = Mat('#e4c84a', '#b8962a', '#8a6c18', '#3e2e08')


def grubbit(sleep=False):
    """Bug. A plump larva in an S-curve: armoured head plate, stubby antennae, segment plates, little legs."""
    s = Sprite()
    # body segments, tail first (back to front), curving up into the raised head
    segs = [(44, 43, 4), (38, 43, 5), (31, 42, 5), (25, 40, 6), (20, 35, 6), (17, 28, 6)]
    for i, (cx, cy, r) in enumerate(segs):
        s.oval(cx - r, cy - r, cx + r, cy + r, GRUB, line=i > 0, depth=2)
    # head with armoured plate
    s.oval(6, 11, 24, 27, GRUB, line=True)
    s.poly([(6, 18), (8, 12), (14, 9), (21, 10), (25, 15), (24, 19), (15, 16)], HELM, line=True, depth=2)
    # antennae with knobs
    for (x0, y0), (x1, y1) in (((12, 10), (9, 3)), ((19, 10), (22, 3))):
        for t in range(6):
            s.px(round(x0 + (x1 - x0) * t / 5), round(y0 + (y1 - y0) * t / 5), '#3e2e08')
        s.pattern(x1 - 1, y1 - 1, ['KK', 'KK'], {'K': '#e4c84a'})
    o = '#142a08'
    if sleep:
        shut(s, (9, 18), (17, 18), o)
    else:
        eyes(s, (9, 18), (17, 18), o, '#3a5a1a')
    s.px(8, 24, o); s.px(9, 25, o); s.px(10, 25, o)           # small mouth
    return s


MOTH = Mat('#cfaeee', '#9e7ccc', '#7a5aa8', '#3a2458')
MOTHF = Mat('#9e7ccc', '#8a68b8', '#7a5aa8', '#3a2458')
MFUR = Mat('#fff4e4', '#e4d0b8', '#c4ac90', '#5a4430')


def mothmallow(sleep=False):
    """Bug/Light. A fluffy moth: big rounded wings with eye-spots, a fur mane, feathered antennae."""
    s = Sprite()
    # far wings, peeking out on the left
    s.poly([(14, 22), (6, 14), (2, 18), (3, 28), (10, 32), (15, 30)], MOTHF, depth=2)
    s.poly([(14, 32), (6, 34), (5, 40), (11, 42), (16, 38)], MOTHF, depth=1)
    # thin legs
    for x in (18, 24):
        for y in range(43, 49):
            s.px(x, y, '#5a4430')
        s.px(x - 1, 49, '#5a4430'); s.px(x + 1, 49, '#5a4430')
    # body (fluffy, cream)
    s.poly([(15, 28), (20, 25), (26, 27), (29, 33), (28, 41), (24, 45), (18, 45), (14, 40), (13, 33)], MFUR)
    for y in (33, 37, 41):                                     # segment lines
        for x in range(16, 27):
            if (x + y) % 2 == 0:
                s.px(x, y, '#e4d0b8')
    # near wings: big upper wing with an eye-spot, smaller lower wing
    s.poly([(24, 24), (30, 14), (38, 8), (46, 9), (49, 16), (47, 26), (40, 31), (30, 32)], MOTH, line=True)
    s.poly([(26, 33), (36, 33), (43, 37), (42, 44), (34, 46), (27, 42)], MOTH, line=True)
    s.pattern(37, 14, [' YYY ', 'YKKKY', 'YKWKY', 'YKKKY', ' YYY '], {'Y': '#f4c848', 'K': '#3a2458', 'W': '#ffffff'})
    s.pattern(34, 37, [' YY ', 'YKKY', ' YY '], {'Y': '#f4c848', 'K': '#3a2458'})
    # mane of fur and head
    s.poly([(11, 24), (13, 21), (16, 23), (19, 20), (22, 23), (25, 21), (27, 25), (24, 29), (14, 29)], MFUR, line=True, depth=1)
    s.oval(11, 9, 26, 24, MFUR, line=True)
    # feathered antennae
    for (x0, y0), (x1, y1) in (((15, 10), (10, 1)), ((21, 10), (25, 1))):
        for t in range(7):
            x, y = round(x0 + (x1 - x0) * t / 6), round(y0 + (y1 - y0) * t / 6)
            s.px(x, y, '#5a4430')
            if 1 < t < 6:
                s.px(x - 1, y + 1, '#8a6c50'); s.px(x + 1, y + 1, '#8a6c50')
    o = '#2a1a3a'
    if sleep:
        shut(s, (13, 14), (20, 14), o)
    else:
        eyes(s, (13, 14), (20, 14), o, '#6a4a9a')
    s.px(14, 20, o); s.px(15, 20, o)                           # mouth
    return s


PIXEL = {
    'cindrel': cindrel, 'dripling': dripling, 'sproutle': sproutle, 'zaprat': zaprat, 'dusklet': dusklet,
    'glimmo': glimmo, 'frostle': frostle, 'bramblor': bramblor, 'pipsqueet': pipsqueet, 'grubbit': grubbit,
    'mothmallow': mothmallow,
}

CREATURES = {}


def pixel_art(name, sleep=False):
    """The art-pixel image (1 px per art pixel, RGBA) of a pixel-art creature."""
    return PIXEL[name](sleep=sleep).render()


def render(name, out_dir, sleep=False):
    if name in PIXEL:
        path = os.path.join(out_dir, name + ('_sleep' if sleep else '') + '.png')
        PIXEL[name](sleep=sleep).image().save(path)
        return path
    svg = Svg()
    CREATURES[name](svg, sleep=sleep) if sleep else CREATURES[name](svg)
    path = os.path.join(out_dir, name + ('_sleep' if sleep else '') + '.svg')
    open(path, 'w').write(svg.text())
    subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), path, '-o', path[:-4] + '.png'], check=True)
    return path


if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for n in list(PIXEL) + list(CREATURES):
        render(n, out)
    render('sproutle', out, sleep=True)
    print('rendered', list(PIXEL) + list(CREATURES) + ['sproutle_sleep'])
