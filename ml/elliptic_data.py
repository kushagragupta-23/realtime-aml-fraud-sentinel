"""Load the Elliptic Bitcoin dataset and build model features.

Elliptic (Weber et al., 2019, "Anti-Money Laundering in Bitcoin") is a graph of 203,769 real
Bitcoin transactions (nodes) and 234,355 payment flows (edges) over 49 two-week time steps.
4,545 transactions are labelled illicit (scams, ransomware, dark markets, ...), 42,019 licit,
and the rest unknown. Each transaction has 166 anonymised features: the time step,
93 local features (amounts, fees, inputs/outputs, ...) and 72 features aggregated from its
one-hop neighbours.

The data is not redistributed here. Download it from Kaggle
(https://www.kaggle.com/datasets/ellipticco/elliptic-data-set) and point ``ELLIPTIC_DIR`` at
the folder with the three CSV files. The SHA-256 checksums below are those of that release.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np

DATA_DIR = Path(os.environ.get("ELLIPTIC_DIR", Path.home() / ".cache" / "aml-sentinel" / "elliptic"))
FILES = {
    "features": ("elliptic_txs_features.csv", "fd7f83573443c9e302e371d3f110e3b6224160f5d1ed8a287757936127800ff0"),
    "classes": ("elliptic_txs_classes.csv", "93e2e7b2405c735ba752bf6ba06b947561deddd1f5a8fc91e46f6a4c0e439493"),
    "edges": ("elliptic_txs_edgelist.csv", "a35053ba68a98e4382cae2ba65b9d9e36b23b6439e02dff084971b1b72a5156e"),
}
N_LOCAL, N_AGG = 93, 72
FEATURE_NAMES = ["time_step"] + [f"local_{i}" for i in range(N_LOCAL)] + [f"agg_{i}" for i in range(N_AGG)]
GRAPH_FEATURE_NAMES = ["in_degree", "out_degree"] + [f"in_mean_local_{i}" for i in range(N_LOCAL)] + [
    f"out_mean_local_{i}" for i in range(N_LOCAL)
]
TRAIN_STEPS = range(1, 35)  # standard temporal split from the Elliptic paper:
TEST_STEPS = range(35, 50)  # train on time steps 1-34, test on the future 35-49


@dataclass
class Elliptic:
    tx_ids: np.ndarray
    time_step: np.ndarray  # (n,)
    features: np.ndarray  # (n, 165) the original features
    graph_features: np.ndarray  # (n, 188) degree + neighbour means of local features
    label: np.ndarray  # 1 illicit, 0 licit, -1 unknown
    in_degree: np.ndarray
    out_degree: np.ndarray

    @property
    def labelled(self) -> np.ndarray:
        return self.label >= 0

    def split(self) -> tuple[np.ndarray, np.ndarray]:
        train = self.labelled & np.isin(self.time_step, list(TRAIN_STEPS))
        test = self.labelled & np.isin(self.time_step, list(TEST_STEPS))
        return train, test


def verify(data_dir: Path = DATA_DIR) -> None:
    for name, sha in FILES.values():
        path = data_dir / name
        if not path.exists():
            raise FileNotFoundError(f"{path} missing: download Elliptic from Kaggle and set ELLIPTIC_DIR")
        h = hashlib.sha256()
        with path.open("rb") as fh:
            for block in iter(lambda: fh.read(1 << 20), b""):
                h.update(block)
        if h.hexdigest() != sha:
            raise RuntimeError(f"{name}: checksum mismatch, not the original Elliptic release")


def load(data_dir: Path = DATA_DIR, check: bool = True) -> Elliptic:
    import pandas as pd

    if check:
        verify(data_dir)
    feats = pd.read_csv(data_dir / FILES["features"][0], header=None)
    classes = pd.read_csv(data_dir / FILES["classes"][0])
    edges = pd.read_csv(data_dir / FILES["edges"][0])

    tx_ids = feats[0].to_numpy()
    index = pd.Series(np.arange(len(tx_ids)), index=tx_ids)
    label_map = {"1": 1, "2": 0, "unknown": -1}
    label = classes.set_index("txId").loc[tx_ids, "class"].astype(str).map(label_map).to_numpy()
    x = feats.iloc[:, 1:].to_numpy(dtype=np.float32)

    src = index.loc[edges["txId1"]].to_numpy()
    dst = index.loc[edges["txId2"]].to_numpy()
    n = len(tx_ids)
    in_deg = np.bincount(dst, minlength=n)
    out_deg = np.bincount(src, minlength=n)
    local = x[:, 1 : 1 + N_LOCAL]

    def neighbour_mean(frm: np.ndarray, to: np.ndarray) -> np.ndarray:
        total = np.zeros_like(local)
        np.add.at(total, to, local[frm])
        count = np.bincount(to, minlength=n)[:, None]
        return total / np.maximum(count, 1)

    graph = np.column_stack([in_deg, out_deg, neighbour_mean(src, dst), neighbour_mean(dst, src)]).astype(np.float32)
    return Elliptic(tx_ids, x[:, 0].astype(int), x, graph, label, in_deg, out_deg)
