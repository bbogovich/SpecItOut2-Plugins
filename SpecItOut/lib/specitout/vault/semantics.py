"""The semantic vocabulary for vault links and notes.

The vocabulary is CLOSED: an unknown `rel` degrades to `relates-to` and is reported
by `vg doctor`, rather than silently creating an edge class nothing traverses.
Dict order matters: it is the order `vg vocab` and `vg doctor` print.
"""

from __future__ import annotations

import re

from .jscompat import S, UNDEF, js_str, to_number, trim, truthy

RELATIONS: dict[str, dict] = {
    # Structural
    "part-of": {"weight": 0.9, "inverse": "has-part", "kind": "structural"},
    "has-part": {"weight": 0.7, "inverse": "part-of", "kind": "structural"},
    "defined-in": {"weight": 0.9, "inverse": "defines", "kind": "structural"},
    "defines": {"weight": 0.8, "inverse": "defined-in", "kind": "structural"},
    # Causal
    "causes": {"weight": 0.9, "inverse": "caused-by", "kind": "causal"},
    "caused-by": {"weight": 0.9, "inverse": "causes", "kind": "causal"},
    "fixes": {"weight": 0.9, "inverse": "fixed-by", "kind": "causal"},
    "fixed-by": {"weight": 0.9, "inverse": "fixes", "kind": "causal"},
    "prevents": {"weight": 0.8, "inverse": "prevented-by", "kind": "causal"},
    "prevented-by": {"weight": 0.8, "inverse": "prevents", "kind": "causal"},
    # Dependency
    "depends-on": {"weight": 1.0, "inverse": "required-by", "kind": "dependency"},
    "required-by": {"weight": 0.8, "inverse": "depends-on", "kind": "dependency"},
    "uses": {"weight": 0.7, "inverse": "used-by", "kind": "dependency"},
    "used-by": {"weight": 0.6, "inverse": "uses", "kind": "dependency"},
    "constrains": {"weight": 0.9, "inverse": "constrained-by", "kind": "dependency"},
    "constrained-by": {"weight": 0.9, "inverse": "constrains", "kind": "dependency"},
    # Implementation
    "implements": {"weight": 1.0, "inverse": "implemented-by", "kind": "implementation"},
    "implemented-by": {"weight": 0.9, "inverse": "implements", "kind": "implementation"},
    "specifies": {"weight": 1.0, "inverse": "specified-by", "kind": "implementation"},
    "specified-by": {"weight": 0.9, "inverse": "specifies", "kind": "implementation"},
    "verifies": {"weight": 0.8, "inverse": "verified-by", "kind": "implementation"},
    "verified-by": {"weight": 0.8, "inverse": "verifies", "kind": "implementation"},
    # Evidential
    "evidence-for": {"weight": 0.8, "inverse": "supported-by", "kind": "evidential"},
    "supported-by": {"weight": 0.8, "inverse": "evidence-for", "kind": "evidential"},
    "contradicts": {"weight": 0.9, "inverse": "contradicts", "kind": "evidential"},
    "explains": {"weight": 0.8, "inverse": "explained-by", "kind": "evidential"},
    "explained-by": {"weight": 0.8, "inverse": "explains", "kind": "evidential"},
    "example-of": {"weight": 0.6, "inverse": "has-example", "kind": "evidential"},
    "has-example": {"weight": 0.5, "inverse": "example-of", "kind": "evidential"},
    # Temporal
    "supersedes": {"weight": 0.9, "inverse": "superseded-by", "kind": "temporal"},
    "superseded-by": {"weight": 0.3, "inverse": "supersedes", "kind": "temporal"},
    "derived-from": {"weight": 0.8, "inverse": "derived-into", "kind": "temporal"},
    "derived-into": {"weight": 0.6, "inverse": "derived-from", "kind": "temporal"},
    "precedes": {"weight": 0.6, "inverse": "follows", "kind": "temporal"},
    "follows": {"weight": 0.6, "inverse": "precedes", "kind": "temporal"},
    # Comparative / navigational
    "alternative-to": {"weight": 0.6, "inverse": "alternative-to", "kind": "comparative"},
    "contrast-with": {"weight": 0.5, "inverse": "contrast-with", "kind": "comparative"},
    "extends": {"weight": 0.85, "inverse": "extended-by", "kind": "dependency"},
    "extended-by": {"weight": 0.7, "inverse": "extends", "kind": "dependency"},
    "references": {"weight": 0.5, "inverse": "referenced-by", "kind": "navigational"},
    "referenced-by": {"weight": 0.4, "inverse": "references", "kind": "navigational"},
    "has-context": {"weight": 0.5, "inverse": "context-for", "kind": "navigational"},
    "context-for": {"weight": 0.5, "inverse": "has-context", "kind": "navigational"},
    "relates-to": {"weight": 0.3, "inverse": "relates-to", "kind": "navigational"},
    "index-of": {"weight": 0.4, "inverse": "indexed-by", "kind": "navigational"},
    "indexed-by": {"weight": 0.4, "inverse": "index-of", "kind": "navigational"},
}

# Vocabulary of earlier iterations, mapped forward at read time only.
LEGACY_RELS = {
    "parent": "part-of", "child": "has-part", "related": "relates-to",
    "see-also": "relates-to", "seealso": "relates-to", "bridge": "relates-to",
    "context": "has-context", "reference": "references", "ref": "references",
    "prereq": "depends-on", "prerequisite": "depends-on", "requires": "depends-on",
    "contrasts": "contrast-with", "contrast": "contrast-with",
    "example": "has-example", "examples": "has-example",
    "prev": "follows", "previous": "follows", "next": "precedes",
    "implementation": "implemented-by", "spec": "specified-by",
}

PRIORITY_WEIGHT = {1: 1.00, 2: 0.85, 3: 0.60, 4: 0.40, 5: 0.20}

UNTYPED_WEIGHT = 0.25
UNTYPED_REL = "relates-to"

# A `relates-to` link says nothing about HOW two notes relate, so it may not carry more
# than this much relevance through expansion, whatever weight it was written with. 2,148
# legacy links sit at >= 0.7 with no rationale; the stored weight is left on disk and
# capped at read time. Capture refuses to write new ones above it (capture.py).
RELATES_TO_MAX_WEIGHT = 0.5

# Hubs — index / map-of-content pages. They link to everything under a topic, so as a
# seed they match any query and as an expansion step they pull in a whole sibling set
# (measured: 92% of notes reached through `part-of` were unrelated). Excluded from
# search and never traversed through, unless --include-hubs or the hub is itself a seed.
# The canonical label is the `moc` tag; the other forms are accepted because the vault
# already uses them, and the filename rule covers read-only areas that cannot be tagged.
HUB_TAGS = {"moc", "index"}
HUB_TYPES = {"index", "moc"}
_HUB_NAME = re.compile(r"(?:^|[/_-])(?:index|moc)\.md\Z", re.I)
# Vault-root navigation pages: lists of every tag, keyword or project, close to everything and
# answering nothing (VP-10).
_NAV_PAGES = re.compile(r"\A(?:tags|keywords|Projects/projects)\.md\Z", re.I)


def is_hub(path, note_type=None, tags=None) -> bool:
    if note_type in HUB_TYPES:
        return True
    if tags and any(t in HUB_TAGS for t in tags):
        return True
    return bool(path) and (_HUB_NAME.search(path) is not None or _NAV_PAGES.match(path) is not None)

NOTE_TYPES: dict[str, dict] = {
    "concept": {"capture": False, "desc": "A durable technical idea, independent of any one project"},
    "decision": {"capture": True, "desc": "A choice made, with rationale and rejected alternatives"},
    "troubleshooting": {"capture": True, "desc": "A symptom, its root cause, and the fix"},
    "toolchain": {"capture": True, "desc": "Behaviour of a tool, runtime, CLI, or build system"},
    "derived": {"capture": True, "desc": "A fact worked out in-session that was not directly documented"},
    "memory": {"capture": True, "desc": "AI-optimised atomic fact for context injection"},
    "reference": {"capture": False, "desc": "Pointer to external documentation or a resource"},
    "spec": {"capture": False, "desc": "A specification or requirement document"},
    "project": {"capture": False, "desc": "Project overview, status, or architecture"},
    "daily": {"capture": True, "desc": "Dated work log"},
    "index": {"capture": False, "desc": "Navigational map of content"},
}

CONFIDENCE = {"verified": 1.00, "documented": 0.85, "derived": 0.65, "observed": 0.60, "assumed": 0.35}
DEFAULT_CONFIDENCE = "derived"

STATUSES = ["active", "draft", "superseded", "wrong"]
DEFAULT_STATUS = "active"
STATUS_WEIGHT = {"active": 1.0, "draft": 0.7, "superseded": 0.15, "wrong": 0.05}


def priority_to_weight(priority):
    n = to_number(priority)
    if isinstance(n, float) and n.is_integer():
        n = int(n)
    return PRIORITY_WEIGHT.get(n) if isinstance(n, int) else None


def normalize_rel(raw):
    """→ (rel, valid, legacy)"""
    if not truthy(raw):
        return UNTYPED_REL, True, False
    rel = re.sub(S[:-1] + "_]+", "-", trim(js_str(raw)).lower())
    if rel in RELATIONS:
        return rel, True, False
    if rel in LEGACY_RELS:
        return LEGACY_RELS[rel], True, True
    return UNTYPED_REL, False, False


def rel_weight(rel: str) -> float:
    meta = RELATIONS.get(rel)
    return meta["weight"] if meta else UNTYPED_WEIGHT


def inverse_rel(rel: str) -> str:
    meta = RELATIONS.get(rel)
    return meta["inverse"] if meta else UNTYPED_REL


def rels_in_group(kind: str) -> list[str]:
    return [r for r, m in RELATIONS.items() if m["kind"] == kind]


def rel_groups() -> list[str]:
    out: list[str] = []
    for m in RELATIONS.values():
        if m["kind"] not in out:
            out.append(m["kind"])
    return out


def resolve_rel_filter(spec):
    if spec is None or spec is UNDEF or spec == "" or spec is False or spec == "*":
        return None
    out: set[str] = set()
    for token in [t.strip().lower() for t in js_str(spec).split(",")]:
        if not token:
            continue
        if token in RELATIONS:
            out.add(token)
            continue
        group = rels_in_group(token)
        if group:
            out.update(group)
            continue
        raise ValueError(f'Unknown rel or rel-group: "{token}". Known groups: {", ".join(rel_groups())}')
    return out


def confidence_score(value) -> float:
    key = js_str(DEFAULT_CONFIDENCE if value is None else value).lower()
    return CONFIDENCE.get(key, CONFIDENCE[DEFAULT_CONFIDENCE])


def status_weight(value) -> float:
    key = js_str(DEFAULT_STATUS if value is None else value).lower()
    return STATUS_WEIGHT.get(key, 1.0)
