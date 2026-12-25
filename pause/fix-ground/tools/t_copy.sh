# t_copy.sh : the large tests of my copy, group by group
S=/c/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/ground; cd $S/r2
for g in "tests/test_relief.py tests/test_plots.py" "tests/test_walks.py tests/test_bridges.py" "tests/test_ground.py tests/test_terrain.py" "tests/test_landmark_nthu.py" "tests/test_landmark_nycu.py"; do echo "== $g"; /c/Users/enoke/Desktop/Program/GAME/.venv/Scripts/python.exe -X utf8 -W ignore -m pytest -q $g 2>&1 | tail -6; done
