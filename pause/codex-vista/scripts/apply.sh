# apply.sh EDIT.py: change the rules only if they still load afterwards, so that builds of others never meet a broken module.
cd C:/Users/enoke/Desktop/Program/GAME; V=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista
rm -rf $V/try; mkdir -p $V/try/godot/assets; cp -r worldgen $V/try/; cp -r godot/shaders $V/try/godot/; cp -r godot/assets/indoors $V/try/godot/assets/; cp -r godot/scripts $V/try/godot/
cp -r tests $V/try/; P=$PWD/.venv/Scripts/python.exe
(cd $V/try && $P -X utf8 "$1" && $P -X utf8 -c "import worldgen.indoors.furnish, worldgen.landmarks.nthu.rooms; print('loads')") && $P -X utf8 "$1"
rm -rf $V/try
