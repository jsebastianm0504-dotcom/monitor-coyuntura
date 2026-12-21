"""Extractor del Banco de la República: API SDMX oficial y servicio interno del portal (suameca)."""

import io
import json
import logging
import tempfile
from pathlib import Path

import certifi
import pandas as pd

from extractores.comun import armar_salida, descargar

log = logging.getLogger(__name__)
FUENTE = "Banco de la República"
ZONA = "America/Bogota"
INTERMEDIO = Path(__file__).resolve().parents[1] / "certs" / "suameca_intermedio.pem"


def _verificacion_suameca() -> bool | str:
    """El servidor de suameca no envía su certificado intermedio (GeoTrust EV RSA CA G2).

    Si el repositorio lo tiene en certs/, se arma un paquete certifi + intermedio para validar
    la conexión sin desactivar TLS.
    """
    if not INTERMEDIO.exists():
        return True
    paquete = Path(tempfile.gettempdir()) / "coyuntura_ca_suameca.pem"
    paquete.write_bytes(Path(certifi.where()).read_bytes() + b"\n" + INTERMEDIO.read_bytes())
    return str(paquete)


def leer_sdmx(contenido: bytes, receta: dict) -> pd.DataFrame:
    """CSV SDMX de BanRep → formato largo. Filtra por frecuencia y, si aplica, por medida."""
    p = receta["parametros"]
    df = pd.read_csv(io.BytesIO(contenido), dtype=str)
    df = df[df["FREQ"] == p.get("frecuencia_sdmx", "D")]
    if "medida" in p:
        df = df[df["MEASURE"] == p["medida"]]
    datos = pd.DataFrame({"fecha": df["TIME_PERIOD"], "valor": df["OBS_VALUE"]})
    return armar_salida(datos, receta, FUENTE)


def leer_suameca(contenido: bytes, receta: dict) -> pd.DataFrame:
    """JSON del portal: `data` trae pares [epoch en ms, valor] con fecha de fin de periodo."""
    serie = json.loads(contenido)[0]
    pares = pd.DataFrame(serie["data"], columns=["epoch", "valor"])
    fin = (
        pd.to_datetime(pares["epoch"], unit="ms", utc=True).dt.tz_convert(ZONA).dt.tz_localize(None)
    )
    meses = {"trimestral": 3, "mensual": 1, "anual": 12}[receta["frecuencia"]]
    inicio = fin.dt.to_period("M").dt.to_timestamp() - pd.offsets.MonthBegin(meses - 1)
    return armar_salida(pd.DataFrame({"fecha": inicio, "valor": pares["valor"]}), receta, FUENTE)


def extraer(receta: dict) -> pd.DataFrame:
    """Descarga la serie completa según el tipo de extractor de la receta."""
    p = receta["parametros"]
    if receta["extractor"] == "banrep_sdmx":
        consulta = {"dimensionAtObservation": "TIME_PERIOD", "detail": "full", "format": "csv"}
        return leer_sdmx(descargar(p["url"], params=consulta), receta)
    if receta["extractor"] == "banrep_suameca":
        consulta = {"idSerie": p["id_serie"], "tipoDato": 0}
        contenido = descargar(p["url"], params=consulta, verificar=_verificacion_suameca())
        return leer_suameca(contenido, receta)
    raise ValueError(f"Extractor no soportado por banrep.py: {receta['extractor']}")
