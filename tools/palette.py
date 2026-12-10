"""The master palette: the only 32 colours any Aethermon art may use (rules: docs/STYLE.md).

Colours sit in ramps from light to dark. Shading moves one step down a ramp and an outline is the
darkest step of its ramp (or ink).
"""

RAMPS = {
    'neutral': [('white', '#ffffff'), ('silver', '#a7a8ae'), ('stone', '#7c7e86'), ('iron', '#4a4b52'),
                ('slate', '#2b3338'), ('ink', '#14141a')],
    'teal': [('mint', '#cefdf8'), ('foam', '#6eb3b7'), ('lagoon', '#2a9a9f'), ('sea', '#1d7a7f'), ('abyss', '#235050')],
    'gold': [('cream', '#f1e3a3'), ('sun', '#fac120'), ('amber', '#f2a127'), ('honey', '#dd9b2c'), ('ochre', '#b07624')],
    'red': [('coral', '#e85a46'), ('red', '#b60e0e'), ('maroon', '#6e0a10')],
    'brown': [('tan', '#7a4a26'), ('wood', '#5a3418'), ('earth', '#38221d'), ('soot', '#1c0e04')],
    'green': [('lime', '#8ab84a'), ('grass', '#516d3d'), ('moss', '#3b5729'), ('pine', '#243f16')],
    'blue': [('sky', '#5198f9'), ('cobalt', '#2f4cc8')],
    'purple': [('orchid', '#b0628e'), ('plum', '#784d69'), ('night', '#351f34')],
}

# what each colour is for (shown on the contact sheet)
USES = {
    'white': 'UI text, highlights', 'silver': 'concrete lit, body text', 'stone': 'concrete, stars',
    'iron': 'concrete shade, poles', 'slate': 'asphalt, panel header, clouds', 'ink': 'outlines, night, panels',
    'mint': 'title text, crystal lit, ice', 'foam': 'disabled text, water lit', 'lagoon': 'button hover, water',
    'sea': 'buttons, water', 'abyss': 'button edge, logo ring',
    'cream': 'lamp light, paper', 'sun': 'logo top, hazard, electric', 'amber': 'logo, fire',
    'honey': 'logo low band', 'ochre': 'logo extrusion, gold shade',
    'coral': 'fire lit, alert', 'red': 'walls, fire', 'maroon': 'red shade',
    'tan': 'wood lit, rock lit', 'wood': 'wood, dirt', 'earth': 'rock, cliff', 'soot': 'brown outline, ridge',
    'lime': 'leaf lit, HP', 'grass': 'grass', 'moss': 'grass shade', 'pine': 'trees, green outline',
    'sky': 'sky, crystal, water type', 'cobalt': 'crystal shade, blue walls',
    'orchid': 'sign text lit', 'plum': 'sign text, lamp pools', 'night': 'cave ground, sign plate',
}


def rgba(hex_, a=255):
    h = hex_.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


C = {name: rgba(hex_) for ramp in RAMPS.values() for name, hex_ in ramp}
assert len(C) == 32
