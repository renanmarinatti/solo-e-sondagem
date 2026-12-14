"""Solo de Glenburgh (2012): tabela limpa, geometria da malha e transformação log-razão.

Escolhas da E1, todas em `docs/e1.md`:
- Coordenadas em GDA94 / MGA zona 50 (EPSG:28350). O cabeçalho do arquivo diz zona 54, o que
  poria as amostras a 140° E, fora da Austrália Ocidental.
- Só as amostras `SOIL`. Trado e rocha ficam para outra etapa.
- A composição tem 10 partes: Au por água-régia, As, Co, Cu, Ni, Pb e Zn por ICP-MS e Cr, Fe e
  Mn por ICP-OES. A Ag fica de fora: 151 das 600 amostras vêm com `X`, sem valor.
- Tudo em ppm antes da log-razão (o Au vem em ppb).

Uso: uv run python -m solo.soil
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from solo.wamex import read

SOURCE = Path("data/interim/A93504/A093504_geochem_17585768/Appendix 3 - Digital Data")
SOIL_FILE = "E09_1325_2012_A_08_SSAssay.txt"
OUTPUT = Path("data/interim/glenburgh")
CRS = "EPSG:28350"

# Coluna no arquivo -> nome da parte e fator para ppm.
PARTS = {
    "Au_WAR25": ("Au", 1e-3),
    "As_MAR02/MS": ("As", 1.0),
    "Co_MAR02/MS": ("Co", 1.0),
    "Cr_MAR02OES": ("Cr", 1.0),
    "Cu_MAR02/MS": ("Cu", 1.0),
    "Fe_MAR02OES": ("Fe", 1.0),
    "Mn_MAR02OES": ("Mn", 1.0),
    "Ni_MAR02/MS": ("Ni", 1.0),
    "Pb_MAR02/MS": ("Pb", 1.0),
    "Zn_MAR02/MS": ("Zn", 1.0),
}
ELEMENTS = [name for name, _ in PARTS.values()]


def load_soil(folder: Path = SOURCE) -> pd.DataFrame:
    """Amostras de solo com x, y e as 10 partes em ppm; falha se faltar valor."""
    w = read(folder / SOIL_FILE)
    raw = w.data[w.data["Sample_code"].str.strip().str.upper() == "SOIL"]
    table = pd.DataFrame(
        {
            "amostra": raw["Sample_ID"].str.strip().to_numpy(),
            "x": pd.to_numeric(raw["NAT_East"]).to_numpy(),
            "y": pd.to_numeric(raw["NAT_North"]).to_numpy(),
        }
    )
    for column, (name, factor) in PARTS.items():
        values = pd.to_numeric(raw[column], errors="raise").to_numpy() * factor
        if np.isnan(values).any() or (values <= 0).any():
            raise ValueError(f"{column}: valor ausente, nulo ou abaixo do limite")
        table[name] = values
    if table["amostra"].duplicated().any():
        raise ValueError("amostra repetida")
    return table


def grid_geometry(xy: np.ndarray, line_gap_min: float = 5.0) -> dict:
    """Direção das linhas, passo na linha e espaçamento entre linhas.

    A direção vem do vetor até o vizinho mais próximo, que numa malha retangular aponta ao
    longo da linha. As linhas saem agrupando a coordenada perpendicular a essa direção.
    """
    dist, idx = cKDTree(xy).query(xy, k=2)
    vectors = xy[idx[:, 1]] - xy
    angles = np.degrees(np.arctan2(vectors[:, 1], vectors[:, 0])) % 180
    mode = np.round(angles).astype(int)
    main = np.bincount(mode).argmax()
    angle = float(np.median(angles[np.abs(angles - main) <= 10]))
    a = np.radians(angle)
    across = xy @ np.array([-np.sin(a), np.cos(a)])
    order = np.sort(across)
    gaps = np.diff(order)
    breaks = gaps[gaps > line_gap_min]
    return {
        "angulo_leste_graus": angle,
        "azimute_graus": (90 - angle) % 360,
        "passo_na_linha_m": float(np.median(dist[:, 1])),
        "entre_linhas_m": float(np.median(breaks)) if len(breaks) else float("nan"),
        "linhas": int(len(breaks) + 1),
    }


def clr(parts: pd.DataFrame) -> pd.DataFrame:
    """Log-razão centrada: log da parte menos a média dos logs da amostra."""
    logs = np.log(parts.to_numpy(dtype=float))
    return pd.DataFrame(
        logs - logs.mean(axis=1, keepdims=True), index=parts.index, columns=parts.columns
    )


def variation_matrix(parts: pd.DataFrame) -> pd.DataFrame:
    """Variância de log(xi/xj) para cada par. Zero quer dizer proporcionalidade perfeita.

    Ao contrário da correlação, não muda se outras partes entram ou saem da composição.
    """
    logs = np.log(parts.to_numpy(dtype=float))
    diff = logs[:, :, None] - logs[:, None, :]
    return pd.DataFrame(diff.var(axis=0, ddof=1), index=parts.columns, columns=parts.columns)


def main() -> None:
    soil = load_soil()
    geometry = grid_geometry(soil[["x", "y"]].to_numpy())
    OUTPUT.mkdir(parents=True, exist_ok=True)
    soil.to_csv(OUTPUT / "solo_2012.csv", index=False)
    coords = clr(soil[ELEMENTS]).add_prefix("clr_")
    pd.concat([soil[["amostra", "x", "y"]], coords], axis=1).to_csv(
        OUTPUT / "solo_2012_clr.csv", index=False
    )
    variation_matrix(soil[ELEMENTS]).round(3).to_csv(OUTPUT / "variacao_2012.csv")
    print(f"{len(soil)} amostras de solo; malha: {geometry}")


if __name__ == "__main__":
    main()
