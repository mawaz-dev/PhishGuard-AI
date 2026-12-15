# Portfolio progress — Project 02/20: PhishGuard-AI

- Patch 01: local FastAPI foundation, passive URL structural features, bounded
  email/MIME and HTML anchor extraction, privacy-preserving feature response,
  request limits, offline regression tests and CI.
- Patch 02: deterministic synthetic labeled feature-only dataset, group IDs and versioned feature contract.
- Patch 03: transparent, bounded heuristic review priority with point explanations and two API endpoints.
- Patch 04: grouped synthetic holdout, logistic model and numerical JSON export with reproducible baseline comparison.
- Patch 05: bounded English language cue counts and paired language-feature ablation on the same holdout.
- Patch 06: fail-closed reader/analyst bearer scopes with constant-time checks and generic auth failures.
- Patch 07: feature-only case persistence via PostgreSQL and local SQLite, scoped case endpoints and shared contract tests.
- Patch 08: transactional analyst decisions, optimistic concurrency and immutable decision history.
- Patch 09: local analyst dashboard, memory-only credentials, safe text rendering and feature-only case actions.
- Patch 10: transactionally deduplicated local alerts, scoped acknowledgment and dashboard queue.
- Patch 11: aggregate database reporting and injection-safe fixed-field CSV export.
- Patch 12: non-root container and loopback PostgreSQL Compose deployment, readiness endpoint and deployment smoke CI.
- Patch 13: consistent no-overwrite SQLite recovery and isolated PostgreSQL backup/restore drill.
- Patch 14: executed API walkthrough video, captured-result image, measured chart and browser recording workflow.
- Patch 15: configured numeric model inference, transaction/security fixes, release documentation and final end-to-end validation.

Milestone target: source version 1.0.0. GitHub PR/Actions checks are the verification record.

Planned stages: explainable baseline, leakage-aware ML evaluation, email NLP,
scoped access and PostgreSQL review storage, safe analyst dashboard, alerting,
deployment/recovery, security tests and reproducible research release.
The training model is synthetic research only; no production phishing detection is claimed.
