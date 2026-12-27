# Alertas del monitor

Calculadas el 2026-12-27. Altas: 4, medias: 6, bajas: 9.

| severidad | tipo | receta | desde | detalle |
|---|---|---|---|---|
| alta | Fuente caída varios días | mer_trm | 2026-12-27 | 3 actualizaciones seguidas fallando; se muestra el dato bueno de 2026-12-24. Error: ValueError: 1 filas con fecha posterior a hoy |
| alta | Fuente caída varios días | seg_extorsion | 2026-12-24 | 6 actualizaciones seguidas fallando; se muestra el dato bueno de 2026-10-01. Error: LookupError: No se encontró enlace (patrón='C\\.S_DELICTIVO_MENSUAL_ANUAL_.*\\.xlsx', texto=None) en https://www.policia.gov.co/estadistica-delictiva |
| alta | Fuente caída varios días | seg_homicidio | 2026-12-24 | 6 actualizaciones seguidas fallando; se muestra el dato bueno de 2026-10-01. Error: LookupError: No se encontró enlace (patrón='C\\.S_DELICTIVO_MENSUAL_ANUAL_.*\\.xlsx', texto=None) en https://www.policia.gov.co/estadistica-delictiva |
| alta | Fuente caída varios días | seg_secuestro | 2026-12-24 | 6 actualizaciones seguidas fallando; se muestra el dato bueno de 2026-10-01. Error: LookupError: No se encontró enlace (patrón='C\\.S_DELICTIVO_MENSUAL_ANUAL_.*\\.xlsx', texto=None) en https://www.policia.gov.co/estadistica-delictiva |
| media | Serie desactualizada | seg_victimizacion | 2026-12-21 | el último dato es de 2023-01-01; con su frecuencia y rezago debería haber uno más reciente desde 2025-10-29 |
| media | Salto reciente | ext_cuenta_corriente | 2026-12-21 | 1 saltos de más de 4 d.e. en el último año (ext_cuenta_corriente/00 2026-04-01); 1 en toda la historia |
| media | Salto reciente | ext_exportaciones_tradicionales | 2026-12-21 | 2 saltos de más de 4 d.e. en el último año (ext_exportaciones_tradicionales_no_tradicionales/00 2026-01-01, ext_exportaciones_tradicionales_tradicionales/00 2026-01-01); 4 en toda la historia |
| media | Salto reciente | int_brent | 2026-12-22 | 7 saltos de más de 4 d.e. en el último año (int_brent/00 2026-07-23, int_brent/00 2026-10-02, int_brent/00 2026-11-04); 51 en toda la historia |
| media | Salto reciente | mer_tes_5a | 2026-12-21 | 1 saltos de más de 4 d.e. en el último año (mer_tes_5a/00 2025-12-22); 31 en toda la historia |
| media | Salto reciente | sec_emmet_produccion | 2026-12-21 | 1 saltos de más de 4 d.e. en el último año (sec_emmet_produccion/23 2026-03-01); 11 en toda la historia |
| baja | Plantilla manual sin llenar | con_lideres_sociales | 2026-12-21 | llena data/manual/con_lideres_sociales.csv |
| baja | Plantilla manual sin llenar | con_masacres | 2026-12-21 | llena data/manual/con_masacres.csv |
| baja | Plantilla manual sin llenar | exp_analistas | 2026-12-21 | llena data/manual/exp_analistas.csv |
| baja | Plantilla manual sin llenar | exp_icc | 2026-12-21 | llena data/manual/exp_icc.csv |
| baja | Plantilla manual sin llenar | exp_ici | 2026-12-21 | llena data/manual/exp_ici.csv |
| baja | Plantilla manual sin llenar | fis_balance_gnc | 2026-12-21 | llena data/manual/fis_balance_gnc.csv |
| baja | Plantilla manual sin llenar | fis_calificacion | 2026-12-21 | llena data/manual/fis_calificacion.csv |
| baja | Plantilla manual sin llenar | fis_deuda_gnc | 2026-12-21 | llena data/manual/fis_deuda_gnc.csv |
| baja | Plantilla manual sin llenar | pre_expectativas_inflacion | 2026-12-21 | llena data/manual/pre_expectativas_inflacion.csv |
