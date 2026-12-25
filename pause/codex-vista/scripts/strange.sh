cd C:/Users/enoke/Desktop/Program/GAME; V=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista
for c in nthu nycu; do ./.venv/Scripts/python.exe -X utf8 -m worldgen.indoors.check $c > $V/strange_$c.txt 2>&1; wc -l $V/strange_$c.txt; done
