"""Comparación entre departamentos de una serie en una fecha."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st  # noqa: E402

import datos  # noqa: E402
import graficos  # noqa: E402
import logica  # noqa: E402

st.set_page_config(page_title="Territorios · Monitor de coyuntura", layout="wide")

MINIMO_DEPARTAMENTOS = 5


def main() -> None:
    st.title("Comparación entre departamentos")
    metadatos = datos.metadatos()
    conteo: dict[str, int] = {}
    for id_serie, territorio in datos.disponibles():
        if len(territorio) == 2 and territorio != "00":
            conteo[id_serie] = conteo.get(id_serie, 0) + 1
    opciones = sorted(
        (metadatos[i] for i, n in conteo.items() if n >= MINIMO_DEPARTAMENTOS and i in metadatos
         and metadatos[i].receta not in logica.FUERA_DE_INICIO),
        key=lambda m: (m.bloque, m.nombre),
    )  # fmt: skip
    if not opciones:
        st.info("No hay series con datos departamentales.")
        return
    c1, c2, c3 = st.columns([2, 1, 1])
    meta = c1.selectbox("Serie", opciones, format_func=lambda m: f"{m.nombre} ({m.bloque})")
    tabla = datos.territorios(meta.id)
    medidas = ["valor"] + [
        m for m in ("tasa_100k", "acumulado_12", "var_anual") if tabla[m].notna().any()
    ]
    predeterminada = "tasa_100k" if "tasa_100k" in medidas else "valor"
    medida = c2.selectbox(
        "Medida", medidas, index=medidas.index(predeterminada),
        format_func=lambda m: logica.NOMBRES_MEDIDA[m],
    )  # fmt: skip
    con_dato = tabla.dropna(subset=[medida])
    fechas = sorted(con_dato["fecha"].unique(), reverse=True)
    fecha = c3.selectbox(
        "Periodo", fechas, format_func=lambda f: logica.periodo(f, meta.frecuencia)
    )
    corte = con_dato[con_dato["fecha"] == fecha]
    ranking, nacional = logica.ranking_territorial(corte, medida, datos.nombres_departamentos())
    figura = graficos.barras_territoriales(
        ranking, nacional, meta, medida, fecha, datos.fecha_corte()
    )
    st.plotly_chart(figura, config={"displaylogo": False, "locale": "es"})
    if medida == "tasa_100k":
        st.caption(
            "Tasa por 100.000 habitantes con las proyecciones de población del DANE; en delitos se "
            "calcula sobre los últimos 12 meses."
        )
    with st.expander("Ver los datos en tabla"):
        st.dataframe(ranking[["departamento", "territorio", medida]], hide_index=True)


main()
