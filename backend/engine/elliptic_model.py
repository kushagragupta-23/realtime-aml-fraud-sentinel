"""Serve the gradient-boosting model trained on the Elliptic Bitcoin dataset.

The model file is a joblib pickle, and loading a pickle can run code, so it is only loaded
after its SHA-256 matches the value recorded at training time in ``models/elliptic_hgb.json``.
"""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

MODEL_DIR = Path(__file__).resolve().parents[2] / "models"
MODEL_FILE = MODEL_DIR / "elliptic_hgb.joblib"
META_FILE = MODEL_DIR / "elliptic_hgb.json"
RESULTS_FILE = Path(__file__).resolve().parents[2] / "results" / "elliptic_metrics.json"


class EllipticModel:
    def __init__(self, model: Any, meta: dict):
        self.model = model
        self.threshold = float(meta["threshold"])
        self.feature_names: list[str] = meta["feature_names"]

    @classmethod
    def load(cls) -> EllipticModel:
        import joblib

        meta = json.loads(META_FILE.read_text())
        digest = hashlib.sha256(MODEL_FILE.read_bytes()).hexdigest()
        if digest != meta["sha256"]:
            raise RuntimeError("elliptic model file does not match its recorded checksum; refusing to load")
        return cls(joblib.load(MODEL_FILE), meta)

    def score(self, features: list[list[float]]) -> list[dict]:
        x = np.asarray(features, dtype=np.float32)
        if x.ndim != 2 or x.shape[1] != len(self.feature_names):
            raise ValueError(f"expected rows of {len(self.feature_names)} Elliptic features (time step first)")
        prob = self.model.predict_proba(x)[:, 1]
        return [
            {"illicit_probability": round(float(p), 4), "decision": "FLAG_ILLICIT" if p >= self.threshold else "CLEAR"}
            for p in prob
        ]


@lru_cache(maxsize=1)
def get_model() -> EllipticModel | None:
    try:
        return EllipticModel.load()
    except (FileNotFoundError, ImportError):
        return None


def benchmark() -> dict | None:
    return json.loads(RESULTS_FILE.read_text()) if RESULTS_FILE.exists() else None
