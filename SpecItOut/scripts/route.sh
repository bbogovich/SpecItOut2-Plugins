#!/bin/sh
# route.sh <command> [args…] — what the ~/.local/bin entries run (written by check_setup.sh --repair).
# Finds the nearest .specitout/sdd.json from the working directory up; a project with "kind": "prototype"
# goes to VibeItOut's launcher, anything else (or no project) to SpecItOut's bin/<command>. VibeItOut's commands
# are named vio, vio-docs, …: sio-docs in a prototype runs VibeItOut's bin/vio-docs (either name works there). A docs worktree has only
# .specitout/docs.json: its kind is read from the sdd.json of the repository it is a worktree of (git's
# common directory), so a VibeItOut prototype's docs worktree routes to VibeItOut too.
# VibeItOut is looked for in $SPECITOUT_VIBEITOUT_ROOT, then beside this plugin (the build's staging folder:
# release/.staging/vibeitout), then as …/vibeitout/<version> beside this plugin's own version folder (the
# release folder, release/vibeitout/current or the newest version, and the Claude Code plugin cache).
# SIO_ROUTE_PRINT=1 prints the chosen launcher instead of running it (used by the tests).
SELF="$0"
while [ -L "$SELF" ]; do
  LINK=$(readlink "$SELF")
  case "$LINK" in /*) SELF="$LINK" ;; *) SELF="$(dirname "$SELF")/$LINK" ;; esac
done
ROOT=$(cd "$(dirname "$SELF")/.." && pwd)
[ $# -ge 1 ] || { echo "usage: route.sh <command> [args…]" >&2; exit 2; }
CMD="$1"; shift

KIND=""
D="$PWD"
while :; do
  SDD="$D/.specitout/sdd.json"
  if [ ! -f "$SDD" ] && [ -f "$D/.specitout/docs.json" ]; then
    COMMON=$(git -C "$D" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)
    case "$COMMON" in */.git) SDD="${COMMON%/.git}/.specitout/sdd.json" ;; esac
  fi
  if [ -f "$SDD" ]; then
    grep -Eq '"kind"[[:space:]]*:[[:space:]]*"prototype"' "$SDD" && KIND=prototype
    break
  fi
  [ -f "$D/.specitout/docs.json" ] && break
  [ "$D" = "/" ] && break
  D=$(dirname "$D")
done

TARGET="$ROOT"
if [ "$KIND" = prototype ]; then
  case "$CMD" in sio|sio-*) CMD="vio${CMD#sio}" ;; esac
  VIBE=""
  for c in "${SPECITOUT_VIBEITOUT_ROOT:-}" "$ROOT/../vibeitout" "$ROOT/../../vibeitout/current" \
           $(ls -d "$ROOT"/../../vibeitout/*/ 2>/dev/null | grep -v '/current/$' | sort -V | tail -1); do
    [ -n "$c" ] && [ -x "$c/bin/$CMD" ] && { VIBE=$(cd "$c" && pwd); break; }
  done
  if [ -z "$VIBE" ]; then
    echo "{\"error\": \"$D is a VibeItOut prototype, but no VibeItOut plugin with bin/$CMD was found beside $ROOT; install vibeitout@specitout-plugins or set SPECITOUT_VIBEITOUT_ROOT\"}" >&2
    exit 2
  fi
  TARGET="$VIBE"
fi

[ -x "$TARGET/bin/$CMD" ] || { echo "route.sh: no launcher $TARGET/bin/$CMD" >&2; exit 2; }
[ "${SIO_ROUTE_PRINT:-}" = 1 ] && { echo "$TARGET/bin/$CMD"; exit 0; }
exec "$TARGET/bin/$CMD" "$@"
