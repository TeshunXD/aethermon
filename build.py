"""Build AETHERMON on the Aether Engine.

Input:  base.sb3 (the last Breach Engine build — the source of every asset and all story code)
Output: AETHERMON.sb3

Steps
  1. remove the Breach Engine (Map, PlayerHitbox, EXAMPLE GAME OBJECT, point player, Darkness, stage debug console)
  2. add World / WorldRoof (level art layers) and Engine (setup + the per-frame loop)
  3. point the Director, Player and Font at the engine instead of Breach
  4. embed the Aether Engine extension with the level geometry
  5. prune variables, lists, broadcasts and monitors nothing uses any more
"""
import base64
import io
import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'tools'))
from sb import Op, Project, Script, V, check_integrity  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BREACH_SPRITES = {'Map', 'PlayerHitbox', 'EXAMPLE GAME OBJECT', 'point player', 'Darkness'}
WORLD_SCALE = 140                       # % — world units to stage pixels
LEGACY_SCALE = WORLD_SCALE / 100        # Breach passed spawns as -world * 1.4

# NPCs the player cannot walk through: (shown var, x var, y var, half width, half height, levels)
OBSTACLES = [
    ('MomVis', 'MomX', 'MomY', 10, 6, 'house,lab'),
    ('EVis', 'EX', 'EY', 10, 6, '*'),
    ('AVis', 'AX', 'AY', 10, 6, '*'),
    ('T1Vis', 'T1X', 'T1Y', 10, 6, 'mitis'),
    ('T2Vis', 'T2X', 'T2Y', 10, 6, 'mitis'),
    ('T3Vis', 'T3X', 'T3Y', 10, 6, 'mitis'),
    ('GVis', 'GX', 'GY', 35, 6, 'mitis'),
]


def sprite(name, costumes, layer, blocks=None):
    return {'isStage': False, 'name': name, 'variables': {}, 'lists': {}, 'broadcasts': {}, 'blocks': blocks or {},
            'comments': {}, 'currentCostume': 0, 'costumes': costumes, 'sounds': [], 'volume': 100,
            'layerOrder': layer, 'visible': False, 'x': 0, 'y': 0, 'size': 100, 'direction': 90,
            'draggable': False, 'rotationStyle': "don't rotate"}


def remove_breach(p):
    old_map = p.target('Map')
    p.data['targets'] = [t for t in p.data['targets'] if t['name'] not in BREACH_SPRITES]
    p.stage['blocks'] = {}          # Breach's debug console, FPS counter and volume loop
    p.stage['comments'] = {k: c for k, c in p.stage['comments'].items() if '_twconfig_' in (c.get('text') or '')}
    return old_map


def add_world_sprites(p, old_map):
    blank = next(c for c in old_map['costumes'] if c['name'] == 'blank')
    floors = [blank] + [c for c in old_map['costumes'] if c['name'].endswith('_floor')]
    roofs = [blank] + [c for c in old_map['costumes'] if c['name'].endswith('_roof')]
    order = [t['name'] for t in sorted(p.data['targets'][1:], key=lambda t: t['layerOrder'])]
    order.insert(0, 'World')                                   # level floor at the very back
    order.insert(order.index('TownRoofHD'), 'WorldRoof')       # roofs/canopies where the old town roofs were
    order.append('Engine')
    # the old hand-painted town pictures: tools/world_art.py repaints the town into the world layers
    p.data['targets'] = [t for t in p.data['targets'] if t['name'] not in ('TownHD', 'TownRoofHD')]
    order = [n for n in order if n not in ('TownHD', 'TownRoofHD')]
    p.data['targets'] += [sprite('World', floors, 0), sprite('WorldRoof', roofs, 0), sprite('Engine', [blank], 0)]
    for t in p.data['targets'][1:]:
        t['layerOrder'] = order.index(t['name']) + 1


def build_engine_scripts(p):
    s = Script(p, p.target('Engine'))
    setup = [s.stmt('aether_clearBindings'),
             s.stmt('aether_setWorldScale', SCALE=WORLD_SCALE),
             s.stmt('aether_bindLayer', SUFFIX='_floor', SPRITE='World'),
             s.stmt('aether_bindLayer', SUFFIX='_roof', SPRITE='WorldRoof')]
    setup += [s.stmt('aether_addObstacle', VIS=vis, X=x, Y=y, HW=hw, HH=hh, LEVELS=lv) for vis, x, y, hw, hh, lv in OBSTACLES]
    setup += [s.hide(), s.forever([s.stmt('aether_tick'), s.broadcast('movetick')])]
    s.hat_flag(setup)


def world_coord(script, value_input):
    """Legacy spawn argument (-world * 1.4, Breach screen offset) -> world coordinate input value."""
    kind, payload = value_input[0], value_input[1]
    if isinstance(payload, list) and payload[0] in (4, 5, 6, 7, 8, 10):
        return round(-float(payload[1]) / LEGACY_SCALE, 2)
    # subtract('0', multiply(<arg>, '1.4'))  ->  <arg>
    sub = script.B[payload]
    assert sub['opcode'] == 'operator_subtract', sub['opcode']
    mul = script.B[sub['inputs']['NUM2'][1]]
    assert mul['opcode'] == 'operator_multiply', mul['opcode']
    return mul['inputs']['NUM1'][1]


def patch_director(p):
    s = Script(p, p.target('Director'))
    B = s.B

    # LoadLevel(lv, x, y): world coordinates in, engine does the rest.
    define = s.proc_body('LoadLevel')
    proto = B[B[define]['inputs']['custom_block'][1]]
    arg_names = json.loads(proto['mutation']['argumentnames'])
    old_body = B[define]['next']
    s.delete_tree(old_body, follow_next=True)
    arg = lambda n: Op('argument_reporter_string_number', fields={'VALUE': n})
    body = s.seq([s.set_var('level', arg(arg_names[0])),
                  s.stmt('aether_loadLevel', LEVEL=arg(arg_names[0]), X=arg(arg_names[1]), Y=arg(arg_names[2])),
                  s.wait(0.2)])
    B[define]['next'] = body
    B[body]['parent'] = define

    # Every caller passed Breach's inverted screen offsets; convert them to world coordinates.
    calls = [bid for bid, b in B.items() if isinstance(b, dict) and b['opcode'] == 'procedures_call'
             and b['mutation']['proccode'].startswith('LoadLevel')]
    keys = json.loads(B[calls[0]]['mutation']['argumentids'])
    for bid in calls:
        for key in keys[1:]:
            new_value = world_coord(s, B[bid]['inputs'][key])
            if isinstance(new_value, (int, float)):
                s.set_input(bid, key, new_value)
            else:                                  # an argument reporter block id: keep it, drop the wrapper
                old_wrapper = B[bid]['inputs'][key][1]
                B[B[old_wrapper]['inputs']['NUM2'][1]]['inputs']['NUM1'] = [1, [10, '']]
                B[bid]['inputs'][key] = [3, new_value, [10, '']]
                B[new_value]['parent'] = bid
                s.delete_tree(old_wrapper)

    # 'map goto' teleports: [set MapGX, set MapGY, broadcast map goto] -> one engine teleport.
    for bid in [b for b, v in B.items() if isinstance(v, dict) and v['opcode'].startswith('event_broadcast')]:
        menu = B[bid]['inputs']['BROADCAST_INPUT'][1]
        name = B[menu]['fields']['BROADCAST_OPTION'][0] if isinstance(menu, str) else menu[1]
        if name == 'map goto':
            set_y = B[bid]['parent']
            set_x = B[set_y]['parent']
            target = {}
            for setter, axis in ((set_x, 'x'), (set_y, 'y')):
                value = B[setter]['inputs']['VALUE']
                payload = value[1]
                if isinstance(payload, list) and payload[0] == 12:            # $global x / $global y
                    target[axis] = V('PlX' if axis == 'x' else 'PlY')
                else:                                                          # multiply(L, size / 100)
                    literal = B[payload]['inputs']['NUM1'][1][1]
                    target[axis] = -float(literal)
            tp = s.stmt('aether_teleport', X=target['x'], Y=target['y'])
            s.unlink(set_x)
            s.unlink(set_y)
            s.replace(bid, tp)
        elif name == 'cam sync':
            s.replace(bid, s.stmt('aether_snapCamera'))

    # The load_complete handshake is gone (loading is synchronous now).
    for bid, b in list(B.items()):
        if isinstance(b, dict) and b['opcode'] == 'event_whenbroadcastreceived' and b['fields']['BROADCAST_OPTION'][0] == 'load_complete':
            s.delete_tree(bid, follow_next=True)
    for bid, b in list(B.items()):
        if isinstance(b, dict) and b['opcode'] == 'data_setvariableto' and b['fields']['VARIABLE'][0] == 'LevelReady':
            s.unlink(bid)


def patch_player(p):
    s = Script(p, p.target('Player'))
    B = s.B
    hat = next(b for b, v in B.items() if isinstance(v, dict) and v['opcode'] == 'event_whenbroadcastreceived'
               and v['fields']['BROADCAST_OPTION'][0] == 'movetick')
    guard = B[B[hat]['next']]                                          # if PMode = 1
    first = guard['inputs']['SUBSTACK'][1]
    assert B[first]['fields']['VARIABLE'][0] == 'PlX'
    s.unlink(B[first]['next'])                                         # set PlY from the map offset
    s.unlink(first)                                                    # set PlX from the map offset
    def sets(block_id, name):
        b = B.get(block_id)
        return isinstance(b, dict) and b['opcode'] == 'data_setvariableto' and b['fields']['VARIABLE'][0] == name
    walk = next(b for b, v in B.items() if isinstance(v, dict) and v['opcode'] == 'control_if_else'
                and s.top_of(b) == hat and sets(v['inputs']['SUBSTACK'][1], 'PlWalk'))
    s.set_input(walk, 'CONDITION', Op('aether_isMoving'), boolean=True)
    then_first = B[walk]['inputs']['SUBSTACK'][1]                      # set PlWalk 1
    direction_tree = B[then_first]['next']
    assert B[direction_tree]['opcode'] == 'control_if_else'
    s.replace(direction_tree, s.set_var('PlDir', Op('aether_facing')))


def patch_font(p):
    s = Script(p, p.target('Font'))
    for bid, b in list(s.B.items()):
        if isinstance(b, dict) and b['opcode'] == 'data_setvariableto' and b['fields']['VARIABLE'][0] in ('doplayermove?', 'DlgPrevMove'):
            s.unlink(bid)


def png_asset(p, path, resolution, centre):
    """Register a PNG as a costume asset and return its costume entry."""
    import hashlib
    data = open(path, 'rb').read()
    md5 = hashlib.md5(data).hexdigest()
    p.new_assets[md5 + '.png'] = data
    name = os.path.splitext(os.path.basename(path))[0]
    return {'name': name, 'bitmapResolution': resolution, 'dataFormat': 'png', 'assetId': md5, 'md5ext': md5 + '.png',
            'rotationCenterX': centre[0], 'rotationCenterY': centre[1]}


def image_asset(p, image, name, fmt, resolution, centre):
    """Register a PIL image as a costume asset (png keeps alpha; jpg for large opaque art)."""
    import hashlib
    buf = io.BytesIO()
    image.save(buf, 'JPEG', quality=90, subsampling=0) if fmt == 'jpg' else image.save(buf, 'PNG', optimize=True)
    data = buf.getvalue()
    md5 = hashlib.md5(data).hexdigest()
    p.new_assets[f'{md5}.{fmt}'] = data
    return {'name': name, 'bitmapResolution': resolution, 'dataFormat': fmt, 'assetId': md5, 'md5ext': f'{md5}.{fmt}',
            'rotationCenterX': centre[0], 'rotationCenterY': centre[1]}


def install_world_art(p):
    """Use the pixel-art Route 1 + Mitis world (tools/world_art.py) for the mitis level's floor and roof."""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    art = os.path.join(HERE, 'art_world')
    for sprite_name, costume_name, path in (('World', 'mitis_floor', 'world_floor.png'), ('WorldRoof', 'mitis_roof', 'world_roof.png')):
        costumes = p.target(sprite_name)['costumes']
        i = next(k for k, c in enumerate(costumes) if c['name'] == costume_name)
        c = costumes[i]
        # stored at the art grid (2 world units per pixel, 2640 x 1200); the player doubles resolution-1 bitmaps
        # (nearest neighbour) and the engine stretches the layer to the level's bounds. A full-size costume would
        # become a 10560 px texture, over many GPUs' limit.
        costumes[i] = image_asset(p, Image.open(os.path.join(art, path)), costume_name, 'png', 1,
                                  (c['rotationCenterX'] / 2, c['rotationCenterY'] / 2))


def install_watch_art(p):
    """Roriawatch, HUD, dialog and runtime-text art (tools/watch_art.py): same costume names; HudBar is now the
    left MENU strip (new size and centre), and the Font glyphs are Saira Bold with matching FontW advances."""
    import watch_art
    for target, name, image, centre in watch_art.all_costumes(watch_art.player_image(p.zip.filename)):
        cs = p.target(target)['costumes']
        i = next(k for k, c in enumerate(cs) if c['name'] == name)
        cs[i] = image_asset(p, image, name, 'png', watch_art.RES, centre)
    font = p.target('Font')
    glyphs = watch_art.glyphs()
    widths = []
    for ch, (image, advance) in glyphs.items():
        cs = font['costumes']
        i = next(k for k, c in enumerate(cs) if c['name'] == ch)
        cs[i] = image_asset(p, image, ch, 'png', watch_art.RES, (3, watch_art.GLYPH_H // 2))
        widths.append(advance)
    (lid, lst), = [(k, v) for k, v in font['lists'].items() if v[0] == 'FontW']
    assert len(lst[1]) == len(widths) == 87
    lst[1] = widths


def patch_hud(p):
    """Move the HUD hit tests from the old top-right buttons to the left MENU strip (watch_art.hud_hit)."""
    import watch_art

    def lit(b, key):
        v = b['inputs'].get(key)
        if not v:
            return None
        x = v[1] if isinstance(v[1], list) else (v[2] if len(v) > 2 else None)
        return x[1] if isinstance(x, list) and len(x) > 1 else None

    def child_op(B, b, key):
        v = b['inputs'].get(key)
        return B[v[1]]['opcode'] if v and isinstance(v[1], str) and v[1] in B else None

    def parent_slot(B, bid):
        par = B[bid]['parent']
        key = next(k for k, v in B[par]['inputs'].items() if len(v) > 1 and v[1] == bid)
        return par, key

    def inside(i):
        x0, x1, y0, y1 = watch_art.hud_hit(i)
        return Op('operator_and', OPERAND1=Op('operator_and', OPERAND1=Op('operator_gt', OPERAND1=Op('sensing_mousex'), OPERAND2=x0),
                                                   OPERAND2=Op('operator_lt', OPERAND1=Op('sensing_mousex'), OPERAND2=x1)),
                  OPERAND2=Op('operator_and', OPERAND1=Op('operator_gt', OPERAND1=Op('sensing_mousey'), OPERAND2=y0),
                              OPERAND2=Op('operator_lt', OPERAND1=Op('sensing_mousey'), OPERAND2=y1)))

    on_strip = lambda: Op('operator_lt', OPERAND1=Op('sensing_mousex'), OPERAND2=watch_art.HUD_STRIP_RIGHT + 14)  # noqa: E731
    old_x = {'185': 1, '232': 2, '279': 3, '166': 1, '213': 2, '260': 3}
    for name in ('HudBar', 'Director'):
        s = Script(p, p.target(name))
        B = s.B
        for bid in list(B):
            b = B.get(bid)
            if not isinstance(b, dict):
                continue
            # 'mouse y > 196' (is the pointer on the old button row?)
            if b['opcode'] == 'operator_gt' and lit(b, 'OPERAND2') == '196' and child_op(B, b, 'OPERAND1') == 'sensing_mousey':
                par, key = parent_slot(B, bid)
                s.set_input(par, key, on_strip(), boolean=True)
        for bid in list(B):
            b = B.get(bid)
            if not isinstance(b, dict):
                continue
            # HudBar: abs(mouse x - 185) < 19  ->  inside button 1 (the lt block that holds the abs)
            if name == 'HudBar' and b['opcode'] == 'operator_subtract' and lit(b, 'NUM2') in ('185', '232', '279'):
                lt = B[B[bid]['parent']]['parent']
                assert B[lt]['opcode'] == 'operator_lt'
                par, key = parent_slot(B, lt)
                s.set_input(par, key, inside(old_x[lit(b, 'NUM2')]), boolean=True)
            # Director: mouse x > 166 and mouse x < 204  ->  inside button 1
            if name == 'Director' and b['opcode'] == 'operator_gt' and lit(b, 'OPERAND2') in ('166', '213', '260') \
                    and child_op(B, b, 'OPERAND1') == 'sensing_mousex':
                both = B[bid]['parent']
                assert B[both]['opcode'] == 'operator_and'
                par, key = parent_slot(B, both)
                s.set_input(par, key, inside(old_x[lit(b, 'OPERAND2')]), boolean=True)
    s = Script(p, p.target('HudBar'))
    g = next(b for b, v in s.B.items() if isinstance(v, dict) and v['opcode'] == 'motion_gotoxy')
    s.set_input(g, 'X', watch_art.HUD_X)
    s.set_input(g, 'Y', watch_art.HUD_Y)


MONS = ['cindrel', 'dripling', 'sproutle', 'zaprat', 'dusklet', 'glimmo', 'frostle',      # icon numbers 1-7 (starters)
        'bramblor', 'pipsqueet', 'grubbit', 'mothmallow']                              # 8-11 (wild)


def install_creature_art(p):
    """Swap every creature costume for the pixel art from tools/creatures.py (8x nearest neighbour, so art
    pixels stay square). The player's battle sprite (BMonP) uses the back views. Costume names, sizes and
    rotation centres stay the same."""
    from PIL import Image
    import creatures
    art = {n: creatures.pixel_art(n) for n in MONS}
    art['sproutle_sleep'] = creatures.pixel_art('sproutle', sleep=True)

    def icon(n, w, h, pad):
        im = art[n].crop(art[n].getbbox())
        k = max(1, min((w - 2 * pad) // im.width, (h - pad) // im.height))
        im = im.resize((im.width * k, im.height * k), Image.NEAREST)
        out = Image.new('RGBA', (w, h))
        out.alpha_composite(im, ((w - im.width) // 2, h - im.height))
        return out

    def replace(target, name, image):
        cs = p.target(target)['costumes']
        i = next(k for k, c in enumerate(cs) if c['name'] == name)
        c = cs[i]
        cs[i] = image_asset(p, image, name, 'png', c['bitmapResolution'], (c['rotationCenterX'], c['rotationCenterY']))

    for target in ('Starters', 'BMonE'):
        for c in list(p.target(target)['costumes']):
            replace(target, c['name'], art[c['name']].resize((400, 440), Image.NEAREST))
    for c in list(p.target('BMonP')['costumes']):
        replace('BMonP', c['name'], creatures.back_art(c['name']).resize((400, 440), Image.NEAREST))
    for k, n in enumerate(MONS, 1):
        replace('Font', f'mon{k}', icon(n, 120, 120, 4))
        replace('Font', f'big{k}', icon(n, 320, 340, 10))


def install_ui_art(p):
    """Battle menus, info panels, bars and level text, starter cards (tools/ui_art.py) and the battle
    trainers (tools/trainers.py)."""
    import trainers
    import ui_art
    art = [(n, t, im, c) for n, (t, im, c) in ui_art.all_costumes().items()]
    art += [(n, 'BTrP' if n == 'player' else 'BTrM', trainers.costume(n), (64, 64)) for n in trainers.TRAINERS]
    for name, targets, image, centre in art:
        for target in (targets if isinstance(targets, tuple) else (targets,)):
            cs = p.target(target)['costumes']
            i = next(k for k, c in enumerate(cs) if c['name'] == name)
            cs[i] = image_asset(p, image, name, 'png', ui_art.RES, centre)


# Battle layout, laid out like the refs (docs/STYLE_FROM_REFS.md): enemy info top right, player info at the
# left above the back view, which the bottom edge cuts off, and the menu bottom right.
MENU_X = 110                       # BMenuUI x; it slides in to y = -185 (unchanged)
MENU_Y = -185
MON_P = (-165, -150)               # player creature (was -160, -28 when it stood front-on)
PANEL_E = (192, 460, 200)          # enemy panel: resting x, hidden x, y
PANEL_P = (-192, -460, 10)
TRAINER_E = (160, 103)             # trainers stand on the creatures' platforms (were 262, 74 and -250, -52)
TRAINER_P = (-160, -65)


def patch_battle_layout(p):
    import ui_art

    def gotoxy(target):
        B = p.target(target)['blocks']
        return Script(p, p.target(target)), next(b for b, v in B.items() if isinstance(v, dict) and v['opcode'] == 'motion_gotoxy')

    s, g = gotoxy('BMenuUI')
    s.set_input(g, 'X', MENU_X)

    # panels: rest / hidden positions, the 'is it on screen' tests, and the bars and badges riding on them
    for target, var, flag, (rest, hidden, y) in (('PanelE', 'BPEx', 'BPanE', PANEL_E), ('PanelP', 'BPPx', 'BPanP', PANEL_P)):
        s = Script(p, p.target(target))
        B = s.B
        for bid, b in list(B.items()):
            if not isinstance(b, dict):
                continue
            if b['opcode'] == 'data_setvariableto' and b['fields']['VARIABLE'][0] == var and B[bid]['inputs']['VALUE'][0] == 1:
                s.set_input(bid, 'VALUE', hidden)
            elif b['opcode'] == 'operator_multiply':
                lit = b['inputs']['NUM2'][1]
                if isinstance(lit, list) and lit[1] in ('-195', '192'):
                    s.set_input(bid, 'NUM2', rest)
                elif isinstance(lit, list) and lit[1] in ('-440', '460'):
                    s.set_input(bid, 'NUM2', hidden)
            elif b['opcode'] == 'motion_gotoxy':
                s.set_input(bid, 'Y', y)
    for target, var, hidden, dy in (('PanelE', 'BPEx', PANEL_E[1], 0), ('LvBadgeE', 'BPEx', PANEL_E[1], 0),
                                    ('PanelP', 'BPPx', PANEL_P[1], 0), ('LvBadgeP', 'BPPx', PANEL_P[1], 0)):
        s = Script(p, p.target(target))
        for bid, b in list(s.B.items()):                      # shown while the panel is on screen
            if isinstance(b, dict) and b['opcode'] in ('operator_gt', 'operator_lt') and b['inputs']['OPERAND1'][1][1] == var:
                cond = s.expr(Op('operator_lt' if hidden > 0 else 'operator_gt', OPERAND1=V(var), OPERAND2=hidden - 10 if hidden > 0 else hidden + 10))
                parent = b['parent']
                key = next(k for k, v in s.B[parent]['inputs'].items() if v[1] == bid)
                s.delete_tree(bid)
                s.B[parent]['inputs'][key] = [2, cond]
                s.B[cond]['parent'] = parent
    for target, y in (('BarEH', PANEL_E[2] + 2), ('BarEE', PANEL_E[2] - 13), ('LvBadgeE', PANEL_E[2] + 19),
                      ('BarPH', PANEL_P[2] + 2), ('BarPE', PANEL_P[2] - 13), ('LvBadgeP', PANEL_P[2] + 19)):
        s, g = gotoxy(target)
        s.set_input(g, 'Y', y)

    # trainers: resting x inside the slide formula, and y in their gotoxy
    for target, (old_x, old_y), (x, y) in (('BTrM', ('262', '74'), TRAINER_E), ('BTrP', ('-250', '-52'), TRAINER_P)):
        s = Script(p, p.target(target))
        for bid, b in list(s.B.items()):
            if not (isinstance(b, dict) and b['opcode'] in ('operator_multiply', 'operator_add')):
                continue
            for key, v in b['inputs'].items():
                if isinstance(v[1], list) and v[1][1] == old_x and b['opcode'] == 'operator_multiply':
                    s.set_input(bid, key, x)
                elif isinstance(v[1], list) and v[1][1] == old_y and b['opcode'] == 'operator_add':
                    s.set_input(bid, key, y)

    # player creature, and the attack effects that start or land on it
    s, g = gotoxy('BMonP')
    x_add, y_add = (s.B[s.B[g]['inputs'][k][1]]['inputs']['NUM1'][1] for k in ('X', 'Y'))
    s.set_input(x_add, 'NUM1', MON_P[0])
    s.set_input(y_add, 'NUM1', MON_P[1])
    s = Script(p, p.target('Director'))
    last_x = {}
    for bid, b in list(s.B.items()):
        if isinstance(b, dict) and b['opcode'] == 'data_setvariableto' and b['fields']['VARIABLE'][0] in ('FXSX', 'FXSY', 'FXTX', 'FXTY'):
            v, lit = b['fields']['VARIABLE'][0], b['inputs']['VALUE'][1]
            if not isinstance(lit, list):
                continue
            n = float(lit[1])
            if v.endswith('X'):
                last_x[v[2]] = n
                if n < 0:
                    s.set_input(bid, 'VALUE', round(n + MON_P[0] + 160))
            elif last_x.get(v[2], 0) < 0:
                s.set_input(bid, 'VALUE', round(n + MON_P[1] + 28))

    # menu: mouse hit boxes follow ui_art's buttons; arrows move around the 2 x 2 move grid
    def hit_boxes(proc, rects):
        body = s.proc_body(proc)
        for bid, b in s.B.items():
            if not (isinstance(b, dict) and b['opcode'] == 'control_if' and s.top_of(bid) == body):
                continue
            sub = b['inputs'].get('SUBSTACK', [0, None])[1]
            if not (sub and s.B[sub]['opcode'] == 'data_setvariableto' and s.B[sub]['fields']['VARIABLE'][0] == 'BSel'
                    and s.B[bid]['inputs']['CONDITION'][1] and s.B[s.B[bid]['inputs']['CONDITION'][1]]['opcode'] == 'operator_and'
                    and s.B[sub]['next'] and s.B[s.B[sub]['next']]['fields']['VARIABLE'][0] == 'BGo'):
                continue
            cx, cy, w, h = rects[int(s.B[sub]['inputs']['VALUE'][1][1]) - 1]
            half = w / 2 - h * 0.21                     # inside the pointed ends, so neighbours never overlap
            bounds = iter([MENU_X + cx - half, MENU_X + cx + half, MENU_Y + cy - h / 2, MENU_Y + cy + h / 2])
            stack = [s.B[bid]['inputs']['CONDITION'][1]]
            order = []
            while stack:
                x = stack.pop(0)
                if s.B[x]['opcode'] == 'operator_and':
                    stack = [s.B[x]['inputs']['OPERAND1'][1], s.B[x]['inputs']['OPERAND2'][1]] + stack
                else:
                    order.append(x)
            for x in order:                             # gt x, lt x, gt y, lt y
                s.set_input(x, 'OPERAND2', round(next(bounds)))

    hit_boxes('MenuMain', [r for _label, _colour, r in ui_art.COMMANDS])
    hit_boxes('MenuMoves', ui_art.MOVES)
    body = s.proc_body('MenuMoves')
    keys = {'left arrow': '1133556', 'right arrow': '2244677', 'up arrow': '1212334', 'down arrow': '3457567'}
    for bid, b in list(s.B.items()):
        if not (isinstance(b, dict) and b['opcode'] == 'sensing_keyoptions' and b['fields']['KEY_OPTION'][0] in keys
                and s.top_of(bid) == body):
            continue
        branch = s.B[s.B[s.B[bid]['parent']]['parent']]['parent']     # keyoptions < keypressed < or < if
        first = s.B[branch]['inputs']['SUBSTACK'][1]
        lookup = Op('operator_letter_of', LETTER=V('BSel'), STRING=keys[b['fields']['KEY_OPTION'][0]])
        s.replace(first, s.stmt('data_setvariableto', fields={'VARIABLE': ['BSel', p.var_id('BSel')]}, VALUE=lookup))


def rebuild_menu(p):
    """Swap in the new menu art. Costume names are unchanged, so the menu's state logic is untouched."""
    menu = p.target('MainMenu')
    art = os.path.join(HERE, 'art_menu')
    for i, c in enumerate(menu['costumes']):
        menu['costumes'][i] = png_asset(p, os.path.join(art, c['name'] + '.png'), 2, (640, 480))


def add_menu_fx(p):
    """Ambient motion for the menu: the stepped crystal halo breathes and pixel motes drift upward.

    Sizes stay 100% and positions snap to even stage px, so the 2x2 blocks stay on the art grid."""
    art = os.path.join(HERE, 'art_menu')
    fx = sprite('MenuFX', [png_asset(p, os.path.join(art, n + '.png'), 1, (c, c)) for n, c in
                           (('fx_glow', 64), ('fx_mote', 3), ('fx_mote2', 3))], 0)
    p.data['targets'].append(fx)
    fx['layerOrder'] = max(t['layerOrder'] for t in p.data['targets'][1:]) + 1
    s = Script(p, fx)
    menu_screen = lambda: Op('sensing_of', fields={'PROPERTY': 'MenuScreen'}, OBJECT=s.menu('sensing_of_object_menu', 'OBJECT', 'MainMenu'))
    sine = lambda speed: Op('operator_mathop', fields={'OPERATOR': 'sin'}, NUM=Op('operator_multiply', NUM1=Op('sensing_timer'), NUM2=speed))
    costume = lambda name: s.stmt('looks_switchcostumeto', COSTUME=s.menu('looks_costume', 'COSTUME', name) if isinstance(name, str) else name)
    ghost = lambda value: s.stmt('looks_seteffectto', fields={'EFFECT': 'GHOST'}, VALUE=value)
    on_menu = lambda: Op('operator_equals', OPERAND1=menu_screen(), OPERAND2=0)
    snap = lambda v: Op('operator_multiply', NUM1=2, NUM2=Op('operator_round', NUM=Op('operator_divide', NUM1=v, NUM2=2)))

    # the parent sprite is the crystal glow inside the cave mouth
    s.hat_flag([s.hide(), costume('fx_glow'), s.stmt('motion_gotoxy', X=0, Y=-58), s.stmt('looks_setsizeto', SIZE=100),
                ghost(100), s.wait(0.1), s.stmt('looks_gotofrontback', fields={'FRONT_BACK': 'front'}), s.stmt('looks_show'),
                s.forever([s.if_(on_menu(),
                                 [ghost(Op('operator_add', NUM1=40, NUM2=Op('operator_multiply', NUM1=25, NUM2=sine(140))))],
                                 [ghost(100)])])])
    s.hat_flag([s.wait(0.6), s.forever([s.stmt('control_create_clone_of', CLONE_OPTION=s.menu('control_create_clone_of_menu', 'CLONE_OPTION', '_myself_')),
                                       s.wait(0.42)])], y=400)
    life = 170
    s.hat_clone([costume(Op('operator_random', FROM=2, TO=3)),
                 s.stmt('looks_setsizeto', SIZE=100),
                 s.set_var('mx', Op('operator_random', FROM=-140, TO=318), local=True),
                 s.set_var('my', Op('operator_random', FROM=-250, TO=-150), local=True),
                 s.stmt('motion_gotoxy', X=snap(V('mx', local=True)), Y=snap(V('my', local=True))),
                 s.set_var('drift', Op('operator_random', FROM=-40, TO=40), local=True),
                 s.set_var('age', 0, local=True),
                 s.repeat(life, [s.change_var('age', 1, local=True),
                                 s.change_var('my', 0.9, local=True),
                                 s.change_var('mx', Op('operator_divide', NUM1=V('drift', local=True), NUM2=120), local=True),
                                 s.stmt('motion_gotoxy', X=snap(V('mx', local=True)), Y=snap(V('my', local=True))),
                                 s.if_(on_menu(),
                                       [ghost(Op('operator_add', NUM1=35, NUM2=Op('operator_multiply', NUM1=65 / (life / 2),
                                             NUM2=Op('operator_mathop', fields={'OPERATOR': 'abs'}, NUM=Op('operator_subtract', NUM1=V('age', local=True), NUM2=life / 2)))))],
                                       [ghost(100)])]),
                 s.stmt('control_delete_this_clone')], y=800)
    for message in ('new game', 'continue game'):
        s.hat_receive(message, [s.hide(), s.stmt('control_stop', fields={'STOP_OPTION': 'other scripts in sprite'}),
                                s.stmt('control_delete_this_clone')], x=600, y=0 if message == 'new game' else 200)
    # stop's mutation is required by the editor for the "other scripts" form
    for b in s.B.values():
        if isinstance(b, dict) and b['opcode'] == 'control_stop':
            b['mutation'] = {'tagName': 'mutation', 'children': [], 'hasnext': 'true'}


def fix_effect_inputs(p):
    """Old builds wrote 'change effect by' with a VALUE input; Scratch reads CHANGE, so every fade changed by 0."""
    fixed = 0
    for t in p.data['targets']:
        for b in t['blocks'].values():
            if isinstance(b, dict) and b['opcode'] == 'looks_changeeffectby' and 'CHANGE' not in b['inputs'] and 'VALUE' in b['inputs']:
                b['inputs']['CHANGE'] = b['inputs'].pop('VALUE')
                fixed += 1
    return fixed


def embed_extension(p):
    src = open(os.path.join(HERE, 'engine', 'aether_engine.js')).read()
    levels = open(os.path.join(HERE, 'levels.json')).read()
    marker = '/*@LEVELS@*/ {}'
    assert marker in src
    src = src.replace(marker, levels)
    p.data['extensions'] = ['aether']
    p.data['extensionURLs'] = {'aether': 'data:application/javascript;base64,' + base64.b64encode(src.encode()).decode()}
    for c in p.stage['comments'].values():
        if '_twconfig_' in (c.get('text') or ''):
            head, cfg = c['text'].rsplit('\n', 1)
            conf = json.loads(cfg.split(' // _twconfig_')[0])
            conf['hq'] = True
            c['text'] = head + '\n' + json.dumps(conf, separators=(',', ':')) + ' // _twconfig_'
    return len(src)


def prune(p):
    used_vars, used_lists, used_bc = set(), set(), set()
    for t in p.data['targets']:
        for b in t['blocks'].values():
            if isinstance(b, list):                    # top-level variable reporter
                (used_vars if b[0] == 12 else used_lists).add(b[2] if len(b) > 2 else b[1])
                continue
            f = b['fields']
            if 'VARIABLE' in f:
                used_vars.add(f['VARIABLE'][1])
            if 'LIST' in f:
                used_lists.add(f['LIST'][1])
            if 'BROADCAST_OPTION' in f:
                used_bc.add(f['BROADCAST_OPTION'][1])
            for v in b['inputs'].values():
                for x in v[1:]:
                    if isinstance(x, list) and x and x[0] == 12:
                        used_vars.add(x[2])
                    elif isinstance(x, list) and x and x[0] == 13:
                        used_lists.add(x[2])
                    elif isinstance(x, list) and x and x[0] == 11:
                        used_bc.add(x[2])
    report = {}
    for t in p.data['targets']:
        for key, used in (('variables', used_vars), ('lists', used_lists)):
            before = len(t[key])
            t[key] = {k: v for k, v in t[key].items() if k in used}
            report[key] = report.get(key, 0) + before - len(t[key])
    before = len(p.stage['broadcasts'])
    p.stage['broadcasts'] = {k: v for k, v in p.stage['broadcasts'].items() if k in used_bc}
    report['broadcasts'] = before - len(p.stage['broadcasts'])
    names = {t['name'] for t in p.data['targets']}
    keep = []
    for m in p.data['monitors']:
        if m.get('opcode') == 'data_variable' and m['id'] not in used_vars:
            continue
        if m.get('opcode') == 'data_listcontents' and m['id'] not in used_lists:
            continue
        if m.get('spriteName') and m['spriteName'] not in names:
            continue
        keep.append(m)
    report['monitors'] = len(p.data['monitors']) - len(keep)
    p.data['monitors'] = keep
    return report


def write(p, out):
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('project.json', json.dumps(p.data, separators=(',', ':')))
        names = set()
        for t in p.data['targets']:
            for asset in t['costumes'] + t['sounds']:
                names.add(asset['md5ext'])
        for name in sorted(names):
            data = p.new_assets[name] if name in p.new_assets else p.zip.read(name)
            z.writestr(name, data, zipfile.ZIP_STORED)


def main(src, out):
    p = Project(src)
    p.new_assets = {}
    old_map = remove_breach(p)
    add_world_sprites(p, old_map)
    build_engine_scripts(p)
    patch_director(p)
    patch_player(p)
    patch_font(p)
    fades = fix_effect_inputs(p)
    install_world_art(p)
    install_creature_art(p)
    install_ui_art(p)
    install_watch_art(p)
    patch_hud(p)
    patch_battle_layout(p)
    rebuild_menu(p)
    add_menu_fx(p)
    size = embed_extension(p)
    report = prune(p)
    problems = check_integrity(p)
    if problems:
        for pr in problems[:20]:
            print('PROBLEM', pr)
        raise SystemExit(f'{len(problems)} integrity problems')
    write(p, out)
    print(f'fixed {fades} fade blocks | extension {size // 1024} KB | pruned {report} | targets {len(p.data["targets"])} | wrote {out} ({os.path.getsize(out) // 1024 // 1024} MB)')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'base.sb3'),
         sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'out', 'AETHERMON.sb3'))
