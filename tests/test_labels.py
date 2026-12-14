import pandas as pd

from solo.labels import best_intercept, drop_overlaps, label_holes, top_grade


def _hole(rows, hole="H1"):
    return pd.DataFrame(
        [{"furo": hole, "de": a, "ate": b, "au": g, "metodo": "FA"} for a, b, g in rows]
    )


def test_drop_overlaps_keeps_finer_intervals():
    h = _hole([(0, 4, 0.2), (4, 8, 1.0), (4, 5, 2.0), (5, 6, 0.1), (6, 7, 0.1), (7, 8, 1.5)])
    kept = drop_overlaps(h)
    assert list(zip(kept["de"], kept["ate"], strict=True)) == [
        (0, 4),
        (4, 5),
        (5, 6),
        (6, 7),
        (7, 8),
    ]


def test_best_intercept_picks_largest_gram_metre_and_breaks_on_gaps():
    h = _hole([(0, 1, 0.6), (1, 2, 0.6), (2, 3, 0.1), (3, 4, 5.0), (5, 6, 5.0)])
    best = best_intercept(h, cutoff=0.5, max_depth=100)
    assert (best.de, best.ate, best.teor) == (3, 4, 5.0)  # o buraco de 4 a 5 m quebra a corrida


def test_depth_cap_and_label():
    h = _hole([(0, 4, 0.1), (60, 64, 3.0), (64, 68, 3.0)])
    assert not label_holes(h)["positivo"].item()
    assert label_holes(h, max_depth=float("inf"))["positivo"].item()


def test_top_grade_weights_by_width():
    h = _hole([(0, 1, 1.0), (1, 4, 0.0), (4, 8, 9.0)])
    assert top_grade(h).item() == 0.25
