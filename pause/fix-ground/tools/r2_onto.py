"""My copy brought onto the project as it is now: files only others changed are taken over, mine are merged. Conflicts keep their marks and are named."""
import shutil, subprocess
from pathlib import Path
S, ROOT = Path(__file__).parent, Path('C:/Users/enoke/Desktop/Program/GAME')
for top in ('worldgen', 'tests', 'tools'):
    if not (S / 'r2' / top).exists():
        print('not in the copy', top); continue
    for tree in (ROOT / top).rglob('*'):
        if not tree.is_file() or '__pycache__' in tree.parts or tree.suffix not in ('.py', '.json', '.txt', '.csv', '.toml'):
            continue
        name = tree.relative_to(ROOT); base, mine = S / 'r2_base' / name, S / 'r2' / name
        now = tree.read_bytes()
        if not base.exists() or base.read_bytes() != now:
            if not mine.exists() or not base.exists() or base.read_bytes() == mine.read_bytes() or name.name == 'kit.py':
                print('taken over', name, '' if base.exists() else '(new)')
                mine.parent.mkdir(parents=True, exist_ok=True); mine.write_bytes(now)
            else:
                run = subprocess.run(['git', 'merge-file', '-p', '--diff3', str(mine), str(base), str(tree)], capture_output=True)
                print('merged', name, 'conflicts', run.returncode); mine.write_bytes(run.stdout.replace(b'\r\n', b'\n'))
            base.parent.mkdir(parents=True, exist_ok=True); base.write_bytes(now)
