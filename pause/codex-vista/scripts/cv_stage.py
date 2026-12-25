"""Stage the dorm/rotunda scripts plus our changes to next on a new, private copy of today's rules."""
import difflib, sys, os, runpy, shutil, json
from pathlib import Path
g=Path.cwd()
v=Path(__file__).resolve().parent
dest=v/sys.argv[1]
assert dest.parent==v and dest.name.startswith('stage') and not dest.exists(),dest
dest.mkdir()
for d in ('worldgen','godot/shaders','godot/assets/indoors','godot/scripts','tests'):
    shutil.copytree(g/d,dest/d,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
os.chdir(dest)
assert 'cream' in Path('worldgen/indoors/store.py').read_text('utf8')
assert 'leaf_cream' in Path('godot/scripts/indoors.gd').read_text('utf8')
assert not Path('worldgen/indoors/places_library.py').exists()
for s in ('s1_pieces','s2_rooms','s3_shader','s4_library'):
    runpy.run_path(str(v/'second'/(s+'.py')))
    print(s,'staged')
files=['worldgen/indoors/'+p+'.py' for p in ('pieces','places_dorms','fabric','themes','places_library','places_nthu','fittings','furnish','groups')]+['worldgen/landmarks/nthu/rooms.py','godot/shaders/indoors.gdshader']
for f in files:
    final=(v/'next'/f).read_text('utf8')
    base=(v/'basecv'/f).read_text('utf8')
    path=Path(f)
    old=current=path.read_text('utf8')
    if final!=base:
        if current==base:
            current=final
        else:
            before,after=base.splitlines(True),final.splitlines(True)
            for ops in difflib.SequenceMatcher(None,before,after,autojunk=False).get_grouped_opcodes(n=3):
                a=''.join(before[ops[0][1]:ops[-1][2]])
                b=''.join(after[ops[0][3]:ops[-1][4]])
                assert current.count(a)==1,(f,a[:180])
                current=current.replace(a,b)
        path.write_text(current,'utf8',newline=chr(10))
    if f.endswith('.py'):compile(current,f,'exec')
    if old!=base: print('kept incoming changes in',f)
    if (g/f).exists():shutil.copyfile(g/f,dest/(path.name+'.incoming'))
assert all((g/f).read_bytes()==Path(f).read_bytes() for f in ['godot/scripts/indoors.gd','worldgen/indoors/store.py'])
(dest/'owned.json').write_text(json.dumps(files),'utf8')
print('Compiled, ready to check:',dest.name)

