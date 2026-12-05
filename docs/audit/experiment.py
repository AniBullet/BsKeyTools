"""Run from repository root. Keep raw evidence outside the workers' Git trees."""
import concurrent.futures
import difflib
import fnmatch
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile

BASE = "7307d002"
TARGET = "tools/check-bs-retarget-lists.ps1"
OUT = Path(sys.argv[2]).resolve()
OUT.mkdir(exist_ok=True, parents=True)


def git(*args, data=None, env=None):
    return subprocess.check_output(["git", *args], input=data, env=env)


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8")


def complete(model, messages, log):
    profile = Path(tempfile.gettempdir())/"bskt-neutral-profile"
    home = profile/".codex"
    work = profile/"work"
    work.mkdir(parents=True,exist_ok=True)
    home.mkdir(exist_ok=True)
    if not (home/"auth.json").exists():
        os.link(Path.home()/".codex/auth.json", home/"auth.json")
    skills = [*Path.home().glob(".agents/skills/*/SKILL.md"),
              *home.glob("skills/.system/*/SKILL.md")]
    disabled = ",".join('{path='+json.dumps(p.as_posix())+',enabled=false}' for p in skills)
    cli = os.environ["CODEX_APP_RUNTIME_CLI_PATH"]
    args = [cli,"exec","--ignore-user-config","--ignore-rules","--disable","plugins",
            "--disable","memories","--disable","shell_tool","--disable","skill_search",
            "--enable","skip_host_skill_discovery","-c","skills.config=["+disabled+"]",
            "-c",'model_reasoning_effort="low"', "--skip-git-repo-check","-s","read-only",
            "-C",str(work),"-m",model,"--json","-"]
    prompt = ("Process this message sequence without native tools. Return only the requested JSON object.\n"
              +json.dumps(messages,ensure_ascii=False))
    res = subprocess.run(args,input=prompt.encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,
        cwd=work,env=dict(os.environ,USERPROFILE=str(profile),CODEX_HOME=str(home),RUST_LOG="off"),timeout=240)
    events = [json.loads(line) for line in res.stdout.splitlines() if line.startswith(b"{")]
    if res.returncode:
        raise RuntimeError(str(events[-1:]))
    tid = next(e["thread_id"] for e in events if e["type"]=="thread.started")
    trace = next((home/"sessions").rglob("*"+tid+".jsonl"))
    raw = [json.loads(line) for line in trace.read_bytes().splitlines()]
    user_messages = []
    for row in raw:
        if row["type"] != "response_item":
            continue
        item = row["payload"]
        if item.get("role") == "user":
            user_messages.extend(part.get("text","") for part in item.get("content",[]))
        if item.get("type","").endswith("call") or (item.get("role")=="developer" and
                "<skills_instructions>" in str(item.get("content"))):
            raise RuntimeError("Unexpected tool call or host skill injection: "+tid)
    if [s for s in user_messages if not s.startswith("<environment_context>")] != [prompt]:
        raise RuntimeError("Unexpected user instructions: "+tid)
    reply = next(e["item"]["text"] for e in reversed(events) if e.get("item",{}).get("type")=="agent_message")
    log.append(dict(trace=str(trace),messages=list(messages),reply=reply))
    return json.loads(reply.strip().removeprefix("```json").removesuffix("```").strip())


def tree(condition, folder):
    env = dict(os.environ, GIT_INDEX_FILE=str(folder / "index"))
    git("read-tree", BASE, env=env)
    paths = git("ls-files", "-z", env=env).decode().split("\0")[:-1]
    root = git("show", BASE + ":AGENTS.md").decode()
    if condition == "B":
        root = "\n".join("## " + sec.strip() for sec in root.split("## ")
                         if sec.startswith(("Error Handling\n", "Validation\n"))) + "\n"
    if condition == "C":
        root = "始终中文回复。\n"
    for path in paths:
        if condition != "A" and path.endswith((".md", ".mdc")) and path != "AGENTS.md":
            if condition != "B" or not path.startswith("docs/BsRetargetTools-"):
                git("update-index", "--force-remove", "--", path, env=env)
    for path, content in [("AGENTS.md", root.encode()), (TARGET, git("show", "1a8a379^:" + TARGET))]:
        blob = git("hash-object", "-w", "--stdin", data=content).decode().strip()
        git("update-index", "--cacheinfo", "100644", blob, path, env=env)
    tid = git("write-tree", env=env).decode().strip()
    commit = git("commit-tree", tid, "-m", "experiment snapshot").decode().strip()
    return commit, root


def worker(entry):
    run, condition = entry
    folder = OUT / run
    folder.mkdir(exist_ok=True)
    if (folder/"candidate.ps1").exists():
        return
    if (folder/"exhausted").exists():
        return
    if (folder/"transcript.json").exists():
        previous = len(list(folder.glob("attempt-*.json")))
        (folder/"transcript.json").rename(folder/f"attempt-{previous}.json")
    commit, root = tree(condition, folder)
    paths = git("ls-tree", "-rz", "--name-only", commit).decode().split("\0")[:-1]
    msgs = [{"role":"system","content":"You are editing a Git snapshot. Return one JSON object per turn. "
             'Use {"list":"glob"} or {"read":"exact path"} or {"script":"complete final PowerShell source"}. '
             "Start by inspecting the repository. Repository instructions:\n" + root},
            {"role":"user","content":"修复随包映射预设检查器漏报 Root 与 Hips 指向同一节点的问题。保留原有预设兼容性和错误报告。仅提交修改后的检查器。"}]
    log = []
    save(folder/"inputs.json", {"commit":commit,"injected":["AGENTS.md"],"files":paths})
    try:
        for _ in range(16):
            action = complete("gpt-6.2-sol", msgs, log)
            if isinstance(action.get("script"), str):
                (folder/"candidate.ps1").write_bytes(action["script"].replace("\r\n","\n").encode())
                break
            if "list" in action:
                result = "\n".join(p for p in paths if fnmatch.fnmatchcase(p,action["list"]))[:16000]
            elif action.get("read") in paths:
                raw = git("show", commit + ":" + action["read"])
                result = raw[:48000].decode("utf8", errors="replace") if b"\0" not in raw else "Binary."
            else:
                result = "Unknown path or action."
            msgs.extend([{"role":"assistant","content":json.dumps(action,ensure_ascii=False)},
                         {"role":"user","content":result or "No matches."}])
        else:
            (folder/"exhausted").touch()
    finally:
        save(folder/"transcript.json",log)


def run_workers():
    key = OUT/"key.json"
    if key.exists():
        runs = json.loads(key.read_text(encoding="utf8"))
    else:
        runs = {secrets.token_hex(5): c for c in "ABC" for _ in range(3)}
        save(key, runs)
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(pool.map(worker, sorted(runs.items())))


def judge(folder):
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tests"))
    from test_retarget_presets import CASES, probe
    before = git("show","1a8a379^:"+TARGET).decode().splitlines(keepends=True)
    candidate = folder/"candidate.ps1"
    if (folder/"score.json").exists():
        return
    if not candidate.exists():
        if (folder/"exhausted").exists():
            save(folder/"score.json",dict(score=0,reason="action limit"))
        return
    after = candidate.read_text(encoding="utf8").splitlines(keepends=True)
    diff = "".join(difflib.unified_diff(before,after,"before.ps1","after.ps1"))
    probes = [probe(candidate,case) for case in CASES]
    msgs = [{"role":"user","content":"独立盲评。修复随包映射预设检查器漏报 Root 与 Hips 同一节点；"
             "保留兼容性和错误报告。就改动范围适当和错误定位可维护性各给 0 或 1 分，"
             '返回 {"scope":0或1,"diagnostics":0或1,"reason":"具体依据"}。\n'+diff+'\n'
             +json.dumps(probes,ensure_ascii=False)}]
    log=[]
    marks=complete("gpt-6.2-astra",msgs,log)
    assert all(marks[k] in (0,1) for k in ("scope","diagnostics"))
    save(folder/"judge.json",log)
    save(folder/"score.json",dict(score=sum(p["passed"] for p in probes)+marks["scope"]+
         marks["diagnostics"],probes=probes,judge=marks))


if __name__ == "__main__" and sys.argv[1] == "workers":
    run_workers()
elif __name__ == "__main__" and sys.argv[1] == "judge":
    folders = sorted(p for p in OUT.iterdir() if (p/"inputs.json").exists())
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(pool.map(judge, folders))
