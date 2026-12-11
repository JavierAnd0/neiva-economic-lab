# Auditoría Anual 2025 (12 meses) — GEIH DANE y Potencia Muestral (Hito 4)

**Fuente:** `data/processed/geih_2025_anual.parquet` (`2025_01` a `2025_12`, `817,550` registros, ponderador anual `FEX_C18 / 12`).  
**Script reproducible:** `src/models/audit_annual_sample.py`.

## 1. Tasas anuales 2025 — Total Nacional, Neiva y 5 ciudades pares

| Dominio | PT (miles) | PET (miles) | FT (miles) | OCI (miles) | DSI (miles) | TGP (%) | TO (%) | TD (%) | Inf. SS (%) | Inf. DANE Proxy (%) | OPS indep. (%) | Mediana INGLABO (COP) | Media INGLABO (COP) | `n` DSI | `n_eff` DSI |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Total Nacional | 52,063.9 | 40,674.2 | 26,153.4 | 23,827.4 | 2,325.9 | 64.30 | 58.58 | 8.89 | 55.37 | 55.07 | 4.75 | 1,423,500 | 1,888,545 | 41,287 | 12630.1 |
| Neiva (41) | 351.9 | 270.6 | 159.5 | 144.9 | 14.6 | 58.94 | 53.54 | 9.16 | 51.21 | 51.22 | 4.94 | 1,423,500 | 1,875,422 | 886 | 757.6 |
| Ibagué (73) | 510.9 | 421.9 | 252.0 | 220.3 | 31.7 | 59.72 | 52.22 | 12.56 | 47.50 | 47.70 | 4.54 | 1,423,500 | 1,994,059 | 1,130 | 996.3 |
| Armenia (63) | 316.8 | 263.6 | 158.8 | 143.0 | 15.8 | 60.24 | 54.24 | 9.96 | 47.59 | 43.18 | 6.04 | 1,423,500 | 1,840,131 | 1,153 | 1019.9 |
| Popayán (19) | 274.3 | 225.2 | 136.8 | 123.1 | 13.7 | 60.76 | 54.67 | 10.01 | 57.85 | 56.73 | 8.84 | 1,400,000 | 1,731,749 | 1,046 | 920.4 |
| Villavicencio (50) | 520.2 | 412.1 | 274.3 | 253.3 | 21.0 | 66.56 | 61.47 | 7.66 | 55.39 | 52.72 | 5.79 | 1,423,500 | 1,964,697 | 895 | 798.0 |
| Valledupar (20) | 502.1 | 376.8 | 220.5 | 199.2 | 21.4 | 58.54 | 52.87 | 9.68 | 65.16 | 64.16 | 5.13 | 1,300,000 | 1,586,742 | 907 | 795.6 |

## 2. Errores estándar conglomerados por vivienda en Neiva (Anual 2025)

Conglomerado: `(MES, DIRECTORIO)` (viviendas repetidas entre meses: `0`). Linealización de Taylor y verificación cruzada por bootstrap conglomerado (`B = 1,000`, `seed = 42`).

| Indicador (Neiva Anual 2025) | Estimación (%) | EE Taylor (pp) | EE Bootstrap (pp) | IC 95% (Taylor) | CVE (%) | Viviendas (`C`) |
| :--- | ---: | ---: | ---: | :---: | ---: | ---: |
| Tasa de Desempleo (TD) | 9.16% | 0.32 | 0.31 | [8.54%, 9.79%] | 3.48% | 7,772 |
| Informalidad DANE Proxy | 51.22% | 0.65 | 0.67 | [49.95%, 52.49%] | 1.27% | 7,772 |

> **Nota metodológica:** Los EE conglomerados por `DIRECTORIO` constituyen una **cota inferior de la varianza (estimación ligeramente optimista frente al diseño multietápico completo)** del DANE al no disponer de `SEGMENTO` (USM) ni estrato de diseño.

## 3. Brechas 1D en Neiva (Anual 2025)

### 3A. Por Sexo (P3271)

| Categoría | `n_FT` | `n_OCI` | `n_DSI` | TD (%) | Inf. SS (%) | Mediana INGLABO | Mediana P7250 (sem.) | `n_eff` OCI | `n_eff` DSI | Estado |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| 1. Hombre | 5,186 | 4,764 | 422 | 7.98 | 51.22 | 1,500,000 | 12.0 | 4159.2 | 365.6 | OK |
| 2. Mujer | 4,516 | 4,052 | 464 | 10.62 | 51.21 | 1,423,500 | 16.0 | 3499.6 | 392.0 | OK |

### 3B. Por Grupos de Edad (P6040)

| Categoría | `n_FT` | `n_OCI` | `n_DSI` | TD (%) | Inf. SS (%) | Mediana INGLABO | Mediana P7250 (sem.) | `n_eff` OCI | `n_eff` DSI | Estado |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| 1. 15-24 | 1,073 | 867 | 206 | 19.41 | 59.88 | 1,400,000 | 12.0 | 757.9 | 176.6 | OK |
| 2. 25-34 | 2,404 | 2,124 | 280 | 11.28 | 44.84 | 1,423,500 | 12.0 | 1856.7 | 240.1 | OK |
| 3. 35-54 | 4,302 | 3,994 | 308 | 7.01 | 48.12 | 1,500,000 | 16.0 | 3482.9 | 264.7 | OK |
| 4. 55+ | 1,923 | 1,831 | 92 | 4.93 | 64.20 | 1,423,500 | 12.0 | 1616.0 | 77.6 | OK |

### 3C. Por Nivel Educativo Agrupado (P3042)

| Categoría | `n_FT` | `n_OCI` | `n_DSI` | TD (%) | Inf. SS (%) | Mediana INGLABO | Mediana P7250 (sem.) | `n_eff` OCI | `n_eff` DSI | Estado |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| 1. Básica o menos | 2,530 | 2,372 | 158 | 6.42 | 88.91 | 1,200,000 | 12.0 | 2051.7 | 135.7 | OK |
| 2. Media | 3,745 | 3,405 | 340 | 9.29 | 56.11 | 1,423,500 | 12.0 | 2970.0 | 290.9 | OK |
| 3. Técnica/Tecnológica | 1,030 | 878 | 152 | 14.71 | 27.10 | 1,600,000 | 12.0 | 770.0 | 130.3 | OK |
| 4. Universitaria/Posgrado | 2,397 | 2,161 | 236 | 9.35 | 14.44 | 2,600,000 | 16.0 | 1863.1 | 201.2 | OK |

## 4. Matrices 2D de `n_eff_DSI` en Neiva (Anual 2025 vs. Q4 2025)

| Cruce 2D | Celdas `< 30` en Q4 2025 | Celdas `< 30` en Anual 2025 | `n_eff_DSI` mín. | `n_eff_DSI` med. | `n_eff_DSI` máx. |
| :--- | :---: | :---: | ---: | ---: | ---: |
| Sexo x Edad | 6/8 | **1/8** | 29.0 | 98.3 | 142.4 |
| Sexo x Educación | 7/8 | **0/8** | 37.2 | 91.3 | 160.0 |
| Edad x Educación | 16/16 | **6/16** | 10.7 | 40.4 | 102.5 |

### Detalle Sexo x Edad

| Dimensión A | Dimensión B | `n_FT` | `n_DSI` | TD (%) | `n_eff` OCI | `n_eff` DSI | Estado |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| 1. Hombre | 1. 15-24 | 582 | 110 | 18.62 | 414.1 | 96.1 | OK |
| 1. Hombre | 2. 25-34 | 1,238 | 116 | 9.17 | 992.0 | 100.5 | OK |
| 1. Hombre | 3. 35-54 | 2,222 | 140 | 6.01 | 1843.5 | 122.4 | OK |
| 1. Hombre | 4. 55+ | 1,144 | 56 | 4.87 | 959.4 | 49.3 | OK |
| 2. Mujer | 1. 15-24 | 491 | 96 | 20.35 | 343.8 | 80.9 | OK |
| 2. Mujer | 2. 25-34 | 1,166 | 164 | 13.69 | 866.1 | 139.9 | OK |
| 2. Mujer | 3. 35-54 | 2,080 | 168 | 8.23 | 1652.2 | 142.4 | OK |
| 2. Mujer | 4. 55+ | 779 | 36 | 5.01 | 656.6 | 29.0 | ALERTA <30 |

### Detalle Sexo x Educación

| Dimensión A | Dimensión B | `n_FT` | `n_DSI` | TD (%) | `n_eff` OCI | `n_eff` DSI | Estado |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| 1. Hombre | 1. Básica o menos | 1,527 | 92 | 5.67 | 1239.3 | 79.6 | OK |
| 1. Hombre | 2. Media | 2,086 | 185 | 8.88 | 1676.4 | 160.0 | OK |
| 1. Hombre | 3. Técnica/Tecnológica | 426 | 41 | 9.63 | 339.8 | 37.2 | OK |
| 1. Hombre | 4. Universitaria/Posgrado | 1,147 | 104 | 8.61 | 907.0 | 89.6 | OK |
| 2. Mujer | 1. Básica o menos | 1,003 | 66 | 7.65 | 816.1 | 56.9 | OK |
| 2. Mujer | 2. Media | 1,659 | 155 | 9.83 | 1295.5 | 130.9 | OK |
| 2. Mujer | 3. Técnica/Tecnológica | 604 | 111 | 18.59 | 431.3 | 93.1 | OK |
| 2. Mujer | 4. Universitaria/Posgrado | 1,250 | 132 | 10.10 | 959.8 | 112.0 | OK |

### Detalle Edad x Educación

| Dimensión A | Dimensión B | `n_FT` | `n_DSI` | TD (%) | `n_eff` OCI | `n_eff` DSI | Estado |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| 1. 15-24 | 1. Básica o menos | 183 | 41 | 21.13 | 122.1 | 34.9 | OK |
| 1. 15-24 | 2. Media | 533 | 120 | 22.87 | 360.6 | 102.5 | OK |
| 1. 15-24 | 3. Técnica/Tecnológica | 139 | 26 | 19.67 | 100.7 | 23.5 | ALERTA <30 |
| 1. 15-24 | 4. Universitaria/Posgrado | 218 | 19 | 9.04 | 176.4 | 15.8 | ALERTA <30 |
| 2. 25-34 | 1. Básica o menos | 300 | 22 | 6.61 | 243.2 | 18.5 | ALERTA <30 |
| 2. 25-34 | 2. Media | 999 | 92 | 9.68 | 798.5 | 82.4 | OK |
| 2. 25-34 | 3. Técnica/Tecnológica | 329 | 59 | 17.87 | 237.9 | 49.0 | OK |
| 2. 25-34 | 4. Universitaria/Posgrado | 776 | 107 | 12.76 | 580.4 | 91.4 | OK |
| 3. 35-54 | 1. Básica o menos | 1,060 | 55 | 5.35 | 880.4 | 48.5 | OK |
| 3. 35-54 | 2. Media | 1,679 | 101 | 5.99 | 1383.5 | 86.1 | OK |
| 3. 35-54 | 3. Técnica/Tecnológica | 477 | 54 | 10.79 | 372.3 | 45.9 | OK |
| 3. 35-54 | 4. Universitaria/Posgrado | 1,086 | 98 | 8.42 | 851.4 | 84.2 | OK |
| 4. 55+ | 1. Básica o menos | 987 | 40 | 4.26 | 837.7 | 34.5 | OK |
| 4. 55+ | 2. Media | 534 | 27 | 4.98 | 446.8 | 20.7 | ALERTA <30 |
| 4. 55+ | 3. Técnica/Tecnológica | 85 | 13 | 17.22 | 60.5 | 12.1 | ALERTA <30 |
| 4. 55+ | 4. Universitaria/Posgrado | 317 | 12 | 3.52 | 271.2 | 10.7 | ALERTA <30 |

## 5. Veredicto Go / No-Go para Hito 4 (Modelado Econométrico)

- **GO confirmado para Hito 4:** con los 12 meses de 2025, Neiva alcanza `n_eff_DSI` > 30 en el 100% de los cortes 1D (sexo, edad y educación), reduce el CVE de la TD anual a ~3.5% y multiplica por ~4× el tamaño efectivo en los cruces 2D.
- **Gestión de celdas extremas en `Edad × Educación`:** las pocas esquinas demográficamente escasas (p. ej. jóvenes `15-24` con título universitario/posgrado o adultos `55+` con técnica/tecnológica/universitaria desocupados) se modelarán mediante regresión logística y regresión cuantílica con efectos principales (y solo interacciones respaldadas por soporte muestral), evitando estimadores no paramétricos por celda pura en esquinas con `n_eff_DSI < 30`.
