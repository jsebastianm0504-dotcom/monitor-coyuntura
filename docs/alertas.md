# Alertas del monitor

Calculadas el 2026-12-22. Altas: 0, medias: 7, bajas: 16.

| severidad | tipo | receta | desde | detalle |
|---|---|---|---|---|
| media | Serie desactualizada | seg_victimizacion | 2026-12-21 | el último dato es de 2023-01-01; con su frecuencia y rezago debería haber uno más reciente desde 2025-10-29 |
| media | Salto reciente | ext_cuenta_corriente | 2026-12-21 | 1 saltos de más de 4 d.e. en el último año (ext_cuenta_corriente/00 2026-04-01); 1 en toda la historia |
| media | Salto reciente | ext_exportaciones_tradicionales | 2026-12-21 | 2 saltos de más de 4 d.e. en el último año (ext_exportaciones_tradicionales_no_tradicionales/00 2026-01-01, ext_exportaciones_tradicionales_tradicionales/00 2026-01-01); 4 en toda la historia |
| media | Salto reciente | int_brent | 2026-12-22 | 7 saltos de más de 4 d.e. en el último año (int_brent/00 2026-07-23, int_brent/00 2026-10-02, int_brent/00 2026-11-04); 51 en toda la historia |
| media | Salto reciente | mer_tes_5a | 2026-12-21 | 1 saltos de más de 4 d.e. en el último año (mer_tes_5a/00 2025-12-22); 31 en toda la historia |
| media | Salto reciente | mer_trm | 2026-12-21 | 6 saltos de más de 4 d.e. en el último año (mer_trm/00 2026-11-20, mer_trm/00 2026-11-25, mer_trm/00 2026-11-28); 106 en toda la historia |
| media | Salto reciente | sec_emmet_produccion | 2026-12-21 | 1 saltos de más de 4 d.e. en el último año (sec_emmet_produccion/23 2026-03-01); 11 en toda la historia |
| baja | Fallo aislado | act_pib_ramas | 2026-12-22 | falló la última vez: HTTPError: 502 Server Error: Bad Gateway for url: https://www.dane.gov.co/files/operaciones/PIB/anex-ProduccionConstantes-IIItrim2026.xlsx |
| baja | Fallo aislado | act_pib_real | 2026-12-22 | falló la última vez: HTTPError: 502 Server Error: Bad Gateway for url: https://www.dane.gov.co/files/operaciones/PIB/anex-ProduccionConstantes-IIItrim2026.xlsx |
| baja | Fallo aislado | pre_ipc_sar | 2026-12-22 | falló la última vez: HTTPError: 502 Server Error: Bad Gateway for url: https://www.dane.gov.co/index.php/estadisticas-por-tema/precios-y-costos/indice-de-precios-al-consumidor-ipc |
| baja | Fallo aislado | pre_ipc_total | 2026-12-22 | falló la última vez: HTTPError: 502 Server Error: Bad Gateway for url: https://www.dane.gov.co/index.php/estadisticas-por-tema/precios-y-costos/indice-de-precios-al-consumidor-ipc |
| baja | Fallo aislado | seg_extorsion | 2026-12-22 | falló la última vez: LookupError: No se encontró enlace (patrón='C\\.S_DELICTIVO_MENSUAL_ANUAL_.*\\.xlsx', texto=None) en https://www.policia.gov.co/estadistica-delictiva |
| baja | Fallo aislado | seg_homicidio | 2026-12-22 | falló la última vez: LookupError: No se encontró enlace (patrón='C\\.S_DELICTIVO_MENSUAL_ANUAL_.*\\.xlsx', texto=None) en https://www.policia.gov.co/estadistica-delictiva |
| baja | Fallo aislado | seg_secuestro | 2026-12-22 | falló la última vez: LookupError: No se encontró enlace (patrón='C\\.S_DELICTIVO_MENSUAL_ANUAL_.*\\.xlsx', texto=None) en https://www.policia.gov.co/estadistica-delictiva |
| baja | Plantilla manual sin llenar | con_lideres_sociales | 2026-12-21 | llena data/manual/con_lideres_sociales.csv |
| baja | Plantilla manual sin llenar | con_masacres | 2026-12-21 | llena data/manual/con_masacres.csv |
| baja | Plantilla manual sin llenar | exp_analistas | 2026-12-21 | llena data/manual/exp_analistas.csv |
| baja | Plantilla manual sin llenar | exp_icc | 2026-12-21 | llena data/manual/exp_icc.csv |
| baja | Plantilla manual sin llenar | exp_ici | 2026-12-21 | llena data/manual/exp_ici.csv |
| baja | Plantilla manual sin llenar | fis_balance_gnc | 2026-12-21 | llena data/manual/fis_balance_gnc.csv |
| baja | Plantilla manual sin llenar | fis_calificacion | 2026-12-21 | llena data/manual/fis_calificacion.csv |
| baja | Plantilla manual sin llenar | fis_deuda_gnc | 2026-12-21 | llena data/manual/fis_deuda_gnc.csv |
| baja | Plantilla manual sin llenar | pre_expectativas_inflacion | 2026-12-21 | llena data/manual/pre_expectativas_inflacion.csv |
