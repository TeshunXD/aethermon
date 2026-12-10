"""Every Aethermon, drawn as pixel art in code (style: docs/STYLE_FROM_REFS.md, renderer: pixel.py).

Each creature is a function that returns a pixel.Sprite on the 50 x 55 art grid, facing left in a
three-quarter view with its feet on pixel.GROUND. build.py scales the art 8x (nearest neighbour) to the
400 x 440 costumes. The starters also have a back view (*_back) for the player side of a battle,
drawn down to the bottom row so the stage edge cuts them off like the refs.

usage: creatures.py <out_dir>   writes <name>.png (8x) for every creature, pose and back view
"""
import os
import sys

from pixel import Sprite, Mat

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


# --- back views: the player's side of a battle (seen from behind, facing the enemy, cut off by the screen edge) ---

def cindrel_back():
    s = Sprite()
    # brush tail curling up the left side, ember tip
    s.poly([(10, 54), (4, 46), (1, 36), (2, 26), (6, 20), (10, 22), (9, 30), (11, 40), (16, 50)], FUR)
    s.poly([(2, 22), (1, 14), (4, 8), (5, 2), (8, 7), (10, 4), (11, 12), (10, 21), (6, 23)], RED, depth=2)
    s.poly([(4, 20), (4, 13), (6, 10), (7, 14), (8, 11), (9, 19)], YEL, depth=1)
    # body from behind
    s.poly([(10, 54), (9, 42), (13, 32), (21, 27), (33, 27), (41, 32), (45, 42), (46, 54)], FUR, line=True)
    s.poly([(20, 33), (26, 31), (33, 33), (28, 36), (22, 36)], Mat(FUR.shade, FUR.deep, FUR.deep, FUR.outline), depth=1)
    # cheek ruff peeking out on the right
    s.poly([(36, 26), (44, 24), (46, 28), (43, 31), (40, 30), (37, 31)], CREAM, depth=1)
    # back of the head
    s.poly([(18, 20), (20, 12), (27, 8), (36, 9), (42, 14), (44, 21), (41, 28), (33, 31), (23, 30), (18, 26)], FUR, line=True)
    # ears (backs of the ears: plain fur)
    s.poly([(20, 13), (19, 1), (28, 9)], FUR, line=True)
    s.poly([(35, 9), (42, 0), (43, 14)], FUR, line=True)
    # flame tuft between the ears
    s.poly([(26, 10), (27, 4), (29, 6), (31, 0), (33, 5), (35, 3), (36, 10)], RED, line=True, depth=2)
    s.poly([(28, 9), (29, 6), (30, 7), (31, 4), (33, 9)], YEL, depth=1)
    return s


def dripling_back():
    s = Sprite()
    # paddle tail sweeping out to the lower left
    s.poly([(14, 46), (6, 44), (0, 40), (1, 48), (6, 53), (14, 54)], FIN, depth=2)
    # body
    s.poly([(8, 54), (8, 42), (14, 34), (24, 31), (36, 33), (44, 40), (46, 54)], AQUA, line=True)
    s.poly([(20, 40), (32, 40), (35, 44), (17, 44)], Mat(AQUA.shade, AQUA.deep, AQUA.deep, AQUA.outline), depth=1)
    # gills on both sides of the head
    for side in (-1, 1):
        for dy, dx in ((-6, 7), (0, 9), (6, 7)):
            x0 = 25 + side * 14
            s.poly([(x0, 22 + dy // 2), (x0 + side * dx, 18 + dy), (x0 + side * (dx + 2), 20 + dy), (x0 + side * 2, 25 + dy // 2)], GILL, depth=1)
    # back of the wide, flat head
    s.poly([(10, 26), (14, 18), (24, 14), (34, 15), (41, 20), (43, 28), (38, 35), (26, 37), (14, 35), (9, 31)], AQUA, line=True)
    return s


def sproutle_back():
    s = Sprite()
    # leaf tail out to the lower left
    s.poly([(14, 50), (8, 46), (2, 40), (0, 46), (4, 52), (12, 54)], SPROUT, depth=2)
    # body
    s.poly([(9, 54), (9, 42), (13, 33), (22, 30), (32, 31), (39, 37), (42, 46), (42, 54)], LEAF, line=True)
    # leaf scales down the middle of the back
    for y in (34, 40, 46, 52):
        s.poly([(22, y + 3), (25, y - 3), (28, y + 3)], SPROUT, line=True, depth=1)
    # round head and sprout
    s.poly([(13, 20), (17, 12), (25, 9), (33, 11), (38, 17), (38, 26), (33, 32), (24, 33), (16, 30), (12, 26)], LEAF, line=True)
    s.poly([(24, 10), (25, 3), (26, 3), (26, 10)], STEM, depth=1)
    s.poly([(25, 4), (18, 0), (14, 2), (17, 6), (23, 6)], SPROUT, line=True, depth=1)
    s.poly([(26, 4), (32, 0), (37, 1), (34, 5), (28, 6)], SPROUT, line=True, depth=1)
    return s


def zaprat_back():
    s = Sprite()
    # whip tail curling up the left side to the bolt
    s.poly([(14, 52), (6, 48), (3, 40), (3, 30), (5, 24), (7, 24), (5, 31), (5, 40), (8, 47), (15, 50)], ZAP, depth=1)
    s.poly([(4, 25), (1, 18), (5, 18), (1, 9), (6, 9), (9, 15), (6, 15), (8, 25)], BOLT, depth=1)
    # body: pear shape from behind
    s.poly([(11, 54), (10, 44), (14, 35), (22, 31), (32, 32), (39, 38), (42, 47), (42, 54)], ZAP, line=True)
    # head
    s.poly([(15, 26), (18, 19), (26, 16), (34, 18), (38, 24), (37, 31), (31, 35), (22, 35), (16, 32)], ZAP, line=True)
    # huge ears, backs facing us, gold rims
    s.poly([(18, 21), (14, 8), (15, 1), (20, 0), (24, 7), (25, 19)], ZAP, line=True)
    s.poly([(29, 18), (31, 6), (35, 0), (40, 2), (40, 10), (36, 21)], ZAP, line=True)
    return s


def dusklet_back():
    s = Sprite()
    # both wings spread wide, scalloped edges
    s.poly([(16, 30), (8, 24), (2, 22), (0, 28), (2, 36), (5, 34), (6, 40), (10, 38), (12, 44), (16, 42)], WING)
    s.poly([(36, 30), (42, 22), (48, 20), (49, 28), (47, 36), (44, 34), (43, 40), (39, 38), (38, 44), (35, 42)], WING)
    # body
    s.poly([(12, 54), (12, 42), (16, 33), (25, 30), (34, 33), (39, 42), (40, 54)], BAT, line=True)
    # head and tall ears
    s.poly([(14, 22), (18, 15), (26, 13), (34, 15), (38, 22), (36, 30), (26, 33), (16, 30)], BAT, line=True)
    s.poly([(16, 17), (13, 2), (23, 14)], BAT, line=True)
    s.poly([(30, 14), (38, 1), (37, 18)], BAT, line=True)
    return s


def glimmo_back():
    s = Sprite()
    # body sitting up, round
    s.poly([(10, 54), (10, 43), (14, 34), (23, 30), (32, 31), (39, 38), (42, 47), (42, 54)], HARE, line=True)
    # glowing orb tail on the rump
    s.oval(21, 44, 31, 54, ORB, depth=2)
    # head
    s.poly([(14, 25), (17, 18), (25, 15), (33, 17), (37, 23), (36, 30), (29, 34), (20, 34), (15, 31)], HARE, line=True)
    # long ears with gold tips
    s.poly([(18, 20), (15, 9), (17, 5), (21, 6), (24, 18)], HARE, line=True)
    s.poly([(16, 9), (17, 5), (21, 6), (22, 10)], GOLD, depth=1)
    s.poly([(28, 17), (31, 6), (35, 5), (37, 9), (34, 20)], HARE, line=True)
    s.poly([(31, 8), (35, 5), (37, 9), (35, 11)], GOLD, depth=1)
    # halo floating above
    D, G, L = '#8a6a18', '#f4c848', '#fff3a8'
    for x in range(16, 36):
        s.px(x, 0, D); s.px(x, 1, L if x in (19, 20) else G); s.px(x, 2, D)
    s.px(15, 1, D); s.px(36, 1, D)
    return s


def frostle_back():
    s = Sprite()
    # flippers out to the sides
    s.poly([(10, 44), (2, 46), (0, 52), (8, 54), (14, 50)], SEAL, depth=1)
    s.poly([(40, 44), (48, 46), (49, 52), (42, 54), (36, 50)], SEAL, depth=1)
    # broad body, lying down
    s.poly([(6, 54), (7, 42), (13, 33), (25, 29), (37, 33), (43, 42), (44, 54)], SEAL, line=True)
    # head raised, ice crest on the crown
    s.poly([(16, 24), (19, 17), (27, 14), (35, 17), (38, 24), (36, 31), (27, 34), (18, 31)], SEAL, line=True)
    s.poly([(20, 18), (21, 8), (24, 16)], ICE, line=True, depth=1)
    s.poly([(24, 15), (27, 4), (30, 15)], ICE, line=True, depth=1)
    s.poly([(30, 16), (34, 7), (34, 18)], ICE, line=True, depth=1)
    return s


PIXEL = {
    'cindrel': cindrel, 'dripling': dripling, 'sproutle': sproutle, 'zaprat': zaprat, 'dusklet': dusklet,
    'glimmo': glimmo, 'frostle': frostle, 'bramblor': bramblor, 'pipsqueet': pipsqueet, 'grubbit': grubbit,
    'mothmallow': mothmallow,
}

BACKS = {                                # player-side battle sprites (BMonP)
    'cindrel': cindrel_back, 'dripling': dripling_back, 'sproutle': sproutle_back, 'zaprat': zaprat_back,
    'dusklet': dusklet_back, 'glimmo': glimmo_back, 'frostle': frostle_back,
}

def pixel_art(name, sleep=False):
    """The art-pixel image (1 px per art pixel, RGBA) of a pixel-art creature."""
    return PIXEL[name](sleep=sleep).render()


def back_art(name):
    """The art-pixel image of a creature's back view (player side of a battle)."""
    return BACKS[name]().render()


if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for n, draw in PIXEL.items():
        draw().image().save(os.path.join(out, n + '.png'))
    PIXEL['sproutle'](sleep=True).image().save(os.path.join(out, 'sproutle_sleep.png'))
    for n, draw in BACKS.items():
        draw().image().save(os.path.join(out, n + '_back.png'))
    print('rendered', len(PIXEL), 'creatures,', len(BACKS), 'back views')
