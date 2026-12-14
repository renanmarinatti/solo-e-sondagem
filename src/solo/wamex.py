"""Leitura dos arquivos digitais do WAMEX (Austrália Ocidental).

Os arquivos são texto separado por tabulação. As linhas H trazem metadados: H1000 é o nome
das colunas, H1001 a unidade, H1002 o método analítico, H1003 o limite de detecção e H1007 o
laboratório. As linhas D trazem os dados. O mesmo elemento pode aparecer em mais de uma coluna
(métodos ou repetições diferentes), por isso os nomes saem com o método quando há repetição.
"""

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

META_ROWS = {"H1001": "unidade", "H1002": "metodo", "H1003": "limite", "H1007": "laboratorio"}


@dataclass
class WamexFile:
    path: Path
    header: dict[str, str]
    columns: pd.DataFrame  # uma linha por coluna: nome, unidade, método, limite, laboratório
    data: pd.DataFrame = field(repr=False)  # tudo como texto, colunas com nome único


def _unique(names: list[str], methods: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    for name in names:
        seen[name] = seen.get(name, 0) + 1
    out, used = [], set()
    for name, method in zip(names, methods, strict=True):
        new = f"{name}_{method}" if seen[name] > 1 and method else name
        while new in used:
            new += "_"
        used.add(new)
        out.append(new)
    return out


def read(path: Path) -> WamexFile:
    header: dict[str, str] = {}
    meta: dict[str, list[str]] = {}
    names: list[str] | None = None
    rows: list[list[str]] = []
    with path.open(encoding="latin-1") as f:
        for line in f:
            parts = line.rstrip("\r\n").split("\t")
            tag = parts[0].strip()
            if tag == "H1000":
                names = [c.strip() for c in parts[1:]]
            elif tag in META_ROWS:
                meta[tag] = [c.strip() for c in parts[1:]]
            elif tag == "D":
                rows.append(parts[1:])
            elif tag.startswith("H") and len(parts) > 2:
                header[parts[1].strip()] = "\t".join(p.strip() for p in parts[2:] if p.strip())
    if names is None:
        raise ValueError(f"{path.name}: sem linha H1000")
    while names and not names[-1]:
        names.pop()
    width = len(names)
    cols = pd.DataFrame({"nome": names})
    for tag, label in META_ROWS.items():
        values = (meta.get(tag, []) + [""] * width)[:width]
        cols[label] = values
    cols["coluna"] = _unique(names, list(cols["metodo"]))
    rows = [(r + [""] * width)[:width] for r in rows]
    data = pd.DataFrame(rows, columns=list(cols["coluna"]))
    return WamexFile(path=path, header=header, columns=cols, data=data)
