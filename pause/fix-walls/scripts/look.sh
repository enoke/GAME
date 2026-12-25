# look.sh OUT AT: pictures of SCENE from places given outright.
cd /c/Users/enoke/Desktop/Program/GAME
LIMIT=${LIMIT:-300} EXTRA="--clean --at=$2 $MORE" bash tools/game.sh ${SCENE:-清華大學與交通大學} look shots/photo/fix-walls/$1 | grep -v "  ok"
./.venv/Scripts/python.exe -X utf8 C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/tiles.py C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/$1.jpg ${COLS:-2} ${WIDE:-1100} shots/photo/fix-walls/$1/*.jpg
