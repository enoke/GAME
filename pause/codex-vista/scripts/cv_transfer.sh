# Invoke only after the coordinator's start and campus-interiors' installation notice.
set -euo pipefail
V=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista
G=C:/Users/enoke/Desktop/Program/GAME
py="$G/.venv/Scripts/python.exe"
cd "$G"
"$py" -X utf8 "$V/cv_stage.py" "$1"
cd "$V/$1"
"$py" -X utf8 -W ignore -c 'from worldgen.indoors import furnish, pieces; from worldgen.landmarks.nthu import rooms; assert "rotunda" in furnish.ALIAS; assert all(pieces.PIECES[k].tall==1 for k in ("granite_post","column","pillar")); print("loads",len(pieces.PIECES),len(rooms.DORMITORIES))'
cd "$G"
"$py" -X utf8 "$V/cv_put.py" "$1" put-on-vista-turn
"$py" -X utf8 -W ignore -m worldgen.indoors.pieces

