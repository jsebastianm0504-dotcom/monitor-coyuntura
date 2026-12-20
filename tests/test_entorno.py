"""Prueba de humo de la Fase 0: dependencias, estructura y catálogo."""

import importlib
from pathlib import Path

import pandas as pd
import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]

DEPENDENCIAS = [
    "pandas",
    "requests",
    "openpyxl",
    "pyarrow",
    "duckdb",
    "yaml",
    "plotly",
    "streamlit",
]

CARPETAS = [
    "catalogo",
    "config",
    "extractores",
    "pipeline",
    "data/raw",
    "data/manual",
    "data/processed",
    "app/pages",
    "tests/fixtures",
]

COLUMNAS_CATALOGO = [
    "Bloque",
    "Subtema",
    "Indicador",
    "Prioridad",
    "Frecuencia",
    "Desagregación territorial",
    "Fuente",
    "Medición sugerida",
    "Rezago aprox.",
    "Acceso",
    "Para qué sirve",
    "Estado",
]


@pytest.mark.parametrize("modulo", DEPENDENCIAS)
def test_dependencias_importan(modulo: str) -> None:
    importlib.import_module(modulo)


@pytest.mark.parametrize("carpeta", CARPETAS)
def test_estructura_existe(carpeta: str) -> None:
    assert (RAIZ / carpeta).is_dir()


def test_catalogo_tiene_columnas_y_prioridades() -> None:
    # El CSV viene con BOM (exportado desde Sheets/Excel), por eso utf-8-sig.
    catalogo = pd.read_csv(RAIZ / "catalogo" / "indicadores.csv", encoding="utf-8-sig")
    assert list(catalogo.columns) == COLUMNAS_CATALOGO
    assert set(catalogo["Prioridad"]) <= {"Núcleo", "Complementario", "Opcional"}
    assert (catalogo["Prioridad"] == "Núcleo").sum() > 0


def test_series_yaml_es_valido() -> None:
    contenido = yaml.safe_load((RAIZ / "config" / "series.yaml").read_text(encoding="utf-8"))
    assert isinstance(contenido["series"], list)


def test_duckdb_lee_parquet(tmp_path: Path) -> None:
    import duckdb

    ruta = tmp_path / "prueba.parquet"
    pd.DataFrame({"fecha": pd.to_datetime(["2026-01-01"]), "valor": [1.5]}).to_parquet(ruta)
    # En DuckDB 2.x las relaciones ya no tienen fetchone(); se usa una conexión explícita.
    con = duckdb.connect()
    resultado = con.execute("SELECT valor FROM read_parquet(?)", [ruta.as_posix()]).fetchone()
    con.close()
    assert resultado == (1.5,)
