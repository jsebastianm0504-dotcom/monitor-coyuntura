"""Prueba en vivo de los extractores: corre cada receta verificada y resume el resultado.

No guarda datos; escribe docs/prueba_en_vivo.md con filas, fechas y errores por serie.
Uso: python -m pipeline.prueba_en_vivo
"""

import logging
import time
from datetime import UTC, datetime
from pathlib import Path

import yaml

from extractores import REGISTRO
from extractores.comun import validar_contrato

RAIZ = Path(__file__).resolve().parents[1]
log = logging.getLogger("prueba_en_vivo")


def probar(receta: dict) -> dict:
    """Ejecuta un extractor y devuelve un resumen; un fallo no detiene a las demás series."""
    inicio = time.monotonic()
    try:
        df = REGISTRO[receta["extractor"]](receta)
        validar_contrato(df)
        nacional = df[df["territorio"] == "00"]
        ref = nacional if not nacional.empty else df
        ultima = ref.sort_values("fecha").iloc[-1]
        return {
            "id": receta["id"], "resultado": "ok", "filas": len(df), "series": df["id"].nunique(),
            "territorios": df["territorio"].nunique(), "desde": f"{df['fecha'].min():%Y-%m-%d}",
            "hasta": f"{df['fecha'].max():%Y-%m-%d}", "ultimo": f"{ultima['valor']:.6g}",
            "segundos": round(time.monotonic() - inicio), "error": "",
        }  # fmt: skip
    except Exception as error:  # noqa: BLE001 - se registra y se sigue con la siguiente fuente
        log.exception("Falló %s", receta["id"])
        segundos = round(time.monotonic() - inicio)
        texto = str(error)
        mensaje = (
            f"{type(error).__name__}: {texto[:120]} … {texto[-200:]}"
            if len(texto) > 320
            else f"{type(error).__name__}: {texto}"
        )
        return {"id": receta["id"], "resultado": "error", "segundos": segundos, "error": mensaje}


def a_markdown(resultados: list[dict]) -> str:
    """Tabla Markdown con el resumen de la prueba."""
    ok = sum(r["resultado"] == "ok" for r in resultados)
    lineas = [
        "# Prueba en vivo de los extractores",
        "",
        f"Ejecutada el {datetime.now(UTC):%Y-%m-%d %H:%M} UTC en GitHub Actions. "
        f"{ok} de {len(resultados)} recetas verificadas funcionaron.",
        "",
        "| id | resultado | filas | series | territorios | desde | hasta | último | seg | error |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in resultados:
        campos = ["id", "resultado", "filas", "series", "territorios", "desde", "hasta", "ultimo",
                  "segundos", "error"]  # fmt: skip
        lineas.append("| " + " | ".join(str(r.get(c, "")).replace("|", "/") for c in campos) + " |")
    return "\n".join(lineas) + "\n"


def main() -> None:
    """Corre todas las recetas verificadas y escribe el informe."""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    recetas = yaml.safe_load((RAIZ / "config" / "series.yaml").read_text(encoding="utf-8"))[
        "series"
    ]
    resultados = [probar(r) for r in recetas if r["estado"] == "verificado"]
    (RAIZ / "docs" / "prueba_en_vivo.md").write_text(a_markdown(resultados), encoding="utf-8")
    log.info("Listo: %d ok de %d", sum(r["resultado"] == "ok" for r in resultados), len(resultados))


if __name__ == "__main__":
    main()
