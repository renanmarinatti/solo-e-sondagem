"""Mapas da E2: Au, balanço do As e regolito, com os furos por cima.

Uso: uv run python -m solo.maps (depois de solo.anomaly). Grava em docs/figuras/.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LogNorm  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

from solo.anomaly import load_collars  # noqa: E402
from solo.soil import OUTPUT  # noqa: E402

FIGURES = Path("docs/figuras")
REGOLITH_COLORS = {
    "residual": "#7a5c3e",
    "coluvio_local": "#d9a441",
    "transportado": "#4f8fbf",
    "indefinido": "#9a9a9a",
    "sem_log": "#e6e6e6",
}


def _frame(ax, soil: pd.DataFrame, collars: pd.DataFrame, margin: float = 40) -> None:
    x0, x1 = soil["x"].min() - margin, soil["x"].max() + margin
    y0, y1 = soil["y"].min() - margin, soil["y"].max() + margin
    near = collars[collars["x"].between(x0, x1) & collars["y"].between(y0, y1)]
    ax.scatter(near["x"], near["y"], marker="+", s=18, c="black", lw=0.7, label="boca de furo")
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.ticklabel_format(useOffset=False, style="plain")
    ax.tick_params(labelsize=7)
    ax.set_xlabel("Leste (m, MGA zona 50)", fontsize=8)
    ax.set_ylabel("Norte (m)", fontsize=8)


def main() -> None:
    soil = pd.read_csv(OUTPUT / "solo_2012_anomalia.csv")
    collars = load_collars()
    FIGURES.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(1, 3, figsize=(15, 5.2), constrained_layout=True)
    ax = axes[0]
    sc = ax.scatter(soil["x"], soil["y"], c=soil["Au"] * 1000, norm=LogNorm(), cmap="viridis", s=14)
    anomalous = soil[soil["anomalo_Au"]]
    ax.scatter(
        anomalous["x"],
        anomalous["y"],
        s=60,
        facecolors="none",
        edgecolors="red",
        lw=0.9,
        label="Au anômalo",
    )
    fig.colorbar(sc, ax=ax, shrink=0.8).set_label("Au (ppb, escala log)", fontsize=8)
    _frame(ax, soil, collars)
    ax.set_title("Au no solo de 2012", fontsize=10)
    ax.legend(fontsize=7, loc="lower left")

    ax = axes[1]
    sc = ax.scatter(soil["x"], soil["y"], c=soil["balanco_as"], cmap="magma", s=14)
    anomalous = soil[soil["anomalo_As"]]
    ax.scatter(
        anomalous["x"],
        anomalous["y"],
        s=60,
        facecolors="none",
        edgecolors="cyan",
        lw=0.9,
        label="As anômalo",
    )
    fig.colorbar(sc, ax=ax, shrink=0.8).set_label("balanço ILR do As (sem Au)", fontsize=8)
    _frame(ax, soil, collars)
    ax.set_title("As contra as outras partes", fontsize=10)
    ax.legend(fontsize=7, loc="lower left")

    ax = axes[2]
    for name, color in REGOLITH_COLORS.items():
        part = soil[soil["regolito"] == name]
        ax.scatter(part["x"], part["y"], c=color, s=14, label=f"{name} ({len(part)})")
    _frame(ax, soil, collars)
    ax.set_title("Regolito do furo mais próximo (até 50 m)", fontsize=10)
    ax.legend(fontsize=7, loc="lower left")

    fig.suptitle("Glenburgh, solo de 2012: malha de 25 × 10 m. Dados: WAMEX A93504.", fontsize=10)
    fig.savefig(FIGURES / "e2_mapas.png", dpi=150)
    plt.close(fig)

    distance, _ = cKDTree(collars[["x", "y"]].to_numpy()).query(soil[["x", "y"]].to_numpy())
    fig, ax = plt.subplots(figsize=(6, 4), constrained_layout=True)
    for lo, hi in [(0, 25), (25, 50), (50, 100), (100, np.inf)]:
        mask = (distance >= lo) & (distance < hi)
        values = np.sort(soil.loc[mask, "Au"].to_numpy() * 1000)
        label = (
            f"furo a {lo}-{hi:.0f} m ({mask.sum()})"
            if np.isfinite(hi)
            else f"furo a mais de {lo} m ({mask.sum()})"
        )
        ax.plot(values, np.linspace(0, 1, len(values)), label=label)
    ax.set_xscale("log")
    ax.set_xlabel("Au no solo (ppb)")
    ax.set_ylabel("fração acumulada")
    ax.set_title("Quanto mais longe do furo, mais baixo o Au do solo", fontsize=10)
    ax.legend(fontsize=8)
    fig.savefig(FIGURES / "e2_au_por_distancia_ao_furo.png", dpi=150)
    plt.close(fig)
    print(f"figuras em {FIGURES}")


if __name__ == "__main__":
    main()
