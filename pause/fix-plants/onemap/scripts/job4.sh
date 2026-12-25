O=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap; PY=C:/Users/enoke/Desktop/Program/GAME/.venv/Scripts/python.exe
$PY -X utf8 $O/root/borders.py 新竹 > $O/log_borders2.txt 2>&1
$PY -X utf8 $O/same.py $O/made/scenes 新竹 > $O/log_same1.txt 2>&1
$PY -X utf8 $O/ends.py $O/root > $O/log_ends1.txt 2>&1
bash $O/tests.sh "brook or dam or lake or Water or water" > $O/log_tests4.txt 2>&1
