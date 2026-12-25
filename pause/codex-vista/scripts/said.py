import json,sys
from pathlib import Path
rows=Path(r"C:\Users\enoke\.claude\projects\c--Users-enoke-Desktop-Program-GAME\e89a7457-a2ac-42a7-8186-fd7a4b8390a7\subagents\agent-a82bff9745750eec3.jsonl").read_text(encoding="utf8").splitlines()
out=[]
for r in rows[-260:]:
    try:d=json.loads(r)
    except Exception:continue
    m=d.get("message") or {}
    if m.get("role")!="assistant":continue
    for c in m.get("content",[]):
        if c.get("type")=="text":out.append((d.get("timestamp","                   ")[11:19],"T",c["text"][:700]))
        if c.get("type")=="tool_use":out.append((d.get("timestamp","                   ")[11:19],"U",json.dumps(c["input"],ensure_ascii=False)[:500]))
for o in out[-14:]:print(*o);print()
