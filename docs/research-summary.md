# PhishGuard-AI research summary — source version 1.0.0

## Objective

Demonstrate passive phishing triage, explainable structural and language cues, a reproducible synthetic ML evaluation, and a scoped local analyst workflow. The system never visits submitted URLs.

## Results (synthetic-only holdout, seed 42)

Training: 368 rows, 46 independent groups. Holdout: 112 rows, 14 independent groups.

| Model | Precision | Recall | F1 | ROC AUC | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---|
| Heuristic | 0.893 | 0.446 | 0.595 | 0.783 | 53 / 3 / 31 / 25 |
| Logistic ML | 0.855 | 0.839 | 0.847 | 0.892 | 48 / 8 / 9 / 47 |
| Without language | 0.810 | 0.839 | 0.825 | 0.880 | 45 / 11 / 9 / 47 |

These are measured synthetic fixture results, not field performance. A dataset constructed with overlapping but label-associated generated cues cannot demonstrate generalization to real phishing. No external dataset was used. Future work requires licensed, time-aware and domain-disjoint external validation, fairness/language analysis, calibration, red-team testing, identity/rotation and production observability.

## Verification

Run backend pytest, the Compose smoke/recovery drill and the Playwright browser walkthrough. GitHub Actions records actual job outcomes. See the repository PR history for immutable patch review. No external service delivery or live network investigation is supported.
