"""Detect forward references to functions declared directly in rolBsRetarget."""
import re
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1]/"_BsKeyTools/Scripts/BulletScripts/BsRetargetTools.ms"
TOKENS = re.compile(r'/\*[\s\S]*?\*/|--[^\n]*|@"(?:[^"]|"")*"|"(?:\\.|[^"\\])*"'
                    r"|'(?:\\.|[^'\\])*'|[A-Za-z_]\w*|[().#]", re.DOTALL)


def forward_calls(text):
    depth = 0
    previous = ""
    started = False
    declarations = {}
    uses = []
    for match in TOKENS.finditer(text):
        token = match[0].lower()
        if token.startswith(("--","/*")):
            continue
        if not started:
            started = previous == "rollout" and token == "rolbsretarget"
        elif token == "(":
            depth += 1
        elif token == ")":
            depth -= 1
            if depth == 0:
                break
        elif depth == 1 and previous in {"fn","function"}:
            declarations[token] = match.start()
        elif depth and token.isidentifier() and previous not in {".","#","global","local"}:
            uses.append((token,match.start()))
        previous = token
    if not declarations:
        raise ValueError("rolBsRetarget has no function declarations")
    return [(name,text.count("\n",0,pos)+1) for name,pos in uses if pos < declarations.get(name,-1)]


if __name__ == "__main__":
    problems = forward_calls(SCRIPT.read_text(encoding="utf8"))
    for name,line in problems:
        print(f"{SCRIPT.name}:{line}: {name} used before declaration")
    raise SystemExit(bool(problems))
