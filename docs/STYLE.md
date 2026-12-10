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
- The menu scene uses **1 art px = 2 stage px**. The overworld uses **1 art px = 2 world units**,
  which the 140% camera shows as 2.8 stage px (the camera scale is the engine's, not the art's).
  Battle creatures keep their sizes from `STYLE_FROM_REFS.md` (2.5 stage px front, 4 back).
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

## Overworld: Route 1 + Mitis Town (refs: `refs/style_town_1.png`, `refs/style_town_2.png`)

### Format
- `tools/world_art.py` paints the whole 5280 x 2400 world on a **2640 x 1200 art grid** (G = 2
  world units per art px) as palette indices, then maps them to colours: every pixel is a palette
  colour by construction. Two layers: `world_floor.png` (ground, props, tree shadows) and
  `world_roof.png` (tree canopies, over the player).
- The costumes are stored at the art grid (bitmap resolution 1). The player doubles them
  nearest-neighbour and the engine stretches the layer to the level bounds (a whole factor of 2).
  A full-size costume would be a 10560 px texture, over many GPUs' 8192 limit.
- The collision mask (`world.png`) and the road line (y = -23) are never touched by the art: a
  change to the art must leave `world.png` byte-identical in alpha.

### Ground (terrain: no outlines, 2-3 ramp steps per material)
| Material | Base | Texture | Edge |
|---|---|---|---|
| Grass | grass | moss V-tufts, 1 in 6 with a lime tip | — |
| Tall grass (encounters) | moss | staggered blade rows: lime tip, grass stem | pine rim |
| Dirt road | ochre | 2 px pebble clusters (honey, tan), tan ruts | tan rim, then a moss strip |
| Asphalt | slate | iron specks, cream dashes on the centre line | stone kerb |
| Paving, plaza | silver | stone grout every tile | — |
| Water | sea | lagoon ripples, foam glints | abyss edge |
| Waterfall | foam | mint and white stripes | — |
| Cliff | earth | soot strata, wood patches | tan top rim, soot foot |
- The Route 1 / Mitis seam (x = 3680) uses the route band's exact rows on both sides, so at 3x
  there is no line or colour step.

### Props (outlined, 1 art px, darkest colour of their ramp)
- Houses are 3/4 view: roof 58% of the height (stone upper slope, iron lower slope with slate
  shingle rows, white fascia, red chimney), wall in one of sea, cobalt, honey, plum, red, orchid
  with white trim, red-awning windows and a wood door. Lab: cobalt block, glass wall, solar panels.
- Fences: a 2 px wood rail with a post every 6 px. Signs: wood board, 3 x 5 pixel font in cream.
- **Placement follows the original town picture**, not just its collision shapes:
  - a house's door faces its gate. Houses south of the road show their back wall, so the
    door is marked by a striped awning in the wall colour on the roof edge, plus a stone step.
  - house paths are straight 6 px flagstone strips from the door to the gate.
  - a mailbox stands beside the gate.
  - a collision dot with no canopy over it in the original is a lamp post, not a tree.
  - town trees keep the original's canopy size, so canopies don't cover the kerbs.
  - the dig-site sand bowl includes its shaded half (as brown as the cliff), so its props sit on sand.
  - grass shut inside the cliff is cliff.
  - signs fit the gap they stand in (two lines when needed).
- Small blue specks are flower beds (grass with sky/cobalt blooms), never water.
- Every prop and canopy casts a **hard shadow** offset (+2, +3) art px, made by moving the ground
  colour one step down its ramp. No soft or alpha shadows.

### Trees
- Only where the camera can see them (sight mask); each tree's shapes are seeded by its position,
  so no two trees are identical.
- Broadleaf: a core disc plus 5-8 leaf clumps; each clump has a lit crescent upper left and a
  shade crescent lower right. Sets: green (lime, grass, moss / pine line), gold (sun, amber,
  ochre / soot line), red (coral, red, maroon / soot line). Pines: star tiers grass, lime, with a
  moss core, pine line.
- **Contrast under the night tint**: the story's `NightTint` darkens the screen by 20%. A canopy's
  outer colour must differ from the ground under it by at least one ramp step plus its outline
  (a moss pine on grass read as a hole in the canopy).

## Roriawatch, HUD and dialogs (refs: `refs/menu_*`)

The refs (`menu_party.jpg`, `menu_bag.jpg`, `menu_trainer_card.jpg`, `menu_side_strip_1.jpg`,
`menu_side_strip_2.jpg`, `menu_index_grid.webp`) give the **layout and colour coding**; Part 1
gives the drawing rules (flat palette fills, hard edges, no gradients, gloss or text outlines).
Where the two disagree, Part 1 wins. Owner: `tools/watch_art.py`.

### Taken from the refs
- **One colour per screen** (party ref blue, bag ref gold, index ref red): the window body and the
  active tab take the screen's colour; Aethermon = sky, Items = amber, Settings = night with an
  orchid tab, the Roria ID = white card with a coral header (the trainer card's layout).
- **Thick dark frame**: every window, card and tile has an **ink border of 4 costume px** (2 stage
  px); windows round their corners 12 px, cards and tiles 8 px.
- **Party cards** (party ref): creature icon at the left edge, name large, an `HP` chip in ink then
  the bar, `Lv.` and HP numbers on the line under it.
- **Bag** (bag ref): team list on the left as dark rows (icon + name), items as a **3-column grid
  of tiles** (icon centred in the upper half, name under it, `xN` count top right), a dark
  description box under the grid, the action button in its bottom-right corner.
- **ID card** (trainer card ref): title on a header band at the left, the player's name on the
  same band at the right, label rows on the left with the value right-aligned, a row of 8 square
  medal slots along the bottom.
- **Side MENU strip** (both side-strip refs): a vertical strip on the **left edge**, mid-height,
  with a narrow tab reading `MENU` from top to bottom on its right side, and one **square icon
  button per screen** with its label under it.

### Measurable rules
| Element | Fill | Edge / border | Text |
|---|---|---|---|
| Window | screen colour | 4 px ink, 12 px corners | |
| Header strip | slate | | `RORIAWATCH` Russo One 30 px sun |
| Tab, inactive | iron | 4 px slate bottom edge | Russo One 26 px white |
| Tab, active | screen colour (sky, sun, orchid) | 4 px bottom edge one ramp step down | ink on sky and sun, white on orchid |
| Tab, locked | slate | 4 px ink bottom edge | foam, plus a lock icon |
| Close | red | 4 px maroon bottom edge | Russo One 26 px white |
| Party card | cobalt | 4 px ink border | white (script text) |
| Empty slot | cobalt | 4 px ink border | `Empty` Saira Bold 22 px silver |
| Item tile | mint | 4 px ink border, 4 px foam bottom edge | ink (script text) |
| Team row / selected row | iron / iron with a 4 px white border | 4 px ink border | white |
| Dense-text panels (summary, settings rows, description box) | ink body, slate rows | 4 px ink border | white; labels Saira Bold 24 px |
| Action button (Use) | grass | 4 px moss bottom edge | Russo One 26 px white |
| HP bar | lime > 50%, sun 20-50%, coral < 20% | track slate, 2 px ink frame | `HP` chip: ink, Saira Bold 18 px white |
| Energy bar | orchid | track slate, 2 px ink frame | |
| Slider | amber fill, slate track 12 px tall | knob: white 44 x 30 px, ink border, value Saira Bold 18 px ink | |
| Speed pills | iron, selected amber | 4 px bottom edge | Saira Bold 20 px, white / ink when selected |
| Dialog box | cream | 4 px ink border, 12 px corners | ink (script text); the more-arrow coral |

- **Icons** (items, HUD, settings rows) are pixel art: drawn on an art grid and scaled **4x**
  (1 art px = 2 stage px), lit from the upper left, 1 art px outline in the darkest colour of each
  material's ramp (Part 1). Item icons 24 x 24 art px, HUD icons 16 x 16, row icons 10 x 10.
- **Capture Disc** is a disc seen from above at 3/4 (cobalt top, sky lit edge, a sun rune in the
  centre, iron rim): never a ball split in two halves.
- **Disabled is drawn only where it is meant**: locked tabs and HUD buttons before the first battle
  (slate fill, foam label, lock icon) and `Empty` party slots. Nothing else is dimmed.
- **Runtime text** (names, numbers, descriptions, dialogue) uses the `Font` sprite's glyphs:
  Saira Bold, em 32 costume px at 100% (16 stage px), ink (`TxtBr` 100 turns it white). The
  scripts draw it at 58% or more, so it never falls under 9 stage px.
