#!/bin/bash
# whole.sh: all squares of the one map with the rules of this copy; goes on where it stopped. Waits until the walks are done.
R=/c/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/round4; cd "/c/Users/enoke/Desktop/Program/GAME"; . tools/queue.sh; take godot; give godot
cd $R; export PYTHONPATH=$PWD WORKERS=${WORKERS:-3}; echo "start $(date +%H:%M) with $WORKERS workers"
/c/Users/enoke/Desktop/Program/GAME/.venv/Scripts/python.exe -X utf8 fresh.py 新竹市 新竹縣 >> logs/whole.log 2>&1
echo "end $(date +%H:%M) with $?"; grep -aE "failed|tried again|Error|ready|took" logs/whole.log | tail -30 | cut -c1-240
