#!/bin/bash
# bake_build.sh: the changed trees, then the whole campus scene beside the old one (built/). Holds the graphics card only for the trees.
R=/c/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/round5; PY=/c/Users/enoke/Desktop/Program/GAME/.venv/Scripts/python.exe
cd "/c/Users/enoke/Desktop/Program/GAME"; . tools/queue.sh; take godot; cd $R; date +%H:%M; PYTHONPATH=. $PY -X utf8 logs/bake.py 2>&1 | tail -4; ls -la godot/assets/plants/library.res | cut -c20-90; cd "/c/Users/enoke/Desktop/Program/GAME"; give godot
cd $R; PYTHONPATH=. $PY -X utf8 whole.py "清華大學與交通大學" build > logs/campus.log 2>&1; grep -vE "Warning|lib\.|^  (long|t =)" logs/campus.log | grep -aE "failed|tried|insides|Error|built|not shaped" | cut -c1-220; date +%H:%M
