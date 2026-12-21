"""Extractor de la ANH: producción fiscalizada de crudo por campo (un Excel por año)."""

import logging
from datetime import date

import pandas as pd

from extractores.comun import (
    armar_salida,
    buscar_enlace,
    codigo_departamento,
    descargar,
    fila_que_empieza,
    leer_hoja,
    mes_a_numero,
    normalizar,
)

log = logging.getLogger(__name__)
FUENTE = "Agencia Nacional de Hidrocarburos (ANH)"
PRIMER_ANIO = 2013


def leer(contenido: bytes, receta: dict, anio: int) -> pd.DataFrame:
    """Suma los campos por departamento. El total nacional sale de la fila 'Total General'."""
    try:
        df = leer_hoja(contenido, receta["parametros"]["hoja"])
    except ValueError:  # los archivos de años anteriores nombran distinto la hoja
        log.info("ANH %d: hoja %r no existe, se usa la primera", anio, receta["parametros"]["hoja"])
        df = leer_hoja(contenido, 0)
    h = fila_que_empieza(df, 0, "Departamento")
    meses = {
        c: mes_a_numero(df.iat[h, c]) for c in df.columns if c >= 5 and mes_a_numero(df.iat[h, c])
    }
    cuerpo = df.iloc[h + 1 :]
    filas = []
    total = cuerpo[cuerpo[0].map(normalizar) == "TOTAL GENERAL"]
    for c, mes in meses.items():
        if not total.empty and pd.notna(total.iat[0, c]):
            filas.append(
                {"territorio": "00", "fecha": pd.Timestamp(anio, mes, 1), "valor": total.iat[0, c]}
            )
    campos = cuerpo[cuerpo[4].notna()]
    sin_codigo = set()
    for nombre, grupo in campos.groupby(0):
        codigo = codigo_departamento(nombre)
        if codigo is None:
            sin_codigo.add(nombre)
            continue
        for c, mes in meses.items():
            valores = pd.to_numeric(grupo[c], errors="coerce")
            if valores.notna().any():
                filas.append(
                    {
                        "territorio": codigo,
                        "fecha": pd.Timestamp(anio, mes, 1),
                        "valor": valores.sum(),
                    }
                )
    if sin_codigo:
        log.warning(
            "ANH %d: departamentos sin código DIVIPOLA (solo cuentan en el total): %s",
            anio,
            sin_codigo,
        )
    return armar_salida(pd.DataFrame(filas), receta, FUENTE)


def extraer(receta: dict) -> pd.DataFrame:
    """Descarga todos los años publicados y los une (cada descarga reemplaza la serie completa)."""
    p = receta["parametros"]
    html = descargar(p["pagina"]).decode("utf-8", errors="replace")
    partes = []
    for anio in range(PRIMER_ANIO, date.today().year + 1):
        try:
            url = buscar_enlace(html, p["pagina"], patron=p["patron_enlace"].format(anio=anio))
        except LookupError:
            log.warning("ANH: no hay archivo para %d", anio)
            continue
        try:
            partes.append(leer(descargar(url), receta, anio))
        except (LookupError, ValueError) as error:
            log.warning("ANH %d: no se pudo leer %s (%s)", anio, url, error)
    if not partes:
        raise LookupError("ANH: no se pudo leer ningún archivo anual")
    return pd.concat(partes, ignore_index=True)
