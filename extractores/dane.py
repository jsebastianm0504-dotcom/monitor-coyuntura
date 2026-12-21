"""Extractor de anexos Excel del DANE.

Los anexos cambian de nombre con cada publicación, así que `extraer` primero lee la página de
la operación y toma el enlace que cumple `patron_enlace`. Cada anexo tiene un formato distinto;
`parametros.formato` dice qué lector usar.
"""

import logging
import re

import pandas as pd

from extractores.comun import (
    TRIMESTRES,
    armar_salida,
    codigo_departamento,
    descargar,
    fila_que_empieza,
    leer_hoja,
    mes_a_numero,
    normalizar,
    resolver_enlace,
)

log = logging.getLogger(__name__)
FUENTE = "DANE"


def _es_anio(v: object) -> bool:
    """'2005', 2005, 2005.0, '2026p', '2025pr', '2026p*' → True."""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return bool(re.fullmatch(r"(19|20)\d{2}\s*(p|pr|r)?\**", str(v).strip()))


def _anio(v: object) -> int:
    return int(str(int(v) if isinstance(v, float) else v).strip()[:4])


def _prefijo(celda: object, etiqueta: str) -> bool:
    return pd.notna(celda) and normalizar(celda).startswith(normalizar(etiqueta))


def _fila_encabezado_anios(df: pd.DataFrame) -> int:
    """Primera fila con un año y, justo debajo, una etiqueta de mes o trimestre."""
    for i in range(len(df) - 1):
        for c in range(1, df.shape[1]):
            v, abajo = df.iat[i, c], df.iat[i + 1, c]
            if _es_anio(v) and pd.notna(abajo):
                if mes_a_numero(abajo) or str(abajo).strip() in TRIMESTRES:
                    return i
    raise LookupError("No se encontró la fila de años del encabezado")


def _filas_objetivo(df: pd.DataFrame, p: dict, desde: int) -> dict[str, int]:
    """Mapea sufijo de ID → índice de fila, buscando desde la fila `desde`."""
    col = p.get("columna_etiqueta", 0)
    cuerpo = df.iloc[desde:]
    if "fila" in p:
        return {"": fila_que_empieza(cuerpo, col, p["fila"])}
    filas = {}
    for sufijo, etiqueta in p["filas"].items():
        coincidencias = [i for i, v in cuerpo[col].items() if _prefijo(v, etiqueta)]
        if not coincidencias:
            raise LookupError(f"No se encontró la fila {etiqueta!r}")
        filas[sufijo] = coincidencias[0]
    return filas


def _ancho(df: pd.DataFrame, p: dict, periodo: str) -> pd.DataFrame:
    """Años en una fila, trimestres o meses en la siguiente, series en filas."""
    h = _fila_encabezado_anios(df)
    anios = df.iloc[h].where(df.iloc[h].map(_es_anio)).ffill()
    etiquetas = df.iloc[h + 1]
    filas = []
    for sufijo, i in _filas_objetivo(df, p, h + 2).items():
        for c in range(1, df.shape[1]):
            if pd.isna(anios[c]) or pd.isna(etiquetas[c]):
                continue
            if periodo == "trimestral":
                mes = TRIMESTRES.get(str(etiquetas[c]).strip())
            else:
                mes = mes_a_numero(etiquetas[c])
            if mes is None:
                continue
            anio = _anio(anios[c])
            explicito = re.findall(r"\b(\d{2})\b", str(etiquetas[c]))
            if explicito:  # trimestre móvil que cruza el año: "Nov 21 - ene 22"
                anio = 2000 + int(explicito[-1])
            fecha = pd.Timestamp(anio, mes, 1)
            filas.append({"sufijo": sufijo, "fecha": fecha, "valor": df.iat[i, c]})
    return pd.DataFrame(filas)


def _meses_por_anios(df: pd.DataFrame) -> pd.DataFrame:
    """Meses en filas y años en columnas (anexo de índices del IPC)."""
    h = fila_que_empieza(df, 0, "Mes")
    filas = []
    for i in range(h + 1, len(df)):
        mes = mes_a_numero(df.iat[i, 0])
        if mes is None or len(normalizar(df.iat[i, 0])) < 4:
            break
        for c in range(1, df.shape[1]):
            if _es_anio(df.iat[h, c]):
                filas.append(
                    {"fecha": pd.Timestamp(_anio(df.iat[h, c]), mes, 1), "valor": df.iat[i, c]}
                )
    return pd.DataFrame(filas)


def _largo_ipi(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Hoja larga del IPI: código, año, mes, descripción, índice."""
    h = fila_que_empieza(df, 0, "División/Clase")
    cuerpo = df.iloc[h + 1 :]
    cuerpo = cuerpo[cuerpo[0].astype(str).str.strip() == p["codigo"]]
    fechas = pd.to_datetime(
        {"year": cuerpo[1].astype(int), "month": cuerpo[2].astype(int), "day": 1}
    )
    return pd.DataFrame({"fecha": fechas.values, "valor": cuerpo[4].values})


def _anio_mes(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Columnas 'Año' y 'Mes' (nombre del mes) y una columna de valor por nombre."""
    h = fila_que_empieza(df, 0, "Año")
    col = next(c for c in df.columns if _prefijo(df.iat[h, c], p["columna"]))
    filas = []
    for i in range(h + 1, len(df)):
        mes = mes_a_numero(df.iat[i, 1])
        if mes is None or not _es_anio(df.iat[i, 0]):
            continue
        filas.append({"fecha": pd.Timestamp(_anio(df.iat[i, 0]), mes, 1), "valor": df.iat[i, col]})
    return pd.DataFrame(filas)


def _largo_fecha(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Fechas en la columna 0 y una o varias columnas de valor ubicadas por su encabezado."""
    h = fila_que_empieza(df, 0, p["encabezado"])
    datos = df.iloc[h + 1 :]
    es_fecha = pd.to_datetime(datos[0], errors="coerce").notna()
    primera = es_fecha.idxmax()
    bloque = df.iloc[h:primera]
    filas = []
    for sufijo, etiqueta in p["columnas"].items():
        col = next(c for c in df.columns if any(_prefijo(v, etiqueta) for v in bloque[c]))
        sel = datos[es_fecha]
        fechas = pd.to_datetime(sel[0]).dt.to_period("M").dt.to_timestamp()
        filas.append(
            pd.DataFrame({"sufijo": sufijo, "fecha": fechas.values, "valor": sel[col].values})
        )
    return pd.concat(filas, ignore_index=True)


def _ancho_anual(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Sectores en filas y años en columnas (con columnas de participación intercaladas)."""
    h = fila_que_empieza(df, 0, p["encabezado"])
    columnas = [c for c in df.columns if c > 0 and _es_anio(df.iat[h, c])]
    filas = []
    for sufijo, i in _filas_objetivo(df, p, h + 1).items():
        for c in columnas:
            filas.append({"sufijo": sufijo, "fecha": pd.Timestamp(_anio(df.iat[h, c]), 1, 1),
                          "valor": df.iat[i, c]})  # fmt: skip
    return pd.DataFrame(filas)


def _licencias(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Área aprobada: año (solo en enero) y mes en columnas 0 y 1; una columna por cobertura."""
    h = fila_que_empieza(df, 0, "Años y meses")
    col = next(
        c
        for c in df.columns
        if c >= 2 and normalizar(df.iat[h + 1, c]) == normalizar(p["columna_cobertura"])
    )
    anios = df[0].where(df[0].map(_es_anio)).ffill()
    filas = []
    for i in range(h + 2, len(df)):
        mes = mes_a_numero(df.iat[i, 1])
        if mes is None or pd.isna(anios[i]):
            continue
        filas.append({"fecha": pd.Timestamp(_anio(anios[i]), mes, 1), "valor": df.iat[i, col]})
    datos = pd.DataFrame(filas)
    datos["valor"] = pd.to_numeric(datos["valor"].replace("-", None), errors="coerce")
    return datos


def _poblacion(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Proyecciones (DP, DPNOM, AÑO, ÁREA, TOTAL): departamentos y total nacional."""
    h = fila_que_empieza(df, 0, "DP")
    cuerpo = df.iloc[h + 2 :]
    cuerpo = cuerpo[cuerpo[3].map(normalizar) == normalizar(p["filtro_area"])]
    dep = pd.DataFrame({
        "territorio": cuerpo[0].astype(str).str.zfill(2).values,
        "fecha": pd.to_datetime(cuerpo[2].astype(int).astype(str) + "-01-01").values,
        "valor": pd.to_numeric(cuerpo[4]).values,
    })  # fmt: skip
    nacional = dep.groupby("fecha", as_index=False)["valor"].sum().assign(territorio="00")
    return pd.concat([dep, nacional], ignore_index=True)


def _territorio(nombre: object) -> str | None:
    """'Nacional' o 'Total Nacional' → '00'; nombre de departamento → código; otro → None."""
    if normalizar(nombre) in {"NACIONAL", "TOTAL NACIONAL"}:
        return "00"
    return codigo_departamento(nombre)


def _territorios_por_anios(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Primera tabla de la hoja: territorios en filas, años en columnas.

    Si cada año tiene subcolumnas (Total, Cabeceras...), se usa `subcolumna`.
    """
    h = next(i for i in range(len(df)) if sum(_es_anio(v) for v in df.iloc[i, 1:]) >= 2)
    anios = df.iloc[h].where(df.iloc[h].map(_es_anio)).ffill()
    columnas = [c for c in df.columns if c > 0 and pd.notna(anios[c])]
    inicio = h + 1
    if "subcolumna" in p:
        columnas = [c for c in columnas if _prefijo(df.iat[h + 1, c], p["subcolumna"])]
        inicio = h + 2
    filas = []
    for i in range(inicio, len(df)):
        nombre = df.iat[i, 0]
        if pd.isna(nombre):
            if filas:
                break
            continue
        territorio = _territorio(nombre)
        if territorio is None:
            continue
        for c in columnas:
            filas.append({"territorio": territorio, "fecha": pd.Timestamp(_anio(anios[c]), 1, 1),
                          "valor": df.iat[i, c]})  # fmt: skip
    return pd.DataFrame(filas)


def _pib_departamental(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Bloques por departamento ('Antioquia: valor agregado...'); se toma la fila del PIB."""
    filas = []
    territorio, anios = None, {}
    for i in range(len(df)):
        celda = df.iat[i, 0]
        if pd.notna(celda) and ":" in str(celda) and "VALOR AGREGADO" in normalizar(celda):
            territorio = codigo_departamento(str(celda).split(":")[0])
            anios = {}
            continue
        if not anios and _es_anio(df.iat[i, 3]):
            for c in range(3, df.shape[1]):
                if not _es_anio(df.iat[i, c]):
                    break
                anios[c] = _anio(df.iat[i, c])
            continue
        if territorio and anios and _prefijo(df.iat[i, 2], p["fila"]):
            for c, anio in anios.items():
                filas.append({"territorio": territorio, "fecha": pd.Timestamp(anio, 1, 1),
                              "valor": df.iat[i, c]})  # fmt: skip
            territorio = None
    return pd.DataFrame(filas)


def _emmet(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Hoja larga: departamento, año, mes, clase industrial ('Total') y columnas de índices."""
    h = fila_que_empieza(df, 0, "DEPARTAMENTO")
    col = next(c for c in df.columns if _prefijo(df.iat[h, c], p["columna"]))
    cuerpo = df.iloc[h + 1 :]
    cuerpo = cuerpo[cuerpo[3].map(normalizar) == "TOTAL"]
    filas = []
    for _, fila in cuerpo.iterrows():
        territorio = codigo_departamento(fila[0])
        if territorio and str(fila[1]).strip().isdigit():
            fecha = pd.Timestamp(int(fila[1]), int(fila[2]), 1)
            filas.append({"territorio": territorio, "fecha": fecha, "valor": fila[col]})
    return pd.DataFrame(filas)


def _emc_departamentos(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Un bloque de columnas por departamento; la primera columna de cada bloque es el total."""
    h = fila_que_empieza(df, 0, "Año")
    grupos = {
        c: codigo_departamento(df.iat[h - 1, c]) for c in df.columns if pd.notna(df.iat[h - 1, c])
    }
    anios = df[0].where(df[0].map(_es_anio)).ffill()
    filas = []
    for i in range(h + 1, len(df)):
        mes = mes_a_numero(df.iat[i, 1])
        if mes is None or pd.isna(anios[i]):
            continue
        fecha = pd.Timestamp(_anio(anios[i]), mes, 1)
        for c, territorio in grupos.items():
            if territorio:
                filas.append({"territorio": territorio, "fecha": fecha, "valor": df.iat[i, c]})
    return pd.DataFrame(filas)


def _ecsc(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Tabla 'Tasas' del Cuadro 1: un dato nacional por archivo (año de referencia)."""
    h = fila_que_empieza(df, 0, "Tasas")
    i = fila_que_empieza(df.iloc[h:], 0, p["fila"])
    return pd.DataFrame([{"fecha": pd.Timestamp(_anio(df.iat[h, 1]), 1, 1), "valor": df.iat[i, 1]}])


LECTORES = {
    "ancho_trimestral": lambda df, p: _ancho(df, p, "trimestral"),
    "ancho_mensual": lambda df, p: _ancho(df, p, "mensual"),
    "meses_por_anios": lambda df, p: _meses_por_anios(df),
    "largo_ipi": _largo_ipi,
    "anio_mes": _anio_mes,
    "largo_fecha": _largo_fecha,
    "ancho_anual": _ancho_anual,
    "licencias": _licencias,
    "poblacion": _poblacion,
    "territorios_por_anios": _territorios_por_anios,
    "pib_departamental": _pib_departamental,
    "emmet": _emmet,
    "emc_departamentos": _emc_departamentos,
    "ecsc": _ecsc,
}


def leer(contenido: bytes, receta: dict) -> pd.DataFrame:
    """Lee un anexo ya descargado y lo convierte al formato largo del contrato."""
    p = receta["parametros"]
    formato = p.get("formato")
    if formato not in LECTORES:
        raise NotImplementedError(f"{receta['id']}: lector '{formato}' pendiente")
    datos = LECTORES[formato](leer_hoja(contenido, p["hoja"]), p)
    if "sufijo" in datos:
        datos["id"] = [receta["id"] + (f"_{s}" if s else "") for s in datos.pop("sufijo")]
    return armar_salida(datos, receta, FUENTE)


def extraer(receta: dict) -> pd.DataFrame:
    """Resuelve el enlace vigente de cada anexo, lo descarga y lo lee.

    Si `patron_enlace` es una lista (p. ej. archivo nacional y departamental), se leen todos y,
    ante fechas repetidas, manda el primero de la lista.
    """
    p = receta["parametros"]
    if p.get("url"):
        return leer(descargar(p["url"]), receta)
    patrones = p["patron_enlace"] if isinstance(p["patron_enlace"], list) else [p["patron_enlace"]]
    partes = []
    for patron in patrones:
        url = resolver_enlace(p["pagina"], patron=patron)
        log.info("%s: anexo %s", receta["id"], url)
        partes.append(leer(descargar(url), receta))
    datos = pd.concat(partes, ignore_index=True)
    return datos.drop_duplicates(["fecha", "id", "territorio"], keep="first").reset_index(drop=True)
