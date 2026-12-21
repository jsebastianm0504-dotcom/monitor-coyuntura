"""Transformaciones declaradas en las recetas (contrato 3).

Cada transformación agrega una columna, calculada por serie (`id`) y territorio:

- var_anual: variación % frente al mismo periodo del año anterior. En series diarias o semanales
  se compara con el último dato de hasta 10 días antes de la fecha de hace un año.
- var_mensual: variación % frente al mes anterior (solo series mensuales).
- media_movil_3: promedio de los últimos 3 periodos (exige los 3).
- acumulado_12: suma de los últimos 12 meses (12 meses o 4 trimestres; exige la ventana completa).
- tasa_100k: casos por 100.000 habitantes con las proyecciones de población del DANE del mismo
  año (departamentos y nacional; los municipios quedan vacíos). Si la receta también pide
  acumulado_12, la tasa se calcula sobre los últimos 12 meses (tasa anual, la medida usual para
  delitos); si no, sobre el valor del periodo.
- real: valor en pesos del último mes del IPC (deflactado con pre_ipc_total).
- percentil_historico: posición del dato en toda la historia de la serie (0 a 1).
- z: desviaciones estándar frente al promedio de toda la historia.

Las columnas que la receta no pide quedan vacías (NaN).
"""

import logging

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)

TRANSFORMACIONES = [
    "var_anual",
    "var_mensual",
    "media_movil_3",
    "acumulado_12",
    "tasa_100k",
    "real",
    "percentil_historico",
    "z",
]
MESES_POR_PERIODO = {"mensual": 1, "trimestral": 3, "anual": 12}
FRECUENCIA_PANDAS = {"mensual": "MS", "trimestral": "QS", "anual": "YS"}
TOLERANCIA_DIARIA = pd.Timedelta(days=10)


def _vacia(grupo: pd.DataFrame) -> pd.Series:
    return pd.Series(np.nan, index=grupo.index)


def _valor_desplazado(grupo: pd.DataFrame, meses: int) -> pd.Series:
    """Valor de la misma serie `meses` meses antes (NaN si ese periodo no existe)."""
    previo = grupo.set_index("fecha")["valor"]
    previo.index = previo.index + pd.DateOffset(months=meses)
    return grupo["fecha"].map(previo)


def var_anual(grupo: pd.DataFrame, frecuencia: str) -> pd.Series:
    """Variación % frente a un año antes."""
    if frecuencia in MESES_POR_PERIODO:
        anterior = _valor_desplazado(grupo, 12)
    else:
        objetivo = pd.DataFrame(
            {"fecha": grupo["fecha"] - pd.DateOffset(years=1), "orden": grupo.index}
        ).sort_values("fecha")
        cruce = pd.merge_asof(
            objetivo,
            grupo[["fecha", "valor"]].sort_values("fecha"),
            on="fecha",
            direction="backward",
            tolerance=TOLERANCIA_DIARIA,
        )
        anterior = cruce.set_index("orden")["valor"].reindex(grupo.index)
    return (grupo["valor"] / anterior - 1) * 100


def var_mensual(grupo: pd.DataFrame, frecuencia: str) -> pd.Series:
    """Variación % frente al mes anterior."""
    if frecuencia != "mensual":
        return _vacia(grupo)
    return (grupo["valor"] / _valor_desplazado(grupo, 1) - 1) * 100


def _rodante(grupo: pd.DataFrame, frecuencia: str, periodos: int, funcion: str) -> pd.Series:
    """Media o suma de los últimos `periodos` periodos, con la ventana completa."""
    if frecuencia not in FRECUENCIA_PANDAS:
        return _vacia(grupo)
    serie = grupo.set_index("fecha")["valor"].asfreq(FRECUENCIA_PANDAS[frecuencia])
    resultado = getattr(serie.rolling(periodos, min_periods=periodos), funcion)()
    return grupo["fecha"].map(resultado)


def media_movil_3(grupo: pd.DataFrame, frecuencia: str) -> pd.Series:
    """Promedio de los últimos 3 periodos."""
    return _rodante(grupo, frecuencia, 3, "mean")


def acumulado_12(grupo: pd.DataFrame, frecuencia: str) -> pd.Series:
    """Suma de los últimos 12 meses."""
    periodos = {"mensual": 12, "trimestral": 4}.get(frecuencia)
    if periodos is None:
        return _vacia(grupo)
    return _rodante(grupo, frecuencia, periodos, "sum")


def tasa_100k(
    grupo: pd.DataFrame, poblacion: pd.DataFrame | None, casos: pd.Series | None = None
) -> pd.Series:
    """`casos` (por defecto el valor) por 100.000 habitantes.

    `poblacion` tiene territorio, fecha (1 de enero) y valor.
    """
    if poblacion is None or poblacion.empty:
        return _vacia(grupo)
    pob = poblacion.assign(anio=poblacion["fecha"].dt.year).set_index(["territorio", "anio"])
    claves = pd.MultiIndex.from_arrays([grupo["territorio"], grupo["fecha"].dt.year])
    habitantes = pob["valor"].reindex(claves).to_numpy()
    casos = grupo["valor"] if casos is None else casos
    return casos / habitantes * 100_000


def real(grupo: pd.DataFrame, ipc: pd.Series | None) -> pd.Series:
    """Valor en pesos del último mes disponible del IPC."""
    if ipc is None or ipc.empty:
        return _vacia(grupo)
    ipc = ipc.sort_index()
    indice = grupo["fecha"].map(ipc)
    return grupo["valor"] * ipc.iloc[-1] / indice


def percentil_historico(grupo: pd.DataFrame) -> pd.Series:
    """Posición del valor dentro de toda la historia (0 a 1)."""
    return grupo["valor"].rank(pct=True)


def z(grupo: pd.DataFrame) -> pd.Series:
    """Desviaciones estándar frente al promedio histórico."""
    desviacion = grupo["valor"].std()
    if not desviacion or np.isnan(desviacion):
        return _vacia(grupo)
    return (grupo["valor"] - grupo["valor"].mean()) / desviacion


def transformar(
    df: pd.DataFrame,
    receta: dict,
    ipc: pd.Series | None = None,
    poblacion: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Agrega las 8 columnas de transformación; calcula solo las que pide la receta.

    `ipc`: IPC total mensual indexado por fecha. `poblacion`: proyecciones con territorio,
    fecha y valor (salida de soc_poblacion).
    """
    salida = df.sort_values(["id", "territorio", "fecha"]).reset_index(drop=True)
    for nombre in TRANSFORMACIONES:
        salida[nombre] = np.nan
    pedidas = receta.get("transformaciones") or []
    desconocidas = set(pedidas) - set(TRANSFORMACIONES)
    if desconocidas:
        raise ValueError(f"Transformaciones desconocidas en {receta['id']}: {desconocidas}")
    frecuencia = receta["frecuencia"]
    calculos = {
        "var_anual": lambda g: var_anual(g, frecuencia),
        "var_mensual": lambda g: var_mensual(g, frecuencia),
        "media_movil_3": lambda g: media_movil_3(g, frecuencia),
        "acumulado_12": lambda g: acumulado_12(g, frecuencia),
        "tasa_100k": lambda g: tasa_100k(
            g, poblacion, acumulado_12(g, frecuencia) if "acumulado_12" in pedidas else None
        ),
        "real": lambda g: real(g, ipc),
        "percentil_historico": percentil_historico,
        "z": z,
    }
    for _, indices in salida.groupby(["id", "territorio"]).groups.items():
        grupo = salida.loc[indices]
        for nombre in pedidas:
            salida.loc[indices, nombre] = calculos[nombre](grupo).to_numpy()
    return salida
