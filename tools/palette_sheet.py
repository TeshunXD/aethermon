"""Contact sheet of the master palette, the type rules and the main menu, plus a palette audit.

usage: python3 tools/palette_sheet.py art_menu docs/palette_sheet.png
The audit counts the pixels of each menu costume that are not palette colours; only the
anti-aliased edges of text may be (docs/STYLE.md, "Palette").
"""
import glob
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from palette import C, RAMPS, USES

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts') + os.sep


def russo(size):
    return ImageFont.truetype(FONTS + 'RussoOne-Regular.ttf', size)


def saira(size, weight=700):
    f = ImageFont.truetype(FONTS + 'Saira[wdth,wght].ttf', size)
    f.set_variation_by_axes([weight, 100])
    return f


def audit(folder):
    pal = np.array([c[:3] for c in C.values()])
    rows = []
    for f in sorted(glob.glob(os.path.join(folder, '*.png'))):
        a = np.array(Image.open(f).convert('RGBA')).reshape(-1, 4)
        a = a[a[:, 3] > 0][:, :3]
        off = ~(a[:, None, :] == pal[None]).all(2).any(1)
        rows.append((os.path.basename(f)[:-4], 100 * off.mean()))
    return rows


def main(folder, out):
    W = 1600
    sheet = Image.new('RGB', (W, 1640), C['slate'][:3])
    d = ImageDraw.Draw(sheet)
    d.text((40, 28), 'Aethermon master palette: 32 colours', font=russo(40), fill=C['white'][:3])
    d.text((40, 82), 'Ramps run light to dark. Shade = one step down. Outline = darkest step of the ramp, or ink.',
           font=saira(20), fill=C['silver'][:3])
    y = 130
    for ramp, colours in RAMPS.items():
        d.text((40, y + 30), ramp, font=russo(24), fill=C['white'][:3])
        for i, (name, hex_) in enumerate(colours):
            x = 200 + i * 230
            col = C[name][:3]
            d.rectangle([x, y, x + 220, y + 60], fill=col, outline=C['ink'][:3], width=2)
            lum = sum(col) / 3
            ink = C['ink'][:3] if lum > 110 else C['white'][:3]
            d.text((x + 10, y + 6), name, font=saira(20), fill=ink)
            d.text((x + 10, y + 32), hex_, font=saira(18, 600), fill=ink)
            d.text((x, y + 64), USES[name], font=saira(16, 600), fill=C['silver'][:3])
        y += 100
    # type specimen
    y += 10
    d.text((40, y), 'Type', font=russo(24), fill=C['white'][:3])
    d.text((200, y - 6), 'Russo One: titles, buttons (30 px)', font=russo(30), fill=C['white'][:3])
    d.text((200, y + 40), 'Saira Bold: small text, never under 18 px costume (9 stage px)', font=saira(20), fill=C['silver'][:3])
    # the menu at 100% and a 3x crop
    y += 90
    menu = Image.open(os.path.join(folder, 'base_1.png')).convert('RGB')
    small = menu.resize((640, 480), Image.BILINEAR)
    sheet.paste(small, (40, y))
    crop = small.crop((90, 200, 300, 360)).resize((630, 480), Image.NEAREST)
    sheet.paste(crop, (700, y))
    d.text((40, y + 488), 'Main menu, 100%', font=saira(18), fill=C['silver'][:3])
    d.text((700, y + 488), 'Props, 3x: light / base / shadow per material, 1 px outline', font=saira(18), fill=C['silver'][:3])
    x = 1350
    d.text((x, y), 'Off-palette pixels', font=russo(20), fill=C['white'][:3])
    d.text((x, y + 28), '(text edges only)', font=saira(16, 600), fill=C['silver'][:3])
    rows = audit(folder)
    for i, (name, pct) in enumerate(rows):
        note = '  dimmed' if name.startswith(('confirm', 'credits')) else ''
        d.text((x, y + 56 + i * 24), f'{name}  {pct:.2f}%{note}', font=saira(17, 600), fill=C['silver'][:3])
    d.text((x, y + 56 + len(rows) * 24 + 8), 'dimmed: behind a modal,\n60% ink overlay (allowed)', font=saira(16, 600), fill=C['silver'][:3])
    sheet.save(out)
    print('wrote', out)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
