"""The slot of the old trial: pieces anew, four dormitories into the scene _rooms, and where to stand in them."""
import os, subprocess, sys
from pathlib import Path
V = Path(__file__).parent
os.chdir("C:/Users/enoke/Desktop/Program/GAME")
env = {**os.environ, "PYTHONPATH": f"{V};."}
run = lambda *a, **k: subprocess.run([sys.executable, "-W", "ignore", "-X", "utf8", *a], env=env, **k)
run("-m", "worldgen.indoors.pieces")
run(str(V / "houses.py"), "誠齋", "仁齋", "雅齋", "文齋")
(V / "s18").mkdir(exist_ok=True)
out = open(V / "s18" / "d.txt", "w", encoding="utf8")
for name, *kinds in (("誠齋", "dorm:2", "shower:1", "dining:1", "laundry:1", "lounge:1", "corridor:1"), ("仁齋", "dorm:1", "shower:1", "study:1", "toilet:1"), ("雅齋", "dorm:2", "lounge:1", "dining:1", "study:1"), ("文齋", "dorm:3", "study:1", "shower:1", "dining:1")):
    got = run(str(V / "stand.py"), "nthu", name, *kinds, capture_output=True, text=True, encoding="utf8")
    print(name, got.stderr[-300:], flush=True)
    out.write("".join(l for l in got.stdout.splitlines(True) if ";" in l)); out.flush()
(V / "few2.done").write_text("")
