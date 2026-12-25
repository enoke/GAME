# routes.sh NAME...: the ways logs/NAME.txt walked in the one map, one game at a time
R=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad; cd "/c/Users/enoke/Desktop/Program/GAME"; O="$(cygpath -m "$PWD/shots/photo/region4")"
for i in "$@"; do ( . tools/queue.sh; take godot; trap 'give godot' EXIT
timeout ${LIMIT:-900} tools/godot/Godot_v4.8-stable_win64_console.exe --path $R/round4/godot -- --automatic --scene=新竹 --out="$O" --clean --tasks=trail $(cat $R/round4/logs/$i.txt) 2>&1 | grep -vE "^$|^Vulkan|^Godot Engine|^Jolt" | cut -c1-230 > $R/round4/logs/route_$i.log )
echo "== $i"; grep -E "stuck at|against|walked|edge|RESULT" $R/round4/logs/route_$i.log | head -${SHOW:-30}; done
