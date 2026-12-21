# Prueba en vivo de los extractores

Ejecutada el 2026-12-21 01:40 UTC en GitHub Actions. 38 de 40 recetas verificadas funcionaron.

| id | resultado | filas | series | territorios | desde | hasta | último | seg | error |
|---|---|---|---|---|---|---|---|---|---|
| act_pib_real | ok | 87 | 1 | 1 | 2005-01-01 | 2026-07-01 | 259546 | 4 |  |
| act_pib_ramas | ok | 1044 | 12 | 1 | 2005-01-01 | 2026-07-01 | 12482.3 | 0 |  |
| act_pib_gasto | ok | 435 | 5 | 1 | 2005-01-01 | 2026-07-01 | 70213.4 | 3 |  |
| act_ise | ok | 262 | 1 | 1 | 2005-01-01 | 2026-10-01 | 128.284 | 6 |  |
| act_pib_dep | ok | 693 | 1 | 33 | 2005-01-01 | 2025-01-01 | 639.455 | 6 |  |
| sec_ipi | ok | 154 | 1 | 1 | 2014-01-01 | 2026-10-01 | 110.804 | 17 |  |
| sec_emmet_produccion | ok | 1378 | 1 | 13 | 2018-01-01 | 2026-10-01 | 116.768 | 8 |  |
| sec_emc_ventas | ok | 564 | 1 | 6 | 2019-01-01 | 2026-10-01 | 131.776 | 10 |  |
| sec_licencias_area | ok | 262 | 1 | 1 | 2005-01-01 | 2026-10-01 | 1.45807e+06 | 19 |  |
| sec_petroleo | ok | 3294 | 1 | 23 | 2013-01-01 | 2026-09-01 | 729593 | 46 |  |
| pre_ipc_total | ok | 287 | 1 | 1 | 2003-01-01 | 2026-11-01 | 161.91 | 46 |  |
| pre_ipc_sar | error |  |  |  |  |  |  | 46 | HTTPError: 502 Server Error: Bad Gateway for url: https://www.dane.gov.co/files/operaciones/IPC/nov2026/anex-IPC-sinAlimentosRegulados-nov2026.xlsx |
| lab_desempleo | ok | 310 | 1 | 1 | 2001-01-01 | 2026-10-01 | 8.39375 | 22 |  |
| lab_desempleo_desest | ok | 310 | 1 | 1 | 2001-01-01 | 2026-10-01 | 8.9464 | 3 |  |
| lab_ocupacion | ok | 310 | 1 | 1 | 2001-01-01 | 2026-10-01 | 58.103 | 0 |  |
| lab_tgp | ok | 310 | 1 | 1 | 2001-01-01 | 2026-10-01 | 63.4268 | 0 |  |
| lab_informalidad | ok | 68 | 1 | 1 | 2021-03-01 | 2026-10-01 | 54.471 | 10 |  |
| ext_exportaciones | ok | 237 | 1 | 1 | 2007-01-01 | 2026-09-01 | 5410.72 | 6 |  |
| ext_exportaciones_tradicionales | ok | 836 | 2 | 1 | 1992-01-01 | 2026-10-01 | 2601.01 | 9 |  |
| ext_importaciones_cuode | ok | 112 | 4 | 1 | 1999-01-01 | 2026-01-01 | 61939.1 | 4 |  |
| ext_balanza_comercial | ok | 237 | 1 | 1 | 2007-01-01 | 2026-09-01 | -2268.24 | 0 |  |
| ext_cuenta_corriente | ok | 107 | 1 | 1 | 2000-01-01 | 2026-07-01 | -6964.74 | 3 |  |
| fis_recaudo_bruto | ok | 322 | 1 | 1 | 2000-01-01 | 2026-10-01 | 2.02938e+07 | 7 |  |
| mer_trm | ok | 12809 | 1 | 1 | 1991-11-27 | 2026-12-21 | 3445.69 | 19 |  |
| mer_tpm | ok | 10210 | 1 | 1 | 1999-01-04 | 2026-12-18 | 12.25 | 9 |  |
| mer_tes_1a | ok | 5824 | 1 | 1 | 2003-01-02 | 2026-12-11 | 12.95 | 16 |  |
| mer_tes_5a | ok | 5824 | 1 | 1 | 2003-01-02 | 2026-12-11 | 13.26 | 0 |  |
| mer_tes_10a | ok | 5824 | 1 | 1 | 2003-01-02 | 2026-12-11 | 13.35 | 0 |  |
| int_brent | ok | 9152 | 1 | 1 | 1987-05-20 | 2026-12-15 | 83.33 | 10 |  |
| int_fed_techo | ok | 6579 | 1 | 1 | 2008-12-16 | 2026-12-20 | 4.25 | 9 |  |
| int_fed_piso | ok | 6579 | 1 | 1 | 2008-12-16 | 2026-12-20 | 4 | 10 |  |
| soc_pobreza_monetaria | error |  |  |  |  |  |  | 50 | HTTPError: 502 Server Error: Bad Gateway for url: https://www.dane.gov.co/index.php/estadisticas-por-tema/pobreza-y-condiciones-de-vida/pobreza-monetaria |
| soc_pobreza_extrema | ok | 152 | 1 | 25 | 2012-01-01 | 2025-01-01 | 9.6 | 57 |  |
| soc_ipm | ok | 264 | 1 | 33 | 2018-01-01 | 2025-01-01 | 55.2 | 6 |  |
| soc_gini | ok | 152 | 1 | 25 | 2012-01-01 | 2025-01-01 | 0.531 | 0 |  |
| soc_poblacion | ok | 1122 | 1 | 34 | 2018-01-01 | 2050-01-01 | 5.56535e+07 | 8 |  |
| seg_homicidio | ok | 93316 | 1 | 1138 | 2020-01-01 | 2026-10-01 | 1059 | 37 |  |
| seg_extorsion | ok | 93316 | 1 | 1138 | 2020-01-01 | 2026-10-01 | 803 | 3 |  |
| seg_secuestro | ok | 93316 | 1 | 1138 | 2020-01-01 | 2026-10-01 | 21 | 3 |  |
| seg_victimizacion | ok | 1 | 1 | 1 | 2023-01-01 | 2023-01-01 | 8.38 | 4 |  |
