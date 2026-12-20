"""The design gate (R-ISSUE-032, F-ISSUE-10): an implementation issue that cites a screen with neither a
mockup nor an exemption cannot reach `ready` or the work queue, once the design tier names a mockup pack.

Conservative by construction. Nothing is read unless the project's manifest lists tiers; the documents
library is imported only once a design tier naming a pack is found; and any failure to read the documents
(library missing, a tier that does not load) refuses nothing and is reported as `design_gate: unavailable:
<reason>` (C7). Called by the issue operations, so `vio issues`, `sio issues` and the HTTP API refuse alike (C8).
Only creation at `ready`, `label --set ready` and `enqueue --action implement` ask it; the runner's own
queue moves (start, finish, dispatch) never do.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from .model import IssueError

SCREEN = re.compile(r"(?:SCR|DLG)-")


def base_of(ref) -> str:
    """`DLG-X-02.E3` -> `DLG-X-02`; `F-13 (E5)` -> `F-13`."""
    return str(ref).split("(", 1)[0].strip().partition(".")[0]


class Refused(IssueError):
    def __init__(self, message: str, details: dict):
        super().__init__(message)
        self.details = details


def _library():
    """The documents library (lib/sio_*.py beside lib/specitout in a release)."""
    try:
        import sio_items, sio_mockups, sio_tiers  # noqa: F401, E401
    except ImportError:
        lib = Path(__file__).resolve().parents[2]
        if not (lib / "sio_tiers.py").exists():
            raise
        sys.path.append(str(lib))
        import sio_items, sio_mockups, sio_tiers  # noqa: F401, E401
    return sio_items, sio_mockups, sio_tiers


def _docs_files(p):
    """[(repository, docs.json contents)] for each distinct repository the manifest's tiers name."""
    tiers = p.sdd.get("tiers")
    if not isinstance(tiers, dict):
        return []
    out, seen = [], set()
    for t in tiers.values():
        repo = (p.root / (t.get("repository") or "." if isinstance(t, dict) else ".")).resolve()
        if repo in seen:
            continue
        seen.add(repo)
        f = repo / ".specitout" / "docs.json"
        if f.exists():
            out.append((repo, json.loads(f.read_text())))
    return out


class DesignGate:
    """One operation's gate: find the design tier lazily, then ask it about issues."""

    def __init__(self, p):
        self.p = p
        self._ready = False
        self.pack = None
        self.note: dict = {}            # {"design_gate": "unavailable: …"} to merge into the result
        self._screens: dict = {}
        self._reqs: dict | None = None
        self._files: list = []
        self._lib = None

    def _load(self) -> None:
        if self._ready:
            return
        self._ready = True
        try:
            self._files = _docs_files(self.p)
            design = next(((r, n, c) for r, d in self._files for n, c in (d.get("tiers") or {}).items()
                           if c.get("pages") == "plans" and "screens" in (c.get("collections") or {})), None)
            if design is None:
                return
            repo, name, cfg = design
            mk = cfg.get("mockups")
            if not (isinstance(mk, dict) and mk.get("pack")):
                return                                    # names no pack: nothing to refuse (C6)
            self._lib = _library()
            io, mocks, tiers = self._lib
            pack, errs = mocks.tier_pack(cfg)
            if errs or not pack:
                return
            tier = tiers.load_tier(repo, name)
            self._screens = {i: it for i, it in tier.items.items() if mocks.is_screen(it) and mocks.live(it)}
            self.pack = pack
        except (Exception, SystemExit) as err:            # noqa: BLE001 — a gate that cannot read refuses nothing
            self.pack = None
            self.note = {"design_gate": f"unavailable: {str(err) or type(err).__name__}"}

    def _requirements(self) -> dict:
        """id -> front matter of every requirement folder of the project's document tiers (light scan)."""
        if self._reqs is None:
            io = self._lib[0]
            self._reqs = {}
            for repo, d in self._files:
                for cfg in (d.get("tiers") or {}).values():
                    c = (cfg.get("collections") or {}).get("requirements")
                    src = repo / cfg.get("source", "")
                    if not c or not src.is_dir():
                        continue
                    for f in src.rglob(c.get("file", "requirement.md")):
                        if ".draft" not in f.parts and f.parent.name not in self._reqs:
                            self._reqs[f.parent.name] = io.parse_fm(f.read_text())[0]
        return self._reqs

    def active(self) -> bool:
        self._load()
        return self.pack is not None

    def missing(self, n, spec_refs) -> list[dict]:
        """The cited screens with neither a mockup nor an exemption: [{"issue", "screen", "via"}] (C2, C3)."""
        if not self.active():
            return []
        try:
            mocks = self._lib[1]
            cited: list[tuple[str, str | None]] = []
            reqs = None
            for ref in spec_refs or []:
                b = base_of(ref)
                if ":" in b:
                    continue                              # another project's item (C2)
                if SCREEN.match(b):
                    cited.append((b, None))
                    continue
                reqs = self._requirements() if reqs is None else reqs
                fm = reqs.get(b)
                if fm is not None:
                    d = fm.get("design") or []
                    cited += [(base_of(x), b) for x in (d if isinstance(d, list) else [d])
                              if SCREEN.match(base_of(x)) and ":" not in base_of(x)]
            out, seen = [], set()
            for s, via in cited:
                if (s, via) not in seen and s in self._screens and mocks.state(self._screens[s]) == "missing":
                    seen.add((s, via))
                    out.append({"issue": n, "screen": s, "via": via})
            return out
        except (Exception, SystemExit) as err:            # noqa: BLE001
            self.pack = None
            self.note = {"design_gate": f"unavailable: {str(err) or type(err).__name__}"}
            return []

    def refuse(self, found: list[dict], new: bool = False) -> None:
        """Raise the refusal for `found` (the lists of `missing`, joined) (C4, C5)."""
        if not found:
            return
        issues = list(dict.fromkeys(f["issue"] for f in found))

        def cite(fs):
            return ", ".join(f"{f['screen']} (via {f['via']})" if f["via"] else f["screen"] for f in fs)
        label = "the new issue" if new else f"issue #{issues[0]}"
        if len(issues) == 1:
            what = f"{label} cites screens with neither a mockup nor an exemption: {cite(found)}"
        else:
            what = ("issues " + ", ".join(f"#{i}" for i in issues) + " cite screens with neither a mockup nor an "
                    "exemption: " + "; ".join(f"#{i}: {cite([f for f in found if f['issue'] == i])}" for i in issues))
        n = "<n>" if new else issues[0]
        tail = "" if len(issues) == 1 else "; no issue in this batch was queued"
        raise Refused(f'{what}; draw each in the {self.pack} pack or exempt it '
                      f'(vio-docs mockups exempt <ID> --reason "…" --issue {n}), then retry — nothing was changed{tail}',
                      {"mockups_missing": found, "pack": self.pack})


def check_ready(p, n, spec_refs, new: bool = False) -> dict:
    """Gate one issue moving to `ready`: raises the refusal, else returns the note to merge into the result."""
    gate = DesignGate(p)
    gate.refuse(gate.missing(n, spec_refs), new=new)
    return gate.note
