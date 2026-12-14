"""E5: onde o solo, sozinho, apontaria e o relatório não tem furo (Katanning South).

Os furos são só os do relatório A94616 (julho de 2011 a junho de 2012). Sondagem de outros anos
ou de outras empresas não está aqui, então "sem furo" quer dizer "sem furo nestes dados".

- Limiar robusto do Au (mediana + 2 MAD no log) **por campanha**: a A (malha de 50 m) e a B
  (regional, cerca de 97 m) não foram niveladas entre si, e o limiar de cada uma é o jeito mais
  simples de não misturar fundos diferentes.
- Alvo: grupo de pelo menos 3 amostras anômalas ligadas por distâncias de até 250 m, com a
  amostra mais próxima de um furo a mais de 500 m de qualquer boca.
- A E4 mostrou que o solo não previu o AC de primeira passada em Lukin. O mapa diz onde o solo
  apontaria, não onde há ouro.

Uso: uv run python -m solo.targets (depois de solo.katanning_etapas)
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from solo.anomaly import robust_threshold
from solo.katanning import OUTPUT, load_collars, load_soil

LINK_M = 250.0
MIN_SAMPLES = 3
UNDRILLED_M = 500.0


def clusters(xy: np.ndarray, link: float = LINK_M) -> np.ndarray:
    """Rótulo de grupo por componentes conexos com ligação de até `link` metros."""
    if len(xy) == 0:
        return np.array([], dtype=int)
    pairs = cKDTree(xy).sparse_distance_matrix(cKDTree(xy), link, output_type="coo_matrix")
    return connected_components(pairs, directed=False)[1]


def main() -> None:
    soil, _ = load_soil()
    soil = soil.dropna(subset=["Au"]).reset_index(drop=True)
    collars = load_collars()
    limits = {}
    for campaign, group in soil.groupby("campanha"):
        limits[campaign] = robust_threshold(group["Au"])["limiar_robusto"]
    soil["limiar_Au"] = soil["campanha"].map(limits)
    soil["anomalo"] = soil["Au"] > soil["limiar_Au"]
    soil["dist_furo_m"] = cKDTree(collars[["x", "y"]].to_numpy()).query(
        soil[["x", "y"]].to_numpy()
    )[0]
    anom = soil[soil["anomalo"]].copy()
    anom["grupo"] = clusters(anom[["x", "y"]].to_numpy())
    summary = (
        anom.groupby("grupo")
        .agg(
            amostras=("amostra", "size"),
            campanha=("campanha", lambda c: "".join(sorted(set(c)))),
            au_max_ppb=("Au", lambda v: round(v.max() * 1e3, 1)),
            x=("x", "mean"),
            y=("y", "mean"),
            dist_furo_min_m=("dist_furo_m", "min"),
        )
        .reset_index()
    )
    targets = summary[
        (summary["amostras"] >= MIN_SAMPLES) & (summary["dist_furo_min_m"] > UNDRILLED_M)
    ].sort_values("amostras", ascending=False)
    targets.to_csv(OUTPUT / "alvos.csv", index=False)
    soil.to_csv(OUTPUT / "solo_ab.csv", index=False)
    print("limiares (ppb):", {k: round(v * 1e3, 2) for k, v in limits.items()})
    print("anômalas por campanha:", soil.groupby("campanha")["anomalo"].sum().to_dict())
    print(f"grupos com >= {MIN_SAMPLES} amostras: {(summary['amostras'] >= MIN_SAMPLES).sum()}")
    print(f"alvos sem furo a {UNDRILLED_M:.0f} m: {len(targets)}")
    print(targets.head(10).round(0).to_string(index=False))
    figure(soil, collars, targets)


def figure(soil: pd.DataFrame, collars: pd.DataFrame, targets: pd.DataFrame) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 9))
    ax.scatter(soil["x"], soil["y"], s=2, c="#cfcfcf", label="solo (campanhas A e B)")
    anom = soil[soil["anomalo"]]
    ax.scatter(anom["x"], anom["y"], s=10, c="#f47230", label=f"solo com Au anômalo ({len(anom)})")
    ax.scatter(
        collars["x"],
        collars["y"],
        s=4,
        c="#1f1f1f",
        marker="+",
        lw=0.6,
        label=f"furos ({len(collars)})",
    )
    for rank, row in enumerate(targets.head(10).itertuples(), start=1):
        ax.scatter(row.x, row.y, s=500, facecolors="none", edgecolors="#257de0", lw=2)
        ax.annotate(
            str(rank),
            (row.x, row.y),
            xytext=(12, 8) if rank % 2 else (-22, -20),
            textcoords="offset points",
            color="#1f1f1f",
            fontsize=10,
            fontweight="bold",
        )
    ax.scatter(
        [],
        [],
        s=200,
        facecolors="none",
        edgecolors="#257de0",
        lw=2,
        label=f"alvo sem furo destes dados a {UNDRILLED_M:.0f} m (os 10 maiores)",
    )
    ax.set_aspect("equal")
    ax.set_xlabel("E (m, MGA zona 50)", color="#3d3d3d")
    ax.set_ylabel("N (m)", color="#3d3d3d")
    ax.set_title(
        "Katanning South: onde o solo apontaria e este relatório não tem furo",
        loc="left",
        fontsize=11,
        color="#1f1f1f",
    )
    ax.legend(loc="lower left", fontsize=8, markerscale=1.5, frameon=True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    out = Path("docs/figuras/e5_alvos.png")
    fig.savefig(out, dpi=130, bbox_inches="tight", facecolor="white")


def cover(path: Path = Path("docs/figuras/capa.png")) -> None:
    """Capa do case no site (1200 × 750): o Au do solo em Lukin, sem eixo nem texto."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    a = pd.read_csv(OUTPUT / "solo_a.csv")
    near = pd.read_csv(OUTPUT / "furos_solo.csv")
    ac = near[(near["tipo"] == "AC") & (near["prospecto"] == "LUKIN")]
    cx, cy = ac["x"].median(), ac["y"].median()
    half_w, half_h = 2400, 1500
    s = a[a["x"].between(cx - half_w, cx + half_w) & a["y"].between(cy - half_h, cy + half_h)]
    fig = plt.figure(figsize=(12, 7.5), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_facecolor("#10161c")
    ax.scatter(s["x"], s["y"], c=np.log10(s["Au"] * 1e3), s=55, cmap="viridis", lw=0)
    ax.scatter(ac["x"], ac["y"], marker="+", s=40, c="#f2f2f2", lw=1)
    ax.set_xlim(cx - half_w, cx + half_w)
    ax.set_ylim(cy - half_h, cy + half_h)
    ax.set_aspect("equal", adjustable="datalim")
    ax.axis("off")
    fig.patch.set_facecolor("#10161c")
    fig.savefig(path, dpi=100, facecolor=fig.get_facecolor())


if __name__ == "__main__":
    main()
    cover()
