"""Una serie en detalle: historia, transformaciones y tabla."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

import datos  # noqa: E402
import graficos  # noqa: E402
import logica  # noqa: E402

st.set_page_config(page_title="Series · Monitor de coyuntura", layout="wide")

RANGOS = {"1 año": 1, "5 años": 5, "10 años": 10, "Todo": None}


def main() -> None:
    st.title("Series")
    metadatos = datos.metadatos()
    nombres = datos.nombres_departamentos()
    disponibles = datos.disponibles()
    bloques = sorted({m.bloque for m in metadatos.values()})
    c1, c2 = st.columns([1, 2])
    bloque = c1.selectbox("Bloque", bloques)
    del_bloque = sorted(
        (m for m in metadatos.values() if m.bloque == bloque), key=lambda m: m.nombre
    )
    meta = c2.selectbox("Serie", del_bloque, format_func=lambda m: m.nombre)
    territorios = sorted(t for i, t in disponibles if i == meta.id and len(t) == 2)
    c3, c4, c5 = st.columns([1, 1, 1])
    territorio = c3.selectbox(
        "Territorio", territorios, format_func=lambda t: nombres.get(t, t),
        index=territorios.index("00") if "00" in territorios else 0,
    )  # fmt: skip
    serie = datos.serie(meta.id, territorio)
    medidas = ["valor"] + [
        m for m in logica.NOMBRES_MEDIDA if m != "valor" and serie[m].notna().any()
    ]
    medida = c4.selectbox("Medida", medidas, format_func=lambda m: logica.NOMBRES_MEDIDA[m])
    rango = c5.segmented_control("Periodo", list(RANGOS), default="10 años") or "Todo"
    visible, desde = serie, None
    if RANGOS[rango] is not None and not serie.empty:
        desde = serie["fecha"].max() - pd.DateOffset(years=RANGOS[rango])
        visible = serie[serie["fecha"] >= desde]
    if visible.dropna(subset=[medida]).empty:
        st.info("No hay datos de esta medida en el periodo elegido.")
        return
    figura = graficos.linea(serie, meta, medida, datos.fecha_corte(), desde)
    st.plotly_chart(figura, theme=None, config=graficos.CONFIG)
    if meta.para_que:
        st.caption(f"Para qué sirve: {meta.para_que}")
    for quiebre in meta.quiebres:
        st.caption(
            f"Quiebre de serie desde {quiebre['fecha']} ({quiebre['tipo']}): {quiebre['nota']}"
        )
    marcadas = visible[visible["alerta"].fillna("") != ""]
    if not marcadas.empty:
        st.caption(
            f"{len(marcadas)} dato(s) marcados por la validación (salto de más de 4 desviaciones "
            "estándar o valor fuera de rango); se muestran tal como los publicó la fuente."
        )
    with st.expander("Ver los datos en tabla"):
        columnas = ["fecha", "valor", *[m for m in medidas if m != "valor"], "alerta"]
        st.dataframe(
            visible[columnas].sort_values("fecha", ascending=False),
            hide_index=True,
            column_config={"fecha": st.column_config.DateColumn("fecha", format="YYYY-MM-DD")},
        )


main()
