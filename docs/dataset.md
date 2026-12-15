# Synthetic dataset and feature contract

Run from backend: `python -m app.dataset /tmp/phishguard-fixture.json --seed 42`.
The default contains 480 feature-only rows in 60 independent synthetic scenario
families (240 positive and 240 negative). URLs use reserved domains and are not
fetched. Labels describe generated scenarios, not evidence of actual attacks.
Unusual URL properties overlap classes; no raw inputs or personal data are
exported. Group IDs and labels are metadata and never enter the feature vector.
The feature schema is versioned in app/dataset.py. Message link features are
max-aggregated; missing fields are represented by zero with an explicit input
kind. This is a reproducible engineering fixture, not an externally valid dataset.
