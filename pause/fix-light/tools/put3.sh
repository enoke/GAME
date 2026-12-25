# put3.sh GODOT: the changes of round three into a copy of godot/ (or into the project once the coordinator has accepted)
C=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light; P=/c/Users/enoke/Desktop/Program/GAME; G=$1
for x in "lamps3 shaders/indoors.gdshader" "lake3 shaders/lake.gdshader" "day3 scripts/daylight.gd"; do set -- $x
  $P/.venv/Scripts/python.exe -X utf8 $C/$1.py $P/godot/$2 $C/new.tmp && cp $C/new.tmp $G/$2 && echo "$2"; done; rm -f $C/new.tmp
