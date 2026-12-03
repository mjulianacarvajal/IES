"""Segmentación K-Means con variables estandarizadas.

Una sola función (`compute_clusters`) alimenta el pipeline y el dashboard, de modo
que las métricas publicadas y las mostradas siempre coinciden.

Nota metodológica: la silueta de la presentación original (k=3, 0,69) se calculó en un
notebook con variables SIN estandarizar y con Total_Cost = matrícula + arriendo, donde el
costo dominaba la distancia. Aquí las 4 variables se estandarizan (como en los notebooks de
modelos) y las métricas salen de una sola función, por lo que pipeline y dashboard coinciden.
"""
import pandas as pd

from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.config import TABLES_DIR

FEATURES = ["Tuition_USD", "Rent_USD", "Duration_Years", "Costo_Total"]
K_EVALUATION = tuple(range(2, 9))   # curva completa de inercia y silhouette
K_SEGMENTS = (3, 5, 7)              # segmentaciones que se guardan y se comparan


def scale_features(df):
    return StandardScaler().fit_transform(df[FEATURES])


def compute_clusters(df, k_values=K_EVALUATION, segment_ks=K_SEGMENTS):
    """Devuelve (métricas por k, etiquetas por segmentación, mejor k entre segment_ks).

    - métricas: Clusters, Inertia, Silhouette para cada k en k_values.
    - etiquetas: columnas Cluster_k3, Cluster_k5, ... con el índice de df.
    - mejor k: el de mayor silhouette entre segment_ks.
    """
    X = scale_features(df)

    metrics, labels = [], {}

    for k in sorted(set(k_values) | set(segment_ks)):

        model = KMeans(n_clusters=k, random_state=42, n_init=10)

        assigned = model.fit_predict(X)

        metrics.append({
            "Clusters": k,
            "Inertia": model.inertia_,
            "Silhouette": silhouette_score(X, assigned),
        })

        if k in segment_ks:
            labels[f"Cluster_k{k}"] = assigned

    metrics = pd.DataFrame(metrics)

    candidates = metrics[metrics["Clusters"].isin(segment_ks)]

    best_k = int(
        candidates.loc[candidates["Silhouette"].idxmax(), "Clusters"]
    )

    return metrics, pd.DataFrame(labels, index=df.index), best_k


def cluster_profile(df, labels, k):
    """Tamaño y promedios de cada segmento para la segmentación con k grupos."""
    col = f"Cluster_k{k}"

    data = df[FEATURES].assign(Cluster=labels[col].values)

    profile = data.groupby("Cluster").agg(
        Programas=("Costo_Total", "size"),
        Matricula_Media=("Tuition_USD", "mean"),
        Arriendo_Medio=("Rent_USD", "mean"),
        Duracion_Media=("Duration_Years", "mean"),
        Costo_Total_Medio=("Costo_Total", "mean"),
    ).round(1)

    return profile.reset_index()


def clustering_analysis(df):

    metrics, labels, best_k = compute_clusters(df)

    metrics.to_csv(
        TABLES_DIR / "cluster_summary.csv",
        index=False,
    )

    ident = df[["Country", "City", "University", "Program", "Level"]]

    pd.concat([ident, labels], axis=1).to_csv(
        TABLES_DIR / "cluster_assignments.csv",
        index=False,
    )

    pd.concat(
        [cluster_profile(df, labels, k).assign(K=k) for k in K_SEGMENTS],
        ignore_index=True,
    ).to_csv(
        TABLES_DIR / "cluster_profiles.csv",
        index=False,
    )

    return metrics, best_k
