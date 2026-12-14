import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold

from solo.katanning_etapas import PARTS
from solo.models import blocks, features, out_of_fold


def _soil():
    rng = np.random.default_rng(0)
    soil = pd.DataFrame({"x": [0.0, 50.0, 400.0], "y": [0.0, 0.0, 0.0]})
    for p in PARTS:
        soil[p] = rng.uniform(1, 2, 3)
    soil["Au"] = [1.0, 10.0, 100.0]
    soil["balanco_pf"] = [0.0, 1.0, 2.0]
    return soil


def test_features_take_nearest_and_neighbourhood_max():
    holes = pd.DataFrame({"x": [10.0, 390.0], "y": [0.0, 0.0]})
    f = features(holes, _soil())
    assert np.allclose(f["log_au"], np.log([1.0, 100.0]))
    assert np.allclose(f["log_au_max100"], np.log([10.0, 100.0]))  # o vizinho a 40 m entra
    assert np.allclose(f["ag_ilr_max100"], [1.0, 2.0])


def test_blocks_group_by_500_m_squares():
    holes = pd.DataFrame({"x": [10.0, 490.0, 510.0], "y": [10.0, 10.0, 10.0]})
    g = blocks(holes)
    assert g[0] == g[1] != g[2]


def test_out_of_fold_predicts_each_hole_once_without_seeing_it():
    rng = np.random.default_rng(1)
    x = pd.DataFrame({"a": rng.normal(size=40)})
    y = (x["a"] > 0).to_numpy().astype(int)
    pred = out_of_fold(LogisticRegression, x, y, StratifiedKFold(4).split(x, y))
    assert not np.isnan(pred).any()
    assert ((pred > 0.5) == y).mean() > 0.8
