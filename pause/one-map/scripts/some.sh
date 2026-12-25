#!/bin/bash
# some.sh COLUMN,ROW ...: these squares again; the message of the end
R=/c/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/round4; cd $R; export PYTHONPATH=$PWD WORKERS=${WORKERS:-2}; date +%H:%M
/c/Users/enoke/Desktop/Program/GAME/.venv/Scripts/python.exe -X utf8 fresh.py "$@" > logs/some.log 2>&1; grep -aE "failed|tried again|Error|insides|ready:|took" logs/some.log | tail -20 | cut -c1-220; date +%H:%M
