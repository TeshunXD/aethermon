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


def dusklet(svg, sleep=False):
    """Dark. A bat kit wrapped in its own wings like a cloak, tall pointed ears, glowing eyes and two small fangs."""
    p, ps, pl = '#6b52b8', '#41307c', '#9b86e0'
    m, ms = '#3a2a6c', '#241848'
    fz, fzs = '#c8b8f2', '#9886d0'
    ground_shadow(svg, 210, 220)
    # far wing (behind)
    shape(svg, 'M240 230 C290 206 338 214 366 244 C346 250 340 270 352 292 C330 290 318 304 322 328 C300 316 280 320 268 340 C258 300 250 262 240 230 Z', ms, '#170e30')
    # body
    shape(svg, 'M156 320 C150 266 180 236 220 236 C262 236 288 268 282 322 C278 362 252 384 218 384 C182 384 160 362 156 320 Z',
          p, ps, light=('M172 270 C186 248 206 242 230 244 L226 254 C206 254 188 266 178 286 Z', pl))
    shape(svg, tufts(216, 300, 44, 50, 5, 0.12, 0.0, 6.283), fz, fzs, outline=False)
    # feet with claws
    for fx in (190, 244):
        shape(svg, f'M{fx - 18} 392 C{fx - 18} 378 {fx + 18} 378 {fx + 18} 392 Z', ps)
    # near wing wrapping the front like a cloak
    shape(svg, 'M196 236 C150 240 120 270 112 312 C128 306 140 314 140 332 C156 322 172 330 176 348 C190 336 206 340 214 352 C214 308 210 266 196 236 Z', m, ms)
    stroke(svg, 'M190 244 C170 270 158 300 152 330', color=pl, width=3)
    stroke(svg, 'M192 250 C186 280 184 312 188 344', color=pl, width=3)
    # ears
    shape(svg, 'M204 154 L246 66 L250 170 Z', ps, '#2a1d56')
    shape(svg, 'M124 160 L102 62 L168 134 Z', p, ps)
    shape(svg, 'M132 150 L118 90 L156 134 Z', '#e48ad0', '#b85ea6', outline=False)
    # head
    shape(svg, 'M108 196 C108 150 146 126 188 128 C232 130 256 162 252 200 C248 238 218 256 182 256 C140 256 108 234 108 196 Z',
          p, ps, light=('M124 166 C136 144 160 134 188 136 L184 146 C160 146 140 156 130 174 Z', pl))
    shape(svg, tufts(180, 136, 34, 14, 4, 0.5, 3.4, 6.0), p, ps, outline=False)
    # face
    if sleep:
        eye(svg, 150, 192, 15, 12, '#ffd84a', closed=True)
        eye(svg, 208, 190, 12, 11, '#ffd84a', closed=True)
    else:
        eye(svg, 150, 190, 16, 17, '#ffd84a', look=(-3, 1), pupil='slit', lid=0.18, tilt=-10, sclera='#1a1030', glow=True)
        eye(svg, 208, 188, 12, 15, '#ffd84a', look=(-2, 1), pupil='slit', lid=0.18, tilt=10, sclera='#1a1030', glow=True)
    fill(svg, 'M138 220 C138 214 146 212 150 216 C152 222 146 226 142 225 C139 224 138 222 138 220 Z', OUTLINE)
    stroke(svg, 'M146 234 C158 242 172 242 182 234', width=4)
    fill(svg, 'M156 238 L160 248 L164 239 Z', '#ffffff')
    fill(svg, 'M170 238 L174 248 L178 238 Z', '#ffffff')


def glimmo(svg, sleep=False):
    """Light. A small hare spirit: long gold-tipped ears, a halo ring floating above, a glowing orb for a tail."""
    c, cs, cl = '#fff7e6', '#e8cfa2', '#ffffff'
    gd, gds = '#ffcc4d', '#d9971b'
    ground_shadow(svg, 210, 190)
    # tail orb with glow
    svg.add('<circle cx="300" cy="320" r="46" fill="#fff3b0" opacity="0.35"/><circle cx="300" cy="320" r="32" fill="#fff3b0" opacity="0.5"/>')
    shape(svg, 'M300 298 C314 298 324 308 324 322 C324 336 314 346 300 346 C286 346 276 336 276 322 C276 308 286 298 300 298 Z', '#fffbe0', '#ffe27a')
    # far ear
    shape(svg, 'M212 142 C220 92 240 54 262 50 C282 52 276 98 256 140 C246 158 226 162 214 156 Z', cs, '#cfae7a')
    shape(svg, 'M246 64 C256 56 268 54 274 60 C270 78 262 92 252 100 C248 88 246 76 246 64 Z', gds, None, outline=False)
    # body
    shape(svg, 'M156 324 C152 276 180 248 218 248 C258 248 282 278 278 326 C274 364 250 382 218 382 C184 382 160 362 156 324 Z',
          c, cs, light=('M172 280 C186 258 206 254 228 256 L224 266 C206 266 188 276 178 294 Z', cl))
    # star mark on the chest
    shape(svg, 'M214 288 L221 304 L238 305 L225 316 L230 333 L214 323 L198 333 L203 316 L190 305 L207 304 Z', gd, gds, line=4)
    # feet
    shape(svg, 'M164 384 C160 368 176 360 196 364 C210 368 214 380 206 390 C190 396 172 394 164 384 Z', c, cs)
    shape(svg, 'M236 386 C236 372 252 366 268 372 C278 378 276 390 266 394 C252 396 240 394 236 386 Z', cs, None)
    # near ear
    shape(svg, 'M146 150 C132 100 134 50 156 36 C180 26 192 74 186 122 C184 146 172 162 156 162 Z', c, cs)
    shape(svg, 'M152 66 C150 48 158 36 168 36 C176 40 180 56 180 72 C172 74 160 72 152 66 Z', gd, gds, outline=False)
    shape(svg, 'M156 136 C148 104 150 76 160 66 C170 72 174 100 172 128 C170 140 162 144 156 136 Z', '#ffd6dc', '#f0a8b4', outline=False)
    # head
    shape(svg, 'M110 206 C110 162 146 140 186 142 C228 144 252 174 248 210 C244 246 214 264 180 264 C140 264 110 244 110 206 Z',
          c, cs, light=('M126 176 C138 154 162 146 190 148 L186 158 C162 158 142 168 132 186 Z', cl))
    # halo
    svg.add('<ellipse cx="176" cy="122" rx="54" ry="14" fill="none" stroke="#fff3b0" stroke-width="14" opacity="0.45"/>')
    svg.add(f'<ellipse cx="176" cy="122" rx="54" ry="14" fill="none" stroke="{OUTLINE}" stroke-width="12"/>')
    svg.add(f'<ellipse cx="176" cy="122" rx="54" ry="14" fill="none" stroke="{gd}" stroke-width="6"/>')
    # face
    if sleep:
        eye(svg, 152, 204, 15, 12, '#7a5cd6', closed=True)
        eye(svg, 208, 202, 12, 11, '#7a5cd6', closed=True)
    else:
        eye(svg, 152, 202, 15, 18, '#7a5cd6', look=(-3, 2))
        eye(svg, 208, 200, 12, 16, '#7a5cd6', look=(-3, 2))
    fill(svg, 'M126 226 C126 220 134 219 138 222 C139 228 134 231 130 230 C127 229 126 228 126 226 Z', '#f08aa0')
    stroke(svg, 'M132 236 C140 244 152 244 160 236', width=4)
    for sx, sy, r in ((86, 120, 9), (276, 170, 7), (100, 300, 6)):
        fill(svg, f'M{sx} {sy - r} L{sx + r * 0.3} {sy - r * 0.3} L{sx + r} {sy} L{sx + r * 0.3} {sy + r * 0.3} L{sx} {sy + r} L{sx - r * 0.3} {sy + r * 0.3} L{sx - r} {sy} L{sx - r * 0.3} {sy - r * 0.3} Z', gd)


def frostle(svg, sleep=False):
    """Ice. A snow seal pup lying on its belly: ice-crystal crest, icicle whiskers, flippers."""
    w, ws, wl = '#d6eeff', '#93bfe8', '#ffffff'
    ic, ics = '#8fe6ff', '#45acd9'
    ground_shadow(svg, 225, 260)
    # tail flippers
    shape(svg, 'M318 360 C340 344 368 332 392 336 C384 352 368 362 348 368 C368 370 384 380 390 394 C366 396 340 388 318 378 Z', ws, '#6f9ccc')
    # far flipper
    shape(svg, 'M246 352 C262 360 278 378 280 396 C262 396 246 386 238 370 Z', ws, None)
    # body: long teardrop lying down
    shape(svg, 'M112 300 C112 252 160 228 220 232 C282 236 330 282 334 330 C338 370 300 392 236 392 C164 392 112 360 112 300 Z',
          w, ws, light=('M136 270 C158 246 196 238 236 242 L232 252 C196 250 164 260 144 282 Z', wl))
    for sx, sy in ((262, 278), (290, 304), (276, 330), (300, 340)):
        fill(svg, f'M{sx} {sy - 4} C{sx + 4} {sy - 4} {sx + 6} {sy} {sx + 4} {sy + 3} C{sx} {sy + 6} {sx - 5} {sy + 2} {sx} {sy - 4} Z', ws, 0.8)
    # near flipper
    shape(svg, 'M168 340 C152 356 136 378 132 398 C156 400 178 388 190 368 Z', w, ws)
    # head
    shape(svg, 'M84 236 C84 186 126 160 176 162 C226 164 254 196 250 240 C246 280 212 300 168 300 C118 300 84 280 84 236 Z',
          w, ws, light=('M100 208 C114 184 142 172 176 172 L172 182 C142 182 118 192 106 214 Z', wl))
    # ice crest
    for (x0, h, wd) in ((132, 58, 22), (162, 84, 26), (196, 62, 22)):
        shape(svg, f'M{x0 - wd / 2} 170 L{x0} {170 - h} L{x0 + wd / 2} 170 Z', ic, ics, line=5)
        stroke(svg, f'M{x0 - 2} {172 - h * 0.7} L{x0 - 4} 166', color='#ffffff', width=3)
    # muzzle + icicle whiskers
    shape(svg, 'M92 250 C88 236 104 226 120 228 C134 232 140 246 134 258 C122 268 98 266 92 250 Z', '#ffffff', '#c9e2f6')
    fill(svg, 'M92 238 C92 232 100 230 104 234 C106 240 100 244 96 243 C93 242 92 240 92 238 Z', OUTLINE)
    for k, yy in enumerate((246, 256)):
        shape(svg, f'M92 {yy} L60 {yy - 4 + k * 10} L92 {yy + 5} Z', ic, ics, line=3.5)
    stroke(svg, 'M108 262 C116 268 126 266 132 260', width=4)
    # face
    if sleep:
        eye(svg, 140, 222, 15, 12, '#1d2d55', closed=True)
        eye(svg, 202, 220, 13, 11, '#1d2d55', closed=True)
    else:
        eye(svg, 140, 220, 15, 19, '#1d2d55', look=(-3, 1))
        eye(svg, 202, 218, 13, 17, '#1d2d55', look=(-3, 1))
    fill(svg, 'M156 250 C162 246 170 250 168 256 C164 260 156 256 156 250 Z', '#9fc8f0', 0.8)


def bramblor(svg, sleep=False):
    """Plant. A hedgehog whose back is a dome of tangled bramble: thorns, a few berries, a pointed snout."""
    br, brs, brl = '#c48b5a', '#8c5a34', '#e6b585'
    v, vs = '#4f9440', '#2c5e27'
    th = '#f0e1b4'
    ground_shadow(svg, 220, 250)
    # far legs
    leg(svg, 284, 348, 296, 26, 24, brs, None, toes=False)
    leg(svg, 190, 350, 198, 26, 24, brs, None, toes=False)
    # bramble dome (back)
    shape(svg, tufts(250, 300, 110, 92, 9, 0.16, 3.25, 6.38), v, vs, light=('M170 240 C210 210 270 204 320 226 L316 236 C270 218 214 222 178 248 Z', '#7cc35f'))
    for k, (x0, y0, x1, y1) in enumerate(((168, 288, 214, 226), (200, 318, 262, 222), (236, 318, 300, 234), (276, 316, 336, 262), (190, 250, 330, 290))):
        stroke(svg, f'M{x0} {y0} Q{(x0 + x1) / 2 + 20} {(y0 + y1) / 2 - 10} {x1} {y1}', color=vs, width=6)
    for tx, ty, ang in ((206, 214, -40), (250, 204, -10), (292, 212, 20), (330, 238, 45), (176, 236, -60), (346, 276, 70)):
        svg.add(f'<path d="M{tx - 7} {ty + 6} L{tx} {ty - 14} L{tx + 7} {ty + 6} Z" fill="{th}" stroke="{OUTLINE}" stroke-width="4" stroke-linejoin="round" transform="rotate({ang} {tx} {ty})"/>')
    for bx, by in ((238, 246), (300, 262), (266, 288), (318, 300)):
        shape(svg, f'M{bx - 11} {by} C{bx - 11} {by - 8} {bx - 5} {by - 12} {bx} {by - 12} C{bx + 7} {by - 12} {bx + 11} {by - 6} {bx + 11} {by} C{bx + 11} {by + 8} {bx + 6} {by + 12} {bx} {by + 12} C{bx - 6} {by + 12} {bx - 11} {by + 7} {bx - 11} {by} Z', '#d8384c', '#9c1f33', line=4)
    # near legs
    leg(svg, 186, 336, 178, 34, 30, br, brs)
    leg(svg, 290, 336, 298, 34, 30, br, brs)
    # belly / underside
    shape(svg, 'M150 330 C150 300 190 292 250 294 C310 296 348 310 348 336 C348 360 300 370 246 370 C190 370 150 358 150 330 Z', br, brs, light=('M170 312 C200 300 250 298 300 304 L296 314 C250 308 206 310 176 322 Z', brl))
    # head with pointed snout
    shape(svg, 'M86 262 C84 240 104 220 136 214 C172 208 204 222 212 250 C220 280 198 304 164 308 C130 312 104 300 96 286 C82 284 66 280 62 272 C66 262 78 262 86 262 Z',
          br, brs, light=('M100 236 C118 220 148 214 176 218 L172 228 C146 226 122 232 106 246 Z', brl))
    fill(svg, 'M54 268 C54 260 64 258 70 262 C74 268 68 276 62 275 C57 274 54 272 54 268 Z', OUTLINE)
    shape(svg, tufts(178, 222, 40, 16, 4, 0.6, 3.5, 6.0), v, vs)
    # face
    if sleep:
        eye(svg, 124, 252, 12, 10, '#2a1d2f', closed=True)
        eye(svg, 168, 250, 10, 9, '#2a1d2f', closed=True)
    else:
        eye(svg, 124, 250, 12, 14, '#3b2416', look=(-3, 1), lid=0.15)
        eye(svg, 168, 248, 10, 13, '#3b2416', look=(-2, 1), lid=0.15)
    stroke(svg, 'M80 284 C92 290 104 290 112 284', width=4)


def pipsqueet(svg, sleep=False):
    """Air. A round fledgling: three-feather crest, one wing lifted, fan tail, thin legs."""
    b, bs, bl = '#7cc7ef', '#4690c6', '#c6ecff'
    belly, bellys = '#fff3dc', '#ead0a2'
    bk, bks = '#ffb13d', '#d97c12'
    ground_shadow(svg, 210, 180)
    # tail fan
    for k, ang in enumerate((-30, -10, 10)):
        svg.add(f'<g transform="rotate({ang} 290 300)">')
        shape(svg, 'M286 300 C300 270 330 256 352 260 C346 282 324 302 296 310 Z', bs if k != 1 else b, '#2f6ea4')
        svg.add('</g>')
    # legs
    for lx in (190, 232):
        stroke(svg, f'M{lx} 350 L{lx - 4} 392', width=12)
        stroke(svg, f'M{lx} 350 L{lx - 4} 392', color=bks, width=6)
        stroke(svg, f'M{lx - 4} 394 L{lx - 20} 398 M{lx - 4} 394 L{lx + 8} 398', color=OUTLINE, width=6)
    # round body
    shape(svg, 'M126 270 C126 200 180 166 230 168 C290 170 320 214 318 270 C316 330 270 362 218 362 C164 362 126 330 126 270 Z',
          b, bs, light=('M146 228 C164 194 200 180 236 182 L232 192 C200 192 172 206 156 236 Z', bl))
    shape(svg, 'M146 292 C146 256 176 240 210 242 C246 244 268 268 264 300 C260 332 236 350 206 350 C172 350 146 326 146 292 Z', belly, bellys)
    stroke(svg, 'M176 268 L190 280 L204 268 M196 296 L210 308 L224 296', color=bellys, width=3)
    # crest
    for (x0, y0, x1, y1) in ((206, 172, 190, 118), (220, 170, 226, 108), (234, 174, 260, 124)):
        shape(svg, f'M{x0 - 7} {y0} C{x0 - 10} {(y0 + y1) / 2} {x1 - 10} {y1 + 12} {x1} {y1} C{x1 + 8} {y1 + 12} {x0 + 10} {(y0 + y1) / 2} {x0 + 7} {y0} Z', b, bs, line=5)
    # lifted wing
    shape(svg, 'M262 238 C298 214 336 202 360 212 C350 232 340 238 352 254 C334 256 324 266 330 284 C306 282 286 278 270 266 Z', b, bs)
    stroke(svg, 'M282 244 C304 232 326 226 344 226', color=bl, width=3)
    # beak + face
    shape(svg, 'M138 232 C120 230 102 238 96 246 C108 252 124 254 140 250 Z', bk, bks)
    if sleep:
        eye(svg, 168, 222, 14, 12, '#1e2a48', closed=True)
        eye(svg, 222, 220, 11, 10, '#1e2a48', closed=True)
    else:
        eye(svg, 168, 220, 14, 17, '#1e2a48', look=(-3, 1))
        eye(svg, 222, 218, 11, 15, '#1e2a48', look=(-2, 1))
    fill(svg, 'M150 250 C156 246 164 250 162 256 C158 260 150 256 150 250 Z', '#ff9aa8', 0.7)


def grubbit(svg, sleep=False):
    """Bug. A plump larva in an S-curve: armoured head plate, stubby antennae, segment plates, little legs."""
    g, gs, gl = '#9bd35c', '#5c9a33', '#cdf09a'
    pl, pls = '#6fae3f', '#467d25'
    hd, hds = '#ffd66b', '#d9a631'
    ground_shadow(svg, 230, 280)
    # segments from the tail forward (back to front)
    segs = [(352, 372, 30, 26), (318, 362, 38, 34), (276, 348, 46, 42), (230, 334, 52, 48)]
    for k, (cx, cy, rx, ry) in enumerate(segs):
        shape(svg, f'M{cx - rx} {cy} C{cx - rx} {cy - ry * 0.56} {cx - rx * 0.56} {cy - ry} {cx} {cy - ry} C{cx + rx * 0.56} {cy - ry} {cx + rx} {cy - ry * 0.56} {cx + rx} {cy} C{cx + rx} {cy + ry * 0.56} {cx + rx * 0.56} {cy + ry} {cx} {cy + ry} C{cx - rx * 0.56} {cy + ry} {cx - rx} {cy + ry * 0.56} {cx - rx} {cy} Z',
              g, gs, light=(f'M{cx - rx * 0.8} {cy - ry * 0.3} C{cx - rx * 0.6} {cy - ry * 0.9} {cx} {cy - ry * 0.95} {cx + rx * 0.4} {cy - ry * 0.8} L{cx + rx * 0.3} {cy - ry * 0.62} C{cx - rx * 0.2} {cy - ry * 0.7} {cx - rx * 0.5} {cy - ry * 0.5} {cx - rx * 0.65} {cy - ry * 0.15} Z', gl))
        shape(svg, f'M{cx - rx * 0.7} {cy - ry * 0.7} C{cx - rx * 0.3} {cy - ry * 1.06} {cx + rx * 0.3} {cy - ry * 1.06} {cx + rx * 0.7} {cy - ry * 0.7} C{cx + rx * 0.3} {cy - ry * 0.84} {cx - rx * 0.3} {cy - ry * 0.84} {cx - rx * 0.7} {cy - ry * 0.7} Z', pl, pls, line=4)
        if k >= 2:
            for lx in (cx - rx * 0.4, cx + rx * 0.3):
                shape(svg, f'M{lx - 6} {cy + ry - 6} L{lx - 8} {GROUND - 2} L{lx + 6} {GROUND - 2} L{lx + 6} {cy + ry - 8} Z', gs, None, line=4)
    # front body rising up
    shape(svg, 'M150 330 C140 290 150 246 184 228 C220 210 262 230 268 270 C272 306 254 338 220 350 C188 360 158 356 150 330 Z',
          g, gs, light=('M162 276 C168 250 186 236 210 234 L206 244 C188 246 176 260 172 282 Z', gl))
    stroke(svg, 'M170 300 C196 296 226 300 250 312', color=gs, width=4)
    for lx in (178, 222):
        shape(svg, f'M{lx - 6} 344 L{lx - 10} {GROUND - 2} L{lx + 6} {GROUND - 2} L{lx + 6} 342 Z', gs, None, line=4)
    # head with armour plate
    shape(svg, 'M104 228 C100 186 130 160 170 160 C212 160 236 188 232 226 C228 262 200 280 166 280 C128 280 108 262 104 228 Z',
          g, gs, light=('M118 204 C128 182 150 170 176 170 L172 180 C150 180 134 190 124 208 Z', gl))
    shape(svg, 'M112 200 C116 168 144 152 176 154 C206 156 228 176 228 204 C210 192 190 186 168 186 C146 186 126 192 112 200 Z', hd, hds)
    # antennae
    for (x0, y0, x1, y1) in ((150, 158, 128, 116), (190, 156, 206, 114)):
        stroke(svg, f'M{x0} {y0} Q{(x0 + x1) / 2 - 8} {(y0 + y1) / 2} {x1} {y1}', width=6)
        svg.add(f'<circle cx="{x1}" cy="{y1}" r="8" fill="{hd}" stroke="{OUTLINE}" stroke-width="5"/>')
    # mandibles
    shape(svg, 'M110 252 C96 256 90 268 98 276 C106 270 114 266 122 264 Z', hds, None, line=4)
    shape(svg, 'M142 266 C132 276 132 288 142 292 C146 282 152 276 158 272 Z', hds, None, line=4)
    if sleep:
        eye(svg, 140, 222, 12, 10, '#2a1d2f', closed=True)
        eye(svg, 192, 220, 10, 9, '#2a1d2f', closed=True)
    else:
        eye(svg, 140, 220, 12, 14, '#2a1d2f', look=(-2, 1), pupil='none', sclera='#2a1d2f')
        eye(svg, 192, 218, 10, 13, '#2a1d2f', look=(-2, 1), pupil='none', sclera='#2a1d2f')
    stroke(svg, 'M138 250 C148 256 160 256 168 250', width=4)


def mothmallow(svg, sleep=False):
    """Bug/Light. A fluffy moth: big rounded wings with eye-spots, a fur mane, feathered antennae."""
    f_, fs, fl = '#fff4ec', '#e2cbbd', '#ffffff'
    wg, wgs, wgl = '#c6b0f2', '#9a80d8', '#e6dbff'
    sp, sps = '#ffd36b', '#e0a52e'
    ground_shadow(svg, 210, 170)
    # far wings
    shape(svg, 'M232 228 C262 168 318 132 364 140 C386 172 372 222 330 250 C300 268 262 266 236 256 Z', wgs, '#7a60bc')
    shape(svg, 'M236 268 C270 270 312 286 330 318 C318 344 286 350 258 336 C238 324 228 298 236 268 Z', wgs, '#7a60bc')
    # body (abdomen) + legs
    shape(svg, 'M178 300 C176 270 196 252 220 252 C246 252 262 274 258 306 C254 342 238 368 218 368 C196 368 180 340 178 300 Z', f_, fs)
    for k in range(3):
        stroke(svg, f'M{188 + k * 2} {310 + k * 16} C{204} {316 + k * 16} {232} {316 + k * 16} {248 - k * 2} {310 + k * 16}', color=fs, width=3)
    for lx in (192, 214, 236):
        stroke(svg, f'M{lx} 362 L{lx - 6} 394', width=5)
    # near wings
    shape(svg, 'M184 236 C150 180 92 156 50 168 C34 204 56 252 104 270 C136 282 170 276 188 262 Z', wg, wgs,
          light=('M60 178 C92 168 136 180 166 214 L158 220 C130 192 94 182 66 188 Z', wgl))
    svg.add(f'<circle cx="104" cy="222" r="22" fill="{sp}" stroke="{OUTLINE}" stroke-width="4"/><circle cx="104" cy="222" r="9" fill="{OUTLINE}"/><circle cx="100" cy="218" r="3" fill="#ffffff"/>')
    shape(svg, 'M184 274 C150 278 108 296 94 330 C110 354 146 356 172 336 C188 322 194 298 184 274 Z', wg, wgs)
    svg.add(f'<circle cx="140" cy="318" r="10" fill="{sp}" stroke="{OUTLINE}" stroke-width="3.5"/>')
    # fur mane + head
    shape(svg, tufts(212, 246, 58, 36, 7, 0.22, 0.0, 6.283), fl, fs)
    shape(svg, 'M152 206 C152 170 178 150 212 150 C248 150 272 172 270 206 C268 240 242 256 210 256 C176 256 152 238 152 206 Z',
          f_, fs, light=('M166 184 C176 164 196 156 218 156 L214 166 C196 166 182 174 174 190 Z', fl))
    # feathered antennae
    for (x0, y0, x1, y1, side) in ((188, 156, 140, 84, -1), (232, 154, 270, 80, 1)):
        stroke(svg, f'M{x0} {y0} Q{(x0 + x1) / 2} {y0 - 20} {x1} {y1}', width=5)
        for t in (0.35, 0.55, 0.75, 0.92):
            px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t - 8 * (1 - abs(0.5 - t))
            stroke(svg, f'M{px} {py} l{side * 16} {6}', width=4)
            stroke(svg, f'M{px} {py} l{-side * 6} {-14}', width=4)
    if sleep:
        eye(svg, 190, 206, 13, 11, '#4b3a8a', closed=True)
        eye(svg, 240, 204, 11, 10, '#4b3a8a', closed=True)
    else:
        eye(svg, 190, 204, 14, 17, '#4b3a8a', look=(-3, 1))
        eye(svg, 240, 202, 12, 15, '#4b3a8a', look=(-2, 1))
    stroke(svg, 'M196 236 C204 242 214 242 222 236', width=4)
    fill(svg, 'M172 226 C178 222 186 226 184 232 C180 236 172 232 172 226 Z', '#f6a2b8', 0.7)


PIXEL = {'cindrel': cindrel, 'dripling': dripling, 'sproutle': sproutle, 'zaprat': zaprat}        # creatures already redrawn as pixel art

CREATURES = {
    'dusklet': dusklet,
    'glimmo': glimmo, 'frostle': frostle, 'bramblor': bramblor, 'pipsqueet': pipsqueet, 'grubbit': grubbit,
    'mothmallow': mothmallow,
}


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
