#!/bin/bash
cd /c/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/round4; export PYTHONPATH=$PWD; WORKERS=2 /c/Users/enoke/Desktop/Program/GAME/.venv/Scripts/python.exe -X utf8 fresh.py -8,-6 -8,-7 -7,-6 > logs/squares3.log 2>&1; tail -60 logs/squares3.log | cut -c1-240; date +%H:%M
