"""Crea un fixture de prueba copiando las primeras filas de una hoja de un Excel real.

Copia solo valores (sin formato) y conserva el nombre de la hoja.
Uso: python herramientas/recortar_excel.py origen.xlsx "Nombre hoja" filas destino.xlsx
"""

import sys
from pathlib import Path

import openpyxl


def recortar(origen: Path, hoja: str, filas: int, destino: Path) -> None:
    """Escribe en `destino` las primeras `filas` filas de `hoja`."""
    libro = openpyxl.load_workbook(origen, read_only=True, data_only=True)
    fuente = libro[hoja]
    nuevo = openpyxl.Workbook()
    hoja_nueva = nuevo.active
    hoja_nueva.title = fuente.title
    for fila in fuente.iter_rows(max_row=filas, values_only=True):
        hoja_nueva.append(list(fila))
    destino.parent.mkdir(parents=True, exist_ok=True)
    nuevo.save(destino)


if __name__ == "__main__":
    recortar(Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), Path(sys.argv[4]))
