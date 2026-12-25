O=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap; PY=.venv/Scripts/python.exe
$PY -X utf8 $O/near.py > $O/log_near.txt 2>&1
$PY -X utf8 $O/replan.py > $O/log_replan2.txt 2>&1 || exit 1
NOROOMS=1 $PY -X utf8 $O/root/squares.py 新竹 -8,-6 -8,-7 -7,-6 > $O/log_sq1.txt 2>&1
