"""Pruebas del workflow diario (estructura, no ejecución)."""

from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
WORKFLOW = RAIZ / ".github" / "workflows" / "actualizar.yml"

pytestmark = pytest.mark.skipif(
    not WORKFLOW.exists(), reason="copia sin la carpeta .github (está en GitHub)"
)


def cargar() -> dict:
    with open(WORKFLOW, encoding="utf-8") as archivo:
        return yaml.safe_load(archivo)


def test_horario_y_disparo_manual():
    disparadores = cargar()[True]  # YAML lee la clave "on" como True
    assert disparadores["schedule"] == [{"cron": "0 11 * * *"}]
    assert "workflow_dispatch" in disparadores


def test_permiso_de_escritura_y_sin_ejecuciones_simultaneas():
    flujo = cargar()
    assert flujo["permissions"] == {"contents": "write", "issues": "write"}
    assert flujo["concurrency"]["cancel-in-progress"] is False


def test_corre_el_pipeline_y_solo_guarda_datos():
    pasos = cargar()["jobs"]["actualizar"]["steps"]
    comandos = "\n".join(p.get("run", "") for p in pasos)
    assert "python -m pipeline.actualizar" in comandos
    assert "git add data/processed docs/estado_fuentes.md" in comandos
    assert "git diff --cached --quiet" in comandos
    pipeline = next(p for p in pasos if p.get("id") == "pipeline")
    assert pipeline["env"]["FRED_API_KEY"] == "${{ secrets.FRED_API_KEY }}"


def test_avisa_por_github_con_resumen_los_lunes():
    pasos = cargar()["jobs"]["actualizar"]["steps"]
    aviso = next(p for p in pasos if "notificar" in p.get("run", ""))
    assert "--resumen-semanal" in aviso["run"]
    assert aviso["env"]["GITHUB_TOKEN"] == "${{ secrets.GITHUB_TOKEN }}"
    assert aviso["if"].startswith("always()")
