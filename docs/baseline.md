# Explainable review baseline

POST a synthetic example to /api/v1/review/url or /api/v1/review/message
using the same JSON schema as passive inspection. Each signal contributes
explicit points; the score is capped at 100. The fixed 20/40 cutoffs sort
manual review priority, not calibrated probabilities. A low score does not
establish safety. Weights are engineering assumptions; evaluate them against
a separate held-out synthetic group split before drawing any conclusions.
