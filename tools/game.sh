#!/bin/bash
# game.sh <scene> <tasks> <out> [import]: waits for the shared lock, then runs the unattended checks.
cd "/c/Users/enoke/Desktop/Program/GAME"; mkdir -p "$3"
for i in $(seq 1 1200); do mkdir data/.godot-lock 2>/dev/null && break; sleep 0.5; [ $i = 1200 ] && { echo "no lock in 10 minutes"; exit 3; }; done
trap 'rmdir data/.godot-lock' EXIT
echo "lock after $i half seconds"
[ "$4" = import ] && { timeout 240 tools/godot/Godot_v4.8-stable_win64_console.exe --headless --path godot --import 2>&1 | grep -iE "error|warn" | head -20; }
timeout ${LIMIT:-100} tools/godot/Godot_v4.8-stable_win64_console.exe --path godot -- --automatic --scene=$1 --tasks=$2 --out="$(cygpath -m "$PWD/$3")" ${EXTRA} 2>&1 | grep -vE "^$|^Vulkan|^Godot Engine|^Jolt"
