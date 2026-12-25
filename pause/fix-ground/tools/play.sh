# play.sh SCENE FOLDER VIEWS [tasks]: as shoot.sh, but with my own copy of the game and its scene (ground/play), so nothing of the project changes
S=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/ground; cd "/c/Users/enoke/Desktop/Program/GAME"; mkdir -p shots/photo/fix-ground/$2; . tools/queue.sh
take godot; trap 'give godot' EXIT
timeout ${LIMIT:-160} tools/godot/Godot_v4.8-stable_win64_console.exe --path $S/play/godot -- --automatic --scene=$1 --tasks=${4:-look} --out="$(cygpath -m "$PWD/shots/photo/fix-ground/$2")" --clean --at="$3" $MORE 2>&1 | grep -vE "^$|^Vulkan|^Godot Engine|^Jolt|saved|^  +[0-9]+ \||GDScript back|^ +\[|no debug info" > $S/shoot_$2.log; tail -30 $S/shoot_$2.log
cd shots/photo/fix-ground/$2; names=$(echo "$3" | tr ';' '\n' | cut -d, -f1 | sed 's/$/.jpg/'); ../../../../.venv/Scripts/python.exe ../../../../tools/sheet.py sheet_$1.jpg $names
