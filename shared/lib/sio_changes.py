"""sio_changes — change records of the SpecItOut documents tool: word diffs, clause operations,
unified diffs and patches, and CR-n files (make, parse, apply). Split out of sio_docs.py.
"""

from __future__ import annotations

import difflib
import re

from sio_items import State, _scalar_out, _split_list, dump_fm, normative_meta, parse_fm, state_hash


# ---------------------------------------------------------------------------
# Change records. A CR holds
#   ## Clauses   operations keyed by clause label, never by line number:
#                @ C2 replace / @ C9 insert after C8 / @ C4 delete / @ meta.title / @ order
#   ## Files     a git-style unified diff of each tracked file that changed
# Applying checks every `-` line against the current text, so a CR written against a
# different state is refused rather than silently misapplied.
# ---------------------------------------------------------------------------

def _fmt_val(v) -> str:
    if v is None:
        return "~"
    if isinstance(v, list):
        return "[" + ", ".join(_scalar_out(x) for x in v) + "]"
    return str(v)


def _parse_val(s: str):
    s = s.strip()
    if s == "~":
        return None
    if s.startswith("[") and s.endswith("]"):
        return _split_list(s[1:-1])
    return s


def _lines(prefix: str, text: str) -> list[str]:
    return [f"{prefix} {ln}" if ln else prefix for ln in text.split("\n")]


_WTOK = re.compile(r"\S+|\s+")
_MARK = ("[-", "-]", "{+", "+}")


def word_diff(a: str, b: str) -> str | None:
    """Lossless inline diff: common text once, [-removed-] and {+added+}. Both sides can be
    rebuilt from it, so an `edit` operation is as safe to apply as a full `replace` while
    costing a fraction of the tokens. None when a rewrite would make it harder to read."""
    if any(m in a or m in b for m in _MARK):
        return None
    ta, tb = _WTOK.findall(a), _WTOK.findall(b)
    sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
    if sm.ratio() < 0.5:
        return None
    out = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            out.append("".join(ta[i1:i2]))
        else:
            if i2 > i1:
                out.append("[-" + "".join(ta[i1:i2]) + "-]")
            if j2 > j1:
                out.append("{+" + "".join(tb[j1:j2]) + "+}")
    return "".join(out)


def word_sides(w: str) -> tuple[str, str]:
    old = re.sub(r"\{\+.*?\+\}", "", w, flags=re.S)
    old = re.sub(r"\[-(.*?)-\]", r"\1", old, flags=re.S)
    new = re.sub(r"\[-.*?-\]", "", w, flags=re.S)
    new = re.sub(r"\{\+(.*?)\+\}", r"\1", new, flags=re.S)
    return old, new


def clause_ops(old: State, new: State) -> str:
    out: list[str] = []
    om, nm = normative_meta(old.meta), normative_meta(new.meta)
    for k in list(om) + [k for k in nm if k not in om]:
        if om.get(k) != nm.get(k):
            out += [f"@ meta.{k}", f"- {_fmt_val(om.get(k))}", f"+ {_fmt_val(nm.get(k))}"]
    oc, nc = dict(old.clauses), dict(new.clauses)
    prev = "^"
    for lab, txt in new.clauses:
        if lab not in oc:
            out += [f"@ {lab} insert after {prev}"] + _lines("+", txt)
        elif oc[lab] != txt:
            w = word_diff(oc[lab], txt)
            if w is not None:
                out += [f"@ {lab} edit"] + _lines("~", w)
            else:
                out += [f"@ {lab} replace"] + _lines("-", oc[lab]) + _lines("+", txt)
        prev = lab
    for lab, txt in old.clauses:
        if lab not in nc:
            out += [f"@ {lab} delete"] + _lines("-", txt)
    # Order of surviving clauses, only when it differs from what the operations imply.
    trial = apply_clause_ops(old.copy(), "\n".join(out), check=False, fix_order=False)
    if [l for l, _ in trial.clauses] != [l for l, _ in new.clauses]:
        out += ["@ order", "= " + " ".join(l for l, _ in new.clauses)]
    return "\n".join(out)


def _collect(block: list[str], sign: str) -> str | None:
    vals = [ln[2:] if ln.startswith(sign + " ") else "" for ln in block if ln == sign or ln.startswith(sign + " ")]
    return None if not vals else "\n".join(vals)


class ApplyError(Exception):
    pass


def apply_clause_ops(st: State, ops: str, check: bool = True, fix_order: bool = True) -> State:
    blocks: list[tuple[str, list[str]]] = []
    for ln in ops.split("\n"):
        if ln.startswith("@ "):
            blocks.append((ln[2:], []))
        elif blocks and (ln.startswith(("-", "+", "=", "~")) ):
            blocks[-1][1].append(ln)
    clauses = list(st.clauses)
    for head, body in blocks:
        old, new = _collect(body, "-"), _collect(body, "+")
        parts = head.split()
        if parts[0].startswith("meta."):
            k = parts[0][5:]
            if check and _fmt_val(st.meta.get(k)) != (old or "~").strip():
                raise ApplyError(f"meta.{k}: expected {old!r}, found {_fmt_val(st.meta.get(k))!r}")
            v = _parse_val(new or "~")
            if v is None:
                st.meta.pop(k, None)
            else:
                st.meta[k] = v
        elif parts[0] == "order":
            order = body[0][2:].split()
            byl = dict(clauses)
            clauses = [(l, byl[l]) for l in order]
        else:
            lab, op = parts[0], parts[1]
            idx = {l: i for i, (l, _) in enumerate(clauses)}
            if op == "edit":
                old, new = word_sides(_collect(body, "~") or "")
                op = "replace"
            if lab not in idx and op in ("replace", "delete"):
                raise ApplyError(f"{lab}: not present")
            if op == "replace":
                if check and clauses[idx[lab]][1] != old:
                    raise ApplyError(f"{lab}: text does not match the base of this change")
                clauses[idx[lab]] = (lab, new or "")
            elif op == "delete":
                if lab not in idx:
                    raise ApplyError(f"{lab}: not present")
                if check and clauses[idx[lab]][1] != old:
                    raise ApplyError(f"{lab}: text does not match the base of this change")
                del clauses[idx[lab]]
            elif op == "insert":
                after = parts[3]
                if lab in idx:
                    raise ApplyError(f"{lab}: already present")
                pos = 0 if after == "^" else idx.get(after, len(clauses) - 1) + 1
                clauses.insert(pos, (lab, new or ""))
    st.clauses = clauses
    return st


def udiff(rel: str, a: str | None, b: str | None) -> str:
    al = [] if a is None else a.splitlines(keepends=True)
    bl = [] if b is None else b.splitlines(keepends=True)
    fa = "/dev/null" if a is None else f"a/{rel}"
    fb = "/dev/null" if b is None else f"b/{rel}"
    out = []
    for ln in difflib.unified_diff(al, bl, fa, fb, n=1):
        if not ln.endswith("\n"):
            ln += "\n\\ No newline at end of file\n"
        out.append(ln)
    return "".join(out)


HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def upatch(a: str | None, diff: str) -> str | None:
    """Apply one file's unified diff. Context and removed lines are verified."""
    lines = diff.splitlines(keepends=True)
    if any(ln.startswith("+++ /dev/null") for ln in lines):
        return None
    src = [] if a is None else a.splitlines(keepends=True)
    out: list[str] = []
    pos = 0
    i = 0
    while i < len(lines):
        m = HUNK.match(lines[i])
        if not m:
            i += 1
            continue
        start = int(m.group(1)) - (0 if m.group(2) == "0" else 1)
        out += src[pos:start]
        pos = start
        i += 1
        while i < len(lines) and not lines[i].startswith("@@"):
            ln = lines[i]
            nl_follows = i + 1 < len(lines) and lines[i + 1].startswith("\\ No newline")
            body = ln[1:]
            if nl_follows and body.endswith("\n"):
                body = body[:-1]
            if ln.startswith(" ") or ln.startswith("-"):
                if pos >= len(src) or src[pos] != body:
                    raise ApplyError(f"patch context mismatch at line {pos + 1}")
                if ln.startswith(" "):
                    out.append(src[pos])
                pos += 1
            elif ln.startswith("+"):
                out.append(body)
            i += 2 if nl_follows else 1
    out += src[pos:]
    return "".join(out)


def split_file_diffs(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    cur = None
    for ln in text.splitlines(keepends=True):
        if ln.startswith("--- "):
            cur = ["", ln]
            continue
        if ln.startswith("+++ ") and cur is not None:
            a = cur[1][4:].strip()
            b = ln[4:].strip()
            rel = (b if b != "/dev/null" else a)[2:]
            cur[0] = rel
            cur.append(ln)
            out[rel] = "".join(cur[1:])
            continue
        if cur is not None and cur[0]:
            out[cur[0]] += ln
    return out


def make_cr(item_id: str, n: int, head: dict, old: State, new: State) -> str:
    ops = clause_ops(old, new)
    diffs = "".join(udiff(rel, old.files.get(rel), new.files.get(rel))
                    for rel in sorted(set(old.files) | set(new.files))
                    if old.files.get(rel) != new.files.get(rel))
    meta = {"id": f"{item_id}.CR-{n}", "target": item_id}
    meta.update(head)
    meta["from"] = state_hash(old)
    meta["to"] = state_hash(new)
    text = dump_fm(meta) + "\n## Clauses\n\n" + (ops + "\n" if ops else "(none)\n")
    text += "\n## Files\n\n" + (f"```diff\n{diffs}```\n" if diffs else "(none)\n")
    return text


def parse_cr(text: str) -> tuple[dict, str, dict[str, str]]:
    meta, body = parse_fm(text)
    ops = ""
    m = re.search(r"## Clauses\n\n(.*?)\n## Files", body, re.S)
    if m and m.group(1).strip() != "(none)":
        ops = m.group(1)
    diffs = {}
    m = re.search(r"## Files\n\n```diff\n(.*)```\n?$", body, re.S)
    if m:
        diffs = split_file_diffs(m.group(1))
    return meta, ops, diffs


def apply_cr(st: State, text: str) -> State:
    meta, ops, diffs = parse_cr(text)
    if state_hash(st) != meta.get("from"):
        raise ApplyError(f"{meta.get('id')}: base hash {state_hash(st)} != recorded from {meta.get('from')}")
    st = apply_clause_ops(st.copy(), ops)
    for rel, d in diffs.items():
        res = upatch(st.files.get(rel), d)
        if res is None:
            st.files.pop(rel, None)
        else:
            st.files[rel] = res
    if state_hash(st) != meta.get("to"):
        raise ApplyError(f"{meta.get('id')}: result hash {state_hash(st)} != recorded to {meta.get('to')}")
    return st
