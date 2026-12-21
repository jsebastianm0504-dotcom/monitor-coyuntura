"""Alertas de robustez: qué está fallando, qué está viejo y qué cambió de forma sospechosa.

Se calculan después de cada actualización a partir de estado_fuentes y se guardan en
data/processed/alertas.parquet y docs/alertas.md. Cada alerta tiene una clave estable
(tipo:receta) y la fecha `desde` en que apareció por primera vez, para avisar solo de las nuevas.

Severidad:
- alta: requiere acción (fuente caída varios días, sin datos, posible cambio de base, el proceso
  completo falla).
- media: revisar (serie desactualizada, salto reciente, valor fuera de rango, revisión de datos
  viejos).
- baja: informativa (un fallo aislado, plantilla manual vacía). No se notifica.
"""

import logging
import re
from dataclasses import asdict, dataclass

import pandas as pd

log = logging.getLogger(__name__)

UMBRAL_FALLOS = 3  # días seguidos fallando para alerta alta
PROPORCION_PROCESO = 0.5  # si falla más de esta fracción de fuentes automáticas
DURACION = {"diaria": 1, "semanal": 7, "mensual": 31, "trimestral": 92, "anual": 366}
REZAGO_POR_DEFECTO = {"diaria": 3, "semanal": 14, "mensual": 45, "trimestral": 90, "anual": 270}
HOLGURA_DIAS = 30
SEVERIDAD_AVISO = {
    "cambio_de_base": "alta",
    "salto": "media",
    "fuera_de_rango": "media",
    "revision": "media",
}
COLUMNAS = ["clave", "tipo", "severidad", "receta", "mensaje", "desde"]
TITULOS = {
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
ORDEN_SEVERIDAD = {"alta": 0, "media": 1, "baja": 2}


@dataclass
class Alerta:
    """Una alerta activa."""

    tipo: str
    severidad: str
    receta: str
    mensaje: str

    @property
    def clave(self) -> str:
        return f"{self.tipo}:{self.receta}"


def rezago_en_dias(texto: object) -> int | None:
    """Rezago del catálogo en días: '~45 días' → 45, '~6 a 9 meses' → 270, 'Mismo día' → 0."""
    if not isinstance(texto, str):
        return None
    texto = texto.lower()
    if "mismo día" in texto:
        return 0
    numeros = [int(n) for n in re.findall(r"\d+", texto)]
    if not numeros:
        return None
    cantidad = max(numeros)
    for palabra, dias in (("día", 1), ("semana", 7), ("mes", 30), ("año", 365)):
        if palabra in texto:
            return cantidad * dias
    return None


def limite_de_vigencia(frecuencia: str, rezago: int | None) -> int | None:
    """Días que puede tener el inicio del último periodo antes de considerarse viejo.

    El periodo siguiente termina una duración después y se publica con el rezago de la fuente:
    2 duraciones + rezago + holgura (30 días más la mitad del rezago).
    """
    if frecuencia not in DURACION:
        return None
    rezago = REZAGO_POR_DEFECTO[frecuencia] if rezago is None else rezago
    return 2 * DURACION[frecuencia] + rezago + HOLGURA_DIAS + rezago // 2


def _avisos(texto: object) -> list[tuple[str, str]]:
    """'salto: 2 saltos …; revision: …' → [('salto', '2 saltos …'), ('revision', '…')]."""
    if not isinstance(texto, str) or not texto.strip():
        return []
    partes = []
    for trozo in re.split(r"; (?=[a-z_]+: )", texto):
        tipo, _, detalle = trozo.partition(": ")
        partes.append((tipo.strip(), detalle.strip()))
    return partes


def calcular(
    estado: pd.DataFrame,
    recetas: dict[str, dict],
    rezagos: dict[str, int | None],
    hoy: pd.Timestamp,
) -> list[Alerta]:
    """Alertas a partir del estado de las fuentes. `rezagos`: días de rezago por receta."""
    alertas: list[Alerta] = []
    automaticas = estado[estado["estado_receta"] == "verificado"]
    caidas = automaticas["resultado"].str.startswith("error")
    if len(automaticas) and caidas.mean() > PROPORCION_PROCESO:
        alertas.append(Alerta("proceso", "alta", "todas",
                              f"fallaron {int(caidas.sum())} de {len(automaticas)} fuentes "
                              "automáticas en la última actualización"))  # fmt: skip
    for fila in estado.to_dict("records"):
        rid = fila["receta"]
        receta = recetas.get(rid, {})
        fallos = int(fila.get("fallos_seguidos") or 0)
        error = fila.get("ultimo_error") or ""
        if fila["resultado"] == "error_sin_datos":
            alertas.append(Alerta("sin_datos", "alta", rid, f"nunca se ha descargado: {error}"))
        elif fallos >= UMBRAL_FALLOS:
            ultimo = pd.Timestamp(fila["ultimo_dato"])
            mensaje = (
                f"{fallos} actualizaciones seguidas fallando; se muestra el dato bueno de "
                f"{ultimo:%Y-%m-%d}. Error: {error}"
            )
            alertas.append(Alerta("fuente_caida", "alta", rid, mensaje))
        elif fallos > 0:
            alertas.append(Alerta("fallo_reciente", "baja", rid, f"falló la última vez: {error}"))
        if fila["resultado"] == "manual_vacia":
            plantilla = (receta.get("parametros") or {}).get("plantilla", "data/manual/")
            alertas.append(Alerta("manual_vacia", "baja", rid, f"llena {plantilla}"))
        for tipo, detalle in _avisos(fila.get("avisos")):
            alertas.append(Alerta(tipo, SEVERIDAD_AVISO.get(tipo, "media"), rid, detalle))
        alertas.extend(_vigencia(fila, receta, rezagos.get(rid), hoy))
    return sorted(alertas, key=lambda a: (ORDEN_SEVERIDAD[a.severidad], a.tipo, a.receta))


def _vigencia(fila: dict, receta: dict, rezago: int | None, hoy: pd.Timestamp) -> list[Alerta]:
    ultimo = fila.get("ultimo_dato")
    if ultimo is None or pd.isna(ultimo) or fila["resultado"] == "manual_vacia":
        return []
    limite = limite_de_vigencia(receta.get("frecuencia", ""), rezago)
    if limite is None:
        return []
    vence = pd.Timestamp(ultimo) + pd.Timedelta(days=limite)
    if hoy <= vence:
        return []
    return [Alerta("desactualizada", "media", fila["receta"],
                   f"el último dato es de {pd.Timestamp(ultimo):%Y-%m-%d}; con su frecuencia y "
                   f"rezago debería haber uno más reciente desde {vence:%Y-%m-%d}")]  # fmt: skip


def con_fechas(alertas: list[Alerta], anteriores: pd.DataFrame, hoy: pd.Timestamp) -> pd.DataFrame:
    """Tabla de alertas con la fecha en que apareció cada una (se conserva la de antes)."""
    desde_antes = dict(zip(anteriores["clave"], anteriores["desde"], strict=True)) if len(
        anteriores
    ) else {}  # fmt: skip
    filas = [
        {**asdict(a), "clave": a.clave, "desde": desde_antes.get(a.clave, hoy.normalize())}
        for a in alertas
    ]
    tabla = pd.DataFrame(filas, columns=COLUMNAS)
    tabla["desde"] = pd.to_datetime(tabla["desde"])
    return tabla


def nuevas(tabla: pd.DataFrame, hoy: pd.Timestamp) -> pd.DataFrame:
    """Alertas altas o medias que aparecieron hoy."""
    return tabla[(tabla["desde"] >= hoy.normalize()) & (tabla["severidad"] != "baja")]


def a_markdown(tabla: pd.DataFrame, hoy: pd.Timestamp) -> str:
    """Informe legible de las alertas activas."""
    conteo = tabla["severidad"].value_counts()
    lineas = [
        "# Alertas del monitor",
        "",
        f"Calculadas el {hoy:%Y-%m-%d}. Altas: {int(conteo.get('alta', 0))}, "
        f"medias: {int(conteo.get('media', 0))}, bajas: {int(conteo.get('baja', 0))}.",
        "",
    ]
    if tabla.empty:
        return "\n".join(lineas + ["Sin alertas activas."]) + "\n"
    lineas += ["| severidad | tipo | receta | desde | detalle |", "|---|---|---|---|---|"]
    for f in tabla.itertuples():
        detalle = str(f.mensaje).replace("|", "/").replace("\n", " ")
        lineas.append(
            f"| {f.severidad} | {TITULOS.get(f.tipo, f.tipo)} | {f.receta} | "
            f"{f.desde:%Y-%m-%d} | {detalle} |"
        )
    return "\n".join(lineas) + "\n"
