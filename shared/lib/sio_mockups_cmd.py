"""sio_mockups_cmd — `sio-docs mockups`: list the mockup state of every screen, exempt many at once, name the pack
(R-DOCS-031, F-DOCS-12). The state of a screen comes from sio_mockups (R-DOCS-030). Neither write command releases
anything: the exemptions are released by the caller's `release --bump patch --tier <tier>`. Standard library only.

`mockups exempt` changes many items, so it checks every item before it writes any (C3). `record_change` is passed in
by sio_docs, which owns it (importing it here would make a cycle)."""
from __future__ import annotations

import datetime as _dt
import json
import shutil
from pathlib import Path

from sio_items import copy_binaries, read_state, state_hash, tracking, write_state
from sio_tiers import current_pins, load_project, load_tier
from sio_build import pages_module
from sio_mockups import exemption, live, mockup_file, state, tier_pack


def screen_tier(root: Path, name: str | None) -> tuple[str, object]:
    """The named tier, or the tier with a `screens` collection (C1)."""
    tiers = load_project(root)["tiers"]
    if name is None:
        name = next((n for n, c in tiers.items() if "screens" in (c.get("collections") or {})), None)
        if name is None:
            raise SystemExit("mockups: no tier has a screens collection; name one with --tier")
    elif name not in tiers:
        raise SystemExit(f"mockups: no tier {name} (tiers: {', '.join(tiers)})")
    t = load_tier(root, name)
    if "screens" not in t.collections:
        raise SystemExit(f"mockups: tier {name} has no screens collection")
    return name, t


def screens_of(t) -> list:
    nat = pages_module().natural
    return sorted((i for i in t.items.values() if i.kind == "screens" and live(i)), key=lambda i: nat(i.id))


def cmd_list(t) -> None:
    pack, _ = tier_pack(t.cfg)
    rows, counts = [], {"drawn": 0, "exempt": 0, "missing": 0}
    for s in screens_of(t):
        st = state(s)
        counts[st] += 1
        row = {"id": s.id, "state": st}
        if st == "drawn":
            row["file"] = mockup_file(s.state.files)
        elif st == "exempt":
            row["reason"] = s.meta["mockup"].strip().split(None, 2)[2]
        rows.append(row)
    print(json.dumps({"tier": t.name, "pack": pack, "screens": rows, "counts": counts}, indent=1, ensure_ascii=False))


def _refusals(t, a, ids: list[str]) -> list[str]:
    """Every reason the command cannot run, found before anything is written (C3)."""
    reason = (a.reason or "")
    if not reason.strip():
        return ["--reason is empty"]
    if "\n" in reason or "\r" in reason:
        return ["--reason must be one line"]
    if not a.issue or not str(a.issue).strip().lstrip("#").isdigit():
        return ["--issue <n> is required (the issue number the exemption is recorded under)"]
    if ids and a.missing:
        return ["name screens or use --missing, not both"]
    if not ids and not a.missing:
        return ["name the screens to exempt, or use --missing"]
    out = []
    for i in ids:
        it = t.items.get(i)
        if it is None or it.kind != "screens":
            out.append(f"{i}: not a screen of tier {t.name}")
            continue
        out += _blocked(t, it)
    if a.missing:
        out += [m for it in screens_of(t) if state(it) == "missing" for m in _blocked(t, it)]
    return out


def _blocked(t, it) -> list[str]:
    """Why a screen cannot be given an exemption (nothing is overwritten)."""
    if not live(it):
        return [f"{it.id}: is {it.meta.get('status')}"]
    if state(it) == "drawn":
        return [f"{it.id}: has a mockup ({mockup_file(it.state.files)})"]
    if exemption(it.meta)[1]:
        return [f"{it.id}: is already exempt ({it.meta['mockup'].strip()}); edit it with draft and record"]
    if "mockup" in it.meta:
        return [f"{it.id}: has an invalid mockup: value; correct it with draft and record"]
    d = it.folder / ".draft"
    if (d / it.primary).exists():
        dr = read_state(d, it.primary, set(), *tracking(t.cfg))
        if "mockup" in dr.meta or mockup_file(dr.files):
            return [f"{it.id}: its open draft already has a mockup or a mockup: key"]
    return []


def cmd_exempt(t, a, record_change) -> None:
    ids = list(a.ids or [])
    bad = _refusals(t, a, ids)
    if bad:
        raise SystemExit("mockups exempt: nothing written:\n  " + "\n  ".join(bad))
    targets = [t.items[i] for i in ids] if ids else [s for s in screens_of(t) if state(s) == "missing"]
    value = f"none — {a.reason.strip()}"
    head = {"kind": "editorial", "version": "pending", "date": _dt.date.today().isoformat(),
            "issue": str(a.issue).strip().lstrip("#"),
            "summary": f"mockup exemption: {a.reason.strip()} (#{str(a.issue).strip().lstrip('#')})"}
    pins = current_pins(t)
    if pins:
        head["pins"] = pins
    done = {"in_place": [], "recorded": []}
    for it in targets:
        d = it.folder / ".draft"
        if d.exists():                                          # its open draft is edited and recorded
            new = read_state(d, it.primary, set(), *tracking(t.cfg))
            new.meta["id"] = it.meta["id"]
            new.meta["mockup"] = value
            record_change(it, new, head)
            copy_binaries(new, d, it.folder)
            shutil.rmtree(d)
            done["recorded"].append(it.id)
        elif it.meta.get("version") == "pending" and not it.crs:   # never released: edited in place
            it.meta["mockup"] = value
            if it.meta.get("hash"):
                it.meta["hash"] = state_hash(it.state)
            write_state(it.folder, it.primary, it.state)
            done["in_place"].append(it.id)
        else:                                                   # released: what draft + record do
            new = it.state.copy()
            new.meta["mockup"] = value
            record_change(it, new, head)
            done["recorded"].append(it.id)
    print(json.dumps({"tier": t.name, "exempted": len(targets), **done,
                      "next": f"release them with: release --bump patch --tier {t.name} --summary \"…\""}, indent=1))


def cmd_pack(root: Path, t, a) -> None:
    pack, errs = tier_pack({"mockups": {"pack": a.pack}})
    if errs:
        raise SystemExit(f"mockups pack: {a.pack!r} is not a pack id: lower-case letters, digits and hyphens")
    missing = [s.id for s in screens_of(t) if state(s) == "missing"]
    if missing:
        raise SystemExit(f"mockups pack: {len(missing)} screen(s) have neither a mockup nor an exemption: {', '.join(missing)}\n"
                         'exempt them with: sio-docs mockups exempt --missing --reason "<text>" --issue <n>   '
                         "(or draw them), release, then name the pack")
    checked = False
    try:
        from mockitdown.packs import registry
        known = list(registry(()).ids())
        checked = True
    except Exception:                                             # not installed, or an API this code does not know
        known = []
    if checked and a.pack not in known:
        raise SystemExit(f"mockups pack: mockitdown has no pack {a.pack!r}; it has: {', '.join(known)}")
    path = root / ".specitout" / "docs.json"
    text = path.read_text()
    proj = json.loads(text)
    proj["tiers"][t.name].setdefault("mockups", {})
    if not isinstance(proj["tiers"][t.name]["mockups"], dict):
        proj["tiers"][t.name]["mockups"] = {}
    proj["tiers"][t.name]["mockups"]["pack"] = a.pack
    path.write_text(json.dumps(proj, indent=2, ensure_ascii=False) + ("\n" if text.endswith("\n") else ""))
    print(json.dumps({"tier": t.name, "pack": a.pack, "pack_checked": checked}))


def cmd_mockups(root: Path, a, record_change) -> None:
    _, t = screen_tier(root, a.tier)
    if a.op == "exempt":
        cmd_exempt(t, a, record_change)
    elif a.op == "pack":
        cmd_pack(root, t, a)
    else:
        cmd_list(t)
