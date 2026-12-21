"""Pruebas de las comparaciones por gobierno y por periodos."""

import sys
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "app"))

import gobiernos as gob  # noqa: E402
import graficos  # noqa: E402

HOY = pd.Timestamp("2026-12-21")


def mensual(inicio: str, valores: list[float]) -> pd.DataFrame:
    fechas = pd.date_range(inicio, periods=len(valores), freq="MS")
    return pd.DataFrame({"fecha": fechas, "valor": [float(v) for v in valores]})


def test_mandatos_contiguos_y_el_7_de_agosto():
    tabla = gob.cargar_gobiernos()
    assert (tabla["inicio"].dt.month == 8).all() and (tabla["inicio"].dt.day == 7).all()
    assert (tabla["fin"].iloc[:-1].to_numpy() == tabla["inicio"].iloc[1:].to_numpy()).all()
    assert tabla["fin"].isna().sum() == 1  # un solo mandato en curso
    assert set(tabla["presidente"]) <= set(gob.COLORES_PRESIDENTE)
    assert tabla.loc[tabla["id"] == "uribe_2", "segundo_mandato"].item()
    assert tabla.loc[tabla["id"] == "petro", "etiqueta"].item() == "Petro 2022-2026"
    assert tabla["etiqueta"].iloc[-1] == "De la Espriella 2026-2030"


def test_unir_reelecciones():
    unidos = gob.unir_reelecciones(gob.cargar_gobiernos()).set_index("presidente")
    assert unidos.loc["Álvaro Uribe", "etiqueta"] == "Uribe 2002-2010"
    assert unidos.loc["Álvaro Uribe", "fin"] == pd.Timestamp("2010-08-07")
    assert len(unidos) == unidos.index.nunique()


def test_punto_medio_asigna_agosto_y_los_anios():
    gobiernos = gob.cargar_gobiernos()
    periodos = {p.etiqueta: p for p in gob.periodos_de_mandato(gobiernos, HOY)}
    agosto = mensual("2022-07-01", [1, 2])  # julio → Duque, agosto → Petro
    assert len(gob.datos_del_periodo(agosto, "valor", periodos["Duque 2018-2022"], "mensual")) == 1
    assert gob.datos_del_periodo(agosto, "valor", periodos["Petro 2022-2026"], "mensual")[
        "valor"
    ].tolist() == [2.0]
    anual = pd.DataFrame({"fecha": pd.to_datetime(["2022-01-01"]), "valor": [7.0]})
    assert len(gob.datos_del_periodo(anual, "valor", periodos["Duque 2018-2022"], "anual")) == 1


def test_resumen_con_periodo_parcial_y_en_curso():
    gobiernos = gob.cargar_gobiernos()
    periodos = gob.periodos_de_mandato(gobiernos, HOY)
    serie = mensual("2020-01-01", list(range(84)))  # ene 2020 a dic 2026
    tabla = gob.resumen_periodos(serie, "valor", periodos, "mensual").set_index("periodo")
    assert list(tabla.index) == ["Duque 2018-2022", "Petro 2022-2026", "De la Espriella 2026-2030"]
    assert tabla.loc["Duque 2018-2022", "parcial"]  # la serie empieza en 2020
    assert not tabla.loc["Petro 2022-2026", "parcial"]
    assert tabla.loc["De la Espriella 2026-2030", "en_curso"]
    petro = tabla.loc["Petro 2022-2026"]
    assert petro["datos"] == 48
    assert petro["promedio"] == pytest.approx((31 + 78) / 2)  # ago 2022 (31) a jul 2026 (78)
    assert petro["cambio"] == 47 and petro["final"] == 78


def test_primeros_meses_iguales_para_todos():
    gobiernos = gob.cargar_gobiernos()
    periodos = gob.periodos_primeros_meses(gobiernos, 4, HOY)
    petro = next(p for p in periodos if p.etiqueta == "Petro 2022-2026")
    assert petro.fin == pd.Timestamp("2022-12-07")
    actual = periodos[-1]
    assert actual.fin == pd.Timestamp("2026-12-07") and not actual.en_curso
    largo = gob.periodos_primeros_meses(gobiernos, 12, HOY)[-1]
    assert largo.en_curso and largo.fin == HOY


def test_meses_con_datos_del_gobierno_actual():
    serie = mensual("2026-01-01", list(range(10)))  # hasta oct 2026
    meses = gob.meses_con_datos_del_actual(serie, "valor", gob.cargar_gobiernos(), "mensual")
    assert meses == 3  # mitad de octubre: 2,3 meses después del 7 de agosto → 3


def test_periodos_personalizados():
    periodos = gob.periodos_personalizados(
        [(pd.Timestamp("2024-01-01"), pd.Timestamp("2024-12-31"))]
    )
    assert periodos[0].etiqueta == "ene 2024 a dic 2024"
    serie = mensual("2023-12-01", [1] * 14)
    assert len(gob.datos_del_periodo(serie, "valor", periodos[0], "mensual")) == 12


def test_trayectorias_alineadas_y_cambio_desde_la_posesion():
    gobiernos = gob.cargar_gobiernos()
    periodos = [
        p for p in gob.periodos_de_mandato(gobiernos, HOY) if p.etiqueta.startswith("Petro")
    ]
    serie = mensual("2022-08-01", [10, 12, 15])
    lineas = gob.trayectorias(serie, "valor", periodos, "mensual", desde_la_posesion=True)
    assert lineas["y"].tolist() == [0.0, 2.0, 5.0]
    assert lineas["meses"].iloc[0] == pytest.approx(8 / gob.DIAS_POR_MES, abs=0.01)  # 15 vs. 7 ago


def test_titulo_ignora_periodos_incompletos():
    tabla = pd.DataFrame({
        "periodo": ["A", "B", "C"], "promedio": [5.0, 3.0, 0.5],
        "en_curso": [False, False, True], "parcial": [False, False, False],
    })  # fmt: skip
    titulo = gob.titulo_periodos(tabla, "promedio", lambda v: f"{v:.1f}")
    assert (
        titulo == "el promedio más alto entre los periodos completos fue en A (5.0) "
        "y el más bajo en B (3.0)"
    )


def test_etiquetas_finales_no_se_enciman():
    datos = pd.DataFrame({
        "periodo": ["A", "A", "B", "B"], "meses": [0, 10, 0, 9], "y": [0.0, 10.0, 0.0, 10.1],
    })  # fmt: skip
    etiquetas = graficos.etiquetas_finales(datos)
    ys = sorted(e["y"] for e in etiquetas)
    assert ys[1] - ys[0] >= 0.07 * 10.1 - 1e-9


def test_sin_etiqueta_para_lineas_que_terminan_temprano():
    datos = pd.DataFrame({
        "periodo": ["A", "A", "B", "B"], "meses": [0, 48, 0, 3], "y": [0.0, 10.0, 0.0, 1.0],
    })  # fmt: skip
    assert [e["text"] for e in graficos.etiquetas_finales(datos)] == ["<b>A</b>"]


def test_mismos_dias_que_el_gobierno_actual():
    gobiernos = gob.cargar_gobiernos()
    corte = pd.Timestamp("2026-12-21 03:04")
    dias = gob.dias_del_actual(gobiernos, corte)
    assert dias == 137  # del 7 de agosto al 21 de diciembre, ambos incluidos
    periodos = {p.etiqueta: p for p in gob.periodos_mismos_dias(gobiernos, dias)}
    assert periodos["De la Espriella 2026-2030"].fin == pd.Timestamp("2026-12-22")
    assert periodos["Petro 2022-2026"].fin == pd.Timestamp("2022-12-22")
    assert not any(p.en_curso for p in periodos.values())
    serie = mensual("2022-07-01", [0, 1, 2, 3, 4, 5, 6])  # jul a ene
    petro = gob.datos_del_periodo(serie, "valor", periodos["Petro 2022-2026"], "mensual")
    assert petro["valor"].tolist() == [1.0, 2.0, 3.0, 4.0, 5.0]  # ago a dic (mitad: 15 dic)


def test_mismos_dias_no_pasan_del_fin_del_mandato():
    gobiernos = gob.cargar_gobiernos()
    periodos = gob.periodos_mismos_dias(gobiernos, 5000)
    assert periodos[0].fin == pd.Timestamp("1994-08-07")


def test_titulo_no_ordena_si_no_hay_dos_periodos_completos():
    tabla = pd.DataFrame({
        "periodo": ["Petro 2022-2026", "De la Espriella 2026-2030"], "promedio": [26.0, 26.4],
        "en_curso": [False, False], "parcial": [False, True],
    })  # fmt: skip
    titulo = gob.titulo_periodos(tabla, "promedio", lambda v: f"{v:.1f}")
    assert "más alto" not in titulo
    assert "De la Espriella 2026-2030 (incompleto), 26.4" in titulo
