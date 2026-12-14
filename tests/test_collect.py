import zipfile

import pytest

from solo.collect import file_hash, read_manifest, safe_extract, write_manifest


def make_zip(path, names):
    with zipfile.ZipFile(path, "w") as z:
        for name in names:
            z.writestr(name, "x")


def test_safe_extract_returns_files(tmp_path):
    archive = tmp_path / "a.zip"
    make_zip(archive, ["pasta/furos.txt"])
    extracted = safe_extract(archive, tmp_path / "saida")
    assert [p.name for p in extracted] == ["furos.txt"]
    assert extracted[0].read_text() == "x"


def test_safe_extract_rejects_path_outside_target(tmp_path):
    archive = tmp_path / "a.zip"
    make_zip(archive, ["../fora.txt"])
    with pytest.raises(RuntimeError, match="fora do destino"):
        safe_extract(archive, tmp_path / "saida")
    assert not (tmp_path / "fora.txt").exists()


def test_manifest_round_trip(tmp_path):
    path = tmp_path / "manifesto.csv"
    row = {
        "relatorio": "A1",
        "arquivo": "a.zip",
        "url": "u",
        "coletado_em": "2026-11-04",
        "bytes": "1",
        "sha256": "abc",
    }
    write_manifest({"a.zip": row}, path)
    assert read_manifest(path) == {"a.zip": row}


def test_file_hash_is_stable(tmp_path):
    path = tmp_path / "a.txt"
    path.write_bytes(b"abc")
    assert file_hash(path).startswith("ba7816bf")
