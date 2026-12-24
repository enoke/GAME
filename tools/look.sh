#!/bin/bash
# look.sh REGION OUT name,lat,lon[,hour]...: pictures along the streets closest to these spots, and all of them on one sheet.
cd "/c/Users/enoke/Desktop/Program/GAME"; region=$1; out=$2; shift 2
export EXTRA="$(./.venv/Scripts/python.exe -X utf8 tools/streetspots.py "$region" "$@" | tail -1)"
bash tools/game.sh "$region" look "$out" $IMPORT | grep -v "  ok"
files=(); for spot in "$@"; do files+=("$out/${spot%%,*}.png"); done
./.venv/Scripts/python.exe tools/sheet.py "$out/sheet.jpg" "${files[@]}"
