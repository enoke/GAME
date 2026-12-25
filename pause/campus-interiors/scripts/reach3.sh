# the doors of the new flood, looked at closer: as the player is now, with a step of 0.3 m, with a jump
cd C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/indoors; P=C:/Users/enoke/Desktop/Program/GAME/.venv/Scripts/python.exe; export PYTHONIOENCODING=utf8 STEP=0.125 SIZE=60
K=$($P -c "
import json
r=json.load(open('reach2.json',encoding='utf8')); print(' '.join(k[:8] for k,v in r.items() if not any(d['way'] for d in v['doors'])), 'f34f 816d a6ba 8ee7 237d')")
$P -W ignore reach.py reach_a.json $K > reach_a.txt; LEDGE=0.3 $P -W ignore reach.py reach_b.json $K > reach_b.txt; LEDGE=1.3 $P -W ignore reach.py reach_c.json $K > reach_c.txt
