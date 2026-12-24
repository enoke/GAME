#!/bin/bash
# check.sh [seconds]: runs godot/check.gd, a scratch script for one question, under the shared lock.
cd "/c/Users/enoke/Desktop/Program/GAME"
for i in $(seq 1 1200); do mkdir data/.godot-lock 2>/dev/null && break; sleep 0.5; [ $i = 1200 ] && { echo "no lock in 10 minutes"; exit 3; }; done
trap 'rmdir data/.godot-lock' EXIT
timeout ${1:-60} tools/godot/Godot_v4.8-stable_win64_console.exe --path godot --script check.gd 2>&1 | grep -vE "^$|Godot Engine|Vulkan|Jolt|Unreferenced|string_name|leaked at exit|paged_alloc|PagedAlloc"
