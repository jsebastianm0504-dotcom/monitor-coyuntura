"""Lectura de datos para la app (DuckDB sobre los parquet, con caché de Streamlit)."""

import duckdb
import pandas as pd
import streamlit as st

import logica

SERIES = logica.RAIZ / "data" / "processed" / "series.parquet"
ESTADO = logica.RAIZ / "data" / "processed" / "estado_fuentes.parquet"
ALERTAS = logica.RAIZ / "data" / "processed" / "alertas.parquet"
DEPARTAMENTOS = logica.RAIZ / "catalogo" / "divipola_departamentos.csv"
CACHE_SEG = 3600


def _consulta(sql: str, parametros: list | None = None) -> pd.DataFrame:
    with duckdb.connect() as con:
        return con.execute(sql, parametros or []).df()


@st.cache_data(ttl=CACHE_SEG, show_spinner=False)
def metadatos() -> dict[str, logica.Serie]:
    """Metadatos de todas las series con datos."""
    pares = _consulta(
        "SELECT DISTINCT receta, id, fuente FROM read_parquet(?) ORDER BY receta, id",
        [str(SERIES)],
    )
    return logica.construir_metadatos(pares, logica.cargar_recetas(), logica.cargar_catalogo())


@st.cache_data(ttl=CACHE_SEG, show_spinner=False)
def disponibles() -> set[tuple[str, str]]:
    """Pares (id, territorio) con datos."""
    pares = _consulta("SELECT DISTINCT id, territorio FROM read_parquet(?)", [str(SERIES)])
    return set(zip(pares["id"], pares["territorio"], strict=True))


@st.cache_data(ttl=CACHE_SEG, show_spinner=False)
def serie(id_serie: str, territorio: str = "00") -> pd.DataFrame:
    """Una serie en un territorio, ordenada por fecha."""
    return _consulta(
        "SELECT * FROM read_parquet(?) WHERE id = ? AND territorio = ? ORDER BY fecha",
        [str(SERIES), id_serie, territorio],
    )


@st.cache_data(ttl=CACHE_SEG, show_spinner=False)
def territorios(id_serie: str) -> pd.DataFrame:
    """Todos los territorios de una serie (nacional y departamentos, sin municipios)."""
    return _consulta(
        "SELECT * FROM read_parquet(?) WHERE id = ? AND length(territorio) = 2 ORDER BY fecha",
        [str(SERIES), id_serie],
    )


@st.cache_data(ttl=CACHE_SEG, show_spinner=False)
def estado_fuentes() -> pd.DataFrame:
    """Estado de cada receta."""
    return _consulta("SELECT * FROM read_parquet(?) ORDER BY receta", [str(ESTADO)])


@st.cache_data(ttl=CACHE_SEG, show_spinner=False)
def alertas() -> pd.DataFrame:
    """Alertas activas (vacío si todavía no se han calculado)."""
    if not ALERTAS.exists():
        return pd.DataFrame(columns=["clave", "tipo", "severidad", "receta", "mensaje", "desde"])
    return _consulta("SELECT * FROM read_parquet(?)", [str(ALERTAS)])


@st.cache_data(ttl=CACHE_SEG, show_spinner=False)
def nombres_departamentos() -> dict[str, str]:
    """Código DIVIPOLA → nombre; '00' es el total nacional."""
    tabla = pd.read_csv(DEPARTAMENTOS, dtype=str)
    nombres = dict(zip(tabla["codigo"], tabla["departamento"], strict=True))
    nombres["88"] = "San Andrés y Providencia"  # nombre corto para gráficas y tablas
    return {"00": "Total nacional", **nombres}


def fecha_corte() -> pd.Timestamp | None:
    """Fecha de la última descarga exitosa entre todas las fuentes."""
    estado = estado_fuentes()
    return estado["ultima_descarga_exitosa"].max() if not estado.empty else None
