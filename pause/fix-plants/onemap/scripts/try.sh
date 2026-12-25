#!/bin/bash
# try.sh NAME [GODOT_FOLDER]: pictures of lakes and trees with the game of the copy, one turn of the game queue
S=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad; cd C:/Users/enoke/Desktop/Program/GAME; G=${2:-$S/onemap/game/godot}
V="k1,58,1.65,-416,40,2,-330,10,0,4,62;k2,500,1.7,262,580,1,235,10,0,4,62;$(tr ';' '\n' < $S/walls/cams.txt | grep -E '^(n01|n02_|n02b|n04|n06|n10|c06|c07|c10|c16)' | tr '\n' ';')"
. tools/queue.sh; take godot; trap 'give godot' EXIT; mkdir -p $S/onemap/pics/$1
timeout 200 tools/godot/Godot_v4.8-stable_win64_console.exe --path $G -- --automatic --scene=清華大學與交通大學 --tasks=look --out="$S/onemap/pics/$1" --clean --at="${V%;}" > $S/onemap/pics/$1.log 2>&1
grep -E "ERROR|FAIL" $S/onemap/pics/$1.log | sort | uniq -c | head; ls $S/onemap/pics/$1 | wc -l
