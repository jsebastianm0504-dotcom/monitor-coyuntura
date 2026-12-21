# Verificación de fuentes (Fase 1)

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

## Evidencia BanRep (consulta del 2026-12-20)

Consulta: `?startPeriod=2026-10&endPeriod=2026-12&dimensionAtObservation=TIME_PERIOD&detail=full&format=csv`

```
DF_TRM  → D,COP,USD,...,2026-12-19,3445.69 ... 2026-12-21,3445.69   (columna de valor: OBS_VALUE)
DF_TPM  → COL,D,IRCBRM01,PA,...,2026-12-18,12.25
DF_TES  → COL,D,TES_10Y_COP,PP,...,2026-12-11,13.35 | TES_1Y_COP 12.95 | TES_5Y_COP 13.26
```

Nota: la TRM trae una fila por día calendario (repite el valor en fines de semana y festivos).

## Decisiones del usuario (2026-12-21)

1. Se usa el servicio interno del portal de BanRep (suameca) para las series que no están en SDMX.
2. Inflación básica (sin alimentos ni regulados): fuente DANE, desde 2019-01.
3. Licencias de construcción: solo la cobertura de 77 municipios, sin empalmar.
4. Importaciones CUODE: la serie anual tal como la publica el DANE.
5. Masacres y líderes sociales: fuente Defensoría del Pueblo (falta verificar su publicación de masacres).

## Cómo se descargó (Fase 1)

El espacio de trabajo de Claude no llega a estos dominios. La verificación se hizo con el
navegador integrado de la app de escritorio, en el computador del usuario y con su permiso.
Las muestras de BanRep quedaron en `tests/fixtures/banrep/`. Los Excel del DANE no se
versionan (pesan 0,3–2 MB); en la Fase 2 se guardarán recortes pequeños como fixtures.

## Enlaces encontrados

| Serie(s) | Fuente | URL o endpoint | Formato | Estado |
|---|---|---|---|---|
| TRM | BanRep SDMX | `totoro.banrep.gov.co/sdmx/rest/data/BANREP.CIE,DF_TRM,1.0/` | CSV | **verificado**: 12.809 obs. diarias, 1991-11-27 a 2026-12-21 (incluye fines de semana con el valor vigente) |
| Tasa de política monetaria | BanRep SDMX | `.../BANREP.CIE,DF_TPM,1.0/` | CSV | **verificado**: diaria desde 1999-01-04 (10.210 obs.) y mensual (335 obs.); 12,25 % al 2026-12-18 |
| TES 1, 5 y 10 años | BanRep SDMX | `.../BANREP.CIE,DF_TES,1.0/` | CSV | **verificado**: medidas `TES_{1,5,10}Y_COP` y `TES_{1,5,10}Y_RVU` (UVR), frecuencias D/W/M desde 2003-01-02 |
| PIB real y por ramas | DANE | `/files/operaciones/PIB/anex-ProduccionConstantes-IIItrim2026.xlsx` | xlsx | **verificado**: Cuadro 1 = 12 ramas, originales; Cuadro 4 = 12 ramas, desestacionalizado. Formato ancho (años en fila 6, trimestres I–IV en fila 7, desde 2005) |
| PIB por componentes del gasto | DANE | `/files/operaciones/PIB/anex-GastoConstantes-IIItrim2026.xlsx` | xlsx | **verificado**: Cuadro 1 originales, Cuadro 2 desestacionalizado; formato ancho trimestral |
| ISE | DANE | `/files/operaciones/ISE/anex-ISE-9actividades-oct2026.xlsx` | xlsx | **verificado**: Cuadro 1 originales, Cuadro 2 desestacionalizado, Cuadro 3 tendencia-ciclo; ancho (años fila 5, meses fila 6, desde 2005) |
| PIB departamental | DANE | `/files/operaciones/PIB/anex-PIBDep-departamento-2025pr.xlsx` | xlsx | **verificado**: Cuadro 1 precios corrientes, Cuadro 2 volumen (ref. 2015), 2005–2025pr |
| IPI | DANE | `/files/operaciones/IPI/anex-IPI-oct2026.xlsx` | xlsx | **verificado**: hoja 3 en formato largo (código, año, mes, descripción, índice; base 2018=100, desde 2014). Total = código `T_IPI` |
| EMMET | DANE | `/files/operaciones/EMMET/anex-EMMET-EnfoqueTerritorial-oct2026.xlsx` | xlsx | **verificado**: hoja "13. Índices Departamentos" para series; hojas 1–12 son variaciones del mes |
| EMC | DANE | `/files/operaciones/EMC/anex-EMC-ComercioalpormenorDep-oct2026.xlsx` | xlsx | **verificado**: hoja 3.2 = índices de ventas reales por departamento; 3.3 = personal ocupado |
| Licencias (ELIC) | DANE | `/files/operaciones/ELIC/anex-ELIC-SerieCoberGeo-oct2026.xlsx` | xlsx | **verificado**: hoja "1. Área aprobada", mensual desde 2005, columnas por cobertura (77, 88, 302 municipios y Nacional). **Quiebre de cobertura**: elegir una sola columna |
| IPC total y divisiones | DANE | `/files/operaciones/IPC/nov2026/anex-IPC-Indices-nov2026.xlsx`, `anex-IPC-Variacion-nov2026.xlsx` | xlsx | **verificado solo el total**: índice empalmado 2003–2026 (base dic 2018=100), formato meses × años. Las divisiones de gasto no están en estos anexos: **pendiente** |
| IPC sin alimentos ni regulados | DANE (el catálogo dice BanRep) | `/files/operaciones/IPC/nov2026/anex-IPC-sinAlimentosRegulados-nov2026.xlsx` | xlsx | **verificado**: hoja 2, formato largo (año, mes, índice, var. mensual/año corrido/anual), **solo desde enero de 2019** |
| Desempleo, ocupación, TGP | DANE GEIH | `/files/operaciones/GEIH/anex-GEIH-oct2026.xlsx`, `anex-GEIH-Desestacionalizado-oct2026.xlsx` | xlsx | **verificado**: hoja "Total nacional" mensual desde 2001 (TGP, TO, TD por filas; años y meses en columnas). El desestacionalizado trae Total nacional y 13 ciudades |
| Informalidad | DANE GEIH | `/files/operaciones/GEIH/anex-GEIHEISS-ago-oct2026.xlsx` | xlsx | **verificado**: hoja "Prop informalidad" (13 y 23 ciudades) y "Total nacional" (ocupados formales e informales). El nombre cambia con cada trimestre móvil |
| Exportaciones (total, tradicionales) | DANE | `/files/operaciones/EXPORTACIONES/anex-EXPORTACIONES-SerieCafeCarbonPetroleoNotradicionales-oct2026.xlsx` | xlsx | **verificado**: hoja "Tra y Notra", mensual desde 1992-01, miles de USD FOB y toneladas por producto |
| Importaciones CUODE | DANE | `/files/operaciones/IMP/anex-IMP-ImpoClasiCUODE-sep2026.xlsx` | xlsx | **no sirve para la serie mensual**: es **anual** (1999–2026). Buscar la CUODE mensual en `anex-IMP-sep2026.xlsx`: **pendiente** |
| Balanza comercial | DANE | `/files/operaciones/BCOM/anex-BCOM-Mensual-sep2026.xlsx` | xlsx | **verificado**: formato largo mensual desde 2007-01 (exportaciones, importaciones, balanza; millones de USD) |
| Pobreza monetaria, extrema, Gini | DANE | `/files/operaciones/PM/anex-PM-TotalNacional-2025.xlsx`, `anex-PMDepartamental-2025.xlsx` | xlsx | **verificado**: nacional 2012–2025 (grandes dominios y 23 ciudades); departamental **solo 2021–2025 y solo 23 departamentos + Bogotá** (no los 32). Hojas: incidencia, pobreza extrema, Gini, ingreso per cápita |
| IPM | DANE | `/files/operaciones/PM/anex-PMultidimensional-Departamental-2025.xlsx` | xlsx | **verificado**: hoja `IPM_Departamentos`, 2018–2025 |
| Victimización y percepción | DANE ECSC | `/files/operaciones/ECSC/anex-ECSC-2024.xlsx` | xlsx | **verificado**: Cuadro 1 indicadores principales; **un año por archivo** (victimización del año 2023), la serie se arma juntando anexos anuales |
| Proyecciones de población | DANE | `/files/censo2018/proyecciones-de-poblacion/Departamental/PPED-AreaSexoEdadDep-2018-2050_VP.xlsx` | xlsx | **verificado**: hoja `PobDepartamentalxÁreaSexoEdad`, formato largo (DP, DPNOM, AÑO, ÁREA, TOTAL…), 2018–2050; usar filas con ÁREA = Total |
| Homicidio, extorsión, secuestro | Policía | `policia.gov.co/sites/default/files/C.S_DELICTIVO_MENSUAL_ANUAL_2020_2026.xlsx` (40 MB) | xlsx | **verificado**: Cuadro 2 homicidio intencional, Cuadro 8 extorsión, Cuadro 11 retención ilegal (secuestro). Filas = departamento y municipio **con código DIVIPOLA** (`05 - ANTIOQUIA`, `05001 - Medellín`); columnas = año → mes → arma o medio. Solo 2020–2026 |
| Hurto a personas | Policía | mismo archivo | xlsx | **pendiente**: el Cuadro 10 trae "hurtos en todas sus modalidades", sin separar hurto a personas |
| Cartera, calidad de cartera | Superfinanciera | página `superfinanciera.gov.co/publicaciones/10115251/` | ? | **pendiente**: la página no expone archivos descargables (el contenido parece un tablero embebido) |
| Recaudo tributario | DIAN | `dian.gov.co/dian/cifras/EstadisticasRecaudo/Recaudo-mensual-por-tipo-de-impuesto-2000-2026.zip` (138 KB) | zip con Excel | **verificado**: una hoja, formato largo (Año, Mes) × columnas por impuesto (renta, IVA, etc.), millones de pesos, enero 2000 a octubre 2026. El nombre de la hoja cambia con el mes de corte. También existe `Recaudo-bruto-por-seccionales-y-tipo-de-impuesto-2005-2026.xlsx` (212 KB) |
| Deuda bruta y neta GNC | MinHacienda | página `minhacienda.gov.co/.../gobierno-nacional-central/deuda` | xlsx (Liferay) | **manual**: la serie publicada es **trimestral** ("Deuda trimestral GNC PIB Móvil 3T2026"), no mensual; y el sitio activó un bloqueo antibots (Radware) al navegar. No se intenta esquivar |
| Producción de petróleo | ANH | `anh.gov.co/documents/33830/Producción_Fiscalizada_Crudo_2026_9x9dS8I.xlsx` (63 KB) | xlsx | **verificado**: un archivo por año (2013–2026, sufijo aleatorio; buscar por el texto del enlace). Hoja única por **campo** (departamento, municipio, operadora, campo, contrato) × meses, en barriles por día calendario. 2026 llega hasta septiembre. **Trae nombres, no códigos DIVIPOLA**: hay que mapearlos |

Las rutas DANE son relativas a `https://www.dane.gov.co`.

## Lote 2 (búsqueda del 2026-12-21)

| Serie(s) | Fuente | URL o endpoint | Formato | Estado |
|---|---|---|---|---|
| Precio del Brent | FRED (datos de la EIA) | `fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU` | CSV | **verificado**: 10.325 obs. diarias, 1987-05-20 a 2026-12-15 (83,33 USD) |
| Tasa de fondos federales | FRED | `fredgraph.csv?id=DFEDTARU` y `DFEDTARL` (límites del rango) | CSV | **verificado**: desde 2008-12-16; 4,25 % (techo) al 2026-12-20. FRED devuelve 403 si las consultas van muy seguidas: pausar varios segundos o usar la API con clave |
| Cuenta corriente | BanRep (backend del portal) | `suameca.banrep.gov.co/estadisticas-economicas-back/rest/estadisticaEconomicaRestService/consultaInformacionSerieXTipoDato?idSerie=15136` | JSON | **verificado** (campo `data` = pares [epoch ms, valor]; último: 2026-09-30, −6.964,74 millones USD), **pero no documentado**: serie 15136, trimestral 2000T1–2026T3, millones de USD. Menú 414001 lista cuenta corriente, financiera, ingreso primario y secundario |
| IED, IPC sin alimentos, inflación básica, tasas de colocación | BanRep (backend del portal) | mismo servicio | JSON | **pendiente**: falta ubicar los `idSerie` |
| Importaciones CUODE mensual | DANE | `/files/operaciones/IMP/anex-IMP-sep2026.xlsx` (1,7 MB) | xlsx | **verificado, pero no es serie**: Cuadro A13 (CUODE) y A11 (departamento de destino) traen solo el mes y el acumulado del año actual vs. el anterior. El archivo tiene **nombres definidos rotos** (`#N/A`) que tumban openpyxl: hay que limpiarlos antes de leer |
| IPC por divisiones | DANE | página "IPC grupos de gasto" | ? | **pendiente** |
| Desplazamiento forzado | Unidad para las Víctimas | portal `datospaz.unidadvictimas.gov.co` (boletines PDF) | PDF | **pendiente**: falta una fuente estructurada |
| Hectáreas de coca | UNODC-SIMCI / Observatorio de Drogas | informes PDF | PDF | **pendiente**: falta una fuente estructurada |
