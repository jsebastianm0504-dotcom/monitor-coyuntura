"""Actualización completa: descarga, valida, transforma y guarda.

Para cada receta "verificado" corre su extractor; para cada "manual" lee su plantilla de
data/manual/. Si una fuente falla o su descarga no pasa la validación, se conserva su último dato
bueno de data/processed/series.parquet y el error queda en estado_fuentes.parquet.

Salidas:
- data/processed/series.parquet: formato largo del contrato + `receta`, `alerta` y las 8
  columnas de transformación.
- data/processed/estado_fuentes.parquet: una fila por receta.
- docs/estado_fuentes.md: la misma tabla, legible en GitHub.

Uso: python -m pipeline.actualizar [--solo ID ...] [--umbral-fallos 0.5]

Si nada cambió (sin contar las fechas de ejecución), no reescribe ningún archivo; así el
workflow diario no hace commits vacíos. Termina con código 1 si falla más de la mitad de las
fuentes automáticas, para que GitHub avise.
"""

import argparse
import logging
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import yaml

from extractores import REGISTRO
from extractores.comun import COLUMNAS, validar_contrato
from pipeline import alertas as al
from pipeline.transformar import TRANSFORMACIONES, transformar
from pipeline.validar import Hallazgo, validar

RAIZ = Path(__file__).resolve().parents[1]
SERIES = RAIZ / "data" / "processed" / "series.parquet"
ESTADO = RAIZ / "data" / "processed" / "estado_fuentes.parquet"
INFORME = RAIZ / "docs" / "estado_fuentes.md"
ALERTAS = RAIZ / "data" / "processed" / "alertas.parquet"
INFORME_ALERTAS = RAIZ / "docs" / "alertas.md"
CATALOGO = RAIZ / "catalogo" / "indicadores.csv"
ID_IPC = "pre_ipc_total"
ID_POBLACION = "soc_poblacion"
COLUMNAS_SERIES = COLUMNAS + ["receta", "alerta"] + TRANSFORMACIONES
COLUMNAS_ESTADO = [
    "receta", "nombre", "estado_receta", "fuente", "resultado", "ultimo_dato",
    "ultima_descarga_exitosa", "ultimo_intento", "filas", "series", "ultimo_error", "avisos",
    "fallos_seguidos",
]  # fmt: skip

log = logging.getLogger("actualizar")


def cargar_recetas(ruta: Path = RAIZ / "config" / "series.yaml") -> list[dict]:
    """Recetas de config/series.yaml."""
    with open(ruta, encoding="utf-8") as archivo:
        return yaml.safe_load(archivo)["series"]


def leer_parquet(ruta: Path, columnas: list[str]) -> pd.DataFrame:
    """Lee un parquet guardado o devuelve uno vacío con las columnas dadas."""
    if ruta.exists():
        return pd.read_parquet(ruta)
    return pd.DataFrame(columns=columnas)


def leer_manual(receta: dict, raiz: Path = RAIZ) -> pd.DataFrame:
    """Filas con valor numérico de la plantilla manual, en el formato del contrato."""
    plantilla = pd.read_csv(raiz / receta["parametros"]["plantilla"], dtype=str)
    plantilla["valor"] = pd.to_numeric(plantilla["valor"], errors="coerce")
    plantilla = plantilla.dropna(subset=["fecha", "valor"])
    if plantilla.empty:
        return pd.DataFrame(columns=COLUMNAS)
    datos = pd.DataFrame({
        "fecha": pd.to_datetime(plantilla["fecha"]),
        "id": plantilla["id"].fillna(receta["id"]),
        "territorio": plantilla["territorio"].fillna("00").str.zfill(2),
        "valor": plantilla["valor"].astype(float),
        "unidad": plantilla["unidad"].fillna(receta["unidad"]),
        "fuente": plantilla["fuente"].fillna(receta["parametros"].get("fuente", "manual")),
        "fecha_descarga": pd.Timestamp(datetime.now(UTC).date()),
    })  # fmt: skip
    return datos[COLUMNAS].reset_index(drop=True)


def _resumen_error(error: Exception) -> str:
    texto = f"{type(error).__name__}: {error}"
    return texto if len(texto) <= 300 else texto[:150] + " … " + texto[-140:]


def procesar_receta(
    receta: dict,
    anterior: pd.DataFrame,
    estado_previo: dict | None,
    extraer: Callable[[dict], pd.DataFrame] | None = None,
    raiz: Path = RAIZ,
) -> tuple[pd.DataFrame, dict]:
    """Descarga y valida una receta. Si falla, devuelve sus filas anteriores."""
    ahora = pd.Timestamp(datetime.now(UTC)).tz_localize(None).floor("s")
    estado = {
        "receta": receta["id"], "nombre": receta["nombre"], "estado_receta": receta["estado"],
        "fuente": receta.get("extractor", "manual"), "ultimo_intento": ahora,
        "ultima_descarga_exitosa": (estado_previo or {}).get("ultima_descarga_exitosa"),
        "ultimo_error": "", "avisos": "", "fallos_seguidos": 0,
    }  # fmt: skip
    fallos_previos = (estado_previo or {}).get("fallos_seguidos")
    fallos_previos = 0 if fallos_previos is None or pd.isna(fallos_previos) else int(fallos_previos)
    hallazgos: list[Hallazgo] = []
    try:
        if receta["estado"] == "manual":
            nuevo = leer_manual(receta, raiz)
            if nuevo.empty:
                estado.update(resultado="manual_vacia", filas=0, series=0, ultimo_dato=pd.NaT)
                return nuevo.assign(receta=receta["id"], alerta=""), estado
        else:
            nuevo = (extraer or REGISTRO[receta["extractor"]])(receta)
            validar_contrato(nuevo)
        nuevo, hallazgos = validar(nuevo, receta, anterior)
        errores = [h for h in hallazgos if h.severidad == "error"]
        if errores:
            raise ValueError("; ".join(h.detalle for h in errores))
    except Exception as error:  # noqa: BLE001 - una fuente caída no detiene las demás
        log.error("%s falló; se conserva el último dato bueno: %s", receta["id"], error)
        estado.update(
            resultado="error_conserva" if not anterior.empty else "error_sin_datos",
            ultimo_error=_resumen_error(error),
            fallos_seguidos=fallos_previos + 1,
            filas=len(anterior),
            series=anterior["id"].nunique() if not anterior.empty else 0,
            ultimo_dato=anterior["fecha"].max() if not anterior.empty else pd.NaT,
        )
        return anterior, estado
    avisos = [h for h in hallazgos if h.severidad == "aviso"]
    estado.update(
        resultado="aviso" if avisos else "ok",
        ultima_descarga_exitosa=ahora,
        filas=len(nuevo),
        series=nuevo["id"].nunique(),
        ultimo_dato=nuevo["fecha"].max(),
        avisos="; ".join(f"{h.tipo}: {h.detalle}" for h in avisos),
    )
    return nuevo.assign(receta=receta["id"]), estado


def aplicar_transformaciones(datos: pd.DataFrame, recetas: list[dict]) -> pd.DataFrame:
    """Calcula las transformaciones de cada receta con el IPC y la población ya descargados."""
    ipc_filas = datos[(datos["id"] == ID_IPC) & (datos["territorio"] == "00")]
    ipc = ipc_filas.set_index("fecha")["valor"].sort_index() if not ipc_filas.empty else None
    poblacion = datos[datos["id"] == ID_POBLACION][["territorio", "fecha", "valor"]]
    por_id = {r["id"]: r for r in recetas}
    partes = []
    for rid, grupo in datos.groupby("receta", sort=False):
        receta = por_id.get(rid, {"id": rid, "frecuencia": "", "transformaciones": []})
        try:
            partes.append(transformar(grupo.drop(columns=TRANSFORMACIONES, errors="ignore"),
                                      receta, ipc=ipc, poblacion=poblacion))  # fmt: skip
        except Exception:  # noqa: BLE001
            log.exception("No se pudieron transformar las filas de %s", rid)
            partes.append(grupo.reindex(columns=COLUMNAS_SERIES))
    if not partes:
        return pd.DataFrame(columns=COLUMNAS_SERIES)
    return pd.concat(partes, ignore_index=True)[COLUMNAS_SERIES]


def a_markdown(estado: pd.DataFrame) -> str:
    """Tabla legible del estado de las fuentes."""
    conteo = estado["resultado"].value_counts().to_dict()
    resumen = ", ".join(f"{k}: {v}" for k, v in sorted(conteo.items()))
    lineas = [
        "# Estado de las fuentes",
        "",
        f"Actualizado el {datetime.now(UTC):%Y-%m-%d %H:%M} UTC. {resumen}.",
        "",
        "`error_conserva` = la fuente falló y se muestra el último dato bueno. "
        "`manual_vacia` = la plantilla de data/manual/ no tiene datos todavía.",
        "",
        "| receta | resultado | último dato | última descarga exitosa | filas | error o aviso |",
        "|---|---|---|---|---|---|",
    ]
    for fila in estado.itertuples():
        ultimo = "" if pd.isna(fila.ultimo_dato) else f"{fila.ultimo_dato:%Y-%m-%d}"
        exitosa = (
            ""
            if pd.isna(fila.ultima_descarga_exitosa)
            else f"{fila.ultima_descarga_exitosa:%Y-%m-%d}"
        )
        nota = (fila.ultimo_error or fila.avisos or "").replace("|", "/").replace("\n", " ")
        lineas.append(
            f"| {fila.receta} | {fila.resultado} | {ultimo} | {exitosa} | {fila.filas} | {nota} |"
        )
    return "\n".join(lineas) + "\n"


def rezagos_del_catalogo(recetas: list[dict], ruta: Path = CATALOGO) -> dict[str, int | None]:
    """Rezago de publicación en días por receta, según la columna "Rezago aprox." del catálogo."""
    if not ruta.exists():
        return {}
    catalogo = pd.read_csv(ruta, encoding="utf-8-sig")
    por_fila = dict(zip(catalogo.index + 2, catalogo["Rezago aprox."], strict=True))
    return {r["id"]: al.rezago_en_dias(por_fila.get(r.get("catalogo_fila"))) for r in recetas}


def guardar_alertas(
    estado: pd.DataFrame,
    recetas: list[dict],
    raiz: Path = RAIZ,
    rutas: tuple[Path, Path] = (ALERTAS, INFORME_ALERTAS),
    hoy: pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Calcula las alertas y las guarda si cambiaron. Devuelve la tabla."""
    ruta_tabla, ruta_informe = rutas
    hoy = hoy or pd.Timestamp(datetime.now(UTC).date())
    anteriores = leer_parquet(ruta_tabla, al.COLUMNAS)
    lista = al.calcular(
        estado, {r["id"]: r for r in recetas},
        rezagos_del_catalogo(recetas, raiz / "catalogo" / "indicadores.csv"), hoy,
    )  # fmt: skip
    tabla = al.con_fechas(lista, anteriores, hoy)
    for alerta in al.nuevas(tabla, hoy).itertuples():
        log.warning("Alerta nueva (%s) %s: %s", alerta.severidad, alerta.clave, alerta.mensaje)
    if _comparable(tabla, [], ["clave"]).equals(_comparable(anteriores, [], ["clave"])):
        return tabla
    ruta_tabla.parent.mkdir(parents=True, exist_ok=True)
    tabla.to_parquet(ruta_tabla, index=False)
    ruta_informe.parent.mkdir(parents=True, exist_ok=True)
    ruta_informe.write_text(al.a_markdown(tabla, hoy), encoding="utf-8")
    return tabla


def actualizar(
    recetas: list[dict],
    rutas: tuple[Path, Path, Path] = (SERIES, ESTADO, INFORME),
    extraer: Callable[[dict], pd.DataFrame] | None = None,
    raiz: Path = RAIZ,
    rutas_alertas: tuple[Path, Path] | None = None,
) -> pd.DataFrame:
    """Procesa las recetas, guarda series, estado e informe. Devuelve el estado."""
    ruta_series, ruta_estado, ruta_informe = rutas
    guardadas = leer_parquet(ruta_series, COLUMNAS_SERIES)
    estado_viejo = leer_parquet(ruta_estado, COLUMNAS_ESTADO)
    previos = {fila["receta"]: fila for fila in estado_viejo.to_dict("records")}
    ids = {r["id"] for r in recetas}
    partes = [guardadas[~guardadas["receta"].isin(ids)]] if not guardadas.empty else []
    estados = [estado_viejo[~estado_viejo["receta"].isin(ids)]] if not estado_viejo.empty else []
    filas_estado = []
    for receta in recetas:
        if receta["estado"] == "pendiente":
            continue
        anterior = (
            guardadas[guardadas["receta"] == receta["id"]] if not guardadas.empty else guardadas
        )
        datos, estado = procesar_receta(receta, anterior, previos.get(receta["id"]), extraer, raiz)
        partes.append(datos)
        filas_estado.append(estado)
    no_vacias = [p for p in partes if not p.empty]
    datos = (
        pd.concat(no_vacias, ignore_index=True)
        if no_vacias
        else pd.DataFrame(columns=COLUMNAS_SERIES)
    )
    series = aplicar_transformaciones(datos, cargar_todas_o(recetas, raiz))
    estado = pd.concat([*estados, pd.DataFrame(filas_estado)], ignore_index=True)
    estado = estado.reindex(columns=COLUMNAS_ESTADO).sort_values("receta").reset_index(drop=True)
    for col in ["ultimo_dato", "ultima_descarga_exitosa", "ultimo_intento"]:
        estado[col] = pd.to_datetime(estado[col])
    series = series.sort_values(["receta", "id", "territorio", "fecha"]).reset_index(drop=True)
    estado["fallos_seguidos"] = estado["fallos_seguidos"].fillna(0).astype(int)
    if rutas_alertas is None:
        rutas_alertas = (
            raiz / ALERTAS.relative_to(RAIZ),
            raiz / INFORME_ALERTAS.relative_to(RAIZ),
        )
    guardar_alertas(estado, cargar_todas_o(recetas, raiz), raiz, rutas_alertas)
    if not hubo_cambios(series, guardadas, estado, estado_viejo):
        log.info("Sin cambios en datos ni en el estado de las fuentes: no se reescriben archivos")
        return estado
    ruta_series.parent.mkdir(parents=True, exist_ok=True)
    series.to_parquet(ruta_series, index=False)
    estado.to_parquet(ruta_estado, index=False)
    ruta_informe.parent.mkdir(parents=True, exist_ok=True)
    ruta_informe.write_text(a_markdown(estado), encoding="utf-8")
    log.info("Guardadas %d filas de %d recetas", len(series), series["receta"].nunique())
    return estado


def _comparable(df: pd.DataFrame, ignorar: list[str], orden: list[str]) -> pd.DataFrame:
    """Copia sin columnas de fecha de ejecución, ordenada y en texto, para comparar."""
    if df.empty:
        return pd.DataFrame()
    base = df.drop(columns=[c for c in ignorar if c in df.columns])
    return base.sort_values(orden).reset_index(drop=True).astype(str)


def hubo_cambios(
    series: pd.DataFrame,
    series_viejas: pd.DataFrame,
    estado: pd.DataFrame,
    estado_viejo: pd.DataFrame,
) -> bool:
    """True si cambió algún dato o el resultado de una fuente (sin contar fechas de ejecución)."""
    orden = ["receta", "id", "territorio", "fecha"]
    sin_fechas = ["fecha_descarga"]
    if not _comparable(series, sin_fechas, orden).equals(
        _comparable(series_viejas, sin_fechas, orden)
    ):
        return True
    marcas = ["ultima_descarga_exitosa", "ultimo_intento"]
    return not _comparable(estado, marcas, ["receta"]).equals(
        _comparable(estado_viejo, marcas, ["receta"])
    )


def resumen_fallos(estado: pd.DataFrame) -> tuple[int, int]:
    """(recetas automáticas con error en esta corrida, recetas automáticas)."""
    automaticas = estado[estado["estado_receta"] == "verificado"]
    return int(automaticas["resultado"].str.startswith("error").sum()), len(automaticas)


def cargar_todas_o(recetas: list[dict], raiz: Path) -> list[dict]:
    """Todas las recetas del YAML (para transformar también las no procesadas en esta corrida)."""
    ruta = raiz / "config" / "series.yaml"
    return cargar_recetas(ruta) if ruta.exists() else recetas


def main() -> None:
    """Punto de entrada de la línea de comandos."""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    parser = argparse.ArgumentParser(description="Actualiza las series del monitor")
    parser.add_argument("--solo", nargs="*", help="IDs de receta a actualizar")
    parser.add_argument(
        "--umbral-fallos", type=float, default=0.5,
        help="Termina con error si falla más de esta fracción de fuentes automáticas",
    )  # fmt: skip
    args = parser.parse_args()
    recetas = cargar_recetas()
    if args.solo:
        recetas = [r for r in recetas if r["id"] in set(args.solo)]
    estado = actualizar(recetas)
    malas = estado[estado["resultado"].str.startswith("error")]
    log.info("%d recetas con error: %s", len(malas), ", ".join(malas["receta"]))
    fallos, total = resumen_fallos(estado)
    if total and fallos / total > args.umbral_fallos:
        log.error("Fallaron %d de %d fuentes automáticas (más del %.0f %%)",
                  fallos, total, args.umbral_fallos * 100)  # fmt: skip
        raise SystemExit(1)


if __name__ == "__main__":
    main()
