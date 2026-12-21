"""Funciones compartidas por los extractores: descarga, enlaces, lectura de Excel y contrato."""

import io
import logging
import re
import time
import unicodedata
import zipfile
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests

log = logging.getLogger(__name__)

COLUMNAS = ["fecha", "id", "territorio", "valor", "unidad", "fuente", "fecha_descarga"]
USER_AGENT = (
    "monitor-coyuntura/0.2 (proyecto académico personal; "
    "https://github.com/jsebastianm0504-dotcom/monitor-coyuntura)"
)
PAUSA_SEG = 3.0

MESES = {
    "ENE": 1, "FEB": 2, "MAR": 3, "ABR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AGO": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DIC": 12,
}  # fmt: skip
TRIMESTRES = {"I": 1, "II": 4, "III": 7, "IV": 10}

_ultima_peticion = 0.0


_CACHE: dict[tuple, bytes] = {}


def descargar(
    url: str, params: dict | None = None, intentos: int = 3, verificar: bool | str = True
) -> bytes:
    """Descarga una URL con User-Agent descriptivo, pausa entre peticiones y reintentos.

    Guarda en memoria lo descargado durante la ejecución: si dos series usan el mismo anexo,
    se pide una sola vez a la fuente.
    """
    clave = (url, tuple(sorted((params or {}).items())))
    if clave not in _CACHE:
        _CACHE[clave] = _descargar_sin_cache(url, params, intentos, verificar)
    return _CACHE[clave]


def _descargar_sin_cache(
    url: str, params: dict | None, intentos: int, verificar: bool | str
) -> bytes:
    """Petición HTTP con pausa mínima entre llamadas y reintentos con espera creciente."""
    global _ultima_peticion
    for intento in range(1, intentos + 1):
        espera = PAUSA_SEG - (time.monotonic() - _ultima_peticion)
        if espera > 0:
            time.sleep(espera)
        _ultima_peticion = time.monotonic()
        try:
            r = requests.get(
                url,
                params=params,
                timeout=120,
                headers={"User-Agent": USER_AGENT},
                verify=verificar,
            )
            r.raise_for_status()
            log.info("Descargado %s (%d bytes)", url, len(r.content))  # sin parámetros: claves
            return r.content
        except requests.RequestException as error:
            motivo = type(error).__name__
            log.warning("Intento %d/%d falló para %s: %s", intento, intentos, url, motivo)
            if intento == intentos:
                raise
            time.sleep(PAUSA_SEG * 5 * intento)  # 15 s, 30 s: los 502 del DANE suelen ser breves
    raise RuntimeError("inalcanzable")


class _Enlaces(HTMLParser):
    """Recolecta (texto, href) de las etiquetas <a> de una página."""

    def __init__(self) -> None:
        super().__init__()
        self.enlaces: list[tuple[str, str]] = []
        self._href: str | None = None
        self._texto: list[str] = []

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._texto = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._texto.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.enlaces.append((" ".join("".join(self._texto).split()), self._href))
            self._href = None


def enlaces_de(html: str, base: str) -> list[tuple[str, str]]:
    """Devuelve (texto, URL absoluta) de todos los enlaces de un HTML."""
    parser = _Enlaces()
    parser.feed(html)
    return [(texto, urljoin(base, href.strip())) for texto, href in parser.enlaces]


def buscar_enlace(html: str, base: str, patron: str | None = None, texto: str | None = None) -> str:
    """Primer enlace cuyo href cumple `patron` (regex) o cuyo texto contiene `texto`."""
    for txt, url in enlaces_de(html, base):
        if patron and re.search(patron, url):
            return url
        if texto and normalizar(texto) in normalizar(txt):
            return url
    raise LookupError(f"No se encontró enlace (patrón={patron!r}, texto={texto!r}) en {base}")


def resolver_enlace(pagina: str, patron: str | None = None, texto: str | None = None) -> str:
    """Descarga `pagina` y devuelve la URL del archivo vigente."""
    html = descargar(pagina).decode("utf-8", errors="replace")
    return buscar_enlace(html, pagina, patron=patron, texto=texto)


def normalizar(texto: object) -> str:
    """Mayúsculas, sin tildes y con espacios simples (para comparar etiquetas)."""
    t = unicodedata.normalize("NFKD", str(texto))
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " ".join(t.upper().split())


def mes_a_numero(texto: object) -> int | None:
    """'Enero', 'ene', 'Ene - mar' (trimestre móvil: toma el último mes) → número de mes."""
    t = normalizar(texto)
    if not t:
        return None
    ultimo = t.split("-")[-1].strip()
    return MESES.get(ultimo[:3])


def slug(texto: object) -> str:
    """Convierte una etiqueta en un sufijo de ID: 'D + E' → 'd_e'."""
    return re.sub(r"[^a-z0-9]+", "_", normalizar(texto).lower()).strip("_")


def _sin_nombres_definidos(contenido: bytes) -> bytes:
    """Quita <definedNames> del xlsx (algunos anexos DANE traen nombres rotos como '#N/A')."""
    salida = io.BytesIO()
    with (
        zipfile.ZipFile(io.BytesIO(contenido)) as zin,
        zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as zout,
    ):
        for item in zin.infolist():
            datos = zin.read(item.filename)
            if item.filename == "xl/workbook.xml":
                datos = re.sub(rb"<definedNames>.*?</definedNames>", b"", datos, flags=re.S)
            zout.writestr(item, datos)
    return salida.getvalue()


def leer_hoja(contenido: bytes, hoja: str | int) -> pd.DataFrame:
    """Lee una hoja sin encabezado (valores crudos).

    Tolera nombres definidos rotos y diferencias de espacios o tildes en el nombre de la hoja.
    """
    try:
        libro = pd.ExcelFile(io.BytesIO(contenido))
    except ValueError as error:
        if "names" not in str(error) and "XML" not in str(error):
            raise
        log.warning("Excel con nombres definidos rotos; se limpian y se reintenta")
        libro = pd.ExcelFile(io.BytesIO(_sin_nombres_definidos(contenido)))
    if isinstance(hoja, str):
        hoja = next((h for h in libro.sheet_names if normalizar(h) == normalizar(hoja)), hoja)
    return pd.read_excel(libro, sheet_name=hoja, header=None, dtype=object)


def fila_que_empieza(df: pd.DataFrame, columna: int, prefijo: str) -> int:
    """Índice de la primera fila cuyo valor en `columna` empieza por `prefijo` (normalizado)."""
    objetivo = normalizar(prefijo)
    for i, v in df[columna].items():
        if pd.notna(v) and normalizar(v).startswith(objetivo):
            return i
    raise LookupError(f"No hay fila que empiece por {prefijo!r} en la columna {columna}")


def armar_salida(
    datos: pd.DataFrame, receta: dict, fuente: str, id_serie: str | None = None
) -> pd.DataFrame:
    """Convierte (fecha, valor[, territorio, id]) al formato largo del contrato."""
    df = datos.copy()
    if "id" not in df:
        df["id"] = id_serie or receta["id"]
    if "territorio" not in df:
        df["territorio"] = "00"
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce").astype(float)
    df["unidad"] = receta["unidad"]
    df["fuente"] = fuente
    df["fecha_descarga"] = pd.Timestamp(datetime.now(UTC).date())
    df = df.dropna(subset=["valor"])
    df = df.sort_values(["id", "territorio", "fecha"]).reset_index(drop=True)
    return df[COLUMNAS]


def validar_contrato(df: pd.DataFrame) -> None:
    """Falla si el DataFrame no cumple el contrato 1 (columnas, tipos, sin vacíos)."""
    if list(df.columns) != COLUMNAS:
        raise ValueError(f"Columnas {list(df.columns)} != {COLUMNAS}")
    if df.empty:
        raise ValueError("El extractor no devolvió filas")
    if not pd.api.types.is_datetime64_any_dtype(df["fecha"]):
        raise ValueError("La columna fecha no es de tipo fecha")
    if not pd.api.types.is_float_dtype(df["valor"]):
        raise ValueError("La columna valor no es float")
    if df[["fecha", "id", "territorio", "valor"]].isna().any().any():
        raise ValueError("Hay vacíos en fecha, id, territorio o valor")
    if not df["territorio"].str.fullmatch(r"\d{2}|\d{5}").all():
        raise ValueError("Hay territorios que no son códigos DIVIPOLA de 2 o 5 dígitos")
    if df.duplicated(["fecha", "id", "territorio"]).any():
        raise ValueError("Hay fechas duplicadas para una misma serie y territorio")


RUTA_DIVIPOLA = Path(__file__).resolve().parents[1] / "catalogo" / "divipola_departamentos.csv"
ALIAS_DEPARTAMENTOS = {"GUAJIRA": "44", "SAN ANDRES": "88", "BOGOTA": "11", "VALLE": "76"}


def codigo_departamento(nombre: object) -> str | None:
    """Nombre de departamento (con o sin tildes, mayúsculas) → código DIVIPOLA de 2 dígitos."""
    tabla = pd.read_csv(RUTA_DIVIPOLA, dtype=str)
    buscado = normalizar(nombre).replace(",", "").replace(".", "")
    for codigo, depto in zip(tabla["codigo"], tabla["departamento"], strict=True):
        if normalizar(depto).replace(",", "").replace(".", "") == buscado:
            return codigo
    for alias, codigo in ALIAS_DEPARTAMENTOS.items():
        if buscado.startswith(alias):
            return codigo
    return None
