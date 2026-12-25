# pt2.sh ARGS: tests of the second round's copy
W=/c/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls; cd $W/r3; PYTHONPATH="$(cygpath -m $W/r3)" /c/Users/enoke/Desktop/Program/GAME/.venv/Scripts/python.exe -X utf8 -W ignore -m pytest -q -p no:cacheprovider --rootdir=. "$@"
