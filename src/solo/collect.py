"""Baixa os arquivos do relatório WAMEX para data/raw/ e registra cada um no manifesto.

A lista de arquivos vem da API do GeoDocs, que também informa o tamanho em bytes. A coleta
confere esse tamanho e grava o hash no manifesto, a rastreabilidade do case: de onde veio cada
arquivo, quando, com que tamanho e com que hash.

Coleta idempotente: arquivo em disco com o mesmo hash do manifesto não é baixado de novo.
Os ZIPs são descompactados em data/interim/, recusando caminho que saia da pasta de destino.

Uso: uv run python -m solo.collect
"""

import csv
import hashlib
import zipfile
from datetime import date
from pathlib import Path

import requests
import yaml

SOURCES = Path("config/fontes.yaml")
RAW = Path("data/raw")
INTERIM = Path("data/interim")
MANIFEST = RAW / "manifesto.csv"
FIELDS = ["relatorio", "arquivo", "url", "coletado_em", "bytes", "sha256"]
HEADERS = {"User-Agent": "solo-e-sondagem (projeto de portfolio)"}


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_manifest(path: Path = MANIFEST) -> dict[str, dict]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {row["arquivo"]: row for row in csv.DictReader(f)}


def write_manifest(rows: dict[str, dict], path: Path = MANIFEST) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(sorted(rows.values(), key=lambda r: r["arquivo"]))


def list_files(source: dict) -> list[dict]:
    url = source["lista"].format(categoria=source["categoria"], relatorio=source["relatorio"])
    response = requests.get(url, headers=HEADERS, timeout=60)
    response.raise_for_status()
    return [
        item
        for item in response.json()["data"]
        if any(part in item["fileName"] for part in source["incluir"])
    ]


def download(url: str, path: Path, expected_bytes: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".part")
    with requests.get(url, headers=HEADERS, stream=True, timeout=300) as r:
        r.raise_for_status()
        with partial.open("wb") as f:
            for block in r.iter_content(1 << 20):
                f.write(block)
    got = partial.stat().st_size
    if got != expected_bytes:
        partial.unlink()
        raise RuntimeError(f"{path.name}: {got} bytes, a fonte informa {expected_bytes}")
    partial.replace(path)


def safe_extract(archive: Path, target: Path) -> list[Path]:
    """Descompacta o ZIP e falha se algum caminho interno sair de target."""
    root = target.resolve()
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if not (root / name).resolve().is_relative_to(root):
                raise RuntimeError(f"{archive.name}: caminho fora do destino: {name}")
        z.extractall(root)
        return [root / name for name in z.namelist() if not name.endswith("/")]


def collect(sources: list[dict]) -> dict[str, dict]:
    manifest = read_manifest()
    for source in sources:
        for item in list_files(source):
            name, url = item["fileName"], item["fileLocation"]
            path = RAW / name
            known = manifest.get(name)
            if not (path.exists() and known and file_hash(path) == known["sha256"]):
                print(f"baixando {name}")
                download(url, path, int(item["fileSizeBytes"]))
                manifest[name] = {
                    "relatorio": source["relatorio"],
                    "arquivo": name,
                    "url": url,
                    "coletado_em": date.today().isoformat(),
                    "bytes": path.stat().st_size,
                    "sha256": file_hash(path),
                }
                write_manifest(manifest)
            extracted = safe_extract(path, INTERIM / source["relatorio"] / path.stem)
            print(f"{name}: {len(extracted)} arquivos")
    return manifest


if __name__ == "__main__":
    collect(yaml.safe_load(SOURCES.read_text(encoding="utf-8"))["fontes"])
