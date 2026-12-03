import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.ingesta import ingest
from src.validacion import validate

RAW = ROOT / "data/raw/sipcop_san_sebastian_2025.csv"


def test_ingesta_fecha_x_y():
    df = ingest(RAW)
    assert len(df) == 996
    assert df["fecha"].notna().sum() >= 995
    assert df["x"].notna().sum() == 996


def test_validacion_cubre_todas_las_filas():
    df = ingest(RAW)
    trazabilidad, processed = validate(df)
    assert len(trazabilidad) == 996
    assert trazabilidad["estado"].notna().all()
    assert trazabilidad["estado"].isin(["procesada", "excluida"]).all()


def test_csv_invalido():
    try:
        ingest(ROOT / "data/raw/no_existe.csv")
        assert False
    except FileNotFoundError:
        pass


def test_nulos_reportan_csr_y_kernel(tmp_path):
    df = ingest(RAW).copy()
    df = df.dropna(subset=["x", "y"])
    from src.nulos import monte_carlo

    table, max_csr, max_kernel, labels = monte_carlo(df.head(100), 150, 10, n_sim=5, seed=42)
    assert {"p_csr", "p_kernel", "hotspot_csr", "hotspot_kernel"}.issubset(table.columns)
    assert len(max_csr) == 5
    assert len(max_kernel) == 5
    assert len(labels) == 100


def test_eda_integrado():
    df = ingest(RAW).copy()
    df = df.dropna(subset=["fecha", "x", "y"])
    from src.preparacion import labels
    from src.eda import resumen

    processed = labels(df)
    tables = resumen(processed)

    assert len(tables["calidad"]) == 1
    assert tables["diario"]["registros"].sum() == len(processed)
    assert set(tables["correlacion_pearson"].columns)
    assert set(tables["correlacion_spearman"].columns)
    assert tables["cramer"].shape[0] == 10


def test_temporal_individual_por_grupo():
    df = ingest(RAW).copy()
    df = df.dropna(subset=["fecha", "turno", "x", "y"])
    df["dia_semana"] = df["fecha"].dt.day_of_week
    df["mes"] = df["fecha"].dt.month
    labels = [0 if i % 3 == 0 else -1 for i in range(len(df))]
    from src.temporal import homogeneity

    table = homogeneity(df, labels)
    assert "grupo" in table.columns
    assert "p_holm" in table.columns
