"""Transfer a checked, freshly staged patch. Only invoke manually on vista's turn."""
from pathlib import Path
import sys,json
v=Path(__file__).parent
stage=v/sys.argv[1]
assert stage.parent==v and stage.name.startswith('stage')
files=json.loads((stage/'owned.json').read_text('utf8'))
expected={'worldgen/indoors/'+s+'.py' for s in ('places_library','pieces','places_dorms','places_nthu','groups','fittings','fabric','themes','furnish')}
expected.update(('worldgen/landmarks/nthu/rooms.py','godot/shaders/indoors.gdshader'))
assert set(files)==expected
def check(path):
    old=stage/(path.name+'.incoming')
    if old.exists():
        assert path.read_bytes()==old.read_bytes(),('updated by another owner; re-stage',path)
    else:
        assert not path.exists() and path.name=='places_library.py',path
for f in files:
    check(Path(f))
    if f.endswith('.py'):compile((stage/f).read_text('utf8'),f,'exec')
for f in ('godot/scripts/indoors.gd','worldgen/indoors/store.py','worldgen/landmarks/nycu/rooms.py'):
    assert Path(f).read_bytes()==(stage/f).read_bytes(),f
if len(sys.argv)==2:
    print('Dry run: incoming files still match; no transfer.')
    sys.exit()
assert sys.argv[2:] == ['put-on-vista-turn']
announcements=(v.parent/'inbox/all.md').read_text('utf8').lower()
start=announcements.rfind('round two starts')
assert start>=0 and any(line.startswith('### from campus-interiors,') and ('rooms in' in line or 'in: campus-interiors' in line) for line in announcements[start:].splitlines())
assert 'round two: complete (codex-vista)' in announcements
order=['worldgen/indoors/'+s+'.py' for s in ('places_library','pieces','places_dorms','places_nthu','groups','fittings','fabric','themes','furnish')]
for f in order+['godot/shaders/indoors.gdshader','worldgen/landmarks/nthu/rooms.py']:
    dest=Path(f)
    tmp=dest.with_suffix(dest.suffix+'.codex-vista-new')
    with tmp.open('xb') as stream:stream.write((stage/f).read_bytes())
    check(dest)
    tmp.replace(dest)
    print(f)

