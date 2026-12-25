# fps.sh: frame rates of the one map at the twelve places of the campus scene and in the city, all three queues held, nothing beside it
cd "/c/Users/enoke/Desktop/Program/GAME"; . tools/queue.sh; R=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/round4; held=""; trap 'for n in $held; do give $n; done' EXIT
for n in build check godot; do take $n; held="$n $held"; done; date +%H:%M:%S; tasklist | grep -iE "^python|^godot" && echo "SOMETHING RUNS BESIDE"
A="clock,-15245.6,-11965.4;hall,-15345.6,-12048.4;nycu,-14839.6,-11017.4;lawn,-15167.6,-12072.4;gate,-17758,-13010;station,STATION;13c40dcc,-6,-2.7,0;ae7448bd,10.1,-14.8,0;c9ee24dd,8.7,12.3,1;b6504383,28.9,-4.3,0;6ba4905a,-16.9,6,0;a2033cd6,-23.3,10.6,0"
A="${A/STATION/$(head -c 200 $R/logs/a1.txt | sed 's/--trail=//; s/;.*//')}"
timeout 260 tools/godot/Godot_v4.8-stable_win64_console.exe --path $R/godot -- --automatic --scene=新竹 --tasks=bench,ride,border --out="$(cygpath -m "$PWD/shots/photo/region4")" "--around=$A" 2>&1 | grep -vE "^$|^Vulkan|^Godot Engine|^Jolt" | tee $R/logs/fps.log; date +%H:%M:%S
