#!/bin/bash
# build.sh <place>...: rebuilds each place, holding the shared lock only while it works.
# A scene that was made from coordinates (AT=lat,lon the first time) is built at the same coordinates again.
cd "/c/Users/enoke/Desktop/Program/GAME"; export PYTHONIOENCODING=utf8
for place in "$@"; do
  for i in $(seq 1 1200); do mkdir data/.build-lock 2>/dev/null && break; sleep 0.5; [ $i = 1200 ] && { echo "no lock in 10 minutes"; exit 3; }; done
  trap 'rmdir data/.build-lock 2>/dev/null' EXIT
  at=${AT:-$(./.venv/Scripts/python.exe -c "import json,sys
try:
    scene = json.load(open('data/scenes/' + sys.argv[1] + '/scene.json', encoding='utf-8'))
    print(f\"{scene['lat']},{scene['lon']}\" if scene['label'] == scene['name'] else '')
except (OSError, KeyError): pass" "$place")}
  t=$SECONDS; ./.venv/Scripts/python.exe -m worldgen build "$place" ${at:+--at "$at"} 2>&1 | tail -${LINES_OUT:-4}; echo "== $place $((SECONDS-t)) s"
  rmdir data/.build-lock; trap - EXIT; sleep 1
done
