"""Pruebas del orquestador con extractores falsos (sin internet)."""

from pathlib import Path

import pandas as pd
import pytest

from pipeline import actualizar as a


def descarga(
    id_: str, valores: list[float], territorio: str = "00", inicio: str = "2024-01-01"
) -> pd.DataFrame:
    fechas = pd.date_range(inicio, periods=len(valores), freq="MS")
    return pd.DataFrame(
        {
            "fecha": fechas,
            "id": id_,
            "territorio": territorio,
            "valor": [float(x) for x in valores],
            "unidad": "u",
            "fuente": "prueba",
            "fecha_descarga": pd.Timestamp("2026-12-20"),
        }
    )


RECETAS = [
    {
        "id": "pre_ipc_total",
        "nombre": "IPC",
        "estado": "verificado",
        "extractor": "falso",
        "frecuencia": "mensual",
        "unidad": "índice",
        "transformaciones": ["var_mensual"],
        "alertas": {},
    },
    {
        "id": "fis_recaudo",
        "nombre": "Recaudo",
        "estado": "verificado",
        "extractor": "falso",
        "frecuencia": "mensual",
        "unidad": "pesos",
        "transformaciones": ["real"],
        "alertas": {"minimo": 0},
    },
    {
        "id": "pendiente",
        "nombre": "P",
        "estado": "pendiente",
        "frecuencia": "mensual",
        "unidad": "u",
    },
    {
        "id": "man",
        "nombre": "Manual",
        "estado": "manual",
        "frecuencia": "mensual",
        "unidad": "u",
        "parametros": {"plantilla": "data/manual/man.csv", "fuente": "Defensoría"},
    },
]


@pytest.fixture
def entorno(tmp_path: Path) -> tuple[Path, tuple[Path, Path, Path]]:
    (tmp_path / "data" / "manual").mkdir(parents=True)
    (tmp_path / "data" / "manual" / "man.csv").write_text(
        "fecha,id,territorio,valor,unidad,fuente,nota\n", encoding="utf-8"
    )
    rutas = (
        tmp_path / "data" / "processed" / "series.parquet",
        tmp_path / "data" / "processed" / "estado_fuentes.parquet",
        tmp_path / "docs" / "estado_fuentes.md",
    )
    return tmp_path, rutas


def falso(respuestas: dict):
    def extraer(receta: dict) -> pd.DataFrame:
        respuesta = respuestas[receta["id"]]
        if isinstance(respuesta, Exception):
            raise respuesta
        return respuesta

    return extraer


def test_corrida_completa(entorno):
    raiz, rutas = entorno
    extraer = falso(
        {
            "pre_ipc_total": descarga("pre_ipc_total", [100, 110]),
            "fis_recaudo": descarga("fis_recaudo", [50, 55]),
        }
    )
    estado = a.actualizar(RECETAS, rutas, extraer, raiz).set_index("receta")
    assert set(estado.index) == {"pre_ipc_total", "fis_recaudo", "man"}  # pendiente no se procesa
    assert estado.loc["fis_recaudo", "resultado"] == "ok"
    assert estado.loc["man", "resultado"] == "manual_vacia"
    series = pd.read_parquet(rutas[0])
    assert list(series.columns) == a.COLUMNAS_SERIES
    recaudo = series[series["id"] == "fis_recaudo"]
    assert list(recaudo["real"]) == pytest.approx([55.0, 55.0])  # deflactado con el IPC
    assert "fis_recaudo" in rutas[2].read_text(encoding="utf-8")


def test_fuente_caida_conserva_ultimo_dato_bueno(entorno):
    raiz, rutas = entorno
    bueno = falso(
        {
            "pre_ipc_total": descarga("pre_ipc_total", [100, 110]),
            "fis_recaudo": descarga("fis_recaudo", [50, 55]),
        }
    )
    a.actualizar(RECETAS, rutas, bueno, raiz)
    primera = pd.read_parquet(rutas[1]).set_index("receta")
    caido = falso(
        {
            "pre_ipc_total": descarga("pre_ipc_total", [100, 110, 121]),
            "fis_recaudo": ConnectionError("502 Bad Gateway"),
        }
    )
    estado = a.actualizar(RECETAS, rutas, caido, raiz).set_index("receta")
    assert estado.loc["fis_recaudo", "resultado"] == "error_conserva"
    assert "502" in estado.loc["fis_recaudo", "ultimo_error"]
    assert (
        estado.loc["fis_recaudo", "ultima_descarga_exitosa"]
        == primera.loc["fis_recaudo", "ultima_descarga_exitosa"]
    )
    series = pd.read_parquet(rutas[0])
    assert len(series[series["id"] == "fis_recaudo"]) == 2
    assert len(series[series["id"] == "pre_ipc_total"]) == 3


def test_descarga_que_no_valida_se_rechaza(entorno):
    raiz, rutas = entorno
    a.actualizar(
        RECETAS,
        rutas,
        falso(
            {
                "pre_ipc_total": descarga("pre_ipc_total", [100, 110]),
                "fis_recaudo": descarga("fis_recaudo", [50, 55, 60]),
            }
        ),
        raiz,
    )
    corta = falso(
        {
            "pre_ipc_total": descarga("pre_ipc_total", [100, 110]),
            "fis_recaudo": descarga("fis_recaudo", [50]),
        }
    )
    estado = a.actualizar(RECETAS, rutas, corta, raiz).set_index("receta")
    assert estado.loc["fis_recaudo", "resultado"] == "error_conserva"
    assert "termina antes" in estado.loc["fis_recaudo", "ultimo_error"]
    assert len(pd.read_parquet(rutas[0]).query("id == 'fis_recaudo'")) == 3


def test_primer_fallo_sin_datos(entorno):
    raiz, rutas = entorno
    extraer = falso(
        {
            "pre_ipc_total": descarga("pre_ipc_total", [100]),
            "fis_recaudo": TimeoutError("sin respuesta"),
        }
    )
    estado = a.actualizar(RECETAS, rutas, extraer, raiz).set_index("receta")
    assert estado.loc["fis_recaudo", "resultado"] == "error_sin_datos"


def test_aviso_no_bloquea(entorno):
    raiz, rutas = entorno
    extraer = falso(
        {
            "pre_ipc_total": descarga("pre_ipc_total", [100]),
            "fis_recaudo": descarga("fis_recaudo", [-5, 10]),
        }
    )
    estado = a.actualizar(RECETAS, rutas, extraer, raiz).set_index("receta")
    assert estado.loc["fis_recaudo", "resultado"] == "aviso"
    series = pd.read_parquet(rutas[0]).query("id == 'fis_recaudo'")
    assert list(series["alerta"]) == ["fuera_de_rango", ""]


def test_plantilla_manual_con_datos(entorno):
    raiz, rutas = entorno
    (raiz / "data" / "manual" / "man.csv").write_text(
        "fecha,id,territorio,valor,unidad,fuente,nota\n2026-10-01,man,,3,casos,,\n2026-11-01,man,05,1,casos,,\n",
        encoding="utf-8",
    )
    manual = a.leer_manual(RECETAS[3], raiz)
    assert list(manual["territorio"]) == ["00", "05"]
    assert set(manual["fuente"]) == {"Defensoría"}
    extraer = falso(
        {
            "pre_ipc_total": descarga("pre_ipc_total", [100]),
            "fis_recaudo": descarga("fis_recaudo", [1]),
        }
    )
    estado = a.actualizar(RECETAS, rutas, extraer, raiz).set_index("receta")
    assert estado.loc["man", "resultado"] == "ok"


def test_solo_una_receta_conserva_las_demas(entorno):
    raiz, rutas = entorno
    a.actualizar(
        RECETAS,
        rutas,
        falso(
            {
                "pre_ipc_total": descarga("pre_ipc_total", [100, 110]),
                "fis_recaudo": descarga("fis_recaudo", [50, 55]),
            }
        ),
        raiz,
    )
    a.actualizar(
        [RECETAS[1]], rutas, falso({"fis_recaudo": descarga("fis_recaudo", [50, 55, 60])}), raiz
    )
    series = pd.read_parquet(rutas[0])
    assert len(series.query("id == 'pre_ipc_total'")) == 2
    assert len(series.query("id == 'fis_recaudo'")) == 3
    assert len(pd.read_parquet(rutas[1])) == 3


def test_sin_cambios_no_reescribe(entorno):
    raiz, rutas = entorno
    respuestas = {
        "pre_ipc_total": descarga("pre_ipc_total", [100, 110]),
        "fis_recaudo": descarga("fis_recaudo", [50, 55]),
    }
    a.actualizar(RECETAS, rutas, falso(respuestas), raiz)
    antes = [r.stat().st_mtime_ns for r in rutas]
    copia = {k: v.assign(fecha_descarga=pd.Timestamp("2026-12-21")) for k, v in respuestas.items()}
    a.actualizar(RECETAS, rutas, falso(copia), raiz)
    assert [r.stat().st_mtime_ns for r in rutas] == antes
    respuestas["fis_recaudo"] = descarga("fis_recaudo", [50, 56])  # revisión de un dato
    a.actualizar(RECETAS, rutas, falso(respuestas), raiz)
    assert rutas[0].stat().st_mtime_ns != antes[0]


def test_un_error_nuevo_cuenta_como_cambio(entorno):
    raiz, rutas = entorno
    respuestas = {
        "pre_ipc_total": descarga("pre_ipc_total", [100, 110]),
        "fis_recaudo": descarga("fis_recaudo", [50, 55]),
    }
    a.actualizar(RECETAS, rutas, falso(respuestas), raiz)
    antes = rutas[1].stat().st_mtime_ns
    respuestas["fis_recaudo"] = ConnectionError("502")
    a.actualizar(RECETAS, rutas, falso(respuestas), raiz)
    assert rutas[1].stat().st_mtime_ns != antes


def test_resumen_fallos():
    estado = pd.DataFrame(
        {
            "estado_receta": ["verificado", "verificado", "verificado", "manual"],
            "resultado": ["ok", "error_conserva", "error_sin_datos", "manual_vacia"],
        }
    )
    assert a.resumen_fallos(estado) == (2, 3)


def test_fallos_seguidos_y_alertas(entorno):
    raiz, rutas = entorno
    bueno = {"pre_ipc_total": descarga("pre_ipc_total", [100, 110]),
             "fis_recaudo": descarga("fis_recaudo", [50, 55])}  # fmt: skip
    a.actualizar(RECETAS, rutas, falso(bueno), raiz)
    caido = {**bueno, "fis_recaudo": ConnectionError("502")}
    for esperado in (1, 2, 3):
        estado = a.actualizar(RECETAS, rutas, falso(caido), raiz).set_index("receta")
        assert estado.loc["fis_recaudo", "fallos_seguidos"] == esperado
    alertas = pd.read_parquet(raiz / "data" / "processed" / "alertas.parquet")
    assert "fuente_caida:fis_recaudo" in set(alertas["clave"])
    assert "Fuente caída" in (raiz / "docs" / "alertas.md").read_text(encoding="utf-8")
    estado = a.actualizar(RECETAS, rutas, falso(bueno), raiz).set_index("receta")
    assert estado.loc["fis_recaudo", "fallos_seguidos"] == 0
    alertas = pd.read_parquet(raiz / "data" / "processed" / "alertas.parquet")
    assert "fuente_caida:fis_recaudo" not in set(alertas["clave"])
