import numpy as np
import pandas as pd

from solo.anomaly import ilr_balance, regolith_class, robust_threshold


def test_regolith_class_reads_gascoyne_codes():
    assert regolith_class("Qsc") == "coluvio_local"
    assert regolith_class("QSS") == "transportado"
    assert regolith_class("Qsa") == "transportado"
    assert regolith_class("RLcu") == "residual"
    assert regolith_class("Xmh") == "residual"
    assert regolith_class("") == "indefinido"
    assert regolith_class("Qh") == "indefinido"


def test_robust_threshold_ignores_a_few_extremes():
    rng = np.random.default_rng(1)
    base = pd.Series(rng.lognormal(mean=np.log(0.02), sigma=0.5, size=500))
    spiked = pd.concat([base, pd.Series([50.0] * 10)], ignore_index=True)
    clean, dirty = robust_threshold(base), robust_threshold(spiked)
    # O limiar robusto quase não se move; o clássico sobe muito com os extremos.
    assert dirty["limiar_robusto"] / clean["limiar_robusto"] < 1.1
    assert dirty["limiar_classico"] / clean["limiar_classico"] > 1.5


def test_ilr_balance_formula_and_sign():
    parts = pd.DataFrame({"As": [4.0, 1.0], "Cu": [2.0, 2.0], "Zn": [2.0, 2.0]})
    b = ilr_balance(parts, ["As"])
    expected = np.sqrt(1 * 2 / 3) * np.log(4.0 / 2.0)
    assert np.isclose(b.iloc[0], expected)
    assert b.iloc[0] > b.iloc[1]
