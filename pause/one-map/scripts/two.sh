# two.sh: rooms in the one map (11 houses from the road to the top and back), and beside it the way over 清交小徑
R=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad; cd "/c/Users/enoke/Desktop/Program/GAME"; . tools/queue.sh; take godot; trap 'give godot' EXIT; O="$(cygpath -m "$PWD/shots/photo/region4")"
g() { timeout ${LIMIT:-420} tools/godot/Godot_v4.8-stable_win64_console.exe --path $R/round4/godot -- --automatic --scene=新竹 --out="$O" --clean "$@" 2>&1 | grep -vE "^$|^Vulkan|^Godot Engine|^Jolt" | cut -c1-230; }
g --tasks=indoors --back --tours=$R/round4/logs/tour3.json > $R/round4/logs/rooms3.log & sleep 12; g --tasks=trail $(cat $R/onemap/routes/a2.txt) > $R/round4/logs/a2.log & wait
cat $R/round4/logs/rooms3.log $R/round4/logs/a2.log
