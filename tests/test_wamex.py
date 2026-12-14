from solo.wamex import read

SAMPLE = "\n".join(
    [
        "H0002\tVersion\t3",
        "H0503\tProjection\tUTM",
        "H1000\tSample_ID\tAu\tAu\tAs\t",
        "H1001\t\tppb\tppb\tppm\t",
        "H1002\t\tAR25\tWAR25\tMS\t",
        "H1003\t\t1\t0.5\t5\t",
        "D\tS1\t3\t2.5\t7",
        "D\tS2\t4\t",
    ]
)


def test_read_names_repeated_columns_by_method(tmp_path):
    path = tmp_path / "x.txt"
    path.write_text(SAMPLE, encoding="latin-1")
    w = read(path)
    assert list(w.data.columns) == ["Sample_ID", "Au_AR25", "Au_WAR25", "As"]
    assert w.header["Projection"] == "UTM"
    assert w.columns.set_index("coluna").loc["Au_WAR25", "limite"] == "0.5"


def test_read_pads_short_rows(tmp_path):
    path = tmp_path / "x.txt"
    path.write_text(SAMPLE, encoding="latin-1")
    d = read(path).data
    assert d.loc[1, "Au_WAR25"] == "" and d.loc[1, "As"] == ""
