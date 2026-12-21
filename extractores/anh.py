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
    campos = cuerpo[cuerpo[4].notna()].copy()
    campos["territorio"] = campos[0].map(codigo_departamento)
    sin_codigo = set(campos.loc[campos["territorio"].isna(), 0])
    if sin_codigo:
        log.warning("ANH %d: sin código DIVIPOLA (solo cuentan en el total): %s", anio, sin_codigo)
    total = cuerpo[cuerpo[0].map(normalizar) == "TOTAL GENERAL"]
    filas = []
    for c, mes in meses.items():
        fecha = pd.Timestamp(anio, mes, 1)
        valores = pd.to_numeric(campos[c], errors="coerce")
        if valores.notna().sum() == 0:
            continue
        nacional = total.iat[0, c] if not total.empty else valores.sum()
        filas.append({"territorio": "00", "fecha": fecha, "valor": nacional})
        por_depto = valores.groupby(campos["territorio"]).sum(min_count=1).dropna()
        filas += [{"territorio": t, "fecha": fecha, "valor": v} for t, v in por_depto.items()]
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
