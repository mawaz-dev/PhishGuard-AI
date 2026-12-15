"""Transparent review signals, not a calibrated phishing probability."""
from app.dataset import FEATURE_NAMES, vector

# These manually selected weights are intentionally explicit and untrained.
RULES = (
    ("url_ip_literal", lambda x: x == 1, 25, "IP address used as hostname"),
    ("url_userinfo_present", lambda x: x == 1, 25, "URL userinfo present"),
    ("url_internationalized_host", lambda x: x == 1, 10, "Internationalized hostname"),
    ("url_nondefault_port", lambda x: x == 1, 10, "Non-default port"),
    ("url_length", lambda x: x > 120, 10, "Long URL"),
    ("url_encoded_sequences", lambda x: x >= 3, 10, "Multiple encoded sequences"),
    ("url_host_labels", lambda x: x >= 4, 10, "Multiple host labels"),
    ("reply_to_domain_mismatch", lambda x: x == 1, 25, "Sender and reply domains differ"),
    ("links_truncated", lambda x: x == 1, 10, "Link inspection limit reached"),
)


def score(features):
    if len(features) != len(FEATURE_NAMES) or any(type(x) is not int or x < 0 for x in features):
        raise ValueError("Invalid feature vector")
    values = dict(zip(FEATURE_NAMES, features))
    reasons = []
    if (not values["is_message"] or values["link_count"]) and not values["url_https"]:
        reasons.append({"reason": "No HTTPS among inspected links" if values["is_message"] else "HTTP link observed", "points": 10})
    for name, condition, points, description in RULES:
        if condition(values[name]):
            reasons.append({"reason": description, "points": points})
    total = min(100, sum(r["points"] for r in reasons))
    return {"score": total, "signals": reasons,
            "priority": "high" if total >= 40 else "review" if total >= 20 else "low",
            "disclaimer": "Heuristic triage only; not a probability, verdict or guarantee of safety."}


def review(url=None, message=None):
    return score(vector(url=url, message=message))
