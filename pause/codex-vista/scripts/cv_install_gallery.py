"""Join generated entries in the private _rooms trial index without pruning any of the original files."""
from pathlib import Path
import json, shutil, sys
v=Path(__file__).parent
target=v/'next/data/scenes/_rooms/indoors/nthu'
src=v/sys.argv[1]
entries=json.loads((src/'index.json').read_text('utf8'))
current={e['key']:e for e in json.loads((target/'index.json').read_text('utf8'))}
for e in entries:
    assert e['key'].isalnum() and len(e['key'])==8
    if e['key'] in current:assert current[e['key']]['name']==e['name']
    path=src/(e['key']+'.land')
    shutil.copyfile(path,target/path.name)
    current[e['key']]=e
(target/'index.json').write_text(json.dumps(list(current.values()),ensure_ascii=False),'utf8')
print(len(entries),'generated houses added. Total',len(current))

