"""Pixel-art sprite builder for Aethermon creatures (style: docs/STYLE_FROM_REFS.md).

A sprite is drawn on a small art-pixel grid (GW x GH), back to front, as filled parts with no
anti-aliasing. Each part has a material: base / shade / deep colours plus its own dark outline
colour. Rendering then:
  * shades every part with one hard cel step, light from the upper left: pixels within a
    third of the part's size of its lower-right edge get the shade colour (deep colour is
    placed by hand, only in creases);
  * draws a 1 px outline around the whole silhouette, in the outline colour of the material
    it touches (never one global black);
  * draws 1 px inner lines only where a part asks for them (line=True) against parts behind it;
  * scales up by an integer with nearest-neighbour, so art pixels stay square.
"""
from PIL import Image, ImageDraw

GW, GH = 50, 55          # art grid; one art pixel = SCALE costume px
SCALE = 8                # 400 x 440 costume, shown at 62% x 0.5 in battle ~ 2.5 stage px per art pixel
GROUND = 50              # first row below the feet (costume y = 400)


class Mat:
    def __init__(self, base, shade, deep, outline):
        self.base, self.shade, self.deep, self.outline = base, shade, deep, outline


class Sprite:
    def __init__(self, w=GW, h=GH):
        self.w, self.h = w, h                           # grid size (creatures use the default)
        self.part = [[-1] * w for _ in range(h)]        # part index per pixel
        self.parts = []                                 # (mat, line, shade_depth)
        self.over = {}                                  # (x, y) -> colour, painted after shading

    def _new(self, mat, line, depth, mask):
        if depth is None:            # shade band ~ a third of the part's smaller side
            x0, y0, x1, y1 = mask.getbbox()
            depth = max(1, round(min(x1 - x0, y1 - y0) * 0.3))
        self.parts.append((mat, line, depth))
        return len(self.parts) - 1

    def _blit(self, idx, mask):
        for y in range(self.h):
            for x in range(self.w):
                if mask.getpixel((x, y)):
                    self.part[y][x] = idx

    def poly(self, pts, mat, line=False, depth=None):
        """Filled polygon in art-pixel coordinates."""
        m = Image.new('1', (self.w, self.h))
        ImageDraw.Draw(m).polygon(pts, fill=1)
        self._blit(self._new(mat, line, depth, m), m)

    def oval(self, x0, y0, x1, y1, mat, line=False, depth=None):
        m = Image.new('1', (self.w, self.h))
        ImageDraw.Draw(m).ellipse((x0, y0, x1, y1), fill=1)
        self._blit(self._new(mat, line, depth, m), m)

    def px(self, x, y, colour):
        """Single hand-placed pixel (eyes, nose, marks), drawn on top of everything."""
        self.over[(x, y)] = colour

    def pattern(self, x0, y0, rows, key):
        """Hand-placed pixel block: rows of characters, key maps a character to a colour."""
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch in key:
                    self.px(x0 + dx, y0 + dy, key[ch])

    def render(self):
        P, GW, GH = self.part, self.w, self.h
        inside = lambda x, y: 0 <= x < GW and 0 <= y < GH and P[y][x] >= 0
        im = Image.new('RGBA', (GW, GH), (0, 0, 0, 0))
        for y in range(GH):
            for x in range(GW):
                i = P[y][x]
                if i < 0:
                    continue
                mat, line, depth = self.parts[i]
                same = lambda dx, dy: 0 <= x + dx < GW and 0 <= y + dy < GH and P[y + dy][x + dx] == i
                # hard cel shade: lit only if the part continues `depth` px toward the lower right
                lit = same(depth, depth) and same(0, depth) and same(depth, 0)
                c = mat.base if lit else mat.shade
                # inner line against a part drawn earlier (behind this one)
                if line and any(inside(x + dx, y + dy) and P[y + dy][x + dx] < i
                                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    c = mat.outline
                im.putpixel((x, y), hex_rgba(c))
        # outer silhouette outline: 1 px, coloured by the material it touches
        out = im.copy()
        for y in range(GH):
            for x in range(GW):
                if P[y][x] >= 0:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if inside(x + dx, y + dy):
                        out.putpixel((x, y), hex_rgba(self.parts[P[y + dy][x + dx]][0].outline))
                        break
        for (x, y), c in self.over.items():
            out.putpixel((x, y), hex_rgba(c))
        return out

    def image(self, scale=SCALE):
        return self.render().resize((self.w * scale, self.h * scale), Image.NEAREST)


def hex_rgba(h):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)
