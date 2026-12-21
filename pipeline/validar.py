"""Validaciones de cada descarga antes de reemplazar la serie guardada.

Dos niveles:
- error: la descarga se rechaza y se conserva el último dato bueno (columnas, vacíos, fechas
  duplicadas, fechas futuras en series no anuales, o una historia que termina antes que la
  guardada).
- aviso: la descarga se acepta, pero se marca (valores fuera del rango de `alertas`, saltos de más
  de 4 desviaciones estándar). Las filas marcadas llevan el motivo en la columna `alerta`; el
  estado de la fuente solo avisa de los saltos del último año en el total nacional o en
  departamentos (los municipios con pocos casos saltan con frecuencia).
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
MINIMO_FILAS = 0.8  # una descarga con menos del 80 % de las filas guardadas se rechaza
UMBRAL_REVISION = 0.02  # cambio relativo que cuenta como revisión de un dato ya publicado
PROPORCION_CAMBIO_BASE = 0.5  # si cambia más de la mitad de la historia: posible cambio de base
VALOR_MINIMO_REVISION = 50  # en conteos pequeños (2 → 3 casos) una revisión no es alarmante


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


def revisar_historia(
    df: pd.DataFrame, receta: dict, anterior: pd.DataFrame | None
) -> list[Hallazgo]:
    """Compara la descarga con la serie guardada: filas perdidas, revisiones y cambios de base.

    - perdio_filas (error): la descarga trae menos del 80 % de las filas guardadas.
    - cambio_de_base (aviso): más de la mitad de los datos comunes cambió más de 2 %; suele ser
      un cambio de año base, de unidades o un error de la fuente.
    - revision (aviso): datos de hace más de un año (total nacional o departamentos, valores de
      al menos 50) que cambiaron más de 2 %.
    """
    if anterior is None or anterior.empty:
        return []
    rid = receta["id"]
    if len(df) < MINIMO_FILAS * len(anterior):
        detalle = f"la descarga trae {len(df)} filas y había {len(anterior)} guardadas"
        return [_error(rid, "perdio_filas", detalle)]
    llaves = ["id", "territorio", "fecha"]
    comunes = df[llaves + ["valor"]].merge(
        anterior[llaves + ["valor"]], on=llaves, suffixes=("", "_antes")
    )
    comunes = comunes[comunes["valor_antes"].abs() > 1e-9]
    if len(comunes) < 12:
        return []
    relativo = (comunes["valor"] - comunes["valor_antes"]).abs() / comunes["valor_antes"].abs()
    cambiaron = relativo > UMBRAL_REVISION
    if cambiaron.mean() > PROPORCION_CAMBIO_BASE:
        return [_aviso(rid, "cambio_de_base",
                       f"{cambiaron.mean():.0%} de los datos ya publicados cambió más de "
                       f"{UMBRAL_REVISION:.0%}: posible cambio de año base, de unidades o error "
                       "de la fuente")]  # fmt: skip
    limite = df["fecha"].max() - pd.DateOffset(years=1)
    viejas = (
        cambiaron
        & (comunes["fecha"] < limite)
        & (comunes["territorio"].str.len() == 2)
        & (comunes["valor_antes"].abs() >= VALOR_MINIMO_REVISION)
    )
    if not viejas.any():
        return []
    mayor = comunes[viejas].assign(r=relativo[viejas]).sort_values("r").iloc[-1]
    return [_aviso(rid, "revision",
                   f"{int(viejas.sum())} datos de hace más de un año cambiaron más de "
                   f"{UMBRAL_REVISION:.0%} (el mayor: {mayor['id']}/{mayor['territorio']} "
                   f"{mayor['fecha']:%Y-%m-%d}, de {mayor['valor_antes']:.6g} a "
                   f"{mayor['valor']:.6g})")]  # fmt: skip


def marcar_rango(df: pd.DataFrame, receta: dict) -> pd.Series:
    """True en las filas fuera de [minimo, maximo] de `alertas`."""
    alertas = receta.get("alertas") or {}
    fuera = pd.Series(False, index=df.index)
    if "minimo" in alertas:
        fuera |= df["valor"] < alertas["minimo"]
    if "maximo" in alertas:
        fuera |= df["valor"] > alertas["maximo"]
    return fuera


def cambios(valores: pd.Series) -> pd.Series:
    """Cambio % si la serie es siempre positiva (el nivel no infla la escala); si no, diferencia."""
    return valores.pct_change() if (valores > 0).all() else valores.diff()


def marcar_saltos(df: pd.DataFrame, umbral: float = UMBRAL_SALTO) -> pd.Series:
    """True donde el cambio frente al dato anterior supera `umbral` desviaciones estándar.

    En series escalonadas (más de la mitad de los cambios son cero, como las tasas de política)
    la escala se mide solo con los cambios distintos de cero.
    """
    marcas = pd.Series(False, index=df.index)
    for _, grupo in df.sort_values("fecha").groupby(["id", "territorio"]):
        if len(grupo) < MINIMO_PARA_SALTOS:
            continue
        cambio = cambios(grupo["valor"]).replace([np.inf, -np.inf], np.nan)
        validos = cambio.dropna()
        base = validos[validos != 0] if (validos == 0).mean() > 0.5 else validos
        desviacion = base.std()
        if len(base) < 2 or not desviacion or np.isnan(desviacion):
            continue
        marcas.loc[grupo.index] = ((cambio - base.mean()).abs() / desviacion > umbral).to_numpy()
    return marcas


def saltos_recientes(df: pd.DataFrame, marcas: pd.Series) -> pd.DataFrame:
    """Saltos del último año de la serie en el total nacional o en departamentos."""
    inicio = df["fecha"].max() - pd.DateOffset(years=1)
    filtro = marcas & (df["fecha"] > inicio) & (df["territorio"].str.len() == 2)
    return df.loc[filtro, ["fecha", "id", "territorio", "valor"]]


def validar(
    df: pd.DataFrame, receta: dict, anterior: pd.DataFrame | None = None
) -> tuple[pd.DataFrame, list[Hallazgo]]:
    """Revisa una descarga. Devuelve el DataFrame con la columna `alerta` y los hallazgos."""
    hallazgos = revisar_estructura(df, receta)
    if any(h.severidad == "error" for h in hallazgos):
        return df, hallazgos
    hallazgos += revisar_fechas(df, receta, anterior)
    hallazgos += revisar_historia(df, receta, anterior)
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
    recientes = saltos_recientes(salida, saltos)
    if not recientes.empty:
        ejemplos = ", ".join(
            f"{f.id}/{f.territorio} {f.fecha:%Y-%m-%d}" for f in recientes.tail(3).itertuples()
        )
        hallazgos.append(
            _aviso(
                rid,
                "salto",
                f"{len(recientes)} saltos de más de {UMBRAL_SALTO:g} d.e. en el último año "
                f"({ejemplos}); {int(saltos.sum())} en toda la historia",
            )
        )
    for h in hallazgos:
        log.log(
            logging.ERROR if h.severidad == "error" else logging.WARNING, "%s: %s", rid, h.detalle
        )
    return salida, hallazgos
