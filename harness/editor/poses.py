"""Steps for drive.js that pose preview scenes in the TurboWarp editor (no scripts run: every sprite is
placed by hand where the game's scripts put it, using build.py's layout numbers).

usage: poses.py steps.json battle <starter 1-7> <enemy>     battle, command menu and move menu
       poses.py steps.json items <starter 1-7> <enemy>      battle with the Items list open
       poses.py steps.json intro <trainer>                  trainer intro (mom, T1, T2, T3)
       poses.py steps.json yard <starter 1-7>               starter card + creature on the rock
       poses.py steps.json icons <starter 1-7>              Roriawatch party icons (big and small)
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import build  # noqa: E402

POSE = ("(()=>{const R=vm.runtime; R.targets.filter(t=>!t.isStage).forEach(t=>t.setVisible(false));"
        "const P=(n,c,x,y,s,l)=>{const t=R.getSpriteTargetByName(n); t.setCostume(t.getCostumeIndexByName(c)); "
        "t.setXY(x,y); t.setSize(s); t.setVisible(true); if(l) t.goToFront(); return t;};")


def scene(*sprites):
    return POSE + ''.join(f"P({','.join(json.dumps(a) for a in s)});" for s in sprites) + ' return 1})()'


def battle(k, enemy, menu, extra=()):
    mon = build.MONS[k - 1]
    (ex, _, ey), (px, _, py) = build.PANEL_E, build.PANEL_P
    return scene(('BattleBG', 'arena', 0, 0, 100), ('BMonE', enemy, 160, 106, 62), ('BMonP', mon, *build.MON_P, 100),
                 ('PanelE', enemy, ex, ey, 100), ('BarEH', 'hp7', ex + 10, ey + 2, 100), ('BarEE', 'en5', ex + 10, ey - 13, 100),
                 ('LvBadgeE', 'lv3', ex + 88, ey + 19, 100),
                 ('PanelP', f'p{k}', px, py, 100), ('BarPH', 'hp6', px + 10, py + 2, 100), ('BarPE', 'en4', px + 10, py - 13, 100),
                 ('LvBadgeP', 'lv5', px + 88, py + 19, 100), ('BMenuUI', menu, build.MENU_X, build.MENU_Y, 100, 1), *extra)


def steps(kind, k, enemy='bramblor'):
    if kind == 'intro':                       # k is the trainer costume here
        return [['wait', 1], ['eval', 'intro', scene(('BattleBG', 'arena', 0, 0, 100), ('BTrM', k, *build.TRAINER_E, 230),
                                                     ('BTrP', 'player', *build.TRAINER_P, 250))], ['wait', 1], ['stageshot', 'intro']]
    k = int(k)
    mon = build.MONS[k - 1]
    if kind == 'items':
        shots = [('items', battle(k, enemy, 'm2', [('BItemsUI', 'bi1', 175, -60, 100, 1)]))]
    elif kind == 'battle':
        shots = [('battle', battle(k, enemy, 'm1')), ('moves', battle(k, enemy, f'mv{k}_1'))]
    elif kind == 'yard':
        shots = [('yard', scene(('YardBG', 'yard', 0, 0, 100), ('StarterCard', f'card{k}', 0, 0, 100),
                                ('Starters', mon, 222, 34, 46, 1)))]
    else:
        shots = [('icons', scene(('WatchUI2', 'w_party', 0, 0, 100), ('Font', f'big{k}', -120, 0, 100, 1))),
                 ('icon_small', scene(('WatchUI2', 'w_party', 0, 0, 100), ('Font', f'mon{k}', -120, 0, 100, 1)))]
    out = [['wait', 1]]
    for name, js in shots:
        out += [['eval', name, js], ['wait', 1], ['stageshot', name]]
    return out


if __name__ == '__main__':
    json.dump(steps(*sys.argv[2:]), open(sys.argv[1], 'w'))
