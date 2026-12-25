# puts the tests of tests_patch.py freshly into the copy and runs those that match $1
O=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap; cd $O/root
cp $O/base/tests/*.py tests/
cp worldgen/compose/walks.py $O/walks_keep.py
sed -i 's/_dice(round(shape.area), round(shape.length)), 0.02/_dice(round(x), round(y)), 0.02/; ' worldgen/compose/walks.py
python - <<'EOF'
p="worldgen/compose/walks.py"
t=open(p,encoding="utf-8").read()
t=t.replace("            if shape.within(edge):\n                put(Piece(POURED, shape.buffer(1.0","            x, y = shape.centroid.coords[0]\n            if shape.within(edge):\n                put(Piece(POURED, shape.buffer(1.0")
open(p,"w",encoding="utf-8",newline="\n").write(t)
EOF
python -X utf8 $O/tests_patch.py $O/root apply
cmp worldgen/compose/walks.py $O/walks_keep.py
timeout 110 C:/Users/enoke/Desktop/Program/GAME/.venv/Scripts/python.exe -X utf8 -m pytest -q -p no:cacheprovider --rootdir . tests/test_region.py tests/test_walks.py -k "$1" 2>&1 | grep -v "Warn\|flip =\|fabric" | tail -n 45
