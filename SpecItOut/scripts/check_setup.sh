#!/bin/sh
# Check (and with --repair, fix) what SpecItOut needs outside the plugin, for one host (R-INST-006).
# Reports only problems, one line each with the command that fixes it. Spends no model tokens.
#   check_setup.sh [--repair] [--host claude|qwen|opencode] [project-dir]
ROOT=$(cd "$(dirname "$0")/.." && pwd)
REPAIR=0; HOST=claude
while [ $# -gt 0 ]; do case "$1" in
  --repair) REPAIR=1; shift ;; --host) HOST="$2"; shift 2 ;; *) break ;; esac; done
PROJ="${1:-$PWD}"
FAIL=0
say() { echo "  FAIL $1"; FAIL=$((FAIL+1)); }

for probe in "sio --help" "sio-docs --help" "sio-policy list"; do
  set -- $probe
  "$ROOT/bin/$1" "$2" >/dev/null 2>&1 || say "bin/$1 does not run (bundled runtime missing? run scripts/build_plugin.py)"
done
# The vault comes from the VaultItOut plugin (same marketplace), enabled at user scope.
if command -v sio-vault >/dev/null 2>&1; then
  sio-vault stats >/dev/null 2>&1 || say "vault unreachable: sio-vault stats failed (check ~/.claude/specitout.json vault path)"
else
  say "VaultItOut not available: claude plugin install vaultitout@specitout-plugins --scope user (SpecItOut needs it)"
fi

# On the PATH: Claude Code adds bin/ while the plugin is enabled; Qwen Code and OpenCode add nothing, so
# SpecItOut's own commands are linked (sio-vault is VaultItOut's).
case "$HOST" in claude) NEED="" ;; *) NEED="sio sio-docs sio-policy" ;; esac
for t in $NEED; do
  command -v "$t" >/dev/null 2>&1 && continue
  if [ $REPAIR = 1 ]; then mkdir -p "$HOME/.local/bin"; ln -sf "$ROOT/bin/$t" "$HOME/.local/bin/$t"; echo "  repaired: linked $t into ~/.local/bin"
  else say "$t not on PATH: ln -s $ROOT/bin/$t ~/.local/bin/$t"; fi
done

case "$HOST" in
  claude)
    CM="$HOME/.claude/CLAUDE.md"
    if command -v claude >/dev/null 2>&1; then
      claude plugin list --json 2>/dev/null | grep -q '"specitout' || say "plugin not installed: claude plugin marketplace add $(dirname "$ROOT") && claude plugin install specitout@specitout-plugins"
    fi
    if [ -f "$PROJ/.specitout/sdd.json" ]; then
      grep -qs '"specitout@' "$PROJ/.claude/settings.json" "$PROJ/.claude/settings.local.json" \
        || say "not enabled in $PROJ: claude plugin enable specitout@specitout-plugins --scope project"
    fi ;;
  qwen)
    CM="$HOME/.qwen/QWEN.md"
    if command -v qwen >/dev/null 2>&1; then
      qwen extensions list 2>/dev/null | grep -q specitout || say "extension not installed: qwen extensions install <marketplace>:specitout (converts the Claude Code plugin), then disable it globally and enable it per workspace"
    fi ;;
  opencode)
    CM="$HOME/.config/opencode/AGENTS.md"
    VO="$(dirname "$(readlink -f "$(command -v sio-vault)" 2>/dev/null)")/vaultitout-opencode"
    [ -x "$VO" ] && "$VO" --check >/dev/null 2>&1 \
      || say "VaultItOut not installed into OpenCode (adapter, skills, agents, policies): $VO"
    if [ -f "$PROJ/.specitout/sdd.json" ]; then
      "$ROOT/bin/sio-opencode" --project "$PROJ" --check >/dev/null 2>&1 \
        || say "not installed in $PROJ (or stale): $ROOT/bin/sio-opencode --project $PROJ"
    fi ;;
  *) echo "unknown host: $HOST (claude | qwen | opencode)"; exit 2 ;;
esac

BEGIN='<!-- specitout:vault-policy:begin -->'; END='<!-- specitout:vault-policy:end -->'
if ! grep -qF "$BEGIN" "$CM" 2>/dev/null; then
  if [ $REPAIR = 1 ]; then mkdir -p "$(dirname "$CM")"; printf '\n' >> "$CM"; cat "$ROOT/templates/global-claude-md.md" >> "$CM"; echo "  repaired: context block added to $CM"
  else say "context block missing from $CM: $0 --repair --host $HOST"; fi
else
  CUR=$(awk -v b="$BEGIN" -v e="$END" '$0==b{f=1} f{print} $0==e{f=0}' "$CM")
  [ "$CUR" = "$(cat "$ROOT/templates/global-claude-md.md")" ] || say "context block in $CM differs from the plugin's (hand-edited, or an older release): diff it with templates/global-claude-md.md; --repair never overwrites hand edits"
fi
python3 "$ROOT/scripts/policy.py" audit >/dev/null || say "sio-policy audit failed: python3 $ROOT/scripts/policy.py audit"
[ $FAIL = 0 ] && echo "specitout setup ($HOST): OK" || echo "specitout setup ($HOST): $FAIL problem(s)"
[ $FAIL = 0 ]
