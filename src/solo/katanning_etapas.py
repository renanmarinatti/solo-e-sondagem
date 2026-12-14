"""E1 a E3 em Katanning South, com o mesmo raciocínio de Glenburgh.

- **E1:** subcomposição de 19 partes com até 15% abaixo do limite na campanha A (malha de
  50 m); censura por 0,65 × limite; CLR e matriz de variação. Só a campanha A: a B é regional
  (passo de cerca de 97 m) e quase não toca a A.
- **E2:** limiar robusto (mediana + 2 MAD no log) único. O regolito dos furos (código
  `REG_VARIANT` do intervalo de 0 m, a até 50 m) só alcança cerca de 3% da malha, e os códigos
  não foram decifrados (a tabela está no PDF do relatório): serve para descrever, não para
  separar limiares. O pathfinder é a parte de menor
  variância de log(Au/x) na E1, entrando como balanço ILR contra as outras partes, sem o Au.
- **E3:** rótulo pela melhor interseção nos primeiros 60 m. Principal: 4 m a 0,1 g/t (anomalia
  de AC, a pergunta que o solo pode responder); ao lado, 4 m a 0,5 g/t. Furo ligado à amostra de
  solo mais próxima, até 50 m (o passo na linha).

Uso: uv run python -m solo.katanning_etapas
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from solo.anomaly import MIN_GROUP, ilr_balance, robust_threshold
from solo.katanning import (
    OUTPUT,
    load_assays,
    load_collars,
    load_soil,
    load_surface_regolith,
)
from solo.labels import drop_overlaps, label_holes, top_grade
from solo.soil import clr, variation_matrix

PARTS = [
    "Au", "Ag", "As", "Hg", "Cu", "Pb", "Zn", "Ni", "Co", "Cr",
    "Mo", "Cd", "Fe", "Mn", "Ca", "Mg", "Ba", "Ce", "Th",
]  # fmt: skip
MAX_CENSORED = 0.15
LINK_M = 50.0
CUTOFF_MAIN, CUTOFF_HIGH, MIN_LENGTH, MAX_DEPTH = 0.1, 0.5, 4.0, 60.0


def e1(soil: pd.DataFrame, cens: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    a = (soil["campanha"] == "A") & soil[PARTS].notna().all(axis=1)
    censored = cens.loc[a, PARTS].mean()
    assert (censored <= MAX_CENSORED).all(), censored[censored > MAX_CENSORED]
    parts = soil.loc[a, PARTS]
    var = variation_matrix(parts)
    return var, censored


def assign_regolith(soil: pd.DataFrame, collars: pd.DataFrame, reg: pd.DataFrame) -> pd.Series:
    logged = collars.merge(reg.dropna(subset=["regolito"]), on="furo")
    dist, idx = cKDTree(logged[["x", "y"]].to_numpy()).query(soil[["x", "y"]].to_numpy())
    code = logged["regolito"].to_numpy()[idx]
    return pd.Series(np.where(dist <= LINK_M, code, "sem_log"), index=soil.index)


def thresholds(values: pd.Series, groups: pd.Series) -> tuple[pd.DataFrame, pd.Series]:
    rows = [{"grupo": "todas", **robust_threshold(values), "usado": True}]
    for g, v in values.groupby(groups):
        if g == "todas":
            continue
        own = len(v) >= MIN_GROUP and g != "sem_log"
        rows.append({"grupo": g, **robust_threshold(v), "usado": own})
    table = pd.DataFrame(rows)
    used = table[table["usado"]].set_index("grupo")["limiar_robusto"]
    limit = groups.map(used).fillna(used["todas"])
    return table, limit


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    soil, cens = load_soil()
    collars = load_collars()

    # E1
    var, censored = e1(soil, cens)
    au_pairs = var["Au"].drop("Au").sort_values()
    print("E1 — censura (campanha A):", censored.round(2).to_dict())
    print("E1 — var(log(Au/x)), menor = mais proporcional ao Au:", au_pairs.round(3).to_dict())
    a = soil[(soil["campanha"] == "A") & soil[PARTS].notna().all(axis=1)].reset_index(drop=True)
    print(f"E1 — amostras da campanha A com as 19 partes: {len(a)}")
    logs = np.log(a[PARTS])
    raw_corr = logs.corr()["Au"].drop("Au")
    clr_corr = clr(a[PARTS]).corr()["Au"].drop("Au")
    print("E1 — correlação com Au, log bruto:", raw_corr.round(2).to_dict())
    print("E1 — correlação com Au, CLR:", clr_corr.round(2).to_dict())
    var.to_csv(OUTPUT / "variacao.csv")

    # E2
    pathfinder = au_pairs.index[0]
    a["regolito"] = assign_regolith(a, collars, load_surface_regolith())
    a["balanco_pf"] = ilr_balance(a[[p for p in PARTS if p != "Au"]], [pathfinder])
    print(f"E2 — pathfinder: {pathfinder}; regolito:", a["regolito"].value_counts().to_dict())
    print(
        "E2 — Au mediano por código de regolito (ppb):",
        (a.groupby("regolito")["Au"].median() * 1e3).round(2).to_dict(),
    )
    single = pd.Series("todas", index=a.index)
    tab_au, a["limiar_Au"] = thresholds(a["Au"], single)
    a["anomalo_Au"] = a["Au"] > a["limiar_Au"]
    pf = np.exp(a["balanco_pf"])
    tab_pf, limit_pf = thresholds(pf, single)
    a["anomalo_pf"] = pf > limit_pf
    classic = np.exp(np.log(a["Au"]).mean() + 2 * np.log(a["Au"]).std())
    print(tab_au.round(5).to_string(index=False))
    print(
        f"E2 — Au anômalo: {a['anomalo_Au'].sum()} de {len(a)}; com o limiar clássico global: "
        f"{(a['Au'] > classic).sum()}; pathfinder anômalo: {a['anomalo_pf'].sum()}; os dois: "
        f"{(a['anomalo_Au'] & a['anomalo_pf']).sum()}"
    )
    pd.concat([tab_au.assign(variavel="Au"), tab_pf.assign(variavel=pathfinder)]).to_csv(
        OUTPUT / "limiares.csv", index=False
    )

    # E3
    intervals = drop_overlaps(load_assays())
    main_lab = label_holes(intervals, CUTOFF_MAIN, MIN_LENGTH, MAX_DEPTH)
    high = label_holes(intervals, CUTOFF_HIGH, MIN_LENGTH, MAX_DEPTH)[["furo", "positivo"]]
    holes = (
        collars.merge(main_lab, on="furo")
        .merge(high.rename(columns={"positivo": "positivo_05"}), on="furo")
        .join(top_grade(intervals).rename("au_topo_4m"), on="furo")
    )
    dist, idx = cKDTree(a[["x", "y"]].to_numpy()).query(holes[["x", "y"]].to_numpy())
    holes["dist_solo_m"] = dist
    for column in ["amostra", "Au", "balanco_pf", "regolito", "anomalo_Au", "anomalo_pf", "data"]:
        holes[f"solo_{column}"] = a[column].to_numpy()[idx]
    shallow = intervals[intervals["de"] < MAX_DEPTH]
    family = shallow.groupby("furo")["metodo"].agg(lambda m: m.value_counts().index[0])
    holes["metodo"] = holes["furo"].map(family)
    near = holes[holes["dist_solo_m"] <= LINK_M].copy()
    near["solo_antes"] = near["solo_data"] < near["inicio"]
    print(
        f"E3 — furos com análise: {len(holes)}; positivos: {holes['positivo'].sum()}"
    )
    print(f"E3 — a até {LINK_M:.0f} m do solo A: {len(near)}")
    print(near.groupby(["tipo", "prospecto"])[["positivo", "positivo_05"]].agg(["size", "sum"]))
    print("E3 — método de Au por tipo:", near.groupby("tipo")["metodo"].value_counts().to_dict())
    print(
        "E3 — solo coletado antes do furo:",
        near.groupby("tipo")["solo_antes"].mean().round(2).to_dict(),
    )
    print(
        "E3 — Au do solo (ppb): mediana perto de furo",
        round(near["solo_Au"].median() * 1e3, 2),
        "| malha toda",
        round(a["Au"].median() * 1e3, 2),
    )
    print(pd.crosstab(near["solo_anomalo_Au"], near["positivo"], margins=True))
    rho = near[["solo_Au", "au_topo_4m"]].dropna().corr("spearman").iloc[0, 1]
    print(f"E3 — Spearman solo × topo do furo (0-4 m): {rho:.2f}")
    a.to_csv(OUTPUT / "solo_a.csv", index=False)
    holes.to_csv(OUTPUT / "furos.csv", index=False)
    near.to_csv(OUTPUT / "furos_solo.csv", index=False)


def figure() -> None:
    """Mapa de Lukin: Au do solo, anomalias e furos de AC pelo rótulo."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    a = pd.read_csv(OUTPUT / "solo_a.csv")
    near = pd.read_csv(OUTPUT / "furos_solo.csv")
    ac = near[(near["tipo"] == "AC") & (near["prospecto"] == "LUKIN")]
    pad = 400
    box = a["x"].between(ac["x"].min() - pad, ac["x"].max() + pad) & a["y"].between(
        ac["y"].min() - pad, ac["y"].max() + pad
    )
    s = a[box]
    fig, ax = plt.subplots(figsize=(8, 8))
    sc = ax.scatter(s["x"], s["y"], c=np.log10(s["Au"] * 1e3), s=14, cmap="viridis")
    anom = s[s["anomalo_Au"]]
    ax.scatter(
        anom["x"],
        anom["y"],
        s=60,
        facecolors="none",
        edgecolors="red",
        lw=1.2,
        label=f"solo com Au anômalo ({len(anom)})",
    )
    for positive, marker, color, name in [
        (False, "x", "black", "AC negativo"),
        (True, "*", "orange", "AC positivo (4 m a 0,1 g/t)"),
    ]:
        h = ac[ac["positivo"] == positive]
        ax.scatter(
            h["x"],
            h["y"],
            marker=marker,
            c=color,
            s=90 if positive else 30,
            edgecolors="black" if positive else None,
            label=f"{name} ({len(h)})",
        )
    fig.colorbar(sc, ax=ax, shrink=0.7, label="log10 Au no solo (ppb, lixiviação iônica)")
    ax.set_aspect("equal")
    ax.set_title("Lukin, Katanning South: solo de 2011-12 e AC de 2011-12")
    ax.set_xlabel("E (m, MGA zona 50)")
    ax.set_ylabel("N (m)")
    ax.legend(loc="lower left", fontsize=8)
    out = Path("docs/figuras/katanning_lukin.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=130, bbox_inches="tight")


if __name__ == "__main__":
    main()
    figure()
