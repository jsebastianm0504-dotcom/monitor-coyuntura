"""Extractor de FRED (Reserva Federal de St. Louis).

Con la variable de entorno FRED_API_KEY usa la API oficial
(https://api.stlouisfed.org/fred/series/observations); sin ella, la descarga CSV pública,
que FRED bloquea (403) desde servidores como los de GitHub Actions.
"""

import io
import json
import os

import pandas as pd

from extractores.comun import armar_salida, descargar

FUENTE = "FRED, Federal Reserve Bank of St. Louis"
API = "https://api.stlouisfed.org/fred/series/observations"


def leer(contenido: bytes, receta: dict) -> pd.DataFrame:
    """CSV de FRED (observation_date, <código>) → formato largo. Los vacíos o '.' se descartan."""
    df = pd.read_csv(io.BytesIO(contenido), dtype=str)
    codigo = receta["parametros"]["codigo_serie"]
    datos = pd.DataFrame({"fecha": df["observation_date"], "valor": df[codigo].replace(".", None)})
    return armar_salida(datos, receta, FUENTE)


def leer_api(contenido: bytes, receta: dict) -> pd.DataFrame:
    """JSON de la API (observations: date, value) → formato largo. Valores no numéricos fuera."""
    obs = pd.DataFrame(json.loads(contenido)["observations"])
    return armar_salida(pd.DataFrame({"fecha": obs["date"], "valor": obs["value"]}), receta, FUENTE)


def extraer(receta: dict) -> pd.DataFrame:
    """Descarga la serie completa; prefiere la API si hay clave."""
    p = receta["parametros"]
    clave = os.environ.get("FRED_API_KEY")
    if clave:
        consulta = {"series_id": p["codigo_serie"], "api_key": clave, "file_type": "json"}
        return leer_api(descargar(API, params=consulta), receta)
    return leer(descargar(p["url"], params={"id": p["codigo_serie"]}), receta)
