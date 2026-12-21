"""Pruebas de las validaciones."""

import numpy as np
import pandas as pd

from pipeline import validar as v


def datos(valores: list[float], inicio: str = "2020-01-01", id_: str = "x") -> pd.DataFrame:
    fechas = pd.date_range(inicio, periods=len(valores), freq="MS")
    return pd.DataFrame({
        "fecha": fechas, "id": id_, "territorio": "00", "valor": [float(x) for x in valores],
        "unidad": "u", "fuente": "f", "fecha_descarga": pd.Timestamp("2026-12-20"),
    })  # fmt: skip


RECETA = {"id": "x", "frecuencia": "mensual", "alertas": {"minimo": 0, "maximo": 100}}


def tipos(hallazgos: list[v.Hallazgo]) -> set[str]:
    return {h.tipo for h in hallazgos}


def test_descarga_limpia():
    salida, hallazgos = v.validar(datos([50 + (i % 3) for i in range(30)]), RECETA)
    assert hallazgos == []
    assert (salida["alerta"] == "").all()


def test_faltan_columnas():
    _, hallazgos = v.validar(datos([1]).drop(columns="unidad"), RECETA)
    assert tipos(hallazgos) == {"columnas"}
    assert hallazgos[0].severidad == "error"


def test_vacia():
    _, hallazgos = v.validar(datos([]), RECETA)
    assert tipos(hallazgos) == {"vacia"}


def test_duplicadas():
    df = pd.concat([datos([1, 2]), datos([1])])
    _, hallazgos = v.validar(df, RECETA)
    assert "duplicadas" in tipos(hallazgos)


def test_valores_vacios():
    df = datos([1, 2])
    df.loc[0, "valor"] = np.nan
    _, hallazgos = v.validar(df, RECETA)
    assert "vacios" in tipos(hallazgos)


def test_fecha_futura_error_salvo_anual():
    df = datos([1, 2], inicio="2026-12-01")
    hoy = pd.Timestamp("2026-12-20")
    assert tipos(v.revisar_fechas(df, RECETA, None, hoy)) == {"fecha_futura"}
    anual = {**RECETA, "frecuencia": "anual"}
    assert v.revisar_fechas(df, anual, None, hoy) == []


def test_historia_que_retrocede():
    anterior = datos([1, 2, 3, 4])
    nuevo = datos([1, 2, 3])
    _, hallazgos = v.validar(nuevo, RECETA, anterior)
    error = [h for h in hallazgos if h.tipo == "retrocede"]
    assert error and error[0].severidad == "error"
    assert "2020-04-01 → 2020-03-01" in error[0].detalle


def test_fuera_de_rango_es_aviso():
    salida, hallazgos = v.validar(datos([50, -1, 101]), RECETA)
    assert tipos(hallazgos) == {"fuera_de_rango"}
    assert hallazgos[0].severidad == "aviso"
    assert list(salida["alerta"]) == ["", "fuera_de_rango", "fuera_de_rango"]


def test_salto_mayor_a_4_desviaciones():
    valores = [50 + (i % 2) for i in range(40)]
    valores[30] = 95  # sube y vuelve: dos cambios grandes
    salida, hallazgos = v.validar(datos(valores), RECETA)
    assert "salto" in tipos(hallazgos)
    marcadas = salida.loc[salida["alerta"] == "salto", "fecha"]
    assert pd.Timestamp("2022-07-01") in set(marcadas)


def test_saltos_requieren_historia_minima():
    valores = [1, 1, 1, 90, 1]
    assert not v.marcar_saltos(datos(valores)).any()


def test_saltos_antiguos_no_generan_aviso():
    valores = [50 + (i % 2) for i in range(40)]
    valores[5] = 95
    salida, hallazgos = v.validar(datos(valores), RECETA)
    assert "salto" not in tipos(hallazgos)
    assert (salida["alerta"] == "salto").any()  # la fila sí queda marcada


def test_aviso_de_salto_ignora_municipios():
    valores = [1 + (i % 2) for i in range(40)]
    valores[-1] = 60
    df = datos(valores).assign(territorio="05001")
    _, hallazgos = v.validar(df, {**RECETA, "alertas": {}})
    assert "salto" not in tipos(hallazgos)


def test_serie_escalonada_no_marca_cada_cambio():
    valores = [10.0 + 0.25 * ((i // 5) % 3) for i in range(150)]  # sube y baja cada 5 datos
    assert not v.marcar_saltos(datos(valores)).any()
    valores[-1] = 20.0
    assert v.marcar_saltos(datos(valores)).iloc[-1]


def test_serie_positiva_usa_cambio_porcentual():
    # crece 1 % al mes: la diferencia en nivel aumenta, pero el cambio % no salta
    valores = [100 * 1.01**i * (1 + 0.002 * (i % 3)) for i in range(120)]
    assert not v.marcar_saltos(datos(valores)).any()
