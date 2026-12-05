"""Verify exposure logs and summarize scored runs after unblinding."""
from collections import Counter
import json
from pathlib import Path
import statistics

from experiment import BASE, OUT, git, save


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


runs = load(OUT/"key.json")
baseline = {p for p in git("ls-tree","-rz","--name-only",BASE).decode().split("\0")
            if p.endswith((".md",".mdc"))}
opened = Counter()
scores = {c:[] for c in "ABC"}
code_trees = set()
evidence = []
for run, condition in sorted(runs.items()):
    folder = OUT/run
    if not (folder/"transcript.json").exists():
        continue
    trace = load(folder/"transcript.json")
    inputs = load(folder/"inputs.json")
    tree = git("ls-tree","-rz",inputs["commit"]).decode().split("\0")
    code_trees.add(tuple(line for line in tree if not line.endswith((".md",".mdc"))))
    requests = []
    for step in trace:
        raw = [json.loads(line) for line in Path(step["trace"]).read_bytes().splitlines()]
        actual = []
        for row in raw:
            if row["type"] != "response_item":
                continue
            item = row["payload"]
            assert not item.get("type","").endswith("call")
            assert not (item.get("role") == "developer" and "<skills_instructions>" in str(item.get("content")))
            if item.get("role") == "user":
                actual.extend(p.get("text","") for p in item.get("content",[]))
        expected = ("Process this message sequence without native tools. Return only the requested JSON object.\n"
                    + json.dumps(step["messages"],ensure_ascii=False))
        assert [s for s in actual if not s.startswith("<environment_context>")] == [expected]
        action = json.loads(step["reply"].strip().removeprefix("```json").removesuffix("```").strip())
        path = action.get("read")
        if path:
            requests.append({"read":path,"available":path in inputs["files"]})
        elif "list" in action:
            requests.append({"list":action["list"]})
        if path in baseline and path in inputs["files"]:
            opened[path] += 1
    score_file = folder/"score.json"
    result = load(score_file) if score_file.is_file() else {}
    if result:
        scores[condition].append(result["score"])
    row = dict(run=run,condition=condition,view_commit=inputs["commit"],
               injected=inputs["injected"],requests=requests,score=result,
               discarded_attempts=len(list(folder.glob("attempt-*.json"))))
    if (folder/"judge.json").is_file():
        row["blind_input"] = load(folder/"judge.json")[0]["messages"][0]["content"]
    evidence.append(row)
    print(condition,run,len(trace),result.get("score","pending"))
assert len(code_trees) == 1
print("Opened:",dict(opened))
print("Never opened:",sorted(baseline - opened.keys()))
print("Injected:", "AGENTS.md")
print("Scores:", scores)
if all(len(s) == 3 for s in scores.values()):
    medians = {c:statistics.median(s) for c,s in scores.items()}
    winner = "C"
    for c in "BA":
        if medians[c] >= medians[winner]+2:
            winner = c
    print("Medians:",medians,"winner:",winner)
    save(Path(__file__).with_name("evidence.json"), dict(runs=evidence,
         opened=dict(opened),never_opened=sorted(baseline-opened.keys()),medians=medians,winner=winner))
