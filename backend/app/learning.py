"""Grouped synthetic holdout training; portable numeric model, no pickle."""
from dataclasses import asdict
from random import Random
import argparse
import json
import math
from pathlib import Path

from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support, roc_auc_score

from app.dataset import FEATURE_NAMES, SCHEMA_VERSION, synthetic_rows
from app.baseline import score
from app.language import NLP_FIELDS


def grouped_split(rows, seed=42):
    groups = {}
    for row in rows:
        existing = groups.setdefault(row.group, row.label)
        if existing != row.label:
            raise ValueError("Inconsistent group labels")
    rng = Random(seed)
    test = set()
    for label in (0, 1):
        candidates = sorted(g for g, y in groups.items() if y == label)
        if len(candidates) < 2:
            raise ValueError("At least two independent groups per class required")
        rng.shuffle(candidates)
        test.update(candidates[:max(1, len(candidates)//4)])
    return [r for r in rows if r.group not in test], [r for r in rows if r.group in test]


def probability(model, features):
    if (model.get("schema_version") != SCHEMA_VERSION
        or tuple(model.get("feature_names", ())) != FEATURE_NAMES
        or len(features) != len(FEATURE_NAMES)):
        raise ValueError("Model/feature schema mismatch")
    coef, mean, scale = (model[s] for s in ("coefficients", "means", "scales"))
    if any(len(s) != len(features) for s in (coef, mean, scale)):
        raise ValueError("Invalid model dimensions")
    if any(not math.isfinite(x) for x in [*coef, *mean, *scale, *features, model["intercept"]]) or min(scale) <= 0:
        raise ValueError("Invalid numeric model")
    logit = model["intercept"] + sum(c*(x-m)/s for c,x,m,s in zip(coef,features,mean,scale))
    return 1/(1+math.exp(-max(-700,min(700,logit))))


def metrics(labels, scores, threshold):
    predictions = [int(s >= threshold) for s in scores]
    p,r,f,_ = precision_recall_fscore_support(labels,predictions,average="binary",zero_division=0)
    tn,fp,fn,tp = confusion_matrix(labels,predictions,labels=[0,1]).ravel()
    return {"precision":float(p),"recall":float(r),"f1":float(f),
            "roc_auc":float(roc_auc_score(labels,scores)),
            "confusion":{"tn":int(tn),"fp":int(fp),"fn":int(fn),"tp":int(tp)}}


def train(seed=42):
    training, testing = grouped_split(synthetic_rows(seed), seed)
    scaler = StandardScaler().fit([r.features for r in training])
    estimator = LogisticRegression(max_iter=1000,random_state=seed).fit(
        scaler.transform([r.features for r in training]), [r.label for r in training])
    model = {"schema_version":SCHEMA_VERSION,"feature_names":list(FEATURE_NAMES),
             "source":"synthetic-only","coefficients":estimator.coef_[0].tolist(),
             "intercept":float(estimator.intercept_[0]),"means":scaler.mean_.tolist(),
             "scales":scaler.scale_.tolist()}
    labels = [r.label for r in testing]
    ml = metrics(labels,[probability(model,r.features) for r in testing],0.5)
    baseline = metrics(labels,[score(r.features)["score"] for r in testing],20)
    # A separate fit with language cues masked measures their incremental value.
    mask = len(NLP_FIELDS)
    training_without = [r.features[:-mask]+[0]*mask for r in training]
    testing_without = [r.features[:-mask]+[0]*mask for r in testing]
    ablation_scaler = StandardScaler().fit(training_without)
    ablation = LogisticRegression(max_iter=1000,random_state=seed).fit(
        ablation_scaler.transform(training_without),[r.label for r in training])
    without_nlp = metrics(labels,ablation.predict_proba(ablation_scaler.transform(testing_without))[:,1],0.5)
    report = {"seed":seed,"train_rows":len(training),"test_rows":len(testing),
              "train_groups":len({r.group for r in training}),"test_groups":len({r.group for r in testing}),
              "source":"synthetic-only, not real-world validation","ml":ml,"baseline":baseline,"without_language":without_nlp}
    return model, report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--seed",type=int,default=42)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    model,report=train(args.seed)
    for name,data in (("model.json",model),("evaluation.json",report)):
        (args.output/name).write_text(json.dumps(data,indent=2,allow_nan=False)+"\n", encoding="utf-8")
