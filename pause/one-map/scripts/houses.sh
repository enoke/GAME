# houses.sh I...: the walks logs/tourI.json in the one map, one game at a time (two fill the memory)
R=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad; cd "/c/Users/enoke/Desktop/Program/GAME"; O="$(cygpath -m "$PWD/shots/photo/region4")"
for i in "$@"; do ( . tools/queue.sh; take godot; trap 'give godot' EXIT
timeout ${LIMIT:-420} tools/godot/Godot_v4.8-stable_win64_console.exe --path $R/round4/godot -- --automatic --scene=新竹 --out="$O" --clean --tasks=indoors --back --tours=$R/round4/logs/tour$i.json 2>&1 | grep -vE "^$|^Vulkan|^Godot Engine|^Jolt" | cut -c1-230 > $R/round4/logs/walk$i.log )
echo "tour $i: $(grep -cE 'stuck at' $R/round4/logs/walk$i.log) stops, $(grep -E 'walked|RESULT' $R/round4/logs/walk$i.log | tr '\n' ' ')"; done
