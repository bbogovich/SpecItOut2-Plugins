"""Configuration resolution — the single implementation shared by vg and sio.

Behaviour must stay stable, because the app, the CLI and the skills all read the same
file.

Precedence, highest first:
  1. explicit overrides (CLI flags)
  2. environment variables (VG_VAULT, VG_DB, VG_CONFIG, VG_PORT,
     VG_MONITOR_PORT, VG_MONITOR_ENABLED)
  3. the config file (~/.claude/specitout.json; legacy ~/.specitout/config.json when
     only that exists)
  4. built-in defaults

Nothing here may contain a machine-specific absolute path; home() is the only anchor.
"""

from __future__ import annotations

import copy
import json
import os
import pathlib
from pathlib import Path

HOME = Path.home()
CONFIG_PATH = HOME / ".claude" / "specitout.json"
LEGACY_CONFIG_PATH = HOME / ".specitout" / "config.json"

DEFAULTS: dict = {
    "vault": str(HOME / "Documents" / "DevNotes"),
    "db": str(HOME / ".specitout" / "vault-graph.sqlite"),
    # vg serve: the CLI hosts, the app connects. Opposite direction from monitor.port.
    "port": 4720,
    # Telemetry sink: the app hosts, the CLI publishes. Best-effort, never blocking.
    "monitor": {"enabled": True, "port": 4721},
    # Issue client HTTP API, served by the app. Loopback only.
    "issues": {
        "port": 4722,
        "db": str(HOME / ".claude" / "specitout" / "issues.sqlite"),
        "worktrees": str(HOME / ".claude" / "specitout" / "worktrees"),
    },
    # Daily vault event logs (R-TEL-005/006): written whether or not the app is running.
    "logs": {
        "enabled": True,
        "dir": str(HOME / ".claude" / "specitout" / "logs"),
        "retentionDays": 7,
    },
    # How the app estimates whether a returned note was applicable, from how it was
    # reached (R-MON-*/issue #20). Nothing in the logs records relevance, so this is a
    # proxy: results at depth <= applicableMaxDepth count as applicable. Overridable
    # because the right cut-off is a judgement, and the measured work in scripts/eval/
    # may move it.
    "statistics": {
        "applicableMaxDepth": 1,
        "countUnclassifiedAsApplicable": False,
    },
    # Forge API tokens, by backend. They live HERE and never in a project's
    # .specitout/sdd.json, because that file is committed: a token in the repository is a
    # token published to everyone who can read it. An environment variable still wins, so
    # CI and one-off runs need no config change.
    "tokens": {},
    "memoryDir": "Memory",
    "dailyDir": "DailyNotes",
    "inboxDir": "0-Inbox",
    "projectsDir": "Projects",
    # Indexed but never written: employer-owned mirrored content.
    "readOnlyPrefixes": ["SAP/", "SAP-Private/", "SAP-Bridge/"],
    # Notes skipped by read QUERIES (search, context, neighborhood) — still indexed,
    # and still reachable by an explicit `vg read` / `vg node`. `folders` are vault-relative
    # prefixes; `tags` exclude any note carrying one. `--include-excluded` lifts it per call.
    "exclude": {"folders": [], "tags": []},
    "ignoreDirs": [".obsidian", ".trash", ".git", "node_modules", ".smart-env", ".DS_Store"],
    "maxFtsBytes": 512 * 1024,
}

_FALSEY = {"0", "false", "no", "off"}


def expand(p: str | None) -> str | None:
    """Expand a leading ~ and resolve to an absolute path."""
    if not p:
        return p
    return str(Path(os.path.expanduser(p)).resolve()) if not os.path.isabs(os.path.expanduser(p)) \
        else os.path.expanduser(p)


def set_token(kind: str, token: str, path=None) -> dict:
    """Store a forge API token in the canonical config, owner-readable only.

    The file gets mode 0600 whether or not it already existed: it now holds a credential,
    and a world-readable credential on a shared machine is the kind of mistake that is
    invisible until it matters. The token is never echoed back.
    """
    import json as _json
    target = pathlib.Path(path) if path else CONFIG_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    existing = {}
    if target.exists():
        try:
            existing = _json.loads(target.read_text()) or {}
        except ValueError as err:
            raise ValueError(f"{target} is not valid JSON ({err}); fix it before storing a token")
    tokens = dict(existing.get("tokens") or {})
    if not token.strip():
        tokens.pop(kind, None)
    else:
        tokens[kind] = token.strip()
    existing["tokens"] = tokens
    tmp = target.with_suffix(".tmp")
    tmp.write_text(_json.dumps(existing, indent=2) + "\n")
    os.chmod(tmp, 0o600)
    os.replace(tmp, target)
    return {"config": str(target), "backend": kind,
            "stored": bool(token.strip()), "mode": "0600",
            "backends_with_tokens": sorted(tokens)}


def resolve_config_path(explicit: str | None = None) -> Path:
    """Explicit override, else canonical, else legacy when only it exists, else canonical."""
    if explicit:
        return Path(expand(explicit))
    if CONFIG_PATH.exists():
        return CONFIG_PATH
    if LEGACY_CONFIG_PATH.exists():
        return LEGACY_CONFIG_PATH
    return CONFIG_PATH


def load_config(overrides: dict | None = None) -> dict:
    overrides = overrides or {}
    path = resolve_config_path(overrides.get("config") or os.environ.get("VG_CONFIG"))

    file_cfg: dict = {}
    if path.exists():
        try:
            file_cfg = json.loads(path.read_text())
        except json.JSONDecodeError as err:
            raise ValueError(f"Config file {path} is not valid JSON: {err}") from err

    def pick(key: str, env: str):
        for value in (overrides.get(key), os.environ.get(env), file_cfg.get(key)):
            if value is not None:
                return value
        return DEFAULTS[key]

    cfg = copy.deepcopy(DEFAULTS)
    cfg.update(file_cfg)
    cfg["vault"] = expand(pick("vault", "VG_VAULT"))
    cfg["db"] = expand(pick("db", "VG_DB"))
    cfg["port"] = int(pick("port", "VG_PORT"))
    cfg["configPath"] = str(path) if path.exists() else None

    # Arrays replace, never concatenate, so a config can narrow them deliberately.
    cfg["readOnlyPrefixes"] = file_cfg.get("readOnlyPrefixes", DEFAULTS["readOnlyPrefixes"])
    cfg["ignoreDirs"] = file_cfg.get("ignoreDirs", DEFAULTS["ignoreDirs"])

    # Nested objects merge key-by-key so an unspecified field keeps its default.
    cfg["monitor"] = {**DEFAULTS["monitor"], **(file_cfg.get("monitor") or {})}
    cfg["issues"] = {**DEFAULTS["issues"], **(file_cfg.get("issues") or {})}
    cfg["logs"] = {**DEFAULTS["logs"], **(file_cfg.get("logs") or {})}
    cfg["statistics"] = {**DEFAULTS["statistics"], **(file_cfg.get("statistics") or {})}
    cfg["tokens"] = {**DEFAULTS["tokens"], **(file_cfg.get("tokens") or {})}
    # The vault index store: SQLite (default, nothing running) or PostgreSQL + pgvector in Docker.
    # {"kind": "postgres", "host": "127.0.0.1", "port": 5433, "database": "vault", "user": "vault",
    #  "passwordFile": "<instance>/secrets/postgres_password"}. VG_STORE overrides the kind; an explicit
    # --db / VG_DB path always means SQLite.
    cfg["store"] = {"kind": "sqlite", **(file_cfg.get("store") or {})}
    if isinstance(cfg["store"].get("postgres"), dict):   # connection kept under "postgres": switch by `kind` alone
        cfg["store"] = {**cfg["store"]["postgres"], **{k: v for k, v in cfg["store"].items() if k != "postgres"}}
    if os.environ.get("VG_STORE"):
        cfg["store"]["kind"] = os.environ["VG_STORE"]
    if overrides.get("db") or os.environ.get("VG_DB"):
        cfg["store"]["kind"] = "sqlite"
    cfg["embedder"] = dict(file_cfg.get("embedder") or {})
    cfg["exclude"] = {**DEFAULTS["exclude"], **(file_cfg.get("exclude") or {})}
    cfg["exclude"] = {
        "folders": [f.strip("/") + "/" for f in cfg["exclude"]["folders"] if f and f.strip("/")],
        "tags": [t.lstrip("#").lower() for t in cfg["exclude"]["tags"] if t and t.lstrip("#")],
    }
    if os.environ.get("VG_LOG_DIR"):
        cfg["logs"]["dir"] = os.environ["VG_LOG_DIR"]
    if os.environ.get("VG_LOG_ENABLED") is not None:
        cfg["logs"]["enabled"] = os.environ["VG_LOG_ENABLED"].strip().lower() not in _FALSEY
    cfg["logs"]["dir"] = expand(cfg["logs"]["dir"])
    if os.environ.get("VG_MONITOR_PORT"):
        cfg["monitor"]["port"] = int(os.environ["VG_MONITOR_PORT"])
    if os.environ.get("VG_MONITOR_ENABLED") is not None:
        cfg["monitor"]["enabled"] = os.environ["VG_MONITOR_ENABLED"].strip().lower() not in _FALSEY
    for key in ("db", "worktrees"):
        cfg["issues"][key] = expand(cfg["issues"][key])
    return cfg


def init_config(force: bool = False) -> dict:
    """Write the canonical config from the current environment; migrate the legacy file.

    Idempotent unless force. Carries real existing values forward instead of defaults.
    """
    if CONFIG_PATH.exists() and not force:
        return {"path": str(CONFIG_PATH), "created": False, "migratedFrom": None}
    migrated = str(LEGACY_CONFIG_PATH) if (not CONFIG_PATH.exists() and LEGACY_CONFIG_PATH.exists()) else None
    current = load_config()
    out = {k: current[k] for k in ("vault", "db", "port", "monitor", "issues", "logs", "memoryDir",
                                   "dailyDir", "inboxDir", "projectsDir", "readOnlyPrefixes", "exclude")}
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(out, indent=2) + "\n")
    tmp.replace(CONFIG_PATH)
    return {"path": str(CONFIG_PATH), "created": True, "migratedFrom": migrated}


def is_read_only_path(rel_path: str, cfg: dict) -> bool:
    normalized = rel_path[2:] if rel_path.startswith("./") else rel_path
    return any(normalized == p.rstrip("/") or normalized.startswith(p) for p in cfg["readOnlyPrefixes"])
