# Container deployment

Install Docker Engine/Desktop and Compose v2. From the repository root set
three independent random environment variables using Python:

```sh
export PHISHGUARD_DB_PASSWORD="$(python -c 'import secrets; print(secrets.token_hex(24))')"
export PHISHGUARD_READER_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export PHISHGUARD_ANALYST_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
docker compose up --build --detach --wait
```

Use the analyst token at http://127.0.0.1:8000/. The application container runs
as a non-root UID, drops capabilities, uses a read-only root filesystem and
exposes only the loopback port. PostgreSQL has no published host port; its
named volume persists across restarts. `docker compose down` stops the
services; do not use `down -v` on a database you want to preserve.
Use hexadecimal database passwords for the interpolated URL. This is a
local integration profile; production requires TLS, external secret
management and hardened network/identity controls.
Liveness: /health. Readiness: /ready verifies database connectivity.
On a disposable runner, `sh scripts/compose-smoke.sh` exercises the real
PostgreSQL-backed deployment and deletes its disposable volume.
