"""Revisiones de calidad de datos sobre el CSV CRUDO (antes de limpiar o imputar).

Cada revisión devuelve: estado, detalle medible y la decisión tomada. Nada se
elimina en silencio: los valores atípicos se marcan, los ceros válidos se
documentan y la imputación se reporta con cuántos valores afecta.

Estados: OK, INFO (hallazgo sin acción), ATENCIÓN (decisión documentada), ERROR.
"""
import pandas as pd

from src.config import BASE_DIR, REPORTS_DIR, TABLES_DIR
from src.preprocessing import create_total_cost

NUMERIC_COLS = [
    "Duration_Years", "Tuition_USD", "Living_Cost_Index", "Rent_USD",
    "Visa_Fee_USD", "Insurance_USD", "Exchange_Rate",
]
CATEGORICAL_COLS = ["Country", "City", "University", "Program", "Level"]
KEY_COLS = CATEGORICAL_COLS
POSITIVE_COLS = ["Living_Cost_Index", "Rent_USD", "Visa_Fee_USD", "Insurance_USD", "Exchange_Rate"]
COORDS_FILE = BASE_DIR / "data" / "city_coordinates.csv"

COST_FORMULA = (
    "Costo_Total = Matrícula × Años + Arriendo × 12 × Años + Seguro × Años + Visa"
)


def _check(name, status, detail, decision):
    return {"Revisión": name, "Estado": status, "Hallazgo": detail, "Decisión": decision}


def iqr_bounds(series: pd.Series, k: float = 1.5):
    q1, q3 = series.quantile([0.25, 0.75])
    iqr = q3 - q1
    return q1 - k * iqr, q3 + k * iqr


def flag_outliers(df: pd.DataFrame, column: str = "Costo_Total") -> pd.Series:
    """True donde `column` supera el límite IQR (1,5×) del conjunto completo."""
    _, hi = iqr_bounds(df[column])
    return df[column] > hi


def run_quality_checks(raw: pd.DataFrame):
    """Devuelve (tabla de revisiones, dict de tablas de detalle)."""
    checks, details = [], {}
    n_rows, n_cols = raw.shape

    # 1. Dimensiones
    checks.append(_check("Dimensiones", "INFO", f"{n_rows:,} filas × {n_cols} columnas",
                         "Sin acción"))

    # 2. Columnas esperadas
    expected = NUMERIC_COLS + CATEGORICAL_COLS
    missing_cols = [c for c in expected if c not in raw.columns]
    checks.append(_check(
        "Columnas esperadas", "ERROR" if missing_cols else "OK",
        f"Faltan: {missing_cols}" if missing_cols else "Las 12 columnas esperadas están presentes",
        "Detener el análisis" if missing_cols else "Sin acción"))
    if missing_cols:
        return pd.DataFrame(checks), details

    # 3. Nulos (datos crudos: ver cuántos valores imputará clean_data)
    nulls = raw[expected].isna().sum()
    details["nulls"] = nulls.rename("Nulos").reset_index().rename(columns={"index": "Columna"})
    total_nulls = int(nulls.sum())
    checks.append(_check(
        "Valores nulos", "ATENCIÓN" if total_nulls else "OK",
        f"{total_nulls} nulos en datos crudos" + (f" ({nulls[nulls > 0].to_dict()})" if total_nulls else ""),
        "Imputación: mediana (numéricas) y 'Desconocido' (categóricas)" if total_nulls
        else "Sin acción: la imputación de clean_data no modifica nada"))

    # 4. Duplicados
    dup_rows = int(raw.duplicated().sum())
    key_dups = raw[raw.duplicated(subset=KEY_COLS, keep=False)]
    n_groups = key_dups.groupby(KEY_COLS).ngroups if len(key_dups) else 0
    differing = int((key_dups.groupby(KEY_COLS)[NUMERIC_COLS].nunique() > 1).any(axis=1).sum()) if n_groups else 0
    details["key_duplicates"] = key_dups.sort_values(KEY_COLS).reset_index(drop=True)
    status = "ATENCIÓN" if dup_rows else ("INFO" if n_groups else "OK")
    checks.append(_check(
        "Duplicados", status,
        f"{dup_rows} filas idénticas; {n_groups} combinaciones país-ciudad-universidad-programa-nivel "
        f"repetidas, {differing} de ellas con valores distintos en matrícula, arriendo u otras columnas",
        ("Eliminar las filas idénticas" if dup_rows else
         "Se conservan: no son copias (difieren en costos), probablemente distintas fuentes o años; "
         "promediarlas antes de comparar universidades") if (dup_rows or n_groups) else "Sin acción"))

    # 5. Tipos
    bad_types = [c for c in NUMERIC_COLS if not pd.api.types.is_numeric_dtype(raw[c])]
    checks.append(_check(
        "Tipos de dato", "ERROR" if bad_types else "OK",
        f"Columnas numéricas con tipo incorrecto: {bad_types}" if bad_types
        else "Las 7 columnas numéricas son numéricas",
        "Convertir antes de continuar" if bad_types else "Sin acción"))
    if bad_types:
        return pd.DataFrame(checks), details

    # 6. Rangos
    neg = {c: int((raw[c] < 0).sum()) for c in NUMERIC_COLS if (raw[c] < 0).any()}
    non_pos = {c: int((raw[c] <= 0).sum()) for c in POSITIVE_COLS if (raw[c] <= 0).any()}
    dur = raw["Duration_Years"]
    dur_bad = int(((dur <= 0) | (dur % 0.5 != 0)).sum())
    dur_frac = int((dur % 1 != 0).sum())
    problems = {**{f"{c}<0": v for c, v in neg.items()},
                **{f"{c}<=0": v for c, v in non_pos.items()},
                **({"Duration_Years <=0 o no múltiplo de 0,5": dur_bad} if dur_bad else {})}
    rng = raw[NUMERIC_COLS].agg(["min", "max"]).T
    details["ranges"] = rng.reset_index().rename(columns={"index": "Columna", "min": "Mínimo", "max": "Máximo"})
    checks.append(_check(
        "Rangos válidos", "ATENCIÓN" if problems else "OK",
        f"Fuera de rango: {problems}" if problems
        else "Sin negativos; arriendo, seguro, visa e índices > 0; "
             f"duración positiva, con {dur_frac} programas de 1,5 o 2,5 años (válidos)",
        "Revisar los casos listados" if problems else "Sin acción"))

    # 7. Matrícula = 0
    zero = raw[raw["Tuition_USD"] == 0]
    by_country = zero["Country"].value_counts().rename_axis("Country").reset_index(name="Programas")
    details["zero_tuition_by_country"] = by_country
    checks.append(_check(
        "Matrícula = 0", "INFO" if len(zero) else "OK",
        f"{len(zero)} filas ({len(zero) / n_rows:.1%}) en {zero['Country'].nunique()} países; "
        f"principales: {', '.join(by_country['Country'].head(5))}" if len(zero) else "Ninguna",
        "Se conservan: son ceros válidos (universidades públicas sin matrícula), no datos faltantes"
        if len(zero) else "Sin acción"))

    # 8. Valores atípicos del costo total
    df = create_total_cost(raw.copy())
    lo, hi = iqr_bounds(df["Costo_Total"])
    flag = flag_outliers(df)
    details["outlier_threshold"] = float(hi)
    details["outliers"] = df.loc[flag, CATEGORICAL_COLS + ["Duration_Years", "Costo_Total"]] \
        .sort_values("Costo_Total", ascending=False).reset_index(drop=True)
    by_level = df.loc[flag, "Level"].value_counts().to_dict()
    per_level = {}
    for lvl, g in df.groupby("Level"):
        _, h = iqr_bounds(g["Costo_Total"])
        per_level[lvl] = int((g["Costo_Total"] > h).sum())
    details["outliers_per_level_iqr"] = per_level
    checks.append(_check(
        "Valores atípicos (Costo_Total)", "ATENCIÓN" if flag.any() else "OK",
        f"{int(flag.sum())} filas sobre {hi:,.0f} USD (IQR×1,5 global); por nivel: {by_level}. "
        f"Con IQR dentro de cada nivel: {per_level}",
        "Se marcan, no se eliminan; reportar métricas con y sin ellos. Los atípicos no son solo de PhD"
        if flag.any() else "Sin acción"))

    # 9. Escala de Exchange_Rate
    er = raw["Exchange_Rate"]
    checks.append(_check(
        "Escala de Exchange_Rate", "ATENCIÓN" if er.max() / er.min() > 1000 else "OK",
        f"Va de {er.min():,.2f} a {er.max():,.2f} (mediana {er.median():,.2f}): moneda local por USD, "
        "magnitudes no comparables entre países",
        "No entra en Costo_Total; se estandariza en los modelos y no debe interpretarse como magnitud"
        if er.max() / er.min() > 1000 else "Sin acción"))

    # 10. Consistencia de categorías
    ws = sum(int((raw[c].astype(str) != raw[c].astype(str).str.strip()).sum()) for c in CATEGORICAL_COLS)
    case_dups = {c: int(raw[c].nunique() - raw[c].astype(str).str.strip().str.lower().nunique())
                 for c in CATEGORICAL_COLS}
    case_dups = {c: v for c, v in case_dups.items() if v}
    checks.append(_check(
        "Consistencia de categorías", "ATENCIÓN" if ws or case_dups else "OK",
        f"{ws} valores con espacios sobrantes; variantes de mayúsculas: {case_dups or 'ninguna'}",
        "Normalizar texto" if ws or case_dups else "Sin acción"))

    # 11. Representatividad
    share = raw["Country"].value_counts(normalize=True)
    top5 = share.head(5)
    details["country_share"] = share.head(10).rename("Participación").reset_index() \
        .rename(columns={"Country": "País", "index": "País"})
    lvl = raw["Level"].value_counts(normalize=True).round(3).to_dict()
    checks.append(_check(
        "Representatividad", "ATENCIÓN" if top5.sum() > 0.4 else "INFO",
        f"Los 5 países más frecuentes suman {top5.sum():.0%} de las filas ({', '.join(top5.index)}); "
        f"niveles: {lvl}; {raw['Country'].nunique()} países, {raw['University'].nunique()} universidades",
        "Los promedios por país con pocas filas son poco fiables; no generalizar a toda la educación superior"
        if top5.sum() > 0.4 else "Sin acción"))

    # 12. Cobertura de coordenadas
    if COORDS_FILE.exists():
        coords = pd.read_csv(COORDS_FILE)
        pairs = raw[["Country", "City"]].drop_duplicates()
        merged = pairs.merge(coords, on=["Country", "City"], how="left")
        miss = int(merged["lat"].isna().sum())
        checks.append(_check(
            "Cobertura geográfica", "OK" if miss == 0 else "ATENCIÓN",
            f"{len(pairs) - miss} de {len(pairs)} pares país-ciudad tienen coordenadas",
            "19 'ciudades' que son campus o regiones se fijaron a mano" if miss == 0
            else "Las filas sin coordenadas no aparecen en el mapa"))

    # 13. Definición del costo y circularidad
    checks.append(_check(
        "Definición de Costo_Total", "INFO", COST_FORMULA,
        "Es una variable derivada: modelos que usan esos mismos insumos reproducen la fórmula; "
        "su R² alto no es evidencia de patrón descubierto"))

    return pd.DataFrame(checks), details


def _md_table(df: pd.DataFrame) -> str:
    head = "| " + " | ".join(map(str, df.columns)) + " |"
    sep = "|" + "---|" * len(df.columns)
    rows = ["| " + " | ".join(f"{v:,.0f}" if isinstance(v, float) else str(v) for v in r) + " |"
            for r in df.itertuples(index=False)]
    return "\n".join([head, sep, *rows])


def write_quality_report(checks: pd.DataFrame, details: dict) -> None:
    """Escribe outputs/tables/data_quality_checks.csv y outputs/reports/data_quality.md."""
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    checks.to_csv(TABLES_DIR / "data_quality_checks.csv", index=False)

    lines = ["# Calidad de datos", "",
             "Revisiones sobre el CSV crudo, antes de imputar o transformar.", "",
             "| Revisión | Estado | Hallazgo | Decisión |", "|---|---|---|---|"]
    for r in checks.itertuples(index=False):
        lines.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} |")
    if "outliers" in details and len(details["outliers"]):
        lines += ["", f"## Valores atípicos (Costo_Total > {details['outlier_threshold']:,.0f} USD)", "",
                  _md_table(details["outliers"].head(15))]
    (REPORTS_DIR / "data_quality.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
