"""E2: regolito, fundo robusto e anomalia no solo de Glenburgh (2012).

- **Regolito:** o código do primeiro intervalo (de 0 m) do furo mais próximo, até 50 m, em três
  classes. Códigos da Gascoyne Resources (`Logging Codes.pdf`, no relatório A90291).
- **Fundo e limiar:** no log do teor, mediana e MAD escalada (1,4826 × MAD). Anômalo é o que
  passa de mediana + 2 × MAD escalada. Classe de regolito com pelo menos 30 amostras e regolito
  conhecido ganha limiar próprio; as outras usam o limiar de todas as amostras. Ao lado, o
  limiar clássico (média + 2 desvios-padrão do log), para comparar.
- **Pathfinder:** balanço ILR do As contra as outras oito partes, sem o Au. O balanço de (Au, As)
  contra o resto vira só Au (correlação de 0,96 com o log do Au), porque a variância do Au domina;
  sem o Au, o As vira um sinal independente para comparar com ele.

Uso: uv run python -m solo.anomaly
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from solo.soil import ELEMENTS, OUTPUT, load_soil
from solo.wamex import read

INTERIM = Path("data/interim")
LITHOLOGY_FILES = [
    "GB_WADL3_GEO2011A.txt",
    "E09_1325_2012_A_02_Lithology.txt",
    "GB_WADL3_GEO2012A.txt",
]
COLLAR_FILES = [
    "GB_WASL3_COLL2011A.txt",
    "E09_1325_2012_A_01_DrillCollars.txt",
    "GB_WASL3_COLL2013A.txt",
]
MAX_DISTANCE_M = 50.0
MAD_SCALE = 1.4826
PATHFINDER = "As"
MIN_GROUP = 30
OWN_THRESHOLD = ("residual", "coluvio_local")

# Prefixos dos códigos de superfície, já em maiúsculas.
TRANSPORTED = ("QSS", "QSA", "QST", "QSD", "QSE", "QSL", "QS", "QT", "QG", "LTL", "LTC")
LOCAL_COLLUVIUM = ("QSC",)
RESIDUAL = (
    "QR",
    "RL",
    "LC",
    "LP",
    "LN",
    "LF",
    "GOS",
    "X",
    "V",
    "M",
    "U",
    "A",
    "G",
    "I",
    "S",
    "QTZ",
)


def regolith_class(code: str) -> str:
    """Classe de regolito a partir do código do topo do furo."""
    code = (code or "").strip().upper()
    if not code or code == "QH":
        return "indefinido"
    if code.startswith(LOCAL_COLLUVIUM):
        return "coluvio_local"
    if code.startswith(TRANSPORTED):
        return "transportado"
    if code.startswith(RESIDUAL):
        return "residual"
    return "indefinido"


def _find(name: str) -> Path:
    return next(INTERIM.rglob(name))


def load_collars() -> pd.DataFrame:
    frames = []
    for name in COLLAR_FILES:
        d = read(_find(name)).data
        frames.append(
            pd.DataFrame(
                {
                    "furo": d["Hole_ID"].str.strip(),
                    "tipo": d["Drill_code"].str.strip(),
                    "x": pd.to_numeric(d["Xcoordinate"], errors="coerce"),
                    "y": pd.to_numeric(d["Ycoordinate"], errors="coerce"),
                }
            )
        )
    return pd.concat(frames).drop_duplicates("furo").dropna(subset=["x", "y"])


def load_surface_codes() -> pd.Series:
    frames = []
    for name in LITHOLOGY_FILES:
        d = read(_find(name)).data
        frames.append(
            pd.DataFrame(
                {
                    "furo": d["Hole_ID"].str.strip(),
                    "de": pd.to_numeric(d["Depfrom"], errors="coerce"),
                    "codigo": d["Lith1_Code"].str.strip(),
                }
            )
        )
    lith = pd.concat(frames)
    top = lith[lith["de"] == 0].drop_duplicates("furo")
    return top.set_index("furo")["codigo"]


def assign_regolith(soil: pd.DataFrame, collars: pd.DataFrame, codes: pd.Series) -> pd.DataFrame:
    logged = collars[collars["furo"].isin(codes.index)]
    dist, idx = cKDTree(logged[["x", "y"]].to_numpy()).query(soil[["x", "y"]].to_numpy())
    nearest = logged["furo"].to_numpy()[idx]
    classes = [regolith_class(codes[h]) for h in nearest]
    out = soil.copy()
    out["furo_regolito"] = nearest
    out["dist_regolito_m"] = dist
    out["regolito"] = np.where(dist <= MAX_DISTANCE_M, classes, "sem_log")
    return out


def robust_threshold(values: pd.Series, k: float = 2.0) -> dict:
    """Limiar no log: robusto (mediana e MAD) e clássico (média e desvio)."""
    logs = np.log(values.to_numpy(dtype=float))
    median = np.median(logs)
    mad = MAD_SCALE * np.median(np.abs(logs - median))
    return {
        "n": int(len(logs)),
        "mediana": float(np.exp(median)),
        "limiar_robusto": float(np.exp(median + k * mad)),
        "limiar_classico": float(np.exp(logs.mean() + k * logs.std(ddof=1))),
    }


def ilr_balance(parts: pd.DataFrame, numerator: list[str]) -> pd.Series:
    """Balanço ILR: sqrt(r·s/(r+s)) · ln(média geométrica de cima / média geométrica de baixo)."""
    denominator = [c for c in parts.columns if c not in numerator]
    r, s = len(numerator), len(denominator)
    logs = np.log(parts.astype(float))
    top = logs[numerator].mean(axis=1)
    bottom = logs[denominator].mean(axis=1)
    return np.sqrt(r * s / (r + s)) * (top - bottom)


def main() -> None:
    soil = assign_regolith(load_soil(), load_collars(), load_surface_codes())
    others = [e for e in ELEMENTS if e != "Au"]
    soil["balanco_as"] = ilr_balance(soil[others], [PATHFINDER])
    rows = []
    for variable in ["Au", "As"]:
        for group, frame in [("todas", soil), *soil.groupby("regolito")]:
            rows.append(
                {"variavel": variable, "regolito": group, **robust_threshold(frame[variable])}
            )
    thresholds = pd.DataFrame(rows)
    thresholds["usado"] = thresholds["regolito"].isin(OWN_THRESHOLD) & (
        thresholds["n"] >= MIN_GROUP
    ) | (thresholds["regolito"] == "todas")
    for variable in ["Au", "As"]:
        limits = thresholds[thresholds["variavel"] == variable].set_index("regolito")
        overall = limits.loc["todas", "limiar_robusto"]
        own = limits.loc[limits["usado"], "limiar_robusto"]
        limit = soil["regolito"].map(own).fillna(overall)
        soil[f"limiar_{variable}"] = limit
        soil[f"anomalo_{variable}"] = soil[variable] > limit
        soil[f"anomalo_{variable}_global"] = soil[variable] > overall
    OUTPUT.mkdir(parents=True, exist_ok=True)
    soil.to_csv(OUTPUT / "solo_2012_anomalia.csv", index=False)
    thresholds.to_csv(OUTPUT / "limiares_2012.csv", index=False)
    print(soil["regolito"].value_counts().to_string())
    print(thresholds.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
