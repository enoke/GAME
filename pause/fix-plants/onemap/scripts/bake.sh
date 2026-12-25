#!/bin/bash
O=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap; cd C:/Users/enoke/Desktop/Program/GAME; . tools/queue.sh; take godot; trap 'give godot' EXIT
timeout 400 tools/godot/Godot_v4.8-stable_win64_console.exe --path $O/game/godot -- --bake-plants > $O/pics/bake.log 2>&1; grep -E "ERROR|BAKED|FAIL" $O/pics/bake.log | sort | uniq -c | head; rm -f $O/game/godot/assets/plants/models.bin; ls -la $O/game/godot/assets/plants/library.res
