set -euo pipefail
V=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista
G=C:/Users/enoke/Desktop/Program/GAME
cd "$V/next"
"$G/.venv/Scripts/python.exe" -W ignore -X utf8 -m worldgen.indoors.pieces |tail -1
bash "$V/second/run.sh" cv_hall.py
bash "$V/second/run.sh" houses.py 清齋 儒齋 學齋 鴻齋 碩齋 新齋 仁齋 實齋 信齋A 信齋B 信齋C 禮齋 義齋 誠齋 華齋 善齋 明齋 平齋 雅齋 靜齋 慧齋 文齋

