"""Extractor de la Policía Nacional: cuadros de salida mensuales por municipio (2020 en adelante).

Cada cuadro tiene tres filas de encabezado: año, mes y arma o medio. Se toman las columnas
"Total" de cada mes. Las filas traen el código DIVIPOLA en el texto ("05001 - Medellín").
"""

import logging

import pandas as pd

from extractores.comun import (
    armar_salida,
    descargar,
    fila_que_empieza,
    leer_hoja,
    mes_a_numero,
    normalizar,
    resolver_enlace,
)

log = logging.getLogger(__name__)
FUENTE = "Policía Nacional - SIEDCO"


def _columnas_mensuales(df: pd.DataFrame, h: int) -> dict[int, pd.Timestamp]:
    """Columna → primer día del mes, solo para las columnas 'Total' de cada mes."""
    anios = (
        df.iloc[h].astype(str).str.extract(r"^((?:19|20)\d{2})\s*p?r?\*?$", expand=False).ffill()
    )
    meses = df.iloc[h + 1].ffill()
    columnas = {}
    for c in df.columns:
        mes = mes_a_numero(meses[c])
        if pd.notna(anios[c]) and mes and normalizar(df.iat[h + 2, c]) == "TOTAL":
            if not normalizar(meses[c]).startswith("TOTAL"):
                columnas[c] = pd.Timestamp(int(anios[c]), mes, 1)
    return columnas


def leer(contenido: bytes, receta: dict) -> pd.DataFrame:
    """Municipios (5 dígitos), departamentos (suma, 2 dígitos) y nacional (fila 'Total')."""
    df = leer_hoja(contenido, receta["parametros"]["hoja"])
    h = fila_que_empieza(df, 0, "Armas / medios")
    columnas = _columnas_mensuales(df, h)
    cuerpo = df.iloc[h + 3 :]
    codigo = cuerpo[1].astype(str).str.extract(r"^(\d{5})\s*-", expand=False)
    municipios = cuerpo[codigo.notna()]
    nacional = cuerpo[cuerpo[0].map(normalizar) == "TOTAL"]
    partes = []
    for c, fecha in columnas.items():
        valores = pd.to_numeric(municipios[c], errors="coerce").fillna(0)
        partes.append(pd.DataFrame({"territorio": codigo[codigo.notna()].values, "fecha": fecha,
                                    "valor": valores.values}))  # fmt: skip
        if not nacional.empty:
            partes.append(pd.DataFrame({"territorio": ["00"], "fecha": [fecha],
                                        "valor": [nacional.iat[0, c]]}))  # fmt: skip
    datos = pd.concat(partes, ignore_index=True)
    # El cuadro trae columnas para todos los meses del año en curso, con ceros en los que aún no
    # se publican: se descartan los meses finales sin ningún caso en el país.
    por_mes = datos.groupby("fecha")["valor"].apply(
        lambda v: pd.to_numeric(v, errors="coerce").sum()
    )
    con_datos = por_mes[por_mes > 0]
    if not con_datos.empty:
        datos = datos[datos["fecha"] <= con_datos.index.max()]
    deptos = datos[datos["territorio"].str.len() == 5].assign(
        territorio=lambda d: d["territorio"].str[:2]
    )
    deptos = deptos.groupby(["territorio", "fecha"], as_index=False)["valor"].sum()
    return armar_salida(pd.concat([datos, deptos], ignore_index=True), receta, FUENTE)


def extraer(receta: dict) -> pd.DataFrame:
    """Resuelve el enlace vigente del cuadro mensual (su sufijo cambia) y lo lee."""
    p = receta["parametros"]
    url = resolver_enlace(p["pagina"], patron=p["patron_enlace"])
    log.info("%s: archivo %s", receta["id"], url)
    return leer(descargar(url), receta)
