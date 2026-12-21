"""Lógica de la app sin Streamlit: metadatos, formatos, cambios y títulos-hallazgo.

Todo aquí es puro (entra un DataFrame, sale un valor), para poder probarlo con pytest.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]

MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
                "septiembre", "octubre", "noviembre", "diciembre"]  # fmt: skip

# Un color fijo por bloque (paleta categórica validada de la guía de visualización, modo claro).
# Hay 8 tonos y 16 bloques: los bloques que comparten tono nunca aparecen en la misma gráfica.
COLOR_BLOQUE = {
    "Actividad económica": "#257de0",
    "Sectores": "#257de0",
    "Precios": "#f47230",
    "Mercado laboral": "#00b894",
    "Sector externo": "#f2a600",
    "Contexto internacional": "#f2a600",
    "Mercados financieros": "#ee7fac",
    "Expectativas y confianza": "#ee7fac",
    "Social – pobreza y desigualdad": "#008a17",
    "Social – salud": "#008a17",
    "Social – educación": "#008a17",
    "Social – población, vivienda y migración": "#008a17",
    "Fiscal y deuda pública": "#6a4ce2",
    "Financiero y crédito": "#6a4ce2",
    "Seguridad ciudadana": "#ec4647",
    "Conflicto armado y drogas": "#ec4647",
}
COLOR_NEUTRO = "#666666"

# Nombres de las series hijas (sufijo después del id de la receta).
ETIQUETAS_HIJAS = {
    "act_pib_ramas": {
        "a": "Agricultura, ganadería, caza, silvicultura y pesca",
        "b": "Explotación de minas y canteras",
        "c": "Industrias manufactureras",
        "d_e": "Electricidad, gas y agua",
        "f": "Construcción",
        "g_h_i": "Comercio, transporte, alojamiento y comida",
        "j": "Información y comunicaciones",
        "k": "Actividades financieras y de seguros",
        "l": "Actividades inmobiliarias",
        "m_n": "Actividades profesionales y servicios administrativos",
        "o_p_q": "Administración pública, educación y salud",
        "r_s_t": "Actividades artísticas y otros servicios",
    },
    "act_pib_gasto": {
        "consumo_hogares": "Consumo de los hogares",
        "consumo_gobierno": "Consumo del gobierno",
        "fbkf": "Formación bruta de capital fijo",
        "exportaciones": "Exportaciones",
        "importaciones": "Importaciones",
    },
    "ext_importaciones_cuode": {
        "total": "Total",
        "consumo": "Bienes de consumo",
        "intermedios": "Materias primas y productos intermedios",
        "capital": "Bienes de capital y material de construcción",
    },
    "ext_exportaciones_tradicionales": {
        "tradicionales": "Tradicionales",
        "no_tradicionales": "No tradicionales",
    },
}

# Series que no se muestran como tarjeta de inicio (denominadores o auxiliares).
FUERA_DE_INICIO = {"soc_poblacion"}

# Sentido del cambio: 1 si subir es bueno, -1 si es malo; las demás quedan neutrales.
SENTIDO = {
    "act_pib_real": 1, "act_ise": 1, "act_pib_dep": 1, "sec_ipi": 1, "sec_emmet_produccion": 1,
    "sec_emc_ventas": 1, "sec_licencias_area": 1, "lab_ocupacion": 1, "lab_tgp": 1,
    "ext_exportaciones": 1, "fis_recaudo_bruto": 1,
    "lab_desempleo": -1, "lab_desempleo_desest": -1, "lab_informalidad": -1,
    "pre_ipc_total": -1, "pre_ipc_sar": -1, "seg_homicidio": -1, "seg_extorsion": -1,
    "seg_secuestro": -1, "seg_victimizacion": -1, "soc_pobreza_monetaria": -1,
    "soc_pobreza_extrema": -1, "soc_gini": -1, "soc_ipm": -1,
}  # fmt: skip

NOMBRES_MEDIDA = {
    "valor": "Nivel",
    "var_anual": "Variación anual (%)",
    "var_mensual": "Variación mensual (%)",
    "media_movil_3": "Media móvil de 3 periodos",
    "acumulado_12": "Acumulado de 12 meses",
    "tasa_100k": "Tasa por 100.000 habitantes",
    "real": "Pesos constantes (último mes del IPC)",
    "percentil_historico": "Percentil histórico (0 a 1)",
    "z": "Desviaciones estándar frente al promedio",
}

EN_FRASE = {
    "var_anual": "la variación anual",
    "var_mensual": "la variación mensual",
    "media_movil_3": "la media móvil de 3 periodos",
    "acumulado_12": "el acumulado de 12 meses",
    "tasa_100k": "la tasa por 100.000 habitantes",
    "real": "el valor en pesos constantes",
    "percentil_historico": "el percentil histórico",
    "z": "la distancia al promedio (desviaciones estándar)",
}

EXTREMOS = {
    "tasa_100k": ("la tasa más alta", "la más baja"),
    "acumulado_12": ("el mayor acumulado de 12 meses", "el menor"),
    "var_anual": ("la mayor variación anual", "la menor"),
}


@dataclass
class Serie:
    """Metadatos de una serie para mostrar."""

    id: str
    receta: str
    nombre: str
    bloque: str
    unidad: str
    frecuencia: str
    fuente: str
    para_que: str
    transformaciones: list[str]
    quiebres: list[dict]

    @property
    def color(self) -> str:
        return COLOR_BLOQUE.get(self.bloque, COLOR_NEUTRO)


# --- Metadatos ---------------------------------------------------------------------------------


def cargar_recetas(ruta: Path = RAIZ / "config" / "series.yaml") -> dict[str, dict]:
    """Recetas por id."""
    with open(ruta, encoding="utf-8") as archivo:
        return {r["id"]: r for r in yaml.safe_load(archivo)["series"]}


def cargar_catalogo(ruta: Path = RAIZ / "catalogo" / "indicadores.csv") -> pd.DataFrame:
    """Catálogo con la columna catalogo_fila (fila del CSV contando el encabezado como 1)."""
    catalogo = pd.read_csv(ruta, encoding="utf-8-sig")
    return catalogo.assign(catalogo_fila=catalogo.index + 2)


def nombre_serie(id_serie: str, receta: dict) -> str:
    """Nombre legible; las series hijas llevan el nombre de su componente."""
    if id_serie == receta["id"]:
        return receta["nombre"]
    sufijo = id_serie.removeprefix(receta["id"] + "_")
    etiqueta = ETIQUETAS_HIJAS.get(receta["id"], {}).get(sufijo, sufijo.replace("_", " "))
    return f"{receta['nombre']}: {etiqueta}"


def construir_metadatos(
    pares: pd.DataFrame, recetas: dict[str, dict], catalogo: pd.DataFrame
) -> dict[str, Serie]:
    """Metadatos por id de serie. `pares` tiene columnas receta, id y fuente."""
    por_fila = catalogo.set_index("catalogo_fila")
    series = {}
    for fila in pares.drop_duplicates("id").itertuples():
        receta = recetas.get(fila.receta)
        if receta is None:
            continue
        cat = (
            por_fila.loc[receta["catalogo_fila"]]
            if receta["catalogo_fila"] in por_fila.index
            else None
        )
        series[fila.id] = Serie(
            id=fila.id,
            receta=fila.receta,
            nombre=nombre_serie(fila.id, receta),
            bloque=str(cat["Bloque"]) if cat is not None else "Otros",
            unidad=receta["unidad"],
            frecuencia=receta["frecuencia"],
            fuente=fila.fuente,
            para_que=str(cat["Para qué sirve"]) if cat is not None else "",
            transformaciones=list(receta.get("transformaciones") or []),
            quiebres=list(receta.get("quiebres") or []),
        )
    return series


# --- Formatos ----------------------------------------------------------------------------------


def numero(valor: float, decimales: int | None = None) -> str:
    """Número con formato colombiano: punto de miles y coma decimal."""
    if valor is None or pd.isna(valor):
        return "—"
    if decimales is None:
        absoluto = abs(valor)
        decimales = 0 if absoluto >= 1000 else 1 if absoluto >= 10 else 2
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "§").replace(".", ",").replace("§", ".")


def es_porcentaje(unidad: str) -> bool:
    return unidad.startswith("porcentaje")


UNIDADES_ENTERAS = {"casos", "personas"}


def decimales_de(unidad: str) -> int | None:
    """Decimales según la unidad: tasas en % con 2, conteos sin decimales, Gini con 3."""
    if es_porcentaje(unidad):
        return 2
    if unidad in UNIDADES_ENTERAS:
        return 0
    if unidad.startswith("índice 0"):
        return 3
    return None


def con_unidad(valor: float, unidad: str) -> str:
    """Valor con su unidad (los porcentajes llevan el signo %; el Gini va sin unidad)."""
    texto = numero(valor, decimales_de(unidad))
    if es_porcentaje(unidad):
        return f"{texto} %"
    if not unidad or unidad.startswith("índice 0"):
        return texto
    return f"{texto} {unidad}"


def periodo(fecha: pd.Timestamp, frecuencia: str) -> str:
    """Etiqueta del periodo: '21 dic 2026', 'nov 2026', '2026-T3' o '2025'."""
    if frecuencia == "anual":
        return f"{fecha.year}"
    if frecuencia == "trimestral":
        return f"{fecha.year}-T{(fecha.month - 1) // 3 + 1}"
    if frecuencia == "mensual":
        return f"{MESES_CORTOS[fecha.month - 1]} {fecha.year}"
    return f"{fecha.day} {MESES_CORTOS[fecha.month - 1]} {fecha.year}"


def fecha_larga(fecha: pd.Timestamp) -> str:
    return f"{fecha.day} de {MESES_LARGOS[fecha.month - 1]} de {fecha.year}"


# --- Cálculos sobre una serie ------------------------------------------------------------------


def valor_hace_un_anio(serie: pd.DataFrame, frecuencia: str, columna: str = "valor") -> float:
    """Valor de un año antes del último dato (en diarias, el último de hasta 10 días antes)."""
    serie = serie.dropna(subset=[columna]).sort_values("fecha")
    if serie.empty:
        return float("nan")
    objetivo = serie["fecha"].iloc[-1] - pd.DateOffset(years=1)
    if frecuencia in {"mensual", "trimestral", "anual"}:
        previo = serie.loc[serie["fecha"] == objetivo, columna]
    else:
        ventana = serie[
            (serie["fecha"] <= objetivo) & (serie["fecha"] > objetivo - pd.Timedelta(days=10))
        ]
        previo = ventana[columna].tail(1)
    return float(previo.iloc[0]) if not previo.empty else float("nan")


def medida_principal(meta: Serie) -> str:
    """Columna que resume mejor la serie: la variación anual para índices y PIB, si no el nivel."""
    if "var_anual" in meta.transformaciones and (
        meta.unidad.startswith("índice (") or "encadenados" in meta.unidad
    ):
        return "var_anual"
    return "valor"


def tendencia(serie: pd.DataFrame, medida: str, frecuencia: str, puntos: int = 24) -> list[float]:
    """Últimos `puntos` periodos para la minigráfica; las diarias se resumen en fin de mes."""
    datos = serie.dropna(subset=[medida]).set_index("fecha")[medida].sort_index()
    if frecuencia in {"diaria", "semanal"}:
        datos = datos.resample("ME").last().dropna()
    return datos.tail(puntos).round(4).tolist()


@dataclass
class Resumen:
    """Lo que muestra una tarjeta."""

    titulo: str
    etiqueta: str  # qué mide el número grande (unidad o "variación anual")
    valor: str
    cambio: str | None
    sentido: str  # "normal" | "inverse" | "off" (colores de st.metric)
    fecha: pd.Timestamp
    descripcion: str


def resumir(serie: pd.DataFrame, meta: Serie) -> Resumen | None:
    """Último dato y su cambio frente a un año antes."""
    medida = medida_principal(meta)
    datos = serie.dropna(subset=[medida]).sort_values("fecha")
    if datos.empty:
        return None
    ultimo = datos.iloc[-1]
    actual = ultimo[medida]
    anterior = valor_hace_un_anio(datos, meta.frecuencia, medida)
    cambio = None
    if medida == "var_anual":
        etiqueta, valor = "variación anual", f"{numero(actual, 1)} %"
        if not pd.isna(anterior):
            cambio = f"{numero(actual - anterior, 1)} pp en un año"
    elif es_porcentaje(meta.unidad) or meta.unidad.startswith("índice 0"):
        etiqueta = "índice de 0 a 1" if meta.unidad.startswith("índice 0") else meta.unidad
        valor = con_unidad(actual, meta.unidad)
        if not pd.isna(anterior):
            sufijo = " pp" if es_porcentaje(meta.unidad) else ""
            cambio = f"{numero(actual - anterior, decimales_de(meta.unidad))}{sufijo} en un año"
    else:
        etiqueta, valor = meta.unidad, numero(actual, decimales_de(meta.unidad))
        if not pd.isna(anterior) and anterior != 0:
            if (datos[medida] > 0).all():
                cambio = f"{numero((actual / anterior - 1) * 100, 1)} % en un año"
            else:
                cambio = f"{numero(actual - anterior, decimales_de(meta.unidad))} en un año"
    if cambio and not cambio.startswith("-"):
        cambio = "+" + cambio
    sentido = {1: "normal", -1: "inverse"}.get(SENTIDO.get(meta.receta, 0), "off")
    descripcion = f"{periodo(ultimo['fecha'], meta.frecuencia)} · {meta.fuente}"
    return Resumen(meta.nombre, etiqueta, valor, cambio, sentido, ultimo["fecha"], descripcion)


def _texto_medida(valor: float, medida: str, unidad: str) -> str:
    if medida in {"var_anual", "var_mensual"}:
        return f"{numero(valor, 1)} %"
    if medida in {"valor", "media_movil_3", "acumulado_12", "real"}:
        return con_unidad(valor, unidad)
    return numero(valor)


def titulo_hallazgo(serie: pd.DataFrame, meta: Serie, medida: str = "valor") -> str:
    """Frase con el hallazgo del último dato, calculada a partir de los datos.

    Ej.: 'IPC total: la variación anual subió a 6,6 % en nov 2026, la más alta desde jul 2024'.
    Se compara con el último valor distinto (las series diarias repiten el dato en festivos).
    """
    datos = serie.dropna(subset=[medida]).sort_values("fecha")
    sujeto = meta.nombre if medida == "valor" else f"{meta.nombre}: {EN_FRASE[medida]}"
    if datos.empty:
        return f"{sujeto}: sin datos"
    ultimo = datos.iloc[-1]
    texto_valor = _texto_medida(ultimo[medida], medida, meta.unidad)
    cuando = periodo(ultimo["fecha"], meta.frecuencia)
    distintos = datos[datos[medida] != ultimo[medida]]
    if distintos.empty:
        return f"{sujeto}: {texto_valor} en {cuando}"
    previo = distintos.iloc[-1]
    if previo["fecha"] != datos["fecha"].iloc[-2]:
        desde = datos.loc[datos["fecha"] > previo["fecha"], "fecha"].iloc[0]
        return f"{sujeto} se mantiene en {texto_valor} desde {periodo(desde, meta.frecuencia)}"
    mayor = ultimo[medida] > previo[medida]
    frase = f"{sujeto} {'subió' if mayor else 'bajó'} a {texto_valor} en {cuando}"
    return frase + contexto_historico(datos, medida, mayor, meta.frecuencia)


def contexto_historico(datos: pd.DataFrame, medida: str, mayor: bool, frecuencia: str) -> str:
    """', el nivel más alto desde …' si el dato supera al menos un año de historia."""
    ultimo = datos.iloc[-1]
    historia = datos.iloc[:-1]
    superan = (
        historia[historia[medida] >= ultimo[medida]]
        if mayor
        else historia[historia[medida] <= ultimo[medida]]
    )
    palabra = "alto" if mayor else "bajo"
    # "el más alto": se refiere al dato; vale para nivel, tasa o variación
    if superan.empty:
        desde = periodo(datos["fecha"].iloc[0], frecuencia)
        return f", el más {palabra} de la serie (desde {desde})"
    referencia = superan["fecha"].iloc[-1]
    if ultimo["fecha"] - referencia >= pd.Timedelta(days=365):
        return f", el más {palabra} desde {periodo(referencia, frecuencia)}"
    return ""


def tarjetas_inicio(metadatos: dict[str, Serie], disponibles: set[tuple[str, str]]) -> list[Serie]:
    """Series de la portada: una por receta (la serie con su mismo id) con total nacional."""
    elegidas = [
        m
        for m in metadatos.values()
        if m.id == m.receta and m.receta not in FUERA_DE_INICIO and (m.id, "00") in disponibles
    ]
    orden_bloques = list(COLOR_BLOQUE)
    return sorted(
        elegidas,
        key=lambda m: (
            orden_bloques.index(m.bloque) if m.bloque in orden_bloques else 99,
            m.id,
        ),
    )


def ranking_territorial(
    corte: pd.DataFrame, medida: str, nombres: dict[str, str]
) -> tuple[pd.DataFrame, float | None]:
    """Departamentos ordenados de mayor a menor y el valor nacional (si existe)."""
    nacional = corte.loc[corte["territorio"] == "00", medida]
    deps = corte[(corte["territorio"].str.len() == 2) & (corte["territorio"] != "00")]
    deps = deps.dropna(subset=[medida]).assign(
        departamento=lambda d: d["territorio"].map(nombres).fillna(d["territorio"])
    )
    deps = deps.sort_values(medida, ascending=False).reset_index(drop=True)
    return deps, (float(nacional.iloc[0]) if not nacional.empty else None)


def titulo_territorial(
    ranking: pd.DataFrame, nacional: float | None, medida: str, meta: Serie, fecha: pd.Timestamp
) -> str:
    """'Guaviare tiene la tasa por 100.000 habitantes más alta (…); el total nacional es …'."""
    if ranking.empty:
        return f"{meta.nombre}: sin datos departamentales"
    unidad = meta.unidad if medida == "valor" else ""
    primero, ultimo = ranking.iloc[0], ranking.iloc[-1]
    alto, bajo = EXTREMOS.get(medida, ("el valor más alto", "el más bajo"))
    empatados = int((ranking[medida] == ultimo[medida]).sum())
    if empatados > 1:
        quien_bajo = f"{empatados} departamentos comparten el más bajo"
    else:
        quien_bajo = f"{ultimo['departamento']} {bajo}"
    texto = (
        f"{primero['departamento']} registra {alto} "
        f"({con_unidad(primero[medida], unidad).strip()}) y {quien_bajo} "
        f"({con_unidad(ultimo[medida], unidad).strip()}) en {periodo(fecha, meta.frecuencia)}"
    )
    if nacional is not None:
        texto += f"; el total nacional es {con_unidad(nacional, unidad).strip()}"
    return texto
