#!/bin/bash
# Run from Git Bash. Only --render uses the graphics card.
set -eo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD"
S=${STAGE3_SCRATCH:-/c/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad}
PY=(.venv/Scripts/python.exe -X utf8 -B)
case "${1:---plan}" in
  --plan) exec "${PY[@]}" tools/stage3.py "$(cygpath -m "$S")" ;;
  --render) grep -Eq '^[[:space:]]*GO[[:space:]]*$' pause/codex/team/letter_to_6.md || { echo "Waiting for GO"; exit 1; } ;;
  *) echo "Usage: bash tools/stage3.sh [--plan|--render]" >&2; exit 2 ;;
esac
out="shots/stage3/$(date +%Y%m%d-%H%M%S)-$$"
mkdir "$out"
echo "$out"
"${PY[@]}" tools/stage3.py "$(cygpath -m "$S")" "$out"
small_game() (
  set +e
  . tools/queue.sh
  take godot || exit 1
  trap 'give godot' EXIT
  "$@"
)
i=0
while IFS=$'\t' read -r scene task views; do
  i=$((i+1))
  option=at
  if [[ $task == inside ]]; then option=inside; fi
  run=(small_game)
  if [[ $scene == 新竹 || $scene == 清華大學與交通大學 ]]; then run=(bash "$S/big.sh"); fi
  log="$out/$i.log"
  echo "$i $scene $task"
  "${run[@]}" timeout 500 tools/godot/Godot_v4.8-stable_win64_console.exe \
    --path godot --resolution 1600x900 -- --automatic "--scene=$scene" "--tasks=$task" \
    "--out=$(cygpath -m "$out")" --clean --quality=2 --frames=64 "--$option=$views" \
    </dev/null >"$log" 2>&1 || { echo "See $log"; exit 1; }
  grep -q 'RESULT OK' "$log"
  if grep -Eq 'SHADER ERROR|SCRIPT ERROR' "$log"; then echo "See $log"; exit 1; fi
done < "$out/jobs"
while read -r group names; do
  files=()
  for name in $names; do
    file="$out/$name.jpg"
    test -s "$file" || { echo "Missing $file"; exit 1; }
    files+=("$file")
  done
  "${PY[@]}" "$(cygpath -m "$S/grid.py")" "$out/$group.jpg" 600 "${files[@]}"
done < "$out/sheets"
echo "Complete: $out"
