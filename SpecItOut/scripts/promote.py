#!/usr/bin/env python3
"""sio proto — read a graduated VibeItOut prototype from the SpecItOut project built from it (graduation policy).

    sio proto status                 the reference `Proto` and `graduated_from`: repository, tags, versions,
                                     sources SRC-1..4, review preset; what is missing
    sio proto evidence [--tier T] [--unstable N]
                                     the evidence the promotion analysis reads, at the frozen tags: every item
                                     with its change records, as-built corrections and reverse-engineering;
                                     unstable items; bugs per requirement; refactors; deferred issues; the
                                     health snapshot and known gaps recorded at freeze; the prototype's test cases
    sio proto coverage [--tier T]    each prototype item against the `source` citations (`Proto:ID@version`) of
                                     the items of this repository's tiers: carried, not carried, citations that
                                     do not resolve or are pinned to another version, items marked new

Everything is read from git at the tags (`git show <tag>:<path>`), never from the prototype's worktrees, so a
prototype edited after its freeze cannot change the evidence. The prototype is never written. JSON out; errors
as {"error": …} with exit 1 (2 for usage). Standard library plus the bundled issue front-matter reader.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "lib"))
import lifecycle as L  # noqa: E402
import sio_docs as D  # noqa: E402

TIERS = ("definition", "design", "specification")          # the prototype's item tiers (design optional)
SRC_OF = {"definition": "SRC-1", "specification": "SRC-2", "implementation": "SRC-3", "design": "SRC-4"}
SKIP_DIRS = {"docs", "narrative", "sources", "templates", "meta", ".draft", "assets"}
IDISH = re.compile(r"^[A-Z][A-Z0-9]*(-[A-Z0-9]+)*-\d+[a-z]?$")
CITE = re.compile(r"^Proto:([A-Z][A-Za-z0-9.-]*?)(?:@([0-9][0-9A-Za-z.+-]*))?$")


class Refusal(Exception):
    pass


def git(repo: Path, *args: str, check: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and r.returncode:
        raise Refusal(f"git {' '.join(args[:3])} in {repo}: {(r.stderr or r.stdout).strip()[-300:]}")
    return r.stdout if r.returncode == 0 else ""


# ---------------------------------------------------------------------------
# The reference
# ---------------------------------------------------------------------------

class Ref:
    """The frozen prototype as this repository's manifest records it (written by VibeItOut's graduate --to)."""

    def __init__(self, proj: Path):
        self.proj = proj
        self.manifest = json.loads((proj / ".specitout" / "sdd.json").read_text())
        self.grad = self.manifest.get("graduated_from")
        self.ref = next((r for r in self.manifest.get("references") or [] if r.get("name") == "Proto"), None)
        if not self.grad or not self.ref:
            raise Refusal(f"{proj.name} was not graduated from a VibeItOut prototype (no graduated_from or reference "
                          "Proto in .specitout/sdd.json); a prototype graduates with VibeItOut's `sio graduate --to`")
        self.repo = (proj / self.ref["repository"]).resolve()
        self.tag = self.ref.get("tag") or self.grad.get("tag")
        self.docs_tag = self.ref.get("docs_tag") or f"{self.tag}-docs"
        self.issues_ref = self.grad.get("issues_tag") or "issues"
        self.versions = {"definition": self.ref.get("definition_version"), "specification": self.ref.get("version"),
                         **({"design": self.ref["design_version"]} if self.ref.get("design_version") else {})}

    def problems(self) -> list[str]:
        out = []
        if not (self.repo / ".git").exists() and not git(self.repo, "rev-parse", "--git-dir", check=False):
            return [f"the prototype repository {self.repo} is not there (reference Proto.repository)"]
        for t in (self.tag, self.docs_tag):
            if not git(self.repo, "rev-parse", "--verify", "--quiet", f"refs/tags/{t}", check=False):
                out.append(f"tag {t} is missing in {self.repo}")
        return out

    def tiers(self) -> list[str]:
        return [t for t in TIERS if t in self.versions]

    def ls(self, ref: str, path: str) -> list[str]:
        return [p for p in git(self.repo, "ls-tree", "-r", "--name-only", ref, "--", path, check=False).splitlines() if p]

    def show(self, ref: str, path: str) -> str:
        return git(self.repo, "show", f"{ref}:{path}", check=False)


# ---------------------------------------------------------------------------
# Reading the frozen documents
# ---------------------------------------------------------------------------

def proto_items(ref: Ref, tier: str) -> list[dict]:
    """Every item of one prototype tier at the docs tag, with its change history summarised."""
    files = ref.ls(ref.docs_tag, f"{tier}/")
    folders: dict[str, list[str]] = {}
    out = []
    for p in files:                      # a test case is a file in its requirement's folder (TC-n.md)
        if re.fullmatch(r"TC-M?\d+\.md", p.rsplit("/", 1)[-1]) and not SKIP_DIRS & set(p.split("/")[1:-1]):
            m, _ = D.parse_fm(ref.show(ref.docs_tag, p))
            tid = str(m.get("id") or p.rsplit("/", 1)[-1][:-3])
            out.append({"id": tid, "tier": tier, "collection": "test-cases", "path": p, "title": m.get("title"),
                        "status": m.get("status"), "maturity": None, "changes": 0, "corrections": 0, "as_built": 0,
                        "reverse_engineered": bool(m.get("reverse_engineered")), "cite": f"Proto:{tid}@{ref.versions.get(tier)}"})
    for p in files:
        parts = p.split("/")
        if len(parts) < 3 or SKIP_DIRS & set(parts[1:-1]) or not p.endswith(".md"):
            continue
        if IDISH.match(parts[-2]):
            folders.setdefault("/".join(parts[:-1]), []).append(parts[-1])
    for folder, names in sorted(folders.items()):
        iid = folder.rsplit("/", 1)[-1]
        primary = meta = None
        for n in sorted(names):
            if n.startswith("CR-") or n == "prose.md":
                continue
            m, _ = D.parse_fm(ref.show(ref.docs_tag, f"{folder}/{n}"))
            if str(m.get("id")) == iid:
                primary, meta = n, m
                break
        if not primary:
            continue
        crs = []
        for n in names:
            if re.fullmatch(r"CR-\d+\.md", n):
                cm, _ = D.parse_fm(ref.show(ref.docs_tag, f"{folder}/{n}"))
                crs.append(cm)
        as_built = [c for c in crs if str(c.get("summary") or "").lower().startswith("as built")]
        out.append({"id": iid, "tier": tier, "collection": folder.split("/")[1], "path": f"{folder}/{primary}",
                    "title": meta.get("title"), "status": meta.get("status"), "maturity": meta.get("maturity"),
                    "changes": len(crs), "corrections": sum(1 for c in crs if c.get("kind") == "correction"),
                    "as_built": len(as_built), "reverse_engineered": bool(meta.get("reverse_engineered")),
                    "cite": f"Proto:{iid}@{ref.versions.get(tier)}"})
    return out


def proto_issues(ref: Ref) -> list[dict]:
    from specitout.issues import frontmatter as fmx
    out = []
    for p in ref.ls(ref.issues_ref, "issues/"):
        if not re.fullmatch(r"issues/issue-\d{5,}\.md", p):
            continue
        fm, _ = fmx.split(ref.show(ref.issues_ref, p))
        try:
            v, _ = fmx.parse(fm)
        except Exception:                                    # an unreadable issue is reported, not fatal
            out.append({"id": p, "unreadable": True})
            continue
        refs = v.get("spec-refs") or []
        out.append({"id": v.get("id"), "title": v.get("title"), "type": v.get("type"), "state": v.get("state"),
                    "labels": [str(x) for x in v.get("labels") or []],
                    "spec_refs": [str(r.get("id") if isinstance(r, dict) else r) for r in refs]})
    return out


def refactor_commits(ref: Ref) -> int:
    log = git(ref.repo, "log", "--format=%B%x1e", ref.tag, check=False)
    return sum(1 for b in log.split("\x1e") if re.search(r"^Refactor: yes", b, re.M))


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_status(a, proj: Path) -> dict:
    ref = Ref(proj)
    srcdir = next((Path(t["repository"]) / (t.get("source") or "definition/") / "sources"
                   for n, t in L.env(proj)["tiers"].items() if n == "definition"), None)
    sources = {}
    if srcdir and srcdir.exists():
        for k in SRC_OF.values():
            p = srcdir / f"{k}.md"
            if p.exists():
                sources[k] = D.parse_fm(p.read_text())[0].get("title")
    problems = ref.problems()
    if srcdir and not sources:
        problems.append("no SRC-1..4 in this definition's sources")
    preset = (ref.manifest.get("review") or {}).get("preset")
    if preset != "fast-track":
        problems.append(f"review preset is {preset!r}; a production rebuild of a prototype runs fast-track "
                        "(review-policy) unless the developer chose otherwise")
    return {"project": ref.manifest.get("project"), "prototype": ref.grad.get("prototype"), "repository": str(ref.repo),
            "tags": {"code": ref.tag, "documents": ref.docs_tag, "issues": ref.issues_ref}, "versions": ref.versions,
            "sources": sources, "review": preset, "known_gaps": ref.grad.get("known_gaps") or [],
            "health": (ref.grad.get("health") or {}).get("status"), "problems": problems,
            "next": "fix the problems first" if [p for p in problems if not p.startswith("review preset")]
                    else "sio proto evidence, then the sdd-adopt-prototype skill"}


def cmd_evidence(a, proj: Path) -> dict:
    ref = Ref(proj)
    bad = ref.problems()
    if bad:
        raise Refusal("; ".join(bad))
    tiers = [a.tier] if a.tier else ref.tiers()
    items = {t: proto_items(ref, t) for t in tiers}
    flat = [i for t in items.values() for i in t]
    unstable = sorted((i for i in flat if i["changes"] >= a.unstable or i["as_built"] >= 2),
                      key=lambda i: (-i["changes"], -i["as_built"], i["id"]))
    issues = proto_issues(ref)
    bugs = [i for i in issues if i.get("type") == "bug"]
    by_ref: dict[str, list] = {}
    for b in bugs:
        for r in b["spec_refs"] or ["(none)"]:
            by_ref.setdefault(r.split(".")[0], []).append(b["id"])
    deferred = [{k: i[k] for k in ("id", "title", "type", "spec_refs")} for i in issues if "deferred" in i.get("labels", [])]
    return {"prototype": ref.grad.get("prototype"), "tags": {"code": ref.tag, "documents": ref.docs_tag, "issues": ref.issues_ref},
            "versions": ref.versions,
            "counts": {t: len(v) for t, v in items.items()},
            "instability": [{k: i[k] for k in ("id", "tier", "title", "changes", "corrections", "as_built", "cite")} for i in unstable],
            "reverse_engineered": [i["id"] for i in flat if i["reverse_engineered"]],
            "defects": {"bugs": len(bugs), "by_ref": dict(sorted(by_ref.items(), key=lambda x: (-len(x[1]), x[0])))},
            "debt": {"refactor_commits": refactor_commits(ref), "health": ref.grad.get("health")},
            "growth": {"deferred_issues": deferred},
            "known_gaps": ref.grad.get("known_gaps") or [],
            "test_cases": [i["cite"] for i in flat if i["id"].startswith("TC-")],
            "items": items,
            "absences": "not computed: security, scale, accessibility, localisation, observability and upgrade paths "
                        "are the analyst's to judge from the items (adoption policy)"}


def citations(proj: Path) -> tuple[dict[str, list[tuple[str, str | None]]], list[str]]:
    """`Proto:` citations in the `source` of every item of this repository's tiers, and items marked new."""
    cited: dict[str, list[tuple[str, str | None]]] = {}
    new = []
    for name, t in L.env(proj)["tiers"].items():
        if not t.get("source") or Path(t["repository"]).resolve() != proj.resolve():
            continue
        src = proj / t["source"]
        for p in src.rglob("*.md"):
            rel = p.relative_to(src).parts
            if SKIP_DIRS & set(rel[:-1]) or re.fullmatch(r"CR-\d+\.md", p.name) or p.name == "prose.md":
                continue
            m, _ = D.parse_fm(p.read_text())
            if not m.get("id") or str(m.get("id")) not in (p.parent.name, p.stem):
                continue
            srcs = m.get("source") or []
            srcs = srcs if isinstance(srcs, list) else [srcs]
            for s in srcs:
                c = CITE.match(str(s))
                if c:
                    cited.setdefault(c.group(1), []).append((str(m["id"]), c.group(2)))
            if "new" in [str(s) for s in srcs] or m.get("origin") == "new":
                new.append(str(m["id"]))
    return cited, new


def cmd_coverage(a, proj: Path) -> dict:
    ref = Ref(proj)
    bad = ref.problems()
    if bad:
        raise Refusal("; ".join(bad))
    held = [n for n in L.env(proj)["tiers"] if n in TIERS]
    tiers = [a.tier] if a.tier else [t for t in ref.tiers() if t in held] or ref.tiers()
    known = {i["id"]: i for t in ref.tiers() for i in proto_items(ref, t)}
    cited, new = citations(proj)
    unresolved, repinned = [], []
    for pid, users in sorted(cited.items()):
        base = pid.split(".")[0]
        if base not in known:
            unresolved += [f"{u}: source Proto:{pid} — no such item in the prototype at {ref.docs_tag}" for u, _ in users]
            continue
        want = ref.versions.get(known[base]["tier"])
        repinned += [f"{u}: Proto:{pid}@{v or '(unpinned)'} — the prototype froze {known[base]['tier']} at {want}"
                     for u, v in users if v != want]
    per = {}
    for t in tiers:
        ids = [i["id"] for i in known.values() if i["tier"] == t and i["status"] not in ("retired", "removed")]
        carried = [i for i in ids if i in {c.split(".")[0] for c in cited}]
        per[t] = {"items": len(ids), "carried": len(carried), "not_carried": [i for i in ids if i not in carried]}
    return {"prototype": ref.grad.get("prototype"), "tiers": per, "unresolved": unresolved, "repinned": repinned,
            "new": sorted(new), "ok": not unresolved and not repinned,
            "note": "an item not carried is either still to adopt or dropped by the owner's decision on the adoption issue"}


def main() -> int:
    ap = argparse.ArgumentParser(prog="sio proto", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="op", required=True)
    sub.add_parser("status")
    s = sub.add_parser("evidence")
    s.add_argument("--tier", choices=TIERS)
    s.add_argument("--unstable", type=int, default=3, help="change records that make an item unstable (default 3)")
    s = sub.add_parser("coverage")
    s.add_argument("--tier", choices=TIERS)
    args = sys.argv[1:]
    if args[:1] == ["proto"]:
        args = args[1:]
    try:
        a = ap.parse_args(args)
    except SystemExit as e:
        if e.code:
            print(json.dumps({"error": "usage: sio proto status | evidence [--tier T] [--unstable N] | coverage [--tier T]"}))
        return 2 if e.code else 0
    try:
        proj = L.find_project()
        out = {"status": cmd_status, "evidence": cmd_evidence, "coverage": cmd_coverage}[a.op](a, proj)
    except (Refusal, SystemExit) as e:
        print(json.dumps({"error": str(e)}))
        return 1
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
