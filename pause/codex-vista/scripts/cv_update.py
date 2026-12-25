from pathlib import Path
v=Path(__file__).parent
f=v/'cv_front.py'
t=f.read_text('utf8')
t=t.replace('    if gates and p.storey.house.spec.get("directory") and p.storey.house.kind not in ("canteen", "offices") and not narrow:', '''    showcase = gates and p.storey.house.spec.get("directory") and p.storey.house.kind not in ("canteen", "offices") and not narrow
    if showcase:''').replace('        order.insert(0, "trophy_case")','        order = ["trophy_case", *(k for k in order if k != "trophy_case")]').replace('display = kind == "trophy_case"', 'display = showcase and kind == "trophy_case"').replace('if display and gates else edges','if display else edges').replace('if display and gates and min','if display and min')
t=t.replace("update('worldgen/indoors/fittings.py',[","""update('worldgen/indoors/fittings.py',[
('def _ceiling(p) -> str:', '''    if whole and p.storey.house.spec.get("directory"):
        _wear(p, kind)


''' + (v/'cv_wear.txt').read_text("utf8").strip()+'\n\n\ndef _ceiling(p) -> str:'),""")
assert 'cv_wear.txt' in t
f.write_text(t,'utf8',newline="\n")
f=v/'cv_wear.txt'
t=f.read_text('utf8').replace('            else:\n                height = turn.uniform', '            elif look.get("band"):\n                continue\n            else:\n                height = turn.uniform')
f.write_text(t,'utf8',newline="\n")

