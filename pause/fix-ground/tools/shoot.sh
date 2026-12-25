# shoot.sh SCENE FOLDER VIEWS [tasks] [import] : pictures, errors, and a sheet of 2 columns
LOG=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/ground/shoot_$2.log; cd "/c/Users/enoke/Desktop/Program/GAME"; mkdir -p shots/photo/fix-ground/$2
LIMIT=${LIMIT:-160} EXTRA="--clean --at=$3 $MORE" bash tools/game.sh $1 ${4:-look} shots/photo/fix-ground/$2 $5 2>&1 | grep -vE "saved|^  +[0-9]+ \||scene loads|^gpu|GDScript back|^ +\[" > $LOG; grep -v "no debug info" $LOG | tail -30
cd shots/photo/fix-ground/$2; names=$(echo "$3" | tr ';' '\n' | cut -d, -f1 | sed 's/$/.jpg/'); ../../../../.venv/Scripts/python.exe ../../../../tools/sheet.py sheet_$1.jpg $names
