"""Issue vocabulary and the rules the client enforces.

Source of truth: the specification's process/issue-labels.md and
app/formats/local-issue-format.md. Every rule here is enforced in code rather than
left to convention — a gate that depends on every agent remembering it is not a gate.
"""

from __future__ import annotations

import re

# `clarification` (1.4.0): the reporter asks what the spec means. Same lifecycle as `correction`.
SPEC_TYPES = ("requirement", "revision", "correction", "clarification", "architecture")
IMPL_TYPES = ("spec-sync", "feature", "bug", "test")
# The definition and design tiers (P66, P79) are document tiers like the specification: same lifecycle,
# their own types. `feature` is both a definition type and an implementation type; in a repository that
# holds the implementation too (the standalone layout) it is the implementation's.
DEF_TYPES = ("feature", "change-request", "correction", "clarification", "spike")
# `design-request` (P79 rev 2): a design change no feature drives (usability feedback, a design-system rule,
# a report against the built UI); it cites design items, not features.
DESIGN_TYPES = ("design", "design-request", "revision", "correction", "clarification")
TYPES = tuple(dict.fromkeys(SPEC_TYPES + IMPL_TYPES + DEF_TYPES + DESIGN_TYPES))

# `under-review` is shared since 1.9.0: an agent-filed issue starts there in either
# repository — it is waiting on a person, and asking an agent to review what an agent
# wrote is a round trip that adds nothing.
SHARED_LIFECYCLE = ("triage", "needs-clarification", "feedback-provided", "under-review",
                    "approved", "blocked", "deferred")
SPEC_LIFECYCLE = ("applied",)
# `implemented` (1.22.0): the change already exists, committed and cited by the issue's
# `implemented-by` links; Verify is next, with no human code decision before it.
IMPL_LIFECYCLE = ("diagnosed", "spec-gap", "ready", "in-progress", "in-review", "implemented",
                  "verified", "spec-drift")
LIFECYCLE = SHARED_LIFECYCLE + SPEC_LIFECYCLE + IMPL_LIFECYCLE

# A project declares its kind in .specitout/sdd.json; the kind decides which types and
# lifecycle labels are valid there (R-ISSUE-009).
# A repository may hold several tiers (`kind` is then a list): each issue takes the kind of its type.
KINDS = ("definition", "design", "specification", "implementation")
DOC_KINDS = ("specification", "design", "definition")     # one lifecycle; checked in this order
KIND_TYPES = {"definition": DEF_TYPES, "design": DESIGN_TYPES, "specification": SPEC_TYPES,
              "implementation": IMPL_TYPES}
KIND_LIFECYCLE = {"definition": SHARED_LIFECYCLE + SPEC_LIFECYCLE, "design": SHARED_LIFECYCLE + SPEC_LIFECYCLE,
                  "specification": SHARED_LIFECYCLE + SPEC_LIFECYCLE,
                  "implementation": SHARED_LIFECYCLE + IMPL_LIFECYCLE}


def issue_kind(kinds, t: str) -> str:
    """The tier an issue of type `t` belongs to in a repository holding `kinds`."""
    kinds = (kinds,) if isinstance(kinds, str) else tuple(kinds)
    if "implementation" in kinds and t in IMPL_TYPES:
        return "implementation"
    for k in DOC_KINDS:
        if k in kinds and t in KIND_TYPES[k]:
            return k
    return "implementation" if "implementation" in kinds else kinds[0]


def is_impl_issue(kinds, t: str) -> bool:
    return issue_kind(kinds, t) == "implementation"


def kinds_types(kinds) -> tuple:
    return tuple(dict.fromkeys(t for k in kinds for t in KIND_TYPES[k]))


def kinds_lifecycle(kinds) -> tuple:
    return tuple(dict.fromkeys(lab for k in kinds for lab in KIND_LIFECYCLE[k]))

# A human comment on an open specification issue sets `feedback-provided` (R-ISSUE-011) —
# except over these, which record a human decision or a settled outcome.
FEEDBACK_LABEL = "feedback-provided"
FEEDBACK_PROTECTED = ("approved", "applied", "deferred")

# Types a page note may be promoted to (process/clients.md, `sio notes promote`): the spec
# types on a specification site, `bug` on an implementation site (R-DOC-010).
PROMOTE_TYPES = ("correction", "requirement", "clarification", "bug")

HUMAN_ONLY = ("approved",)
# "agent, after approved" in the label reference: an agent may only move to these from the
# labels listed, so it can never skip the human gate on the way to done. `verified` may also
# follow `implemented` (1.22.0): work filed as already committed has its human gate at the
# developer's sign-off on `verified`, not before verification.
AFTER_APPROVED = {"applied": ("approved",), "verified": ("approved", "implemented")}

# In an implementation project `approved` means only a change signed off after `in-review`,
# so the client refuses it from any other label, from any actor (R-ISSUE-008, 1.22.0).
# Accepting an agent-filed issue at `under-review` moves it to `ready` instead (R-ISSUE-020).
IMPL_APPROVED_FROM = ("in-review",)

# `implemented` says the change exists; the `implemented-by` link names the commit that
# shows it. The client refuses the label on an issue without one (R-ISSUE-008).
IMPLEMENTED_LABEL = "implemented"
IMPLEMENTED_BY = "implemented-by"
SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")

# Priority, set by the queue analyst or by hand; ordered most urgent first.
PRIORITIES = ("critical", "high", "medium", "low")

# Label colours for a forge, grouped by what the state MEANS rather than by name, so both
# repositories read alike and the forge matches the app's own card borders: waiting on a
# person is amber, agreed and ready is blue, in progress purple, done green, stuck red.
LIFECYCLE_COLOURS = {
    "triage": "9e9e9e",
    "needs-clarification": "e8a33d", "feedback-provided": "e8c53d",
    "under-review": "e8a33d", "in-review": "e8a33d",
    "approved": "2f6fd0", "ready": "2f6fd0", "diagnosed": "2f6fd0",
    "in-progress": "8a5cd0", "implemented": "8a5cd0",
    "verified": "3aa655", "applied": "3aa655",
    "blocked": "c8402f", "spec-gap": "c8402f", "spec-drift": "c8402f",
    "deferred": "7a7a7a",
}
TOPICAL_COLOUR = "d9dbe0"

STATES = ("open", "closed")
CLOSE_REASONS = ("completed", "not_planned")

ACTOR_RE = re.compile(r"^(human|agent):[A-Za-z0-9._-]+$")

ISSUE_KEY_ORDER = [
    "id", "title", "type", "state", "state-reason", "labels", "assignees", "milestone",
    "locked", "priority", "depends-on", "spec-version", "spec-refs", "links", "anchor",
    "created", "created-by", "modified",
    "modified-by", "closed", "closed-by", "forge", "forge-number", "forge-url",
    # Written only by two-way sync on a forge-backed project (R-ISSUE-024..025).
    "baseline", "pending", "conflicts",
]
COMMENT_KEY_ORDER = ["issue", "id", "created", "created-by", "modified", "modified-by", "forge-id"]
NOTE_KEY_ORDER = ["id", "page", "anchor", "promoted-to", "created", "created-by"]

# The anchor structure (app/formats/local-issue-format.md#the-anchor-field).
ANCHOR_KEYS = ("page", "heading-path", "block", "quote", "spec-version")
DOCS_COMMIT = "docs-commit"
BLOCK_TYPES = ("heading", "paragraph", "list-item", "table", "code", "requirement")
# "the first ~120 characters": some slack for a word boundary, but a quote is never a body.
QUOTE_MAX = 200


class IssueError(Exception):
    """A request the client refuses. Carries a message fit to show the caller."""


# A reported bug may be filed with no spec references: the reporter usually cannot know
# which requirement it violates. Identifying that is the reviewer's job, recorded as an
# analysis comment. These are the lifecycle labels a bug can only reach once that has
# happened — i.e. once it has spec refs AND at least one comment (R-ISSUE-008, 1.2.0).
BUG_POST_DIAGNOSIS = {"diagnosed", "spec-gap", "ready", "in-progress", "in-review",
                      "implemented", "approved", "verified", "spec-drift"}


def requires_spec_refs_at_creation(t: str, impl: bool | None = None) -> bool:
    return (is_impl_type(t) if impl is None else impl) and t != "bug"


def is_impl_type(t: str) -> bool:
    return t in IMPL_TYPES


def require_actor(actor: str | None) -> str:
    if not actor:
        raise IssueError("a write requires an actor: pass --actor or set SPECITOUT_ACTOR "
                         "(human:<name> or agent:<name>)")
    if not ACTOR_RE.match(actor):
        raise IssueError(f"invalid actor {actor!r}: expected human:<name> or agent:<name>")
    return actor


def is_agent(actor: str) -> bool:
    return actor.startswith("agent:")


def validate_type(t: str) -> None:
    if t not in TYPES:
        raise IssueError(f"unknown type {t!r}; expected one of {', '.join(TYPES)}")


def _a(kind: str) -> str:
    return f"an {kind}" if kind[:1] in "aeiou" else f"a {kind}"


def kinds_name(kinds) -> str:
    kinds = (kinds,) if isinstance(kinds, str) else tuple(kinds)
    return kinds[0] if len(kinds) == 1 else " + ".join(kinds)


def validate_type_for_kind(t: str, kinds) -> None:
    validate_type(t)
    kinds = (kinds,) if isinstance(kinds, str) else tuple(kinds)
    if t not in kinds_types(kinds):
        raise IssueError(f"{t!r} is not an issue type of {_a(kinds_name(kinds))} project; expected one of "
                         f"{', '.join(kinds_types(kinds))} (R-ISSUE-009)")


def validate_lifecycle_for_kind(label: str, kinds) -> None:
    kinds = (kinds,) if isinstance(kinds, str) else tuple(kinds)
    if label in LIFECYCLE and label not in kinds_lifecycle(kinds):
        raise IssueError(f"{label!r} is not a lifecycle label of {_a(kinds_name(kinds))} project; valid labels are "
                         f"{', '.join(kinds_lifecycle(kinds))} (R-ISSUE-009)")


def valid_page(page) -> str:
    """A path relative to the spec's docs/ — never absolute, never escaping it."""
    if not isinstance(page, str) or not page.strip():
        raise IssueError("a page is required: a path relative to the spec's docs/, e.g. app/monitoring.md")
    page = page.strip()
    if page.startswith("/") or "\\" in page or ".." in page.split("/") or "#" in page:
        raise IssueError(f"invalid page {page!r}: expected a path relative to the spec's docs/, "
                         "without '..' or an anchor")
    return page


def validate_anchor(anchor) -> dict:
    """Check an anchor and return it with its keys in canonical order.

    Strict on purpose: an anchor that cannot be followed back to its block is worse than
    none, because the reviewing agent would read the wrong passage with confidence.
    """
    if not isinstance(anchor, dict):
        raise IssueError("an anchor must be a JSON object with " + ", ".join(ANCHOR_KEYS))
    # An implementation-site anchor records the `docs` branch commit the page was built from
    # in place of the spec version: an implementation site has no spec version (R-DOC-012).
    site = DOCS_COMMIT if DOCS_COMMIT in anchor else "spec-version"
    keys = ANCHOR_KEYS[:-1] + (site,)
    missing = [k for k in keys if k not in anchor]
    unknown = [k for k in anchor if k not in keys]
    if missing or unknown:
        raise IssueError("invalid anchor: " + "; ".join(
            ([f"missing {', '.join(missing)}"] if missing else []) +
            ([f"unknown {', '.join(unknown)}"] if unknown else [])) +
            f" (expected {', '.join(ANCHOR_KEYS)}, or {DOCS_COMMIT} in place of spec-version on an "
            "implementation site; see app/formats/local-issue-format.md#the-anchor-field)")
    hp = anchor["heading-path"]
    if not isinstance(hp, list) or not all(isinstance(h, str) and h.strip() for h in hp):
        raise IssueError("invalid anchor: heading-path must be a list of heading texts, outermost first")
    block = anchor["block"]
    if not isinstance(block, dict) or set(block) != {"type", "index"}:
        raise IssueError("invalid anchor: block must be {type, index}")
    if block["type"] not in BLOCK_TYPES:
        raise IssueError(f"invalid anchor: block type {block['type']!r}; expected one of {', '.join(BLOCK_TYPES)}")
    if not isinstance(block["index"], int) or isinstance(block["index"], bool) or block["index"] < 0:
        raise IssueError("invalid anchor: block index must be a zero-based integer")
    quote = anchor["quote"]
    if not isinstance(quote, str) or not quote.strip() or "\n" in quote or len(quote) > QUOTE_MAX:
        raise IssueError(f"invalid anchor: quote must be the block's opening text on one line, "
                         f"at most {QUOTE_MAX} characters (~120 recommended)")
    out = {"page": valid_page(anchor["page"]), "heading-path": list(hp),
           "block": {"type": block["type"], "index": block["index"]}, "quote": quote}
    if site == DOCS_COMMIT:
        commit = anchor[DOCS_COMMIT]
        if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{7,40}", commit):
            raise IssueError(f"invalid anchor: {DOCS_COMMIT} must be the docs branch commit the page was "
                             "built from, as a hex SHA of 7 to 40 characters")
        out[DOCS_COMMIT] = commit
        return out
    version = anchor["spec-version"]
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise IssueError("invalid anchor: spec-version must be the spec version as a string, e.g. \"1.4.0\"")
    out["spec-version"] = version
    return out


DEPENDS_RE = re.compile(r"^(?:([A-Za-z0-9._-]+)#)?([1-9][0-9]*)$")


def validate_priority(value):
    """`None` clears it; anything else must be one of PRIORITIES."""
    if value is None:
        return None
    value = str(value).strip().lower()
    if value in ("", "none"):
        return None
    if value not in PRIORITIES:
        raise IssueError(f"unknown priority {value!r}; expected one of {', '.join(PRIORITIES)}")
    return value


def validate_depends_on(values, *, project_name: str, self_id: int | None = None) -> list[str]:
    """Normalise dependency references to `<project>#<id>`.

    A bare number means this project. Cross-project references are allowed — an
    implementation issue commonly waits on a specification issue — and are not resolved
    here: the target may live in a repository this machine has not indexed yet.
    """
    out: list[str] = []
    for raw in values or []:
        text = str(raw).strip()
        match = DEPENDS_RE.match(text)
        if not match:
            raise IssueError(f"invalid dependency {raw!r}: expected <id> or <project>#<id>, e.g. 12 "
                             "or SpecItOut-Specification#4")
        name, number = match.group(1) or project_name, int(match.group(2))
        ref = f"{name}#{number}"
        if self_id is not None and name == project_name and number == self_id:
            raise IssueError("an issue cannot depend on itself")
        if ref not in out:
            out.append(ref)
    return out


def lifecycle_of(labels: list[str]) -> str | None:
    found = [label for label in labels or [] if label in LIFECYCLE]
    return found[0] if found else None


def topical(labels: list[str]) -> list[str]:
    return [label for label in labels or [] if label not in LIFECYCLE]


def validate_lifecycle_for_type(label: str, issue_type: str, impl: bool | None = None) -> None:
    if label not in LIFECYCLE:
        raise IssueError(f"{label!r} is not a lifecycle label; see process/issue-labels.md")
    impl = is_impl_type(issue_type) if impl is None else impl
    if label in SPEC_LIFECYCLE and impl:
        raise IssueError(f"{label!r} is a specification-repository label; this is a {issue_type} issue")
    if label in IMPL_LIFECYCLE and not impl:
        raise IssueError(f"{label!r} is an implementation-repository label; this is a {issue_type} issue")


def has_implemented_by(links) -> bool:
    return any(isinstance(link, dict) and link.get("rel") == IMPLEMENTED_BY and link.get("target")
               for link in links or [])


def validate_links(links) -> list[dict]:
    """An `implemented-by` link targets a commit SHA in the issue's own repository
    (app/formats/local-issue-format.md); other relations are left as given."""
    out = []
    for link in links or []:
        if not isinstance(link, dict) or not link.get("rel") or not link.get("target"):
            raise IssueError(f"invalid link {link!r}: expected {{rel, target}}")
        if link["rel"] == IMPLEMENTED_BY and not SHA_RE.match(str(link["target"])):
            raise IssueError(f"an {IMPLEMENTED_BY} link targets a commit SHA in this repository "
                             f"(7 to 40 lowercase hex digits), not {link['target']!r}")
        out.append(link)
    return out


def starting_label(actor: str, issue_type: str, kind: str, links=None) -> str:
    """The lifecycle label `create` opens an issue at (R-ISSUE-008; process/issue-labels.md
    #transitions-worth-stating-explicitly). It follows the actor — `triage` for a person,
    `under-review` for an agent, who has already assessed what it files — with two exceptions
    for an agent in an implementation project: a `bug` opens at `triage`, because it cannot
    arrive diagnosed, and an issue filed with an `implemented-by` link opens at `implemented`,
    because the work already exists."""
    if not is_agent(actor):
        return "triage"
    if kind == "implementation" and has_implemented_by(links):
        return IMPLEMENTED_LABEL
    if kind == "implementation" and issue_type == "bug":
        return "triage"
    return "under-review"


def check_lifecycle_transition(current: str | None, new: str, actor: str,
                               kind: str | None = None, links=None) -> None:
    if new in HUMAN_ONLY and is_agent(actor):
        raise IssueError(f"{new!r} may only be applied by a human: AI never self-approves a spec "
                         "change or a merge (process/issue-labels.md#human-only-labels)")
    if new == "approved" and kind == "implementation" and current not in IMPL_APPROVED_FROM:
        raise IssueError(f"'approved' in an implementation project signs off a change awaiting a "
                         f"human code decision, so it is set only from 'in-review' (the current "
                         f"label is {current!r}). To accept an issue at 'under-review', move it to "
                         "'ready' (R-ISSUE-008, R-ISSUE-020)")
    if new == IMPLEMENTED_LABEL and not has_implemented_by(links):
        raise IssueError(f"{IMPLEMENTED_LABEL!r} says the change already exists, and needs an "
                         f"{IMPLEMENTED_BY} link naming the commit that shows it; this issue has "
                         "none (R-ISSUE-008)")
    after = AFTER_APPROVED.get(new)
    if after and is_agent(actor) and current not in after:
        raise IssueError(f"an agent may only set {new!r} after a human has set 'approved'"
                         + (f" or on an issue at {after[1]!r}" if len(after) > 1 else "")
                         + f" (current lifecycle label is {current!r})")


def merge_actor(existing: list[str] | None, actor: str) -> list[str]:
    out = list(existing or [])
    if actor not in out:
        out.append(actor)
    return out
