# run.sh TASK: one Codex run on TASK.md
S=/c/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/codex; W="C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad"
/c/Users/enoke/.vscode/extensions/openai.chatgpt-26.1209.22210-win32-x64/bin/windows-x86_64/codex.exe exec -s workspace-write --add-dir "$W" -C "C:/Users/enoke/Desktop/Program/GAME" -o "$W/codex/$1.out.txt" - < "$S/$1.md" > "$S/$1.log" 2>&1
echo "codex ended with $? at $(date +%H:%M)"; tail -c 1500 "$S/$1.log" | tail -8; echo ----; cat "$S/$1.out.txt" 2>/dev/null
