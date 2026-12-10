"""Make a tiny preview .sb3 from the built game: only the sprites needed to look at creature art
(battle backdrop + battle sprites + battle menu, yard + starters + card, Font icons), no scripts,
no extension, only the costume files those sprites use. Scenes are posed by the driver via the VM.
usage: preview_sb3.py out/AETHERMON.sb3 preview.sb3
"""
import json, sys, zipfile

KEEP = ['BattleBG', 'BMonE', 'BMonP', 'BMenuUI', 'YardBG', 'Starters', 'StarterCard', 'Font', 'WatchUI2', 'PanelE', 'PanelP', 'BarEH', 'BarEE', 'BarPH', 'BarPE', 'LvBadgeE', 'LvBadgeP', 'BItemsUI', 'BTrM', 'BTrP']
src = zipfile.ZipFile(sys.argv[1])
p = json.loads(src.read('project.json'))
stage = next(t for t in p['targets'] if t['isStage'])
stage.update(blocks={}, variables={}, lists={}, broadcasts={}, currentCostume=0)
# keep only the _twconfig_ comment: it holds the 640x480 stage size
stage['comments'] = {k: c for k, c in stage['comments'].items() if '_twconfig_' in (c.get('text') or '')}
stage['costumes'] = stage['costumes'][:1]
stage['sounds'] = []
targets = [stage]
for t in p['targets']:
    if t['name'] in KEEP:
        t.update(blocks={}, variables={}, lists={}, broadcasts={}, comments={}, sounds=[], visible=False, x=0, y=0, size=100)
        targets.append(t)
for i, t in enumerate(targets):
    t['layerOrder'] = i
p.update(targets=targets, monitors=[], extensions=[])
p.pop('extensionURLs', None)
out = zipfile.ZipFile(sys.argv[2], 'w', zipfile.ZIP_DEFLATED)
out.writestr('project.json', json.dumps(p))
for f in {c['md5ext'] for t in targets for c in t['costumes']}:
    out.writestr(f, src.read(f))
out.close()
print('wrote', sys.argv[2], sum(len(t['costumes']) for t in targets), 'costumes')
