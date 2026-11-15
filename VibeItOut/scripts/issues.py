#!/usr/bin/env python3
"""The copied SpecItOut issue client (lib/specitout/sio.py), run for a VibeItOut prototype.

The shared client accepts only `kind: specification | implementation` (R-ISSUE-009). A prototype's manifest
says `kind: prototype`, and its issues are implementation issues, so this shim presents a prototype to the
client as an implementation project (with `prototype: true` kept in the manifest it sees). Nothing in the
copied client is edited; any other project passes through unchanged.
"""
from __future__ import annotations

import sys

from specitout.issues import project as _project

_resolve = _project.resolve


def _resolve_prototype(*args, **kwargs):
    p = _resolve(*args, **kwargs)
    if p.sdd.get("kind") == "prototype":
        p.sdd = {**p.sdd, "kind": "implementation", "prototype": True}
    return p


_project.resolve = _resolve_prototype

from specitout import sio  # noqa: E402  (after the patch)

if __name__ == "__main__":
    sys.exit(sio.main())
