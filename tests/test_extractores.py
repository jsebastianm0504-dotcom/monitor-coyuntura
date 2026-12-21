"""Pruebas de los extractores con recortes de archivos reales guardados en tests/fixtures/."""

import io
import re
import zipfile
from pathlib import Path

import openpyxl
import pandas as pd
import pytest
import yaml

from extractores import REGISTRO, anh, banrep, dane, dian, fred, policia
from extractores.comun import (
    buscar_enlace,
    codigo_departamento,
    leer_hoja,
    mes_a_numero,
    validar_contrato,
)

RAIZ = Path(__file__).resolve().parents[1]
FIX = RAIZ / "tests" / "fixtures"
RECETAS = {
    r["id"]: r
    for r in yaml.safe_load((RAIZ / "config" / "series.yaml").read_text(encoding="utf-8"))["series"]
}


def valor(df: pd.DataFrame, fecha: str, id_: str | None = None, territorio: str = "00") -> float:
    """Valor de una serie en una fecha y territorio."""
    sel = df[(df["fecha"] == pd.Timestamp(fecha)) & (df["territorio"] == territorio)]
    if id_:
        sel = sel[sel["id"] == id_]
    assert len(sel) == 1, f"{len(sel)} filas para {id_} {fecha} {territorio}"
    return sel["valor"].iloc[0]


def leer_dane(archivo: str, id_: str) -> pd.DataFrame:
    df = dane.leer((FIX / "dane" / archivo).read_bytes(), RECETAS[id_])
    validar_contrato(df)
    return df


# --- Utilidades comunes ---


def test_registro_cubre_extractores_de_recetas_verificadas() -> None:
    usados = {r["extractor"] for r in RECETAS.values() if r["estado"] == "verificado"}
    assert usados <= set(REGISTRO)


@pytest.mark.parametrize(
    ("texto", "mes"),
    [
        ("Enero", 1),
        ("ene", 1),
        ("Sept", 9),
        ("Ene - mar", 3),
        ("Nov 21 - ene 22", 1),
        ("Total", None),
    ],
)
def test_mes_a_numero(texto: str, mes: int | None) -> None:
    assert mes_a_numero(texto) == mes


def test_buscar_enlace_por_patron_y_por_texto() -> None:
    html = (
        '<a href="/files/operaciones/IPC/nov2026/anex-IPC-Indices-nov2026.xlsx">Índices</a>'
        '<a href="/documents/1/x_2026_ab.xlsx">Producción  Fiscalizada de Crudo 2026</a>'
    )
    base = "https://www.dane.gov.co/index.php/ipc"
    assert buscar_enlace(html, base, patron=r"anex-IPC-Indices-.*\.xlsx").endswith("nov2026.xlsx")
    assert buscar_enlace(html, base, texto="Producción Fiscalizada de Crudo 2026").startswith(
        "https://www.dane.gov.co/documents/"
    )
    with pytest.raises(LookupError):
        buscar_enlace(html, base, patron=r"no-existe")


def test_leer_hoja_tolera_nombres_definidos_rotos(tmp_path: Path) -> None:
    libro = openpyxl.Workbook()
    libro.active.title = "CUODE"
    libro.active.append(["Sector", "1999"])
    ruta = tmp_path / "roto.xlsx"
    libro.save(ruta)
    salida = io.BytesIO()
    with zipfile.ZipFile(ruta) as zin, zipfile.ZipFile(salida, "w") as zout:
        for item in zin.infolist():
            datos = zin.read(item.filename)
            if item.filename == "xl/workbook.xml":
                roto = (
                    b'<definedNames><definedName name="_xlnm.Print_Titles" localSheetId="0">'
                    b"#N/A</definedName></definedNames>"
                )
                datos = re.sub(rb"</sheets>", b"</sheets>" + roto, datos)
            zout.writestr(item, datos)
    df = leer_hoja(salida.getvalue(), "cuode ")  # tolera mayúsculas y espacios en el nombre
    assert df.iat[0, 0] == "Sector"


def test_codigo_departamento() -> None:
    assert codigo_departamento("BOYACA") == "15"
    assert codigo_departamento("GUAJIRA") == "44"
    assert codigo_departamento("Bogotá, D.C.") == "11"
    assert codigo_departamento("DEPARTAMENTO NN") is None


def test_validar_contrato_rechaza_duplicados() -> None:
    df = banrep.leer_suameca(
        (FIX / "banrep" / "suameca_15136.json").read_bytes(), RECETAS["ext_cuenta_corriente"]
    )
    with pytest.raises(ValueError, match="duplicadas"):
        validar_contrato(pd.concat([df, df.head(1)], ignore_index=True))


# --- BanRep ---


def test_banrep_sdmx_trm() -> None:
    df = banrep.leer_sdmx(
        (FIX / "banrep" / "sdmx_DF_TRM_2026q4.csv").read_bytes(), RECETAS["mer_trm"]
    )
    validar_contrato(df)
    assert valor(df, "2026-12-19") == 3445.69
    assert df["fuente"].iloc[0] == "Banco de la República"


def test_banrep_sdmx_filtra_medida_y_frecuencia() -> None:
    df = banrep.leer_sdmx(
        (FIX / "banrep" / "sdmx_DF_TES_2026q4.csv").read_bytes(), RECETAS["mer_tes_10a"]
    )
    validar_contrato(df)
    assert valor(df, "2026-12-11") == 13.35
    tpm = banrep.leer_sdmx(
        (FIX / "banrep" / "sdmx_DF_TPM_2026q4.csv").read_bytes(), RECETAS["mer_tpm"]
    )
    assert tpm["fecha"].dt.day.nunique() > 1  # solo diarias, sin las mensuales


def test_banrep_suameca_trimestral_con_fecha_de_inicio() -> None:
    df = banrep.leer_suameca(
        (FIX / "banrep" / "suameca_15136.json").read_bytes(), RECETAS["ext_cuenta_corriente"]
    )
    validar_contrato(df)
    assert len(df) == 107
    assert valor(df, "2000-01-01") == 91.16
    assert valor(df, "2026-07-01") == -6964.74


# --- FRED ---


def test_fred_brent() -> None:
    df = fred.leer((FIX / "fred" / "DCOILBRENTEU.csv").read_bytes(), RECETAS["int_brent"])
    validar_contrato(df)
    assert valor(df, "1987-05-20") == 18.63


# --- DANE ---


def test_dane_pib_real_y_ramas() -> None:
    df = leer_dane("pib_produccion.xlsx", "act_pib_real")
    assert valor(df, "2005-01-01") == pytest.approx(126409.537396437)
    assert valor(df, "2026-07-01") == pytest.approx(259546.210516736)
    ramas = leer_dane("pib_produccion.xlsx", "act_pib_ramas")
    assert ramas["id"].nunique() == 12
    assert valor(ramas, "2005-01-01", "act_pib_ramas_a") == pytest.approx(9519.94139460902)


def test_dane_pib_gasto() -> None:
    df = leer_dane("pib_gasto.xlsx", "act_pib_gasto")
    assert df["id"].nunique() == 5
    assert valor(df, "2005-01-01", "act_pib_gasto_consumo_hogares") == pytest.approx(
        85354.7195340968
    )


def test_dane_ise() -> None:
    df = leer_dane("ise.xlsx", "act_ise")
    assert valor(df, "2005-01-01") == pytest.approx(63.96514540518011)


def test_dane_ipi_hoja_con_espacio_final() -> None:
    df = leer_dane("ipi.xlsx", "sec_ipi")
    assert valor(df, "2014-01-01") == pytest.approx(93.16932070074003)


def test_dane_ipc_total_y_sar() -> None:
    df = leer_dane("ipc_indices.xlsx", "pre_ipc_total")
    assert valor(df, "2003-01-01") == 50.42
    assert valor(df, "2026-11-01") == 161.91
    sar = leer_dane("ipc_sar.xlsx", "pre_ipc_sar")
    assert valor(sar, "2019-01-01") == 100.42


@pytest.mark.parametrize(
    ("archivo", "id_", "esperado"),
    [
        ("geih.xlsx", "lab_desempleo", 16.622326481659027),
        ("geih.xlsx", "lab_ocupacion", 57.57523697648749),
        ("geih.xlsx", "lab_tgp", 69.05353763902929),
        ("geih_desest.xlsx", "lab_desempleo_desest", 14.058152694923434),
    ],
)
def test_dane_mercado_laboral(archivo: str, id_: str, esperado: float) -> None:
    assert valor(leer_dane(archivo, id_), "2001-01-01") == pytest.approx(esperado)


def test_dane_informalidad_trimestre_movil() -> None:
    df = leer_dane("informalidad.xlsx", "lab_informalidad")
    assert valor(df, "2021-03-01") == pytest.approx(60.65310001664939)  # ene-mar 2021
    assert valor(df, "2022-01-01") > 0  # "Nov 21 - ene 22" cae en 2022, no en 2021


def test_dane_balanza_y_exportaciones() -> None:
    assert valor(leer_dane("bcom.xlsx", "ext_exportaciones"), "2007-01-01") == pytest.approx(
        1843.6679649899993
    )
    assert valor(leer_dane("bcom.xlsx", "ext_balanza_comercial"), "2007-01-01") == pytest.approx(
        -308.0680992900134
    )
    trad = leer_dane("expo_tradicionales.xlsx", "ext_exportaciones_tradicionales")
    assert valor(
        trad, "1992-01-01", "ext_exportaciones_tradicionales_tradicionales"
    ) == pytest.approx(281754.957)
    assert valor(
        trad, "1992-01-01", "ext_exportaciones_tradicionales_no_tradicionales"
    ) == pytest.approx(250016.024)


def test_dane_cuode_anual() -> None:
    df = leer_dane("cuode.xlsx", "ext_importaciones_cuode")
    assert df["id"].nunique() == 4
    assert valor(df, "1999-01-01", "ext_importaciones_cuode_total") == pytest.approx(10659.216359)
    assert valor(df, "1999-01-01", "ext_importaciones_cuode_capital") == pytest.approx(3644.413537)


def test_dane_licencias_77_municipios() -> None:
    df = leer_dane("elic.xlsx", "sec_licencias_area")
    assert valor(df, "2005-01-01") == 990141


def test_dane_poblacion_departamental() -> None:
    df = leer_dane("pped.xlsx", "soc_poblacion")
    assert valor(df, "2018-01-01", territorio="05") == 6407149


def test_dane_lector_desconocido_avisa() -> None:
    receta = {**RECETAS["act_ise"], "parametros": {"formato": "no_existe", "hoja": 0}}
    with pytest.raises(NotImplementedError):
        dane.leer(b"", receta)


def test_dane_extraer_resuelve_enlace(monkeypatch: pytest.MonkeyPatch) -> None:
    llamadas = []
    monkeypatch.setattr(
        dane, "resolver_enlace", lambda pagina, patron: llamadas.append(patron) or "u"
    )
    monkeypatch.setattr(dane, "descargar", lambda url: (FIX / "dane" / "ise.xlsx").read_bytes())
    df = dane.extraer(RECETAS["act_ise"])
    assert llamadas == [RECETAS["act_ise"]["parametros"]["patron_enlace"]]
    validar_contrato(df)


# --- Policía, DIAN, ANH ---


def test_policia_municipios_departamentos_y_nacional() -> None:
    df = policia.leer(
        (FIX / "policia" / "cuadro2_homicidio.xlsx").read_bytes(), RECETAS["seg_homicidio"]
    )
    validar_contrato(df)
    assert valor(df, "2020-01-01", territorio="05001") == 27  # Medellín
    assert valor(df, "2020-01-01", territorio="00") == 1038  # fila Total del cuadro
    municipios = df[(df["territorio"].str.startswith("05")) & (df["territorio"].str.len() == 5)]
    suma = municipios[municipios["fecha"] == "2020-01-01"]["valor"].sum()
    assert valor(df, "2020-01-01", territorio="05") == suma


def test_dian_recaudo_total() -> None:
    df = dian.leer(
        (FIX / "dian" / "recaudo_mensual.zip").read_bytes(), RECETAS["fis_recaudo_bruto"]
    )
    validar_contrato(df)
    assert valor(df, "2000-01-01") == pytest.approx(1808507.7899240002)


def test_anh_total_general_y_departamentos() -> None:
    df = anh.leer((FIX / "anh" / "crudo_2026.xlsx").read_bytes(), RECETAS["sec_petroleo"], 2026)
    validar_contrato(df)
    assert valor(df, "2026-01-01") == pytest.approx(746443.66)
    assert "85" in set(df["territorio"])  # Casanare


# --- DANE: lectores territoriales ---


def test_dane_pib_departamental() -> None:
    df = leer_dane("pib_departamental.xlsx", "act_pib_dep")
    assert valor(df, "2005-01-01", territorio="91") == pytest.approx(413.00744619634486)  # Amazonas
    assert "05" in set(df["territorio"])  # el bloque de Antioquia también se lee


def test_dane_emmet_por_departamento() -> None:
    df = leer_dane("emmet.xlsx", "sec_emmet_produccion")
    assert valor(df, "2018-01-01", territorio="05") == pytest.approx(88.1894540638377)


def test_dane_emc_por_departamento() -> None:
    df = leer_dane("emc.xlsx", "sec_emc_ventas")
    assert valor(df, "2019-01-01", territorio="05") == pytest.approx(90.94471487805578)
    assert "11" in set(df["territorio"])  # "Bogotá" se mapea a 11


def test_dane_pobreza_nacional_y_departamental() -> None:
    nacional = leer_dane("pobreza_nacional.xlsx", "soc_pobreza_monetaria")
    assert set(nacional["territorio"]) == {"00"}  # solo "Nacional" de la tabla de grandes dominios
    assert valor(nacional, "2012-01-01") == 41
    deptos = leer_dane("pobreza_departamental.xlsx", "soc_pobreza_monetaria")
    assert valor(deptos, "2021-01-01", territorio="05") == 32.8
    assert valor(deptos, "2021-01-01") == 39.7  # fila "Total Nacional"


def test_dane_ipm_subcolumna_total() -> None:
    df = leer_dane("ipm.xlsx", "soc_ipm")
    assert valor(df, "2018-01-01", territorio="05") == 15.3
    assert valor(df, "2019-01-01", territorio="05") == 15.7


def test_dane_ecsc_victimizacion() -> None:
    df = leer_dane("ecsc.xlsx", "seg_victimizacion")
    assert len(df) == 1
    assert valor(df, "2023-01-01") == 8.38


def test_dane_extraer_varios_archivos_manda_el_primero(monkeypatch: pytest.MonkeyPatch) -> None:
    archivos = {"nal": "pobreza_nacional.xlsx", "dep": "pobreza_departamental.xlsx"}
    monkeypatch.setattr(
        dane, "resolver_enlace", lambda pagina, patron: "nal" if "Total" in patron else "dep"
    )
    monkeypatch.setattr(dane, "descargar", lambda url: (FIX / "dane" / archivos[url]).read_bytes())
    df = dane.extraer(RECETAS["soc_pobreza_monetaria"])
    validar_contrato(df)
    nacional = leer_dane("pobreza_nacional.xlsx", "soc_pobreza_monetaria")
    assert valor(df, "2021-01-01") == valor(nacional, "2021-01-01")
    assert valor(df, "2012-01-01") == 41  # solo existe en el archivo nacional


def test_fred_api_json_descarta_no_numericos() -> None:
    contenido = (
        b'{"observations": [{"realtime_start": "2026-12-20", "realtime_end": "2026-12-20", '
        b'"date": "2026-12-14", "value": "."}, {"realtime_start": "2026-12-20", '
        b'"realtime_end": "2026-12-20", "date": "2026-12-15", "value": "83.33"}]}'
    )
    df = fred.leer_api(contenido, RECETAS["int_brent"])
    validar_contrato(df)
    assert len(df) == 1 and valor(df, "2026-12-15") == 83.33


def test_suameca_usa_paquete_con_certificado_intermedio(monkeypatch: pytest.MonkeyPatch) -> None:
    usado = {}

    def falso(url: str, params: dict | None = None, verificar: bool | str = True) -> bytes:
        usado["verificar"] = verificar
        return (FIX / "banrep" / "suameca_15136.json").read_bytes()

    monkeypatch.setattr(banrep, "descargar", falso)
    banrep.extraer(RECETAS["ext_cuenta_corriente"])
    if banrep.INTERMEDIO.exists():
        contenido = Path(usado["verificar"]).read_bytes()
        assert banrep.INTERMEDIO.read_bytes() in contenido
    else:
        assert usado["verificar"] is True
