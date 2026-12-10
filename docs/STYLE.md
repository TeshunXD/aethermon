# Aethermon style guide

The rules every piece of art follows. Values are measured from the references in `refs/`; when a
reference does not answer something, the answer comes from the art director, not from a default.
Part 1 holds the rules for the whole game; the parts after it hold the rules for each screen.
Creatures, trainers and the battle screen still follow `docs/STYLE_FROM_REFS.md` for their
drawing rules, and move onto this palette when they are redrawn.

Decisions taken with the art director:
- Everything is **pixel art**: flat colours, hard shade steps, one shared limited palette.
- The logo keeps the ref's colours and shape but **no gradient and no glow**: flat bands and a
  solid outline ring.
- **No custom cursor**: the system arrow, as in the ref.
- Fonts: **Russo One** (titles, buttons) and **Saira** (small text), both OFL, in `fonts/`.

Never, anywhere: soft gradients, blur, radial glows, vignettes, glossy highlights, drop shadows
with blur, two-dot eyes, blush, dithering.

# Part 1: the whole game

## Palette (`tools/palette.py`, sheet: `docs/palette_sheet.png`)
- **32 colours, no others.** Every painted pixel is one of them. Code takes colours from
  `palette.C['name']`, never from a hex literal.
- The colours sit in **8 ramps, light to dark**. Each ramp is a material family:

| Ramp | Light → dark | Main uses |
|---|---|---|
| neutral | white `#ffffff`, silver `#a7a8ae`, stone `#7c7e86`, iron `#4a4b52`, slate `#2b3338`, ink `#14141a` | text, concrete, asphalt, panels, outlines |
| teal | mint `#cefdf8`, foam `#6eb3b7`, lagoon `#2a9a9f`, sea `#1d7a7f`, abyss `#235050` | UI buttons, water, ice |
| gold | cream `#f1e3a3`, sun `#fac120`, amber `#f2a127`, honey `#dd9b2c`, ochre `#b07624` | logo, lamps, hazard, fire and electric |
| red | coral `#e85a46`, red `#b60e0e`, maroon `#6e0a10` | walls (refs' red houses), fire, alerts |
| brown | tan `#7a4a26`, wood `#5a3418`, earth `#38221d`, soot `#1c0e04` | wood, dirt, rock, cliffs |
| green | lime `#8ab84a`, grass `#516d3d`, moss `#3b5729`, pine `#243f16` | grass, trees, plants |
| blue | sky `#5198f9`, cobalt `#2f4cc8` | sky, crystal, blue walls (refs' lab and blue house) |
| purple | orchid `#b0628e`, plum `#784d69`, night `#351f34` | chapter sign, night ground |

- Where they come from: the teal, gold and purple ramps and the menu neutrals are measured from
  `refs/main_menu.png`; red, green, brown, blue and slate from `refs/style_town_1.png`,
  `refs/style_town_2.png` and `refs/style_lab.png` (walls `#b60e0e`, grass `#516d3d`/`#3b5729`,
  asphalt, lab blue, cliff dirt).
- **Allowed exceptions** (the only off-palette pixels): the anti-aliased edge pixels of text, the
  60% ink layer that darkens the screen behind a modal, and the ghost fade on moving effects.
  `tools/palette_sheet.py` audits every menu costume; a non-text costume must read 0.00%.

## Pixel grid
- Art is drawn on a small grid and scaled by a **whole number**, nearest-neighbour. Never resize
  pixel art by a fraction, at build time or at run time (no `set size` on pixel costumes, no
  rotation).
- Backgrounds (menu, later the overworld) use **1 art px = 2 stage px**. Battle creatures keep
  their sizes from `STYLE_FROM_REFS.md` (2.5 stage px front, 4 back).
- Moving pixel sprites snap to the grid (even stage px for backgrounds' effects).

## Outlines
- **1 art px**, 4-neighbour (no diagonal corners), around every **prop and character**: the
  darkest colour of the material's ramp (green → pine, brown → soot, gold → soot, blue and
  neutral → ink, red → maroon or soot). Never one colour for everything; never pure black.
- **Terrain has no outline** (sky, hills, cliffs, ground, water): its edges show by tone
  contrast.
- Interior lines (where two parts overlap) use the same outline colour, 1 px, and are left out
  where the two colours already contrast.

## Shading
- **3 hard steps per material**: light, base, shadow, each one step apart on the same ramp. A
  4th, darker step only in the deepest creases. No blends between steps, no dithering.
- **Light direction:** upper left for everything in daylight (creatures, overworld): shadow on
  the lower and right sides of each form. Night scenes take their light from their light sources
  (menu: the cave mouth and lamps).
- No specular highlights and no rim light. The only white highlight is the eye catchlight.
- Light pools on the ground are flat shapes one ramp step lighter, never a glow.

## Detail
- One focal point per screen gets the detail (texture, bolts, cracks); large areas stay flat.
- Silhouettes are short straight runs and steps, not smooth curves.

## Type
- **Russo One**: titles, buttons, panel headings. Sizes 28-44 costume px (14-22 stage px).
- **Saira Bold** (weight 700): everything smaller. **Never under 18 costume px (9 stage px)**:
  thinner strokes (the dot on i, the gap in e) vanish when TurboWarp draws a costume at half size.
- Text colours: white on dark panels and buttons, silver for secondary lines, foam for disabled,
  sun for a hint the player must notice. No text outlines except the logo.

## UI shapes
- Flat fills from the palette, hard edges, corners rounded 8-10 px. A 4 px darker bottom edge
  on buttons (one step down the ramp). No top highlight, no halo, no blurred shadow.
- Panels: ink body, slate header strip. Hover/selected: one ramp step lighter plus a 6 px white
  bar on the left.
- Behind a modal: a flat 60% ink layer, no blur.

# Part 2: screens

## Main menu (ref: `refs/main_menu.png`)

### Format
- Costumes stay 1280 x 960 px at bitmap resolution 2 (the 640 x 480 stage), centre (640, 480).
- The **scene** is painted on a **320 x 240 art grid** and scaled 4x nearest-neighbour: one art
  pixel = 4 costume px = 2 stage px. No anti-aliasing in the scene.
- The **UI** (logo, buttons, Updates panel, chapter plate, credits and confirm panels) is drawn at
  full 1280 x 960 on top. Shapes have hard edges; only text is anti-aliased.

### Layout (unchanged: the MainMenu scripts test these stage rectangles)
- Buttons flush with the left edge, right edge at stage x -165, rows (top, bottom):
  Continue 90/50, Adventures 44/14, New Game 8/-22, Credits -28/-58, RTD -64/-94.
- Updates panel from (180, 112) to (316, -30). Logo centred at the top, chapter plate centred at
  the bottom, cave mouth in the centre with the crystal at stage (0, -58).

### Scene colours (18 of the palette)
| Use | Light | Base | Shadow | Outline |
|---|---|---|---|---|
| Sky | | ink | | |
| Cloud streaks, far ridge | | slate, soot | | |
| Rock / cliff (terrain) | tan (faces the crystal) | earth | soot | none |
| Concrete arch | silver | stone | iron | ink |
| Tunnel inside | | ink | | |
| Crystal | mint | sky | cobalt | ink |
| Ground | plum (lamp pools) | night | earth (band), ink (foreground) | none |
| Wood (crates, tree) | tan | wood | earth | soot |
| Lamps, barriers, generator | cream | sun | ochre | soot |
| Hazard stripes, vents | | ink | | |

- Light comes from the **cave mouth and the two lamps**: surfaces facing the centre get the
  light tone.
- **Detail budget:** the cave mouth, crystal and lamps carry the detail (bolts, keystone, cut
  facets); the cliff gets only a few long cracks and short ledges (lit top line, dark line
  under); the sky and ridges are flat.
- Stars: at most 30, single art pixels, stone; none below the ridge.

### Logo
- `AETHERMON` in Russo One, 112 px costume, letters set individually with **-4 px tracking**
  and each letter nudged up or down by 0-6 px (the ref's letters bounce).
- Face: **3 flat horizontal bands**, sun (top 30%), amber (middle 40%), honey (bottom 30%).
- Extrusion: 6 px straight down in ochre.
- Outline: 6 px ink around face and extrusion, then a **solid 8 px abyss ring** outside it
  (replaces the ref's glow).
- Swoosh under the title: a thin arc, 4 px at the middle tapering to 0 at both ends, mint.
- Subtitle `LEGENDS OF RORIA`: Russo One 40 px, +10 px tracking, mint with a 4 px ink outline,
  inside the same ring.

### Buttons
- Sea fill, 4 px abyss bottom edge, right corners rounded 8 px, left edge runs off the screen.
- Hover: lagoon fill and a 6 px white bar on the left edge.
- Label: Russo One 30 px white, 24 px from the left. Subtitle (Continue): Saira Bold 19 px.
- Disabled: label in foam (the ref's greyed Adventures).

### Updates panel
- Ink body, slate header strip 56 px tall, corners 10 px, no border.
- Heading `Updates`: Russo One 34 px white, centred.
- List: version lines Saira Bold 19 px white; items Saira Bold 18 px silver, indented 8 px.
  Scroll thumb 6 x 60 px iron.

### Chapter plate (`SHATTERED RUNES`, like the ref's `VEILS OF SHADOW` plate)
- Notched polygon plate, night fill with ink stripes (4 px every 8 px), 4 px silver border.
- Text: Saira Extra Condensed Black, two lines, 2 flat bands orchid (top 55%) and plum.

### Credits and confirm panels
- Same panel as Updates, over the 60% ink layer.
- Credits roles Saira Bold 22 px foam, names Russo One 30 px white, notes Saira Bold 21 px
  silver, the back hint in sun.
- Confirm buttons use the menu button style.

### Ambient motion (MenuFX)
- The crystal halo: 3 stepped rings of sky at 25% / 15% / 8%, in 2 x 2 blocks; it breathes with
  the ghost effect only (15-65%). No size changes.
- Motes: one art pixel (2 x 2 stage px) in mint, or a small plus in sky; size 100%, positions
  snapped to even stage px; they drift up and fade.
