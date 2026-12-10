# Style from refs/

Sources: the five battle screenshots in `refs/` (`style_battle_1.jpg`, `style_battle_2.jpg`,
`style_battle_3.webp`, `style_battle_4.webp`, `style_battle_moves.jpg`). Every one of them is
a battle screen. None of them is a Cindrel or any other Aethermon, and none of them shows the
overworld, main menu or Roriawatch. Zoomed crops of the sprites I measured are in
`docs/refs_zoom.png`. The screenshots are JPEG/WebP and the sprites were scaled up, so their
edges are blurred by 1 to 2 screen px. The measurements below allow for that blur.

## Creatures

### Format
- **Pixel art.** Each sprite is a small bitmap scaled up with nearest-neighbour, so every
  art pixel shows as a visible square. You can see it in the staircase on every diagonal
  edge (Eevee's ears, the outline of Cyndaquil's back). The current SVG vector art is the
  opposite of this.
- **Front sprite (opponent):** one art pixel = about **2.5 stage px** on a 640-wide stage.
  The creature body is about **45–60 art px tall** (Blitzle is about 54, Eevee about 48)
  inside a square frame of about 80–96 art px.
- **Back sprite (player side):** blocks are bigger, about **3.5 stage px** per art pixel.
  The sprite is cut off by the bottom edge of the screen and shows the creature **from
  behind** (Eevee's back of head, ears and tail; Cyndaquil's back). It is not a mirror of
  the front sprite. See question 2.
- Front sprites face **left**, in a three-quarter view (Blitzle and Poochyena) or almost
  facing the viewer (Eevee).

### Outline
- **1 art pixel** thick all round the silhouette. After scaling, that's about 2.5 stage px
  on front sprites and about 3.5 stage px on back sprites.
- The outline is **not one colour**. It's a very dark version of the colour next to it:
  - Eevee orange fur: `#3e270e` (dark brown); Eevee ear: `#2c1c0c`
  - Cyndaquil teal back: about `#0c4148` (dark teal), and dark olive `#30393c` against its
    cream belly
  - Genesect lilac: `#241933` (dark purple)
  - It is never pure black, except at the darkest points such as the pupils.
- **Interior lines** (ear inside edge, ruff against the face, where legs overlap) use the
  same dark colour, also 1 px. Some are broken or left out where the two colours already
  contrast. Eevee's ruff has no full line against the body.

### Shading
- **Hard cel shading, no gradients.** Each material gets a **base colour and 1 shade**, and
  sometimes a **second darker shade** only in the deepest creases:
  - Eevee fur: base `#faa641`, shade `#dd9238`, deep `#866032`
  - Eevee cream ruff: base `#feeebf`, shade `#e6d0a2`, deep `#bba980`
  - Cyndaquil teal: base `#0d6d79`, shade `#1a5a62` → `#0c4148`; cream base `#f3d88b`,
    shade `#c2a66a`
  - Poochyena: yellow `#f8e98a` / `#c2af68`, brown `#876941` / `#62462a`
  - Genesect: lilac `#d9b4e2`, shade `#81627e`, deep `#393346`
- **Shade step size:** the shade is the base moved about 10–25% darker and slightly
  toward warm or desaturated. It isn't just a grey overlay.
- **Light comes from the upper left (front sprites).** Shade sits along the lower and right
  edges of each form (under Eevee's head, the right side of its ruff, under Blitzle's belly).
- **No specular highlights or shine** on bodies. There is no light rim colour on fur. The
  only white highlight is the 1–2 px catchlight in the eye.
- **Dithering:** none. Shade areas have clean pixel edges, and the fur texture comes from
  the jagged staircase edge of the shade shape.

### Palette character
- Flat, mid-to-high saturation base colours (orange `#faa641`, teal `#0d6d79`, ember red
  `#d73f0e`, yellow `#f8e98a`, grey `#726965` with white stripes `#e2e0db`).
- Pattern markings (Cyndaquil's red spots `#d73f0e`, Blitzle's white stripes) are flat
  shapes with no shading of their own and a hard edge, plus a darker outline where they sit
  on the edge of the silhouette.
- About **8–14 colours per sprite** in total.

### Eyes
- **Small.** On the front sprite an eye is about **4–6 art px** wide, about 1/5 of the
  head's width. That's far smaller than the current big oval eyes.
- Made up of a dark outline and lid line, an iris in the species colour (Eevee dark brown,
  Blitzle teal/green), a darker pupil area and **one 1–2 px white catchlight** at the top.
- No sclera ring, no second highlight, no lashes.
- Fierce species show a white sclera wedge (Poochyena).

### Face details
- **No blush, no cheek marks, no gloss.** Mouth and nose are 1–2 dark pixels (Eevee's nose
  is a 1 px dot). An open mouth shows 1 px teeth (Poochyena).

### Proportions and detail
- Proportions follow the animal they're based on. There's no shared chibi body.
  Blitzle is a long-legged foal, Poochyena a squat pup, Eevee big-eared with a head about
  45% of its body height.
- **Silhouettes are made of short straight runs and steps**, not smooth curves. Fur shows
  as jagged zig-zag tufts along the silhouette (Poochyena's mane, Eevee's ruff).
- Low detail: at about 50 art px tall there's room only for the main forms, a marking and
  the eyes.

## Battle screen (seen in all five refs)
- **Backdrop:** a full 3D scene behind both creatures (cave, lab, grass with trees and
  fences, checkered lab floor). Each creature stands on a **flat elliptical ground patch**
  (`#5a1f6a` purple carpet, brown dirt) slightly darker than the floor around it.
- **Name/HP boxes:** dark slate panel (about `#3a3a42` to `#4a4c55`, slightly translucent)
  with a slanted edge.
  - The opponent's box is top right; the player's box is left, a little above the middle.
  - Text: name in bold white sans; gender symbol and `Lv. N` in white with a blue ♂.
  - HP: a grey "HP" tag, then a rounded bar with a bright green fill (`#3ed86a`-ish) and a
    light inner edge.
  - The player's box adds a `cur/max` HP number and a thin blue EXP bar underneath.
- **Command buttons:** four large **elongated-hexagon** buttons in a diamond cluster at the
  bottom right:
  - Fight is red `#d9474f`, top centre, with the creature's mini icon in front of its label.
  - Bag is mustard `#d8b24c`, left.
  - Pokémon is mint `#4fd0a0`, right.
  - Run is sky blue `#57b7e0`, bottom.
  - The buttons have a scratchy, grungy texture. Labels are in a heavy dark serif-less font
    in a darker shade of the button colour, and each button has a black outline.
  - The move menu reuses the same hexagons, one per move coloured by type, each with the
    type name and `PP 10/10`.
- **Party row:** six capture-ball icons along the bottom left, over a thin grey bar.

## What this means for our art
- The creatures change from 400×440 smooth vectors to **small pixel sprites** (front
  sprites about 48–60 art px tall), drawn in code on a pixel grid and scaled by a whole
  number with nearest-neighbour. Our existing rules stay: facing left, lit from the upper
  left, a real-animal silhouette, and one strong feature that shows the type.
- Our existing rules that change:
  - one `OUTLINE`/`LINE` for everything becomes a per-colour dark outline
  - big shaded eyes become 4–6 px eyes
  - the pink cheek blush goes
- Aethermon creatures stay our own designs. I'll copy the **rendering style** above, not
  any creature in the screenshots.
- The battle screen will follow the same genre layout (HP boxes in the corners, four
  command buttons). Its art will be our own, not a copy of this game's button textures, the
  "Pokémon" label or the capture-ball icon.

## Our battle screen (tools/ui_art.py, layout in build.py)
Same genre layout as the refs, drawn our own way:
- **Enemy panel top right, player panel at the left** just above the player's creature
  (`PANEL_E`, `PANEL_P`). Like the refs: a dark slate panel (`#3a3f4e`, lighter top half, dark
  `#1c1f28` edge) with a slanted right end, a stripe in the creature's colour, the name in white
  Poppins Bold, small grey `HP` / lilac `EN` tags, and `Lv.N` in white at the top right.
- **Bars:** dark track with a 1-unit dark rim, rounded fill with a light top edge. HP is green
  `#4fd66a`, yellow below 25% and red below 12.5% (same bands as before); energy is `#a66ef0`.
- **Items list:** three hexagon buttons like the command menu (Small Meds green, Capture Disc
  blue, Cancel slate), on the rows the Director's hit boxes and item counts already use.
- **Trainers** (`tools/trainers.py`): the overworld designs redrawn as pixel art with the
  creature renderer (64 x 64 grid, about 2.4 stage px per art px), standing on the platforms
  (`TRAINER_E`, `TRAINER_P`); the player is seen from behind.
- **Player creature:** its back view, 4 stage px per art px, at (-165, -150) so the bottom edge
  cuts it off (`MON_P`). Attack effects that start or land on it move with it.
- **Command menu bottom right** (`MENU_X`, `MENU_Y`): four elongated hexagons in a honeycomb,
  Fight on top of Run, Items and Aethermon tucked into the gaps at the sides. Flat colours
  (Fight `#e04a4a`, Items `#e0902c`, Aethermon `#3a78c8`, Run `#2e9a7a`), a light top half and a
  12% darker bottom half, a dark `#181c2c` outline and a soft drop shadow. No grunge texture.
  Labels in white Poppins Bold with a dark outline. The highlighted button gets a white border
  and a lighter fill.
- **Move menu** in the same place: the four moves in a 2 x 2 grid in the creature's type
  colour, each with its energy cost in a dark disc, over a row of Wait / Rest (purple) and
  Cancel (slate). Arrow keys move around the grid; mouse hit boxes come from the same
  rectangles (`COMMANDS`, `MOVES`), trimmed inside the pointed ends so buttons never overlap.
- **Starter cards:** rounded card in the type's light colour with a darker rim and an inner
  white line, type drop icon, name (Poppins Bold), type badge, description (Montserrat 500),
  the four moves as chips, and a white Choose button.

## Questions (gaps the refs can't answer)
Answered: 1 yes (approved); 2 back views for the seven starters (the wild ones are never on
the player side); 3 whole-number 8x costumes, shown at 2.5 (enemy) and 4 (player) stage px;
4 only the battle screen and starter cards changed.

1. **Cindrel has no reference of its own.** Should I draw it from its current design (a
   fire fox kit: ember-tipped brush tail, flame tuft, cinder spots) in this pixel style,
   using Eevee and Poochyena as the closest style references?
2. **Player-side sprite:** the refs show a separate **back view**, cut off by the bottom
   of the screen. Your brief says "mirrored image". Should I keep the mirrored front sprite,
   or draw a back view for each creature (11 extra sprites)?
3. **Pixel size:** should I use **2.5–3 stage px per art pixel** for front sprites, as in
   the refs? That makes a creature about 50 art px tall, shown about 140 stage px tall in
   battle. Or would you prefer exactly 3× so every block is the same size on screen?
4. The refs only cover battles. Should the **overworld, main menu and Roriawatch** stay as
   they are for now? Per your brief, I'll only touch them if you add refs for them.
