import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.engine import elliptic_model
from backend.engine.elliptic_model import EllipticModel, get_model
from backend.main import app

ROOT = Path(__file__).resolve().parents[1]
ROW = [40] + [0.0] * 165


def test_model_loads_and_scores_probabilities():
    model = get_model()
    assert model is not None
    assert len(model.feature_names) == 166 and model.feature_names[0] == "time_step"
    out = model.score([ROW, ROW])
    assert len(out) == 2
    assert 0.0 <= out[0]["illicit_probability"] <= 1.0
    assert out[0]["decision"] in {"FLAG_ILLICIT", "CLEAR"}


def test_wrong_feature_count_is_rejected():
    with pytest.raises(ValueError):
        get_model().score([[1.0, 2.0, 3.0]])


def test_tampered_model_file_is_refused(tmp_path, monkeypatch):
    bad = tmp_path / "elliptic_hgb.joblib"
    shutil.copy(elliptic_model.MODEL_FILE, bad)
    with bad.open("ab") as fh:
        fh.write(b"tampered")
    monkeypatch.setattr(elliptic_model, "MODEL_FILE", bad)
    with pytest.raises(RuntimeError, match="checksum"):
        EllipticModel.load()


def test_published_benchmark_beats_old_rule_and_matches_literature():
    m = json.loads((ROOT / "results" / "elliptic_metrics.json").read_text())
    by_name = {r["name"]: r for r in m["results"]}
    rule = by_name["Old rule: fan-in or fan-out >= 3"]
    served = by_name["Gradient boosting (served by the API)"]
    assert m["n_test"] == 16670 and m["n_test_illicit"] == 1083
    assert served["f1"] >= 0.75 > rule["f1"]
    # the known failure after the dark-market shutdown (time step 43+) is reported, not hidden
    late = [s for s in m["per_time_step"] if s["time_step"] >= 43]
    assert max(s["recall"] for s in late) < 0.6


def test_api_endpoints():
    client = TestClient(app)
    assert client.get("/api/v1/ml/benchmark").json()["n_test"] == 16670
    r = client.post("/api/v1/ml/score", json={"features": [ROW]})
    assert r.status_code == 200 and len(r.json()["results"]) == 1
    assert client.post("/api/v1/ml/score", json={"features": [[1, 2]]}).status_code == 422
