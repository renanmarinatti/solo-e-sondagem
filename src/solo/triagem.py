"""Triagem de outro prospecto (depois da E3): furos perto do solo e quantos dão positivo.

Katanning South (Ausgold, A94616) e Hawks Nest (Magnetic Resources, A118435). Mesmo rótulo da
E3 (`solo.labels`), com o corte e a espessura variando. Valor negativo nos arquivos é abaixo do
limite e entra pelo módulo. Pinjin North e Tropicana saíram antes (poucas amostras de solo ou
poucos furos perto delas).

Uso: uv run python -m solo.triagem
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from solo.labels import drop_overlaps, label_holes
from solo.wamex import read


def R(pat):
    return read(next(Path("data/interim").rglob(pat + ".txt"))).data


def num(s):
    return pd.to_numeric(s.astype(str).str.strip(), errors="coerce")


def au(d, cols):
    out = pd.Series(np.nan, index=d.index)
    for c, f in cols:
        v = num(d[c]).abs() * f  # negativo = abaixo do limite; o módulo é o limite
        out = out.fillna(v)
    return out


cases = {
    "Katanning": dict(
        a="C184_2011_WADG3_ASS_2012A",
        h="Hole_ID",
        de="From",
        ate="To",
        cols=[
            ("Au_Q-FA2MS_ppb", 1e-3),
            ("Au_FA002_ppb", 1e-3),
            ("Au_Q-AR2MS_ppb", 1e-3),
            ("Au_AUEX_ppb", 1e-3),
        ],
        s="C184_2011_WASG3_2012A",
        st="SAMPLETYPE",
        sv="SOIL",
        sx="PointEast",
        sy="PointNorth",
        c="C184_2011_WASL3_COLL_2012A",
        ch="Hole_ID",
        ct="DRILLING_TYPE",
        cx="BEST_EAST",
        cy="BEST_NORTH",
    ),
    "HawksNest": dict(
        a="C200_2017_HN_WADG4_ASS2018A",
        h="Hole-ID",
        de="From",
        ate="To",
        cols=[("Au_FA50AAS", 1), ("Au_AR10MS", 1e-3), ("Au_AR10MS_", 1e-3)],
        s="C200_2017_HN_WASG4_SURF2018A",
        st="Sample Type",
        sv="S-80",
        sx="Easting_MGA",
        sy="Northing_MGA",
        c="C200_2017_HN_WASL4_COLL2018A",
        ch="Hole_id",
        ct="Drill Code",
        cx="Easting_MGA",
        cy="Northing_MGA",
    ),
}


def main() -> None:
    for k, p in cases.items():
        d = R(p["a"])
        iv = pd.DataFrame(
            {
                "furo": d[p["h"]].str.strip(),
                "de": num(d[p["de"]]),
                "ate": num(d[p["ate"]]),
                "au": au(d, p["cols"]),
                "metodo": "FA",
            }
        ).dropna()
        iv = drop_overlaps(iv[iv.ate > iv.de])
        s = R(p["s"])
        s = s[s[p["st"]].str.strip() == p["sv"]]
        sxy = np.c_[num(s[p["sx"]]), num(s[p["sy"]])]
        sxy = sxy[~np.isnan(sxy).any(1)]
        c = R(p["c"])
        c = pd.DataFrame(
            {
                "furo": c[p["ch"]].str.strip(),
                "tipo": c[p["ct"]].str.strip(),
                "x": num(c[p["cx"]]),
                "y": num(c[p["cy"]]),
            }
        ).dropna()
        c["dist"] = cKDTree(sxy).query(c[["x", "y"]].to_numpy())[0]
        near = c[c.dist <= 50]
        print(
            "=====",
            k,
            "intervalos",
            len(iv),
            "furos com analise",
            iv.furo.nunique(),
            "furos <=50 m",
            len(near),
            "com analise",
            near.furo.isin(iv.furo).sum(),
        )
        sub = iv[iv.furo.isin(near.furo)]
        for cut, ml in [(0.1, 4), (0.1, 1), (0.5, 4), (0.5, 1), (1.0, 4)]:
            lab = label_holes(sub, cut, ml, 60).merge(near, on="furo")
            print(
                f"  {ml} m a {cut} g/t ate 60 m: {int(lab.positivo.sum())}/{len(lab)}",
                lab.groupby("tipo").positivo.agg(["size", "sum"]).to_dict("index"),
            )
        print(
            "  profundidade max mediana por tipo",
            sub.groupby("furo")
            .ate.max()
            .rename("p")
            .to_frame()
            .join(near.set_index("furo").tipo)
            .groupby("tipo")
            .p.median()
            .to_dict(),
        )


if __name__ == "__main__":
    main()
