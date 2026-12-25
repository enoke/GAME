"""merge.py TARGET NEW BEFORE: put the functions and classes of NEW into TARGET; those it knows are replaced, others go before the line that starts with BEFORE."""
import ast, sys
from pathlib import Path
def parts(text):
    lines, out = text.split("\n"), {}
    for n in ast.parse(text).body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            a = min([n.lineno, *(d.lineno for d in n.decorator_list)]) - 1
            out[n.name] = (a, n.end_lineno, "\n".join(lines[a:n.end_lineno]))
    return out
target, new, before = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
text = target.read_text("utf-8"); fresh = parts(new.read_text("utf-8")); old = parts(text)
lines = text.split("\n")
for name in sorted((n for n in fresh if n in old), key=lambda n: -old[n][0]):
    a, b, _ = old[name]
    lines[a:b] = fresh[name][2].split("\n")
extra = [fresh[n][2] for n in fresh if n not in old]
if extra:
    k = next(i for i, l in enumerate(lines) if l.startswith(before))
    lines[k:k] = "\n\n\n".join(extra).split("\n") + ["", ""]
target.write_text("\n".join(lines), "utf-8", newline="\n")
print("replaced", [n for n in fresh if n in old], "added", [n for n in fresh if n not in old])
