# Prueba en vivo de los extractores

Ejecutada el 2026-12-21 01:30 UTC en GitHub Actions. 30 de 40 recetas verificadas funcionaron.

| id | resultado | filas | series | territorios | desde | hasta | último | seg | error |
|---|---|---|---|---|---|---|---|---|---|
| act_pib_real | ok | 87 | 1 | 1 | 2005-01-01 | 2026-07-01 | 259546 | 5 |  |
| act_pib_ramas | ok | 1044 | 12 | 1 | 2005-01-01 | 2026-07-01 | 12482.3 | 0 |  |
| act_pib_gasto | ok | 435 | 5 | 1 | 2005-01-01 | 2026-07-01 | 70213.4 | 3 |  |
| act_ise | ok | 262 | 1 | 1 | 2005-01-01 | 2026-10-01 | 128.284 | 6 |  |
| act_pib_dep | ok | 693 | 1 | 33 | 2005-01-01 | 2025-01-01 | 639.455 | 6 |  |
| sec_ipi | ok | 154 | 1 | 1 | 2014-01-01 | 2026-10-01 | 110.804 | 5 |  |
| sec_emmet_produccion | ok | 1378 | 1 | 13 | 2018-01-01 | 2026-10-01 | 116.768 | 7 |  |
| sec_emc_ventas | ok | 564 | 1 | 6 | 2019-01-01 | 2026-10-01 | 131.776 | 9 |  |
| sec_licencias_area | ok | 262 | 1 | 1 | 2005-01-01 | 2026-10-01 | 1.45807e+06 | 4 |  |
| sec_petroleo | error |  |  |  |  |  |  | 381 | ConnectTimeout: HTTPSConnectionPool(host='www.anh.gov.co', port=443): Max retries exceeded with url: /es/operaciones-y-regal%C3%ADas/sis … d%C3%ADsticas-de-producci%C3%B3n/ (Caused by ConnectTimeoutError(<HTTPSConnection(host='www.anh.gov.co', port=443) at 0x7f2ff5197a70>, 'Connection to www.anh.gov.co timed out. (connect timeout=120)')) |
| pre_ipc_total | ok | 287 | 1 | 1 | 2003-01-01 | 2026-11-01 | 161.91 | 4 |  |
| pre_ipc_sar | ok | 95 | 1 | 1 | 2019-01-01 | 2026-11-01 | 147.61 | 3 |  |
| lab_desempleo | ok | 310 | 1 | 1 | 2001-01-01 | 2026-10-01 | 8.39375 | 7 |  |
| lab_desempleo_desest | ok | 310 | 1 | 1 | 2001-01-01 | 2026-10-01 | 8.9464 | 2 |  |
| lab_ocupacion | ok | 310 | 1 | 1 | 2001-01-01 | 2026-10-01 | 58.103 | 0 |  |
| lab_tgp | ok | 310 | 1 | 1 | 2001-01-01 | 2026-10-01 | 63.4268 | 0 |  |
| lab_informalidad | ok | 68 | 1 | 1 | 2021-03-01 | 2026-10-01 | 54.471 | 6 |  |
| ext_exportaciones | ok | 237 | 1 | 1 | 2007-01-01 | 2026-09-01 | 5410.72 | 5 |  |
| ext_exportaciones_tradicionales | ok | 836 | 2 | 1 | 1992-01-01 | 2026-10-01 | 2601.01 | 6 |  |
| ext_importaciones_cuode | ok | 112 | 4 | 1 | 1999-01-01 | 2026-01-01 | 61939.1 | 6 |  |
| ext_balanza_comercial | ok | 237 | 1 | 1 | 2007-01-01 | 2026-09-01 | -2268.24 | 0 |  |
| ext_cuenta_corriente | error |  |  |  |  |  |  | 21 | SSLError: HTTPSConnectionPool(host='suameca.banrep.gov.co', port=443): Max retries exceeded with url: /estadisticas-economicas-bac … XTipoDato?idSerie=15136&tipoDato=0 (Caused by SSLError(SSLCertVerificationError(1, '[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1011)'))) |
| fis_recaudo_bruto | ok | 322 | 1 | 1 | 2000-01-01 | 2026-10-01 | 2.02938e+07 | 7 |  |
| mer_trm | ok | 12809 | 1 | 1 | 1991-11-27 | 2026-12-21 | 3445.69 | 14 |  |
| mer_tpm | ok | 10210 | 1 | 1 | 1999-01-04 | 2026-12-18 | 12.25 | 8 |  |
| mer_tes_1a | ok | 5824 | 1 | 1 | 2003-01-02 | 2026-12-11 | 12.95 | 35 |  |
| mer_tes_5a | ok | 5824 | 1 | 1 | 2003-01-02 | 2026-12-11 | 13.26 | 0 |  |
| mer_tes_10a | ok | 5824 | 1 | 1 | 2003-01-02 | 2026-12-11 | 13.35 | 0 |  |
| int_brent | error |  |  |  |  |  |  | 45 | HTTPError: 403 Client Error: Forbidden for url: https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU |
| int_fed_techo | error |  |  |  |  |  |  | 47 | HTTPError: 403 Client Error: Forbidden for url: https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFEDTARU |
| int_fed_piso | error |  |  |  |  |  |  | 46 | HTTPError: 403 Client Error: Forbidden for url: https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFEDTARL |
| soc_pobreza_monetaria | error |  |  |  |  |  |  | 48 | HTTPError: 502 Server Error: Bad Gateway for url: https://www.dane.gov.co/files/operaciones/PM/anex-PMDepartamental-2025.xlsx |
| soc_pobreza_extrema | error |  |  |  |  |  |  | 22 | HTTPError: 502 Server Error: Bad Gateway for url: https://www.dane.gov.co/files/operaciones/PM/anex-PMDepartamental-2025.xlsx |
| soc_ipm | error |  |  |  |  |  |  | 22 | HTTPError: 502 Server Error: Bad Gateway for url: https://www.dane.gov.co/index.php/estadisticas-por-tema/pobreza-y-condiciones-de-vida/pobreza-multidimensional |
| soc_gini | error |  |  |  |  |  |  | 22 | HTTPError: 502 Server Error: Bad Gateway for url: https://www.dane.gov.co/files/operaciones/PM/anex-PMDepartamental-2025.xlsx |
| soc_poblacion | ok | 1122 | 1 | 34 | 2018-01-01 | 2050-01-01 | 5.56535e+07 | 27 |  |
| seg_homicidio | ok | 93316 | 1 | 1138 | 2020-01-01 | 2026-10-01 | 1059 | 51 |  |
| seg_extorsion | ok | 93316 | 1 | 1138 | 2020-01-01 | 2026-10-01 | 803 | 2 |  |
| seg_secuestro | ok | 93316 | 1 | 1138 | 2020-01-01 | 2026-10-01 | 21 | 2 |  |
| seg_victimizacion | error |  |  |  |  |  |  | 40 | HTTPError: 502 Server Error: Bad Gateway for url: https://www.dane.gov.co/files/operaciones/ECSC/anex-ECSC-2024.xlsx |
