"""Copia un .xlsx quitando sus nombres definidos.

Algunos anexos del DANE (p. ej. anex-IMP-sep2026.xlsx) traen nombres definidos rotos
(`#N/A`) que hacen fallar a openpyxl. Los nombres no contienen datos, así que se eliminan.

Uso: python herramientas/arreglar_nombres.py origen.xlsx destino.xlsx
"""

import re
import sys
import zipfile
from pathlib import Path


def quitar_nombres_definidos(origen: Path, destino: Path) -> None:
    """Escribe en `destino` una copia de `origen` sin el bloque <definedNames>."""
    with (
        zipfile.ZipFile(origen) as zin,
        zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as zout,
    ):
        for item in zin.infolist():
            datos = zin.read(item.filename)
            if item.filename == "xl/workbook.xml":
                datos = re.sub(rb"<definedNames>.*?</definedNames>", b"", datos, flags=re.S)
            zout.writestr(item, datos)


if __name__ == "__main__":
    quitar_nombres_definidos(Path(sys.argv[1]), Path(sys.argv[2]))
