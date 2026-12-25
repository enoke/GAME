#!/bin/bash
# motion.sh NAME GODOT SCENE AT: grey pictures of a walk and the share that flickers
S=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad; cd C:/Users/enoke/Desktop/Program/GAME
. tools/queue.sh; take godot; trap 'give godot' EXIT; mkdir -p $S/onemap/pics/$1; export SCENES=C:/Users/enoke/Desktop/Program/GAME/data/scenes
timeout 170 tools/godot/Godot_v4.8-stable_win64_console.exe --path $2 --fixed-fps 60 -s "$S/light/runmotion.gd" -- --scene=$3 --out="$S/onemap/pics/$1" "--at=$4" > $S/onemap/pics/$1.log 2>&1
give godot; trap - EXIT
grep -E "SCRIPT ERROR|SHADER ERROR|loaded" $S/onemap/pics/$1.log | sort | uniq -c | head -5
.venv/Scripts/python.exe $S/light/flicker.py $S/onemap/pics/$1; rm -f $S/onemap/pics/$1/*.grey
