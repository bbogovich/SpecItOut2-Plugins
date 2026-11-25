#!/bin/sh
# Build and test all three plugins, in dependency order. Paths are relative to this repository.
#   shared/   → SpecItOut and VibeItOut (sync_shared.py: files both plugins ship, merged policy registry)
#   runtime/  → lib/specitout in SpecItOut and VibeItOut; the vault client into SIO-Vault
set -e
cd "$(dirname "$0")"
python3 sync_shared.py SpecItOut VibeItOut
python3 SpecItOut/scripts/build_plugin.py
python3 VibeItOut/scripts/build_vibeitout.py
python3 SIO-Vault/scripts/build_sio_vault.py
for t in SpecItOut/tests/test_*.py VibeItOut/tests/test_*.py; do python3 "$t" >/dev/null 2>&1 && echo "PASS $t" || { echo "FAIL $t"; exit 1; }; done
for p in SpecItOut VibeItOut SIO-Vault; do (cd "$p" && claude plugin validate . --strict >/dev/null 2>&1) && echo "VALID $p" || { echo "INVALID $p"; exit 1; }; done
claude plugin validate . >/dev/null 2>&1 && echo "VALID marketplace" || echo "marketplace: run claude plugin validate . for details"
