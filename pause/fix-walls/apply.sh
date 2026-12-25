# apply.sh [go]: put round three of the houses (code/) into the project. Without "go" it only says what would happen.
# fix-ground goes first (courts.py with ramps(), terrain.py, walks.py, plots.py, package.py). Base: commit 73bc091.
cd "$(dirname "$0")/../.."; D=pause/fix-walls; BASE=73bc091; bad=0; T=$(mktemp -d)
grep -q "^def ramps" worldgen/landmarks/nthu/courts.py || { echo "courts.py of fix-ground (ramps) is not in yet: it goes first"; bad=1; }
for f in $(cd $D/code; find . -type f | sed 's|^\./||'); do
  mkdir -p $T/$(dirname $f); tr -d '\r' < $D/code/$f > $T/mine
  if git cat-file -e $BASE:$f 2>/dev/null; then
    git show $BASE:$f | tr -d '\r' > $T/base; tr -d '\r' < $f > $T/now
    diff3 -m $T/mine $T/base $T/now > $T/$f || { echo "somebody changed the same lines: $f"; bad=1; }
    cmp -s $T/base $T/now || echo "changed since $BASE, merged: $f"
  else
    [ -e $f ] && ! cmp -s $T/mine <(tr -d '\r' < $f) && { echo "there already and different: $f"; bad=1; }
    cp $T/mine $T/$f
  fi
done
[ $bad = 1 ] && { rm -r $T; exit 1; }; echo "everything fits"; [ "$1" = go ] || { rm -r $T; exit 0; }
for f in $(cd $D/code; find . -type f | sed 's|^\./||'); do cp $T/$f $f; done; rm -r $T; echo "round three of the houses is in"
