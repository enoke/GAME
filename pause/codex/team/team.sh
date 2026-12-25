#!/bin/bash
# team.sh N [EFFORT]: agent N of six. The first time it gets common.md and part N; later the same session goes on. Sandbox as always: it may write only in the project and in the scratch folder.
S=/c/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/codex; W="C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad"; P="C:/Users/enoke/Desktop/Program/GAME"; N=$1; T=$S/team; E=${2:-high}
C=/c/Users/enoke/.vscode/extensions/openai.chatgpt-26.1209.22210-win32-x64/bin/windows-x86_64/codex.exe; LOG=$T/agent$N.$(date +%m%d_%H%M).log; echo "agent $N begins $(date +%H:%M)"
if [ -s $T/agent$N.id ]; then
  echo "Go on with your part. Your quota is back. Read the end of P/pause/codex/team/progress_$N.md and any letter_to_$N.md first; the state of files and queues may have changed. ${MESSAGE}" | $C exec resume -c model_reasoning_effort=$E -c sandbox_mode=workspace-write -c "sandbox_workspace_write.writable_roots=[\"$W\"]" -o "$W/codex/team/agent$N.out.txt" "$(cat $T/agent$N.id)" - > $LOG 2>&1
else
  cat $T/common.md $T/part$N.md | $C exec -s workspace-write --add-dir "$W" -c model_reasoning_effort=$E -C "$P" -o "$W/codex/team/agent$N.out.txt" - > $LOG 2>&1
fi
X=$?; [ -s $T/agent$N.id ] || grep -m1 -aoE "session id: [0-9a-f-]+" $LOG | cut -d' ' -f3 > $T/agent$N.id
echo "agent $N ended with $X at $(date +%H:%M)"; grep -aE "usage limit|try again at" $LOG | tail -1 | cut -c1-300; tail -4 "$P/pause/codex/team/progress_$N.md" 2>/dev/null | cut -c1-400; echo ----; head -c 1500 $T/agent$N.out.txt 2>/dev/null
