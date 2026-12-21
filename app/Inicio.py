"""Portada del monitor: último dato de cada serie Núcleo, agrupado por bloque."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

import datos  # noqa: E402
import logica  # noqa: E402

st.set_page_config(page_title="Monitor de coyuntura de Colombia", layout="wide")

ULTIMOS_PUNTOS = 24
COLUMNAS = 3


def tarjeta(meta: logica.Serie) -> None:
    """Tarjeta con el nombre, el último dato, su cambio en un año y la tendencia reciente."""
    serie = datos.serie(meta.id)
    resumen = logica.resumir(serie, meta)
    if resumen is None:
        return
    medida = logica.medida_principal(meta)
    tendencia = logica.tendencia(serie, medida, meta.frecuencia, ULTIMOS_PUNTOS)
    with st.container(border=True):
        st.markdown(f"**{resumen.titulo}**", help=meta.para_que or None)
        st.metric(
            resumen.etiqueta,
            resumen.valor,
            resumen.cambio,
            delta_color=resumen.sentido,
            chart_data=tendencia if len(tendencia) > 1 else None,
        )
        st.caption(resumen.descripcion)


def main() -> None:
    st.title("Monitor de coyuntura de Colombia")
    corte = datos.fecha_corte()
    if corte is None or pd.isna(corte):
        st.error("Todavía no hay datos. Corre el workflow «Actualizar datos» en GitHub.")
        return
    st.caption(
        f"Datos descargados hasta el {logica.fecha_larga(corte)}. Cada tarjeta muestra el último "
        "dato publicado, su cambio frente a un año antes y su evolución reciente (24 periodos; "
        "en las series diarias, 24 meses). "
        "Verde y rojo indican si el cambio es favorable; gris, que no tiene un sentido claro."
    )
    estado = datos.estado_fuentes()
    conserva = int((estado["resultado"] == "error_conserva").sum())
    sin_datos = int((estado["resultado"] == "error_sin_datos").sum())
    activas = datos.alertas()
    altas = int((activas["severidad"] == "alta").sum())
    medias = int((activas["severidad"] == "media").sum())
    if conserva or sin_datos or altas or medias:
        partes = []
        if conserva:
            partes.append(f"{conserva} fuente(s) fallaron y muestran su último dato bueno")
        if sin_datos:
            partes.append(f"{sin_datos} fuente(s) todavía no tienen datos")
        if altas or medias:
            partes.append(f"{altas} alerta(s) alta(s) y {medias} media(s) por revisar")
        st.warning(
            "; ".join(partes) + ". Detalle en «Estado de fuentes».", icon=":material/warning:"
        )
    metadatos = datos.metadatos()
    elegidas = logica.tarjetas_inicio(metadatos, datos.disponibles())
    for bloque in dict.fromkeys(m.bloque for m in elegidas):
        st.subheader(bloque)
        del_bloque = [m for m in elegidas if m.bloque == bloque]
        for inicio in range(0, len(del_bloque), COLUMNAS):
            columnas = st.columns(COLUMNAS)
            for columna, meta in zip(
                columnas, del_bloque[inicio : inicio + COLUMNAS], strict=False
            ):
                with columna:
                    tarjeta(meta)


main()
