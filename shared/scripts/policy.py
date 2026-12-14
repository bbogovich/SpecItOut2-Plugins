#!/usr/bin/env python3
"""SpecItOut policy guard: policies are loaded on demand, once per context, and enforced.

A policy document enters a context only when that context meets a case that needs it:
a skill or agent asks for it at the step that needs it, or the guard stops a command or
an edit the policy governs and asks for it first. A session that never meets the case
never pays for the text.

    sio-policy need TOPIC... [--session S [--agent A]]
                                print the policies; with --session it records them and skips
                                ones this context already has (hosts without a post-tool hook).
                                The name `profiles` stands for the manifest's implementation profiles.
    sio-policy show TOPIC...    the same; used by agents at start, always prints
    sio-policy guard (--bash CMD | --edit PATH) --session S [--agent A] [--cwd DIR]
                                host-neutral pre-tool check: {"decision", "reason"}; exit 0 allow, 3 deny
    sio-policy record --bash CMD --session S [--agent A]
                                host-neutral post-tool: after a completed `sio-policy need`, mark its topics
    sio-policy start [--session S] [--source startup|clear|compact] [--cwd DIR]
                                host-neutral session-start context, plain text
    policy.py list              topics, one line each
    policy.py audit             plugin self-check: registry, files, references, single homes
    policy.py hook EVENT        Claude Code hook entry point (session-start | pre-tool | post-tool | stop)

How the guard knows what a context holds: hooks receive session_id (and agent_id inside a
subagent) on stdin. post-tool records a marker when a `sio-policy need|show` command succeeds;
pre-tool denies a governed command or edit whose topics have no marker, with the exact
command to run, and denies a repeated `need` for topics already present. Markers are keyed
by session and agent, so a subagent never inherits its parent's policies. They are cleared when a
session is cleared (all of them) or compacted (main's), because the text may no longer be in context; a
subagent's marks older than the newest compact_boundary record in its transcript do not count. Only a
simple command that is itself a policy load is exempt from the guard and marks.

Hard rules (not policy loading — refusals): generated Tier B files, change history files,
and Tier A item files outside a draft are never edited directly.

Standard library only. Never fails a session: any internal error allows the call.
"""
from __future__ import annotations

import datetime as dt
import json
import mmap
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # the plugin root
POL = ROOT / "policies"
REG = json.loads((POL / "registry.json").read_text())
TOPICS: dict = REG["topics"]
NEED_RE = re.compile(r"policy(?:\.py)?\s+(need|show)\s+([\w\s-]+)")
# A simple command that is itself a policy load: after `VAR=value` assignments and a folder prefix.
LOAD_RE = re.compile(r"""^\s*(?:\w+=(?:"[^"]*"|'[^']*'|\S*)\s+)*(?:python3?\s+)?(?:\S*/)?(?:\w+-)?policy(?:\.py)?\s+(need|show)\b(.*)$""", re.S)
CODE_RE = re.compile(r"```.*?```|`[^`\n]+`", re.S)
PRELUDE_RE = re.compile(r"^\s*(?:export\b|cd\b|set\b|\w+=\S*\s*$|:\s*$|true\s*$)")
PRIMARY = {"requirement.md", "element.md", "entity.md", "decision.md", "design.md", "view.md"}
HISTORY = re.compile(r"(^|/)(base\.md|CR-\d+\.md)$")


# ---------------------------------------------------------------------------
# Printing policies
# ---------------------------------------------------------------------------

def expand(names: list[str], cwd: str | None = None) -> list[str]:
    """`profiles` stands for the implementation profiles of the project's manifest (none when it names none)."""
    out: list[str] = []
    for n in names:
        if n == "profiles":
            proj = project_root(cwd or os.getcwd())
            out += [t for t in (project_profiles(proj) if proj else []) if t in TOPICS]
        else:
            out.append(n)
    return list(dict.fromkeys(out))


def print_topics(names: list[str]) -> int:
    bad = [n for n in names if n not in TOPICS]
    if bad:
        print(f"unknown policy topic(s): {', '.join(bad)}. Known: {', '.join(sorted(TOPICS))}", file=sys.stderr)
        return 2
    for n in dict.fromkeys(names):
        text = (POL / TOPICS[n]["file"]).read_text().strip()
        print(f"[POLICY {n}]\n{text}\n[/POLICY {n}]\n")
    return 0


# ---------------------------------------------------------------------------
# Markers: which policies each context holds
# ---------------------------------------------------------------------------

def store() -> Path:
    base = (os.environ.get("SPECITOUT_DATA") or os.environ.get("CLAUDE_PLUGIN_DATA")
            or str(Path.home() / ".cache" / "specitout"))
    return Path(base) / "policy-sessions"


def ctx_dir(ev: dict) -> Path:
    return store() / str(ev.get("session_id") or "nosession") / str(ev.get("agent_id") or "main")


def compact_cut(ev: dict) -> float | None:
    """When the newest compact_boundary record of this subagent's transcript was written (epoch seconds), else None.
    The bytes are searched from the end and only a line that parses as such a record counts: the marker text can
    also occur inside quoted tool output, and transcripts reach 100 MB."""
    agent, tp = ev.get("agent_id"), ev.get("transcript_path")
    if not agent or not tp:
        return None
    t = Path(tp)
    sub = t.with_suffix("") / "subagents" / f"agent-{agent}.jsonl"
    f = sub if sub.exists() else (t if t.name == f"agent-{agent}.jsonl" and t.exists() else None)
    if f is None or f.stat().st_size == 0:
        return None
    with open(f, "rb") as fh, mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ) as mm:
        end = len(mm)
        while True:
            pos = mm.rfind(b"compact_boundary", 0, end)
            if pos < 0:
                return None
            a, b = mm.rfind(b"\n", 0, pos) + 1, mm.find(b"\n", pos)
            try:
                rec = json.loads(mm[a:len(mm) if b < 0 else b])
                if rec.get("type") == "system" and rec.get("subtype") == "compact_boundary":
                    return dt.datetime.fromisoformat(str(rec["timestamp"]).replace("Z", "+00:00")).timestamp()
            except (ValueError, KeyError, TypeError, AttributeError):
                pass
            end = pos


def loaded(ev: dict) -> set[str]:
    """The topics this context holds: its marks, less a subagent's marks older than its last compaction."""
    d = ctx_dir(ev)
    marks = {p.name: p.stat().st_mtime for p in d.iterdir()} if d.exists() else {}
    if marks and ev.get("agent_id"):
        try:
            cut = compact_cut(ev)
        except Exception:                              # an unreadable transcript leaves the marks valid
            cut = None
        if cut:
            marks = {n: t for n, t in marks.items() if t >= cut}
    return set(marks)


def mark(ev: dict, names: list[str]) -> None:
    d = ctx_dir(ev)
    d.mkdir(parents=True, exist_ok=True)
    for n in names:
        if n in TOPICS:
            (d / n).touch()


# ---------------------------------------------------------------------------
# Project context
# ---------------------------------------------------------------------------

def project_root(cwd: str) -> Path | None:
    p = Path(cwd or ".").resolve()
    for d in [p, *p.parents]:
        if (d / ".specitout" / "sdd.json").exists() or (d / ".specitout/docs.json").exists():
            return d
    return None


def generated_prefixes(proj: Path) -> list[str]:
    out = []
    tt = proj / ".specitout/docs.json"
    if tt.exists():
        try:
            cfg = json.loads(tt.read_text())
            base = cfg.get("docs", "docs").rstrip("/")
            for t in cfg.get("tiers", {}).values():
                out.append(f"{base}/{t.get('docs_prefix', '')}".rstrip("/") + "/")
        except Exception:
            out.append("docs/")
    return out


def item_folder(path: Path, proj: Path) -> Path | None:
    """The item folder a path belongs to (a draft's files belong to the item above `.draft/`)."""
    for d in path.parents:
        if d == proj or proj not in d.parents:
            return None
        if d.name != ".draft" and any((d / f).exists() for f in PRIMARY):
            return d
    return None


def is_pending_new(folder: Path) -> bool:
    for f in PRIMARY:
        p = folder / f
        if p.exists():
            head = p.read_text()[:600]
            return "version: pending" in head and re.search(r"^rev: 0$", head, re.M) is not None
    return False


# ---------------------------------------------------------------------------
# Hook handlers
# ---------------------------------------------------------------------------

LEDGER = re.compile(r"(^|/)ledger/R-[\w-]+\.md$|(^|/)requirements-status\.md$")

# Each host names its tools differently; the guard decides on Claude Code's names.
TOOL_ALIASES = {"run_shell_command": "Bash", "shell": "Bash", "bash": "Bash",          # Qwen Code, OpenCode
                "write_file": "Write", "write": "Write", "replace": "Edit", "edit": "Edit",
                "patch": "Edit", "multiedit": "MultiEdit"}
PATH_KEYS = ("file_path", "notebook_path", "filePath", "path", "absolute_path")


def normalize(ev: dict) -> dict:
    """The event with its tool renamed to Claude Code's name and its path under `file_path`."""
    tool = ev.get("tool_name", "")
    inp = dict(ev.get("tool_input") or {})
    fp = next((inp[k] for k in PATH_KEYS if inp.get(k)), None)
    if fp:
        inp["file_path"] = fp
    return {**ev, "tool_name": TOOL_ALIASES.get(tool, tool), "tool_input": inp}


PROFILE_DIRS = {".specitout", ".claude", "docs", "spec", "definition", "site"}


def profile_exempt(rel: str, proj: Path) -> bool:
    """Files that are not an implementation's source: project housekeeping, documents, the folder of any tier of
    `.specitout/docs.json`, and top-level Markdown files."""
    if "/" not in rel:
        return rel.endswith(".md")
    dirs = set(PROFILE_DIRS)
    try:
        for name, t in (json.loads((proj / ".specitout" / "docs.json").read_text()).get("tiers") or {}).items():
            dirs.add(str(t.get("source") or name).strip("/").split("/")[0])
    except (OSError, ValueError, AttributeError):
        pass
    return rel.split("/")[0] in dirs


def simple_commands(cmd: str) -> list[str]:
    """The simple commands of a shell command line: split at an unquoted `;`, `&`, `|`, newline or parenthesis."""
    out, cur, q, i = [], [], None, 0
    while i < len(cmd):
        c = cmd[i]
        if q:
            if c == "\\" and q == '"' and i + 1 < len(cmd):
                cur.append(c); i += 1; c = cmd[i]
            elif c == q:
                q = None
        elif c == "\\" and i + 1 < len(cmd):
            cur.append(c); i += 1; c = cmd[i]
        elif c in "'\"":
            q = c
        elif c in ";&|\n()":
            out.append("".join(cur)); cur = []; i += 1
            continue
        cur.append(c); i += 1
    out.append("".join(cur))
    return [x for x in out if x.strip()]


def policy_loads(cmd: str, cwd: str | None = None) -> tuple[list[tuple[str, list[str]]], list[str]]:
    """The simple commands of a line that are themselves `policy need|show …` as (verb, registered topics), and the
    rest of the simple commands. Only these are exempt from the guard, and only these mark."""
    loads, rest = [], []
    for sc in simple_commands(cmd):
        m = LOAD_RE.match(sc)
        if not m:
            rest.append(sc)
            continue
        args, skip, names = m.group(2).split(), False, []
        for a in args:
            if skip:
                skip = False
            elif a in ("--session", "--agent"):
                skip = True
            elif not a.startswith("-"):
                names.append(a)
        loads.append((m.group(1), expand([n for n in names if n in TOPICS or n == "profiles"], cwd)))
    return loads, rest


def project_profiles(proj: Path) -> list[str]:
    """The policy topics an implementation project's manifest names for its source (impl-*)."""
    try:
        m = json.loads((proj / ".specitout" / "sdd.json").read_text())
        return list((m.get("implementation") or {}).get("profiles") or [])
    except (OSError, ValueError):
        return []


def deny(reason: str) -> None:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))


def need_cmd(topics: list[str]) -> str:
    return f"sio-policy need {' '.join(topics)}"


def pre_tool(ev: dict) -> None:
    """Claude Code PreToolUse: deny with the reason, or say nothing (allow)."""
    reason = decide(ev)
    if reason:
        deny(reason)


def decide(ev: dict) -> str | None:
    """The guard's decision for one tool call, host-neutral: the refusal reason, or None to allow.
    ev: cwd, tool_name (Bash | Edit | Write | MultiEdit | NotebookEdit), tool_input, session_id, agent_id."""
    ev = normalize(ev)
    proj = project_root(ev.get("cwd", ""))
    if proj is None:
        return None                              # not a SpecItOut project: the guard is silent
    tool, inp = ev.get("tool_name", ""), ev.get("tool_input") or {}
    have = loaded(ev)
    if tool == "Bash":
        cmd = inp.get("command", "")
        loads, rest = policy_loads(cmd, ev.get("cwd"))
        rest_text = "\n".join(rest)
        asked = [t for _, ts in loads for t in ts]
        missing = [t for t, d in TOPICS.items() if t not in have
                   and any(re.search(rx, rest_text) for rx in d.get("bash", []))]
        clash = [t for t in missing if t in asked]
        if clash:
            return (f"SpecItOut policy guard: this command line loads {', '.join(clash)} and also runs a command it governs. "
                    f"Run `{need_cmd(clash)}` on its own, read it, then run the rest.")
        if missing:
            return ("SpecItOut policy guard: this command is governed by "
                    f"{', '.join(missing)}, which this context has not loaded. Run `{need_cmd(missing)}`, "
                    "read it, then retry the command.")
        if (asked and all(v == "need" for v, _ in loads) and all(t in have for t in asked)
                and all(PRELUDE_RE.match(r) for r in rest)):
            return (f"Already in this context: {', '.join(dict.fromkeys(asked))}. Do not reload; continue with the task.")
        return None
    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        fp = inp.get("file_path") or inp.get("notebook_path") or ""
        if not fp:
            return None
        path = Path(fp).resolve()
        try:
            rel = path.relative_to(proj).as_posix()
        except ValueError:
            return None
        for pre in generated_prefixes(proj):
            if rel.startswith(pre) or (rel == "mkdocs.yml" and pre):
                return (f"{rel} is generated by `sio-docs build` from Tier A and is never edited. Change the source "
                     "item or narrative page under spec/ or definition/, then run `sio-docs build`.")
        if LEDGER.search(rel):
            return (f"{rel} is the implementation ledger, written only by `sio-docs ledger record` (and `ledger page`). "
                    "Record the requirement you implemented: `sio-docs ledger record <R-ID> --summary … --pages …`.")
        if HISTORY.search(rel) and item_folder(path, proj):
            return f"{rel} is change history, written only by `sio-docs record` and never edited."
        folder = item_folder(path, proj)
        if folder and ".draft" not in path.relative_to(folder).parts and not is_pending_new(folder):
            return (f"{folder.name} is a released item: edit it through a draft. Run `sio-docs draft {folder.name}`, "
                 f"edit {folder.relative_to(proj)}/.draft/, then `sio-docs record {folder.name} --kind … --summary …`.")
        missing = [t for t, d in TOPICS.items() if t not in have
                   and any(re.search(rx, rel) for rx in d.get("paths", []))]
        if not profile_exempt(rel, proj):        # source of an implementation: its manifest's profiles
            missing += [t for t in project_profiles(proj) if t in TOPICS and t not in have and t not in missing]
        if missing:
            return ("SpecItOut policy guard: editing this file is governed by "
                 f"{', '.join(missing)}, which this context has not loaded. Run `{need_cmd(missing)}`, "
                 "read it, then retry the edit.")
    return None


def post_tool(ev: dict) -> None:
    ev = normalize(ev)
    if ev.get("tool_name") != "Bash":
        return
    loads, _ = policy_loads((ev.get("tool_input") or {}).get("command", ""), ev.get("cwd"))
    if not loads:
        return
    resp = ev.get("tool_response") or {}
    if isinstance(resp, dict) and (resp.get("interrupted") or resp.get("is_error")):
        return
    mark(ev, [t for _, ts in loads for t in ts])


def reset(ev: dict) -> None:
    """Forget what a context held when it was cleared (all of the session's) or compacted (the main context's: a
    subagent's marks are judged by its own transcript)."""
    sess = store() / str(ev.get("session_id"))
    if ev.get("source") == "clear":
        shutil.rmtree(sess, ignore_errors=True)
    elif ev.get("source") == "compact":
        shutil.rmtree(sess / "main", ignore_errors=True)


def session_start(ev: dict) -> None:
    reset(ev)
    try:   # prune contexts older than a week
        for d in store().iterdir():
            if time.time() - d.stat().st_mtime > 7 * 86400:
                shutil.rmtree(d, ignore_errors=True)
    except FileNotFoundError:
        pass
    env = os.environ.get("CLAUDE_ENV_FILE")
    if env:
        with open(env, "a") as f:
            f.write(f'export SPECITOUT_PLUGIN_ROOT="{ROOT}"\nexport PATH="{ROOT}/bin:$PATH"\n')
    text = start_text(ev)
    if text:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}))


def model_rule() -> str:
    """The configured model overrides by agent, or that there are none: skills and delegations read them here."""
    try:
        models = json.loads((Path.home() / ".claude" / "specitout.json").read_text()).get("models") or {}
        models = {k: v for k, v in models.items() if v}
    except (OSError, ValueError, AttributeError):
        models = {}
    head = ("Model overrides: " + ", ".join(f"{k}={v}" for k, v in sorted(models.items())) + "; pass an agent's override as "
            "the Agent tool's `model`" if models else "No model overrides")
    return (head + "; an agent without one starts on its own default; an ad-hoc agent no plugin defines "
            "(general-purpose, Explore, Plan) gets a model by policy `delegation`.")


def start_text(ev: dict) -> str:
    """The session-start context, host-neutral: the policy topics in a SpecItOut project (the vault's state and
    policies come from the SIO-Vault plugin)."""
    proj = project_root(ev.get("cwd", ""))
    lines = []
    if proj:
        lines.append("SpecItOut project. Policies load on demand: skills name the ones a step needs, and the guard "
                     "stops a governed command or edit until you run `sio-policy need <topic>` (once per context). "
                     f"Topics: {', '.join(sorted(TOPICS))}. " + model_rule())
    return "\n".join(lines)


def stop(ev: dict) -> None:
    """Kept for hosts that still call it; the end-of-turn vault nudge is SIO-Vault's."""
    return


# ---------------------------------------------------------------------------
# Audit
# ---------------------------------------------------------------------------

def audit() -> int:
    errs: list[str] = []
    files = {p.name for p in POL.glob("*.md")}
    for t, d in TOPICS.items():
        if d["file"] not in files:
            errs.append(f"registry topic {t}: {d['file']} missing")
    for f in files - {d["file"] for d in TOPICS.values()}:
        errs.append(f"policies/{f} is in no registry topic — it would ship unloaded")
    paths = sorted((ROOT / "skills").glob("*/SKILL.md")) + sorted((ROOT / "agents").glob("*.md"))
    texts = [p.read_text() for p in paths]
    used = set()
    for path, txt in zip(paths, texts):
        asks = {t for m in NEED_RE.finditer(txt) for t in m.group(2).split()}
        for span in CODE_RE.findall(txt):           # a governed command used as an instruction, topic not requested
            rest = "\n".join(policy_loads(span.strip("`"))[1])
            for t, d in TOPICS.items():
                for rx in d.get("bash", []):
                    m = re.search(rx, rest)
                    if m and t not in asks:
                        errs.append(f"{path.relative_to(ROOT).as_posix()} uses `{m.group(0)}`, governed by {t}, "
                                    "and does not request it")
                        asks.add(t)
        for m in NEED_RE.finditer(txt):
            for t in m.group(2).split():
                if t in ("TOPIC", "<topic>", "profiles"):
                    continue
                if t not in TOPICS and not t.startswith("…"):
                    errs.append(f"a skill or agent asks for unknown topic {t!r}")
                used.add(t)
        for m in re.finditer(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", txt):
            if not (ROOT / m.group(1)).exists():
                errs.append(f"reference to missing {m.group(1)}")
    for t, d in TOPICS.items():
        if t not in used and not d.get("bash") and not d.get("paths") and not d.get("profile"):
            errs.append(f"topic {t} is never requested and has no guard rule — it would never load")
    # One home per rule: the same long sentence in two policies is a second home.
    seen: dict[str, str] = {}
    for p in sorted(POL.glob("*.md")):
        for sent in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", p.read_text())):
            if len(sent.split()) >= 14:
                if sent in seen and seen[sent] != p.name:
                    errs.append(f"rule stated twice: {p.name} and {seen[sent]}: {sent[:70]}…")
                seen.setdefault(sent, p.name)
    for e in errs:
        print("  FAIL", e)
    print(f"sio-policy audit: {len(TOPICS)} topics, {len(texts)} skill/agent files — "
          + ("OK" if not errs else f"{len(errs)} problem(s)"))
    return 1 if errs else 0


def opt(a: list[str], name: str) -> str | None:
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else None


def main() -> int:
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return 2
    if a[0] in ("need", "show"):
        sess = opt(a, "--session"); agent = opt(a, "--agent")
        names = expand([x for x in a[1:] if not x.startswith("--") and x not in (sess, agent)])
        if sess:                          # host-neutral: this command records and de-duplicates itself
            ev = {"session_id": sess, "agent_id": agent}
            have = loaded(ev) if a[0] == "need" else set()
            new = [n for n in names if n not in have]
            for n in names:
                if n in have:
                    print(f"[POLICY {n}] already in this context — not repeated.")
            rc = print_topics(new) if new else 0
            if rc == 0:
                mark(ev, new)
            return rc
        return print_topics(names)
    if a[0] == "guard":                   # host-neutral pre-tool check
        ev = {"session_id": opt(a, "--session"), "agent_id": opt(a, "--agent"), "cwd": opt(a, "--cwd") or os.getcwd()}
        if opt(a, "--bash") is not None:
            ev.update(tool_name="Bash", tool_input={"command": opt(a, "--bash")})
        elif opt(a, "--edit") is not None:
            ev.update(tool_name="Edit", tool_input={"file_path": opt(a, "--edit")})
        else:
            print('usage: sio-policy guard (--bash CMD | --edit PATH) --session S [--agent A] [--cwd DIR]', file=sys.stderr)
            return 2
        reason = decide(ev)
        print(json.dumps({"decision": "deny" if reason else "allow", "reason": reason}))
        return 3 if reason else 0
    if a[0] == "record":                  # host-neutral post-tool: a completed `sio-policy need` marks its topics
        post_tool({"session_id": opt(a, "--session"), "agent_id": opt(a, "--agent"), "cwd": os.getcwd(),
                   "tool_name": "Bash", "tool_input": {"command": opt(a, "--bash") or ""}})
        return 0
    if a[0] == "start":                   # host-neutral session start: plain text on stdout
        ev = {"session_id": opt(a, "--session"), "source": opt(a, "--source") or "startup", "cwd": opt(a, "--cwd") or os.getcwd()}
        reset(ev)
        print(start_text(ev))
        return 0
    if a[0] == "list":
        for t in sorted(TOPICS):
            print(f"{t:18} {TOPICS[t]['summary']}")
        return 0
    if a[0] == "audit":
        return audit()
    if a[0] == "hook" and len(a) > 1:
        try:
            ev = json.load(sys.stdin)
            {"session-start": session_start, "pre-tool": pre_tool,
             "post-tool": post_tool, "stop": stop}[a[1]](ev)
        except Exception as e:      # the guard must never be the reason a session fails
            print(f"specitout policy hook: {e}", file=sys.stderr)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
