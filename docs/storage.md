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

An analyst decides an open case using its current version and a fixed action
and reason code. The status/version update and history insert occur in one
transaction. A stale or already decided case returns 409, preventing lost
updates. Readers can retrieve history but cannot mutate cases. Decisions
represent human judgment, not verified ground truth; no free-text notes are
accepted. History is append-only at the API level, not tamper-proof against
database administrators.

A high-priority new case creates a unique local alert in its creation
transaction. The alert is not a network notification. Analysts acknowledge
alerts with an idempotent action; readers can view them. Lower-priority
cases do not create alerts. Acknowledgment and review decision are independent.
Existing cases pre-dating this migration do not automatically generate alerts.

The aggregate report counts all persisted cases (not just the latest 50 shown
in the dashboard) by priority and status, plus alert totals. Its CSV contains
fixed category names and integer counts only, so submitted strings cannot
become spreadsheet formulas. It is intended for descriptive operational
statistics, not ML performance evaluation.
