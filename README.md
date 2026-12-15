# PhishGuard-AI

A defensive cybersecurity research prototype for passive email and URL analysis.
The project explores explainable structural features, machine learning evaluation
and human-reviewed phishing triage. It does not visit submitted links, fetch
remote content, download attachments or request credentials.

Portfolio project 02/20. Development milestones are tracked in
[portfolio progress](docs/portfolio-progress.md).

## Patch 01 — Local passive inspection

From backend, using Python 3.11+:

```sh
python -m venv .venv
# Activate the virtual environment for your shell.
pip install -r requirements.txt
# Create distinct random secrets for this local session (do not commit them).
export PHISHGUARD_READER_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export PHISHGUARD_ANALYST_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
python -m pytest -q
```

Open the local interactive API at http://127.0.0.1:8000/docs.
Examples with reserved synthetic domains:

```sh
curl -X POST http://127.0.0.1:8000/api/v1/inspect/url \
  -H "Authorization: Bearer $PHISHGUARD_READER_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://example.test/path"}'

curl -X POST http://127.0.0.1:8000/api/v1/inspect/message \
  -H "Authorization: Bearer $PHISHGUARD_READER_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"message":"From: a@example.test\nSubject: Synthetic\n\nVisit https://example.test/path"}'
```

The responses describe structural features, not a risk probability or validated
classification. Use synthetic or authorized content only; do not submit real
credentials, private messages or attachments. This initial API is intended for
loopback use, does not store submitted content and does not access the network.
See [architecture](docs/architecture.md) and [roadmap](docs/roadmap.md).

## Analyst review desk

Configure one case store (for a local demo use
`export PHISHGUARD_SQLITE_PATH=/tmp/phishguard-demo.sqlite`). Start the
backend, open http://127.0.0.1:8000/ and connect with the generated analyst
token. The reader token can inspect and review records but cannot save or
decide cases. The dashboard keeps credentials in memory only and renders
fixed feature signals, not raw submitted values.
