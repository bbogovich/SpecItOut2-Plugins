"""Helpers the plugin build steps share (scripts/build_plugin.py of SpecItOut, scripts/build_vibeitout.py of
VibeItOut). Source only: ../build.py removes scripts/build_*.py from every staged plugin, so this file is never
shipped. Standard library only; SIO-Vault's build step is standalone and does not use it.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Callable

MODELS, EFFORTS, MIN_WINDOW = ("opus", "sonnet", "haiku", "fable"), ("low", "medium", "high", "xhigh", "max"), 100000


def front(d: dict, quote_nested: bool = False) -> str:
    """A front-matter block. `quote_nested` JSON-quotes a nested list or a nested string holding a colon
    (SpecItOut's agents); without it nested values are written as they are (VibeItOut's)."""
    lines = ["---"]
    for k, v in d.items():
        if isinstance(v, dict):
            lines.append(f"{k}:")
            for k2, v2 in v.items():
                q = quote_nested and isinstance(v2, (list, str)) and (":" in str(v2) or isinstance(v2, list))
                lines.append(f"  {k2}: {json.dumps(v2) if q else v2}")
        elif isinstance(v, list):
            lines.append(f"{k}: {', '.join(v)}")
        else:
            lines.append(f"{k}: {v}")
    return "\n".join(lines + ["---"]) + "\n"


def gen_agents(root: Path, version: str, gen_mark: str, meta_key: str, meta: Callable[[dict, str], dict],
               load: Callable[[dict], str], quote_nested: bool = False) -> dict[str, str]:
    """agents/<name>.md for every agent in root/src/agents/registry.json: front matter (the plugin's own
    block `meta_key`: `meta(agent, version)`), generation mark, body, `load(agent)` (the policy-loading
    paragraph or ""), the `never` list and the shared blocks."""
    src = root / "src" / "agents"
    reg = json.loads((src / "registry.json").read_text())
    shared = {p.stem: p.read_text().strip() for p in (src / "shared").glob("*.md")}
    out = {}
    for a in reg["agents"]:
        body = (src / "bodies" / f"{a['name']}.md").read_text().strip()
        fm = {"name": a["name"], "description": a["description"], "tools": a["tools"], "model": a["model"]}
        for k in ("effort", "autoCompactWindow"):
            if a.get(k):
                fm[k] = a[k]
        if a.get("skills"):
            fm["skills"] = a["skills"]
        fm[meta_key] = meta(a, version)
        blocks = "\n\n".join(shared[b] for b in a.get("shared", []) if b in shared)
        out[a["name"]] = (front(fm, quote_nested) + gen_mark + "\n\n" + body + "\n\n" + load(a)
                          + "## What you never do\n\n" + "\n".join(f"- {n}" for n in a["never"]) + "\n\n" + blocks + "\n")
    return out


def check_agent_settings(n: str, text: str) -> list[str]:
    """model, effort and autoCompactWindow of one generated agent (R-PLUG-008.C10)."""
    f = dict(re.findall(r"^(model|effort|autoCompactWindow):[ \t]*(.*)$", text.split("\n---\n")[0], re.M))
    errs = []
    if f.get("model") not in MODELS:
        errs.append(f"agents/{n}: model {f.get('model')!r} is not one of {', '.join(MODELS)}")
    if f.get("effort") not in EFFORTS:
        errs.append(f"agents/{n}: effort {f.get('effort')!r} is not one of {', '.join(EFFORTS)}")
    if "autoCompactWindow" in f and not (f["autoCompactWindow"].isdigit() and int(f["autoCompactWindow"]) >= MIN_WINDOW):
        errs.append(f"agents/{n}: autoCompactWindow {f['autoCompactWindow']!r} is not a whole number of at least {MIN_WINDOW}")
    return errs


def bundle_runtime(root: Path, runtime: Path, rewrite: Callable[[str], str] | None = None, skip: tuple = ()) -> list[str]:
    """Copy runtime/specitout to root/lib/specitout. `rewrite` (VibeItOut): a text function applied to every copied
    .py file, which is written back when it changed. `skip`: further names left out of the copy. The command
    names a rewrite handles are the plugin's to spell: this file is also staged with the command names of
    shared/ rewritten, so it names none."""
    rt, dst = runtime / "specitout", root / "lib" / "specitout"
    if not rt.is_dir():
        return [f"runtime not found: {rt}"]
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(rt, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", *skip))
    if rewrite:
        for f in dst.rglob("*.py"):
            t = f.read_text()
            n = rewrite(t)
            if n != t:
                f.write_text(n)
    return []
