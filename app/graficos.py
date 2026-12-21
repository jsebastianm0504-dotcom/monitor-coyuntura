"""Gráficas de Plotly con estilo editorial (a la manera de The Economist y el Financial Times).

Reglas de la casa:
- Título en negrita con el hallazgo; debajo, en gris, qué se mide y en qué unidad.
- Línea de acento y etiqueta roja arriba a la izquierda; fondo blanco.
- Solo líneas guía horizontales, finas; números del eje vertical a la derecha, sin título de eje
  (la unidad va en el subtítulo); eje horizontal con línea base oscura y marcas cortas.
- Fechas en español (meses abreviados) y números con punto de miles y coma decimal.
- Fuente y fecha de descarga abajo a la izquierda, en letra pequeña.
- Color fijo por bloque; líneas de 2 px; una sola escala vertical.
"""

import math
import re
import textwrap

import pandas as pd
import plotly.graph_objects as go

import logica

TINTA = "#0c0c0c"
GRIS_TEXTO = "#595959"
GRIS_EJE = "#757575"
REJILLA = "#d9d9d9"
ACENTO = "#e3120b"
FUENTE_LETRA = "Source Sans Pro, Helvetica Neue, Arial, sans-serif"
CONFIG = {
    "displaylogo": False,
    "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d"],
    "toImageButtonOptions": {"format": "png", "scale": 2},
}

ALTO_TITULO = 26  # px por línea de título
ALTO_SUBTITULO = 22
ARRIBA_BASE = 44  # acento, respiro y espacio entre subtítulo y gráfica
ABAJO_BASE = 74  # marcas del eje x (hasta dos líneas) + fuente


def partir(texto: str, ancho: int = 85) -> str:
    """Parte un título largo en líneas (Plotly no ajusta el texto solo)."""
    return "<br>".join(textwrap.wrap(texto, ancho)) or texto


def pie_de_grafica(meta: logica.Serie, corte: pd.Timestamp | None) -> str:
    """'Fuente: DANE. Datos descargados el 21 de diciembre de 2026'."""
    texto = f"Fuente: {meta.fuente}"
    if corte is not None and not pd.isna(corte):
        texto += f". Datos descargados el {logica.fecha_larga(corte)}"
    return texto


def eje_y(meta: logica.Serie, medida: str) -> str:
    """Qué mide el eje vertical y en qué unidad (va en el subtítulo)."""
    unidad = meta.unidad
    if logica.es_porcentaje(unidad):
        unidad = "%" if unidad == "porcentaje" else "%" + unidad.removeprefix("porcentaje")
    if medida == "valor":
        return unidad[:1].upper() + unidad[1:]
    nombre = logica.NOMBRES_MEDIDA[medida].replace(" (%)", "")
    if medida in {"var_anual", "var_mensual"}:
        return f"{nombre}, %"
    if medida in {"media_movil_3", "acumulado_12", "real"}:
        return f"{nombre}, {unidad}"
    return nombre


def escala_bonita(minimo: float, maximo: float, marcas: int = 5) -> tuple[float, float, float]:
    """Rango y paso "redondos" (1, 2, 2,5 o 5 por potencia de 10) que contienen los datos.

    Como en la prensa económica: la primera y la última línea guía quedan por fuera de los datos.
    """
    if math.isnan(minimo) or math.isnan(maximo):
        return 0.0, 1.0, 0.2
    amplitud = maximo - minimo or abs(maximo) or 1.0
    bruto = amplitud / marcas
    magnitud = 10 ** math.floor(math.log10(bruto))
    paso = next(m * magnitud for m in (1, 2, 2.5, 5, 10) if m * magnitud >= bruto)
    inicio = math.floor(minimo / paso) * paso
    fin = math.ceil(maximo / paso) * paso
    if minimo >= 0 > inicio:
        inicio = 0.0
    return inicio, fin, paso


def _aplicar_escala(fig: go.Figure, valores: pd.Series) -> None:
    inicio, fin, paso = escala_bonita(float(valores.min()), float(valores.max()))
    margen = paso * 0.02  # para que Plotly dibuje también las líneas guía de los extremos
    fig.update_yaxes(range=[inicio - margen, fin + margen], tick0=inicio, dtick=paso)
    # Plotly no siempre dibuja la línea guía del extremo superior; se agrega a mano.
    fig.add_hline(y=fin, line={"color": REJILLA, "width": 1}, layer="below")


def _subtitulo_y_eje(subtitulo: str) -> str:
    return subtitulo[:1].upper() + subtitulo[1:]


def ticks_de_fecha(inicio: pd.Timestamp, fin: pd.Timestamp) -> dict:
    """Marcas del eje de fechas en español: años si el rango es largo, meses si es corto."""
    anios = (fin - inicio).days / 365.25
    if anios > 12:
        return {"tickformat": "%Y", "dtick": "M60" if anios > 30 else "M24"}
    if anios > 3:
        return {"tickformat": "%Y", "dtick": "M12"}
    paso = 3 if anios > 1 else 1
    primero = pd.Timestamp(year=inicio.year, month=inicio.month, day=1)
    marcas = [m for m in pd.date_range(primero, fin, freq="MS") if (m.month - 1) % paso == 0]
    textos = [
        f"{logica.MESES_CORTOS[m.month - 1]}<br>{m.year}" if m.month == 1 or i == 0
        else logica.MESES_CORTOS[m.month - 1]
        for i, m in enumerate(marcas)
    ]  # fmt: skip
    return {"tickmode": "array", "tickvals": marcas, "ticktext": textos}


def _estilo(
    fig: go.Figure,
    titulo: str,
    subtitulo: str,
    pie: str,
    alto: int = 460,
    extra_arriba: int = 0,
    extra_abajo: int = 0,
    izquierda: int = 22,
) -> go.Figure:
    """Aplica el estilo editorial: título, subtítulo, acento, fuente, rejilla y márgenes.

    Título, subtítulo, acento y fuente se dibujan como anotaciones y formas en píxeles fijos
    (convertidos a coordenadas del área de la gráfica), para que no se encimen. Todo arranca
    a 8 px del borde izquierdo de la figura, aunque el área de la gráfica empiece más adentro
    (`izquierda` es el margen izquierdo en píxeles).
    """
    corrimiento = 8 - izquierda  # de la esquina del área de la gráfica al borde de la figura
    titulo = partir(titulo)
    lineas = titulo.count("<br>") + 1
    arriba = ARRIBA_BASE + ALTO_TITULO * lineas + ALTO_SUBTITULO + extra_arriba
    abajo = ABAJO_BASE + extra_abajo
    area = alto - arriba - abajo

    def desde_arriba(px: float) -> float:
        """Coordenada vertical (papel) a `px` píxeles del borde superior de la figura."""
        return 1 + (arriba - px) / area

    fig.update_layout(
        height=alto,
        margin={"l": izquierda, "r": 56, "t": arriba, "b": abajo, "autoexpand": False},
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font={"family": FUENTE_LETRA, "size": 13, "color": GRIS_EJE},
        separators=",.",
        showlegend=False,
        hoverlabel={"bgcolor": "#ffffff", "bordercolor": REJILLA, "font": {"color": TINTA}},
        meta={"titulo": titulo, "subtitulo": subtitulo, "pie": pie},
    )
    comunes = {"xref": "paper", "yref": "paper", "x": 0, "xanchor": "left", "showarrow": False,
               "align": "left", "xshift": corrimiento}  # fmt: skip
    fig.add_annotation(
        text=f"<b>{titulo}</b>", y=desde_arriba(14), yanchor="top",
        font={"size": 18, "color": TINTA}, name="titulo", **comunes,
    )  # fmt: skip
    fig.add_annotation(
        text=subtitulo, y=desde_arriba(14 + ALTO_TITULO * lineas + 4), yanchor="top",
        font={"size": 14, "color": GRIS_TEXTO}, name="subtitulo", **comunes,
    )  # fmt: skip
    fig.add_annotation(
        text=pie, y=-(abajo - 6) / area, yanchor="bottom",
        font={"size": 11, "color": GRIS_EJE}, name="fuente", **comunes,
    )  # fmt: skip
    # Línea de acento a todo lo ancho y etiqueta roja, arriba a la izquierda.
    acento = {"yref": "paper", "y0": desde_arriba(1), "y1": desde_arriba(1),
              "line": {"color": ACENTO, "width": 1.5}}  # fmt: skip
    fig.add_shape(type="line", xref="paper", x0=0, x1=1, **acento)
    fig.add_shape(type="line", xref="paper", xsizemode="pixel", xanchor=0, x0=corrimiento, x1=0,
                  **acento)  # fmt: skip
    fig.add_shape(
        type="rect", xref="paper", xsizemode="pixel", xanchor=0, x0=corrimiento,
        x1=corrimiento + 36, yref="paper", y0=desde_arriba(8), y1=desde_arriba(1),
        fillcolor=ACENTO, line={"width": 0},
    )  # fmt: skip
    fig.update_yaxes(
        side="right",
        showgrid=True,
        gridcolor=REJILLA,
        gridwidth=1,
        zeroline=False,
        showline=False,
        ticks="",
        tickformat=",~f",
        separatethousands=True,
        title=None,
        nticks=7,
        ticklabelposition="outside top",  # número sobre su línea guía, como en la prensa
        tickfont={"size": 12, "color": GRIS_EJE},
    )
    fig.update_xaxes(
        showgrid=False,
        showline=True,
        linecolor=TINTA,
        linewidth=1,
        ticks="outside",
        ticklen=4,
        tickcolor=TINTA,
        tickfont={"size": 12, "color": GRIS_EJE},
        ticklabeloverflow="allow",
        zeroline=False,
        title=None,
    )
    return fig


def linea(
    serie: pd.DataFrame,
    meta: logica.Serie,
    medida: str,
    corte: pd.Timestamp | None,
    desde: pd.Timestamp | None = None,
) -> go.Figure:
    """Serie de tiempo desde `desde`, con los quiebres marcados.

    El título-hallazgo se calcula con toda la historia (no solo con el tramo visible).
    """
    datos = serie.dropna(subset=[medida])
    if desde is not None:
        datos = datos[datos["fecha"] >= desde]
    fechas_texto = [logica.periodo(f, meta.frecuencia) for f in datos["fecha"]]
    fig = go.Figure(
        go.Scatter(
            x=datos["fecha"],
            y=datos[medida],
            mode="lines" if len(datos) > 1 else "markers",
            line={"color": meta.color, "width": 2},
            marker={"color": meta.color, "size": 9},
            customdata=fechas_texto,
            hovertemplate="%{customdata}<br><b>%{y:,.2f}</b><extra></extra>",
        )
    )
    if not datos.empty and datos[medida].min() < 0 < datos[medida].max():
        fig.add_hline(y=0, line={"color": TINTA, "width": 1})
    for quiebre in meta.quiebres:
        fecha = pd.Timestamp(quiebre["fecha"])
        if not datos.empty and datos["fecha"].min() <= fecha <= datos["fecha"].max():
            fig.add_vline(x=fecha, line={"color": GRIS_EJE, "width": 1, "dash": "dot"})
            fig.add_annotation(
                x=fecha, y=1, yref="paper", text=f"Quiebre: {quiebre['tipo']}", showarrow=False,
                xanchor="left", yanchor="top", xshift=4,
                font={"size": 11, "color": GRIS_TEXTO},
            )  # fmt: skip
    titulo = logica.titulo_hallazgo(serie, meta, medida)
    fig = _estilo(fig, titulo, eje_y(meta, medida), pie_de_grafica(meta, corte))
    fig.update_layout(hovermode="closest")
    if not datos.empty:
        fig.update_xaxes(**ticks_de_fecha(datos["fecha"].min(), datos["fecha"].max()))
        _aplicar_escala(fig, datos[medida])
    return fig


def barras_territoriales(
    ranking: pd.DataFrame,
    nacional: float | None,
    meta: logica.Serie,
    medida: str,
    fecha: pd.Timestamp,
    corte: pd.Timestamp | None,
) -> go.Figure:
    """Departamentos de mayor a menor, con el total nacional como línea de referencia.

    Como en la prensa económica: barras horizontales, escala arriba y líneas guía verticales.
    """
    fig = go.Figure(
        go.Bar(
            x=ranking[medida],
            y=ranking["departamento"],
            orientation="h",
            marker={"color": meta.color, "cornerradius": 3, "line": {"width": 0}},
            width=0.7,
            hovertemplate="%{y}<br><b>%{x:,.2f}</b><extra></extra>",
        )
    )
    if nacional is not None:
        fig.add_vline(x=nacional, line={"color": TINTA, "width": 1, "dash": "dash"})
        fig.add_annotation(
            x=nacional, y=0, yref="paper", text=f"Total nacional: {logica.numero(nacional)}",
            showarrow=False, xanchor="left", yanchor="bottom", xshift=4,
            bgcolor="rgba(255,255,255,0.9)", font={"size": 11, "color": TINTA},
        )  # fmt: skip
    titulo = logica.titulo_territorial(ranking, nacional, medida, meta, fecha)
    subtitulo = f"{eje_y(meta, medida)}, {logica.periodo(fecha, meta.frecuencia)}"
    alto = max(440, 22 * len(ranking) + 190)
    largo = int(ranking["departamento"].str.len().max()) if not ranking.empty else 10
    izquierda = 16 + round(6.6 * largo)  # espacio para los nombres, en píxeles
    fig = _estilo(
        fig, titulo, subtitulo, pie_de_grafica(meta, corte), alto, extra_arriba=24,
        izquierda=izquierda,
    )  # fmt: skip
    fig.update_yaxes(
        side="left", autorange="reversed", showgrid=False, automargin=False, nticks=0,
        tickmode="linear", dtick=1, tickfont={"size": 12, "color": TINTA},
    )  # fmt: skip
    fig.update_yaxes(ticklabelposition="outside")
    fig.update_xaxes(
        side="top", showgrid=True, gridcolor=REJILLA, showline=False, ticks="",
        tickformat=",~f", rangemode="tozero",
    )  # fmt: skip
    fig.update_layout(margin={"r": 28}, bargap=0.25)
    return fig


def barras_periodos(
    tabla: pd.DataFrame,
    estadistico: str,
    titulo: str,
    eje: str,
    meta: logica.Serie,
    corte: pd.Timestamp | None,
    texto_valor,
) -> go.Figure:
    """Una barra por periodo, en orden cronológico; los periodos en curso o con datos
    parciales van rayados."""
    nombres = [re.sub(r" (\d{4}-\d{4})$", r"<br>\1", p) for p in tabla["periodo"]]
    etiquetas = [
        f"{p}<br>(en curso)" if en_curso else f"{p}<br>(datos parciales)" if parcial else p
        for p, en_curso, parcial in zip(nombres, tabla["en_curso"], tabla["parcial"], strict=True)
    ]
    incompletos = (tabla["en_curso"] | tabla["parcial"]).tolist()
    fig = go.Figure(
        go.Bar(
            x=etiquetas,
            y=tabla[estadistico],
            width=0.62,
            marker={
                "color": meta.color,
                "cornerradius": 3,
                "line": {"width": 0},
                "pattern": {
                    "shape": ["/" if c else "" for c in incompletos],
                    "fgcolor": "#ffffff",
                    "fillmode": "overlay",
                    "solidity": 0.35,
                },
            },
            text=[texto_valor(v) for v in tabla[estadistico]],
            textposition="outside",
            cliponaxis=False,
            textfont={"color": TINTA, "size": 12},
            hovertemplate="%{x}<br><b>%{text}</b><extra></extra>",
        )
    )
    fig.add_hline(y=0, line={"color": TINTA, "width": 1})
    fig = _estilo(
        fig, titulo, _subtitulo_y_eje(eje), pie_de_grafica(meta, corte), 500, extra_abajo=34
    )
    fig.update_xaxes(tickangle=0, automargin=True, showline=False, ticks="",
                     tickfont={"size": 12, "color": TINTA})  # fmt: skip
    valores = pd.concat([tabla[estadistico].dropna(), pd.Series([0.0])])
    _aplicar_escala(fig, valores)
    return fig


def etiquetas_finales(datos: pd.DataFrame, separacion: float = 0.07) -> list[dict]:
    """Nombre de cada línea junto a su último punto, separando los que quedarían encimados.

    `separacion` es la distancia mínima entre etiquetas como fracción del rango vertical.
    """
    finales = datos.groupby("periodo", sort=False).tail(1)
    # Solo las líneas que llegan cerca del final: una etiqueta en medio taparía otras líneas
    # (las demás se identifican por la leyenda).
    finales = finales[finales["meses"] >= 0.75 * datos["meses"].max()].sort_values("y")
    rango = (datos["y"].max() - datos["y"].min()) or 1.0
    minimo = separacion * rango
    posiciones: list[float] = []
    for y in finales["y"]:
        posiciones.append(max(y, posiciones[-1] + minimo) if posiciones else y)
    return [
        {
            "x": fila.meses,
            "y": y,
            "text": f"<b>{fila.periodo}</b>",
            "showarrow": False,
            "xanchor": "left",
            "xshift": 6,
            "bgcolor": "rgba(255,255,255,0.85)",
            "font": {"size": 11, "color": getattr(fila, "color", TINTA)},
        }  # fmt: skip
        for fila, y in zip(finales.itertuples(), posiciones, strict=True)
    ]


def lineas_trayectorias(
    datos: pd.DataFrame, titulo: str, eje: str, meta: logica.Serie, corte: pd.Timestamp | None
) -> go.Figure:
    """Una línea por mandato, alineadas por meses desde la posesión.

    Leyenda arriba, bajo el subtítulo, y el nombre de cada mandato al final de su línea.
    """
    fig = go.Figure()
    for nombre, grupo in datos.groupby("periodo", sort=False):
        color = grupo["color"].iloc[0]
        punteada = bool(grupo["segundo_mandato"].iloc[0])
        fechas_texto = [logica.periodo(f, "mensual") for f in grupo["fecha"]]
        fig.add_trace(
            go.Scatter(
                x=grupo["meses"],
                y=grupo["y"],
                mode="lines" if len(grupo) > 1 else "markers",
                name=nombre,
                line={"color": color, "width": 2, "dash": "dot" if punteada else "solid"},
                marker={"color": color, "size": 8},
                customdata=fechas_texto,
                hovertemplate=f"{nombre}<br>%{{customdata}}<br><b>%{{y:,.2f}}</b><extra></extra>",
            )
        )
    if datos["periodo"].nunique() <= 4:
        for etiqueta in etiquetas_finales(datos):
            fig.add_annotation(**etiqueta)
    if datos["y"].min() < 0 < datos["y"].max():
        fig.add_hline(y=0, line={"color": TINTA, "width": 1})
    fig = _estilo(
        fig, titulo, _subtitulo_y_eje(eje), pie_de_grafica(meta, corte), 520,
        extra_arriba=26, extra_abajo=22, izquierda=48,
    )  # fmt: skip
    _aplicar_escala(fig, datos["y"])
    alcance = datos["meses"].max()
    paso = 1 if alcance <= 12 else 3 if alcance <= 24 else 6
    fig.update_layout(
        showlegend=True,
        legend={
            "orientation": "h", "x": 0, "xanchor": "left", "y": 1.0, "yanchor": "bottom",
            "font": {"size": 12, "color": TINTA}, "itemwidth": 40,
        },
        hovermode="closest",
        margin={"r": 150},
    )  # fmt: skip
    fig.update_yaxes(side="left")
    fig.update_xaxes(
        dtick=paso, title={"text": "Meses desde la posesión", "font": {"size": 12}},
        range=[0, max(alcance, 1) * 1.02],
    )  # fmt: skip
    return fig
