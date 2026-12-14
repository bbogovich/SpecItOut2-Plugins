#!/usr/bin/env python3
"""sio-delegate — give a self-contained task to the right model, so the session's quota lasts (P76).

    sio-delegate list                                  every function: what it does, who does it, and how
    sio-delegate which FUNCTION                        how to run it: in this session, as a subagent on a model,
                                                       or on another harness
    sio-delegate model AGENT                           the model to pass when spawning that agent (config `models`
                                                       override, else the agent's own default)
    sio-delegate run FUNCTION --prompt-file F [--input F …] [--issue N] [--requirements R,..]
                     [--background] [--timeout S] [--dry-run]
                                                       run it on an external harness (or `claude -p` when configured
                                                       headless); prints the run's state, or its id with --background
    sio-delegate status ID | wait ID [--timeout S] | answer ID --answer-file F | runs

Three ways a function is done (the `delegation` object in ~/.claude/specitout.json, keyed by function):

    null                                                the active session does it itself
    absent                                              the shipped default (summarize, commit-message: haiku;
                                                        docs-page, test-scaffold, review-lint: sonnet), else the session
    {"harness": "claude", "model": "sonnet"}            a SUBAGENT in this session on that model (Agent tool
                                                        `model` parameter, an alias): the result is the agent's report
    {"harness": "claude", "model": "…", "mode": "headless"}   `claude -p` in its own process (rarely needed)
    {"harness": "qwen" | "opencode", "model": "…"}      another harness, e.g. a local model through OpenCode

External runs follow one convention. Each run has a folder `.specitout/delegations/<id>/` (untracked):

    prompt.md      the task plus the contract below, written by sio-delegate
    result.md      written by the delegate: front matter `status: done|needs-input|failed` and `summary:`, then the result
    question.md    written by the delegate instead of guessing, when it needs a decision; then it stops
    answer.md      written by the instigator; `sio-delegate answer` resumes the delegate with it
    status.json    written only by sio-delegate: state queued|running|needs-input|done|failed, pid, harness, model,
                   session (for resume), started, finished, exit, tokens
    log.txt        the harness's stdout and stderr

Delegates run non-interactively (they cannot wait at a prompt): `claude -p --permission-prompts none` with read-only
tools plus write access to the run folder; Qwen Code and OpenCode by their configured commands. Completion: the
instigator runs `sio-delegate run …` with its host's background execution (Claude Code reports when a background
command exits), or `run --background` and later `wait ID`. A run ending in `needs-input` is answered by the
instigator — itself if the decision is within its authority, otherwise by asking the developer — and resumed with
`answer` (`--resume <session>` for Claude; the task replayed with the question and answer for stateless harnesses).
Every run appends a cost line (task `delegate:<function>`). Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cost  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FUNCTIONS = {
    # function: (what it does, the agent that does it as a subagent, access an external delegate gets)
    "research":       ("Answer one question from the vault, the specification and the web, with sources", "researcher", "read+web"),
    "test-analysis":  ("Analyse test results and failures: causes, flaky tests, missing cases, clauses left untested", "tester", "read"),
    "peer-review":    ("Second-model review of a change: challenge the assumptions behind it, not only the code", "challenger", "read"),
    "summarize":      ("Condense text (logs, diffs, pages) to what a step needs", "general-purpose", "read"),
    "triage":         ("First pass over new issues: duplicates, missing information, type", "issue-reviewer", "read"),
    "commit-message": ("Commit subject and body from a diff and its issue", "general-purpose", "read"),
    "changelog":      ("Release notes from change records and issues", "release-scribe", "read"),
    "docs-page":      ("Draft an implementation-site page from code and its requirement", "general-purpose", "read"),
    "test-scaffold":  ("Test skeletons from test cases (TC-n) for the implementer to complete", "general-purpose", "read"),
    "review-lint":    ("Mechanical review: style, naming, missing docs, obvious errors", "general-purpose", "read"),
    "vault-capture":  ("Draft a vault note from a finding", "vault-scribe", "read"),
    "translate":      ("Localize user-visible strings", "general-purpose", "read"),
    "health-scan":    ("Read `sio health` output and draft refactor issues", "general-purpose", "read"),
}
# Shipped delegates (R-PLUG-020 C7), used when `delegation` does not name the function; a configured null turns one off.
FN_DEFAULTS = {fn: {"harness": "claude", "model": m} for fn, m in (
    ("summarize", "haiku"), ("commit-message", "haiku"), ("docs-page", "sonnet"), ("test-scaffold", "sonnet"),
    ("review-lint", "sonnet"))}
DEFAULTS = {
    "claude": ["claude", "-p", "--model", "{model}", "--output-format", "json", "--permission-prompts", "none",
               "--allowedTools", "{allowed}"],
    "qwen": ["qwen", "-m", "{model}", "-p", "{prompt}"],
    "opencode": ["opencode", "run", "-m", "{model}", "{prompt}"],
}
RESUME = {"claude": ["claude", "-p", "--resume", "{session}", "--output-format", "json", "--permission-prompts", "none",
                     "--allowedTools", "{allowed}"]}
CONTRACT = """

---
## How to return your result (required)

You are running as a delegate of another agent, non-interactively: nobody can answer you during this run.
- Write your complete result to `{result}`, starting with front matter:
  `---` / `status: done` / `summary: <one line>` / `---`, then the result in Markdown.
- If you cannot finish without a decision that is not yours to make, do NOT guess: write the question, the options
  you see and what each implies to `{question}`, write `{result}` with `status: needs-input`, and stop.
- If you fail, write `{result}` with `status: failed` and what went wrong.
- Write nothing outside `{folder}`. Do not change code or documents; the instigating agent acts on your result.
"""
PEER = """
## Peer review stance
You are the second model on this work. Challenge it: list each assumption the author made (stated or implied),
whether the specification or the code supports it, and what breaks if it is wrong. Then the defects you find,
ranked, each with evidence (file:line or clause). Say plainly where you agree; do not invent problems.
"""


def conf() -> dict:
    return cost.config()


def who(fn: str):
    """The function's delegate and where it comes from: a key in `delegation` (null included) is `config`, an absent key
    takes the shipped default (`default`), else none (None)."""
    cfg = conf().get("delegation") or {}
    if fn in cfg:
        return cfg[fn], "config"
    if fn in FN_DEFAULTS:
        return dict(FN_DEFAULTS[fn]), "default"
    return None, None


def mode_of(d) -> str:
    if d is None:
        return "session"
    if d.get("harness") == "claude" and d.get("mode") != "headless":
        return "subagent"
    return "external"


def runs_dir() -> Path:
    return cost.find_root(Path.cwd()) / ".specitout" / "delegations"


def write_status(folder: Path, **kw) -> dict:
    p = folder / "status.json"
    st = json.loads(p.read_text()) if p.exists() else {}
    st.update(kw)
    p.write_text(json.dumps(st, indent=1) + "\n")
    return st


def read_result(folder: Path) -> dict:
    r = folder / "result.md"
    q = folder / "question.md"
    if not r.exists():
        return {"status": None, "question": str(q) if q.exists() else None}
    m = re.match(r"---\s*\n(.*?)\n---\s*\n?", r.read_text(), re.S)
    meta = {}
    for line in (m.group(1).splitlines() if m else []):
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return {"status": meta.get("status"), "summary": meta.get("summary"), "result": str(r),
            "question": str(q) if q.exists() else None}


def build_argv(d: dict, prompt: str, folder: Path, access: str, resume: str | None = None) -> tuple[list[str], str | None]:
    allowed = "Read Grep Glob" + (" WebSearch WebFetch" if "web" in access else "") + f" Write({folder}/**) Edit({folder}/**)"
    if resume and d["harness"] in RESUME:
        tmpl = RESUME[d["harness"]]
    else:
        tmpl = ((conf().get("harnesses") or {}).get(d["harness"]) or {}).get("command") or DEFAULTS[d["harness"]]
    uses_arg = any("{prompt}" in x for x in tmpl)
    argv = [x.replace("{model}", d.get("model") or "").replace("{prompt}", prompt).replace("{allowed}", allowed)
             .replace("{session}", resume or "") for x in tmpl]
    return argv, (None if uses_arg else prompt)


def execute(folder: Path, resume_prompt: str | None = None) -> dict:
    """Run (or resume) the delegate described by the folder's status.json; update the status; record the cost."""
    st = json.loads((folder / "status.json").read_text())
    d = {"harness": st["harness"], "model": st.get("model"), "mode": st.get("mode")}
    session = st.get("session") if resume_prompt and d["harness"] in RESUME else None
    prompt = (folder / "prompt.md").read_text()
    if resume_prompt:
        if session:
            prompt = resume_prompt
        else:                                  # a stateless harness: replay the task with the question and the answer
            prompt += ("\n\n## Your earlier question\n" + (folder / "question.md").read_text()
                       + "\n\n## The answer\n" + resume_prompt)
        (folder / "result.md").unlink(missing_ok=True)
        (folder / "question.md").unlink(missing_ok=True)
    argv, stdin = build_argv(d, prompt, folder, st.get("access", "read"), session)
    if not shutil.which(argv[0]):
        return write_status(folder, state="failed", error=f"{argv[0]} is not installed")
    t0 = time.time()
    write_status(folder, state="running", started=dt.datetime.now().isoformat(timespec="seconds"), pid=os.getpid())
    try:
        r = subprocess.run(argv, input=stdin, capture_output=True, text=True, timeout=st.get("timeout") or None)
        out, err, code = r.stdout, r.stderr, r.returncode
    except subprocess.TimeoutExpired as e:
        out, err, code = (e.stdout or "") if isinstance(e.stdout, str) else "", "timed out", 124
    with (folder / "log.txt").open("a") as f:
        f.write(out + ("\n--- stderr ---\n" + err if err else ""))
    tokens, sess = None, st.get("session")
    if d["harness"] == "claude":
        try:
            j = json.loads(out)
            sess = j.get("session_id") or sess
            u = j.get("usage") or {}
            tokens = {"input": u.get("input_tokens", 0), "output": u.get("output_tokens", 0),
                      "cache_read": u.get("cache_read_input_tokens", 0), "cache_write": u.get("cache_creation_input_tokens", 0),
                      "requests": j.get("num_turns") or 1}
            if not (folder / "result.md").exists() and j.get("result"):     # tolerate a delegate that answered inline
                (folder / "result.md").write_text("---\nstatus: done\nsummary: returned inline\n---\n\n" + str(j["result"]))
        except ValueError:
            pass
    res = read_result(folder)
    state = res["status"] if res["status"] in ("done", "needs-input", "failed") else ("failed" if code else "done")
    if state == "done" and not (folder / "result.md").exists():
        state, err = "failed", "the delegate wrote no result.md"
    row = {"date": dt.date.today().isoformat(), "session": sess, "harness": d["harness"], "issue": st.get("issue"),
           "requirements": st.get("requirements") or [], "task": f"delegate:{st['function']}", "model": d.get("model"),
           "tokens": tokens or {k: 0 for k in cost.KEYS}, "seconds": round(time.time() - t0, 1), "tokens_known": tokens is not None}
    out_p = cost.costs_path(cost.find_root(Path.cwd()))
    out_p.parent.mkdir(parents=True, exist_ok=True)
    with out_p.open("a") as f:
        f.write(json.dumps(row, separators=(",", ":")) + "\n")
    return write_status(folder, state=state, exit=code, session=sess, tokens=tokens,
                        finished=dt.datetime.now().isoformat(timespec="seconds"), error=(err or "")[-400:] or None)


def summary(folder: Path) -> dict:
    st = json.loads((folder / "status.json").read_text())
    res = read_result(folder)
    return {"id": folder.name, "state": st.get("state"), "function": st.get("function"), "harness": st.get("harness"),
            "model": st.get("model"), **{k: v for k, v in res.items() if v and k != "status"}, "error": st.get("error")}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="sio-delegate", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="op", required=True)
    sub.add_parser("list"); sub.add_parser("runs")
    s = sub.add_parser("which"); s.add_argument("function", choices=sorted(FUNCTIONS))
    s = sub.add_parser("model"); s.add_argument("agent")
    s = sub.add_parser("run"); s.add_argument("function", choices=sorted(FUNCTIONS)); s.add_argument("--prompt-file", required=True)
    s.add_argument("--input", action="append", default=[]); s.add_argument("--issue"); s.add_argument("--requirements")
    s.add_argument("--background", action="store_true"); s.add_argument("--timeout", type=int, default=1800)
    s.add_argument("--dry-run", action="store_true")
    s = sub.add_parser("status"); s.add_argument("id")
    s = sub.add_parser("wait"); s.add_argument("id"); s.add_argument("--timeout", type=int, default=1800)
    s = sub.add_parser("answer"); s.add_argument("id"); s.add_argument("--answer-file", required=True)
    s = sub.add_parser("_exec"); s.add_argument("id")
    a = ap.parse_args(argv)

    if a.op == "list":
        print(json.dumps({fn: {"does": v[0], "delegate": who(fn)[0], "how": mode_of(who(fn)[0]), "source": who(fn)[1]}
                          for fn, v in FUNCTIONS.items()}, indent=1))
        return 0
    if a.op == "model":
        override = (conf().get("models") or {}).get(a.agent)
        f = ROOT / "agents" / f"{a.agent}.md"
        m = re.search(r"^model:\s*(\S+)", f.read_text(), re.M) if f.exists() else None
        print(json.dumps({"agent": a.agent, "model": override or (m.group(1) if m else None),
                          "source": "config" if override else "agent default"}))
        return 0
    if a.op == "which":
        d, src = who(a.function)
        how = mode_of(d)
        out = {"function": a.function, "how": how, "delegate": d, "source": src}
        if how == "session":
            out["message"] = "not delegated: do it in this session"
        elif how == "subagent":
            out.update(agent=FUNCTIONS[a.function][1], model=d.get("model"),
                       message=f"spawn {FUNCTIONS[a.function][1]} with model {d.get('model')} (Agent tool `model` parameter)")
        else:
            out["message"] = "write a self-contained prompt file, then run `sio-delegate run` as a background command"
        print(json.dumps(out))
        return 0
    if a.op == "runs":
        rd = runs_dir()
        print(json.dumps([summary(f) for f in sorted(rd.iterdir()) if (f / "status.json").exists()] if rd.exists() else [], indent=1))
        return 0
    if a.op in ("status", "wait", "answer", "_exec"):
        folder = runs_dir() / a.id
        if not (folder / "status.json").exists():
            print(json.dumps({"error": f"no delegation run {a.id}"}))
            return 2
        if a.op == "_exec":
            execute(folder)
            return 0
        if a.op == "wait":
            end = time.time() + a.timeout
            while time.time() < end and json.loads((folder / "status.json").read_text()).get("state") in ("queued", "running"):
                time.sleep(2)
        if a.op == "answer":
            if json.loads((folder / "status.json").read_text()).get("state") != "needs-input":
                print(json.dumps({"error": f"run {a.id} is not waiting for input"}))
                return 2
            text = Path(a.answer_file).read_text()
            (folder / "answer.md").write_text(text)
            execute(folder, resume_prompt=text)
        s = summary(folder)
        print(json.dumps(s, indent=1))
        return 0 if s["state"] in ("done", "needs-input", "running", "queued") else 1

    d, _ = who(a.function)
    how = mode_of(d)
    if how != "external":
        print(json.dumps({"function": a.function, "how": how, "delegate": d,
                          "message": "not an external delegation: " + ("do it in this session" if how == "session"
                                     else f"spawn {FUNCTIONS[a.function][1]} with model {d.get('model')}")}))
        return 0
    if d.get("harness") not in DEFAULTS:
        print(json.dumps({"error": f"unknown harness {d.get('harness')!r}; use claude, qwen or opencode"}))
        return 2
    rid = dt.datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + a.function
    folder = runs_dir() / rid
    task = Path(a.prompt_file).read_text()
    for f in a.input:
        task += f"\n\n--- {f} ---\n" + Path(f).read_text()
    if a.function == "peer-review":
        task += PEER
    prompt = task + CONTRACT.format(result=folder / "result.md", question=folder / "question.md", folder=folder)
    if a.dry_run:
        argv2, stdin = build_argv(d, prompt, folder, FUNCTIONS[a.function][2])
        print(json.dumps({"id": rid, "folder": str(folder), "command": [x if len(x) < 120 else x[:117] + "…" for x in argv2],
                          "stdin": bool(stdin), "prompt_chars": len(prompt)}, indent=1))
        return 0
    folder.mkdir(parents=True, exist_ok=True)
    gi = runs_dir().parent / ".gitignore"
    if not gi.exists() or "delegations/" not in gi.read_text():
        with gi.open("a") as f:
            f.write("delegations/\n")
    (folder / "prompt.md").write_text(prompt)
    write_status(folder, state="queued", function=a.function, harness=d["harness"], model=d.get("model"), mode=d.get("mode"),
                 access=FUNCTIONS[a.function][2], issue=a.issue, timeout=a.timeout,
                 requirements=[x for x in (a.requirements or "").split(",") if x])
    if a.background:
        p = subprocess.Popen([sys.executable, __file__, "_exec", rid], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        write_status(folder, pid=p.pid)
        print(json.dumps({"id": rid, "state": "queued", "folder": str(folder), "next": f"sio-delegate wait {rid}"}))
        return 0
    execute(folder)
    s = summary(folder)
    print(json.dumps(s, indent=1))
    return 0 if s["state"] in ("done", "needs-input") else 1


if __name__ == "__main__":
    sys.exit(main())
