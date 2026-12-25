#!/bin/bash
# gomotion.sh SCENE OUT args...
cd "/c/Users/enoke/Desktop/Program/GAME"; . tools/queue.sh
scene=$1; out=$2; shift 2; mkdir -p "$out"
t=$SECONDS; take godot; trap 'give godot' EXIT
echo "waited $((SECONDS-t)) s"
timeout ${LIMIT:-170} tools/godot/Godot_v4.8-stable_win64_console.exe --path godot --fixed-fps 60 -s "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light/runmotion.gd" -- --scene=$scene --out="$(cygpath -m "$PWD/$out")" "$@" 2>&1 | grep -vE "^$|^Vulkan|^Godot Engine|^Jolt|InputMap|input_map|GDScript backtrace|_unhandled_input"
