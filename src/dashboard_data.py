"""Carga y agregaciones para el dashboard (reutiliza el pipeline existente)."""
from functools import lru_cache

import joblib
import pandas as pd

from src.config import BASE_DIR, MODELS_DIR, TABLES_DIR
from sklearn.decomposition import PCA

from src.clustering import cluster_profile, compute_clusters, scale_features
from src.data_loader import load_data
from src.data_quality import flag_outliers, run_quality_checks
from src.preprocessing import clean_data, create_total_cost

COORDS_FILE = BASE_DIR / "data" / "city_coordinates.csv"

NUM_COLS = [
    "Duration_Years", "Tuition_USD", "Living_Cost_Index",
    "Rent_USD", "Visa_Fee_USD", "Insurance_USD", "Exchange_Rate",
]
CAT_COLS = ["Country", "City", "University", "Program", "Level"]


@lru_cache(maxsize=1)
def get_dataset() -> pd.DataFrame:
    """Dataset limpio, con Costo_Total y coordenadas por ciudad."""
    df = create_total_cost(clean_data(load_data()))
    coords = pd.read_csv(COORDS_FILE)
    df = df.merge(coords, on=["Country", "City"], how="left")
    df["Costo_Anual"] = df["Costo_Total"] / df["Duration_Years"]
    df["Atipico"] = flag_outliers(df)
    df = df.join(get_clusters()[1])
    pca = PCA(n_components=2, random_state=42).fit(scale_features(df))
    df[["PC1", "PC2"]] = pca.transform(scale_features(df))
    df.attrs["pca_variance"] = pca.explained_variance_ratio_.tolist()
    return df


@lru_cache(maxsize=1)
def get_clusters():
    """(métricas por k, etiquetas, mejor k). Se calcula sobre el dataset completo."""
    base = create_total_cost(clean_data(load_data()))
    return compute_clusters(base)


def get_cluster_profile(df, k):
    return cluster_profile(df, df, k)


@lru_cache(maxsize=1)
def get_quality():
    """Revisiones de calidad sobre el CSV crudo: (tabla, detalles)."""
    return run_quality_checks(load_data())


def read_table(name: str) -> pd.DataFrame:
    path = TABLES_DIR / name
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


def aggregate_map(df: pd.DataFrame, level: str) -> pd.DataFrame:
    """Agrega por ciudad o por país para pintar el mapa."""
    keys = ["Country", "City"] if level == "city" else ["Country"]
    out = (
        df.dropna(subset=["lat", "lon"])
        .groupby(keys)
        .agg(
            Costo_Medio=("Costo_Total", "mean"),
            Matricula_Media=("Tuition_USD", "mean"),
            Arriendo_Medio=("Rent_USD", "mean"),
            Programas=("Program", "size"),
            Universidades=("University", "nunique"),
            lat=("lat", "mean"),
            lon=("lon", "mean"),
        )
        .reset_index()
    )
    if level == "country":
        out["City"] = "Todo el país"
    return out


@lru_cache(maxsize=1)
def get_model():
    """Mejor modelo guardado; si no carga (versión de sklearn distinta) se reentrena."""
    path = MODELS_DIR / "best_model.pkl"
    try:
        return joblib.load(path)
    except Exception:
        from sklearn.compose import ColumnTransformer
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import OneHotEncoder, StandardScaler

        df = get_dataset()
        pipe = Pipeline([
            ("preprocessor", ColumnTransformer([
                ("num", StandardScaler(), NUM_COLS),
                ("cat", OneHotEncoder(handle_unknown="ignore"), CAT_COLS),
            ])),
            ("model", RandomForestRegressor(n_estimators=300, random_state=42)),
        ])
        pipe.fit(df[NUM_COLS + CAT_COLS], df["Costo_Total"])
        return pipe
