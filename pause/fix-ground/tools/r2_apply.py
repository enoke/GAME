"""r2_apply.py [write]: my rules for round two merged with what others changed since. Without the word only a look whether they fit."""
import subprocess, sys
from pathlib import Path
S, ROOT = Path(__file__).parent, Path('C:/Users/enoke/Desktop/Program/GAME')
write, bad = sys.argv[1:] == ['write'], 0
for mine in sorted((S / 'r2').rglob('*.py')):
    name = mine.relative_to(S / 'r2'); base, tree = S / 'r2_base' / name, ROOT / name
    if not base.exists():
        print('new file', name); continue
    if name.name == 'kit.py' or base.read_bytes() == mine.read_bytes():
        continue
    run = subprocess.run(['git', 'merge-file', '-p', '--diff3', str(tree), str(base), str(mine)], capture_output=True)
    print(name, 'conflicts', run.returncode, 'others changed it too' if tree.read_bytes() != base.read_bytes() else ''); bad += run.returncode != 0
    if write and run.returncode == 0:
        tree.write_bytes(run.stdout.replace(b'\r\n', b'\n'))
    elif not write:
        out = S / 'r2_merged' / name; out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(run.stdout)
print('files that do not fit', bad)
