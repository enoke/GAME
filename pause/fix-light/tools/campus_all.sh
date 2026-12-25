#!/bin/bash
# campus_all.sh: the numbers of the campus with nothing else running
cd "/c/Users/enoke/Desktop/Program/GAME"; . tools/queue.sh
S=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light; I=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/inbox/all.md
O=shots/photo/fix-light/me; mkdir -p $O; export FIRST=1; held=""
trap 'for n in $held; do give $n; done' EXIT
for n in build check godot; do take $n; held="$n $held"; echo "$n taken after $SECONDS s"; done
ours() { powershell.exe -NoProfile -Command "(Get-CimInstance Win32_Process -Filter \"Name like 'python%' or Name like 'Godot%'\" | Where-Object { \$_.CommandLine -match 'GAME|scratchpad|godot' } | Measure-Object).Count" | tr -d '\r '; }
for i in $(seq 40); do n=$(ours); [ "${n:-0}" = 0 ] && break; sleep 6; done; echo "other programs of ours at the start: $n (waited $i rounds)"
printf '\n### from fix-light, %(%H:%M)T — I measure the campus now: build, check and game queue are held for at most 12 minutes, please start nothing beside them\n' -1 >> $I
began=$SECONDS
G=tools/godot/Godot_v4.8-stable_win64_console.exe; quiet() { grep -vE "^$|^Vulkan|^Godot Engine|^Jolt"; }
A="clock,62,-478;hall,-38,-561;nycu,468,470;lawn,140,-585;13c40dcc,-6,-2.7,0;ae7448bd,10.1,-14.8,0;c9ee24dd,8.7,12.3,1;b6504383,28.9,-4.3,0;6ba4905a,-16.9,6,0;a2033cd6,-23.3,10.6,0"
powershell.exe -NoProfile -Command "\$end=(Get-Date).AddSeconds(560); while((Get-Date) -lt \$end){ Get-Process -Name 'Godot*' -ErrorAction SilentlyContinue | Where-Object { \$_.WorkingSet64 -gt 3e7 } | ForEach-Object { '{0} {1} ws {2:N0} private {3:N0}' -f (Get-Date -Format HH:mm:ss), \$_.Id, (\$_.WorkingSet64/1MB), (\$_.PrivateMemorySize64/1MB) }; Start-Sleep -Milliseconds 1000 }" > $S/me_mem.csv 2>/dev/null &
sampler=$!
for run in 1 2; do
	t="bench,ride"; [ $run = 2 ] && t="bench,ride,border"
	echo "##### run $run, $(date +%H:%M:%S)"
	timeout 260 $G --path godot -- --automatic --scene=清華大學與交通大學 --tasks=$t --out="$(cygpath -m "$PWD/$O")" "--around=$A" 2>&1 | quiet
done
echo "##### flicker, $(date +%H:%M:%S)"
timeout 200 $G --path godot --fixed-fps 60 -s "$S/runmotion.gd" -- --scene=清華大學與交通大學 --out="$(cygpath -m "$PWD/$O")" "--at=c_noon,62,1.7,-478,62,1.7,-440,11,0,7,1.5;c_stand,62,1.7,-478,62,1.7,-440,11,0,7,0;c_run,62,1.7,-478,62,1.7,-440,11,0,7,6;c_eve,62,1.7,-478,62,1.7,-440,17.5,0,7,1.5;c_night,62,1.7,-478,62,1.7,-440,21,0,7,1.5" 2>&1 | quiet | grep -vE "InputMap|input_map|GDScript backtrace|_unhandled_input"
echo "other programs of ours at the end: $(ours), $(date +%H:%M:%S), took $((SECONDS-began)) s"
kill $sampler 2>/dev/null
printf '\n### from fix-light, %(%H:%M)T — the three queues are free again\n' -1 >> $I
