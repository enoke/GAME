#!/bin/bash
# All tests in four independent groups, two at a time (memory), run inside one turn of the check queue.
cd /c/Users/enoke/Desktop/Program/GAME; L=/c/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/freeze; mkdir -p $L; rm -f $L/*.log
A="nthu:landmark_nthu landmark_qingjiao_path region scenes stops lettering"
B="nycu:landmark_nycu walks buildings walls bridges mesh"
C="land:ground planting indoors water lakes relief terrain elevation_japan elevation_taiwan elevation_italy"
D="other:landmark_hsinchu_coast landmark_hsinchu_city landmark_hsinchu_buildings landmark_hsinchu_temples landmark_county_south landmark_county_mountains landmark_county_north landmark_tokyo_tower landmark_kremlin landmark_colosseum landmarks_rome"
one() { local n=${1%%:*} f="" t; for t in ${1#*:}; do f="$f tests/test_$t.py"; done
  ./.venv/Scripts/python.exe -W ignore -X utf8 -m pytest -q -p no:cacheprovider --durations=3 $f > $L/$n.log 2>&1; echo "$n: $(grep -E 'passed|failed|error' $L/$n.log | tail -1)"; grep -E '^(FAILED|ERROR)' $L/$n.log; }
( one "$A"; one "$D" ) & ( one "$B"; one "$C" ) & wait
