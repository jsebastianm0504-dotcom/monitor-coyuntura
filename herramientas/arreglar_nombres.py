"""Copia un xlsx quitando <definedNames> (nombres rotos como '#N/A' que tumban openpyxl)."""
import re, sys, zipfile
src, dst = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
    for item in zi.infolist():
        data = zi.read(item.filename)
        if item.filename == "xl/workbook.xml":
            data = re.sub(rb"<definedNames>.*?</definedNames>", b"", data, flags=re.S)
        zo.writestr(item, data)
