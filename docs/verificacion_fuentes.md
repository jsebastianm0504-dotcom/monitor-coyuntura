# Verificación de fuentes (Fase 1, en curso)

Estados: **verificado** (descargado y leído), **enlace verificado** (la URL responde 200, sin descargar aún),
**pendiente** (página encontrada, falta el archivo exacto), **manual** (sin acceso estable).

Fecha de la revisión: 2026-12-20.

## Hallazgos técnicos

- **DANE**: los nombres de los anexos cambian cada publicación (`anex-IPC-Indices-nov2026.xlsx`).
  El extractor debe leer la página de la operación y tomar el enlace por su texto o patrón,
  no usar una URL fija.
- **Policía**: los archivos también cambian de sufijo (`..._3.xlsx`, `..._4.xlsx`). Mismo enfoque.
  En 2025 la Policía adoptó la clasificación ICCS del DANE y renombró algunos delitos:
  posible **quiebre de serie** que hay que registrar en las recetas.
- **BanRep**: hay una API oficial SDMX 3.1 (`https://totoro.banrep.gov.co/sdmx/rest/`) con salida
  CSV, pero solo cubre TRM, TPM, IBR, DTF, TIB, UVR, TES cero cupón, COLCAP y agregados
  monetarios. Para IPC básico, balanza de pagos y tasas de colocación falta otra ruta.

## Enlaces encontrados

| Serie(s) | Fuente | URL o endpoint | Formato | Estado |
|---|---|---|---|---|
| TRM | BanRep SDMX | `totoro.banrep.gov.co/sdmx/rest/data/BANREP.CIE,DF_TRM,1.0/` | CSV | pendiente de descarga |
| Tasa de política monetaria | BanRep SDMX | `.../BANREP.CIE,DF_TPM,1.0/` | CSV | pendiente de descarga |
| TES 1, 5 y 10 años | BanRep SDMX | `.../BANREP.CIE,DF_TES,1.0/` | CSV | pendiente de descarga |
| PIB real y por ramas | DANE | `/files/operaciones/PIB/anex-ProduccionConstantes-IIItrim2026.xlsx` | xlsx | enlace verificado |
| PIB por componentes del gasto | DANE | `/files/operaciones/PIB/anex-GastoConstantes-IIItrim2026.xlsx` | xlsx | enlace verificado |
| ISE | DANE | `/files/operaciones/ISE/anex-ISE-9actividades-oct2026.xlsx` | xlsx | enlace verificado |
| PIB departamental | DANE | `/files/operaciones/PIB/anex-PIBDep-departamento-2025pr.xlsx` | xlsx | enlace verificado |
| IPI | DANE | `/files/operaciones/IPI/anex-IPI-oct2026.xlsx` | xlsx | enlace verificado |
| EMMET | DANE | `/files/operaciones/EMMET/anex-EMMET-EnfoqueTerritorial-oct2026.xlsx` | xlsx | enlace verificado |
| EMC | DANE | `/files/operaciones/EMC/anex-EMC-ComercioalpormenorDep-oct2026.xlsx` | xlsx | enlace verificado |
| Licencias (ELIC) | DANE | `/files/operaciones/ELIC/anex-ELIC-SerieCoberGeo-oct2026.xlsx` | xlsx | enlace verificado |
| IPC total y divisiones | DANE | `/files/operaciones/IPC/nov2026/anex-IPC-Indices-nov2026.xlsx`, `anex-IPC-Variacion-nov2026.xlsx` | xlsx | enlace verificado |
| IPC sin alimentos ni regulados | DANE (el catálogo dice BanRep) | `/files/operaciones/IPC/nov2026/anex-IPC-sinAlimentosRegulados-nov2026.xlsx` | xlsx | enlace verificado |
| Desempleo, ocupación, TGP | DANE GEIH | `/files/operaciones/GEIH/anex-GEIH-oct2026.xlsx`, `anex-GEIH-Desestacionalizado-oct2026.xlsx` | xlsx | enlace verificado |
| Informalidad | DANE GEIH | `/files/operaciones/GEIH/anex-GEIHEISS-ago-oct2026.xlsx` | xlsx | enlace verificado |
| Exportaciones (total, tradicionales) | DANE | `/files/operaciones/EXPORTACIONES/anex-EXPORTACIONES-SerieCafeCarbonPetroleoNotradicionales-oct2026.xlsx` | xlsx | enlace verificado |
| Importaciones CUODE | DANE | `/files/operaciones/IMP/anex-IMP-ImpoClasiCUODE-sep2026.xlsx` | xlsx | enlace verificado |
| Balanza comercial | DANE | `/files/operaciones/BCOM/anex-BCOM-Mensual-sep2026.xlsx` | xlsx | enlace verificado |
| Pobreza monetaria, extrema, Gini | DANE | `/files/operaciones/PM/anex-PM-TotalNacional-2025.xlsx`, `anex-PMDepartamental-2025.xlsx` | xlsx | enlace verificado |
| IPM | DANE | `/files/operaciones/PM/anex-PMultidimensional-Departamental-2025.xlsx` | xlsx | enlace verificado |
| Victimización y percepción | DANE ECSC | `/files/operaciones/ECSC/anex-ECSC-2024.xlsx` | xlsx | enlace verificado |
| Proyecciones de población | DANE | `/files/censo2018/proyecciones-de-poblacion/Departamental/PPED-AreaSexoEdadDep-2018-2050_VP.xlsx` | xlsx | enlace verificado |
| Homicidio, hurto a personas, extorsión, secuestro | Policía | `policia.gov.co/sites/default/files/C.S_DELICTIVO_MENSUAL_ANUAL_2020_2026.xlsx` | xlsx | enlace verificado |
| Cartera, calidad de cartera | Superfinanciera | página `superfinanciera.gov.co/publicaciones/10115251/` | ? | pendiente |
| Recaudo tributario | DIAN | página `dian.gov.co/dian/cifras/Paginas/EstadisticasRecaudo.aspx` | ? | pendiente |
| Deuda bruta y neta GNC | MinHacienda | página `minhacienda.gov.co/politica-fiscal/cifras-de-politica-fiscal/gobierno-nacional-central/deuda` | ? | pendiente |
| Producción de petróleo | ANH | página de estadísticas de producción de `anh.gov.co` | ? | pendiente |

Las rutas DANE son relativas a `https://www.dane.gov.co`.
