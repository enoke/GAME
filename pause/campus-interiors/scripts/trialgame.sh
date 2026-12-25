# trialgame.sh OUTNAME: like game.sh, but with the copy of the scripts in scratch game/godot; EXTRA, LIMIT, TASKS
S=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/indoors; cd /c/Users/enoke/Desktop/Program/GAME; . tools/queue.sh
mkdir -p shots/indoors/w; take godot; trap 'give godot' EXIT
timeout ${LIMIT:-240} tools/godot/Godot_v4.8-stable_win64_console.exe --path $S/game/godot -- --automatic --scene=清華大學與交通大學 --tasks=${TASKS:-indoors} --out="$(cygpath -m "$PWD/shots/indoors/w")" ${EXTRA} 2>&1 | grep -vE "^$|^Vulkan|^Godot Engine|^Jolt" > $S/r2t_$1.txt; grep "SCRIPT\|SHADER\|stuck\|walked\|RESULT\|entered\|edge" $S/r2t_$1.txt | cut -c1-400
