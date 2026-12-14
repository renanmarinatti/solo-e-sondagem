"""E3: rótulos a partir da sondagem de Glenburgh, ligados ao solo de 2012.

Premissas declaradas (todas mudam o resultado, e a tabela de sensibilidade mostra quanto):

- **Teor por intervalo:** Au em ppm (= g/t). Ensaio a fogo (FA) primeiro; sem ele, água-régia
  (AR, digestão parcial, só nos furos de AC e RAB). Repetições de laboratório ficam de fora.
  `X` é intervalo sem resultado.
- **Sobreposição:** quando há amostra de 1 m dentro de um compósito de 4 m, vale a mais fina.
- **Interseção:** intervalos seguidos, cada um com teor ≥ corte, sem buraco entre eles (sem
  diluição interna). Teor ponderado pela largura; a melhor é a de maior metro × grama.
- **Profundidade:** só os primeiros 60 m ao longo do furo. O solo enxerga o perfil de
  intemperismo raso, não a mineralização a 150 m.
- **Rótulo:** positivo se a melhor interseção tem ≥ 4 m a ≥ 0,5 g/t. Furo sem análise não
  ganha rótulo.
- **Ligação com o solo:** cada furo recebe a amostra de solo de 2012 mais próxima da boca, se
  estiver a até 25 m (pouco mais que o espaçamento de 25 m entre linhas).

Uso: uv run python -m solo.labels
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import spearmanr

from solo.anomaly import _find, load_collars
from solo.soil import OUTPUT
from solo.wamex import read

# (arquivo, colunas em ordem de prioridade: (coluna, família do método, fator para ppm))
ASSAY_FILES = {
    "GB_WADG3_ASS2011A.txt": [("Au_FA50/AAS", "FA", 1.0), ("Au_FA50/AAS_", "FA", 1.0)],
    "E09_1325_2012_A_03_DHAssay.txt": [
        ("Au_FA50/AA", "FA", 1.0),
        ("Au_FA50/AAS", "FA", 1.0),
        ("Au_WAR25", "AR", 1e-3),
        ("Au_WAR40", "AR", 1e-3),
    ],
    "GB_WADG3_ASS2013A.txt": [("Au", None, 1.0)],
}
CUTOFF_GT = 0.5
MIN_LENGTH_M = 4.0
MAX_DEPTH_M = 60.0
LINK_DISTANCE_M = 25.0


def load_assays() -> pd.DataFrame:
    """Um teor de Au (ppm) por intervalo, com a família do método."""
    frames = []
    for name, columns in ASSAY_FILES.items():
        d = read(_find(name)).data
        au = pd.Series(np.nan, index=d.index)
        method = pd.Series("", index=d.index, dtype=object)
        for column, family, factor in columns:
            values = pd.to_numeric(d[column].str.strip(), errors="coerce") * factor
            fill = au.isna() & values.notna()
            au[fill] = values[fill]
            if family is None:  # 2013: o método vem numa coluna
                method[fill] = np.where(d.loc[fill, "Assay_code"].str.startswith("FA"), "FA", "AR")
            else:
                method[fill] = family
        frames.append(
            pd.DataFrame(
                {
                    "furo": d["Hole_ID"].str.strip(),
                    "de": pd.to_numeric(d["Depfrom"], errors="coerce"),
                    "ate": pd.to_numeric(d["Depto"], errors="coerce"),
                    "au": au,
                    "metodo": method,
                }
            )
        )
    out = pd.concat(frames, ignore_index=True).dropna(subset=["de", "ate", "au"])
    return out[out["ate"] > out["de"]]


def drop_overlaps(intervals: pd.DataFrame) -> pd.DataFrame:
    """Em cada furo, fica o intervalo mais fino quando dois se sobrepõem."""
    kept = []
    for _, hole in intervals.groupby("furo", sort=False):
        hole = hole.assign(largura=hole["ate"] - hole["de"]).sort_values(["largura", "de"])
        taken: list[tuple[float, float]] = []
        for row in hole.itertuples():
            if all(row.ate <= a or row.de >= b for a, b in taken):
                taken.append((row.de, row.ate))
                kept.append(row.Index)
    return intervals.loc[kept].sort_values(["furo", "de"])


@dataclass
class Intercept:
    de: float
    ate: float
    teor: float

    @property
    def metros(self) -> float:
        return self.ate - self.de

    @property
    def gm(self) -> float:
        return self.metros * self.teor


def best_intercept(hole: pd.DataFrame, cutoff: float, max_depth: float) -> Intercept | None:
    """Melhor interseção (maior metro × grama) com cada intervalo ≥ corte e sem buraco."""
    hole = hole[hole["de"] < max_depth].sort_values("de")
    best, run = None, []

    def close(run):
        if not run:
            return None
        de = run[0][0]
        ate = run[-1][1]
        weight = sum(b - a for a, b, _ in run)
        return Intercept(de, ate, sum((b - a) * g for a, b, g in run) / weight)

    previous_end = None
    for row in hole.itertuples():
        ate = min(row.ate, max_depth)
        contiguous = previous_end is not None and abs(row.de - previous_end) < 1e-6
        if row.au >= cutoff:
            if run and not contiguous:
                candidate = close(run)
                best = candidate if best is None or candidate.gm > best.gm else best
                run = []
            run.append((row.de, ate, row.au))
        elif run:
            candidate = close(run)
            best = candidate if best is None or candidate.gm > best.gm else best
            run = []
        previous_end = row.ate
    candidate = close(run)
    if candidate is not None and (best is None or candidate.gm > best.gm):
        best = candidate
    return best


def label_holes(
    intervals: pd.DataFrame,
    cutoff: float = CUTOFF_GT,
    min_length: float = MIN_LENGTH_M,
    max_depth: float = MAX_DEPTH_M,
) -> pd.DataFrame:
    rows = []
    for hole_id, hole in intervals.groupby("furo"):
        shallow = hole[hole["de"] < max_depth]
        best = best_intercept(hole, cutoff, max_depth)
        rows.append(
            {
                "furo": hole_id,
                "metodo": "AR" if (shallow["metodo"] == "AR").all() else "FA",
                "au_max_raso": shallow["au"].max() if len(shallow) else np.nan,
                "metros": best.metros if best else 0.0,
                "teor": best.teor if best else 0.0,
                "gm": best.gm if best else 0.0,
                "de_intersecao": best.de if best else np.nan,
                "positivo": bool(best and best.metros >= min_length),
            }
        )
    return pd.DataFrame(rows)


def link_soil(holes: pd.DataFrame, soil: pd.DataFrame) -> pd.DataFrame:
    dist, idx = cKDTree(soil[["x", "y"]].to_numpy()).query(holes[["x", "y"]].to_numpy())
    out = holes.copy()
    out["dist_solo_m"] = dist
    out["amostra"] = soil["amostra"].to_numpy()[idx]
    return out


def sensitivity(intervals: pd.DataFrame, holes: pd.Series) -> pd.DataFrame:
    sub = intervals[intervals["furo"].isin(holes)]
    rows = []
    for cutoff in (0.1, 0.5, 1.0):
        for min_length in (1.0, 4.0):
            for max_depth in (MAX_DEPTH_M, np.inf):
                lab = label_holes(sub, cutoff, min_length, max_depth)
                rows.append(
                    {
                        "corte_gt": cutoff,
                        "min_m": min_length,
                        "prof_max_m": max_depth,
                        "positivos": int(lab["positivo"].sum()),
                        "fracao": round(lab["positivo"].mean(), 3),
                    }
                )
    return pd.DataFrame(rows)


def top_grade(intervals: pd.DataFrame, depth: float = 4.0) -> pd.Series:
    """Teor médio ponderado do topo do furo (0 até `depth` m), o que o solo deveria refletir."""
    top = intervals[intervals["de"] < depth]
    width = top["ate"].clip(upper=depth) - top["de"]
    return (top["au"] * width).groupby(top["furo"]).sum() / width.groupby(top["furo"]).sum()


def main() -> None:
    intervals = drop_overlaps(load_assays())
    collars = load_collars()
    labels = label_holes(intervals).merge(collars, on="furo")
    soil = pd.read_csv(OUTPUT / "solo_2012_anomalia.csv")
    linked = link_soil(labels, soil)
    near = linked[linked["dist_solo_m"] <= LINK_DISTANCE_M]
    deep = label_holes(intervals[intervals["furo"].isin(near["furo"])], max_depth=np.inf)
    near = near.merge(
        deep[["furo", "positivo", "de_intersecao"]].rename(
            columns={"positivo": "positivo_qualquer_prof", "de_intersecao": "de_intersecao_prof"}
        ),
        on="furo",
    ).join(top_grade(intervals).rename("au_topo_4m"), on="furo")
    table = near.merge(
        soil[["amostra", "Au", "As", "balanco_as", "regolito", "anomalo_Au", "anomalo_As"]],
        on="amostra",
    )
    linked.to_csv(OUTPUT / "furos_rotulos.csv", index=False)
    table.to_csv(OUTPUT / "furos_solo_2012.csv", index=False)
    sens = sensitivity(intervals, near["furo"])
    sens.to_csv(OUTPUT / "rotulos_sensibilidade.csv", index=False)

    print(f"intervalos {len(intervals)}, furos rotulados {len(labels)}")
    print(f"positivos em todos: {labels['positivo'].sum()} ({labels['positivo'].mean():.1%})")
    print(f"furos a até {LINK_DISTANCE_M:.0f} m do solo de 2012: {len(table)}")
    print(table.groupby(["tipo"])["positivo"].agg(["size", "sum"]))
    print(table.groupby("metodo")["positivo"].agg(["size", "sum"]))
    print(pd.crosstab(table["anomalo_Au"], table["positivo"], margins=True))
    print(pd.crosstab(table["anomalo_Au"], table["positivo_qualquer_prof"], margins=True))
    hit = table[table["positivo_qualquer_prof"]]["de_intersecao_prof"]
    print(f"melhor interseção sem limite de profundidade: n={len(hit)}, mediana {hit.median()} m")
    both = table.dropna(subset=["au_topo_4m"])
    rho = spearmanr(both["Au"], both["au_topo_4m"])
    print(
        f"solo x topo do furo (0-4 m): n={len(both)}, rho {rho.statistic:.2f}, p={rho.pvalue:.2f}"
    )
    print(sens.to_string(index=False))


if __name__ == "__main__":
    main()
