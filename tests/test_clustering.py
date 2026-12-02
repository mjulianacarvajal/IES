import numpy as np
import pandas as pd

from src.clustering import FEATURES, cluster_profile, compute_clusters


def make_df(n=120):
    rng = np.random.default_rng(1)
    base = np.repeat([[5, 500, 1, 20], [30, 1500, 3, 150], [50, 2200, 4, 400]], n // 3, axis=0)
    data = base * rng.uniform(0.9, 1.1, base.shape)
    data[:, 0] *= 1000
    return pd.DataFrame(data, columns=FEATURES)


def test_metrics_cover_every_k_and_are_valid():
    metrics, labels, best_k = compute_clusters(make_df())
    assert metrics["Clusters"].tolist() == list(range(2, 9))
    assert metrics["Inertia"].is_monotonic_decreasing
    assert metrics["Silhouette"].between(-1, 1).all()
    assert best_k in (3, 5, 7)


def test_labels_match_requested_segmentations():
    df = make_df()
    _, labels, _ = compute_clusters(df)
    assert list(labels.columns) == ["Cluster_k3", "Cluster_k5", "Cluster_k7"]
    assert labels.index.equals(df.index)
    assert labels["Cluster_k5"].nunique() == 5


def test_well_separated_groups_are_recovered_with_k3():
    df = make_df()
    metrics, labels, _ = compute_clusters(df)
    assert labels["Cluster_k3"].nunique() == 3
    assert metrics.set_index("Clusters").loc[3, "Silhouette"] > 0.5


def test_profile_sizes_add_up():
    df = make_df()
    _, labels, _ = compute_clusters(df)
    prof = cluster_profile(df, labels, 3)
    assert prof["Programas"].sum() == len(df)
