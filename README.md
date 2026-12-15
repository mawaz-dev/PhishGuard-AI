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

## Demonstration and research results

![Actual API review result, rendered from a local synthetic case](docs/media/api-review.png)

[Watch the API walkthrough (MP4)](docs/media/api-walkthrough.mp4). The recording
is an animated rendering of executed API results, rather than a browser
screen capture. The GitHub Actions browser-demo job separately records the
real interactive dashboard workflow and publishes screenshots and WebM
video in its `phishguard-browser-walkthrough` artifact.

![Synthetic held-out F1 and ROC AUC](docs/media/evaluation.svg)

[Exact synthetic evaluation results](docs/media/evaluation.json) ·
[Evaluation method](docs/evaluation.md) · [Container setup](docs/deployment.md) ·
[Recovery procedure](docs/recovery.md).

## Optional ML research inference

Train the local numeric artifact from the synthetic fixture:

```sh
cd backend
python -m app.learning /tmp/phishguard-evaluation --seed 42
export PHISHGUARD_MODEL_PATH=/tmp/phishguard-evaluation/model.json
# Start/restart the service with the previously configured tokens and database.
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Use POST /api/v1/ml/url or /api/v1/ml/message with the same JSON as the
inspection routes and a reader/analyst token. Only an explicit, local,
schema-compatible JSON model is accepted. The optional research score is
separate from heuristic case priority and is **not** a real-world probability.

**Version:** 1.0.0 source release. See [research summary](docs/research-summary.md)
and [security limitations](docs/security.md).
