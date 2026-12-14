from solo.katanning import soil_header


def test_soil_header_reads_shifted_rows(tmp_path):
    lines = [
        "H1000\tSampleID\tPointEast\tME_MS23\tME_MS231",
        "H1001\t\t\tAg\tFe",
        "H1003\t\tm\tppb\tppm",
        "H1004\t\t1\t0.1\t1",
        "D\tS1\t1\t-0.1\t5",
    ]
    path = tmp_path / "solo.txt"
    path.write_text("\n".join(lines), encoding="latin-1")
    head = soil_header(path)
    assert list(head["elemento"]) == ["Ag", "Fe"]
    assert list(head["unidade"]) == ["ppb", "ppm"]
    assert list(head["limite"]) == [0.1, 1.0]
