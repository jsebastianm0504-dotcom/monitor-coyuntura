"""Extractor de la DIAN: recaudo mensual por tipo de impuesto (ZIP con un Excel)."""

import io
import logging
import zipfile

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
FUENTE = "DIAN"
COLUMNA_TOTAL = "TOTAL (A+B+C)"


def leer(contenido: bytes, receta: dict) -> pd.DataFrame:
    """Toma la columna 'Total (A+B+C)' (recaudo bruto). La hoja cambia de nombre: usa la primera."""
    with zipfile.ZipFile(io.BytesIO(contenido)) as z:
        nombre = next(n for n in z.namelist() if n.lower().endswith(".xlsx"))
        df = leer_hoja(z.read(nombre), 0)
    h = fila_que_empieza(df, 0, "Año")
    col = next(c for c in df.columns if normalizar(df.iat[h, c]) == COLUMNA_TOTAL)
    filas = []
    for i in range(h + 1, len(df)):
        mes = mes_a_numero(df.iat[i, 1])
        if mes and str(df.iat[i, 0]).strip()[:4].isdigit():
            filas.append(
                {"fecha": pd.Timestamp(int(str(df.iat[i, 0])[:4]), mes, 1), "valor": df.iat[i, col]}
            )
    return armar_salida(pd.DataFrame(filas), receta, FUENTE)


def extraer(receta: dict) -> pd.DataFrame:
    """Resuelve el enlace del ZIP vigente y lo lee."""
    p = receta["parametros"]
    return leer(descargar(resolver_enlace(p["pagina"], texto=p["texto_enlace"])), receta)
