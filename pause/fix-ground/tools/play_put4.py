"""play_put4.py: what the short run of my copy wrote goes into the scene of my copy of the game, the paint of the ground too."""
import json, shutil
from pathlib import Path
S = Path(__file__).parent; new, scene, old = S / 'out4/清華大學與交通大學', S / 'play/data/scenes/清華大學與交通大學', Path('C:/Users/enoke/Desktop/Program/GAME/data/scenes/清華大學與交通大學')
old_scene, part = json.loads((scene / 'scene.json').read_text('utf-8')), json.loads((new / 'part.json').read_text('utf-8'))
for name in ('near.r32', 'far.r32', 'borders.png', 'streets.land', 'walled.png', 'control.u32', 'features.json', 'trees.bin', *[f'models/{p.name}' for p in (new / 'models').glob('*.glb')]): shutil.copyfile(new / name, scene / name); print(name, (scene / name).stat().st_size)
for place in (new / 'indoors').iterdir():
    shutil.rmtree(scene / 'indoors' / place.name, ignore_errors=True); shutil.copytree(place, scene / 'indoors' / place.name)
names = {m['name'] for m in part['models']}
old_scene['models'] = [m for m in old_scene['models'] if m['name'] not in names] + part['models']; old_scene['woods']['tiles'] = part['woods']
(scene / 'scene.json').write_text(json.dumps(old_scene, ensure_ascii=False), 'utf-8'); print('models', len(old_scene['models']), 'tiles', len(part['woods']))
