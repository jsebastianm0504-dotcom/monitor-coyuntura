# Estado de las fuentes

Actualizado el 2026-12-21 01:56 UTC. aviso: 24, error_sin_datos: 2, manual_vacia: 9, ok: 14.

`error_conserva` = la fuente falló y se muestra el último dato bueno. `manual_vacia` = la plantilla de data/manual/ no tiene datos todavía.

| receta | resultado | último dato | última descarga exitosa | filas | error o aviso |
|---|---|---|---|---|---|
| act_ise | aviso | 2026-10-01 | 2026-12-21 | 262 | salto: 3 saltos de más de 4 d.e. (último 2021-06-01) |
| act_pib_dep | ok | 2025-01-01 | 2026-12-21 | 693 |  |
| act_pib_gasto | aviso | 2026-07-01 | 2026-12-21 | 435 | salto: 4 saltos de más de 4 d.e. (último 2020-04-01) |
| act_pib_ramas | aviso | 2026-07-01 | 2026-12-21 | 1044 | salto: 11 saltos de más de 4 d.e. (último 2025-07-01) |
| act_pib_real | aviso | 2026-07-01 | 2026-12-21 | 87 | salto: 1 saltos de más de 4 d.e. (último 2020-04-01) |
| con_lideres_sociales | manual_vacia |  |  | 0 |  |
| con_masacres | manual_vacia |  |  | 0 |  |
| exp_analistas | manual_vacia |  |  | 0 |  |
| exp_icc | manual_vacia |  |  | 0 |  |
| exp_ici | manual_vacia |  |  | 0 |  |
| ext_balanza_comercial | ok | 2026-09-01 | 2026-12-21 | 237 |  |
| ext_cuenta_corriente | aviso | 2026-07-01 | 2026-12-21 | 107 | salto: 1 saltos de más de 4 d.e. (último 2026-04-01) |
| ext_exportaciones | ok | 2026-09-01 | 2026-12-21 | 237 |  |
| ext_exportaciones_tradicionales | aviso | 2026-10-01 | 2026-12-21 | 836 | salto: 6 saltos de más de 4 d.e. (último 2026-09-01) |
| ext_importaciones_cuode | ok | 2026-01-01 | 2026-12-21 | 112 |  |
| fis_balance_gnc | manual_vacia |  |  | 0 |  |
| fis_calificacion | manual_vacia |  |  | 0 |  |
| fis_deuda_gnc | manual_vacia |  |  | 0 |  |
| fis_recaudo_bruto | ok | 2026-10-01 | 2026-12-21 | 322 |  |
| int_brent | error_sin_datos |  |  | 0 | HTTPError: 403 Client Error: Forbidden for url: https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU |
| int_fed_piso | error_sin_datos |  |  | 0 | HTTPError: 403 Client Error: Forbidden for url: https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFEDTARL |
| int_fed_techo | aviso | 2026-12-20 | 2026-12-21 | 6579 | salto: 33 saltos de más de 4 d.e. (último 2026-12-10) |
| lab_desempleo | aviso | 2026-10-01 | 2026-12-21 | 310 | salto: 1 saltos de más de 4 d.e. (último 2020-04-01) |
| lab_desempleo_desest | aviso | 2026-10-01 | 2026-12-21 | 310 | salto: 1 saltos de más de 4 d.e. (último 2020-04-01) |
| lab_informalidad | ok | 2026-10-01 | 2026-12-21 | 68 |  |
| lab_ocupacion | aviso | 2026-10-01 | 2026-12-21 | 310 | salto: 1 saltos de más de 4 d.e. (último 2020-04-01) |
| lab_tgp | aviso | 2026-10-01 | 2026-12-21 | 310 | salto: 1 saltos de más de 4 d.e. (último 2020-04-01) |
| mer_tes_10a | aviso | 2026-12-11 | 2026-12-21 | 5824 | salto: 41 saltos de más de 4 d.e. (último 2020-03-25) |
| mer_tes_1a | aviso | 2026-12-11 | 2026-12-21 | 5824 | salto: 33 saltos de más de 4 d.e. (último 2023-10-12) |
| mer_tes_5a | aviso | 2026-12-11 | 2026-12-21 | 5824 | salto: 33 saltos de más de 4 d.e. (último 2025-12-22) |
| mer_tpm | aviso | 2026-12-18 | 2026-12-21 | 10210 | salto: 61 saltos de más de 4 d.e. (último 2026-07-01) |
| mer_trm | aviso | 2026-12-21 | 2026-12-21 | 12809 | salto: 139 saltos de más de 4 d.e. (último 2026-11-28) |
| pre_expectativas_inflacion | manual_vacia |  |  | 0 |  |
| pre_ipc_sar | ok | 2026-11-01 | 2026-12-21 | 95 |  |
| pre_ipc_total | aviso | 2026-11-01 | 2026-12-21 | 287 | salto: 2 saltos de más de 4 d.e. (último 2023-02-01) |
| sec_emc_ventas | ok | 2026-10-01 | 2026-12-21 | 564 |  |
| sec_emmet_produccion | aviso | 2026-10-01 | 2026-12-21 | 1378 | salto: 7 saltos de más de 4 d.e. (último 2021-06-01) |
| sec_ipi | aviso | 2026-10-01 | 2026-12-21 | 154 | salto: 1 saltos de más de 4 d.e. (último 2020-04-01) |
| sec_licencias_area | aviso | 2026-10-01 | 2026-12-21 | 262 | salto: 2 saltos de más de 4 d.e. (último 2016-01-01) |
| sec_petroleo | aviso | 2026-09-01 | 2026-12-21 | 3294 | salto: 26 saltos de más de 4 d.e. (último 2023-03-01) |
| seg_extorsion | aviso | 2026-10-01 | 2026-12-21 | 93316 | salto: 613 saltos de más de 4 d.e. (último 2026-10-01) |
| seg_homicidio | aviso | 2026-10-01 | 2026-12-21 | 93316 | salto: 632 saltos de más de 4 d.e. (último 2026-10-01) |
| seg_secuestro | aviso | 2026-10-01 | 2026-12-21 | 93316 | salto: 755 saltos de más de 4 d.e. (último 2026-10-01) |
| seg_victimizacion | ok | 2023-01-01 | 2026-12-21 | 1 |  |
| soc_gini | ok | 2025-01-01 | 2026-12-21 | 152 |  |
| soc_ipm | ok | 2025-01-01 | 2026-12-21 | 264 |  |
| soc_poblacion | ok | 2050-01-01 | 2026-12-21 | 1122 |  |
| soc_pobreza_extrema | ok | 2025-01-01 | 2026-12-21 | 152 |  |
| soc_pobreza_monetaria | ok | 2025-01-01 | 2026-12-21 | 152 |  |
