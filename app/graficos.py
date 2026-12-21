"""Gráficas de Plotly con el estilo del monitor.

Reglas: color fijo por bloque, título con el hallazgo, fuente y fecha de corte visibles,
ejes con unidades, líneas de 2 px, rejilla discreta y una sola escala vertical.
"""

import textwrap

import pandas as pd
import plotly.graph_objects as go

import logica

TEXTO = "#191919"
TEXTO_SECUNDARIO = "#666666"
REJILLA = "#e6e6e6"
FUENTE_LETRA = "Source Sans Pro, Arial, sans-serif"


def partir(texto: str, ancho: int = 80) -> str:
    """Parte un título largo en líneas (Plotly no ajusta el texto solo)."""
    return "<br>".join(textwrap.wrap(texto, ancho)) or texto


def _estilo(fig: go.Figure, titulo: str, pie: str, eje_y: str, alto: int = 440) -> go.Figure:
    titulo = partir(titulo)
    lineas = titulo.count("<br>") + 1
    fig.update_layout(
        title={
            "text": titulo,
            "x": 0,
            "xanchor": "left",
            "font": {"size": 17, "color": TEXTO},
            "subtitle": {"text": pie, "font": {"size": 12, "color": TEXTO_SECUNDARIO}},
        },
        separators=",.",
        font={"family": FUENTE_LETRA, "size": 13, "color": TEXTO_SECUNDARIO},
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        height=alto,
        margin={"l": 10, "r": 20, "t": 80 + 24 * lineas, "b": 40},
        showlegend=False,
        hoverlabel={"bgcolor": "#ffffff", "font": {"color": TEXTO}},
    )
    fig.update_xaxes(showgrid=False, linecolor=REJILLA, ticks="outside", tickcolor=REJILLA)
    fig.update_yaxes(
        title={"text": eje_y, "font": {"size": 12}},
        gridcolor=REJILLA,
        zeroline=False,
        separatethousands=True,
        tickformat=",~f",
    )
    return fig


def pie_de_grafica(meta: logica.Serie, corte: pd.Timestamp | None) -> str:
    """'Fuente: DANE · Datos descargados el 21 de diciembre de 2026'."""
    texto = f"Fuente: {meta.fuente}"
    if corte is not None and not pd.isna(corte):
        texto += f" · Datos descargados el {logica.fecha_larga(corte)}"
    return texto


def eje_y(meta: logica.Serie, medida: str) -> str:
    """Rótulo del eje vertical con la unidad de la medida."""
    if medida == "valor":
        return meta.unidad
    if medida in {"media_movil_3", "acumulado_12", "real"}:
        return f"{logica.NOMBRES_MEDIDA[medida]} ({meta.unidad})"
    return logica.NOMBRES_MEDIDA[medida]


def linea(
    serie: pd.DataFrame, meta: logica.Serie, medida: str, corte: pd.Timestamp | None
) -> go.Figure:
    """Serie de tiempo con su hallazgo como título y los quiebres marcados."""
    datos = serie.dropna(subset=[medida])
    fig = go.Figure(
        go.Scatter(
            x=datos["fecha"],
            y=datos[medida],
            mode="lines" if len(datos) > 1 else "markers",
            line={"color": meta.color, "width": 2},
            marker={"color": meta.color, "size": 9},
            name=meta.nombre,
            hovertemplate="%{x|%d %b %Y}<br><b>%{y:,.2f}</b><extra></extra>",
        )
    )
    if medida in {"var_anual", "var_mensual", "z"}:
        fig.add_hline(y=0, line={"color": TEXTO_SECUNDARIO, "width": 1})
    for quiebre in meta.quiebres:
        fecha = pd.Timestamp(quiebre["fecha"])
        if not datos.empty and datos["fecha"].min() <= fecha <= datos["fecha"].max():
            fig.add_vline(x=fecha, line={"color": TEXTO_SECUNDARIO, "width": 1, "dash": "dot"})
            fig.add_annotation(
                x=fecha, y=1, yref="paper", text=f"Quiebre: {quiebre['tipo']}", showarrow=False,
                xanchor="left", yanchor="top", font={"size": 11, "color": TEXTO_SECUNDARIO},
            )  # fmt: skip
    fig.update_layout(hovermode="x unified")
    titulo = logica.titulo_hallazgo(serie, meta, medida)
    return _estilo(fig, titulo, pie_de_grafica(meta, corte), eje_y(meta, medida))


def barras_territoriales(
    ranking: pd.DataFrame,
    nacional: float | None,
    meta: logica.Serie,
    medida: str,
    fecha: pd.Timestamp,
    corte: pd.Timestamp | None,
) -> go.Figure:
    """Departamentos de mayor a menor, con el total nacional como línea de referencia."""
    fig = go.Figure(
        go.Bar(
            x=ranking[medida],
            y=ranking["departamento"],
            orientation="h",
            marker={
                "color": meta.color,
                "cornerradius": 4,
                "line": {"color": "#ffffff", "width": 1},
            },
            hovertemplate="%{y}<br><b>%{x:,.2f}</b><extra></extra>",
        )
    )
    if nacional is not None:
        fig.add_vline(x=nacional, line={"color": TEXTO, "width": 1, "dash": "dash"})
        fig.add_annotation(
            x=nacional,
            y=0,
            yref="paper",
            text=f"Total nacional: {logica.numero(nacional)}",
            showarrow=False,
            xanchor="left",
            yanchor="bottom",
            xshift=4,
            bgcolor="rgba(255,255,255,0.85)",
            font={"size": 11, "color": TEXTO},
        )  # fmt: skip
    fig.update_yaxes(autorange="reversed", title=None, gridcolor="rgba(0,0,0,0)")
    titulo = logica.titulo_territorial(ranking, nacional, medida, meta, fecha)
    alto = max(420, 22 * len(ranking) + 140)
    fig = _estilo(fig, titulo, pie_de_grafica(meta, corte), "", alto)
    fig.update_xaxes(title={"text": eje_y(meta, medida)}, showgrid=True, gridcolor=REJILLA)
    fig.update_yaxes(title=None, showgrid=False)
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
    etiquetas = [
        f"{p}<br>(en curso)" if en_curso else f"{p}<br>(datos parciales)" if parcial else p
        for p, en_curso, parcial in zip(
            tabla["periodo"], tabla["en_curso"], tabla["parcial"], strict=True
        )
    ]
    incompletos = (tabla["en_curso"] | tabla["parcial"]).tolist()
    fig = go.Figure(
        go.Bar(
            x=etiquetas,
            y=tabla[estadistico],
            marker={
                "color": meta.color,
                "cornerradius": 4,
                "line": {"color": "#ffffff", "width": 1},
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
            textfont={"color": TEXTO, "size": 12},
            hovertemplate="%{x}<br><b>%{text}</b><extra></extra>",
        )
    )
    if (tabla[estadistico].dropna() < 0).any():
        fig.add_hline(y=0, line={"color": TEXTO_SECUNDARIO, "width": 1})
    fig = _estilo(fig, titulo, pie_de_grafica(meta, corte), eje, 460)
    fig.update_xaxes(tickangle=0, automargin=True)
    return fig


def lineas_trayectorias(
    datos: pd.DataFrame, titulo: str, eje: str, meta: logica.Serie, corte: pd.Timestamp | None
) -> go.Figure:
    """Una línea por mandato, alineadas por meses desde la posesión, con su nombre al final."""
    fig = go.Figure()
    for nombre, grupo in datos.groupby("periodo", sort=False):
        color = grupo["color"].iloc[0]
        punteada = bool(grupo["segundo_mandato"].iloc[0])
        fig.add_trace(
            go.Scatter(
                x=grupo["meses"],
                y=grupo["y"],
                mode="lines" if len(grupo) > 1 else "markers",
                name=nombre,
                line={"color": color, "width": 2, "dash": "dot" if punteada else "solid"},
                marker={"color": color, "size": 9},
                customdata=grupo["fecha"],
                hovertemplate=f"{nombre}<br>%{{customdata|%b %Y}}<br><b>%{{y:,.2f}}</b>"
                "<extra></extra>",
            )
        )
    if datos["periodo"].nunique() <= 4:
        for etiqueta in etiquetas_finales(datos):
            fig.add_annotation(**etiqueta)
    fig = _estilo(fig, titulo, pie_de_grafica(meta, corte), eje, 500)
    fig.update_layout(
        showlegend=True,
        legend={"orientation": "h", "y": -0.25, "x": 0, "yanchor": "top", "font": {"size": 11}},
        hovermode="closest",
        margin={"r": 140, "b": 110},
    )
    alcance = datos["meses"].max()
    paso = 1 if alcance <= 12 else 3 if alcance <= 24 else 6
    fig.update_xaxes(title={"text": "meses desde la posesión"}, dtick=paso, showgrid=True,
                     gridcolor=REJILLA)  # fmt: skip
    return fig


def etiquetas_finales(datos: pd.DataFrame, separacion: float = 0.07) -> list[dict]:
    """Nombre de cada línea junto a su último punto, separando los que quedarían encimados.

    `separacion` es la distancia mínima entre etiquetas como fracción del rango vertical.
    """
    finales = datos.groupby("periodo", sort=False).tail(1).sort_values("y")
    rango = (datos["y"].max() - datos["y"].min()) or 1.0
    minimo = separacion * rango
    posiciones: list[float] = []
    for y in finales["y"]:
        posiciones.append(max(y, posiciones[-1] + minimo) if posiciones else y)
    extremo = datos["meses"].max()
    return [
        {
            "x": extremo,
            "y": y,
            "text": fila.periodo,
            "showarrow": False,
            "xanchor": "left",
            "xshift": 8,
            "font": {"size": 11, "color": TEXTO},
        }  # fmt: skip
        for fila, y in zip(finales.itertuples(), posiciones, strict=True)
    ]
