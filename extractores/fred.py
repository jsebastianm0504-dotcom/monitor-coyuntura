"""Extractor de FRED (Reserva Federal de St. Louis) vía su descarga CSV pública."""

import io

import pandas as pd

from extractores.comun import armar_salida, descargar

FUENTE = "FRED, Federal Reserve Bank of St. Louis"


def leer(contenido: bytes, receta: dict) -> pd.DataFrame:
    """CSV de FRED (observation_date, <código>) → formato largo. Los vacíos o '.' se descartan."""
    df = pd.read_csv(io.BytesIO(contenido), dtype=str)
    codigo = receta["parametros"]["codigo_serie"]
    datos = pd.DataFrame({"fecha": df["observation_date"], "valor": df[codigo].replace(".", None)})
    return armar_salida(datos, receta, FUENTE)


def extraer(receta: dict) -> pd.DataFrame:
    """Descarga la serie completa. FRED bloquea ráfagas: la pausa la pone `descargar`."""
    p = receta["parametros"]
    return leer(descargar(p["url"], params={"id": p["codigo_serie"]}), receta)
