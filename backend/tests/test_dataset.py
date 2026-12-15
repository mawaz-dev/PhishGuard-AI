import json
import pytest
from app.dataset import FEATURE_NAMES, SCHEMA_VERSION, export, synthetic_rows, vector


def test_feature_order_and_types():
    for row in synthetic_rows():
        assert len(row.features) == len(FEATURE_NAMES)
        assert all(type(value) is int and value >= 0 for value in row.features)
    assert len(set(FEATURE_NAMES)) == len(FEATURE_NAMES)
    assert vector(url="https://example.test")[0] == 0
    assert vector(message="Subject: Demo\n\nText")[0] == 1
    with pytest.raises(ValueError):
        vector()


def test_balanced_reproducible_groups():
    rows = synthetic_rows()
    assert len(rows) == 480
    assert rows == synthetic_rows()
    assert rows != synthetic_rows(43)
    assert sum(r.label for r in rows) == 240
    assert len({r.group for r in rows}) == 60
    for group in {r.group for r in rows}:
        assert len({r.label for r in rows if r.group == group}) == 1


def test_export_contains_only_features(tmp_path):
    output = tmp_path / "fixture.json"
    export(output)
    data = json.loads(output.read_text())
    assert data["schema_version"] == SCHEMA_VERSION
    assert data["source"] == "synthetic-only"
    assert set(data["rows"][0]) == {"group", "label", "features"}
    assert "example.test" not in output.read_text()
