"""Comparación de una serie entre gobiernos o entre periodos elegidos."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

import datos  # noqa: E402
import gobiernos as gob  # noqa: E402
import graficos  # noqa: E402
import logica  # noqa: E402

st.set_page_config(page_title="Gobiernos · Monitor de coyuntura", layout="wide")

MISMOS_DIAS = "Mismos días que el gobierno actual"
MODOS = ["Mandatos completos", MISMOS_DIAS, "Mismos primeros meses", "Periodos personalizados"]
MAXIMO_LINEAS = 4


def texto_valor_para(meta: logica.Serie, medida: str, estadistico: str):
    """Función que da formato a un valor según la medida y el estadístico."""
    porcentual = medida in {"var_anual", "var_mensual"} or logica.es_porcentaje(meta.unidad)
    if estadistico == "cambio" and porcentual:
        return lambda v: f"{'+' if v > 0 else ''}{logica.numero(v, 2)} pp"
    if medida in {"var_anual", "var_mensual"}:
        return lambda v: f"{logica.numero(v, 1)} %"
    if medida == "valor" and logica.es_porcentaje(meta.unidad):
        return lambda v: f"{logica.numero(v, 2)} %"
    decimales = logica.decimales_de(meta.unidad) if medida == "valor" else None
    signo = estadistico == "cambio"
    return lambda v: f"{'+' if signo and v > 0 else ''}{logica.numero(v, decimales)}"


def _usar_mismos_dias() -> None:
    st.session_state["modo_comparacion"] = MISMOS_DIAS


def elegir_periodos(serie, medida, meta, gobiernos, hoy, corte) -> list[gob.Periodo]:
    """Controles del modo de comparación; devuelve los periodos a comparar."""
    hay_corte = corte is not None and not pd.isna(corte)
    dias = gob.dias_del_actual(gobiernos, corte) if hay_corte else 0
    actual = gobiernos[gobiernos["fin"].isna()]
    if dias and not actual.empty:
        st.button(
            f"Comparar los primeros {logica.numero(dias, 0)} días de cada mandato "
            f"(como el gobierno actual hasta la última descarga)",
            icon=":material/compare_arrows:", on_click=_usar_mismos_dias, type="primary",
        )  # fmt: skip
    modo = st.radio("Comparar", MODOS, horizontal=True, key="modo_comparacion")
    if modo == MISMOS_DIAS:
        if not dias or actual.empty:
            st.info("No hay un gobierno en curso o fecha de descarga para contar los días.")
            return []
        inicio = actual["inicio"].iloc[0]
        st.caption(
            f"Ventana: los primeros {logica.numero(dias, 0)} días de cada mandato, del día de la "
            f"posesión en adelante. En el gobierno actual va del {logica.fecha_larga(inicio)} al "
            f"{logica.fecha_larga(corte)} (última descarga de datos). Si la serie se publica con "
            "rezago, el gobierno actual tendrá menos datos que los anteriores en la misma "
            "ventana; la columna «Datos usados» de la tabla lo muestra. Para comparar solo "
            "tramos con datos publicados, usa «Mismos primeros meses»."
        )
        return gob.periodos_mismos_dias(gobiernos, dias)
    if modo == "Mandatos completos":
        unir = st.checkbox("Unir los dos mandatos de los presidentes reelegidos (Uribe, Santos)")
        tabla = gob.unir_reelecciones(gobiernos) if unir else gobiernos
        return gob.periodos_de_mandato(tabla, hoy)
    if modo == "Mismos primeros meses":
        actual = gob.meses_con_datos_del_actual(serie, medida, gobiernos, meta.frecuencia)
        meses = st.slider(
            "Primeros meses de cada mandato", 1, 48, min(actual, 48),
            help="Por defecto, los meses con datos del gobierno en curso: así todos los "
            "mandatos se comparan en el mismo tramo.",
        )  # fmt: skip
        return gob.periodos_primeros_meses(gobiernos, meses, hoy)
    cantidad = st.number_input("Número de periodos", 2, 6, 2)
    ultimo = serie["fecha"].max()
    rangos = []
    columnas = st.columns(int(cantidad))
    for i, columna in enumerate(columnas):
        fin = ultimo - pd.DateOffset(years=i)
        inicio = fin - pd.DateOffset(years=1) + pd.Timedelta(days=1)
        valor = columna.date_input(
            f"Periodo {i + 1}", (inicio.date(), fin.date()), format="YYYY-MM-DD",
            min_value=serie["fecha"].min().date(), max_value=ultimo.date(),
        )  # fmt: skip
        if isinstance(valor, tuple) and len(valor) == 2:
            rangos.append(valor)
    return gob.periodos_personalizados(sorted(rangos))


def main() -> None:
    st.title("Comparación por gobiernos y periodos")
    metadatos = datos.metadatos()
    nombres = datos.nombres_departamentos()
    disponibles = datos.disponibles()
    c1, c2 = st.columns([1, 2])
    bloque = c1.selectbox("Bloque", sorted({m.bloque for m in metadatos.values()}))
    del_bloque = sorted(
        (m for m in metadatos.values() if m.bloque == bloque), key=lambda m: m.nombre
    )
    meta = c2.selectbox("Serie", del_bloque, format_func=lambda m: m.nombre)
    territorios = sorted(t for i, t in disponibles if i == meta.id and len(t) == 2)
    c3, c4, c5 = st.columns(3)
    territorio = c3.selectbox(
        "Territorio", territorios, format_func=lambda t: nombres.get(t, t),
        index=territorios.index("00") if "00" in territorios else 0,
    )  # fmt: skip
    serie = datos.serie(meta.id, territorio)
    medidas = ["valor"] + [
        m for m in logica.NOMBRES_MEDIDA
        if m not in {"valor", "percentil_historico", "z"} and serie[m].notna().any()
    ]  # fmt: skip
    principal = logica.medida_principal(meta)
    medida = c4.selectbox(
        "Medida", medidas, index=medidas.index(principal) if principal in medidas else 0,
        format_func=lambda m: logica.NOMBRES_MEDIDA[m],
    )  # fmt: skip
    estadistico = c5.selectbox(
        "Estadístico", list(gob.ESTADISTICOS), format_func=gob.ESTADISTICOS.get
    )
    if serie.dropna(subset=[medida]).empty:
        st.info("No hay datos de esta medida.")
        return
    gobiernos = gob.cargar_gobiernos()
    hoy = pd.Timestamp.today().normalize()
    periodos = elegir_periodos(serie, medida, meta, gobiernos, hoy, datos.fecha_corte())
    tabla = gob.resumen_periodos(serie, medida, periodos, meta.frecuencia)
    if tabla.empty:
        st.info("La serie no tiene datos en los periodos elegidos.")
        return
    texto_valor = texto_valor_para(meta, medida, estadistico)
    eje = graficos.eje_y(meta, medida)
    porcentual = medida in {"var_anual", "var_mensual"} or logica.es_porcentaje(meta.unidad)
    eje_cambio = "puntos porcentuales" if porcentual else eje[:1].lower() + eje[1:]
    if estadistico == "cambio":
        eje = f"Cambio en el periodo, {eje_cambio}"
    elif estadistico == "promedio":
        eje = f"Promedio del periodo, {eje[:1].lower() + eje[1:]}"
    else:
        eje = f"Último dato del periodo, {eje[:1].lower() + eje[1:]}"
    corte = datos.fecha_corte()
    if st.session_state.get("modo_comparacion") == MISMOS_DIAS and corte is not None:
        dias = gob.dias_del_actual(gobiernos, corte)
        eje += f". Primeros {logica.numero(dias, 0)} días de cada mandato"
    titulo = f"{meta.nombre}: " + gob.titulo_periodos(tabla, estadistico, texto_valor)
    figura = graficos.barras_periodos(tabla, estadistico, titulo, eje, meta, corte, texto_valor)
    st.plotly_chart(figura, theme=None, config=graficos.CONFIG)

    trayectorias_posibles = [p for p in periodos if p.presidente]
    if trayectorias_posibles and meta.frecuencia != "anual":
        st.subheader("Trayectoria de cada mandato desde la posesión")
        con_datos = [p for p in trayectorias_posibles if p.etiqueta in set(tabla["periodo"])]
        elegidos = st.multiselect(
            f"Mandatos (hasta {MAXIMO_LINEAS})", [p.etiqueta for p in con_datos],
            default=[p.etiqueta for p in con_datos][-MAXIMO_LINEAS:],
            max_selections=MAXIMO_LINEAS,
        )  # fmt: skip
        cambio = st.toggle("Mostrar el cambio desde el primer dato de cada mandato")
        lineas = gob.trayectorias(
            serie, medida, [p for p in con_datos if p.etiqueta in elegidos], meta.frecuencia,
            desde_la_posesion=cambio,
        )  # fmt: skip
        if not lineas.empty:
            titulo_lineas = (
                f"{meta.nombre}: cambio desde el primer dato de cada mandato"
                if cambio
                else f"{meta.nombre} en cada mandato, alineado por meses desde la posesión"
            )
            eje_lineas = (
                f"Cambio desde el primer dato del mandato, {eje_cambio}"
                if cambio
                else graficos.eje_y(meta, medida)
            )
            st.plotly_chart(
                graficos.lineas_trayectorias(lineas, titulo_lineas, eje_lineas, meta, corte),
                theme=None,
                config=graficos.CONFIG,
            )

    with st.expander("Ver la tabla"):
        vista = tabla.assign(
            cobertura=tabla.apply(lambda f: gob.formato_cobertura(f, meta.frecuencia), axis=1),
            promedio=tabla["promedio"].map(texto_valor_para(meta, medida, "promedio")),
            cambio=tabla["cambio"].map(
                lambda v: "—" if pd.isna(v) else texto_valor_para(meta, medida, "cambio")(v)
            ),
            final=tabla["final"].map(texto_valor_para(meta, medida, "final")),
        )
        st.dataframe(
            vista[["periodo", "promedio", "cambio", "final", "cobertura"]],
            hide_index=True,
            column_config={
                "periodo": "Periodo",
                "promedio": "Promedio",
                "cambio": "Cambio en el periodo",
                "final": "Último dato",
                "cobertura": "Datos usados",
            },
        )
    st.caption(
        "Cada dato se asigna al periodo que contiene la mitad de su periodo de referencia "
        "(un año cuenta para el gobierno que estuvo más meses en él). Los mandatos empiezan el "
        "7 de agosto. Estas cifras describen lo ocurrido en cada periodo; no aíslan el efecto "
        "de cada gobierno, que se mezcla con el ciclo económico, los choques externos y los "
        "rezagos de las políticas."
    )


main()
