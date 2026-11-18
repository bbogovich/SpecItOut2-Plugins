#!/bin/sh
# Create the password secret (once), start the container, wait until it is healthy, and print the
# ~/.claude/specitout.json `store` block. Run from the instance folder (a copy of this template).
set -eu
cd "$(dirname "$0")"
PORT=$(sed -n 's/^VAULT_DB_PORT=//p' .env 2>/dev/null || true); PORT=${PORT:-5433}
if [ ! -s secrets/postgres_password ]; then
  umask 077
  python3 -c "import secrets; print(secrets.token_urlsafe(32), end='')" > secrets/postgres_password
fi
chmod 600 secrets/postgres_password
docker compose up -d
i=0; until [ "$(docker inspect -f '{{.State.Health.Status}}' "$(docker compose ps -q db)")" = healthy ]; do
  i=$((i+1)); [ $i -gt 60 ] && { echo "database did not become healthy" >&2; exit 1; }; sleep 2; done
cat <<JSON
Add to ~/.claude/specitout.json:
  "store": {"kind": "postgres", "host": "127.0.0.1", "port": $PORT, "database": "vault", "user": "vault",
            "passwordFile": "$(pwd)/secrets/postgres_password"}
then build the index into it:  sio-vault vectors build
JSON
