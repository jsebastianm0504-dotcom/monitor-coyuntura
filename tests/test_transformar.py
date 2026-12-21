"""Pruebas de cada transformación con series pequeñas calculables a mano."""

import numpy as np
import pandas as pd
import pytest

from pipeline import transformar as t


def serie(fechas: list[str], valores: list[float], territorio: str = "00") -> pd.DataFrame:
    return pd.DataFrame({
        "fecha": pd.to_datetime(fechas), "id": "x", "territorio": territorio,
        "valor": [float(v) for v in valores], "unidad": "u", "fuente": "f",
        "fecha_descarga": pd.Timestamp("2026-12-20"),
    })  # fmt: skip


def mensual(valores: list[float], inicio: str = "2024-01-01") -> pd.DataFrame:
    fechas = pd.date_range(inicio, periods=len(valores), freq="MS").strftime("%Y-%m-%d")
    return serie(list(fechas), valores)


def receta(frecuencia: str, *transformaciones: str) -> dict:
    return {"id": "x", "frecuencia": frecuencia, "transformaciones": list(transformaciones)}


def test_columnas_y_no_pedidas_vacias():
    salida = t.transformar(mensual([1, 2, 3]), receta("mensual", "z"))
    assert list(salida.columns[-8:]) == t.TRANSFORMACIONES
    assert salida["var_anual"].isna().all()
    assert salida["z"].notna().all()


def test_transformacion_desconocida():
    with pytest.raises(ValueError, match="desconocidas"):
        t.transformar(mensual([1]), receta("mensual", "inventada"))


def test_var_anual_mensual():
    valores = list(range(100, 124))  # 24 meses
    salida = t.transformar(mensual(valores), receta("mensual", "var_anual"))
    assert salida["var_anual"].iloc[:12].isna().all()
    assert salida["var_anual"].iloc[12] == pytest.approx((112 / 100 - 1) * 100)


def test_var_anual_respeta_huecos():
    datos = mensual(list(range(1, 25)))
    datos = datos.drop(index=0)  # falta enero de 2024
    salida = t.transformar(datos, receta("mensual", "var_anual"))
    enero_2025 = salida[salida["fecha"] == "2025-01-01"]
    assert enero_2025["var_anual"].isna().all()


def test_var_anual_trimestral():
    fechas = ["2024-01-01", "2024-04-01", "2024-07-01", "2024-10-01", "2025-01-01"]
    salida = t.transformar(serie(fechas, [100, 1, 1, 1, 110]), receta("trimestral", "var_anual"))
    assert salida["var_anual"].iloc[-1] == pytest.approx(10.0)


def test_var_anual_diaria_toma_el_dato_previo_mas_cercano():
    # 2025-01-01 cae en festivo: se compara con 2024-12-31 (último dato antes de hace un año)
    datos = serie(["2023-12-29", "2024-12-31", "2025-01-01"], [100, 120, 110])
    salida = t.transformar(datos, receta("diaria", "var_anual"))
    assert salida["var_anual"].iloc[-1] == pytest.approx(10.0)
    assert np.isnan(salida["var_anual"].iloc[0])


def test_var_anual_diaria_sin_dato_cercano():
    datos = serie(["2023-11-01", "2025-01-01"], [100, 110])  # 2 meses de diferencia > 10 días
    salida = t.transformar(datos, receta("diaria", "var_anual"))
    assert np.isnan(salida["var_anual"].iloc[-1])


def test_var_mensual():
    salida = t.transformar(mensual([100, 105, 0]), receta("mensual", "var_mensual"))
    assert salida["var_mensual"].iloc[1] == pytest.approx(5.0)
    assert salida["var_mensual"].iloc[2] == pytest.approx(-100.0)


def test_var_mensual_solo_mensual():
    salida = t.transformar(
        serie(["2024-01-01", "2024-04-01"], [1, 2]), receta("trimestral", "var_mensual")
    )
    assert salida["var_mensual"].isna().all()


def test_media_movil_3():
    salida = t.transformar(mensual([3, 6, 9, 12]), receta("mensual", "media_movil_3"))
    assert salida["media_movil_3"].iloc[:2].isna().all()
    assert list(salida["media_movil_3"].iloc[2:]) == [6.0, 9.0]


def test_acumulado_12_mensual_exige_ventana_completa():
    salida = t.transformar(mensual([1.0] * 13), receta("mensual", "acumulado_12"))
    assert salida["acumulado_12"].iloc[10] != salida["acumulado_12"].iloc[10]  # NaN
    assert list(salida["acumulado_12"].iloc[11:]) == [12.0, 12.0]
    con_hueco = mensual([1.0] * 13).drop(index=5)
    assert t.transformar(con_hueco, receta("mensual", "acumulado_12"))["acumulado_12"].isna().all()


def test_acumulado_12_trimestral():
    fechas = ["2024-01-01", "2024-04-01", "2024-07-01", "2024-10-01"]
    salida = t.transformar(serie(fechas, [1, 2, 3, 4]), receta("trimestral", "acumulado_12"))
    assert salida["acumulado_12"].iloc[-1] == 10.0


def test_tasa_100k():
    datos = pd.concat([serie(["2024-03-01"], [50], "05"), serie(["2024-03-01"], [7], "05001")])
    poblacion = pd.DataFrame({
        "territorio": ["05"], "fecha": pd.to_datetime(["2024-01-01"]), "valor": [500_000.0],
    })  # fmt: skip
    salida = t.transformar(datos, receta("mensual", "tasa_100k"), poblacion=poblacion)
    por_territorio = salida.set_index("territorio")["tasa_100k"]
    assert por_territorio["05"] == pytest.approx(10.0)
    assert np.isnan(por_territorio["05001"])  # sin población municipal


def test_real():
    ipc = pd.Series([100.0, 110.0], index=pd.to_datetime(["2024-01-01", "2024-02-01"]))
    salida = t.transformar(mensual([50, 55]), receta("mensual", "real"), ipc=ipc)
    assert salida["real"].iloc[0] == pytest.approx(55.0)
    assert salida["real"].iloc[1] == pytest.approx(55.0)


def test_real_sin_ipc_queda_vacio():
    assert t.transformar(mensual([1]), receta("mensual", "real"))["real"].isna().all()


def test_percentil_historico():
    salida = t.transformar(mensual([10, 30, 20, 40]), receta("mensual", "percentil_historico"))
    assert list(salida["percentil_historico"]) == [0.25, 0.75, 0.5, 1.0]


def test_z():
    salida = t.transformar(mensual([1, 2, 3]), receta("mensual", "z"))
    assert list(salida["z"]) == pytest.approx([-1.0, 0.0, 1.0])
    constante = t.transformar(mensual([5, 5, 5]), receta("mensual", "z"))
    assert constante["z"].isna().all()


def test_cada_territorio_se_transforma_aparte():
    datos = pd.concat([mensual([1, 2, 3]), mensual([10, 20, 30]).assign(territorio="05")])
    salida = t.transformar(datos, receta("mensual", "var_mensual"))
    assert (
        salida.set_index(["territorio", "fecha"])["var_mensual"].loc[
            ("05", pd.Timestamp("2024-02-01"))
        ]
        == 100.0
    )


def test_tasa_100k_anual_si_tambien_pide_acumulado():
    datos = mensual([10.0] * 12, inicio="2024-01-01").assign(territorio="05")
    poblacion = pd.DataFrame(
        {"territorio": ["05"], "fecha": pd.to_datetime(["2024-01-01"]), "valor": [1_000_000.0]}
    )
    salida = t.transformar(
        datos, receta("mensual", "acumulado_12", "tasa_100k"), poblacion=poblacion
    )
    assert salida["tasa_100k"].iloc[-1] == pytest.approx(12.0)  # 120 casos en 12 meses
    assert salida["tasa_100k"].iloc[:11].isna().all()
