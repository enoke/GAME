# shots3.sh DIR HOUR [HOUSE=cam ...]: pictures of houses that view_r3.py has built already
W=/c/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls; cd /c/Users/enoke/Desktop/Program/GAME; . tools/queue.sh; O=$1; H=$2; shift 2
[ $# -gt 0 ] && ./.venv/Scripts/python.exe -X utf8 -W ignore $W/addcams.py $W/$O "$@"
take godot; trap 'give godot' EXIT
timeout ${LIMIT:-300} tools/godot/Godot_v4.8-stable_win64_console.exe --path godot -s "$(cygpath -m $W/view3.gd)" -- "--in=$(cygpath -m $W/$O)" --hour=$H 2>&1 | grep -vE "^$|^Vulkan|^Jolt" | sed -n 3,30p
./.venv/Scripts/python.exe -X utf8 $W/tiles.py $W/$O/sheet.jpg 3 ${WIDE:-853} $W/$O/[0-9]*.jpg | tail -1
