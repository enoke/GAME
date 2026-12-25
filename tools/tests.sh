#!/bin/bash
# tests.sh [GROUP...]: all tests in four independent groups, two at a time (nthu nycu land other), about eight minutes. Results in shots/tests/GROUP.log.
# Through the queue: bash tools/check.sh bash tools/tests.sh
cd "$(dirname "$0")/.."; L=shots/tests; mkdir -p $L; export PYTHONPATH=$PWD; PY=/c/Users/enoke/Desktop/Program/GAME/.venv/Scripts/python.exe
declare -A G=( [nthu]="landmark_nthu landmark_qingjiao_path region scenes stops lettering slopes plots" [nycu]="landmark_nycu walks buildings walls bridges mesh" [land]="ground planting indoors water lakes relief terrain elevation_japan elevation_taiwan elevation_italy" )
known=" ${G[nthu]} ${G[nycu]} ${G[land]} "; for f in tests/test_*.py; do n=${f#tests/test_}; n=${n%.py}; [[ "$known" == *" $n "* ]] || G[other]+=" $n"; done
one() { local f="" t; for t in ${G[$1]}; do f="$f tests/test_$t.py"; done; $PY -B -W ignore -X utf8 -m pytest -q -p no:cacheprovider --durations=3 $f > $L/$1.log 2>&1; echo "$1: $(grep -E 'passed|failed|error' $L/$1.log | tail -1)"; grep -E '^(FAILED|ERROR)' $L/$1.log | cut -c1-220; }
set -- ${@:-nthu nycu land other}
( [ -n "$1" ] && one $1; [ -n "$4" ] && one $4 ) & ( [ -n "$2" ] && one $2; [ -n "$3" ] && one $3 ) & wait
