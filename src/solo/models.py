"""E4: o solo prevê o furo? Modelos simples e três jeitos de validar, em Katanning South.

Unidade: o furo a até 50 m de uma amostra de solo da campanha A (250 furos, 55 positivos a 4 m
e 0,1 g/t nos primeiros 60 m; ver E3). Atributos só do solo, para a pergunta ser "o solo sozinho
diz onde o furo acerta":

- **Au:** log do Au da amostra mais próxima e o maior log do Au a até 100 m da boca (uma amostra
  isolada é ruidosa; o máximo da vizinhança lê a anomalia, não o ponto).
- **Multielementar:** o mesmo, mais o balanço ILR da Ag (pathfinder da E1) e as 19 coordenadas CLR
  da amostra mais próxima.

Modelos: limiar da E2 (solo anômalo ou não) como base; regressão logística com o Au; regressão
logística e Random Forest com o multielementar.

Validação, sempre com previsão fora da amostra (out-of-fold) e AUC e precisão média sobre ela:
- **aleatória:** 5 partes estratificadas, repetida 20 vezes;
- **por prospecto:** cada prospecto sai inteiro uma vez (leave-one-group-out);
- **por blocos de 500 m:** quadrados de 500 × 500 m saem inteiros (5 partes, agrupadas).
A incerteza da AUC vem de 1.000 reamostragens dos furos (bootstrap) sobre a previsão fora da
amostra.

Uso: uv run python -m solo.models (depois de solo.katanning_etapas)
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from solo.katanning import OUTPUT
from solo.katanning_etapas import PARTS
from solo.soil import clr

NEIGHBOURHOOD_M = 100.0
BLOCK_M = 500.0
SEED = 20261214
REPEATS = 20
BOOTSTRAP = 1000


def features(holes: pd.DataFrame, soil: pd.DataFrame) -> pd.DataFrame:
    """Atributos de solo por furo: amostra mais próxima e vizinhança de 100 m."""
    tree = cKDTree(soil[["x", "y"]].to_numpy())
    xy = holes[["x", "y"]].to_numpy()
    _, nearest = tree.query(xy)
    around = tree.query_ball_point(xy, NEIGHBOURHOOD_M)
    log_au = np.log(soil["Au"].to_numpy())
    ag = soil["balanco_pf"].to_numpy()
    out = pd.DataFrame(index=holes.index)
    out["log_au"] = log_au[nearest]
    out["log_au_max100"] = [
        log_au[i].max() if i else log_au[n] for i, n in zip(around, nearest, strict=True)
    ]
    out["ag_ilr"] = ag[nearest]
    out["ag_ilr_max100"] = [
        ag[i].max() if i else ag[n] for i, n in zip(around, nearest, strict=True)
    ]
    coords = clr(soil[PARTS]).to_numpy()[nearest]
    for j, part in enumerate(PARTS):
        out[f"clr_{part}"] = coords[:, j]
    return out


AU_ONLY = ["log_au", "log_au_max100"]


def model_set() -> dict:
    multi = None  # todas as colunas
    return {
        "logistica_Au": (AU_ONLY, lambda: make_pipeline(StandardScaler(), LogisticRegression())),
        "logistica_multi": (
            multi,
            lambda: make_pipeline(StandardScaler(), LogisticRegression(alpha=10.0, max_iter=2000)),
        ),
        "random_forest_multi": (
            multi,
            lambda: RandomForestClassifier(
                n_estimators=300, min_samples_leaf=5, class_weight="balanced", random_state=SEED
            ),
        ),
    }


def out_of_fold(make, x: pd.DataFrame, y: np.ndarray, splits) -> np.ndarray:
    pred = np.full(len(y), np.nan)
    for train, test in splits:
        if len(np.unique(y[train])) < 2:
            continue
        model = make()
        model.fit(x.iloc[train], y[train])
        pred[test] = model.predict_proba(x.iloc[test])[:, 1]
    return pred


def bootstrap_auc(y: np.ndarray, score: np.ndarray, rng: np.random.Generator) -> tuple:
    ok = ~np.isnan(score)
    y, score = y[ok], score[ok]
    values = []
    for _ in range(BOOTSTRAP):
        i = rng.integers(0, len(y), len(y))
        if y[i].min() != y[i].max():
            values.append(roc_auc_score(y[i], score[i]))
    return tuple(np.percentile(values, [2.5, 97.5]))


def blocks(holes: pd.DataFrame) -> np.ndarray:
    bx = np.floor(holes["x"] / BLOCK_M).astype(int)
    by = np.floor(holes["y"] / BLOCK_M).astype(int)
    return (bx.astype(str) + "_" + by.astype(str)).to_numpy()


def evaluate(holes: pd.DataFrame, x: pd.DataFrame, label: str) -> pd.DataFrame:
    y = holes["positivo"].to_numpy().astype(int)
    rng = np.random.default_rng(SEED)
    schemes = {
        "aleatoria": None,
        "por_prospecto": list(LeaveOneGroupOut().split(x, y, holes["prospecto"])),
        "blocos_500m": list(GroupKFold(n_splits=5).split(x, y, blocks(holes))),
    }
    rows = []
    base = holes["solo_anomalo_Au"].to_numpy().astype(float)
    rows.append(
        {
            "conjunto": label,
            "modelo": "limiar_E2",
            "validacao": "nenhuma (regra fixa)",
            "auc": roc_auc_score(y, base),
            "auc_ic95": bootstrap_auc(y, base, rng),
            "precisao_media": average_precision_score(y, base),
        }
    )
    for name, (cols, make) in model_set().items():
        xs = x if cols is None else x[cols]
        for scheme, splits in schemes.items():
            if splits is None:
                preds = []
                for r in range(REPEATS):
                    cv = StratifiedKFold(5, shuffle=True, random_state=SEED + r)
                    preds.append(out_of_fold(make, xs, y, cv.split(xs, y)))
                aucs = [roc_auc_score(y, p) for p in preds]
                pred = np.mean(preds, axis=0)
                extra = f"média de {REPEATS} repetições; desvio entre elas {np.std(aucs):.3f}"
            else:
                pred = out_of_fold(make, xs, y, splits)
                extra = ""
            ok = ~np.isnan(pred)
            rows.append(
                {
                    "conjunto": label,
                    "modelo": name,
                    "validacao": scheme,
                    "auc": roc_auc_score(y[ok], pred[ok]),
                    "auc_ic95": bootstrap_auc(y, pred, rng),
                    "precisao_media": average_precision_score(y[ok], pred[ok]),
                    "furos_previstos": int(ok.sum()),
                    "nota": extra,
                }
            )
    # Diagnóstico: só o nome do prospecto, sem nada de solo, na validação aleatória.
    if label == "todos":
        dummies = pd.get_dummies(holes["prospecto"]).astype(float)
        preds = []
        for r in range(REPEATS):
            cv = StratifiedKFold(5, shuffle=True, random_state=SEED + r)
            preds.append(
                out_of_fold(lambda: LogisticRegression(), dummies, y, cv.split(dummies, y))
            )
        pred = np.mean(preds, axis=0)
        rows.append(
            {
                "conjunto": label,
                "modelo": "so_prospecto (diagnóstico)",
                "validacao": "aleatoria",
                "auc": roc_auc_score(y, pred),
                "auc_ic95": bootstrap_auc(y, pred, rng),
                "precisao_media": average_precision_score(y, pred),
                "furos_previstos": len(y),
                "nota": "sem atributo de solo",
            }
        )
    out = pd.DataFrame(rows)
    out["positivos"] = int(y.sum())
    out["furos"] = len(y)
    return out


def main() -> None:
    soil = pd.read_csv(OUTPUT / "solo_a.csv")
    near = pd.read_csv(OUTPUT / "furos_solo.csv").reset_index(drop=True)
    x = features(near, soil)
    results = [evaluate(near, x, "todos")]
    ac = near["tipo"] == "AC"
    sub = near[ac].reset_index(drop=True)
    results.append(evaluate(sub, x[ac.to_numpy()].reset_index(drop=True), "so_AC"))
    table = pd.concat(results, ignore_index=True)
    table["auc_ic95"] = table["auc_ic95"].map(lambda t: f"{t[0]:.2f}–{t[1]:.2f}")
    table.to_csv(OUTPUT / "e4_resultados.csv", index=False)
    pd.set_option("display.width", 200)
    print(table.drop(columns=["nota"]).round(3).to_string(index=False))
    print(near.groupby("prospecto")["positivo"].agg(["size", "sum"]).to_dict("index"))
    print("blocos de 500 m:", len(set(blocks(near))), "| só AC:", len(set(blocks(sub))))


SCHEMES = {  # validação: (rótulo, cor, marcador) — paleta validada (CVD e visão normal)
    "aleatoria": ("aleatória (5 partes × 20)", "#257de0", "o"),
    "blocos_500m": ("blocos de 500 m", "#f47230", "s"),
    "por_prospecto": ("um prospecto de fora", "#00b894", "D"),
}
MODELS = {
    "logistica_Au": "Logística, só Au",
    "logistica_multi": "Logística, multielementar",
    "random_forest_multi": "Random Forest, multielementar",
}


def figure() -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    table = pd.read_csv(OUTPUT / "e4_resultados.csv")
    ci = table["auc_ic95"].str.split("–", expand=True).astype(float)
    table["lo"], table["hi"] = ci[0], ci[1]
    sets = [("todos", "Todos os furos (250; 55 positivos)"), ("so_AC", "Só AC (134; 17 positivos)")]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for ax, (key, title) in zip(axes, sets, strict=True):
        sub = table[table["conjunto"] == key]
        for i, model in enumerate(MODELS):
            for j, (scheme, (label, color, marker)) in enumerate(SCHEMES.items()):
                row = sub[(sub["modelo"] == model) & (sub["validacao"] == scheme)].iloc[0]
                yv = i + (j - 1) * 0.22
                ax.plot([row["lo"], row["hi"]], [yv, yv], color=color, lw=2, solid_capstyle="round")
                ax.scatter(
                    row["auc"],
                    yv,
                    color=color,
                    marker=marker,
                    s=60,
                    zorder=3,
                    edgecolors="white",
                    linewidths=2,
                    label=label if i == 0 and key == "todos" else None,
                )
        base = sub[sub["modelo"] == "limiar_E2"].iloc[0]
        ax.axvline(base["auc"], color="#6b6b6b", lw=1, ls="--")
        ax.text(base["auc"], 2.55, f" limiar da E2: {base['auc']:.2f}", color="#3d3d3d", fontsize=8)
        ax.axvline(0.5, color="#bdbdbd", lw=1)
        ax.text(0.5, -0.55, " acaso", color="#6b6b6b", fontsize=8)
        ax.set_title(title, fontsize=10, loc="left", color="#1f1f1f")
        ax.set_xlim(0.1, 0.95)
        ax.set_xlabel("AUC fora da amostra (barra: IC de 95% por bootstrap)", color="#3d3d3d")
        ax.grid(axis="x", color="#ececec", lw=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(colors="#3d3d3d", length=0)
    axes[0].set_yticks(range(len(MODELS)), list(MODELS.values()))
    axes[0].set_ylim(-0.7, 2.8)
    fig.legend(loc="upper center", ncol=3, frameon=False, fontsize=9, bbox_to_anchor=(0.5, 1.04))
    fig.suptitle(
        "Katanning South: a validação aleatória promete o que a espacial não entrega",
        y=1.1,
        fontsize=11,
        color="#1f1f1f",
    )
    out = Path("docs/figuras/e4_auc_por_validacao.png")
    fig.savefig(out, dpi=130, bbox_inches="tight", facecolor="white")


if __name__ == "__main__":
    main()
    figure()
