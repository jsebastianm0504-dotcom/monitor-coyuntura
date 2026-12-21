"""Estado de cada fuente en la última actualización."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st  # noqa: E402

import datos  # noqa: E402
import logica  # noqa: E402

st.set_page_config(page_title="Estado de fuentes · Monitor de coyuntura", layout="wide")

RESULTADOS = {
    "error_sin_datos": "Falló, sin datos",
    "error_conserva": "Falló, dato anterior",
    "aviso": "Con aviso",
    "manual_vacia": "Manual sin llenar",
    "ok": "Al día",
}
AYUDA = {
    "error_sin_datos": "La fuente falló y todavía no hay ningún dato guardado.",
    "error_conserva": "La fuente falló; la app muestra el último dato bueno.",
    "aviso": "Descarga aceptada con saltos recientes o valores fuera de rango.",
    "manual_vacia": "La plantilla de data/manual/ no tiene datos todavía.",
    "ok": "Descarga aceptada sin observaciones.",
}
COLUMNAS_TABLA = [
    "nombre",
    "resultado",
    "ultimo_dato",
    "ultima_descarga_exitosa",
    "detalle",
    "receta",
    "filas",
    "fuente",
]
ICONOS = {
    "ok": "✅",
    "aviso": "⚠️",
    "error_conserva": "❌",
    "error_sin_datos": "❌",
    "manual_vacia": "✍️",
}


def main() -> None:
    st.title("Estado de fuentes")
    estado = datos.estado_fuentes()
    if estado.empty:
        st.info("Todavía no hay una actualización registrada.")
        return
    intento = estado["ultimo_intento"].max()
    st.caption(
        f"Última actualización registrada: {logica.fecha_larga(intento)}. El estado se guarda "
        "cuando cambia algún dato o el resultado de alguna fuente."
    )
    columnas = st.columns(len(RESULTADOS))
    conteo = estado["resultado"].value_counts()
    for columna, (clave, texto) in zip(columnas, RESULTADOS.items(), strict=True):
        columna.metric(
            f"{ICONOS[clave]} {texto}", int(conteo.get(clave, 0)), border=True, help=AYUDA[clave]
        )
    tabla = estado.assign(
        resultado=estado["resultado"].map(lambda r: f"{ICONOS.get(r, '')} {RESULTADOS.get(r, r)}"),
        detalle=estado["ultimo_error"].where(
            estado["ultimo_error"].fillna("") != "", estado["avisos"]
        ),
    )
    orden = estado["resultado"].map({clave: i for i, clave in enumerate(RESULTADOS)}).fillna(99)
    tabla = tabla.assign(_orden=orden).sort_values(["_orden", "receta"])
    st.dataframe(
        tabla[COLUMNAS_TABLA],  # fmt: skip
        hide_index=True,
        height=36 * (len(tabla) + 1) + 4,
        column_config={
            "nombre": "Serie",
            "receta": "ID",
            "resultado": "Resultado",
            "ultimo_dato": st.column_config.DateColumn("Último dato", format="YYYY-MM-DD"),
            "ultima_descarga_exitosa": st.column_config.DatetimeColumn(
                "Última descarga exitosa", format="YYYY-MM-DD HH:mm"
            ),
            "filas": st.column_config.NumberColumn("Filas", format="%d"),
            "fuente": "Extractor",
            "detalle": st.column_config.TextColumn("Error o aviso", width="large"),
        },
    )
    st.caption(
        "Las recetas en estado «pendiente» (sin fuente automática verificada) no aparecen aquí; "
        "la lista está en config/series.yaml y docs/verificacion_fuentes.md."
    )


main()
