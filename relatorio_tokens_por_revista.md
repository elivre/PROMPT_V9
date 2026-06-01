# Relatório de Tokens por Revista — Qwen2Tokenizer

**Gerado em:** 2026-05-15 17:26  
**Modelo/Tokenizador:** `Qwen3.6-27B` (Qwen2Tokenizer, BPE, vocab 248 044)  
**Dataset:** `/home/nv/DATA/dataset_download/txt_limpos`  
**Limiar de contexto útil:** 2396 tokens (max_model_len=4096 − saída 1600 − margem 100)

---

## Resultados-chave

> **88,5% dos artigos excedem o limiar de contexto útil (2.396 tokens)** com `max_model_len=4096`.
> O `pre_processamento_v8.py` não é opcional — é essencial para praticamente todo o dataset.

| Métrica | Valor |
|---|---|
| Média global de tokens | **8.491** |
| Mediana global de tokens | **7.664** |
| Artigos acima do limiar (2.396 tok) | **36.825 — 88,5% do total** |
| Revista com maior média | Población & Sociedad (Argentina) — 12.527 tok |
| Revista com menor média | Geograficando (Argentina) — 681 tok (1 artigo) |
| Artigo mais longo | 541.957 tokens |
| Artigo mais curto | 2 tokens |

**Por país — média de tokens:**

| País | Artigos | Revistas | Média | Mediana |
|---|---:|---:|---:|---:|
| Brasil | 30.884 | 78 | 7.653 | 7.302 |
| Argentina | 2.293 | 15 | 8.275 | 8.023 |
| Portugal | 1.303 | 7 | 8.272 | 7.500 |
| México | 1.052 | 4 | 6.654 | 5.638 |
| Espanha | 4.138 | 15 | 11.044 | 11.497 |
| Chile | 1.932 | 91 | 17.832 | 9.814 |

> **Chile** apresenta média elevada (17.832) puxada por outliers extremos — verificar revistas individualmente.

**Revistas com maior e menor média (mínimo 10 artigos):**

| | Revista | País | Artigos | Média |
|---|---|---|---:|---:|
| Maior média | cuadgeo | Espanha | 384 | 14.667 tok |
| Menor média | Revista Geografar | Brasil | 367 | 3.853 tok |

**Recomendação:** usar `--max_chars 9000` no `pre_processamento_v8.py` (compatível com `max_model_len=4096`).
Mesmo com esse limite, artigos com mediana ~7.600 tokens terão o miolo descartado — o que é esperado e correto pela estratégia de truncamento (início + fim preservados).

---

## Resumo geral

| Métrica | Valor |
|---|---|
| Total de artigos | 41,602 |
| Total de revistas | 210 |
| Países | 6 |
| Média global de tokens | 8,491 |
| Mediana global de tokens | 7,664 |
| Desvio padrão | 10,949 |
| Mínimo | 2 |
| Máximo | 541,957 |
| Artigos acima do limiar (2396 tok) | 36,825 (88.5%) |

---

## Argentina

**Artigos:** 2,293 · **Revistas:** 15 · **Média:** 8,275 tok · **Mediana:** 8,023 tok

| Revista | Artigos | Média | Mediana | Mín | Máx | P75 | % > 2396 tok |
|---|---:|---:|---:|---:|---:|---:|---:|
| Población & Sociedad ⚠️ | 215 | 12,527 | 13,936 | 427 | 23,856 | 15,863 | 97% |
| Punto Sur ⚠️ | 198 | 10,846 | 11,935 | 561 | 22,098 | 14,477 | 97% |
| Revista Universitaria de Geografía (RUG) ⚠️ | 116 | 10,084 | 10,523 | 548 | 24,647 | 14,164 | 78% |
| locale ⚠️ | 61 | 8,302 | 7,680 | 93 | 24,532 | 10,779 | 93% |
| Revista Geográfica Digital ⚠️ | 207 | 8,302 | 8,206 | 329 | 21,105 | 10,896 | 91% |
| Cardinalis ⚠️ | 306 | 8,046 | 8,211 | 37 | 19,362 | 11,308 | 90% |
| Boletín de Estudios Geográficos ⚠️ | 126 | 7,980 | 8,170 | 584 | 26,007 | 9,750 | 90% |
| Boletín Geográfico ⚠️ | 171 | 7,431 | 7,043 | 382 | 31,644 | 9,270 | 91% |
| Revista Huellas ⚠️ | 249 | 7,168 | 8,024 | 223 | 15,651 | 10,022 | 83% |
| POSICIÓN ⚠️ | 239 | 6,783 | 6,738 | 398 | 23,318 | 9,018 | 84% |
| Revista Párrafos Geográficos ⚠️ | 181 | 6,700 | 6,371 | 150 | 28,410 | 9,048 | 82% |
| Geografía y Sistemas de Información Geográfica (GeoSIG) ⚠️ | 195 | 6,440 | 6,913 | 808 | 15,575 | 8,470 | 84% |
| rdg ⚠️ | 3 | 4,859 | 4,410 | 3,121 | 7,046 | 7,046 | 100% |
| El ANUARIO DE LA DIVISIÓN GEOGRAFÍA ⚠️ | 25 | 4,421 | 3,749 | 302 | 12,816 | 6,093 | 64% |
| Geograficando | 1 | 681 | 681 | 681 | 681 | 681 | 0% |

## Brasil

**Artigos:** 30,884 · **Revistas:** 78 · **Média:** 7,653 tok · **Mediana:** 7,302 tok

| Revista | Artigos | Média | Mediana | Mín | Máx | P75 | % > 2396 tok |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ciência Geográfica ⚠️ | 216 | 11,147 | 8,367 | 1,317 | 338,858 | 10,338 | 99% |
| Caminhos de Geografia ⚠️ | 520 | 10,885 | 10,486 | 4,272 | 21,788 | 12,658 | 100% |
| Espaço em Revista ⚠️ | 264 | 10,678 | 7,949 | 292 | 182,154 | 9,937 | 95% |
| Revista Continentes ⚠️ | 363 | 10,379 | 6,850 | 11 | 218,501 | 10,016 | 82% |
| Revista Brasileira de Geografia ⚠️ | 210 | 10,374 | 7,330 | 231 | 209,242 | 11,210 | 85% |
| Revista da Anpege ⚠️ | 663 | 10,099 | 9,786 | 169 | 28,655 | 12,721 | 94% |
| Geografia Ensino e Pesquisa ⚠️ | 559 | 10,023 | 8,345 | 562 | 147,337 | 10,530 | 99% |
| Revista Nera ⚠️ | 683 | 10,013 | 10,362 | 151 | 28,083 | 12,782 | 95% |
| Cadernos Metrópole ⚠️ | 579 | 9,836 | 10,099 | 113 | 33,524 | 13,025 | 93% |
| Geographia ⚠️ | 286 | 9,833 | 10,006 | 303 | 113,052 | 12,440 | 93% |
| Revista Pegada ⚠️ | 371 | 9,379 | 9,286 | 72 | 47,527 | 12,260 | 89% |
| Revista Brasileira de Estudos Urbanos e Regionais ⚠️ | 762 | 9,363 | 10,002 | 81 | 30,077 | 12,066 | 90% |
| Geografia em Questão ⚠️ | 273 | 9,150 | 8,663 | 35 | 82,675 | 11,576 | 86% |
| Caderno Prudentino de Geografia ⚠️ | 298 | 8,955 | 8,420 | 13 | 130,702 | 11,273 | 88% |
| Formação ⚠️ | 633 | 8,662 | 8,543 | 119 | 32,691 | 11,528 | 88% |
| Hygeia ⚠️ | 502 | 8,597 | 8,271 | 1,536 | 20,526 | 10,403 | 99% |
| Geografia (UEL) ⚠️ | 375 | 8,569 | 7,341 | 43 | 541,957 | 9,297 | 91% |
| Geografares ⚠️ | 217 | 8,517 | 8,594 | 76 | 40,830 | 11,857 | 80% |
| Revista Latino-americana de Geografia e Gênero ⚠️ | 538 | 8,473 | 8,388 | 58 | 52,716 | 11,144 | 90% |
| Sociedade e Território ⚠️ | 295 | 8,445 | 8,670 | 137 | 14,276 | 10,113 | 95% |
| Guaju ⚠️ | 205 | 8,371 | 8,123 | 169 | 25,881 | 11,100 | 93% |
| Geousp ⚠️ | 693 | 8,348 | 8,610 | 211 | 26,260 | 10,646 | 89% |
| Ateliê Geográfico ⚠️ | 373 | 8,242 | 8,413 | 994 | 18,858 | 9,726 | 93% |
| Revista Equador ⚠️ | 355 | 8,231 | 8,165 | 3,222 | 17,676 | 9,876 | 100% |
| Brazilian Geographical Journal ⚠️ | 299 | 8,199 | 7,617 | 33 | 24,117 | 10,332 | 97% |
| GeoUerj ⚠️ | 976 | 8,128 | 7,870 | 2 | 24,645 | 10,390 | 93% |
| MERCATOR ⚠️ | 528 | 8,101 | 7,968 | 102 | 26,717 | 10,387 | 93% |
| Boletim Paulista de Geografia ⚠️ | 767 | 8,012 | 7,502 | 155 | 42,531 | 10,512 | 86% |
| Revista Tamoios ⚠️ | 353 | 8,003 | 7,748 | 198 | 22,901 | 10,342 | 92% |
| Cadernau ⚠️ | 76 | 7,994 | 7,482 | 625 | 40,201 | 10,431 | 89% |
| Espaço Aberto ⚠️ | 374 | 7,971 | 8,337 | 61 | 21,694 | 10,430 | 86% |
| Geografia em Atos ⚠️ | 428 | 7,902 | 6,698 | 3 | 114,802 | 9,310 | 86% |
| Revista do Departamento de Geografia da USP ⚠️ | 744 | 7,883 | 7,404 | 166 | 27,253 | 9,789 | 97% |
| Revista Presença Geográfica ⚠️ | 136 | 7,851 | 7,407 | 622 | 22,945 | 9,344 | 99% |
| Acta Geográfica ⚠️ | 292 | 7,708 | 7,356 | 1,193 | 16,745 | 9,376 | 98% |
| Revista Paranaense de Desenvolvimento ⚠️ | 318 | 7,650 | 8,307 | 42 | 20,132 | 9,859 | 88% |
| SOCIEDADE&NATUREZA ⚠️ | 502 | 7,536 | 7,446 | 107 | 15,066 | 8,894 | 98% |
| Geosul ⚠️ | 376 | 7,534 | 7,347 | 89 | 17,139 | 9,444 | 95% |
| Geografias ⚠️ | 225 | 7,529 | 6,607 | 91 | 36,774 | 9,146 | 88% |
| Revista Brasileira de Educação em Geografia ⚠️ | 479 | 7,494 | 7,703 | 37 | 16,786 | 9,830 | 92% |
| Para Onde!_ ⚠️ | 422 | 7,478 | 6,956 | 282 | 36,301 | 9,464 | 96% |
| Geograficidade ⚠️ | 326 | 7,459 | 7,811 | 29 | 23,985 | 11,102 | 78% |
| Terr@ Plural ⚠️ | 515 | 7,420 | 7,352 | 28 | 30,412 | 9,496 | 91% |
| Terra Livre ⚠️ | 380 | 7,404 | 7,428 | 45 | 17,939 | 10,091 | 87% |
| Revista Eletrônica da ABG Três Lagoas ⚠️ | 276 | 7,275 | 7,308 | 43 | 19,173 | 9,437 | 88% |
| Geoingá ⚠️ | 272 | 7,251 | 7,261 | 212 | 16,380 | 8,961 | 96% |
| Boletim Goiano de Geografia ⚠️ | 83 | 7,212 | 7,163 | 154 | 13,420 | 8,799 | 96% |
| Entre-Lugar ⚠️ | 21 | 7,166 | 7,303 | 366 | 13,338 | 8,649 | 86% |
| Caderno de Estudos Geoambientais ⚠️ | 48 | 7,121 | 6,773 | 2,413 | 13,190 | 8,826 | 100% |
| Geosaberes ⚠️ | 510 | 7,090 | 6,851 | 130 | 58,490 | 8,374 | 95% |
| Geografia Unesp-Rio Claro ⚠️ | 348 | 7,063 | 6,679 | 75 | 27,875 | 8,751 | 95% |
| Estudos Geográficos ⚠️ | 446 | 7,024 | 7,342 | 54 | 84,781 | 10,359 | 70% |
| Ra'e Ga ⚠️ | 927 | 6,964 | 6,813 | 6 | 20,907 | 9,210 | 90% |
| Boletim de Geografia ⚠️ | 803 | 6,758 | 6,646 | 4 | 31,172 | 9,434 | 81% |
| Revista Tocantinense de Geografia ⚠️ | 406 | 6,688 | 6,560 | 564 | 15,729 | 8,347 | 92% |
| Revista da Casa da Geografia de Sobral ⚠️ | 555 | 6,638 | 6,470 | 42 | 20,409 | 8,372 | 92% |
| Boletim Campineiro de Geografia ⚠️ | 308 | 6,586 | 6,842 | 27 | 15,297 | 9,146 | 84% |
| Revista de Geografia (UFJF) ⚠️ | 208 | 6,569 | 6,008 | 1,335 | 15,986 | 8,060 | 95% |
| Tópos ⚠️ | 152 | 6,559 | 5,912 | 201 | 22,645 | 8,636 | 85% |
| Espaço e Cultura ⚠️ | 259 | 6,520 | 6,551 | 18 | 17,465 | 9,278 | 79% |
| Geomae ⚠️ | 204 | 6,456 | 6,221 | 388 | 23,164 | 8,238 | 91% |
| Pesquisar ⚠️ | 171 | 6,353 | 6,258 | 132 | 16,324 | 8,161 | 89% |
| Geonordeste ⚠️ | 371 | 6,266 | 6,304 | 88 | 20,956 | 7,907 | 91% |
| Revista de Ensino de Geografia ⚠️ | 232 | 6,244 | 6,079 | 140 | 18,433 | 8,484 | 87% |
| Perspectiva Geográfica ⚠️ | 215 | 6,175 | 6,360 | 25 | 13,445 | 7,923 | 89% |
| Espacialidades ⚠️ | 488 | 6,131 | 5,604 | 78 | 20,290 | 8,194 | 89% |
| Tempo Técnica Território ⚠️ | 149 | 6,017 | 5,481 | 36 | 33,282 | 7,362 | 79% |
| Boletim Gaúcho de Geografia ⚠️ | 642 | 6,000 | 5,476 | 122 | 70,652 | 8,842 | 72% |
| Ambiência ⚠️ | 689 | 5,943 | 5,777 | 90 | 32,229 | 7,381 | 92% |
| Territorium Terram ⚠️ | 246 | 5,933 | 5,516 | 130 | 20,095 | 7,395 | 94% |
| Geoconexões ⚠️ | 193 | 5,878 | 6,152 | 143 | 12,269 | 7,581 | 92% |
| Geoambiente ⚠️ | 288 | 5,595 | 5,218 | 1,383 | 11,923 | 6,736 | 98% |
| Ensaios de Geografia ⚠️ | 280 | 5,581 | 5,417 | 15 | 21,051 | 8,719 | 66% |
| Revista Geoaraguaia ⚠️ | 285 | 5,305 | 4,878 | 286 | 42,172 | 6,433 | 92% |
| História, Natureza e Espaço ⚠️ | 146 | 5,157 | 4,788 | 164 | 16,403 | 7,126 | 82% |
| Geonorte ⚠️ | 1,546 | 4,468 | 3,774 | 146 | 19,615 | 5,922 | 73% |
| Revista Geografar | 367 | 3,853 | 1,440 | 5 | 22,969 | 7,021 | 47% |
| eMetrópolis ⚠️ | 1 | 2,772 | 2,772 | 2,772 | 2,772 | 2,772 | 100% |

## Chile

**Artigos:** 1,932 · **Revistas:** 91 · **Média:** 17,832 tok · **Mediana:** 9,814 tok

| Revista | Artigos | Média | Mediana | Mín | Máx | P75 | % > 2396 tok |
|---|---:|---:|---:|---:|---:|---:|---:|
| Revista_Tomo_Lxvi_Lxvii_N_70_71 ⚠️ | 1 | 339,682 | 339,682 | 339,682 | 339,682 | 339,682 | 100% |
| Revista_Tomo_Lxxvi_Lxxvii_N_84_85 ⚠️ | 1 | 330,027 | 330,027 | 330,027 | 330,027 | 330,027 | 100% |
| Revista_Tomo_Lxviii_Lxix_N_72_73 ⚠️ | 1 | 308,667 | 308,667 | 308,667 | 308,667 | 308,667 | 100% |
| Revista_Ano_Xii_Tomo_Xliii_N_47 ⚠️ | 1 | 264,911 | 264,911 | 264,911 | 264,911 | 264,911 | 100% |
| Revista_Ano_Ii_Tomo_Iv_N_8 ⚠️ | 1 | 243,663 | 243,663 | 243,663 | 243,663 | 243,663 | 100% |
| Revista_Tomo_Li_N_55 ⚠️ | 1 | 242,421 | 242,421 | 242,421 | 242,421 | 242,421 | 100% |
| Revista_Ano_Xiii_Tomo_Xlv_N_49 ⚠️ | 1 | 241,962 | 241,962 | 241,962 | 241,962 | 241,962 | 100% |
| Revista_Ano_I_No_2_3_Y_4 ⚠️ | 1 | 239,419 | 239,419 | 239,419 | 239,419 | 239,419 | 100% |
| Revista_Tomo_Lvi_N_60 ⚠️ | 1 | 234,460 | 234,460 | 234,460 | 234,460 | 234,460 | 100% |
| Revista_Tomo_Liii_N_57 ⚠️ | 1 | 228,292 | 228,292 | 228,292 | 228,292 | 228,292 | 100% |
| Revista_Ano_Viii_Tomo_Xxviii_N_32 ⚠️ | 1 | 220,516 | 220,516 | 220,516 | 220,516 | 220,516 | 100% |
| Revista_Ano_Ii_N_5_6 ⚠️ | 1 | 219,415 | 219,415 | 219,415 | 219,415 | 219,415 | 100% |
| Revista_Ano_Xii_Tomo_Xlii_N_46 ⚠️ | 1 | 218,886 | 218,886 | 218,886 | 218,886 | 218,886 | 100% |
| Revista_Ano_Xii_Tomo_Xliv_N_48 ⚠️ | 1 | 218,732 | 218,732 | 218,732 | 218,732 | 218,732 | 100% |
| Revista_Ano_Xii_Tomo_Xli_N_45 ⚠️ | 1 | 216,967 | 216,967 | 216,967 | 216,967 | 216,967 | 100% |
| Revista_Ano_Iii_Tomo_Vii_N_12 ⚠️ | 1 | 216,125 | 216,125 | 216,125 | 216,125 | 216,125 | 100% |
| Revista_Ano_Iii_Tomo_Vii_N_11 ⚠️ | 1 | 215,701 | 215,701 | 215,701 | 215,701 | 215,701 | 100% |
| Revista_Ano_Iv_Tomo_Xii_N_16 ⚠️ | 1 | 214,269 | 214,269 | 214,269 | 214,269 | 214,269 | 100% |
| Revista_Tomo_Lxiii_N_67 ⚠️ | 1 | 213,146 | 213,146 | 213,146 | 213,146 | 213,146 | 100% |
| Revista_Ano_Iii_Tomo_Vi_N_10 ⚠️ | 1 | 211,965 | 211,965 | 211,965 | 211,965 | 211,965 | 100% |
| Revista_Ano_Iv_Tomo_X_N_14 ⚠️ | 1 | 210,570 | 210,570 | 210,570 | 210,570 | 210,570 | 100% |
| Revista_Ano_Ix_Tomo_Xxxii_N_36 ⚠️ | 1 | 209,493 | 209,493 | 209,493 | 209,493 | 209,493 | 100% |
| Revista_Ano_Iv_Tomo_Xi_N_15 ⚠️ | 1 | 209,176 | 209,176 | 209,176 | 209,176 | 209,176 | 100% |
| Revista_Ano_Vi_Tomo_Xx_N_24 ⚠️ | 1 | 208,195 | 208,195 | 208,195 | 208,195 | 208,195 | 100% |
| Revista_Ano_Xiii_Tomo_Xlvi_N_50 ⚠️ | 1 | 208,148 | 208,148 | 208,148 | 208,148 | 208,148 | 100% |
| Revista_Tomo_Lii_N_56 ⚠️ | 1 | 208,059 | 208,059 | 208,059 | 208,059 | 208,059 | 100% |
| Revista_Ano_Viii_Tomo_Xxvi_N_30 ⚠️ | 1 | 207,439 | 207,439 | 207,439 | 207,439 | 207,439 | 100% |
| Revista_Ano_Iv_Tomo_Ix_N_13 ⚠️ | 1 | 207,247 | 207,247 | 207,247 | 207,247 | 207,247 | 100% |
| Revista_Ano_V_Tomo_Xiii_N_17 ⚠️ | 1 | 206,430 | 206,430 | 206,430 | 206,430 | 206,430 | 100% |
| Revista_Ano_V_Tomo_Xiv_N_18 ⚠️ | 1 | 206,395 | 206,395 | 206,395 | 206,395 | 206,395 | 100% |
| Revista_Ano_Vii_Tomo_Xxiii_N_27 ⚠️ | 1 | 206,223 | 206,223 | 206,223 | 206,223 | 206,223 | 100% |
| Revista_Ano_Ii_Tomo_Iii_N_7 ⚠️ | 1 | 204,522 | 204,522 | 204,522 | 204,522 | 204,522 | 100% |
| Revista_Ano_X_Tomo_Xxxv_N_39 ⚠️ | 1 | 203,135 | 203,135 | 203,135 | 203,135 | 203,135 | 100% |
| Revista_Ano_X_Tomo_Xxxvi_N_40 ⚠️ | 1 | 202,377 | 202,377 | 202,377 | 202,377 | 202,377 | 100% |
| Revista_Ano_V_Tomo_Xv_N_19 ⚠️ | 1 | 202,373 | 202,373 | 202,373 | 202,373 | 202,373 | 100% |
| Revista_Ano_Ix_Tomo_Xxix_N_33 ⚠️ | 1 | 202,345 | 202,345 | 202,345 | 202,345 | 202,345 | 100% |
| Revista_Tomo_Lxi_N_65 ⚠️ | 1 | 201,446 | 201,446 | 201,446 | 201,446 | 201,446 | 100% |
| Revista_Ano_X_Tomo_Xxxiii_N_37 ⚠️ | 1 | 201,026 | 201,026 | 201,026 | 201,026 | 201,026 | 100% |
| Revista_Ano_Xi_Tomo_Xxxvii_N_41 ⚠️ | 1 | 200,597 | 200,597 | 200,597 | 200,597 | 200,597 | 100% |
| Revista_Ano_Vii_Tomo_Xxiv_N_28 ⚠️ | 1 | 199,380 | 199,380 | 199,380 | 199,380 | 199,380 | 100% |
| Revista_Ano_X_Tomo_Xxxiv_N_38 ⚠️ | 1 | 199,261 | 199,261 | 199,261 | 199,261 | 199,261 | 100% |
| Revista_Ano_Xi_Tomo_Xxxviii_N_42 ⚠️ | 1 | 199,201 | 199,201 | 199,201 | 199,201 | 199,201 | 100% |
| Revista_Ano_V_Tomo_Xvi_N_20 ⚠️ | 1 | 196,813 | 196,813 | 196,813 | 196,813 | 196,813 | 100% |
| Revista_Ano_Iii_Tomo_V_N_9 ⚠️ | 1 | 195,950 | 195,950 | 195,950 | 195,950 | 195,950 | 100% |
| Revista_184 ⚠️ | 1 | 194,349 | 194,349 | 194,349 | 194,349 | 194,349 | 100% |
| Revista_Ano_Vii_Tomo_Xxii_N_26 ⚠️ | 1 | 194,043 | 194,043 | 194,043 | 194,043 | 194,043 | 100% |
| Revista_Ano_Xi_Tomo_Xxxix_N_43 ⚠️ | 1 | 193,695 | 193,695 | 193,695 | 193,695 | 193,695 | 100% |
| Revista_Ano_Viii_Tomo_Xxv_N_29 ⚠️ | 1 | 193,415 | 193,415 | 193,415 | 193,415 | 193,415 | 100% |
| Revista_Ano_Xi_Tomo_Xl_N_44 ⚠️ | 1 | 193,274 | 193,274 | 193,274 | 193,274 | 193,274 | 100% |
| Revista_Ano_Viii_Tomo_Xxvii_N_31 ⚠️ | 1 | 192,314 | 192,314 | 192,314 | 192,314 | 192,314 | 100% |
| Revista_N_174 ⚠️ | 1 | 190,269 | 190,269 | 190,269 | 190,269 | 190,269 | 100% |
| Revista_Ano_Vi_Tomo_Xix_N_23 ⚠️ | 1 | 187,572 | 187,572 | 187,572 | 187,572 | 187,572 | 100% |
| Revista_Tomo_Lvii_N_61 ⚠️ | 1 | 186,123 | 186,123 | 186,123 | 186,123 | 186,123 | 100% |
| Revista_Ano_Vii_Tomo_Xxi_N_25 ⚠️ | 1 | 185,824 | 185,824 | 185,824 | 185,824 | 185,824 | 100% |
| Revista_Ano_Ix_Tomo_Xxxi_N_35 ⚠️ | 1 | 183,782 | 183,782 | 183,782 | 183,782 | 183,782 | 100% |
| Revista_Ano_Xiii_Tomo_Xlviii_N_52 ⚠️ | 1 | 181,987 | 181,987 | 181,987 | 181,987 | 181,987 | 100% |
| Revista_Tomo_Lx_N_64 ⚠️ | 1 | 181,166 | 181,166 | 181,166 | 181,166 | 181,166 | 100% |
| Revista_Ano_Vi_Tomo_Xvii_N_21 ⚠️ | 1 | 179,378 | 179,378 | 179,378 | 179,378 | 179,378 | 100% |
| Revista_N_183 ⚠️ | 1 | 177,804 | 177,804 | 177,804 | 177,804 | 177,804 | 100% |
| Revista_Tomo_Lviii_N_62 ⚠️ | 1 | 176,117 | 176,117 | 176,117 | 176,117 | 176,117 | 100% |
| Revista_Tomo_Lv_N_59 ⚠️ | 1 | 175,770 | 175,770 | 175,770 | 175,770 | 175,770 | 100% |
| Revista_Ano_Vi_Tomo_Xviii_N_22 ⚠️ | 1 | 175,595 | 175,595 | 175,595 | 175,595 | 175,595 | 100% |
| Revista_Tomo_Lxxxvi_N_94 ⚠️ | 1 | 175,144 | 175,144 | 175,144 | 175,144 | 175,144 | 100% |
| Revista_Tomo_Lxxxv_N_93 ⚠️ | 1 | 174,164 | 174,164 | 174,164 | 174,164 | 174,164 | 100% |
| Revista_Tomo_Lix_N_63 ⚠️ | 1 | 173,275 | 173,275 | 173,275 | 173,275 | 173,275 | 100% |
| Revista_Ano_Xiv_Tomo_L_N_54 ⚠️ | 1 | 172,283 | 172,283 | 172,283 | 172,283 | 172,283 | 100% |
| Revista_Tomo_Lxii_N_66 ⚠️ | 1 | 172,134 | 172,134 | 172,134 | 172,134 | 172,134 | 100% |
| Revista_Ano_Xiv_Tomo_Xlix_N_53 ⚠️ | 1 | 169,933 | 169,933 | 169,933 | 169,933 | 169,933 | 100% |
| Revista_N_175 ⚠️ | 1 | 163,178 | 163,178 | 163,178 | 163,178 | 163,178 | 100% |
| Revista_Ano_Ix_Tomo_Xxx_N_34 ⚠️ | 1 | 161,816 | 161,816 | 161,816 | 161,816 | 161,816 | 100% |
| Revista_Ano_Xiii_Tomo_Xlvii_N_51 ⚠️ | 1 | 160,524 | 160,524 | 160,524 | 160,524 | 160,524 | 100% |
| Revista_Tomo_Lxxxiv_N_92 ⚠️ | 1 | 157,954 | 157,954 | 157,954 | 157,954 | 157,954 | 100% |
| Revista_Sochigeo_No_177 ⚠️ | 1 | 154,006 | 154,006 | 154,006 | 154,006 | 154,006 | 100% |
| Revista_N_169 ⚠️ | 1 | 149,482 | 149,482 | 149,482 | 149,482 | 149,482 | 100% |
| Revista_Tomo_Lxx_N_74 ⚠️ | 1 | 149,458 | 149,458 | 149,458 | 149,458 | 149,458 | 100% |
| Revista_N_181 ⚠️ | 1 | 144,236 | 144,236 | 144,236 | 144,236 | 144,236 | 100% |
| Revista_Tomo_Lxxxiii_N_91 ⚠️ | 1 | 142,321 | 142,321 | 142,321 | 142,321 | 142,321 | 100% |
| Revista_Tomo_Lxxxii_N_90 ⚠️ | 1 | 141,757 | 141,757 | 141,757 | 141,757 | 141,757 | 100% |
| Revista_N_171 ⚠️ | 1 | 131,089 | 131,089 | 131,089 | 131,089 | 131,089 | 100% |
| Revista_Tomo_Lxxxvii_N_95 ⚠️ | 1 | 129,829 | 129,829 | 129,829 | 129,829 | 129,829 | 100% |
| Revista_N_180 ⚠️ | 1 | 105,155 | 105,155 | 105,155 | 105,155 | 105,155 | 100% |
| Revista_N_1 ⚠️ | 1 | 46,043 | 46,043 | 46,043 | 46,043 | 46,043 | 100% |
| Revista Notas Históricas y Geográficas ⚠️ | 369 | 12,738 | 10,197 | 444 | 198,326 | 14,055 | 95% |
| Revista de geografía Norte Grande ⚠️ | 704 | 10,315 | 10,862 | 48 | 23,964 | 13,009 | 93% |
| Investigaciones Geográficas_ Una mirada desde el sur ⚠️ | 369 | 9,017 | 8,340 | 3 | 56,244 | 11,691 | 88% |
| Revista Geográfica de Valparaíso ⚠️ | 65 | 8,045 | 8,222 | 1,112 | 16,951 | 10,534 | 94% |
| Revista Geográfica del Sur ⚠️ | 91 | 8,035 | 8,367 | 562 | 18,141 | 10,580 | 89% |
| esp ⚠️ | 134 | 7,899 | 8,242 | 201 | 21,552 | 11,323 | 78% |
| Revista Geográfica de Chile Terra Australis ⚠️ | 101 | 7,211 | 6,791 | 512 | 15,156 | 9,541 | 95% |
| Boletín Electrónico de Geografía (BeGeo) ⚠️ | 1 | 7,010 | 7,010 | 7,010 | 7,010 | 7,010 | 100% |
| Revista Latinoamericana de Estudiantes de Geografía (RELEG) ⚠️ | 16 | 3,944 | 3,772 | 278 | 9,409 | 5,555 | 69% |

## Espanha

**Artigos:** 4,138 · **Revistas:** 15 · **Média:** 11,044 tok · **Mediana:** 11,497 tok

| Revista | Artigos | Média | Mediana | Mín | Máx | P75 | % > 2396 tok |
|---|---:|---:|---:|---:|---:|---:|---:|
| cuadgeo ⚠️ | 384 | 14,667 | 14,627 | 838 | 41,329 | 16,786 | 100% |
| Scripta Nova. Revista Electrónica de Geografía y Ciencias Sociales ⚠️ | 391 | 13,818 | 13,599 | 21 | 153,677 | 16,485 | 93% |
| Investigaciones Geográficas ⚠️ | 1 | 12,972 | 12,972 | 12,972 | 12,972 | 12,972 | 100% |
| Ciudad y Territorio Estudios Territoriales ⚠️ | 410 | 12,919 | 12,707 | 398 | 44,778 | 16,238 | 96% |
| ikara ⚠️ | 7 | 12,406 | 11,999 | 11,078 | 14,627 | 13,775 | 100% |
| Boletín de la Asociación de Geógrafos Españoles ⚠️ | 388 | 12,296 | 13,472 | 749 | 29,395 | 16,786 | 82% |
| REVISTA IKARA REVISTA DE GEOGRAFÍAS IBEROAMERICANAS ⚠️ | 35 | 11,765 | 11,516 | 4,233 | 24,919 | 13,565 | 100% |
| Anales de Geografía de la Universidad Complutense ⚠️ | 240 | 11,488 | 10,945 | 1,695 | 35,501 | 12,990 | 100% |
| Papeles de Geografía ⚠️ | 26 | 10,537 | 11,908 | 3,160 | 19,582 | 13,299 | 100% |
| estudiosgeograficos ⚠️ | 921 | 9,988 | 10,076 | 49 | 28,299 | 13,494 | 93% |
| dag ⚠️ | 253 | 9,430 | 10,614 | 986 | 26,195 | 13,132 | 85% |
| Geofocus - Revista Internacional de Ciencia y Tecnología de la información Geográfica ⚠️ | 247 | 9,168 | 9,246 | 398 | 27,476 | 11,883 | 90% |
| Geopolítica(s). Revista de estudios sobre espacio y poder ⚠️ | 290 | 9,125 | 7,812 | 414 | 37,455 | 13,934 | 84% |
| geographicalia ⚠️ | 199 | 8,985 | 9,030 | 651 | 19,899 | 12,025 | 92% |
| Polígonos. Revista de Geografía ⚠️ | 346 | 8,011 | 7,448 | 95 | 23,351 | 12,917 | 69% |

## México

**Artigos:** 1,052 · **Revistas:** 4 · **Média:** 6,654 tok · **Mediana:** 5,638 tok

| Revista | Artigos | Média | Mediana | Mín | Máx | P75 | % > 2396 tok |
|---|---:|---:|---:|---:|---:|---:|---:|
| regeo ⚠️ | 136 | 7,207 | 6,392 | 24 | 30,781 | 9,307 | 84% |
| Tlalli. Revista de Investigación en Geografía ⚠️ | 69 | 6,818 | 7,952 | 378 | 17,167 | 10,829 | 67% |
| Investigaciones Geográficas ⚠️ | 654 | 6,649 | 4,340 | 224 | 22,515 | 11,013 | 66% |
| UVserva ⚠️ | 193 | 6,221 | 5,654 | 472 | 19,784 | 8,127 | 92% |

## Portugal

**Artigos:** 1,303 · **Revistas:** 7 · **Média:** 8,272 tok · **Mediana:** 7,500 tok

| Revista | Artigos | Média | Mediana | Mín | Máx | P75 | % > 2396 tok |
|---|---:|---:|---:|---:|---:|---:|---:|
| getup ⚠️ | 66 | 12,168 | 6,818 | 191 | 90,237 | 9,049 | 91% |
| geografia ⚠️ | 200 | 11,902 | 7,036 | 197 | 114,597 | 11,539 | 88% |
| Revista CIDADES Comunidades e Territórios ⚠️ | 344 | 8,463 | 9,670 | 570 | 30,853 | 11,547 | 84% |
| Finisterra - Revista Portuguesa de Geografia ⚠️ | 296 | 7,997 | 8,566 | 252 | 24,467 | 10,609 | 89% |
| Physis Terrae - Revista Ibero-Afro-Americana de Geografia Física e Ambiente ⚠️ | 89 | 6,833 | 6,813 | 79 | 15,227 | 8,872 | 89% |
| Cadernos de Geografia ⚠️ | 114 | 5,825 | 5,900 | 198 | 13,141 | 8,137 | 82% |
| Territorium ⚠️ | 194 | 5,383 | 4,757 | 8 | 32,767 | 7,669 | 66% |

---

## Ranking — 20 revistas com maior média de tokens

| # | País | Revista | Artigos | Média | Mediana | % > 2396 tok |
|---|---|---|---:|---:|---:|---:|
| 1 | Chile | Revista_Tomo_Lxvi_Lxvii_N_70_71 | 1 | 339,682 | 339,682 | 100% |
| 2 | Chile | Revista_Tomo_Lxxvi_Lxxvii_N_84_85 | 1 | 330,027 | 330,027 | 100% |
| 3 | Chile | Revista_Tomo_Lxviii_Lxix_N_72_73 | 1 | 308,667 | 308,667 | 100% |
| 4 | Chile | Revista_Ano_Xii_Tomo_Xliii_N_47 | 1 | 264,911 | 264,911 | 100% |
| 5 | Chile | Revista_Ano_Ii_Tomo_Iv_N_8 | 1 | 243,663 | 243,663 | 100% |
| 6 | Chile | Revista_Tomo_Li_N_55 | 1 | 242,421 | 242,421 | 100% |
| 7 | Chile | Revista_Ano_Xiii_Tomo_Xlv_N_49 | 1 | 241,962 | 241,962 | 100% |
| 8 | Chile | Revista_Ano_I_No_2_3_Y_4 | 1 | 239,419 | 239,419 | 100% |
| 9 | Chile | Revista_Tomo_Lvi_N_60 | 1 | 234,460 | 234,460 | 100% |
| 10 | Chile | Revista_Tomo_Liii_N_57 | 1 | 228,292 | 228,292 | 100% |
| 11 | Chile | Revista_Ano_Viii_Tomo_Xxviii_N_32 | 1 | 220,516 | 220,516 | 100% |
| 12 | Chile | Revista_Ano_Ii_N_5_6 | 1 | 219,415 | 219,415 | 100% |
| 13 | Chile | Revista_Ano_Xii_Tomo_Xlii_N_46 | 1 | 218,886 | 218,886 | 100% |
| 14 | Chile | Revista_Ano_Xii_Tomo_Xliv_N_48 | 1 | 218,732 | 218,732 | 100% |
| 15 | Chile | Revista_Ano_Xii_Tomo_Xli_N_45 | 1 | 216,967 | 216,967 | 100% |
| 16 | Chile | Revista_Ano_Iii_Tomo_Vii_N_12 | 1 | 216,125 | 216,125 | 100% |
| 17 | Chile | Revista_Ano_Iii_Tomo_Vii_N_11 | 1 | 215,701 | 215,701 | 100% |
| 18 | Chile | Revista_Ano_Iv_Tomo_Xii_N_16 | 1 | 214,269 | 214,269 | 100% |
| 19 | Chile | Revista_Tomo_Lxiii_N_67 | 1 | 213,146 | 213,146 | 100% |
| 20 | Chile | Revista_Ano_Iii_Tomo_Vi_N_10 | 1 | 211,965 | 211,965 | 100% |

---

## Ranking — 20 revistas com menor média de tokens

| # | País | Revista | Artigos | Média | Mediana | % > 2396 tok |
|---|---|---|---:|---:|---:|---:|
| 1 | Argentina | Geograficando | 1 | 681 | 681 | 0% |
| 2 | Brasil | eMetrópolis | 1 | 2,772 | 2,772 | 100% |
| 3 | Brasil | Revista Geografar | 367 | 3,853 | 1,440 | 47% |
| 4 | Chile | Revista Latinoamericana de Estudiantes de Geografía (RELEG) | 16 | 3,944 | 3,772 | 69% |
| 5 | Argentina | El ANUARIO DE LA DIVISIÓN GEOGRAFÍA | 25 | 4,421 | 3,749 | 64% |
| 6 | Brasil | Geonorte | 1,546 | 4,468 | 3,774 | 73% |
| 7 | Argentina | rdg | 3 | 4,859 | 4,410 | 100% |
| 8 | Brasil | História, Natureza e Espaço | 146 | 5,157 | 4,788 | 82% |
| 9 | Brasil | Revista Geoaraguaia | 285 | 5,305 | 4,878 | 92% |
| 10 | Portugal | Territorium | 194 | 5,383 | 4,757 | 66% |
| 11 | Brasil | Ensaios de Geografia | 280 | 5,581 | 5,417 | 66% |
| 12 | Brasil | Geoambiente | 288 | 5,595 | 5,218 | 98% |
| 13 | Portugal | Cadernos de Geografia | 114 | 5,825 | 5,900 | 82% |
| 14 | Brasil | Geoconexões | 193 | 5,878 | 6,152 | 92% |
| 15 | Brasil | Territorium Terram | 246 | 5,933 | 5,516 | 94% |
| 16 | Brasil | Ambiência | 689 | 5,943 | 5,777 | 92% |
| 17 | Brasil | Boletim Gaúcho de Geografia | 642 | 6,000 | 5,476 | 72% |
| 18 | Brasil | Tempo Técnica Território | 149 | 6,017 | 5,481 | 79% |
| 19 | Brasil | Espacialidades | 488 | 6,131 | 5,604 | 89% |
| 20 | Brasil | Perspectiva Geográfica | 215 | 6,175 | 6,360 | 89% |

---

*⚠️ indica revistas onde mais de 50% dos artigos excedem o limiar de contexto útil — pré-processamento recomendado.*