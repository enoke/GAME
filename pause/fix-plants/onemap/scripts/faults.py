import json, sys
from collections import Counter
f = json.load(open("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/made/regions/新竹/borders.json", encoding="utf-8"))
c = Counter((x["squares"], x["kind"]) for x in f)
for k, v in sorted(c.items()): print(k, v)
want = sys.argv[1:] or ["-8,-7 | -8,-6", "-8,-6 | -7,-6"]
for x in f:
    if x["squares"] in want and x["kind"] not in ("road ends",): print(x)
