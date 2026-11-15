"""Vault watcher — keeps the graph current while work is happening.

The Python standard library has no OS file-event API, so this polls file mtimes/sizes
(default every 1.0 s), debounces changes into batches, and emits one JSON line per
batch. On a ~3k-note vault one poll is a directory walk plus a stat
per note, a few tens of milliseconds.
"""

from __future__ import annotations

import os
import signal
import sys
import time

from .indexer import index_vault
from .jscompat import dumps, now_iso


def _line(obj: dict) -> None:
    sys.stdout.write(dumps({"ts": now_iso(), **obj}) + "\n")
    sys.stdout.flush()


def _pick(obj: dict, keys) -> dict:
    return {k: obj[k] for k in keys if k in obj}


def _snapshot(root: str, ignore: set) -> dict:
    out = {}
    stack = [root]
    while stack:
        d = stack.pop()
        try:
            entries = list(os.scandir(d))
        except OSError:
            continue
        for e in entries:
            if e.name.startswith(".") or e.name in ignore:
                continue
            if e.is_dir(follow_symlinks=False):
                stack.append(e.path)
            elif e.name.lower().endswith(".md"):
                try:
                    st = e.stat(follow_symlinks=False)
                    out[os.path.relpath(e.path, root)] = (st.st_mtime_ns, st.st_size)
                except OSError:
                    pass
    return out


def watch_vault(cfg: dict, debounce_ms=None, poll_s: float = 1.0) -> None:
    debounce_ms = 1200 if debounce_ms is None else debounce_ms
    ignore = set(cfg["ignoreDirs"])

    initial = index_vault(cfg, quiet=True)
    _line({"event": "startup-index", **_pick(initial, ["indexed", "skipped", "removed", "elapsed_ms"])})

    state = {"running": True}

    def stop(*_):
        state["running"] = False

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    _line({"event": "watching", "vault": cfg["vault"], "db": cfg["db"], "debounce_ms": debounce_ms})

    previous = _snapshot(cfg["vault"], ignore)
    pending: set = set()
    last_change = 0.0
    while state["running"]:
        time.sleep(poll_s)
        current = _snapshot(cfg["vault"], ignore)
        changed = {p for p, sig in current.items() if previous.get(p) != sig}
        changed |= set(previous) - set(current)
        previous = current
        if changed:
            pending |= changed
            last_change = time.monotonic()
            continue
        if pending and (time.monotonic() - last_change) * 1000 >= debounce_ms:
            batch = sorted(pending)
            pending.clear()
            try:
                # A delete cannot be handled by a targeted index (it prunes nothing), so
                # any removal forces a full-vault pass to drop the stale node.
                result = index_vault(cfg, paths=batch, quiet=True)
                if result["indexed"] == 0 and result["skipped"] == 0:
                    full = index_vault(cfg, quiet=True)
                    _line({"event": "reindex-full", "reason": "deletion detected",
                           **_pick(full, ["indexed", "removed", "elapsed_ms"])})
                else:
                    _line({"event": "reindex", "files": len(batch),
                           **_pick(result, ["indexed", "skipped", "edges", "elapsed_ms"])})
            except Exception as err:
                _line({"event": "error", "message": str(err)})
    _line({"event": "stopped"})
    sys.exit(0)
