#!/bin/bash
# copy.sh: the rules of the project as they are now, in a copy that reads the project's data and writes only into scratchpad/onemap/made
O=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap; G=C:/Users/enoke/Desktop/Program/GAME; R=$O/root
mkdir -p $R $O/made/scenes $O/made/regions/新竹
rm -rf C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/root/worldgen
cp -r $G/worldgen $R/; cp -r $G/tools/squares.py $G/tools/borders.py $R/ 
$G/.venv/Scripts/python.exe -X utf8 - <<'P'
from pathlib import Path
R=Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/root")
def patch(name, pairs):
    p=R/name; t=p.read_bytes().decode("utf-8").replace("\r\n","\n")
    for a,b in pairs: assert t.count(a)==1,(name,a,t.count(a)); t=t.replace(a,b)
    p.write_bytes(t.encode("utf-8"))
patch("worldgen/config.py",[('ROOT = Path(__file__).resolve().parents[1]','ROOT = Path("C:/Users/enoke/Desktop/Program/GAME")'),('SCENES_DIR = ROOT / "data" / "scenes"','SCENES_DIR = Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/made/scenes")')])
patch("squares.py",[('ROOT = Path(__file__).resolve().parent.parent','ROOT = Path(__file__).resolve().parent')])
patch("borders.py",[('ROOT = Path(__file__).resolve().parent.parent','ROOT = Path(__file__).resolve().parent')])
patch("worldgen/region/__init__.py",[('return ROOT / "data" / "regions" / self.name','return Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/made/regions") / self.name'),
  ('json.loads((ROOT / "data" / "regions" / name / "region.json")','json.loads((Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/made/regions") / name / "region.json")')])
P
W=$O/made/regions/新竹; for f in region.json colours.pkl plan.pkl plan_cover.npy plan_raw.npy plan_sea.npy plan_town.npy wide.npz; do [ -e $W/$f ] || cp $G/data/regions/新竹/$f $W/$f; done; [ -d $W/sources ] || cp -r $G/data/regions/新竹/sources $W/sources
du -sh $O/made $R
