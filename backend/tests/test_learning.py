import math
import pytest
from app.dataset import synthetic_rows
from app.learning import grouped_split, train, probability


def test_group_holdout_is_disjoint_and_stratified():
    training, testing = grouped_split(synthetic_rows())
    assert len(training)+len(testing)==480
    assert not {r.group for r in training} & {r.group for r in testing}
    assert {r.label for r in training}=={r.label for r in testing}=={0,1}


def test_numeric_model_and_report_reproducible():
    model, report = train()
    assert model["source"]=="synthetic-only"
    assert report == train()[1]
    assert report["train_groups"]+report["test_groups"]==60
    for key in ("ml","baseline"):
        assert sum(report[key]["confusion"].values())==report["test_rows"]
        assert 0 <= report[key]["roc_auc"] <= 1
    features=synthetic_rows()[0].features
    assert 0 <= probability(model,features) <= 1
    with pytest.raises(ValueError):
        probability({**model,"schema_version":"unknown"},features)
    with pytest.raises(ValueError):
        probability({**model,"intercept":math.inf},features)
