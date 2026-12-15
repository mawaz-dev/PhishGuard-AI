#!/bin/sh
set -eu
# Run on an isolated development machine/CI runner, not against production.
export PHISHGUARD_DB_PASSWORD="$(python -c 'import secrets; print(secrets.token_hex(24))')"
export PHISHGUARD_READER_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export PHISHGUARD_ANALYST_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export COMPOSE_PROJECT_NAME=phishguard-smoke
trap 'docker compose down -v' EXIT
docker compose config --quiet
docker compose up --build --detach --wait
curl -fsS http://127.0.0.1:8000/ready
curl -fsS -X POST http://127.0.0.1:8000/api/v1/cases \
  -H "Authorization: Bearer $PHISHGUARD_ANALYST_TOKEN" -H 'Content-Type: application/json' \
  -d '{"kind":"url","value":"http://127.0.0.1:8080/"}' > /tmp/phishguard-smoke-result.json
python -c 'import json; x=json.load(open("/tmp/phishguard-smoke-result.json")); assert x["priority"]=="high" and x["status"]=="open"'
curl -fsS http://127.0.0.1:8000/api/v1/alerts -H "Authorization: Bearer $PHISHGUARD_READER_TOKEN" | python -c 'import json,sys; assert len(json.load(sys.stdin)["alerts"]) == 1'
echo "Compose deployment smoke passed"
# Recover into a different disposable database; the source remains unchanged.
docker compose exec -T db pg_dump -U phishguard -d phishguard -Fc > /tmp/phishguard-smoke.dump
docker compose exec -T db createdb -U phishguard phishguard_recovered
docker compose exec -T db pg_restore -U phishguard -d phishguard_recovered --exit-on-error < /tmp/phishguard-smoke.dump
test "$(docker compose exec -T db psql -U phishguard -d phishguard_recovered -Atc 'SELECT count(*) FROM review_cases')" = 1
test "$(docker compose exec -T db psql -U phishguard -d phishguard_recovered -Atc 'SELECT count(*) FROM local_alerts')" = 1
echo "PostgreSQL backup and isolated restore drill passed"
