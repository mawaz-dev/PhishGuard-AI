# Review case storage

Configure exactly one of PHISHGUARD_DATABASE_URL (a PostgreSQL connection URL)
or PHISHGUARD_SQLITE_PATH (an explicit local path outside the source tree).
The service creates the case table and index idempotently. In production use
a dedicated least-privilege database role, encrypted connections and managed
schema migrations; this prototype uses startup-on-first-use initialization.
An authenticated analyst submits kind and value to POST /api/v1/cases;
readers and analysts can list or retrieve. Only fixed, computed review
signals, score, priority, kind, status, version, UUID and creation time are
stored. No submitted URLs, email contents, domains or credentials are stored.
The CI PostgreSQL service runs the same contract as SQLite. Never supply
untrusted connection strings.
