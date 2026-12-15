"""sio_items — the item format of the SpecItOut documents tool: flat front matter, numbered clauses,
State and Item, the tracked files of an item, and the one-file bundle. Split out of sio_docs.py.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path




# ---------------------------------------------------------------------------
# Flat front matter: `key: scalar` or `key: [a, b]`. Deliberately a subset of YAML,
# so it parses without a dependency and an agent cannot write a structure the tool
# would misread.
# ---------------------------------------------------------------------------

_NEEDS_QUOTE = re.compile(r'(^[\s\[\]{}#&*!|>\'"%@`,-])|(: )|(\s#)|(\s$)|^$')


def _scalar_out(v) -> str:
    if v is None:
        return "~"
    s = str(v)
    return json.dumps(s, ensure_ascii=False) if _NEEDS_QUOTE.search(s) else s


def _scalar_in(s: str):
    s = s.strip()
    if s == "~" or s == "":
        return None
    if s.startswith('"'):
        return json.loads(s)
    return s


def _split_list(s: str) -> list[str]:
    out, cur, q = [], "", False
    for ch in s:
        if ch == '"' and not cur.endswith("\\"):
            q = not q
        if ch == "," and not q:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur)
    return [_scalar_in(x) for x in out]


def parse_fm(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 3)
    if end == -1:
        if text.endswith("\n---"):
            end = len(text) - 4
        else:
            return {}, text
    meta: dict = {}
    for line in text[4:end].split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        k, _, v = line.partition(":")
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            meta[k.strip()] = _split_list(v[1:-1])
        else:
            meta[k.strip()] = _scalar_in(v)
    return meta, text[end + 5:]


def dump_fm(meta: dict) -> str:
    lines = ["---"]
    for k, v in meta.items():
        if isinstance(v, list):
            lines.append(f"{k}: [{', '.join(_scalar_out(x) for x in v)}]")
        else:
            lines.append(f"{k}: {_scalar_out(v)}")
    lines.append("---")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Clauses: `C3: text` one per line; continuation lines start with two spaces.
# Labels are permanent within an item and never reused, so `R-WS-001.C3` is a
# citable address and a change can say exactly which clause it touched.
# ---------------------------------------------------------------------------

CLAUSE = re.compile(r"^([A-Z]{1,3}\d+):\s?(.*)$")


def parse_clauses(body: str) -> list[tuple[str, str]]:
    out: list[list[str]] = []
    for line in body.split("\n"):
        m = CLAUSE.match(line)
        if m:
            out.append([m.group(1), m.group(2)])
        elif line.startswith("  ") and out:
            out[-1][1] += "\n" + line[2:]
        elif line.strip() and not line.startswith("#"):
            # Free text outside a clause is not addressable; keep it as a note clause.
            out.append([f"N{sum(1 for c in out if c[0].startswith('N')) + 1}", line.strip()])
    return [(a, b) for a, b in out]


def dump_clauses(clauses: list[tuple[str, str]]) -> str:
    return "".join(f"{lab}: {txt.replace(chr(10), chr(10) + '  ')}\n" for lab, txt in clauses)


def next_label(prefix: str, used: set[str]) -> str:
    n = 1 + max([int(u[len(prefix):]) for u in used if u.startswith(prefix) and u[len(prefix):].isdigit()] or [0])
    return f"{prefix}{n}"


# ---------------------------------------------------------------------------
# Items
# ---------------------------------------------------------------------------

DERIVED = {"id", "version", "rev", "hash", "date", "refs", "pins"}   # never diffed; written by the tool
REF = re.compile(r"\b(?:R|F|A|M|UC|UX|ADR|FL|SCR|DLG|UXR|UXD|UXQ)-(?:[A-Z]+-)?\d+\b")


def derive_refs(st: State) -> list[str]:
    """Every item ID the clauses cite: kept in front matter for impact analysis, never authored."""
    txt = dump_clauses(st.clauses)
    return sorted(set(REF.findall(txt)) - {st.meta.get("id")})
PLACEMENT = {"slot", "order"}                          # layout only; no change record needed
RESERVED = {"base.md"}
CR_FILE = re.compile(r"^CR-(\d+)\.md$")


@dataclass
class State:
    meta: dict
    clauses: list[tuple[str, str]]
    files: dict[str, str]          # tracked secondary files: relative path -> text

    def copy(self) -> "State":
        return State(dict(self.meta), list(self.clauses), dict(self.files))


def normative_meta(meta: dict) -> dict:
    return {k: v for k, v in meta.items() if k not in DERIVED and k not in PLACEMENT}


def state_hash(st: State) -> str:
    h = hashlib.sha256()
    h.update(json.dumps(normative_meta(st.meta), sort_keys=True, ensure_ascii=False).encode())
    h.update(dump_clauses(st.clauses).encode())
    for p in sorted(st.files):
        h.update(f"\0{p}\0".encode() + st.files[p].encode())
    return h.hexdigest()[:12]


@dataclass
class Item:
    id: str
    kind: str                       # collection name
    folder: Path
    primary: str                    # requirement.md, element.md, ...
    state: State
    crs: list[tuple[int, dict, str]] = field(default_factory=list)   # (n, meta, text)

    @property
    def meta(self) -> dict:
        return self.state.meta


BINARY_MARK = "\0binary sha256:"   # a tracked binary file (an image mockup) is versioned by its hash (P79, D44)


def tracking(cfg: dict) -> tuple[tuple, tuple]:
    """The tier's tracked file suffixes: text (diffed in change records) and binary (recorded by hash)."""
    return tuple(cfg.get("tracked", [".md"])), tuple(cfg.get("tracked_binary", []))


def tracked_files(folder: Path, primary: str, item_dirs: set[Path], suffixes: tuple = (".md",),
                  binary: tuple = ()) -> dict[str, str]:
    files = {}
    for p in sorted(folder.rglob("*")):
        if not p.is_file() or p.name == ".DS_Store" or p.suffix.lower() not in suffixes + binary:
            continue
        rel = p.relative_to(folder).as_posix()
        if rel == primary or rel in RESERVED or CR_FILE.match(rel) or rel.startswith(".draft/"):
            continue
        if any(d != folder and folder in d.parents and d in p.parents for d in item_dirs):
            continue   # belongs to an item nested below this one (a scoped item)
        if p.suffix.lower() in binary:
            files[rel] = BINARY_MARK + hashlib.sha256(p.read_bytes()).hexdigest()[:16] + "\n"
        else:
            files[rel] = p.read_text()
    return files


def read_state(folder: Path, primary: str, item_dirs: set[Path], suffixes: tuple = (".md",),
               binary: tuple = ()) -> State:
    meta, body = parse_fm((folder / primary).read_text())
    return State(meta, parse_clauses(body), tracked_files(folder, primary, item_dirs, suffixes, binary))


def copy_binaries(st: State, src: Path, dst: Path) -> None:
    """Binary tracked files are not written from a state (it holds only their hash): copy them."""
    for rel, v in st.files.items():
        if v.startswith(BINARY_MARK) and (src / rel).exists():
            (dst / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / rel, dst / rel)


def write_state(folder: Path, primary: str, st: State) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / primary).write_text(dump_fm(st.meta) + "\n" + dump_clauses(st.clauses))
    for rel, text in st.files.items():
        if text.startswith(BINARY_MARK):
            continue
        p = folder / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)


# base.md bundles the primary file and every tracked file, so one snapshot is enough
# to replay the whole item.
FILE_MARK = re.compile(r"^<!-- file: (.+?) -->$", re.M)


def dump_bundle(st: State) -> str:
    out = dump_fm(st.meta) + "\n" + dump_clauses(st.clauses)
    for rel in sorted(st.files):
        out += f"<!-- file: {rel} -->\n{st.files[rel]}"
        if not st.files[rel].endswith("\n"):
            out += "\n<!-- no newline -->\n"
    return out


def parse_bundle(text: str) -> State:
    parts = FILE_MARK.split(text)
    meta, body = parse_fm(parts[0])
    files = {}
    for i in range(1, len(parts), 2):
        content = parts[i + 1][1:] if parts[i + 1].startswith("\n") else parts[i + 1]
        if content.endswith("\n<!-- no newline -->\n"):
            content = content[: -len("\n<!-- no newline -->\n")]
        files[parts[i]] = content
    return State(meta, parse_clauses(body), files)
