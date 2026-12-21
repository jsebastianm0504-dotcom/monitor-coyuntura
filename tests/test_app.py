"""Pruebas de la app: lógica pura con datos pequeños y humo de cada página con los datos reales."""

import sys
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "app"))

import graficos  # noqa: E402
import logica  # noqa: E402


def meta(**cambios) -> logica.Serie:
    base = {
        "id": "x", "receta": "x", "nombre": "Serie X", "bloque": "Precios", "unidad": "casos",
        "frecuencia": "mensual", "fuente": "DANE", "para_que": "", "transformaciones": [],
        "quiebres": [],
    }  # fmt: skip
    return logica.Serie(**{**base, **cambios})


def mensual(valores: list[float], inicio: str = "2024-01-01", **columnas) -> pd.DataFrame:
    fechas = pd.date_range(inicio, periods=len(valores), freq="MS")
    return pd.DataFrame({"fecha": fechas, "valor": [float(v) for v in valores], **columnas})


# --- Formatos ---


def test_numero_formato_colombiano():
    assert logica.numero(1234567.891) == "1.234.568"
    assert logica.numero(12.345) == "12,3"
    assert logica.numero(0.5312) == "0,53"
    assert logica.numero(-2268.4, 0) == "-2.268"
    assert logica.numero(float("nan")) == "—"


def test_con_unidad():
    assert logica.con_unidad(8.3937, "porcentaje") == "8,39 %"
    assert logica.con_unidad(803.0, "casos") == "803 casos"
    assert logica.con_unidad(0.5312, "índice 0–1") == "0,531"
    assert logica.con_unidad(83.27, "USD por barril") == "83,3 USD por barril"


@pytest.mark.parametrize(
    ("frecuencia", "esperado"),
    [("anual", "2025"), ("trimestral", "2025-T3"), ("mensual", "ago 2025"),
     ("diaria", "15 ago 2025")],
)  # fmt: skip
def test_periodo(frecuencia, esperado):
    assert logica.periodo(pd.Timestamp("2025-08-15"), frecuencia) == esperado


# --- Metadatos ---


def test_nombre_de_series_hijas():
    receta = {"id": "act_pib_gasto", "nombre": "PIB por gasto"}
    assert logica.nombre_serie("act_pib_gasto", receta) == "PIB por gasto"
    assert logica.nombre_serie("act_pib_gasto_fbkf", receta) == (
        "PIB por gasto: Formación bruta de capital fijo"
    )
    assert logica.nombre_serie("act_pib_gasto_otro_raro", receta) == "PIB por gasto: otro raro"


def test_metadatos_con_el_catalogo_real():
    pares = pd.DataFrame(
        {"receta": ["seg_homicidio", "mer_trm"], "id": ["seg_homicidio", "mer_trm"],
         "fuente": ["Policía", "Banco de la República"]}
    )  # fmt: skip
    metadatos = logica.construir_metadatos(pares, logica.cargar_recetas(), logica.cargar_catalogo())
    assert metadatos["seg_homicidio"].bloque == "Seguridad ciudadana"
    assert metadatos["seg_homicidio"].color == logica.COLOR_BLOQUE["Seguridad ciudadana"]
    assert metadatos["mer_trm"].bloque == "Mercados financieros"
    assert metadatos["seg_homicidio"].quiebres  # trae el quiebre ICCS de 2025


def test_todos_los_bloques_del_catalogo_tienen_color():
    bloques = set(logica.cargar_catalogo()["Bloque"])
    assert bloques <= set(logica.COLOR_BLOQUE)


# --- Resúmenes de tarjeta ---


def test_resumen_de_tasa_en_puntos_porcentuales():
    serie = mensual([10.0] * 12 + [9.5])
    resumen = logica.resumir(serie, meta(unidad="porcentaje", receta="lab_desempleo"))
    assert resumen.valor == "9,50 %"
    assert resumen.cambio == "-0,50 pp en un año"
    assert resumen.sentido == "inverse"


def test_resumen_de_indice_usa_variacion_anual():
    serie = mensual([100.0] * 13, var_anual=[None] * 12 + [5.0])
    serie.loc[0, "var_anual"] = 3.0
    m = meta(unidad="índice (2015=100)", transformaciones=["var_anual"])
    resumen = logica.resumir(serie, m)
    assert resumen.etiqueta == "variación anual"
    assert resumen.valor == "5,0 %"
    assert resumen.cambio == "+2,0 pp en un año"


def test_resumen_de_nivel_positivo_y_negativo():
    positivo = logica.resumir(mensual([100.0] * 12 + [110.0]), meta(unidad="millones de USD"))
    assert positivo.valor == "110,0" and positivo.cambio == "+10,0 % en un año"
    negativo = logica.resumir(mensual([-100.0] * 12 + [-150.0]), meta(unidad="millones de USD"))
    assert negativo.cambio == "-50,0 en un año"
    assert negativo.sentido == "off"


def test_resumen_diario_busca_hace_un_anio():
    fechas = pd.to_datetime(["2025-12-19", "2026-12-21"])
    serie = pd.DataFrame({"fecha": fechas, "valor": [4000.0, 3600.0]})
    resumen = logica.resumir(serie, meta(unidad="pesos por dólar", frecuencia="diaria"))
    assert resumen.cambio == "-10,0 % en un año"


def test_tendencia_diaria_en_fin_de_mes():
    fechas = pd.date_range("2026-01-01", "2026-03-31", freq="D")
    serie = pd.DataFrame({"fecha": fechas, "valor": range(len(fechas))})
    assert logica.tendencia(serie, "valor", "diaria") == [30.0, 58.0, 89.0]


# --- Títulos-hallazgo ---


def test_titulo_maximo_desde():
    serie = mensual([5, 9, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 8])
    titulo = logica.titulo_hallazgo(serie, meta())
    assert titulo == "Serie X subió a 8 casos en mar 2025, el más alto desde feb 2024"


def test_titulo_maximo_de_la_serie():
    titulo = logica.titulo_hallazgo(mensual([1, 2, 3]), meta())
    assert titulo.endswith("el más alto de la serie (desde ene 2024)")


def test_titulo_sin_contexto_si_el_referente_es_reciente():
    titulo = logica.titulo_hallazgo(mensual([3, 1, 2]), meta())
    assert titulo == "Serie X subió a 2 casos en mar 2024"


def test_titulo_valor_que_se_mantiene():
    serie = pd.DataFrame(
        {"fecha": pd.date_range("2026-12-01", periods=5, freq="D"),
         "valor": [12.0, 12.25, 12.25, 12.25, 12.25]}
    )  # fmt: skip
    titulo = logica.titulo_hallazgo(serie, meta(unidad="porcentaje", frecuencia="diaria"))
    assert titulo == "Serie X se mantiene en 12,25 % desde 2 dic 2026"


def test_titulo_de_variacion_anual():
    serie = mensual([1, 1], var_anual=[2.0, 3.5])
    titulo = logica.titulo_hallazgo(serie, meta(), "var_anual")
    assert titulo.startswith("Serie X: la variación anual subió a 3,5 % en feb 2024")


def test_ranking_y_titulo_territorial():
    corte = pd.DataFrame(
        {"territorio": ["00", "05", "11", "95", "05001"], "valor": [26.0, 24.8, 13.9, 40.0, 1.0]}
    )
    nombres = {"05": "Antioquia", "11": "Bogotá, D.C.", "95": "Guaviare"}
    ranking, nacional = logica.ranking_territorial(corte, "valor", nombres)
    assert list(ranking["departamento"]) == ["Guaviare", "Antioquia", "Bogotá, D.C."]
    assert nacional == 26.0
    titulo = logica.titulo_territorial(
        ranking, nacional, "valor", meta(frecuencia="anual"), pd.Timestamp("2025-01-01")
    )
    assert titulo.startswith("Guaviare registra el valor más alto (40 casos)")
    assert titulo.endswith("el total nacional es 26 casos")


# --- Gráficas ---


def test_grafica_lleva_titulo_fuente_y_unidad():
    m = meta(quiebres=[{"fecha": "2024-02-01", "tipo": "clasificación", "nota": "n"}])
    figura = graficos.linea(mensual([1, 2, 3]), m, "valor", pd.Timestamp("2026-12-21"))
    textos = {a.name: a.text for a in figura.layout.annotations if a.name}
    assert "subió a 3 casos" in textos["titulo"]
    assert textos["subtitulo"] == "Casos"  # la unidad va en el subtítulo, no en el eje
    assert "Fuente: DANE" in textos["fuente"]
    assert "21 de diciembre de 2026" in textos["fuente"]
    assert figura.layout.yaxis.side == "right"
    assert figura.data[0].line.color == logica.COLOR_BLOQUE["Precios"]
    assert len(figura.layout.shapes) == 5  # quiebre, línea guía superior, acento (2) y etiqueta
    assert any(a.text.startswith("Quiebre") for a in figura.layout.annotations)


def test_titulo_usa_toda_la_historia_aunque_se_vea_un_tramo():
    serie = mensual([9, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 5])
    figura = graficos.linea(serie, meta(), "valor", None, desde=pd.Timestamp("2025-01-01"))
    titulo = next(a.text for a in figura.layout.annotations if a.name == "titulo")
    assert "el más alto desde ene 2024" in titulo
    assert len(figura.data[0].x) == 4


def test_marcas_de_fecha_en_espanol():
    corto = graficos.ticks_de_fecha(pd.Timestamp("2025-11-01"), pd.Timestamp("2026-11-01"))
    assert corto["ticktext"][:3] == ["nov<br>2025", "dic", "ene<br>2026"]
    largo = graficos.ticks_de_fecha(pd.Timestamp("2000-01-01"), pd.Timestamp("2026-11-01"))
    assert largo["tickformat"] == "%Y"


def test_titulo_largo_se_parte():
    assert "<br>" in graficos.partir("palabra " * 30)


# --- Humo de las páginas con los datos guardados ---

DATOS_REALES = (RAIZ / "data" / "processed" / "series.parquet").exists()


@pytest.mark.skipif(not DATOS_REALES, reason="sin data/processed/series.parquet")
@pytest.mark.parametrize(
    "pagina",
    [
        "Inicio.py",
        "pages/1_Series.py",
        "pages/2_Gobiernos.py",
        "pages/2_Territorios.py",
        "pages/3_Estado_de_fuentes.py",
    ],
)
def test_pagina_corre_sin_errores(pagina):
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(RAIZ / "app" / pagina), default_timeout=120).run()
    assert not app.exception
    assert app.title


@pytest.mark.skipif(not DATOS_REALES, reason="sin data/processed/series.parquet")
def test_territorios_con_homicidios():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(RAIZ / "app" / "pages" / "2_Territorios.py"), default_timeout=120)
    app.run()
    serie = app.selectbox[0]
    homicidio = next(o for o in serie.options if o.startswith("Homicidio intencional"))
    serie.select_index(serie.options.index(homicidio)).run()
    assert not app.exception
    assert app.selectbox[1].value == "tasa_100k"  # en delitos se compara la tasa por defecto


@pytest.mark.skipif(not DATOS_REALES, reason="sin data/processed/series.parquet")
@pytest.mark.parametrize(
    "modo",
    ["Mismos días que el gobierno actual", "Mismos primeros meses", "Periodos personalizados"],
)
def test_gobiernos_en_cada_modo(modo):
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(RAIZ / "app" / "pages" / "2_Gobiernos.py"), default_timeout=120)
    app.run()
    app.radio[0].set_value(modo).run()
    assert not app.exception


@pytest.mark.parametrize(
    ("minimo", "maximo", "esperado"),
    [(5.1, 6.6, (5.0, 7.0, 0.5)), (86.8, 130.2, (80.0, 140.0, 10.0)), (0.3, 9.7, (0.0, 10.0, 2.0)),
     (-20.1, 25.0, (-30.0, 30.0, 10.0))],
)  # fmt: skip
def test_escala_bonita(minimo, maximo, esperado):
    assert graficos.escala_bonita(minimo, maximo) == pytest.approx(esperado)


@pytest.mark.skipif(not DATOS_REALES, reason="sin data/processed/series.parquet")
def test_boton_de_mismos_dias():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(RAIZ / "app" / "pages" / "2_Gobiernos.py"), default_timeout=120)
    app.run()
    app.button[0].click().run()
    assert not app.exception
    assert app.radio[0].value == "Mismos días que el gobierno actual"
    assert any("Ventana: los primeros" in c.value for c in app.caption)


def test_titulo_territorial_con_empate_en_el_minimo():
    corte = pd.DataFrame({"territorio": ["05", "11", "95"], "valor": [7.0, 0.0, 0.0]})
    ranking, _ = logica.ranking_territorial(corte, "valor", {"05": "A", "11": "B", "95": "C"})
    titulo = logica.titulo_territorial(ranking, None, "valor", meta(), pd.Timestamp("2026-10-01"))
    assert "2 departamentos comparten el más bajo (0 casos)" in titulo
