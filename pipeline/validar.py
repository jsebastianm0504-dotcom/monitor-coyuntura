"""Validaciones de cada descarga antes de reemplazar la serie guardada.

Dos niveles:
- error: la descarga se rechaza y se conserva el último dato bueno (columnas, vacíos, fechas
  duplicadas, fechas futuras en series no anuales, o una historia que termina antes que la
  guardada).
- aviso: la descarga se acepta, pero se marca (valores fuera del rango de `alertas`, saltos de más
  de 4 desviaciones estándar). Las filas marcadas llevan el motivo en la columna `alerta`.
"""

import logging
from dataclasses import dataclass
from datetime import UTC, datetime

import numpy as np
import pandas as pd

from extractores.comun import COLUMNAS

log = logging.getLogger(__name__)

UMBRAL_SALTO = 4.0
MINIMO_PARA_SALTOS = 24


@dataclass
class Hallazgo:
    """Un problema encontrado en una descarga."""

    receta: str
    severidad: str  # "error" | "aviso"
    tipo: str
    detalle: str


def _error(receta: str, tipo: str, detalle: str) -> Hallazgo:
    return Hallazgo(receta, "error", tipo, detalle)


def _aviso(receta: str, tipo: str, detalle: str) -> Hallazgo:
    return Hallazgo(receta, "aviso", tipo, detalle)


def revisar_estructura(df: pd.DataFrame, receta: dict) -> list[Hallazgo]:
    """Columnas del contrato, filas, vacíos y fechas duplicadas."""
    rid = receta["id"]
    faltan = [c for c in COLUMNAS if c not in df.columns]
    if faltan:
        return [_error(rid, "columnas", f"faltan columnas {faltan}")]
    if df.empty:
        return [_error(rid, "vacia", "la descarga no trajo filas")]
    hallazgos = []
    vacios = int(df[["fecha", "id", "territorio", "valor"]].isna().any(axis=1).sum())
    if vacios:
        hallazgos.append(
            _error(rid, "vacios", f"{vacios} filas con fecha, id, territorio o valor vacío")
        )
    duplicadas = int(df.duplicated(["id", "territorio", "fecha"]).sum())
    if duplicadas:
        hallazgos.append(_error(rid, "duplicadas", f"{duplicadas} fechas repetidas"))
    return hallazgos


def revisar_fechas(
    df: pd.DataFrame, receta: dict, anterior: pd.DataFrame | None, hoy: pd.Timestamp | None = None
) -> list[Hallazgo]:
    """Fechas futuras (salvo series anuales, como proyecciones) e historias que retroceden."""
    rid = receta["id"]
    hoy = hoy or pd.Timestamp(datetime.now(UTC).date())
    hallazgos = []
    if receta["frecuencia"] != "anual":
        futuras = int((df["fecha"] > hoy).sum())
        if futuras:
            hallazgos.append(
                _error(rid, "fecha_futura", f"{futuras} filas con fecha posterior a hoy")
            )
    if anterior is not None and not anterior.empty:
        nuevo = df.groupby("id")["fecha"].max()
        viejo = anterior.groupby("id")["fecha"].max()
        comunes = nuevo.index.intersection(viejo.index)
        retroceden = [i for i in comunes if nuevo[i] < viejo[i]]
        if retroceden:
            detalle = ", ".join(
                f"{i}: {viejo[i]:%Y-%m-%d} → {nuevo[i]:%Y-%m-%d}" for i in retroceden
            )
            hallazgos.append(
                _error(rid, "retrocede", f"la serie termina antes que la guardada ({detalle})")
            )
    return hallazgos


def marcar_rango(df: pd.DataFrame, receta: dict) -> pd.Series:
    """True en las filas fuera de [minimo, maximo] de `alertas`."""
    alertas = receta.get("alertas") or {}
    fuera = pd.Series(False, index=df.index)
    if "minimo" in alertas:
        fuera |= df["valor"] < alertas["minimo"]
    if "maximo" in alertas:
        fuera |= df["valor"] > alertas["maximo"]
    return fuera


def marcar_saltos(df: pd.DataFrame, umbral: float = UMBRAL_SALTO) -> pd.Series:
    """True donde el cambio frente al dato anterior supera `umbral` desviaciones estándar."""
    marcas = pd.Series(False, index=df.index)
    for _, grupo in df.sort_values("fecha").groupby(["id", "territorio"]):
        if len(grupo) < MINIMO_PARA_SALTOS:
            continue
        cambios = grupo["valor"].diff()
        desviacion = cambios.std()
        if not desviacion or np.isnan(desviacion):
            continue
        marcas.loc[grupo.index] = (
            (cambios - cambios.mean()).abs() / desviacion > umbral
        ).to_numpy()
    return marcas


def validar(
    df: pd.DataFrame, receta: dict, anterior: pd.DataFrame | None = None
) -> tuple[pd.DataFrame, list[Hallazgo]]:
    """Revisa una descarga. Devuelve el DataFrame con la columna `alerta` y los hallazgos."""
    hallazgos = revisar_estructura(df, receta)
    if any(h.severidad == "error" for h in hallazgos):
        return df, hallazgos
    hallazgos += revisar_fechas(df, receta, anterior)
    salida = df.copy()
    fuera = marcar_rango(salida, receta)
    saltos = marcar_saltos(salida)
    salida["alerta"] = np.select(
        [fuera & saltos, fuera, saltos], ["fuera_de_rango;salto", "fuera_de_rango", "salto"], ""
    )
    rid = receta["id"]
    if fuera.any():
        ultima = salida.loc[fuera, "fecha"].max()
        hallazgos.append(
            _aviso(
                rid,
                "fuera_de_rango",
                f"{int(fuera.sum())} valores fuera de rango (último {ultima:%Y-%m-%d})",
            )
        )
    if saltos.any():
        ultima = salida.loc[saltos, "fecha"].max()
        hallazgos.append(
            _aviso(
                rid,
                "salto",
                f"{int(saltos.sum())} saltos de más de {UMBRAL_SALTO:g} d.e. "
                f"(último {ultima:%Y-%m-%d})",
            )
        )
    for h in hallazgos:
        log.log(
            logging.ERROR if h.severidad == "error" else logging.WARNING, "%s: %s", rid, h.detalle
        )
    return salida, hallazgos
