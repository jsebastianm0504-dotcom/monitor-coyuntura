# Estado de las fuentes

Actualizado el 2026-12-22 11:40 UTC. aviso: 6, error_conserva: 7, manual_vacia: 9, ok: 27.

`error_conserva` = la fuente falló y se muestra el último dato bueno. `manual_vacia` = la plantilla de data/manual/ no tiene datos todavía.

| receta | resultado | último dato | última descarga exitosa | filas | error o aviso |
|---|---|---|---|---|---|
| act_ise | ok | 2026-10-01 | 2026-12-22 | 262 |  |
| act_pib_dep | ok | 2025-01-01 | 2026-12-22 | 693 |  |
| act_pib_gasto | ok | 2026-07-01 | 2026-12-22 | 435 |  |
| act_pib_ramas | error_conserva | 2026-07-01 | 2026-12-21 | 1044 | HTTPError: 502 Server Error: Bad Gateway for url: https://www.dane.gov.co/files/operaciones/PIB/anex-ProduccionConstantes-IIItrim2026.xlsx |
| act_pib_real | error_conserva | 2026-07-01 | 2026-12-21 | 87 | HTTPError: 502 Server Error: Bad Gateway for url: https://www.dane.gov.co/files/operaciones/PIB/anex-ProduccionConstantes-IIItrim2026.xlsx |
| con_lideres_sociales | manual_vacia |  |  | 0 |  |
| con_masacres | manual_vacia |  |  | 0 |  |
| exp_analistas | manual_vacia |  |  | 0 |  |
| exp_icc | manual_vacia |  |  | 0 |  |
| exp_ici | manual_vacia |  |  | 0 |  |
| ext_balanza_comercial | ok | 2026-09-01 | 2026-12-22 | 237 |  |
| ext_cuenta_corriente | aviso | 2026-07-01 | 2026-12-22 | 107 | salto: 1 saltos de más de 4 d.e. en el último año (ext_cuenta_corriente/00 2026-04-01); 1 en toda la historia |
| ext_exportaciones | ok | 2026-09-01 | 2026-12-22 | 237 |  |
| ext_exportaciones_tradicionales | aviso | 2026-10-01 | 2026-12-22 | 836 | salto: 2 saltos de más de 4 d.e. en el último año (ext_exportaciones_tradicionales_no_tradicionales/00 2026-01-01, ext_exportaciones_tradicionales_tradicionales/00 2026-01-01); 4 en toda la historia |
| ext_importaciones_cuode | ok | 2026-01-01 | 2026-12-22 | 112 |  |
| fis_balance_gnc | manual_vacia |  |  | 0 |  |
| fis_calificacion | manual_vacia |  |  | 0 |  |
| fis_deuda_gnc | manual_vacia |  |  | 0 |  |
| fis_recaudo_bruto | ok | 2026-10-01 | 2026-12-22 | 322 |  |
| int_brent | aviso | 2026-12-15 | 2026-12-22 | 9152 | salto: 7 saltos de más de 4 d.e. en el último año (int_brent/00 2026-07-23, int_brent/00 2026-10-02, int_brent/00 2026-11-04); 51 en toda la historia |
| int_fed_piso | ok | 2026-12-21 | 2026-12-22 | 6580 |  |
| int_fed_techo | ok | 2026-12-21 | 2026-12-22 | 6580 |  |
| lab_desempleo | ok | 2026-10-01 | 2026-12-22 | 310 |  |
| lab_desempleo_desest | ok | 2026-10-01 | 2026-12-22 | 310 |  |
| lab_informalidad | ok | 2026-10-01 | 2026-12-22 | 68 |  |
| lab_ocupacion | ok | 2026-10-01 | 2026-12-22 | 310 |  |
| lab_tgp | ok | 2026-10-01 | 2026-12-22 | 310 |  |
| mer_tes_10a | ok | 2026-12-18 | 2026-12-22 | 5829 |  |
| mer_tes_1a | ok | 2026-12-18 | 2026-12-22 | 5829 |  |
| mer_tes_5a | aviso | 2026-12-18 | 2026-12-22 | 5829 | salto: 1 saltos de más de 4 d.e. en el último año (mer_tes_5a/00 2025-12-22); 31 en toda la historia |
| mer_tpm | ok | 2026-12-22 | 2026-12-22 | 10214 |  |
| mer_trm | aviso | 2026-12-22 | 2026-12-22 | 12810 | salto: 6 saltos de más de 4 d.e. en el último año (mer_trm/00 2026-11-20, mer_trm/00 2026-11-25, mer_trm/00 2026-11-28); 106 en toda la historia |
| pre_expectativas_inflacion | manual_vacia |  |  | 0 |  |
| pre_ipc_sar | error_conserva | 2026-11-01 | 2026-12-21 | 95 | HTTPError: 502 Server Error: Bad Gateway for url: https://www.dane.gov.co/index.php/estadisticas-por-tema/precios-y-costos/indice-de-precios-al-consumidor-ipc |
| pre_ipc_total | error_conserva | 2026-11-01 | 2026-12-21 | 287 | HTTPError: 502 Server Error: Bad Gateway for url: https://www.dane.gov.co/index.php/estadisticas-por-tema/precios-y-costos/indice-de-precios-al-consumidor-ipc |
| sec_emc_ventas | ok | 2026-10-01 | 2026-12-22 | 564 |  |
| sec_emmet_produccion | aviso | 2026-10-01 | 2026-12-22 | 1378 | salto: 1 saltos de más de 4 d.e. en el último año (sec_emmet_produccion/23 2026-03-01); 11 en toda la historia |
| sec_ipi | ok | 2026-10-01 | 2026-12-22 | 154 |  |
| sec_licencias_area | ok | 2026-10-01 | 2026-12-22 | 262 |  |
| sec_petroleo | ok | 2026-09-01 | 2026-12-22 | 3294 |  |
| seg_extorsion | error_conserva | 2026-10-01 | 2026-12-21 | 93316 | LookupError: No se encontró enlace (patrón='C\\.S_DELICTIVO_MENSUAL_ANUAL_.*\\.xlsx', texto=None) en https://www.policia.gov.co/estadistica-delictiva |
| seg_homicidio | error_conserva | 2026-10-01 | 2026-12-21 | 93316 | LookupError: No se encontró enlace (patrón='C\\.S_DELICTIVO_MENSUAL_ANUAL_.*\\.xlsx', texto=None) en https://www.policia.gov.co/estadistica-delictiva |
| seg_secuestro | error_conserva | 2026-10-01 | 2026-12-21 | 93316 | LookupError: No se encontró enlace (patrón='C\\.S_DELICTIVO_MENSUAL_ANUAL_.*\\.xlsx', texto=None) en https://www.policia.gov.co/estadistica-delictiva |
| seg_victimizacion | ok | 2023-01-01 | 2026-12-22 | 1 |  |
| soc_gini | ok | 2025-01-01 | 2026-12-22 | 152 |  |
| soc_ipm | ok | 2025-01-01 | 2026-12-22 | 264 |  |
| soc_poblacion | ok | 2050-01-01 | 2026-12-22 | 1122 |  |
| soc_pobreza_extrema | ok | 2025-01-01 | 2026-12-22 | 152 |  |
| soc_pobreza_monetaria | ok | 2025-01-01 | 2026-12-22 | 152 |  |
