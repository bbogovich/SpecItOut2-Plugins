#!/usr/bin/env python3
"""Bootstrap templates for implementation projects (templates/implementation/<id>/).

    sio templates list                                   every template: id, kind, platforms, framework, language, status
    sio templates show ID                                its metadata, files, scaffold commands and policy profiles
    sio templates match --kind K [--platform P,..] [--framework F] [--language L]
                                                         the best templates for the answers, ranked; `generic` always last

A template is `template.json` (metadata) plus `files/` (paths and text with {{placeholders}}). Where the
platform's own tool is the right scaffolder (dotnet new, cargo, npm), `scaffold` lists its commands; they run
first and the template's files are laid over the result; `post` commands run after the files are written
(e.g. `gradle wrapper`). `allow` adds permission rules to the project's `.claude/settings.json`, `preference`
nudges the ranking, and `verified: false` marks a template never built on a machine with its toolchain. `common/` (README, CLAUDE.md, .claude, .specitout,
.gitignore) is added to every project and `docs-site/` is the implementation site on the docs branch. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOT = ROOT / "templates" / "implementation"
PH = re.compile(r"\{\{(\w+)\}\}")
JUNK = {".DS_Store", "Thumbs.db"}     # Finder/Explorer droppings never become project files


def catalogue() -> dict[str, dict]:
    return {d.name: json.loads((d / "template.json").read_text())
            for d in sorted(BOOT.iterdir()) if (d / "template.json").exists()}


def context(name: str, meta: dict, answers: dict) -> dict[str, str]:
    lower = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "app"
    pkg = lower.replace("-", "_")
    ident = "".join(w[:1].upper() + w[1:] for w in re.split(r"[^A-Za-z0-9]+", name) if w) or "App"
    if ident[0].isdigit():
        ident = "App" + ident
    platforms = answers.get("platforms") or meta.get("platforms") or []
    targets = answers.get("targets") or meta.get("targets") or []
    framework = answers.get("framework") or meta.get("framework")
    profiles = answers.get("profiles") or meta.get("profiles") or []
    out = {
        "name": name, "ident": ident, "lower": lower, "pkg": pkg, "env": pkg.upper(),
        "bundle": (bundle := f"{answers.get('bundle_prefix') or 'com.example'}.{pkg.replace('_', '')}"),
        "bundle_path": bundle.replace(".", "/"),
        "title": meta.get("title", ""), "kind": answers.get("kind") or meta.get("kind", ""),
        "language": answers.get("language") or meta.get("language", ""),
        "platforms_text": ", ".join(platforms) or "unspecified", "targets_text": ", ".join(targets) or "—",
        "framework_text": f" on {framework}" if framework else "",
        "build": meta.get("build") or "—", "test": meta.get("test") or "—",
        "profiles_text": ", ".join(f"`{p}`" for p in profiles) or "none",
    }
    for k in ("build", "test"):          # commands may name the package: `python3 -m {{pkg}}.service`
        out[k] = fill(out[k], out)
    return out


def fill(text: str, ctx: dict[str, str]) -> str:
    return PH.sub(lambda m: ctx.get(m.group(1), m.group(0)), text)


def render(tid: str, ctx: dict[str, str], part: str | None = None) -> dict[str, str]:
    """{relative path: text} for one template (or `common`, `docs-site`), placeholders filled."""
    base = BOOT / (part or tid) / "files"
    out = {}
    for p in sorted(base.rglob("*")):
        if p.is_file() and p.name not in JUNK:
            out[fill(p.relative_to(base).as_posix(), ctx)] = fill(p.read_text(), ctx)
    return out


def merge(base, over):
    """Deep merge of two JSON values: `over` (the computed, authoritative value) wins; dicts merge key by key."""
    if isinstance(base, dict) and isinstance(over, dict):
        out = {k: merge(base[k], v) if k in base else v for k, v in over.items()}   # computed order first
        out.update({k: v for k, v in base.items() if k not in over})
        return out
    return over


def merge_lines(existing: str, add: str) -> str:
    """Append the lines of `add` that `existing` lacks (a .gitignore merge); comments and blanks come along
    only with a new entry, so merging twice changes nothing."""
    have = {ln.strip() for ln in existing.splitlines()}
    out, pending = existing.rstrip("\n").splitlines(), []
    for ln in add.splitlines():
        s = ln.strip()
        if not s or s.startswith("#"):
            pending.append(ln)
        elif s not in have:
            out += pending + [ln]
            have.add(s)
            pending = []
        else:
            pending = []
    return "\n".join(out).strip("\n") + "\n"


def gitignore(meta: dict, ctx: dict[str, str]) -> str:
    """common's .gitignore defaults, then the template's own build outputs."""
    base = fill((BOOT / "common" / "files" / ".gitignore").read_text(), ctx)
    extra = [fill(x, ctx) for x in meta.get("gitignore") or []]
    return merge_lines(base, "\n".join(["", f"# {meta.get('id', 'template')}: build outputs and tool state", *extra]))


def settings(meta: dict, ctx: dict[str, str]) -> str:
    """common's .claude/settings.json plus allow rules for the template's build and test commands and its
    own `allow` list (a command prefix, or a full `Tool(...)` rule)."""
    s = json.loads(fill((BOOT / "common" / "files" / ".claude" / "settings.json").read_text(), ctx))
    allow = s.setdefault("permissions", {}).setdefault("allow", [])
    for c in [meta.get("build"), meta.get("test"), *(meta.get("allow") or [])]:
        if not c or c == "—":
            continue
        c = fill(c, ctx)
        rule = c if re.match(r"^\w+\(", c) else f"Bash({c}:*)"
        if rule not in allow:
            allow.append(rule)
    return json.dumps(s, indent=2) + "\n"


def match(kind: str, platforms: list[str], framework: str | None, language: str | None) -> list[tuple[int, str]]:
    ranked = []
    for tid, m in catalogue().items():
        if tid == "generic":
            continue
        score = 0
        if m.get("kind") != kind:
            continue
        score += 10
        if framework:
            if m.get("framework") == framework:
                score += 8
            elif m.get("framework"):
                continue
        if platforms:
            hit = len(set(platforms) & set(m.get("platforms") or []))
            if not hit:
                continue
            score += 3 * hit - len(set(m.get("platforms") or []) - set(platforms))
        if language:
            score += 4 if m.get("language") == language else -4
        if m.get("status") == "provisional":
            score -= 1
        score += int(m.get("preference") or 0)   # the developer's default within a family (+), or opt-in only (-)
        ranked.append((score, tid))
    ranked.sort(key=lambda x: (-x[0], x[1]))
    return ranked + [(0, "generic")]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="sio templates")
    sub = ap.add_subparsers(dest="op", required=True)
    sub.add_parser("list")
    s = sub.add_parser("show"); s.add_argument("id")
    s = sub.add_parser("match"); s.add_argument("--kind", required=True, choices=["app", "library", "cli", "service", "other"])
    s.add_argument("--platform", default=""); s.add_argument("--framework"); s.add_argument("--language")
    a = ap.parse_args(argv)
    cat = catalogue()
    if a.op == "list":
        print(json.dumps([{k: m.get(k) for k in ("id", "kind", "platforms", "framework", "language", "targets", "status")}
                          for m in cat.values()], indent=1))
    elif a.op == "show":
        if a.id not in cat:
            print(json.dumps({"error": f"no template {a.id}", "templates": list(cat)}))
            return 2
        m = cat[a.id]
        print(json.dumps({**m, "files": sorted(render(a.id, context("Example", m, {})))}, indent=1))
    else:
        if a.kind == "other":
            print(json.dumps({"matches": [{"id": "generic", "score": 0}]}))
            return 0
        plats = [p for p in a.platform.split(",") if p]
        print(json.dumps({"matches": [{"id": t, "score": s, "title": cat[t]["title"], "status": cat[t].get("status")}
                                      for s, t in match(a.kind, plats, a.framework, a.language)]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
