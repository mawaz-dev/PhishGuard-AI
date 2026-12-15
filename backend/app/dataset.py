"""Versioned feature contract and deterministic synthetic research fixture."""
from dataclasses import dataclass, asdict
from random import Random
import argparse
import json
from pathlib import Path

from app.features import url_features
from app.message import inspect_message
from app.language import NLP_FIELDS

SCHEMA_VERSION = "2"
URL_FIELDS = ("length", "https", "ip_literal", "userinfo_present", "nondefault_port",
              "host_labels", "internationalized_host", "path_segments", "query_present",
              "fragment_present", "encoded_sequences")
MESSAGE_FIELDS = ("mime_parts", "attachment_count", "sender_domain_present",
                  "reply_to_domain_present", "reply_to_domain_mismatch", "has_subject",
                  "link_count", "links_truncated")
FEATURE_NAMES = ("is_message",) + tuple("url_" + f for f in URL_FIELDS) + MESSAGE_FIELDS + NLP_FIELDS


def vector(url=None, message=None):
    """Exactly one input; no identifier, text or label becomes a feature."""
    if (url is None) == (message is None):
        raise ValueError("Provide exactly one input")
    if url is not None:
        u = url_features(url)
        return [0] + [int(u[f]) for f in URL_FIELDS] + [0] * (len(MESSAGE_FIELDS) + len(NLP_FIELDS))
    m = inspect_message(message)
    links = m["url_features"]
    # For boolean and structural fields this is a max over inspected links.
    return [1] + [max((int(u[f]) for u in links), default=0) for f in URL_FIELDS] + [
        int(m[f]) for f in MESSAGE_FIELDS
    ] + [int(m["language"][f]) for f in NLP_FIELDS]


@dataclass(frozen=True)
class Row:
    group: str
    label: int
    features: list[int]


def synthetic_rows(seed=42, groups=60, samples=8):
    """Labels represent synthetic scenarios, not observed malicious websites."""
    if not 12 <= groups <= 1000 or not 2 <= samples <= 20:
        raise ValueError("Unsupported fixture size")
    rng = Random(seed)
    rows = []
    for g in range(groups):
        label = g % 2
        # Grouping by template family prevents variants leaking across splits.
        family = f"scenario-{g:04d}"
        for i in range(samples):
            # Deliberate overlapping features: synthetic negatives can look unusual.
            unusual = rng.random() < (0.75 if label else 0.3)
            scheme = "http" if rng.random() < (0.55 if unusual else 0.1) else "https"
            host = f"node-{g}.example.test"
            if unusual and rng.random() < 0.4:
                host = f"edge.node-{g}.example.test"
            path = f"/resource/{i}" if unusual else f"/item-{i}"
            query = f"?id={rng.randrange(1000)}" if rng.random() < (0.65 if unusual else 0.35) else ""
            url = f"{scheme}://{host}{path}{query}"
            if i % 2:
                sender = "sender@example.test"
                reply = "reply@example.invalid" if rng.random() < (0.7 if label else 0.15) else "reply@example.test"
                phrase = "Account review today!" if rng.random() < (0.65 if label else 0.3) else "Routine reference update."
                text = f"From: {sender}\nReply-To: {reply}\nSubject: Synthetic scenario\n\n{phrase} Reference: {url}"
                features = vector(message=text)
            else:
                features = vector(url=url)
            rows.append(Row(family, label, features))
    return rows


def export(path, seed=42):
    data = {"schema_version": SCHEMA_VERSION, "feature_names": FEATURE_NAMES,
            "source": "synthetic-only", "seed": seed,
            "rows": [asdict(row) for row in synthetic_rows(seed)]}
    Path(path).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    export(args.output, args.seed)
