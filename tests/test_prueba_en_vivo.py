"""La prueba en vivo registra errores por serie sin detenerse."""

import pandas as pd

from pipeline import prueba_en_vivo


def test_un_fallo_no_detiene_y_queda_en_el_informe(monkeypatch) -> None:
    def falla(receta: dict) -> pd.DataFrame:
        raise ConnectionError("sin red")

    monkeypatch.setitem(prueba_en_vivo.REGISTRO, "falso", falla)
    resultado = prueba_en_vivo.probar({"id": "x_prueba", "extractor": "falso"})
    assert resultado["resultado"] == "error"
    assert "ConnectionError" in resultado["error"]
    assert "x_prueba" in prueba_en_vivo.a_markdown([resultado])
