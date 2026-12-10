# Aethermon style guide

The rules every piece of art follows. Values are measured from the references in `refs/`; when a
reference does not answer something, the answer comes from the art director, not from a default.
Creatures, trainers and the battle screen are covered by `docs/STYLE_FROM_REFS.md` until phase 2
merges everything here.

Decisions taken with the art director (phase 1):
- The menu background is **pixel art** (like the creatures), not the ref's 3D look.
- The logo keeps the ref's colours and shape but **no gradient and no glow**: flat bands and a
  solid outline ring.
- **No custom cursor**: the system arrow, as in the ref.
- Fonts: **Russo One** (titles, buttons) and **Saira** (small text), both OFL, in `fonts/`.

Never, anywhere: soft gradients, blur, radial glows, vignettes, glossy highlights, drop shadows
with blur, two-dot eyes, blush.

## Main menu (ref: `refs/main_menu.png`)

### Format
- Costumes stay 1280 x 960 px at bitmap resolution 2 (the 640 x 480 stage), centre (640, 480).
- The **scene** is painted on a **320 x 240 art grid** and scaled 4x nearest-neighbour: one art
  pixel = 4 costume px = 2 stage px. No anti-aliasing in the scene.
- The **UI** (logo, buttons, Updates panel, chapter plate, credits and confirm panels) is drawn at
  full 1280 x 960 on top, like the ref's flat UI over its 3D scene. Shapes have hard edges; only
  text is anti-aliased.

### Layout (unchanged: the MainMenu scripts test these stage rectangles)
- Buttons flush with the left edge, right edge at stage x -165, rows (top, bottom):
  Continue 90/50, Adventures 44/14, New Game 8/-22, Credits -28/-58, RTD -64/-94.
- Updates panel from (180, 112) to (316, -30). Logo centred at the top, chapter plate centred at
  the bottom, cave mouth in the centre with the crystal at stage (0, -58).

### Scene palette (18 colours; from the ref's night cave)
| Use | Light | Base | Shadow | Outline |
|---|---|---|---|---|
| Sky | | `#05060c` | `#000000` (top band) | |
| Night cloud band | | `#1e1e20` | | |
| Far ridge | | `#151318` | | |
| Rock / cliff | `#5c4948` (rim) | `#38221d` | `#2a1a11` | `#100804` |
| Concrete arch | `#a7a8ae` | `#7c7e86` | `#4a4b52` | `#1e1e24` |
| Tunnel inside | | `#10101a` | | |
| Crystal | `#9ab4ff` | `#5878e8` | `#2f4cc8` | `#141c4a` |
| Ground | | `#2a1c24` | `#181313` | |
| Purple haze band | | `#351f34` | | |
| Wood (crates, tree) | `#7a4a26` | `#5a3418` | `#3c220e` | `#1c0e04` |
| Lamp light / hazard yellow | `#f1e3a3` | `#d3c383` | `#937b23` | `#2a2410` |
| Hazard black | | `#1a1410` | | |

- Light comes from the **cave mouth and the two lamps**, not from a sky: surfaces facing the
  centre get the light tone, the rest are base or shadow.
- **3 hard tone steps** per material (light, base, shadow); no dithering, no blending.
- **Outlines:** props (arch, crates, lamps, barriers, generator, tree) get a **1 art px outline**
  in their material's outline colour. Terrain (sky, ridges, cliff, ground) has **no outline**:
  edges show by tone contrast, as in the ref.
- Lamp light is a flat ellipse one tone lighter on the ground, not a glow. The crystal's light is
  a stepped pixel halo (3 rings, 25% / 15% / 8% opacity of `#5878e8`).
- **Detail budget:** the cave mouth, crystal and lamps carry the detail (texture, bolts, cracks);
  the cliff gets only a few long crack lines and short ledges (lit top line, dark line under); the sky and ridges are flat. The eye goes to the
  centre.
- Stars: at most 30, single art pixels, `#5c5f78`; none below the ridge.

### Text size floor
- Nothing smaller than **18 costume px (9 stage px)**, and small text is Saira **Bold**: thinner
  strokes (the dots on i, the gaps in e) vanish when TurboWarp draws the costume at half size.

### Logo
- `AETHERMON` in Russo One, 112 px costume, letters set individually with **-4 px tracking**
  and each letter nudged up or down by 0-6 px so the line is not perfectly straight (the ref's
  letters bounce).
- Face: **3 flat horizontal bands**, top to bottom `#fac120` (top 30%), `#f2a127` (middle 40%),
  `#dd9b2c` (bottom 30%). No gradient, no highlight.
- Extrusion: 6 px straight down in `#b07624`.
- Outline: 6 px `#1a272b` around face and extrusion, then a **solid 8 px teal ring** `#285a59`
  outside it (replaces the ref's glow).
- Swoosh under the title: a thin arc, 4 px at the middle tapering to 0 at both ends, `#cefdf8`.
- Subtitle `LEGENDS OF RORIA`: Russo One 40 px, +10 px tracking, face `#cefdf8`, 4 px outline
  `#1e5955`, inside the same teal ring.

### Buttons (ref: flat teal slabs)
- Fill `#1d7a7f`, **flat**; a 4 px bottom edge in `#1d4848`; right corners rounded 8 px, left
  edge runs off the screen. No top highlight, no halo.
- Hover: fill one step lighter `#2a9a9f` and a 6 px white bar on the left edge. Nothing else.
- Label: Russo One 30 px, `#ffffff`, 24 px from the left. Subtitle (Continue): Saira Bold
  19 px `#ffffff`.
- Disabled: label `#6eb3b7` (the ref's greyed Adventures).

### Updates panel
- Body `#202020` at 94% opacity, header strip `#333333` 56 px tall, corners 10 px, no border.
- Heading `Updates`: Russo One 34 px `#ffffff`, centred.
- List: version lines Saira Bold 19 px `#ffffff`; items Saira Bold 18 px `#a2a2a2`,
  indented 8 px. Scroll thumb 6 x 60 px `#5a5a5a`, corners 3 px.

### Chapter plate (`SHATTERED RUNES`, like the ref's `VEILS OF SHADOW` plate)
- Notched polygon plate, fill `#312032` with horizontal stripes `#1d1321` (4 px every 8 px), 4 px
  border `#9f8696`.
- Text: Saira Extra Condensed Black, two lines, face in 2 flat bands `#b0628e` (top 55%) and
  `#784d69`; no outline, no glow.

### Credits and confirm panels
- Same panel as Updates (`#202020` body, `#333333` header). The menu behind is darkened by a
  flat `#000000` layer at 60%: no blur.
- Credits roles in Saira Bold 22 px `#6eb3b7`, names in Russo One 30 px `#ffffff`, notes Saira
  Bold 21 px `#a2a2a2`, the back hint `#d3c383`.
- Confirm buttons use the menu button style.

### Ambient motion (MenuFX)
- The crystal halo breathes (ghost effect only, 15-65%). No size changes: scaling would break the
  art grid. Motes sit at 100% size and snap to even stage px.
- Motes are single art pixels (4 x 4 costume px) in `#9ab4ff` or `#cfb8ff`, drifting up and
  fading; no soft dots.
