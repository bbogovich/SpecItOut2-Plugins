"""`vio health` and the code signals (R-VIBE-014): decay signals from git and the files, and `vio run`'s
issue counts since the last audit. Imported by vibe.py (run control) and vibe_graduate.py (readiness)."""
from __future__ import annotations

import datetime as dt
import fnmatch
import hashlib
import json
import re
import subprocess
from pathlib import Path

from vibe_common import Proto, docs_tool, find_proto, git, run

RANK = {"green": 0, "amber": 1, "red": 2}
CODE_EXT = {".py", ".swift", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".c", ".h", ".cpp", ".hpp", ".cc", ".m", ".mm",
            ".cs", ".java", ".kt", ".kts", ".go", ".rs", ".rb", ".php", ".scala", ".sh", ".lua", ".dart", ".vue",
            ".svelte", ".css", ".scss", ".html", ".sql", ".ex", ".exs", ".fs", ".zig", ".xaml", ".qml", ".r", ".jl"}
TEST_RE = re.compile(r"(^|/)(tests?|Tests|__tests__|spec|specs|androidTest|testing)/|(^|/)test_[^/]+$|"
                     r"_test\.\w+$|\.test\.\w+$|\.spec\.\w+$|Tests?\.\w+$")


def commits(cwd: Path, rng: str | None = None, names: bool = False) -> list[dict]:
    args = ["log", "--format=%x1e%H%x00%s%x00%B%x00", *(["--name-only"] if names else []), *([rng] if rng else [])]
    r = run(["git", *args], cwd, check=False)
    out = []
    for rec in r.stdout.split("\x1e")[1:]:
        parts = rec.split("\x00")
        files = [f for f in (parts[3] if len(parts) > 3 else "").splitlines() if f.strip()]
        out.append({"sha": parts[0], "subject": parts[1], "body": parts[2], "files": files})
    return out


def since_audit(proto: Proto) -> int:
    mark = (proto.run_state().get("last_audit") or {}).get("head")
    rng = f"{mark}..HEAD" if mark and run(["git", "cat-file", "-e", mark], proto.main, check=False).returncode == 0 else None
    return sum(1 for c in commits(proto.main, rng) if re.search(r"^Issue: #\d+", c["body"], re.M))


def text_lines(p: Path) -> list[str] | None:
    try:
        if p.stat().st_size > 2_000_000:
            return None
        raw = p.read_bytes()
    except OSError:
        return None
    if b"\0" in raw[:8192]:
        return None
    return raw.decode("utf-8", "replace").splitlines()


_IMPORT_RES = [re.compile(x) for x in (
    r"import\s+(?!\()\S.*",                              # Python, Java, Kotlin, Swift, Go, JS/TS: `import …`
    r"from\s+\S+\s+import\s+\S.*",                        # Python
    r"#\s*(include|import)\b\s*\S.*",                       # C, C++, Objective-C
    r"@import\s+\S.*",                                    # CSS, Objective-C
    r"using\s+(static\s+)?(\w+\s*=\s*)?[\w.:<>,]+\s*;",      # C#: a namespace, not a `using (…)` block or declaration
    r"(pub(\([\w: ]+\))?\s+)?use\s+[\w:{}*, ]+;",           # Rust
)]


def is_import_line(line: str) -> bool:
    """R-VIBE-014 C12: a complete one-line import statement, which is not duplicated code."""
    s = line.strip()
    if any(s.count(a) != s.count(b) for a, b in ("()", "{}", "[]")):
        return False
    return any(r.fullmatch(s) for r in _IMPORT_RES)


def duplicates(files: dict[str, list[str]], window: int) -> tuple[int, list[str]]:
    """Duplicated blocks by normalized-line hashing: runs of `window` consecutive meaningful lines that
    occur in more than one place. Each duplicated run counts once per copy."""
    norm: dict[str, list[tuple[int, str]]] = {}
    for f, lines in files.items():
        keep = []
        for i, ln in enumerate(lines, 1):
            s = re.sub(r"\s+", " ", ln.strip())
            if len(s) >= 4 and re.search(r"\w", s) and not is_import_line(s):
                keep.append((i, s))
        norm[f] = keep
    where: dict[str, list[tuple[str, int]]] = {}
    for f, keep in norm.items():
        for k in range(len(keep) - window + 1):
            h = hashlib.sha1("\n".join(s for _, s in keep[k:k + window]).encode()).hexdigest()
            where.setdefault(h, []).append((f, k))
    dup = {h for h, locs in where.items() if len(locs) > 1}
    runs, examples = 0, []
    for f, keep in norm.items():
        prev = None
        for k in range(len(keep) - window + 1):
            h = hashlib.sha1("\n".join(s for _, s in keep[k:k + window]).encode()).hexdigest()
            if h in dup and (prev is None or k != prev + 1):
                runs += 1
                if len(examples) < 5:
                    examples.append(f"{f}:{keep[k][0]}")
            prev = k if h in dup else None
    return runs, examples


def code_signals(proto: Proto, cfg: dict, run_tests: bool = False) -> dict:
    """The code signals of R-VIBE-014 alone and their status (`code_status`). `vio run next` asks for this
    without the test run (R-VIBE-008 C11)."""
    tracked = [f for f in git(proto.main, "ls-files").splitlines() if f]
    code = {}
    for f in tracked:
        if Path(f).suffix.lower() in CODE_EXT:
            lines = text_lines(proto.main / f)
            if lines is not None:
                code[f] = lines
    tests = [f for f in code if TEST_RE.search(f)]
    src = [f for f in code if f not in tests]
    recent = commits(proto.main, f"-{cfg['churn_window']}", names=True)
    churn: dict[str, int] = {}
    for c in recent:
        for f in c["files"]:
            if f in code:
                churn[f] = churn.get(f, 0) + 1
    need = max(cfg["churn_hot_min"], int(len(recent) * cfg["churn_hot_share"] + 0.999))
    hot = [f"{f} ({n} of last {len(recent)} commits)" for f, n in sorted(churn.items(), key=lambda x: -x[1]) if n >= need]
    limits = cfg.get("large_file_limits") or {}   # {glob: lines}: a larger limit for files that are large by nature

    def limit(f: str) -> int:
        return max([int(n) for g, n in limits.items() if fnmatch.fnmatchcase(f, g)], default=cfg["large_file_lines"])
    large = sorted(([f, len(ls)] for f, ls in code.items() if len(ls) > limit(f)), key=lambda x: -x[1])
    excl = cfg.get("dup_exclude") or []   # globs: copies kept on purpose, left out of the duplicate count only
    dups, dup_ex = duplicates({f: code[f] for f in src if not any(fnmatch.fnmatchcase(f, g) for g in excl)},
                              int(cfg["dup_window"]))
    todo = sum(len(re.findall(r"\b(TODO|FIXME|XXX|HACK)\b", ln)) for ls in code.values() for ln in ls)
    test_info: dict = {"files": len(tests), "source_files": len(src),
                       "ratio": round(len(tests) / len(src), 2) if src else None}
    if run_tests:
        cmd = (proto.manifest.get("implementation") or {}).get("test")
        if cmd:
            r = subprocess.run(cmd, shell=True, cwd=proto.main, capture_output=True, text=True, timeout=1800)
            test_info["run"] = {"command": cmd, "passed": r.returncode == 0, "tail": (r.stdout + r.stderr).strip()[-300:]}
        else:
            test_info["run"] = {"command": None, "passed": None}
    amber, red = [], []
    if hot:
        amber.append(f"{len(hot)} churn hot spot(s): refactor candidates")
    if len(large) >= cfg["large_red"]:
        red.append(f"{len(large)} files over their line limit ({cfg['large_file_lines']} unless large_file_limits says otherwise)")
    elif large:
        amber.append(f"{len(large)} file(s) over their line limit")
    if dups >= cfg["dup_red"]:
        red.append(f"{dups} duplicated blocks")
    elif dups >= cfg["dup_amber"]:
        amber.append(f"{dups} duplicated blocks")
    if todo >= cfg["todo_red"]:
        red.append(f"{todo} TODO/FIXME markers")
    elif todo >= cfg["todo_amber"]:
        amber.append(f"{todo} TODO/FIXME markers")
    if len(src) >= 5 and (test_info["ratio"] or 0) < cfg["test_ratio_min"]:
        amber.append(f"few test files ({len(tests)} for {len(src)} source files)")
    if (test_info.get("run") or {}).get("passed") is False:
        red.append("tests fail")
    return {"hot": hot, "large": large, "dups": dups, "dup_ex": dup_ex, "todo": todo, "tests": test_info, "src": src,
            "amber": amber, "red": red, "status": "red" if red else "amber" if amber else "green"}


def mockup_signals(proto: Proto) -> dict:
    """The design tier's mockup state through `vio-docs mockups` (R-VIBE-025): {} without a design tier (C4), the
    `mockups` and `screens_without_mockup` keys with one, and `mockups_unavailable` when the tier cannot be read.
    Never raises: health must work when the documents library or a tier cannot load."""
    if not proto.docs.exists():
        return {}
    try:
        r = docs_tool(proto.docs, "mockups")
    except (OSError, subprocess.SubprocessError) as e:
        return {"mockups_unavailable": f"{type(e).__name__}: {e}"[:300]}
    if r.returncode != 0:
        err = (r.stderr or r.stdout).strip()
        # no tier has a screens collection: a project without a design tier gets no new keys (C4)
        if "no tier has a screens collection" in err or not (proto.docs / "design").exists():
            return {}
        return {"mockups_unavailable": err.splitlines()[-1][:300] if err else "vio-docs mockups failed"}
    try:
        d = json.loads(r.stdout)
        counts = d["counts"]
        missing = sorted(s["id"] for s in d["screens"] if s["state"] == "missing")
        return {"mockups": {"drawn": counts["drawn"], "exempt": counts["exempt"], "missing": counts["missing"],
                            "pack": d.get("pack")}, "screens_without_mockup": missing}
    except (ValueError, KeyError, TypeError) as e:
        return {"mockups_unavailable": f"unreadable output of vio-docs mockups: {e}"[:300]}


def cmd_health(a) -> dict:
    proto = find_proto()
    cfg = proto.health_cfg()
    cs = code_signals(proto, cfg, a.run_tests)
    src = cs["src"]
    allc = commits(proto.main, names=True)
    cited = {f for c in allc if re.search(r"^Spec-Ref: ", c["body"], re.M) for f in c["files"]}
    uncited = sorted(f for f in src if f not in cited)
    last_ref = next((i for i, c in enumerate(allc) if re.search(r"^Refactor: yes", c["body"], re.M)), None)
    issue_commits = [c for c in allc if re.search(r"^Issue: #\d+", c["body"], re.M)]
    since_ref = sum(1 for c in allc[: last_ref if last_ref is not None else len(allc)]
                    if re.search(r"^Issue: #\d+", c["body"], re.M))
    suspects, unstable, untested = None, [], []
    if proto.docs.exists():
        r = docs_tool(proto.docs, "suspects")
        m = re.search(r"#\s*(\d+) suspect", r.stdout)
        suspects = int(m.group(1)) if m else None
        counts: dict[str, int] = {}
        for tier in proto.item_tiers:
            for p in (proto.docs / tier).rglob("CR-*.md"):
                if ".draft" not in p.parts:
                    counts[p.parent.name] = counts.get(p.parent.name, 0) + 1
        unstable = sorted(([i, n] for i, n in counts.items() if n >= cfg["unstable_changes"]), key=lambda x: -x[1])
        # requirements without a test case: every requirement needs TC-n files (as-built ones included)
        for req in (proto.docs / "specification" / "requirements").glob("R-*/requirement.md"):
            fm = req.read_text().split("---")[1] if req.read_text().startswith("---") else ""
            if re.search(r"^status: (retired|removed)", fm, re.M):
                continue
            if not any(req.parent.glob("TC-*.md")):
                untested.append(req.parent.name)
    sa = since_audit(proto)
    amber, red, advice = list(cs["amber"]), list(cs["red"]), []
    if sa >= 2 * cfg["audit_every"]:
        advice.append(f"audit overdue ({sa} issues since the last)")
    elif sa >= cfg["audit_every"]:
        advice.append(f"audit due ({sa} issues)")
    amber += advice
    # Document signals are information in a prototype (vibe-flow: the code is the truth; the documents are brought
    # in line with it at the audit). They are amber at most and never stop the queue.
    docs_amber = []
    if suspects:
        docs_amber.append(f"{suspects} suspect citation(s): documents behind the code; the next audit settles them "
                          "(vio-docs repin --all after review)")
    if len(untested) >= cfg["untested_amber"]:
        docs_amber.append(f"{len(untested)} requirement(s) without test cases: backfill TC-n files")
    if unstable:
        docs_amber.append(f"{len(unstable)} unstable item(s) (≥{cfg['unstable_changes']} change records)")
    mk = mockup_signals(proto)
    if (mk.get("mockups") or {}).get("missing"):
        n = mk["mockups"]["missing"]
        docs_amber.append(f"{n} screen(s) without a mockup or exemption: draw them or run vio-docs mockups exempt")
        if mk["mockups"]["pack"] is None:
            docs_amber.append("design tier names no mockup pack: vio-docs mockups pack <id>")
    amber += docs_amber
    advice += cs["amber"] + cs["red"] + docs_amber
    last = proto.run_state().get("last_audit") or {}
    audit_due = sa >= cfg["audit_every"] or RANK[cs["status"]] > RANK[last.get("code_status") or "green"]
    status = "red" if red else "amber" if amber else "green"
    out = {"project": proto.name, "since_audit": sa, "since_refactor": since_ref, "issues_committed": len(issue_commits),
           "churn_hot": cs["hot"], "large_files": cs["large"], "duplicate_blocks": cs["dups"],
           "duplicate_examples": cs["dup_ex"], "todo": cs["todo"], "tests": cs["tests"], "suspects": suspects, "unstable_items": unstable,
           "untested_requirements": sorted(untested), "uncited_files": len(uncited),
           "code_status": cs["status"], "audit_due": audit_due, "status": status, "advice": "; ".join(advice) or "nothing to do"}
    out.update(mk)
    if a.mark_audit:
        st = proto.run_state()
        st["last_audit"] = {"at": dt.datetime.now().isoformat(timespec="seconds"),
                            "head": git(proto.main, "rev-parse", "HEAD"), "status": status,
                            "code_status": cs["status"]}
        proto.save_run(st)
        out["audit_marked"] = st["last_audit"]
    return out
