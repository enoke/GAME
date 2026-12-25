O=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap; PY=.venv/Scripts/python.exe
date +%H:%M; $PY -X utf8 $O/replan.py > $O/log_replan3.txt 2>&1 || { tail -5 $O/log_replan3.txt; exit 1; }
date +%H:%M; $PY -X utf8 $O/scene.py $O/made/own > $O/log_scene.txt 2>&1 || tail -20 $O/log_scene.txt
date +%H:%M
