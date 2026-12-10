"""Battle trainers as pixel art (same renderer and rules as the creatures, see pixel.py).

The designs are the overworld characters': Mom (bun, teal top, apron), the three Mitis
trainers T1 (spiky brown hair, green), T2 (blonde bun, pink, apron) and T3 (red cap, yellow),
and the player from behind (teal spiky hair, goggles, orange top, navy backpack).

Grid 64 x 64, scaled 2x to the 128 x 128 costumes (centre 64,64). In battle they are shown at
230-250%, about 2.4 stage px per art pixel, close to the creatures' 2.5.

usage: trainers.py <out_dir>   writes <name>.png at 8x for review
"""
import os
import sys

from PIL import Image, ImageDraw

from pixel import Mat, Sprite

N = 64
SKIN = Mat('#f6cba6', '#e3a582', '#c4836a', '#6a3a24')
TAN = Mat('#d39a6c', '#b57d52', '#966040', '#4a2814')
EYE, LIGHT, MOUTH = '#2a1a1e', '#ffffff', '#a8524a'


def shadow(img):
    """Flat ground shadow under the feet, behind the sprite."""
    out = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(out).ellipse((15, 55, 49, 61), fill=(20, 30, 24, 90))
    out.alpha_composite(img)
    return out


def body(s, shirt, shoes, skin=SKIN):
    """Feet, torso with puffed sleeves and hands; front and back views share it."""
    s.oval(20, 50, 31, 57, shoes)
    s.oval(33, 50, 44, 57, shoes)
    s.poly([(20, 37), (44, 37), (46, 52), (18, 52)], shirt)
    s.oval(12, 37, 23, 49, shirt, line=True)
    s.oval(41, 37, 52, 49, shirt, line=True)
    s.oval(13, 46, 20, 53, skin, line=True)
    s.oval(44, 46, 51, 53, skin, line=True)


def face(s, skin=SKIN):
    s.oval(18, 12, 46, 38, skin, depth=4)
    for x in (24, 37):
        s.pattern(x, 23, ['EE', 'LE', 'EE', 'EE'], {'E': EYE, 'L': LIGHT})
    s.pattern(31, 31, ['MM'], {'M': MOUTH})


def apron(s, cloth, pocket):
    s.poly([(24, 40), (40, 40), (41, 53), (23, 53)], cloth, line=True, depth=3)
    for x in range(29, 36):
        for y in (46, 47, 48):
            s.px(x, y, pocket)


def mom():
    s = Sprite(N, N)
    hair = Mat('#8a4c32', '#6c3824', '#52281a', '#2a120a')
    s.oval(14, 12, 50, 42, hair)                         # long hair behind the face
    body(s, Mat('#70b8b2', '#519893', '#3c7a76', '#1a3c3a'), Mat('#9a5a3c', '#7a442c', '#5e321e', '#2e160c'))
    apron(s, Mat('#fbf3e2', '#e6d8bc', '#c8b898', '#5a4a30'), '#e0d2b4')
    face(s)
    s.oval(25, 1, 39, 14, hair, line=True)               # bun
    s.poly([(18, 25), (18, 16), (24, 10), (40, 10), (46, 16), (46, 25), (40, 19), (32, 21), (24, 19)], hair, line=True)
    return s


def t1():
    s = Sprite(N, N)
    hair = Mat('#6a3e26', '#55301c', '#402214', '#24120a')
    body(s, Mat('#5cb35a', '#428f44', '#317034', '#173818'), Mat('#3c3f58', '#2c2e44', '#202234', '#101120'))
    face(s)
    s.poly([(17, 26), (17, 15), (21, 9), (24, 2), (28, 8), (32, 1), (36, 8), (40, 2), (43, 9), (47, 15), (47, 26),
            (43, 20), (38, 22), (32, 19), (26, 22), (21, 20)], hair, line=True)
    return s


def t2():
    s = Sprite(N, N)
    hair = Mat('#f0c85a', '#d6a83e', '#b8882c', '#5a3c0c')
    s.oval(14, 12, 50, 40, hair)
    body(s, Mat('#e47aa4', '#c65c88', '#a4466c', '#4c1a30'), Mat('#d0566e', '#ae4058', '#8a3044', '#40121c'))
    apron(s, Mat('#ffe0ec', '#f4c4d6', '#e0a4ba', '#6a3048'), '#f0e0c8')
    face(s)
    s.oval(25, 1, 39, 14, hair, line=True)
    s.poly([(18, 25), (18, 16), (24, 10), (40, 10), (46, 16), (46, 25), (38, 18), (30, 21), (24, 19)], hair, line=True)
    return s


def t3():
    s = Sprite(N, N)
    hair = Mat('#3a2620', '#2c1c18', '#201410', '#100806')
    cap = Mat('#e0463a', '#bc3028', '#98221c', '#4a0e0a')
    brim = Mat('#b83228', '#9a261e', '#7c1c16', '#4a0e0a')
    s.oval(16, 14, 48, 34, hair)
    body(s, Mat('#f0c63e', '#d4a42a', '#b0841e', '#5a3c08'), Mat('#7a4a2c', '#5e3820', '#482a16', '#24140a'), TAN)
    face(s, TAN)
    s.oval(17, 1, 47, 21, cap, line=True)
    s.poly([(15, 17), (49, 17), (48, 21), (16, 21)], brim, line=True, depth=2)
    return s


def player_back():
    s = Sprite(N, N)
    hair = Mat('#2aa0b8', '#1e7e94', '#166272', '#0a3038')
    body(s, Mat('#f4a23a', '#d88424', '#b4681a', '#5a2e08'), Mat('#e2443a', '#bc2e28', '#962220', '#480c0a'))
    s.poly([(21, 36), (43, 36), (44, 52), (20, 52)], Mat('#24345e', '#1a2648', '#121c36', '#080c1c'), line=True, depth=4)
    s.poly([(25, 42), (39, 42), (39, 49), (25, 49)], Mat('#30447a', '#24345e', '#1a2648', '#080c1c'), line=True, depth=2)
    s.oval(16, 9, 48, 39, hair)                          # back of the head: all hair
    s.poly([(20, 14), (23, 2), (28, 10), (32, 0), (36, 10), (41, 2), (44, 14)], hair, line=True)
    strap = Mat('#2c2c36', '#22222a', '#18181e', '#0c0c10')
    s.poly([(14, 15), (50, 15), (50, 18), (14, 18)], strap, depth=1)
    lens = Mat('#f2f6f8', '#c8d4dc', '#a0b0bc', '#2c3440')
    s.oval(19, 11, 29, 21, lens, line=True)
    s.oval(35, 11, 45, 21, lens, line=True)
    for x0 in (22, 38):
        s.pattern(x0, 14, ['GGGG', 'GGGG', 'GGGG'], {'G': '#8ad8ec'})
    return s


TRAINERS = {'mom': mom, 'T1': t1, 'T2': t2, 'T3': t3, 'player': player_back}


def costume(name):
    """The 128 x 128 battle costume (2x nearest neighbour), with its ground shadow."""
    return shadow(TRAINERS[name]().render()).resize((N * 2, N * 2), Image.NEAREST)


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    for n, draw in TRAINERS.items():
        shadow(draw().render()).resize((N * 8, N * 8), Image.NEAREST).save(os.path.join(sys.argv[1], n + '.png'))
    print('rendered', list(TRAINERS))
