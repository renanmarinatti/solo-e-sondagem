"""Katanning South (Ausgold, relatório WAMEX A94616): leitura do solo, dos furos e das análises.

O arquivo de solo foge do padrão WAMEX: o elemento vem na linha H1001 (que seria a unidade), a
unidade na H1003 (que seria o limite) e o limite de detecção na H1004. Valor negativo é abaixo do
limite (−3 quer dizer < 3). O solo foi analisado por lixiviação iônica (ALS ME-MS23): é a fração
móvel do metal, não o teor total da amostra.

Os furos usam a coordenada `BEST_EAST`/`BEST_NORTH` (MGA94 zona 50); `AMG_E`/`AMG_N` são de uma
grade local.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from solo.wamex import read

INTERIM = Path("data/interim/A94616")
OUTPUT = Path("data/interim/katanning")
SOIL_FILE = "C184_2011_WASG3_2012A.txt"
COLLAR_FILE = "C184_2011_WASL3_COLL_2012A.txt"
ASSAY_FILE = "C184_2011_WADG3_ASS_2012A.txt"
LITH_FILE = "C184_2011_WADL3_LITH_2012A.txt"
CRS = "EPSG:28350"
UNIT_TO_PPM = {"ppb": 1e-3, "ppm": 1.0, "%": 1e4, "pct": 1e4}
CENSOR_FACTOR = 0.65  # valor abaixo do limite vira 0,65 × limite (Martín-Fernández et al. 2003)

# Au por tipo de furo, em ordem de prioridade: (coluna, família do método)
ASSAY_COLUMNS = [
    ("Au_Q-FA2MS_ppb", "FA"),
    ("Au_FA002_ppb", "FA"),
    ("Au_Q-AR2MS_ppb", "AR"),
    ("Au_AUEX_ppb", "AUEX"),
]


def _find(name: str) -> Path:
    return next(INTERIM.rglob(name))


def soil_header(path: Path) -> pd.DataFrame:
    """Elemento, unidade e limite de cada coluna de análise do arquivo de solo."""
    rows = {}
    with path.open(encoding="latin-1") as f:
        for line in f:
            parts = line.rstrip("\r\n").split("\t")
            if parts[0] in ("H1000", "H1001", "H1003", "H1004"):
                rows[parts[0]] = [p.strip() for p in parts[1:]]
            if parts[0] == "D":
                break
    width = len(rows["H1000"])
    pad = {k: (v + [""] * width)[:width] for k, v in rows.items()}
    head = pd.DataFrame(
        {
            "coluna": pad["H1000"],
            "elemento": pad["H1001"],
            "unidade": pad["H1003"],
            "limite": pd.to_numeric(pd.Series(pad["H1004"]), errors="coerce"),
        }
    )
    return head[head["elemento"] != ""].reset_index(drop=True)


def load_soil() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Solo em ppm, com a censura marcada.

    Devolve (amostras, censura): amostras tem amostra, campanha, x, y, data e um elemento por
    coluna (abaixo do limite já substituído por 0,65 × limite); censura tem True onde o valor
    estava abaixo do limite.
    """
    path = _find(SOIL_FILE)
    head = soil_header(path)
    raw = read(path).data
    kind = raw["SAMPLETYPE"].str.strip()
    raw = raw[kind.str.upper() == "SOIL"]
    base = pd.DataFrame(
        {
            "amostra": raw["SampleID"].str.strip(),
            # Duas campanhas no mesmo arquivo, distinguidas só pela grafia do tipo.
            "campanha": np.where(raw["SAMPLETYPE"].str.strip() == "SOIL", "A", "B"),
            "x": pd.to_numeric(raw["PointEast"], errors="coerce"),
            "y": pd.to_numeric(raw["PointNorth"], errors="coerce"),
            "data": pd.to_datetime(
                raw["SAMPLE_DAT"].str.strip().str.split(" ").str[0],
                format="%d/%m/%Y",
                errors="coerce",
            ),
        }
    )
    values, censored = {}, {}
    for row in head.itertuples():
        v = pd.to_numeric(raw[row.coluna].str.strip(), errors="coerce")
        factor = UNIT_TO_PPM[row.unidade]
        below = v <= 0
        limit = v.abs().where(below, np.nan).fillna(row.limite)
        values[row.elemento] = v.where(~below, CENSOR_FACTOR * limit) * factor
        censored[row.elemento] = below
    soil = pd.concat([base, pd.DataFrame(values, index=raw.index)], axis=1)
    cens = pd.DataFrame(censored, index=raw.index)
    keep = soil[["x", "y"]].notna().all(axis=1)
    return soil[keep].reset_index(drop=True), cens[keep].reset_index(drop=True)


def load_collars() -> pd.DataFrame:
    d = read(_find(COLLAR_FILE)).data
    return pd.DataFrame(
        {
            "furo": d["Hole_ID"].str.strip(),
            "tipo": d["DRILLING_TYPE"].str.strip(),
            "prospecto": d["PROSPECT"].str.strip().str.upper().replace({"JINKA": "JINKAS"}),
            "x": pd.to_numeric(d["BEST_EAST"], errors="coerce"),
            "y": pd.to_numeric(d["BEST_NORTH"], errors="coerce"),
            "profundidade": pd.to_numeric(d["TD"], errors="coerce"),
            "inicio": pd.to_datetime(
                d["STARTDATE"].str.strip(), format="%d-%b-%y", errors="coerce"
            ),
        }
    ).dropna(subset=["x", "y"])


def load_assays() -> pd.DataFrame:
    """Um teor de Au (ppm) por intervalo, com a família do método. Negativo é abaixo do limite."""
    d = read(_find(ASSAY_FILE)).data
    au = pd.Series(np.nan, index=d.index)
    method = pd.Series("", index=d.index, dtype=object)
    for column, family in ASSAY_COLUMNS:
        v = pd.to_numeric(d[column].str.strip(), errors="coerce").abs() * 1e-3
        fill = au.isna() & v.notna()
        au[fill] = v[fill]
        method[fill] = family
    out = pd.DataFrame(
        {
            "furo": d["Hole_ID"].str.strip(),
            "de": pd.to_numeric(d["From"], errors="coerce"),
            "ate": pd.to_numeric(d["To"], errors="coerce"),
            "au": au,
            "metodo": method,
        }
    ).dropna(subset=["de", "ate", "au"])
    return out[out["ate"] > out["de"]]


def load_surface_regolith() -> pd.DataFrame:
    """Código de regolito (REG_VARIANT) e intemperismo do intervalo de 0 m de cada furo."""
    d = read(_find(LITH_FILE)).data
    top = d[pd.to_numeric(d["From"], errors="coerce") == 0]
    top = pd.DataFrame(
        {
            "furo": top["Hole ID"].str.strip(),
            "regolito": top["REG_VARIANT"].str.strip().str.lower(),
            "intemperismo": top["D_REGOLITH_WEATHERING"].str.strip(),
        }
    )
    # Há várias linhas por intervalo (veio, alteração, regolito): fica a primeira com código.
    top = top.replace("", np.nan).sort_values(["furo", "regolito"])
    return top.groupby("furo").first().reset_index()
