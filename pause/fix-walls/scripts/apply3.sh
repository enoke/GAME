# apply3.sh [go]: put round three of the houses into the project. Without "go" it only says what would happen.
W=/c/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls; cd /c/Users/enoke/Desktop/Program/GAME; bad=0
L="nycu/__init__.py nycu/grounds.py nycu/blocks.py nycu/library.py nycu/auditorium.py nycu/stadium.py nycu/gates.py nycu/garden.py nthu/__init__.py nthu/kit.py nthu/north.py nthu/buildings.py nthu/lake.py nthu/outlines.json"; NEW="nycu/humanities.py nthu/slopes.py"
grep -q "^def ramps" worldgen/landmarks/nthu/courts.py || { echo "courts.py of fix-ground (ramps) is not in yet: they go first"; bad=1; }
same() { cmp -s "$1" "$2" || { echo "CHANGED BY SOMEBODY: $2"; bad=1; }; }
for f in $L; do same $W/r3tree/landmarks/$f worldgen/landmarks/$f; done
for f in $NEW; do [ -e worldgen/landmarks/$f ] && { echo "there already: $f"; bad=1; }; done
same $W/r3tree/surface.gdshader godot/shaders/surface.gdshader; same $W/r3tree/models.gd godot/scripts/models.gd; same $W/r3tree/mesh.py worldgen/mesh.py
mkdir -p $W/mt; for t in nthu nycu; do for v in mine:$W/r3/tests base:$W/r3tree theirs:tests; do tr -d '\r' < ${v#*:}/test_landmark_$t.py > $W/mt/${v%%:*}; done; diff3 -m $W/mt/mine $W/mt/base $W/mt/theirs > $W/mt/test_landmark_$t.py || { echo "tests of $t: two of us changed the same lines"; bad=1; }; done  # fix-ground adds tests too
for f in $(cd $W/r3/worldgen/landmarks; find . -name "*.py" -o -name "*.json" | grep -v pycache | sed 's|^\./||'); do cmp -s $W/r3/worldgen/landmarks/$f $W/r3tree/landmarks/$f || case " $L $NEW nthu/courts.py " in *" $f "*) ;; *) echo "NOT IN THE LIST: $f"; bad=1;; esac; done
[ $bad = 1 ] && exit 1; echo "nobody changed my files"; [ "$1" = go ] || exit 0
for f in $L $NEW; do cp $W/r3/worldgen/landmarks/$f worldgen/landmarks/$f; done
cp $W/r3/godot/surface.gdshader godot/shaders/; cp $W/r3/godot/models.gd godot/scripts/; cp $W/r3/worldgen/mesh.py worldgen/; cp $W/mt/test_landmark_nthu.py $W/mt/test_landmark_nycu.py $W/r3/tests/test_slopes.py tests/; echo "round three of the houses is in"
