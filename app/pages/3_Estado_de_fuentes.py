"""Estado de cada fuente en la última actualización."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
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


TIPOS_ALERTA = {
    "proceso": "Falla la mayoría de las fuentes",
    "sin_datos": "Fuente sin datos",
    "fuente_caida": "Fuente caída varios días",
    "fallo_reciente": "Fallo aislado",
    "desactualizada": "Serie desactualizada",
    "cambio_de_base": "Posible cambio de base o de unidades",
    "salto": "Salto reciente",
    "fuera_de_rango": "Valor fuera de rango",
    "revision": "Revisión de datos ya publicados",
    "manual_vacia": "Plantilla manual sin llenar",
}
SEVERIDADES = {"alta": "🔴 Alta", "media": "🟠 Media", "baja": "⚪ Baja"}


def mostrar_alertas(alertas: pd.DataFrame) -> None:
    """Alertas activas, de la más grave a la más leve."""
    st.subheader("Alertas")
    if alertas.empty:
        st.success("Sin alertas activas.", icon=":material/check_circle:")
        return
    conteo = alertas["severidad"].value_counts()
    c1, c2, c3 = st.columns(3)
    c1.metric(
        "🔴 Altas",
        int(conteo.get("alta", 0)),
        border=True,
        help="Requieren acción: fuente caída varios días, sin datos o cambio de base.",
    )
    c2.metric(
        "🟠 Medias",
        int(conteo.get("media", 0)),
        border=True,
        help="Revisar: serie desactualizada, salto reciente, fuera de rango o revisión.",
    )
    c3.metric("⚪ Bajas", int(conteo.get("baja", 0)), border=True,
              help="Informativas: un fallo aislado o una plantilla manual vacía.")  # fmt: skip
    orden = alertas["severidad"].map({"alta": 0, "media": 1, "baja": 2})
    tabla = alertas.assign(_orden=orden).sort_values(["_orden", "tipo", "receta"])
    tabla = tabla.assign(
        severidad=tabla["severidad"].map(SEVERIDADES),
        tipo=tabla["tipo"].map(lambda t: TIPOS_ALERTA.get(t, t)),
    )
    st.dataframe(
        tabla[["severidad", "tipo", "receta", "desde", "mensaje"]],
        hide_index=True,
        height=min(36 * (len(tabla) + 1) + 4, 520),
        column_config={
            "severidad": "Severidad",
            "tipo": "Alerta",
            "receta": "ID",
            "desde": st.column_config.DateColumn("Desde", format="YYYY-MM-DD"),
            "mensaje": st.column_config.TextColumn("Detalle", width="large"),
        },
    )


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
    mostrar_alertas(datos.alertas())
    st.subheader("Resultado de cada fuente")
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
