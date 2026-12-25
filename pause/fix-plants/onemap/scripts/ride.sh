#!/bin/bash
# ride.sh NAME GODOT_FOLDER SCENE TASKS [SCENES] [EXTRA…]: a timed run with the game of the project or of the copy
S=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad; cd C:/Users/enoke/Desktop/Program/GAME
. tools/queue.sh; take godot; trap 'give godot' EXIT; mkdir -p $S/onemap/pics/$1; export SCENES=${5:-C:/Users/enoke/Desktop/Program/GAME/data/scenes}
timeout ${LIMIT:-170} tools/godot/Godot_v4.8-stable_win64_console.exe --path $2 -- --automatic --scene=$3 --tasks=$4 --out="$S/onemap/pics/$1" "${@:6}" > $S/onemap/pics/$1.log 2>&1
grep -vE "^$|^Vulkan|^Godot Engine|^Jolt" $S/onemap/pics/$1.log | cut -c1-260 | head -${LINES:-40}
