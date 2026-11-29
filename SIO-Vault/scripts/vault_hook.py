#!/usr/bin/env python3
"""SIO-Vault hooks — `vault_hook.py session-start|stop`. Reads the hook event on stdin; never fails a session.

session-start: puts bin/ on the PATH (CLAUDE_ENV_FILE), and injects the vault's state, the configured vault
               path (~/.claude/specitout.json) and both vault policies, so every context — including after
               /clear and compaction — runs on them.
stop:          a nudge, never a block, when notes were captured today without a daily-log entry since.
context:       the vault-state text alone (no policies), printed plainly — what the OpenCode plugin
               (hosts/opencode/sio-vault) adds to the system prompt; its host loads the policies itself.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VAULT = ROOT / "bin" / "sio-vault"
CONFIG = Path.home() / ".claude" / "specitout.json"


def vault_path() -> str:
    try:
        return json.loads(CONFIG.read_text()).get("vault") or "(not set)"
    except Exception:
        return "(no ~/.claude/specitout.json)"


def stats_line() -> str:
    try:
        d = json.loads(subprocess.run([str(VAULT), "stats"], capture_output=True, text=True, timeout=8).stdout)
        return (f"Vault `{vault_path()}`: {d.get('nodes')} notes, {d.get('edges')} links "
                f"({d.get('typed_edges')} typed), indexed {str(d.get('last_indexed', ''))[:10]}.")
    except Exception:
        return (f"Vault `{vault_path()}`: UNAVAILABLE (sio-vault did not respond) — say so rather than "
                "skipping vault-first retrieval; check with `sio-vault doctor`.")


SYNC_EVERY = 600          # seconds between background catch-ups
LOCK = Path.home() / ".specitout" / "vectors-sync.lock"


def vector_line() -> str:
    """Vector coverage, and a detached catch-up (`vectors sync`) for notes changed outside the client —
    Obsidian edits, captures synced from another machine — when the embedder is installed."""
    try:
        st = json.loads(subprocess.run([str(VAULT), "vectors", "status"], capture_output=True, text=True,
                                       timeout=8).stdout)
    except Exception:
        return ""
    if st.get("embedder") != "available":
        return ("Vector retrieval: off (full-text only) — " + str(st.get("reason") or "no embedder")
                + ". Install with SIO-Vault `scripts/setup_embedder.sh`.")
    started = False
    try:
        fresh = LOCK.exists() and time.time() - LOCK.stat().st_mtime < SYNC_EVERY
        if not fresh:
            LOCK.parent.mkdir(parents=True, exist_ok=True)
            LOCK.write_text(str(os.getpid()))
            # the vector catch-up, then (0.13) keys for new and changed notes — only with a model the
            # local server already has loaded, so a session never makes it load one
            subprocess.Popen(["/bin/sh", "-c", '"$0" vectors sync --quiet; "$0" enrich --auto --quiet --limit 40',
                              str(VAULT)], stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            started = True
    except Exception:
        pass
    pending = st.get("chunks_pending") or 0
    model = os.path.basename(str(st.get("model_dir") or "").rstrip("/"))
    line = (f"Vector retrieval: on ({st.get('chunks_embedded')} chunks, {model}"
            + (f", {pending} waiting" if pending else "") + ")"
            + ("; catch-up started in the background." if started else "."))
    if st.get("upgrade"):
        line += " Upgrade available: " + st["upgrade"] + "."
    return line + keys_line()


def keys_line() -> str:
    """Enrichment keys (0.13): how many notes still lack current ones."""
    try:
        k = json.loads(subprocess.run([str(VAULT), "enrich", "status"], capture_output=True, text=True,
                                      timeout=8).stdout)
    except Exception:
        return ""
    if not isinstance(k, dict) or "notes" not in k:
        return ""
    todo = (k.get("missing") or 0) + (k.get("stale") or 0)
    return (f" Enrichment keys: {k.get('current')}/{k.get('notes')} notes current"
            + (f" ({todo} to generate: `sio-vault enrich`)" if todo else "") + ".")


def state_text() -> str:
    vl = vector_line()
    return stats_line() + (" " + vl if vl else "")


USE_LINE = ("Use only this vault, through `sio-vault` (`vg` is a legacy alias); never grep or read the vault "
            "folder directly.")


def context() -> None:
    print(state_text() + "\n\n" + USE_LINE + " The vault policies (vault-retrieval, vault-capture) are in your "
          "instructions; reprint them with `vault-policy`.")


def session_start() -> None:
    env = os.environ.get("CLAUDE_ENV_FILE")
    if env:
        with open(env, "a") as f:
            f.write(f'export SIO_VAULT_ROOT="{ROOT}"\nexport PATH="{ROOT}/bin:$PATH"\n')
    parts = [state_text(), USE_LINE + " The vault policies follow (reprint with `vault-policy`)."]
    for t in ("vault-retrieval", "vault-capture"):
        p = ROOT / "policies" / f"{t}.md"
        if p.exists():
            parts.append(p.read_text().strip())
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                             "additionalContext": "\n\n".join(parts)}}))


def stop() -> None:
    try:
        d = json.loads(subprocess.run([str(VAULT), "session-check"], capture_output=True, text=True, timeout=8).stdout)
    except Exception:
        return
    if d.get("ok") or not d.get("captured"):
        return
    print(json.dumps({"systemMessage": f"Vault: {d['captured']} note(s) captured today without a daily-log entry "
                                       "since. If this turn's work is meaningful: `sio-vault log \"<outcome>\" --tags <project>`."}))


def main() -> int:
    try:
        sys.stdin.read()
    except Exception:
        pass
    try:
        {"session-start": session_start, "stop": stop, "context": context}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: None)()
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
