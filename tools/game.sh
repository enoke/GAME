#!/bin/bash
# game.sh <scene> <tasks> <out> [import]: waits for its turn, then runs the unattended checks.
# LIMIT: seconds the game may take. EXTRA: more options, such as --clean --at="name,x,height,z,x,height,z,hour,weather,month,fov;...".
cd "/c/Users/enoke/Desktop/Program/GAME"; mkdir -p "$3"; . tools/queue.sh
t=$SECONDS; take godot; trap 'give godot' EXIT
echo "waited $((SECONDS-t)) s"
[ "$4" = import ] && { timeout 240 tools/godot/Godot_v4.8-stable_win64_console.exe --headless --path godot --import 2>&1 | grep -iE "error|warn" | head -20; }
timeout ${LIMIT:-100} tools/godot/Godot_v4.8-stable_win64_console.exe --path godot -- --automatic --scene=$1 --tasks=$2 --out="$(cygpath -m "$PWD/$3")" ${EXTRA} 2>&1 | grep -vE "^$|^Vulkan|^Godot Engine|^Jolt"
