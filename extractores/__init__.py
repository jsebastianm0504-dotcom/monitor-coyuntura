"""Extractores por fuente. Cada módulo expone `extraer(receta) -> pd.DataFrame` (contrato 1)."""

from extractores import anh, banrep, dane, dian, fred, policia

REGISTRO = {
    "banrep_sdmx": banrep.extraer,
    "banrep_suameca": banrep.extraer,
    "fred": fred.extraer,
    "dane_excel": dane.extraer,
    "policia_excel": policia.extraer,
    "dian_excel": dian.extraer,
    "anh_excel": anh.extraer,
}
