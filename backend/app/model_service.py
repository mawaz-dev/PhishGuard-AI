"""Explicitly configured local numeric research model; no pickle or remote loading."""
import json
import os
from pathlib import Path
from app.learning import probability
from app.dataset import FEATURE_NAMES, vector

MAX_MODEL_BYTES=64*1024


class ModelUnavailable(RuntimeError):
    pass


def load_model():
    path=os.environ.get("PHISHGUARD_MODEL_PATH")
    if not path:
        raise ModelUnavailable("No model configured")
    try:
        with Path(path).open("rb") as stream:
            raw=stream.read(MAX_MODEL_BYTES+1)
        if len(raw)>MAX_MODEL_BYTES:
            raise ValueError("Oversized model")
        model=json.loads(raw)
        if not isinstance(model,dict) or model.get("source")!="synthetic-only":
            raise ValueError("Unsupported model source")
        probability(model,[0]*len(FEATURE_NAMES))
        return model
    except (OSError,ValueError,TypeError,KeyError,OverflowError,AttributeError):
        raise ModelUnavailable("Model is unavailable or incompatible") from None


def predict(url=None,message=None):
    model=load_model()
    return {"synthetic_model_score":probability(model,vector(url=url,message=message)),
            "schema_version":model["schema_version"],
            "disclaimer":"Synthetic research score only; not a calibrated phishing probability or real-world verdict."}
