# Modelos Econométricos del Módulo 1 — Oráculo Laboral (GEIH 2025 Anual)

**Base:** `data/processed/geih_2025_anual.parquet` (12 meses de 2025, `FEX_C18 / 12`).  
**Scripts:** `src/models/survey_econometrics.py` y `src/models/train_labor_models.py`.  
**Artefacto estático MVP:** `data/processed/oraculo_laboral_neiva_2025.json` (64 perfiles precalculados).

> **Reglas de rigor (`docs/SCOPE.md`):** Todas las estimaciones son asociaciones condicionales sobre cortes transversales repetidos (**cero afirmaciones causales**). Los errores estándar conglomerados por vivienda `(MES, DIRECTORIO)` (sándwich exacto de Binder para Logit y bootstrap conglomerado `B = 200` para QuantReg) constituyen una **cota inferior de la varianza (estimación ligeramente optimista frente al diseño multietápico completo)** al no disponer de `SEGMENTO` (USM) ni estrato de diseño en los microdatos públicos.

## 1. Modelo 1 — Probabilidad de Desempleo en Neiva (`DSI == 1` sobre `FT == 1`)

- **Muestra:** `n = 9,702` personas en FT, `C = 6,325` viviendas únicas. **Categoría base:** Hombre, 35–54 años, Media, No jefe de hogar, Q4.
- **Test Wald interacción `Mujer × Técnica/Tecnológica`:** $\hat{\beta} = +0.5679$, EE = `0.2281`, $z = +2.49$, $p = 0.0128$ (seleccionada en el simulador: **Sí**).
- **Bondad de ajuste ponderada:** Pseudo-$R^2$ McFadden = `0.0577`, AUC = `0.6829`, Brier = `0.08000`.

| Variable | $\hat{\beta}$ | EE (vivienda) | $z$ | $p$-valor | Odds Ratio | IC 95% OR | AME (pp) |
| :--- | ---: | ---: | ---: | ---: | ---: | :---: | ---: |
| `const` | -2.4512 | 0.1193 | -20.54 | 0.0000 | 0.086 | [0.068, 0.109] | — |
| `mujer` | +0.1460 | 0.0869 | +1.68 | 0.0927 | 1.157 | [0.976, 1.372] | +1.17 |
| `edad_15_24` | +0.9207 | 0.1081 | +8.52 | 0.0000 | 2.511 | [2.032, 3.104] | +9.48 |
| `edad_25_34` | +0.3889 | 0.0949 | +4.10 | 0.0000 | 1.475 | [1.225, 1.777] | +3.30 |
| `edad_55_mas` | -0.1780 | 0.1391 | -1.28 | 0.2006 | 0.837 | [0.637, 1.099] | -1.35 |
| `edu_basica` | -0.1801 | 0.1193 | -1.51 | 0.1311 | 0.835 | [0.661, 1.055] | -1.38 |
| `edu_tecnica` | +0.1547 | 0.1873 | +0.83 | 0.4090 | 1.167 | [0.809, 1.685] | +1.29 |
| `edu_univ` | +0.0551 | 0.0981 | +0.56 | 0.5742 | 1.057 | [0.872, 1.281] | +0.44 |
| `es_jefe_hogar` | -0.7564 | 0.0839 | -9.02 | 0.0000 | 0.469 | [0.398, 0.553] | -5.91 |
| `q1` | +0.1632 | 0.1076 | +1.52 | 0.1293 | 1.177 | [0.953, 1.454] | +1.35 |
| `q2` | +0.1710 | 0.1132 | +1.51 | 0.1309 | 1.187 | [0.950, 1.481] | +1.41 |
| `q3` | +0.1843 | 0.1125 | +1.64 | 0.1014 | 1.202 | [0.964, 1.499] | +1.53 |
| `mujer_x_edu_tecnica` | +0.5679 | 0.2281 | +2.49 | 0.0128 | 1.765 | [1.128, 2.759] | +5.44 |

### Calibración Modelo 1 (TD predicha ponderada vs. TD observada en Neiva)

| Dimensión | Categoría | TD Observada (%) | TD Predicha (%) | Diferencia (pp) |
| :--- | :--- | ---: | ---: | ---: |
| Total | Neiva (41) | 9.16 | 9.16 | -0.00 |
| Sexo | Hombre | 7.98 | 7.98 | -0.00 |
| Sexo | Mujer | 10.62 | 10.62 | -0.00 |
| Edad | 15-24 | 19.41 | 19.41 | -0.00 |
| Edad | 25-34 | 11.28 | 11.28 | -0.00 |
| Edad | 35-54 | 7.01 | 7.01 | -0.00 |
| Edad | 55+ | 4.93 | 4.93 | -0.00 |
| Educación | Básica o menos | 6.42 | 6.42 | -0.00 |
| Educación | Media | 9.29 | 9.29 | -0.00 |
| Educación | Técnica/Tecnológica | 14.71 | 14.71 | -0.00 |
| Educación | Universitaria/Posgrado | 9.35 | 9.35 | -0.00 |

## 2. Modelo 2 — Probabilidad de Informalidad en Neiva (`OCI == 1`)

- **2A Principal (`informal_dane_proxy`):** `n = 8,816`, `C = 6,108`, Pseudo-$R^2$ = `0.2129`, AUC = `0.7924`.

| Variable | $\hat{\beta}$ | EE (vivienda) | $z$ | $p$-valor | Odds Ratio | IC 95% OR | AME (pp) |
| :--- | ---: | ---: | ---: | ---: | ---: | :---: | ---: |
| `const` | +0.0064 | 0.0810 | +0.08 | 0.9373 | 1.006 | [0.859, 1.180] | — |
| `mujer` | +0.0918 | 0.0528 | +1.74 | 0.0823 | 1.096 | [0.988, 1.216] | +1.67 |
| `edad_15_24` | +0.4555 | 0.0967 | +4.71 | 0.0000 | 1.577 | [1.305, 1.906] | +8.33 |
| `edad_25_34` | +0.1001 | 0.0666 | +1.50 | 0.1328 | 1.105 | [0.970, 1.259] | +1.83 |
| `edad_55_mas` | -0.0272 | 0.0761 | -0.36 | 0.7210 | 0.973 | [0.838, 1.130] | -0.50 |
| `edu_basica` | +1.8196 | 0.0780 | +23.33 | 0.0000 | 6.169 | [5.295, 7.189] | +36.27 |
| `edu_tecnica` | -1.1996 | 0.0928 | -12.93 | 0.0000 | 0.301 | [0.251, 0.361] | -21.84 |
| `edu_univ` | -1.6217 | 0.0720 | -22.52 | 0.0000 | 0.198 | [0.172, 0.228] | -32.15 |
| `es_jefe_hogar` | -0.0736 | 0.0542 | -1.36 | 0.1744 | 0.929 | [0.835, 1.033] | -1.35 |
| `q1` | +0.1664 | 0.0787 | +2.11 | 0.0346 | 1.181 | [1.012, 1.378] | +3.04 |
| `q2` | +0.0724 | 0.0808 | +0.90 | 0.3701 | 1.075 | [0.918, 1.260] | +1.32 |
| `q3` | +0.1145 | 0.0814 | +1.41 | 0.1592 | 1.121 | [0.956, 1.315] | +2.09 |

- **2B Sensibilidad (`informal_ss`):** Pseudo-$R^2$ = `0.2592`, AUC = `0.8230`. AME de `edu_univ`: `-38.92 pp` (vs. `-32.15 pp` en `informal_dane_proxy`), confirmando consistencia estructural con un leve matiz por contratistas OPS sin registro mercantil.

## 3. Modelo 3 — Regresión Cuantílica Ponderada de Ingresos (`ln(INGLABO)`, Neiva)

Muestra: `n = 8,737` ocupados remunerados con `INGLABO > 0` (`P6430 != 6`), `C = 6,102` viviendas, bootstrap conglomerado `B = 200`.

### 3A. Especificación Demográfica (Oráculo Laboral)
Pseudo-$R_1$ (Koenker-Machado): `p25 = 0.1816`, `p50 = 0.1464`, `p75 = 0.2944`.

| Variable | p25 $\hat{\beta}$ (% ef.) | p25 $p$ | p50 $\hat{\beta}$ (% ef.) | p50 $p$ | p75 $\hat{\beta}$ (% ef.) | p75 $p$ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `const` | +14.1112 | 0.0000 | +14.2553 | 0.0000 | +14.4033 | 0.0000 |
| `mujer` | -0.3252 (-27.8%) | 0.0000 | -0.1481 (-13.8%) | 0.0000 | -0.1252 (-11.8%) | 0.0000 |
| `edad_15_24` | -0.2344 (-20.9%) | 0.0000 | -0.2136 (-19.2%) | 0.0000 | -0.2086 (-18.8%) | 0.0000 |
| `edad_25_34` | -0.0925 (-8.8%) | 0.0000 | -0.0867 (-8.3%) | 0.0000 | -0.1178 (-11.1%) | 0.0000 |
| `edad_55_mas` | -0.1178 (-11.1%) | 0.0000 | -0.0010 (-0.1%) | 0.9440 | +0.0074 (+0.7%) | 0.4617 |
| `edu_basica` | -0.4418 (-35.7%) | 0.0000 | -0.2720 (-23.8%) | 0.0000 | -0.1398 (-13.0%) | 0.0000 |
| `edu_tecnica` | +0.1952 (+21.6%) | 0.0000 | +0.1471 (+15.8%) | 0.0000 | +0.2086 (+23.2%) | 0.0000 |
| `edu_univ` | +0.4567 (+57.9%) | 0.0000 | +0.6246 (+86.8%) | 0.0000 | +0.9091 (+148.2%) | 0.0000 |
| `es_jefe_hogar` | +0.0408 (+4.2%) | 0.0484 | +0.0156 (+1.6%) | 0.1389 | +0.0146 (+1.5%) | 0.1998 |
| `q1` | -0.0741 (-7.1%) | 0.0036 | -0.0156 (-1.5%) | 0.3268 | +0.0000 (+0.0%) | 1.0000 |
| `q2` | +0.0166 (+1.7%) | 0.3573 | +0.0302 (+3.1%) | 0.0748 | +0.0146 (+1.5%) | 0.2414 |
| `q3` | -0.0000 (-0.0%) | 1.0000 | +0.0146 (+1.5%) | 0.3149 | +0.0074 (+0.7%) | 0.4744 |

### 3B. Especificación Estructural (Penalidad de Informalidad, OPS y Horas)
Pseudo-$R_1$: `p25 = 0.3660`, `p50 = 0.2872`, `p75 = 0.3660`. Controla adicionalmente por `informal_dane_proxy`, `es_ops_independiente` y `ln(P6800)` (horas normales semanales).

| Variable | p25 $\hat{\beta}$ (% ef.) | p25 $p$ | p50 $\hat{\beta}$ (% ef.) | p50 $p$ | p75 $\hat{\beta}$ (% ef.) | p75 $p$ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `const` | +10.5730 | 0.0000 | +10.8919 | 0.0000 | +11.5502 | 0.0000 |
| `mujer` | -0.0861 (-8.2%) | 0.0000 | -0.1168 (-11.0%) | 0.0000 | -0.1326 (-12.4%) | 0.0000 |
| `edad_15_24` | -0.1357 (-12.7%) | 0.0000 | -0.1626 (-15.0%) | 0.0000 | -0.1716 (-15.8%) | 0.0000 |
| `edad_25_34` | -0.0400 (-3.9%) | 0.0031 | -0.0787 (-7.6%) | 0.0000 | -0.1146 (-10.8%) | 0.0000 |
| `edad_55_mas` | -0.0400 (-3.9%) | 0.0307 | -0.0000 (-0.0%) | 1.0000 | +0.0256 (+2.6%) | 0.0444 |
| `edu_basica` | -0.1376 (-12.9%) | 0.0000 | -0.1103 (-10.4%) | 0.0000 | -0.0970 (-9.2%) | 0.0000 |
| `edu_tecnica` | +0.0703 (+7.3%) | 0.0000 | +0.0864 (+9.0%) | 0.0000 | +0.1216 (+12.9%) | 0.0000 |
| `edu_univ` | +0.2429 (+27.5%) | 0.0000 | +0.5514 (+73.6%) | 0.0000 | +0.8446 (+132.7%) | 0.0000 |
| `es_jefe_hogar` | +0.0206 (+2.1%) | 0.0476 | +0.0315 (+3.2%) | 0.0002 | +0.0434 (+4.4%) | 0.0000 |
| `q1` | -0.0000 (-0.0%) | 0.9999 | +0.0067 (+0.7%) | 0.5932 | +0.0214 (+2.2%) | 0.1168 |
| `q2` | +0.0255 (+2.6%) | 0.0716 | +0.0329 (+3.3%) | 0.0092 | +0.0224 (+2.3%) | 0.1323 |
| `q3` | +0.0255 (+2.6%) | 0.0691 | +0.0329 (+3.3%) | 0.0061 | +0.0223 (+2.3%) | 0.1004 |
| `inf_dane_num` | -0.2636 (-23.2%) | 0.0000 | -0.1431 (-13.3%) | 0.0000 | -0.1161 (-11.0%) | 0.0000 |
| `ops_num` | +0.3625 (+43.7%) | 0.0000 | +0.2786 (+32.1%) | 0.0000 | +0.1979 (+21.9%) | 0.0000 |
| `ln_horas` | +0.9391 (+155.8%) | 0.0000 | +0.8885 (+143.1%) | 0.0000 | +0.7572 (+113.2%) | 0.0000 |

## 4. Modelo 4 — Comparativo Condicional: Neiva vs. 5 Ciudades Pares (Ref: Neiva)

Diferencia condicional de cada ciudad par frente a **Neiva (`AREA == '41'`)** controlando por sexo, edad, educación, jefatura de hogar y estacionalidad trimestral:

| Ciudad par (vs. Neiva) | Brecha TD AME (pp) | $p$ TD | Brecha Inf. DANE AME (pp) | $p$ Inf. | Brecha Salario Mediano p50 (%) | $p$ p50 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ibagué (73) | +3.23 | 0.0000 | -1.01 | 0.2045 | -1.50% | 0.1908 |
| Armenia (63) | +0.60 | 0.1942 | -7.69 | 0.0000 | -2.99% | 0.0026 |
| Popayán (19) | +1.12 | 0.0174 | +9.38 | 0.0000 | -16.65% | 0.0000 |
| Villavicencio (50) | -1.94 | 0.0000 | -0.15 | 0.8378 | +2.21% | 0.0527 |
| Valledupar (20) | +0.43 | 0.3622 | +14.10 | 0.0000 | -17.09% | 0.0000 |

## 5. Perfiles ilustrativos del Oráculo Laboral de Neiva (64 perfiles en JSON)

| Perfil (Sexo / Edad / Educación / Jefatura) | TD (%) [IC 95%] | Inf. DANE (%) | Salario p25–p50–p75 (COP) | Soporte |
| :--- | :---: | ---: | :---: | :--- |
| Hombre / 15-24 / Media / No jefe | 19.8% [16.6–23.3%] | 63.4% | 1,047,998 / **1,263,027** / 1,469,188 | `directo` |
| Mujer / 15-24 / Media / No jefe | 22.2% [18.7–26.2%] | 65.5% | 757,067 / **1,089,152** / 1,296,322 | `directo` |
| Mujer / 25-34 / Técnica/Tecnológica / No jefe | 25.7% [20.9–31.0%] | 28.6% | 1,060,574 / **1,432,458** / 1,748,722 | `modelo_parametrico` |
| Hombre / 25-34 / Técnica/Tecnológica / No jefe | 14.5% [10.6–19.5%] | 26.8% | 1,468,138 / **1,661,138** / 1,981,917 | `modelo_parametrico` |
| Mujer / 25-34 / Universitaria/Posgrado / No jefe | 15.0% [12.6–17.8%] | 20.8% | 1,377,625 / **2,309,280** / 3,523,384 | `directo` |
| Hombre / 35-54 / Básica o menos / Jefe | 3.7% [2.9–4.7%] | 86.3% | 887,163 / **1,210,050** / 1,596,968 | `modelo_parametrico` |
| Hombre / 35-54 / Universitaria/Posgrado / Jefe | 4.6% [3.7–5.8%] | 16.8% | 2,178,946 / **2,966,319** / 4,558,381 | `modelo_parametrico` |
| Mujer / 55+ / Básica o menos / Jefe | 3.6% [2.7–4.8%] | 87.0% | 569,674 / **1,042,390** / 1,419,515 | `modelo_parametrico` |

## 6. Limitaciones metodológicas explícitas

1. **Asociación condicional, no causalidad:** la GEIH es una encuesta transversal repetida; los efectos estimados describen diferencias esperadas condicionales en el mercado laboral de Neiva en 2025, no efectos causales.
2. **Varianza muestral:** la conglomeración por `(MES, DIRECTORIO)` es una cota inferior de la varianza al carecer de `SEGMENTO` (USM) y estrato de diseño.
3. **Proxy de informalidad:** `informal_dane_proxy` omite RUT y Personería Jurídica para independientes (preguntas 46B y 47E no publicadas en microdatos 2025).
4. **Perfiles con soporte paramétrico:** los perfiles marcados como `modelo_parametrico` tienen `n_eff_DSI < 30` en la celda exacta de 4 dimensiones y se estiman mediante la estructura paramétrica suavizada del modelo.
