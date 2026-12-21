"""Comparaciones por gobierno y por periodos (lógica pura, sin Streamlit).

Cada dato se asigna al periodo que contiene el punto medio de su periodo de referencia: así un
año cuenta para el gobierno que estuvo más meses en él (2022 → Duque) y agosto de 2022 cuenta
para el gobierno que se posesionó el día 7.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from logica import RAIZ, numero, periodo

# Un color fijo por presidente (paleta categórica validada, orden fijo). El segundo mandato de
# un presidente reelegido usa el mismo color con línea punteada.
COLORES_PRESIDENTE = {
    "César Gaviria": "#257de0",
    "Ernesto Samper": "#f47230",
    "Andrés Pastrana": "#00b894",
    "Álvaro Uribe": "#f2a600",
    "Juan Manuel Santos": "#ee7fac",
    "Iván Duque": "#008a17",
    "Gustavo Petro": "#6a4ce2",
    "Abelardo de la Espriella": "#ec4647",
}
COLOR_PERSONALIZADO = "#666666"
DIAS_POR_MES = 365.25 / 12
MITAD_DEL_PERIODO = {"mensual": 14, "trimestral": 45, "anual": 182}
# Holgura para decidir si la serie cubre todo el periodo (un periodo de la serie, en días).
HOLGURA = {"mensual": 31, "trimestral": 92, "anual": 366}

ESTADISTICOS = {
    "promedio": "Promedio",
    "cambio": "Cambio en el periodo (último − primer dato)",
    "final": "Último dato del periodo",
}


@dataclass
class Periodo:
    """Ventana de comparación: un mandato, un tramo de él o un rango elegido."""

    etiqueta: str
    inicio: pd.Timestamp
    fin: pd.Timestamp  # exclusivo
    color: str = COLOR_PERSONALIZADO
    en_curso: bool = False
    presidente: str = ""
    segundo_mandato: bool = False


def cargar_gobiernos(ruta: Path = RAIZ / "config" / "gobiernos.yaml") -> pd.DataFrame:
    """Mandatos presidenciales con inicio, fin (NaT si está en curso) y etiqueta."""
    with open(ruta, encoding="utf-8") as archivo:
        tabla = pd.DataFrame(yaml.safe_load(archivo)["gobiernos"])
    tabla["inicio"] = pd.to_datetime(tabla["inicio"])
    tabla["fin"] = pd.to_datetime(tabla["fin"])
    tabla["segundo_mandato"] = tabla["presidente"].duplicated()
    apellido = (
        tabla["presidente"]
        .str.split()
        .str[-1]
        .where(~tabla["presidente"].str.contains(" de la "), "De la Espriella")
    )
    tabla["etiqueta"] = apellido + " " + tabla["mandato"].astype(str)
    return tabla.reset_index(drop=True)


def unir_reelecciones(gobiernos: pd.DataFrame) -> pd.DataFrame:
    """Un solo periodo por presidente (Uribe 2002-2010, Santos 2010-2018)."""
    filas = []
    for _, grupo in gobiernos.groupby("presidente", sort=False):
        primero, ultimo = grupo.iloc[0], grupo.iloc[-1]
        mandato = f"{primero['mandato'].split('-')[0]}-{ultimo['mandato'].split('-')[1]}"
        filas.append({
            **primero.to_dict(), "fin": ultimo["fin"], "mandato": mandato,
            "etiqueta": primero["etiqueta"].rsplit(" ", 1)[0] + " " + mandato,
            "segundo_mandato": False,
        })  # fmt: skip
    return pd.DataFrame(filas)


def punto_medio(fechas: pd.Series, frecuencia: str) -> pd.Series:
    """Punto medio del periodo de referencia de cada dato."""
    return fechas + pd.Timedelta(days=MITAD_DEL_PERIODO.get(frecuencia, 0))


def periodos_de_mandato(gobiernos: pd.DataFrame, hoy: pd.Timestamp) -> list[Periodo]:
    """Mandatos completos; el que está en curso termina hoy."""
    return [
        Periodo(
            etiqueta=g.etiqueta,
            inicio=g.inicio,
            fin=g.fin if not pd.isna(g.fin) else hoy,
            color=COLORES_PRESIDENTE.get(g.presidente, COLOR_PERSONALIZADO),
            en_curso=pd.isna(g.fin),
            presidente=g.presidente,
            segundo_mandato=bool(g.segundo_mandato),
        )  # fmt: skip
        for g in gobiernos.itertuples()
    ]


def periodos_primeros_meses(
    gobiernos: pd.DataFrame, meses: int, hoy: pd.Timestamp
) -> list[Periodo]:
    """Los primeros `meses` meses de cada mandato (para comparar tramos de igual duración)."""
    periodos = []
    for p in periodos_de_mandato(gobiernos, hoy):
        fin = p.inicio + pd.DateOffset(months=meses)
        incompleto = fin > hoy
        periodos.append(
            Periodo(
                p.etiqueta,
                p.inicio,
                min(fin, hoy) if incompleto else fin,
                p.color,
                incompleto,
                p.presidente,
                p.segundo_mandato,
            )  # fmt: skip
        )
    return periodos


def dias_del_actual(gobiernos: pd.DataFrame, corte: pd.Timestamp) -> int:
    """Días desde la posesión del gobierno en curso hasta la fecha de corte (incluida)."""
    actual = gobiernos[gobiernos["fin"].isna()]
    if actual.empty:
        return 0
    return max(1, (corte.normalize() - actual["inicio"].iloc[0]).days + 1)


def periodos_mismos_dias(gobiernos: pd.DataFrame, dias: int) -> list[Periodo]:
    """Los primeros `dias` días de cada mandato, contados desde el día de la posesión.

    El gobierno en curso queda completo por construcción (su ventana termina en la fecha de
    corte), así que ninguna barra se marca "en curso".
    """
    periodos = []
    for g in gobiernos.itertuples():
        fin = g.inicio + pd.Timedelta(days=dias)
        if not pd.isna(g.fin):
            fin = min(fin, g.fin)
        periodos.append(
            Periodo(
                g.etiqueta,
                g.inicio,
                fin,
                COLORES_PRESIDENTE.get(g.presidente, COLOR_PERSONALIZADO),
                False,
                g.presidente,
                bool(g.segundo_mandato),
            )  # fmt: skip
        )
    return periodos


def periodos_personalizados(rangos: list[tuple[pd.Timestamp, pd.Timestamp]]) -> list[Periodo]:
    """Rangos elegidos por el usuario (fin incluido)."""
    periodos = []
    for inicio, fin in rangos:
        inicio, fin = pd.Timestamp(inicio), pd.Timestamp(fin)
        etiqueta = f"{periodo(inicio, 'mensual')} a {periodo(fin, 'mensual')}"
        periodos.append(Periodo(etiqueta, inicio, fin + pd.Timedelta(days=1)))
    return periodos


def datos_del_periodo(
    serie: pd.DataFrame, medida: str, p: Periodo, frecuencia: str
) -> pd.DataFrame:
    """Filas cuyo punto medio cae en [inicio, fin)."""
    datos = serie.dropna(subset=[medida])
    medio = punto_medio(datos["fecha"], frecuencia)
    return datos[(medio >= p.inicio) & (medio < p.fin)].sort_values("fecha")


def resumen_periodos(
    serie: pd.DataFrame, medida: str, periodos: list[Periodo], frecuencia: str
) -> pd.DataFrame:
    """Promedio, cambio y último dato de cada periodo con al menos un dato."""
    filas = []
    for p in periodos:
        datos = datos_del_periodo(serie, medida, p, frecuencia)
        if datos.empty:
            continue
        valores = datos[medida]
        holgura = pd.Timedelta(days=HOLGURA.get(frecuencia, 10))
        medios = punto_medio(datos["fecha"], frecuencia)
        parcial = medios.iloc[0] - p.inicio > holgura or (
            not p.en_curso and p.fin - medios.iloc[-1] > holgura
        )
        filas.append({
            "periodo": p.etiqueta, "presidente": p.presidente, "color": p.color,
            "en_curso": p.en_curso, "parcial": bool(parcial), "promedio": valores.mean(),
            "cambio": valores.iloc[-1] - valores.iloc[0] if len(valores) > 1 else np.nan,
            "final": valores.iloc[-1], "datos": len(valores),
            "desde": datos["fecha"].iloc[0], "hasta": datos["fecha"].iloc[-1],
        })  # fmt: skip
    return pd.DataFrame(filas)


def trayectorias(
    serie: pd.DataFrame,
    medida: str,
    periodos: list[Periodo],
    frecuencia: str,
    desde_la_posesion: bool = False,
) -> pd.DataFrame:
    """Cada mandato alineado por meses desde la posesión (columna `meses`).

    Con `desde_la_posesion`, `y` es el cambio frente al primer dato del mandato.
    """
    partes = []
    for p in periodos:
        datos = datos_del_periodo(serie, medida, p, frecuencia)
        if datos.empty:
            continue
        meses = (punto_medio(datos["fecha"], frecuencia) - p.inicio).dt.days / DIAS_POR_MES
        y = datos[medida] - datos[medida].iloc[0] if desde_la_posesion else datos[medida]
        partes.append(pd.DataFrame({
            "periodo": p.etiqueta, "meses": meses.round(2).to_numpy(), "y": y.to_numpy(),
            "fecha": datos["fecha"].to_numpy(), "color": p.color,
            "segundo_mandato": p.segundo_mandato,
        }))  # fmt: skip
    if not partes:
        return pd.DataFrame(columns=["periodo", "meses", "y", "fecha", "color", "segundo_mandato"])
    return pd.concat(partes, ignore_index=True)


def meses_con_datos_del_actual(
    serie: pd.DataFrame, medida: str, gobiernos: pd.DataFrame, frecuencia: str
) -> int:
    """Meses entre la posesión del gobierno en curso y su último dato (mínimo 1)."""
    actual = gobiernos[gobiernos["fin"].isna()]
    if actual.empty:
        return 12
    inicio = actual["inicio"].iloc[0]
    datos = serie.dropna(subset=[medida])
    medio = punto_medio(datos["fecha"], frecuencia)
    recientes = medio[medio >= inicio]
    if recientes.empty:
        return 1
    return max(1, int(np.ceil((recientes.max() - inicio).days / DIAS_POR_MES)))


def titulo_periodos(tabla: pd.DataFrame, estadistico: str, texto_valor) -> str:
    """'el promedio más alto fue en X (…) y el más bajo en Y (…)'. Sin juicio de valor.

    Si hay al menos dos periodos completos, los extremos se buscan solo entre ellos: un periodo
    en curso o con datos parciales no es comparable.
    """
    validos = tabla.dropna(subset=[estadistico])
    if validos.empty:
        return "sin datos para comparar en estos periodos"
    completos = validos[~(validos["en_curso"] | validos["parcial"])]
    aclaracion = ""
    if len(completos) >= 2 and len(completos) < len(validos):
        validos, aclaracion = completos, " entre los periodos completos"
    elif len(completos) < len(validos):
        # No hay dos periodos completos para ordenar: se listan los valores sin compararlos.
        partes = [
            f"{f['periodo']}{'' if f.name in completos.index else ' (incompleto)'}, "
            f"{texto_valor(f[estadistico])}"
            for _, f in validos.iterrows()
        ]
        return "; ".join(partes) + " (no hay dos periodos completos para ordenarlos)"
    alto = validos.loc[validos[estadistico].idxmax()]
    bajo = validos.loc[validos[estadistico].idxmin()]
    nombre = {"promedio": "el promedio", "cambio": "el cambio", "final": "el último dato"}[
        estadistico
    ]
    if len(validos) == 1:
        return f"{nombre} en {alto['periodo']}: {texto_valor(alto[estadistico])}"
    return (
        f"{nombre} más alto{aclaracion} fue en {alto['periodo']} "
        f"({texto_valor(alto[estadistico])}) "
        f"y el más bajo en {bajo['periodo']} ({texto_valor(bajo[estadistico])})"
    )


def formato_cobertura(fila: pd.Series, frecuencia: str) -> str:
    """'ago 2022 – jul 2026 (48 datos)'."""
    return (
        f"{periodo(fila['desde'], frecuencia)} – {periodo(fila['hasta'], frecuencia)} "
        f"({numero(fila['datos'], 0)} datos)"
    )
