# Reproducible offline evaluation

From backend, install requirements and run
`python -m app.learning /tmp/phishguard-evaluation --seed 42`.
The model is logistic regression, trained using scaling fit on training rows
only. An entire template family stays either in training or in holdout;
both classes occur in each. Results report precision, recall, F1, ROC AUC,
and confusion counts for the fixed heuristic and model. The model artifact
contains portable JSON numbers, never untrusted pickle code. The 0.5 model
threshold and 20-point heuristic threshold are prespecified. No model
probability is a calibrated estimate of actual maliciousness: inputs and
labels are generated fixtures. External data validation remains future work.
