"""Avisos por GitHub: un issue con las alertas activas y un resumen semanal.

- Issue «Alertas del monitor»: se abre cuando hay alertas altas o medias, su cuerpo lista las
  activas, y cada alerta nueva se publica como comentario (GitHub avisa por correo a quien sigue
  el repositorio). Se cierra solo cuando ya no queda ninguna.
- Issue «Resumen semanal del monitor»: con --resumen-semanal se agrega un comentario con el
  estado de todas las fuentes. Sirve también para saber que el proceso sigue vivo.

Usa GITHUB_TOKEN y GITHUB_REPOSITORY (los pone GitHub Actions). Sin ellos solo escribe en el log.
Uso: python -m pipeline.notificar [--resumen-semanal]
"""

import argparse
import logging
import os
from datetime import UTC, datetime

import pandas as pd
import requests

from pipeline import alertas as al
from pipeline.actualizar import ALERTAS, ESTADO, leer_parquet

log = logging.getLogger("notificar")

API = "https://api.github.com"
TITULO_ALERTAS = "Alertas del monitor"
TITULO_RESUMEN = "Resumen semanal del monitor"
ICONOS = {"alta": "🔴", "media": "🟠", "baja": "⚪"}


class GitHub:
    """Cliente mínimo de la API de issues."""

    def __init__(self, repo: str, token: str, sesion: requests.Session | None = None) -> None:
        self.repo = repo
        self.sesion = sesion or requests.Session()
        self.sesion.headers.update({
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "monitor-coyuntura",
        })  # fmt: skip

    def _url(self, ruta: str) -> str:
        return f"{API}/repos/{self.repo}/{ruta}"

    def buscar_abierto(self, titulo: str) -> dict | None:
        """Issue abierto con ese título exacto (no incluye pull requests)."""
        respuesta = self.sesion.get(self._url("issues"), params={"state": "open", "per_page": 100})
        respuesta.raise_for_status()
        return next(
            (i for i in respuesta.json() if i["title"] == titulo and "pull_request" not in i), None
        )

    def crear(self, titulo: str, cuerpo: str) -> dict:
        respuesta = self.sesion.post(self._url("issues"), json={"title": titulo, "body": cuerpo})
        respuesta.raise_for_status()
        return respuesta.json()

    def editar(self, numero: int, **campos) -> None:
        self.sesion.patch(self._url(f"issues/{numero}"), json=campos).raise_for_status()

    def comentar(self, numero: int, texto: str) -> None:
        self.sesion.post(
            self._url(f"issues/{numero}/comments"), json={"body": texto}
        ).raise_for_status()


def lista_markdown(tabla: pd.DataFrame) -> str:
    """Viñetas con icono de severidad, tipo, receta y detalle."""
    return "\n".join(
        f"- {ICONOS.get(f.severidad, '')} **{al.TITULOS.get(f.tipo, f.tipo)}** · `{f.receta}` "
        f"(desde {pd.Timestamp(f.desde):%Y-%m-%d}): {f.mensaje}"
        for f in tabla.itertuples()
    )


def cuerpo_alertas(activas: pd.DataFrame, hoy: pd.Timestamp) -> str:
    return (
        f"Alertas altas y medias activas al {hoy:%Y-%m-%d}. Este issue lo mantiene el workflow "
        "«Actualizar datos»: se actualiza cada día y se cierra solo cuando no queda ninguna.\n\n"
        + lista_markdown(activas)
        + "\n\nDetalle completo en `docs/alertas.md` y en la página «Estado de fuentes» de la app."
    )


def sincronizar_alertas(github: GitHub, tabla: pd.DataFrame, hoy: pd.Timestamp) -> str:
    """Abre, actualiza o cierra el issue de alertas. Devuelve lo que hizo."""
    activas = tabla[tabla["severidad"] != "baja"]
    recientes = al.nuevas(tabla, hoy)
    issue = github.buscar_abierto(TITULO_ALERTAS)
    if activas.empty:
        if issue is None:
            return "sin alertas"
        github.comentar(issue["number"], "✅ Ya no hay alertas altas ni medias. Se cierra.")
        github.editar(issue["number"], state="closed")
        return "cerrado"
    cuerpo = cuerpo_alertas(activas, hoy)
    if issue is None:
        issue = github.crear(TITULO_ALERTAS, cuerpo)
        accion = "creado"
    else:
        github.editar(issue["number"], body=cuerpo)
        accion = "actualizado"
    if not recientes.empty and accion != "creado":
        github.comentar(issue["number"], "Alertas nuevas hoy:\n\n" + lista_markdown(recientes))
    return accion


def texto_resumen(estado: pd.DataFrame, tabla: pd.DataFrame, hoy: pd.Timestamp) -> str:
    """Resumen semanal: conteo por resultado, alertas y fuentes sin dato reciente."""
    conteo = estado["resultado"].value_counts()
    filas = " · ".join(f"{k}: {int(v)}" for k, v in conteo.items())
    altas = tabla[tabla["severidad"] == "alta"]
    medias = tabla[tabla["severidad"] == "media"]
    texto = [
        f"**Resumen al {hoy:%Y-%m-%d}.** El proceso diario está funcionando.",
        "",
        f"Fuentes: {filas}.",
        f"Alertas: {len(altas)} altas, {len(medias)} medias, "
        f"{int((tabla['severidad'] == 'baja').sum())} bajas.",
    ]
    if len(altas) + len(medias):
        texto += ["", lista_markdown(pd.concat([altas, medias]))]
    return "\n".join(texto)


def resumen_semanal(github: GitHub, estado: pd.DataFrame, tabla: pd.DataFrame, hoy) -> None:
    issue = github.buscar_abierto(TITULO_RESUMEN)
    if issue is None:
        issue = github.crear(
            TITULO_RESUMEN,
            "Cada lunes el workflow «Actualizar datos» agrega aquí un comentario con el estado "
            "del monitor. Si un lunes no aparece, revisa la pestaña Actions: el proceso pudo "
            "detenerse.",
        )
    github.comentar(issue["number"], texto_resumen(estado, tabla, hoy))


def main() -> None:
    """Punto de entrada de la línea de comandos."""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    parser = argparse.ArgumentParser(description="Avisos del monitor por GitHub")
    parser.add_argument("--resumen-semanal", action="store_true")
    args = parser.parse_args()
    hoy = pd.Timestamp(datetime.now(UTC).date())
    tabla = leer_parquet(ALERTAS, al.COLUMNAS)
    token, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
    if not token or not repo:
        log.info("Sin GITHUB_TOKEN/GITHUB_REPOSITORY: %d alertas, no se notifica", len(tabla))
        return
    github = GitHub(repo, token)
    log.info("Issue de alertas: %s", sincronizar_alertas(github, tabla, hoy))
    if args.resumen_semanal:
        resumen_semanal(github, leer_parquet(ESTADO, []), tabla, hoy)
        log.info("Resumen semanal publicado")


if __name__ == "__main__":
    main()
