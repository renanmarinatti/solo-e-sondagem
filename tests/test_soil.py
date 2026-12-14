import numpy as np
import pandas as pd

from solo.soil import clr, grid_geometry, variation_matrix


def test_grid_geometry_recovers_rotated_grid():
    angle = np.radians(115.0)
    along = np.array([np.cos(angle), np.sin(angle)])
    across = np.array([-np.sin(angle), np.cos(angle)])
    points = [400000 + i * 10 * along + j * 25 * across for i in range(20) for j in range(6)]
    g = grid_geometry(np.array(points))
    assert abs(g["angulo_leste_graus"] - 115.0) < 0.5
    assert abs(g["azimute_graus"] - 335.0) < 0.5
    assert abs(g["passo_na_linha_m"] - 10) < 0.01
    assert abs(g["entre_linhas_m"] - 25) < 0.01
    assert g["linhas"] == 6


def test_clr_rows_sum_to_zero_and_ignore_units():
    parts = pd.DataFrame({"Au": [0.01, 0.2, 1.5], "As": [2.0, 5.0, 9.0], "Fe": [4e4, 5e4, 6e4]})
    c = clr(parts)
    assert np.allclose(c.sum(axis=1), 0)
    ppb = parts.assign(Au=parts["Au"] * 1000)
    # Mudar a unidade de uma parte só desloca as coordenadas por constantes; a variância não muda.
    assert np.allclose(clr(ppb).var(), c.var())


def test_variation_matrix_is_subcompositionally_coherent():
    rng = np.random.default_rng(0)
    parts = pd.DataFrame(rng.lognormal(size=(200, 4)), columns=["Au", "As", "Cu", "Fe"])
    full = variation_matrix(parts)
    sub = variation_matrix(parts[["Au", "As", "Cu"]])
    assert np.isclose(full.loc["Au", "As"], sub.loc["Au", "As"])
    assert np.allclose(np.diag(full), 0)
