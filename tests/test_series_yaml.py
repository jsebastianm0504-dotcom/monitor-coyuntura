"""Pruebas del diccionario de series (Fase 1): esquema de recetas y cobertura del catálogo."""

import re
from pathlib import Path

import pandas as pd
import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
RECETAS = yaml.safe_load((RAIZ / "config" / "series.yaml").read_text(encoding="utf-8"))["series"]
CATALOGO = pd.read_csv(RAIZ / "catalogo" / "indicadores.csv", encoding="utf-8-sig")
IDS = pd.read_csv(RAIZ / "catalogo" / "ids_nucleo.csv", encoding="utf-8")

CAMPOS = [
    "id",
    "nombre",
    "catalogo_fila",
    "estado",
    "extractor",
    "parametros",
    "frecuencia",
    "unidad",
    "territorio",
    "transformaciones",
    "alertas",
    "quiebres",
]
ESTADOS = {"verificado", "pendiente", "manual"}
FRECUENCIAS = {"diaria", "semanal", "mensual", "trimestral", "anual", "eventual"}
TRANSFORMACIONES = {
    "var_anual",
    "var_mensual",
    "media_movil_3",
    "acumulado_12",
    "tasa_100k",
    "real",
    "percentil_historico",
    "z",
}
POR_ID = {r["id"]: r for r in RECETAS}


@pytest.mark.parametrize("receta", RECETAS, ids=lambda r: r["id"])
def test_receta_tiene_campos_del_contrato(receta: dict) -> None:
    assert [c for c in CAMPOS if c not in receta] == []


@pytest.mark.parametrize("receta", RECETAS, ids=lambda r: r["id"])
def test_valores_validos(receta: dict) -> None:
    assert re.fullmatch(r"[a-z]{3}_[a-z0-9_]+", receta["id"])
    assert receta["estado"] in ESTADOS
    assert receta["frecuencia"] in FRECUENCIAS
    assert set(receta["transformaciones"]) <= TRANSFORMACIONES
    alertas = receta["alertas"]
    if "minimo" in alertas and "maximo" in alertas:
        assert alertas["minimo"] < alertas["maximo"]


@pytest.mark.parametrize("receta", RECETAS, ids=lambda r: r["id"])
def test_estado_coherente_con_parametros(receta: dict) -> None:
    """Pendiente = sin parámetros inventados; manual = con plantilla existente."""
    if receta["estado"] == "pendiente":
        assert receta["parametros"] == {}
    if receta["estado"] == "manual":
        assert receta["extractor"] == "manual"
        assert (RAIZ / receta["parametros"]["plantilla"]).is_file()
    if receta["estado"] == "verificado":
        assert receta["parametros"]


def test_ids_unicos() -> None:
    ids = [r["id"] for r in RECETAS]
    assert len(ids) == len(set(ids))


def test_cubre_todos_los_nucleo() -> None:
    filas_nucleo = set(CATALOGO.index[CATALOGO["Prioridad"] == "Núcleo"] + 2)
    assert {r["catalogo_fila"] for r in RECETAS} == filas_nucleo


def test_ids_nucleo_coincide_con_series_yaml() -> None:
    assert dict(zip(IDS["id"], IDS["estado"], strict=True)) == {
        r["id"]: r["estado"] for r in RECETAS
    }
    for _, fila in IDS.iterrows():
        assert CATALOGO.iloc[fila["catalogo_fila"] - 2]["Indicador"] == fila["indicador"]


def test_tasa_100k_tiene_denominador() -> None:
    usan = [r["id"] for r in RECETAS if "tasa_100k" in r["transformaciones"]]
    assert usan and POR_ID["soc_poblacion"]["estado"] == "verificado"
