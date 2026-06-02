# Relatório de Tokens por Revista — Pipeline V9

**Gerado em:** 2026-06-01 20:31  
**Tokenizador:** `Qwen3-14B-FP8` (Qwen3, BPE)  
**Dataset:** `/home/nv/DATA/dataset_download/txt_limpos`  
**Prompts:** `IVAN/prompts_v9.json` (v9-1.0)  
**Margem de segurança:** 200 tokens (sub-contagem do tokenizador local vs vLLM)  

---

## Overhead dos Prompts V9

Tokens consumidos por sistema + template sem o texto do artigo, medidos via `apply_chat_template`.

| Prompt | Overhead (sis+template) | Saída máx | Grounding est. | Total fixo | Budget @16 384 | Budget @32 768 |
|---|---:|---:|---:|---:|---:|---:|
| FILTRO | 244 | 80 | — | 524 | 15.860 | 32.244 |
| A_FACTUAL | 661 | 750 | — | 1.611 | 14.773 | 31.157 |
| B_ESPACIAL | 744 | 220 | — | 1.164 | 15.220 | 31.604 |
| C_CONCEITOS | 775 | 750 | — | 1.725 | 14.659 | 31.043 |
| D_RESUMO | 414 | 400 | 350 | 1.364 | 15.020 | 31.404 |

> O **grounding** do Prompt D (~350 tok) representa os outputs estruturados de A+B+C usados como âncora — valor estimado conservador.
> **Prompt crítico:** `C_CONCEITOS` — exige o maior contexto total por artigo (P90).

---

## Resumo Global do Dataset

| Métrica | Valor |
|---|---|
| Total de artigos | 41.602 |
| Países | 6 |
| Revistas | 210 |
| Média global de tokens | 9.747 |
| Mediana global de tokens | 8.830 |
| P75 | 12.258 |
| P90 | 15.682 |
| P95 | 18.163 |
| P99 | 25.663 |
| Mínimo | 2 |
| Máximo | 628.686 |

## Previsão de MAX_MODEL_LEN Necessário

Contexto necessário por artigo = tokens_artigo + overhead + saída + margem  
Cálculo baseado no prompt crítico: **`C_CONCEITOS`**  
(overhead=775 + saída=750 + margem=200)

| Percentil artigos | Contexto necessário | MAX_MODEL_LEN recomendado |
|---|---:|---|
| P50 | 10.555 | **16.384** |
| P75 | 13.983 | **16.384** |
| P90 | 17.407 | **32.768** |
| P95 | 19.888 | **32.768** |
| P99 | 27.388 | **32.768** |

### Cobertura sem truncamento por MAX_MODEL_LEN

Prompt crítico: `C_CONCEITOS` · overhead=775 tok · saída=750 tok

| MAX_MODEL_LEN | Budget texto | Artigos sem truncamento | Cobertura |
|---:|---:|---:|---:|
| 8.192 | 6.467 | 12.973 | 31.2% |
| 16.384 | 14.659 | 35.963 | 86.4% |
| 32.768 | 31.043 | 41.345 | 99.4% |
| 65.536 | 63.811 | 41.453 | 99.6% |

---

## Resumo por País

| País | Artigos | Revistas | Média | Mediana | P90 | Máx | Cobre @16 384 | Cobre @32 768 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Argentina | 2.293 | 15 | 9.429 | 9.158 | 16.751 | 36.045 | 83.4% | 99.9% |
| Brasil | 30.884 | 78 | 8.865 | 8.468 | 14.499 | 628.686 | 90.9% | 99.7% |
| Chile | 1.932 | 91 | 19.970 | 11.135 | 19.147 | 378.248 | 75.3% | 95.1% |
| Espanha | 4.138 | 15 | 12.455 | 12.994 | 20.145 | 153.111 | 62.4% | 99.3% |
| México | 1.052 | 4 | 7.452 | 6.320 | 14.550 | 34.501 | 90.7% | 99.8% |
| Portugal | 1.303 | 7 | 9.321 | 8.451 | 14.710 | 132.813 | 90.3% | 97.7% |

---

## Argentina

**Artigos:** 2.293 · **Revistas:** 15 · **Média:** 9.429 tok · **Mediana:** 9.158 tok · **P90:** 16.751 tok

| Revista | Artigos | Média | Mediana | P90 | Máx | @16 384 | @32 768 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Población & Sociedad | 215 | 14.280 | 15.964 | 20.043 | 26.767 | 43% | 100% |
| Punto Sur | 198 | 12.346 | 13.580 | 19.079 | 25.336 | 59% | 100% |
| Revista Universitaria de Geografía (RUG) | 116 | 11.437 | 12.074 | 20.738 | 27.988 | 70% | 100% |
| locale | 61 | 9.533 | 9.029 | 15.095 | 27.836 | 87% | 100% |
| Revista Geográfica Digital | 207 | 9.404 | 9.260 | 15.640 | 22.930 | 87% | 100% |
| Cardinalis | 306 | 9.223 | 9.469 | 15.249 | 22.355 | 87% | 100% |
| Boletín de Estudios Geográficos | 126 | 9.107 | 9.337 | 14.530 | 28.221 | 92% | 100% |
| Boletín Geográfico | 171 | 8.411 | 7.967 | 12.883 | 36.045 | 94% | 99% |
| Revista Huellas | 249 | 8.199 | 9.305 | 12.999 | 17.647 | 97% | 100% |
| POSICIÓN | 239 | 7.775 | 7.666 | 13.799 | 26.699 | 92% | 100% |
| Revista Párrafos Geográficos | 181 | 7.656 | 7.004 | 13.427 | 32.730 | 92% | 99% |
| Geografía y Sistemas de Información Geográfica (GeoSIG) | 195 | 7.244 | 7.720 | 10.871 | 17.454 | 98% | 100% |
| rdg | 3 | 5.589 | 4.941 | 8.239 | 8.239 | 100% | 100% |
| El ANUARIO DE LA DIVISIÓN GEOGRAFÍA | 25 | 5.077 | 4.313 | 9.158 | 14.753 | 100% | 100% |
| Geograficando | 1 | 814 | 814 | 814 | 814 | 100% | 100% |

## Brasil

**Artigos:** 30.884 · **Revistas:** 78 · **Média:** 8.865 tok · **Mediana:** 8.468 tok · **P90:** 14.499 tok

| Revista | Artigos | Média | Mediana | P90 | Máx | @16 384 | @32 768 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ciência Geográfica | 216 | 12.989 | 9.953 | 15.498 | 402.017 | 88% | 99% |
| Espaço em Revista | 264 | 12.505 | 9.276 | 13.906 | 212.053 | 92% | 97% |
| Caminhos de Geografia | 520 | 12.489 | 12.093 | 17.309 | 22.742 | 76% | 100% |
| Revista Continentes | 363 | 12.053 | 7.883 | 16.138 | 253.487 | 87% | 95% |
| Revista Brasileira de Geografia | 210 | 11.790 | 8.496 | 17.631 | 227.323 | 82% | 96% |
| Revista da Anpege | 663 | 11.772 | 11.349 | 19.619 | 33.255 | 74% | 100% |
| Geografia Ensino e Pesquisa | 559 | 11.663 | 9.704 | 14.460 | 171.652 | 91% | 98% |
| Revista Nera | 683 | 11.572 | 11.966 | 17.023 | 33.103 | 76% | 100% |
| Cadernos Metrópole | 579 | 11.493 | 11.892 | 18.012 | 36.181 | 71% | 99% |
| Geographia | 286 | 11.427 | 11.664 | 17.154 | 133.240 | 77% | 100% |
| Revista Pegada | 371 | 10.976 | 10.852 | 17.373 | 53.317 | 77% | 99% |
| Revista Brasileira de Estudos Urbanos e Regionais | 762 | 10.897 | 11.588 | 17.072 | 35.952 | 79% | 100% |
| Geografia em Questão | 273 | 10.586 | 9.972 | 16.957 | 95.976 | 83% | 99% |
| Caderno Prudentino de Geografia | 298 | 10.356 | 9.736 | 15.949 | 150.703 | 86% | 99% |
| Formação | 633 | 10.089 | 9.993 | 16.951 | 38.458 | 82% | 100% |
| Geografia (UEL) | 375 | 9.932 | 8.508 | 12.325 | 628.686 | 98% | 100% |
| Geografares | 217 | 9.832 | 9.822 | 17.491 | 47.633 | 77% | 99% |
| Hygeia | 502 | 9.825 | 9.447 | 14.150 | 23.539 | 93% | 100% |
| Revista Latino-americana de Geografia e Gênero | 538 | 9.801 | 9.784 | 15.717 | 61.376 | 87% | 100% |
| Guaju | 205 | 9.791 | 9.448 | 15.598 | 26.180 | 87% | 100% |
| Sociedade e Território | 295 | 9.788 | 10.120 | 13.531 | 16.817 | 96% | 100% |
| Geousp | 693 | 9.677 | 10.006 | 14.641 | 30.377 | 91% | 100% |
| Ateliê Geográfico | 373 | 9.574 | 9.702 | 13.427 | 21.636 | 96% | 100% |
| Revista Equador | 355 | 9.474 | 9.315 | 12.767 | 20.658 | 97% | 100% |
| GeoUerj | 976 | 9.394 | 9.111 | 15.030 | 28.939 | 89% | 100% |
| Brazilian Geographical Journal | 299 | 9.387 | 8.782 | 15.171 | 28.730 | 89% | 100% |
| Revista Tamoios | 353 | 9.349 | 9.084 | 15.247 | 25.404 | 88% | 100% |
| MERCATOR | 528 | 9.280 | 8.973 | 15.010 | 29.977 | 89% | 100% |
| Revista Presença Geográfica | 136 | 9.261 | 8.727 | 13.732 | 27.616 | 93% | 100% |
| Cadernau | 76 | 9.231 | 8.723 | 15.418 | 45.760 | 88% | 99% |
| Geografia em Atos | 428 | 9.221 | 7.782 | 13.730 | 134.124 | 94% | 99% |
| Boletim Paulista de Geografia | 767 | 9.219 | 8.640 | 16.189 | 48.205 | 87% | 99% |
| Espaço Aberto | 374 | 9.217 | 9.726 | 14.675 | 25.426 | 91% | 100% |
| Revista do Departamento de Geografia da USP | 744 | 9.048 | 8.528 | 13.988 | 31.611 | 92% | 100% |
| Acta Geográfica | 292 | 8.943 | 8.589 | 13.114 | 18.677 | 96% | 100% |
| Revista Brasileira de Educação em Geografia | 479 | 8.905 | 9.200 | 13.817 | 19.936 | 95% | 100% |
| Revista Paranaense de Desenvolvimento | 318 | 8.870 | 9.655 | 13.362 | 22.157 | 95% | 100% |
| Para Onde!_ | 422 | 8.747 | 8.083 | 13.850 | 40.663 | 92% | 100% |
| Terra Livre | 380 | 8.704 | 8.761 | 14.889 | 20.597 | 89% | 100% |
| Geosul | 376 | 8.702 | 8.487 | 13.357 | 20.138 | 95% | 100% |
| Geografias | 225 | 8.699 | 7.698 | 15.502 | 43.111 | 88% | 100% |
| Geograficidade | 326 | 8.636 | 9.082 | 15.733 | 27.607 | 86% | 100% |
| SOCIEDADE&NATUREZA | 502 | 8.559 | 8.554 | 12.076 | 17.556 | 99% | 100% |
| Terr@ Plural | 515 | 8.542 | 8.431 | 13.754 | 33.413 | 94% | 100% |
| Revista Eletrônica da ABG Três Lagoas | 276 | 8.492 | 8.493 | 13.708 | 22.416 | 93% | 100% |
| Geoingá | 272 | 8.399 | 8.421 | 12.111 | 17.396 | 98% | 100% |
| Boletim Goiano de Geografia | 83 | 8.354 | 8.177 | 12.419 | 15.578 | 98% | 100% |
| Entre-Lugar | 21 | 8.344 | 8.185 | 13.961 | 15.704 | 90% | 100% |
| Geosaberes | 510 | 8.313 | 8.069 | 12.282 | 67.326 | 97% | 100% |
| Caderno de Estudos Geoambientais | 48 | 8.216 | 7.779 | 11.945 | 15.734 | 98% | 100% |
| Estudos Geográficos | 446 | 8.164 | 8.512 | 15.392 | 98.967 | 87% | 100% |
| Geografia Unesp-Rio Claro | 348 | 8.108 | 7.793 | 11.963 | 32.153 | 96% | 100% |
| Ra'e Ga | 927 | 7.929 | 7.703 | 13.649 | 24.430 | 94% | 100% |
| Revista Tocantinense de Geografia | 406 | 7.891 | 7.696 | 12.596 | 18.294 | 96% | 100% |
| Boletim de Geografia | 803 | 7.746 | 7.522 | 13.822 | 34.608 | 93% | 100% |
| Revista da Casa da Geografia de Sobral | 555 | 7.742 | 7.529 | 12.497 | 23.835 | 95% | 100% |
| Boletim Campineiro de Geografia | 308 | 7.731 | 8.047 | 12.760 | 18.121 | 97% | 100% |
| Tópos | 152 | 7.641 | 6.888 | 14.616 | 25.892 | 90% | 100% |
| Revista de Geografia (UFJF) | 208 | 7.631 | 7.026 | 12.734 | 19.143 | 95% | 100% |
| Geomae | 204 | 7.585 | 7.381 | 11.920 | 26.780 | 98% | 100% |
| Espaço e Cultura | 259 | 7.579 | 7.744 | 13.671 | 20.442 | 93% | 100% |
| Pesquisar | 171 | 7.579 | 7.547 | 12.173 | 19.025 | 96% | 100% |
| Revista de Ensino de Geografia | 232 | 7.410 | 7.185 | 12.162 | 22.230 | 95% | 100% |
| Geonordeste | 371 | 7.328 | 7.396 | 11.056 | 24.442 | 98% | 100% |
| Perspectiva Geográfica | 215 | 7.217 | 7.549 | 10.974 | 15.731 | 98% | 100% |
| Espacialidades | 488 | 7.124 | 6.551 | 11.902 | 23.620 | 97% | 100% |
| Territorium Terram | 246 | 6.963 | 6.493 | 10.852 | 23.159 | 97% | 100% |
| Boletim Gaúcho de Geografia | 642 | 6.961 | 6.398 | 13.211 | 83.957 | 95% | 100% |
| Geoconexões | 193 | 6.904 | 7.208 | 10.156 | 14.543 | 100% | 100% |
| Tempo Técnica Território | 149 | 6.783 | 5.682 | 12.468 | 39.023 | 93% | 98% |
| Ambiência | 689 | 6.681 | 6.495 | 10.717 | 33.858 | 99% | 100% |
| Ensaios de Geografia | 280 | 6.530 | 6.356 | 12.876 | 24.170 | 95% | 100% |
| Geoambiente | 288 | 6.379 | 6.052 | 9.354 | 13.478 | 100% | 100% |
| História, Natureza e Espaço | 146 | 6.085 | 5.638 | 10.643 | 19.172 | 98% | 100% |
| Revista Geoaraguaia | 285 | 6.047 | 5.724 | 9.269 | 48.716 | 100% | 100% |
| Geonorte | 1.546 | 5.148 | 4.322 | 9.481 | 21.509 | 99% | 100% |
| Revista Geografar | 367 | 4.476 | 1.712 | 11.558 | 23.481 | 98% | 100% |
| eMetrópolis | 1 | 3.324 | 3.324 | 3.324 | 3.324 | 100% | 100% |

## Chile

**Artigos:** 1.932 · **Revistas:** 91 · **Média:** 19.970 tok · **Mediana:** 11.135 tok · **P90:** 19.147 tok

| Revista | Artigos | Média | Mediana | P90 | Máx | @16 384 | @32 768 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Revista_Tomo_Lxvi_Lxvii_N_70_71 ⚠️ | 1 | 378.248 | 378.248 | 378.248 | 378.248 | 0% | 0% |
| Revista_Tomo_Lxxvi_Lxxvii_N_84_85 ⚠️ | 1 | 363.514 | 363.514 | 363.514 | 363.514 | 0% | 0% |
| Revista_Tomo_Lxviii_Lxix_N_72_73 ⚠️ | 1 | 338.820 | 338.820 | 338.820 | 338.820 | 0% | 0% |
| Revista_Ano_Xii_Tomo_Xliii_N_47 ⚠️ | 1 | 294.186 | 294.186 | 294.186 | 294.186 | 0% | 0% |
| Revista_Ano_Ii_Tomo_Iv_N_8 ⚠️ | 1 | 269.504 | 269.504 | 269.504 | 269.504 | 0% | 0% |
| Revista_Ano_Xiii_Tomo_Xlv_N_49 ⚠️ | 1 | 268.978 | 268.978 | 268.978 | 268.978 | 0% | 0% |
| Revista_Tomo_Li_N_55 ⚠️ | 1 | 268.014 | 268.014 | 268.014 | 268.014 | 0% | 0% |
| Revista_Ano_I_No_2_3_Y_4 ⚠️ | 1 | 267.257 | 267.257 | 267.257 | 267.257 | 0% | 0% |
| Revista_Tomo_Lvi_N_60 ⚠️ | 1 | 262.058 | 262.058 | 262.058 | 262.058 | 0% | 0% |
| Revista_Tomo_Liii_N_57 ⚠️ | 1 | 251.560 | 251.560 | 251.560 | 251.560 | 0% | 0% |
| Revista_Ano_Ii_N_5_6 ⚠️ | 1 | 244.108 | 244.108 | 244.108 | 244.108 | 0% | 0% |
| Revista_Ano_Xii_Tomo_Xlii_N_46 ⚠️ | 1 | 244.053 | 244.053 | 244.053 | 244.053 | 0% | 0% |
| Revista_Ano_Xii_Tomo_Xliv_N_48 ⚠️ | 1 | 243.444 | 243.444 | 243.444 | 243.444 | 0% | 0% |
| Revista_Ano_Xii_Tomo_Xli_N_45 ⚠️ | 1 | 241.919 | 241.919 | 241.919 | 241.919 | 0% | 0% |
| Revista_Ano_Iii_Tomo_Vii_N_11 ⚠️ | 1 | 240.413 | 240.413 | 240.413 | 240.413 | 0% | 0% |
| Revista_Ano_Iii_Tomo_Vii_N_12 ⚠️ | 1 | 240.219 | 240.219 | 240.219 | 240.219 | 0% | 0% |
| Revista_Ano_Viii_Tomo_Xxviii_N_32 ⚠️ | 1 | 239.605 | 239.605 | 239.605 | 239.605 | 0% | 0% |
| Revista_Ano_Iv_Tomo_Xii_N_16 ⚠️ | 1 | 236.514 | 236.514 | 236.514 | 236.514 | 0% | 0% |
| Revista_Tomo_Lxiii_N_67 ⚠️ | 1 | 235.786 | 235.786 | 235.786 | 235.786 | 0% | 0% |
| Revista_Ano_Iii_Tomo_Vi_N_10 ⚠️ | 1 | 233.877 | 233.877 | 233.877 | 233.877 | 0% | 0% |
| Revista_Ano_Ix_Tomo_Xxxii_N_36 ⚠️ | 1 | 233.858 | 233.858 | 233.858 | 233.858 | 0% | 0% |
| Revista_Ano_Iv_Tomo_X_N_14 ⚠️ | 1 | 232.760 | 232.760 | 232.760 | 232.760 | 0% | 0% |
| Revista_Ano_Xiii_Tomo_Xlvi_N_50 ⚠️ | 1 | 231.645 | 231.645 | 231.645 | 231.645 | 0% | 0% |
| Revista_Ano_Iv_Tomo_Xi_N_15 ⚠️ | 1 | 231.440 | 231.440 | 231.440 | 231.440 | 0% | 0% |
| Revista_Ano_Viii_Tomo_Xxvi_N_30 ⚠️ | 1 | 229.788 | 229.788 | 229.788 | 229.788 | 0% | 0% |
| Revista_Tomo_Lii_N_56 ⚠️ | 1 | 229.774 | 229.774 | 229.774 | 229.774 | 0% | 0% |
| Revista_Ano_Iv_Tomo_Ix_N_13 ⚠️ | 1 | 229.106 | 229.106 | 229.106 | 229.106 | 0% | 0% |
| Revista_Ano_Vi_Tomo_Xx_N_24 ⚠️ | 1 | 229.079 | 229.079 | 229.079 | 229.079 | 0% | 0% |
| Revista_Ano_Vii_Tomo_Xxiii_N_27 ⚠️ | 1 | 228.667 | 228.667 | 228.667 | 228.667 | 0% | 0% |
| Revista_Ano_X_Tomo_Xxxv_N_39 ⚠️ | 1 | 227.330 | 227.330 | 227.330 | 227.330 | 0% | 0% |
| Revista_Ano_V_Tomo_Xiii_N_17 ⚠️ | 1 | 227.074 | 227.074 | 227.074 | 227.074 | 0% | 0% |
| Revista_Ano_V_Tomo_Xiv_N_18 ⚠️ | 1 | 226.361 | 226.361 | 226.361 | 226.361 | 0% | 0% |
| Revista_Ano_X_Tomo_Xxxvi_N_40 ⚠️ | 1 | 225.618 | 225.618 | 225.618 | 225.618 | 0% | 0% |
| Revista_Ano_Ii_Tomo_Iii_N_7 ⚠️ | 1 | 225.017 | 225.017 | 225.017 | 225.017 | 0% | 0% |
| Revista_Ano_Ix_Tomo_Xxix_N_33 ⚠️ | 1 | 224.862 | 224.862 | 224.862 | 224.862 | 0% | 0% |
| Revista_Tomo_Lxi_N_65 ⚠️ | 1 | 224.435 | 224.435 | 224.435 | 224.435 | 0% | 0% |
| Revista_Ano_X_Tomo_Xxxiii_N_37 ⚠️ | 1 | 224.412 | 224.412 | 224.412 | 224.412 | 0% | 0% |
| Revista_Ano_V_Tomo_Xv_N_19 ⚠️ | 1 | 222.363 | 222.363 | 222.363 | 222.363 | 0% | 0% |
| Revista_Ano_Xi_Tomo_Xxxvii_N_41 ⚠️ | 1 | 222.212 | 222.212 | 222.212 | 222.212 | 0% | 0% |
| Revista_Ano_Vii_Tomo_Xxiv_N_28 ⚠️ | 1 | 221.694 | 221.694 | 221.694 | 221.694 | 0% | 0% |
| Revista_Ano_Xi_Tomo_Xxxviii_N_42 ⚠️ | 1 | 221.263 | 221.263 | 221.263 | 221.263 | 0% | 0% |
| Revista_Ano_X_Tomo_Xxxiv_N_38 ⚠️ | 1 | 219.673 | 219.673 | 219.673 | 219.673 | 0% | 0% |
| Revista_184 ⚠️ | 1 | 218.799 | 218.799 | 218.799 | 218.799 | 0% | 0% |
| Revista_Ano_V_Tomo_Xvi_N_20 ⚠️ | 1 | 216.943 | 216.943 | 216.943 | 216.943 | 0% | 0% |
| Revista_Ano_Iii_Tomo_V_N_9 ⚠️ | 1 | 216.927 | 216.927 | 216.927 | 216.927 | 0% | 0% |
| Revista_Ano_Xi_Tomo_Xl_N_44 ⚠️ | 1 | 216.576 | 216.576 | 216.576 | 216.576 | 0% | 0% |
| Revista_Ano_Xi_Tomo_Xxxix_N_43 ⚠️ | 1 | 215.451 | 215.451 | 215.451 | 215.451 | 0% | 0% |
| Revista_N_174 ⚠️ | 1 | 214.539 | 214.539 | 214.539 | 214.539 | 0% | 0% |
| Revista_Ano_Viii_Tomo_Xxv_N_29 ⚠️ | 1 | 214.277 | 214.277 | 214.277 | 214.277 | 0% | 0% |
| Revista_Ano_Vii_Tomo_Xxii_N_26 ⚠️ | 1 | 214.251 | 214.251 | 214.251 | 214.251 | 0% | 0% |
| Revista_Ano_Viii_Tomo_Xxvii_N_31 ⚠️ | 1 | 212.304 | 212.304 | 212.304 | 212.304 | 0% | 0% |
| Revista_Tomo_Lvii_N_61 ⚠️ | 1 | 207.095 | 207.095 | 207.095 | 207.095 | 0% | 0% |
| Revista_Ano_Vi_Tomo_Xix_N_23 ⚠️ | 1 | 206.167 | 206.167 | 206.167 | 206.167 | 0% | 0% |
| Revista_Ano_Vii_Tomo_Xxi_N_25 ⚠️ | 1 | 204.981 | 204.981 | 204.981 | 204.981 | 0% | 0% |
| Revista_Ano_Ix_Tomo_Xxxi_N_35 ⚠️ | 1 | 204.120 | 204.120 | 204.120 | 204.120 | 0% | 0% |
| Revista_Ano_Xiii_Tomo_Xlviii_N_52 ⚠️ | 1 | 201.744 | 201.744 | 201.744 | 201.744 | 0% | 0% |
| Revista_Tomo_Lx_N_64 ⚠️ | 1 | 201.424 | 201.424 | 201.424 | 201.424 | 0% | 0% |
| Revista_N_183 ⚠️ | 1 | 201.018 | 201.018 | 201.018 | 201.018 | 0% | 0% |
| Revista_Tomo_Lv_N_59 ⚠️ | 1 | 196.835 | 196.835 | 196.835 | 196.835 | 0% | 0% |
| Revista_Ano_Vi_Tomo_Xvii_N_21 ⚠️ | 1 | 196.679 | 196.679 | 196.679 | 196.679 | 0% | 0% |
| Revista_Tomo_Lviii_N_62 ⚠️ | 1 | 196.385 | 196.385 | 196.385 | 196.385 | 0% | 0% |
| Revista_Ano_Vi_Tomo_Xviii_N_22 ⚠️ | 1 | 194.077 | 194.077 | 194.077 | 194.077 | 0% | 0% |
| Revista_Tomo_Lxxxv_N_93 ⚠️ | 1 | 193.685 | 193.685 | 193.685 | 193.685 | 0% | 0% |
| Revista_Tomo_Lix_N_63 ⚠️ | 1 | 192.925 | 192.925 | 192.925 | 192.925 | 0% | 0% |
| Revista_Tomo_Lxxxvi_N_94 ⚠️ | 1 | 192.370 | 192.370 | 192.370 | 192.370 | 0% | 0% |
| Revista_Ano_Xiv_Tomo_L_N_54 ⚠️ | 1 | 191.834 | 191.834 | 191.834 | 191.834 | 0% | 0% |
| Revista_Tomo_Lxii_N_66 ⚠️ | 1 | 191.092 | 191.092 | 191.092 | 191.092 | 0% | 0% |
| Revista_Ano_Xiv_Tomo_Xlix_N_53 ⚠️ | 1 | 186.788 | 186.788 | 186.788 | 186.788 | 0% | 0% |
| Revista_N_175 ⚠️ | 1 | 182.840 | 182.840 | 182.840 | 182.840 | 0% | 0% |
| Revista_Ano_Ix_Tomo_Xxx_N_34 ⚠️ | 1 | 180.336 | 180.336 | 180.336 | 180.336 | 0% | 0% |
| Revista_Ano_Xiii_Tomo_Xlvii_N_51 ⚠️ | 1 | 178.952 | 178.952 | 178.952 | 178.952 | 0% | 0% |
| Revista_Tomo_Lxxxiv_N_92 ⚠️ | 1 | 176.277 | 176.277 | 176.277 | 176.277 | 0% | 0% |
| Revista_Sochigeo_No_177 ⚠️ | 1 | 173.242 | 173.242 | 173.242 | 173.242 | 0% | 0% |
| Revista_N_169 ⚠️ | 1 | 169.494 | 169.494 | 169.494 | 169.494 | 0% | 0% |
| Revista_Tomo_Lxx_N_74 ⚠️ | 1 | 166.114 | 166.114 | 166.114 | 166.114 | 0% | 0% |
| Revista_N_181 ⚠️ | 1 | 165.419 | 165.419 | 165.419 | 165.419 | 0% | 0% |
| Revista_Tomo_Lxxxiii_N_91 ⚠️ | 1 | 159.574 | 159.574 | 159.574 | 159.574 | 0% | 0% |
| Revista_Tomo_Lxxxii_N_90 ⚠️ | 1 | 157.540 | 157.540 | 157.540 | 157.540 | 0% | 0% |
| Revista_N_171 ⚠️ | 1 | 149.827 | 149.827 | 149.827 | 149.827 | 0% | 0% |
| Revista_Tomo_Lxxxvii_N_95 ⚠️ | 1 | 142.068 | 142.068 | 142.068 | 142.068 | 0% | 0% |
| Revista_N_180 ⚠️ | 1 | 118.831 | 118.831 | 118.831 | 118.831 | 0% | 0% |
| Revista_N_1 ⚠️ | 1 | 50.481 | 50.481 | 50.481 | 50.481 | 0% | 0% |
| Revista Notas Históricas y Geográficas | 369 | 14.331 | 11.492 | 20.627 | 220.543 | 69% | 98% |
| Revista de geografía Norte Grande | 704 | 11.702 | 12.331 | 16.999 | 26.575 | 75% | 100% |
| Investigaciones Geográficas_ Una mirada desde el sur | 369 | 10.089 | 9.408 | 16.826 | 62.766 | 83% | 99% |
| Revista Geográfica de Valparaíso | 65 | 9.187 | 9.308 | 13.656 | 19.547 | 91% | 100% |
| esp | 134 | 9.035 | 9.404 | 16.152 | 24.342 | 84% | 100% |
| Revista Geográfica del Sur | 91 | 9.024 | 9.374 | 14.815 | 20.879 | 89% | 100% |
| Revista Geográfica de Chile Terra Australis | 101 | 7.956 | 7.681 | 12.237 | 16.915 | 99% | 100% |
| Boletín Electrónico de Geografía (BeGeo) | 1 | 7.821 | 7.821 | 7.821 | 7.821 | 100% | 100% |
| Revista Latinoamericana de Estudiantes de Geografía (RELEG) | 16 | 4.532 | 4.345 | 8.606 | 10.717 | 100% | 100% |

## Espanha

**Artigos:** 4.138 · **Revistas:** 15 · **Média:** 12.455 tok · **Mediana:** 12.994 tok · **P90:** 20.145 tok

| Revista | Artigos | Média | Mediana | P90 | Máx | @16 384 | @32 768 |
|---|---:|---:|---:|---:|---:|---:|---:|
| cuadgeo | 384 | 16.458 | 16.483 | 21.593 | 44.279 | 33% | 99% |
| Scripta Nova. Revista Electrónica de Geografía y Ciencias Sociales | 391 | 15.743 | 15.608 | 23.663 | 153.111 | 42% | 97% |
| Investigaciones Geográficas | 1 | 15.417 | 15.417 | 15.417 | 15.417 | 0% | 100% |
| Ciudad y Territorio Estudios Territoriales | 410 | 14.778 | 14.651 | 22.233 | 51.605 | 52% | 98% |
| ikara | 7 | 14.515 | 14.056 | 17.041 | 17.041 | 71% | 100% |
| Boletín de la Asociación de Geógrafos Españoles | 388 | 13.667 | 15.118 | 22.551 | 33.222 | 48% | 100% |
| REVISTA IKARA REVISTA DE GEOGRAFÍAS IBEROAMERICANAS | 35 | 13.599 | 13.293 | 17.842 | 29.277 | 69% | 100% |
| Anales de Geografía de la Universidad Complutense | 240 | 13.016 | 12.490 | 18.168 | 37.516 | 75% | 99% |
| Papeles de Geografía | 26 | 11.839 | 13.030 | 18.610 | 21.611 | 69% | 100% |
| estudiosgeograficos | 921 | 11.231 | 11.249 | 18.237 | 32.482 | 70% | 100% |
| dag | 253 | 10.448 | 11.678 | 16.649 | 28.298 | 76% | 100% |
| Geopolítica(s). Revista de estudios sobre espacio y poder | 290 | 10.365 | 9.074 | 19.302 | 43.251 | 69% | 99% |
| geographicalia | 199 | 10.160 | 10.088 | 16.294 | 23.030 | 80% | 100% |
| Geofocus - Revista Internacional de Ciencia y Tecnología de la información Geográfica | 247 | 10.135 | 10.225 | 16.498 | 27.500 | 83% | 100% |
| Polígonos. Revista de Geografía | 346 | 9.135 | 8.432 | 18.998 | 26.581 | 75% | 100% |

## México

**Artigos:** 1.052 · **Revistas:** 4 · **Média:** 7.452 tok · **Mediana:** 6.320 tok · **P90:** 14.550 tok

| Revista | Artigos | Média | Mediana | P90 | Máx | @16 384 | @32 768 |
|---|---:|---:|---:|---:|---:|---:|---:|
| regeo | 136 | 8.173 | 7.239 | 15.961 | 34.501 | 86% | 99% |
| Tlalli. Revista de Investigación en Geografía | 69 | 7.794 | 9.184 | 14.593 | 18.441 | 91% | 100% |
| Investigaciones Geográficas | 654 | 7.393 | 4.833 | 14.795 | 24.117 | 90% | 100% |
| UVserva | 193 | 7.020 | 6.341 | 12.210 | 20.785 | 97% | 100% |

## Portugal

**Artigos:** 1.303 · **Revistas:** 7 · **Média:** 9.321 tok · **Mediana:** 8.451 tok · **P90:** 14.710 tok

| Revista | Artigos | Média | Mediana | P90 | Máx | @16 384 | @32 768 |
|---|---:|---:|---:|---:|---:|---:|---:|
| getup | 66 | 14.226 | 8.100 | 25.710 | 106.330 | 88% | 91% |
| geografia ⚠️ | 200 | 13.555 | 8.260 | 33.257 | 132.813 | 78% | 89% |
| Revista CIDADES Comunidades e Territórios | 344 | 9.453 | 10.143 | 14.698 | 35.060 | 91% | 100% |
| Finisterra - Revista Portuguesa de Geografia | 296 | 8.823 | 9.504 | 14.015 | 27.600 | 93% | 100% |
| Physis Terrae - Revista Ibero-Afro-Americana de Geografia Física e Ambiente | 89 | 7.845 | 7.575 | 12.394 | 17.142 | 96% | 100% |
| Cadernos de Geografia | 114 | 6.579 | 6.489 | 11.166 | 15.047 | 98% | 100% |
| Territorium | 194 | 6.102 | 5.246 | 12.941 | 32.933 | 93% | 99% |

---

## Rankings

### 20 revistas com maior média de tokens (mín. 10 artigos)

| # | País | Revista | Artigos | Média | P90 | Cobre @32 768 |
|---|---|---|---:|---:|---:|---:|
| 1 | Espanha | cuadgeo | 384 | 16.458 | 21.593 | 99% |
| 2 | Espanha | Scripta Nova. Revista Electrónica de Geografía y Ciencias Sociales | 391 | 15.743 | 23.663 | 97% |
| 3 | Espanha | Ciudad y Territorio Estudios Territoriales | 410 | 14.778 | 22.233 | 98% |
| 4 | Chile | Revista Notas Históricas y Geográficas | 369 | 14.331 | 20.627 | 98% |
| 5 | Argentina | Población & Sociedad | 215 | 14.280 | 20.043 | 100% |
| 6 | Portugal | getup | 66 | 14.226 | 25.710 | 91% |
| 7 | Espanha | Boletín de la Asociación de Geógrafos Españoles | 388 | 13.667 | 22.551 | 100% |
| 8 | Espanha | REVISTA IKARA REVISTA DE GEOGRAFÍAS IBEROAMERICANAS | 35 | 13.599 | 17.842 | 100% |
| 9 | Portugal | geografia | 200 | 13.555 | 33.257 | 89% |
| 10 | Espanha | Anales de Geografía de la Universidad Complutense | 240 | 13.016 | 18.168 | 99% |
| 11 | Brasil | Ciência Geográfica | 216 | 12.989 | 15.498 | 99% |
| 12 | Brasil | Espaço em Revista | 264 | 12.505 | 13.906 | 97% |
| 13 | Brasil | Caminhos de Geografia | 520 | 12.489 | 17.309 | 100% |
| 14 | Argentina | Punto Sur | 198 | 12.346 | 19.079 | 100% |
| 15 | Brasil | Revista Continentes | 363 | 12.053 | 16.138 | 95% |
| 16 | Espanha | Papeles de Geografía | 26 | 11.839 | 18.610 | 100% |
| 17 | Brasil | Revista Brasileira de Geografia | 210 | 11.790 | 17.631 | 96% |
| 18 | Brasil | Revista da Anpege | 663 | 11.772 | 19.619 | 100% |
| 19 | Chile | Revista de geografía Norte Grande | 704 | 11.702 | 16.999 | 100% |
| 20 | Brasil | Geografia Ensino e Pesquisa | 559 | 11.663 | 14.460 | 98% |

### 20 revistas com menor média de tokens (mín. 10 artigos)

| # | País | Revista | Artigos | Média | P90 | Cobre @32 768 |
|---|---|---|---:|---:|---:|---:|
| 1 | Brasil | Revista Geografar | 367 | 4.476 | 11.558 | 100% |
| 2 | Chile | Revista Latinoamericana de Estudiantes de Geografía (RELEG) | 16 | 4.532 | 8.606 | 100% |
| 3 | Argentina | El ANUARIO DE LA DIVISIÓN GEOGRAFÍA | 25 | 5.077 | 9.158 | 100% |
| 4 | Brasil | Geonorte | 1.546 | 5.148 | 9.481 | 100% |
| 5 | Brasil | Revista Geoaraguaia | 285 | 6.047 | 9.269 | 100% |
| 6 | Brasil | História, Natureza e Espaço | 146 | 6.085 | 10.643 | 100% |
| 7 | Portugal | Territorium | 194 | 6.102 | 12.941 | 99% |
| 8 | Brasil | Geoambiente | 288 | 6.379 | 9.354 | 100% |
| 9 | Brasil | Ensaios de Geografia | 280 | 6.530 | 12.876 | 100% |
| 10 | Portugal | Cadernos de Geografia | 114 | 6.579 | 11.166 | 100% |
| 11 | Brasil | Ambiência | 689 | 6.681 | 10.717 | 100% |
| 12 | Brasil | Tempo Técnica Território | 149 | 6.783 | 12.468 | 98% |
| 13 | Brasil | Geoconexões | 193 | 6.904 | 10.156 | 100% |
| 14 | Brasil | Boletim Gaúcho de Geografia | 642 | 6.961 | 13.211 | 100% |
| 15 | Brasil | Territorium Terram | 246 | 6.963 | 10.852 | 100% |
| 16 | México | UVserva | 193 | 7.020 | 12.210 | 100% |
| 17 | Brasil | Espacialidades | 488 | 7.124 | 11.902 | 100% |
| 18 | Brasil | Perspectiva Geográfica | 215 | 7.217 | 10.974 | 100% |
| 19 | Argentina | Geografía y Sistemas de Información Geográfica (GeoSIG) | 195 | 7.244 | 10.871 | 100% |
| 20 | Brasil | Geonordeste | 371 | 7.328 | 11.056 | 100% |

---

*⚠️ revistas onde menos de 90% dos artigos cabem no budget do Prompt A com `max_model_len=32 768`.*