# Backup and recovery

Use a restrictive local backup directory and retain copies according to your
data-retention policy. Backup files contain feature-only records but are still
sensitive operational data. Do not commit them.

SQLite (from backend, use absolute paths):

```sh
python -m app.recovery backup /absolute/cases.sqlite /absolute/cases-backup.sqlite
python -m app.recovery restore /absolute/cases-backup.sqlite /absolute/cases-recovered.sqlite
```

The command uses SQLite's online backup API and integrity check, installs
a new file atomically, and refuses to overwrite an existing file. Stop the
application before pointing it at a restored database.

PostgreSQL (from repository root with a running local Compose instance):

```sh
umask 077
docker compose exec -T db pg_dump -U phishguard -d phishguard -Fc > /secure/path/phishguard.dump
docker compose exec -T db createdb -U phishguard phishguard_recovered
docker compose exec -T db pg_restore -U phishguard -d phishguard_recovered --exit-on-error < /secure/path/phishguard.dump
docker compose exec -T db psql -U phishguard -d phishguard_recovered -c 'SELECT count(*) FROM review_cases'
```

Restore into a fresh database, inspect counts, permissions and application
behavior before any cutover. Never replace the source automatically.
The disposable CI compose smoke script exercises an isolated restore and
verifies both case and alert counts. No claim of disaster recovery SLA.
