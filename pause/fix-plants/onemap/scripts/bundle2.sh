O=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap; PY=.venv/Scripts/python.exe
$PY -X utf8 $O/near.py > $O/log_near.txt 2>&1
$PY -X utf8 $O/replan.py > $O/log_replan2.txt 2>&1
$PY -X utf8 $O/edges.py "-4,6|-4,7" "-5,6|-5,7" "-2,6|-2,7" "-2,8|-1,8" "-3,8|-3,9" "-4,9|-4,10" "-8,-7|-8,-6" "-8,-6|-7,-6" > $O/log_edges3.txt 2>&1
