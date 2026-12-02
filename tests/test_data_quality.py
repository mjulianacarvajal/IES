import numpy as np
import pandas as pd

from src.data_quality import flag_outliers, run_quality_checks


def make_raw(n=40):
    rng = np.random.default_rng(0)
    return pd.DataFrame({
        "Country": ["A"] * n, "City": ["X"] * n,
        "University": [f"U{i}" for i in range(n)], "Program": ["P"] * n,
        "Level": ["Master"] * n,
        "Duration_Years": [2] * n,
        "Tuition_USD": rng.integers(5000, 9000, n),
        "Living_Cost_Index": rng.uniform(50, 80, n),
        "Rent_USD": rng.integers(500, 900, n),
        "Visa_Fee_USD": [100] * n, "Insurance_USD": [300] * n,
        "Exchange_Rate": [1.2] * n,
    })


def status(checks, name):
    return checks.loc[checks["Revisión"] == name, "Estado"].iloc[0]


def test_clean_data_has_no_findings():
    checks, _ = run_quality_checks(make_raw())
    assert status(checks, "Valores nulos") == "OK"
    assert status(checks, "Duplicados") == "OK"
    assert status(checks, "Rangos válidos") == "OK"


def test_nulls_are_counted_on_raw_data():
    raw = make_raw()
    raw.loc[0, "Rent_USD"] = np.nan
    checks, details = run_quality_checks(raw)
    assert status(checks, "Valores nulos") == "ATENCIÓN"
    assert details["nulls"].set_index("Columna").loc["Rent_USD", "Nulos"] == 1


def test_identical_rows_are_flagged():
    raw = make_raw()
    raw = pd.concat([raw, raw.iloc[[0]]], ignore_index=True)
    checks, _ = run_quality_checks(raw)
    assert status(checks, "Duplicados") == "ATENCIÓN"


def test_zero_tuition_is_info_not_error():
    raw = make_raw()
    raw.loc[:4, "Tuition_USD"] = 0
    checks, details = run_quality_checks(raw)
    assert status(checks, "Matrícula = 0") == "INFO"
    assert details["zero_tuition_by_country"]["Programas"].iloc[0] == 5


def test_negative_values_fail_range_check():
    raw = make_raw()
    raw.loc[0, "Rent_USD"] = -10
    checks, _ = run_quality_checks(raw)
    assert status(checks, "Rangos válidos") == "ATENCIÓN"


def test_outliers_are_flagged_not_removed():
    raw = make_raw()
    raw.loc[0, "Tuition_USD"] = 900000
    checks, details = run_quality_checks(raw)
    assert status(checks, "Valores atípicos (Costo_Total)") == "ATENCIÓN"
    assert len(details["outliers"]) == 1
    assert len(raw) == 40


def test_flag_outliers_marks_only_the_extreme():
    df = pd.DataFrame({"Costo_Total": [10, 11, 12, 13, 14, 1000]})
    assert flag_outliers(df).tolist() == [False] * 5 + [True]
