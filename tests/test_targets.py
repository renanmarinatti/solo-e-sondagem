import numpy as np

from solo.targets import clusters


def test_clusters_link_chains_and_split_far_points():
    xy = np.array([[0, 0], [200, 0], [400, 0], [2000, 0]], dtype=float)
    g = clusters(xy, link=250)
    assert g[0] == g[1] == g[2] != g[3]
