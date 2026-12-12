# Análisis Sectorial, Anatomía del Desempleo y Estacionalidad — Neiva 2025 (GEIH)

**Fuente:** `data/processed/geih_2025_anual.parquet` (12 meses, `FEX_C18 / 12` anual y `FEX_C18 / 3` trimestral).  
**Script reproducible:** `src/models/analyze_neiva_deep_dive.py`.

## 1. Estructura sectorial del empleo en Neiva (`RAMA2D_R4` → CIIU Rev. 4 A.C.)

| Rama económica | `n` OCI | OCI (miles) | % Empleo | Inf. DANE (%) | Inf. SS (%) | OPS (%) | Microemp. ≤10 (%) | Mediana INGLABO | Med. horas |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Comercio y vehículos | 1,730 | 28.1 | 19.38 | 49.2 | 54.6 | 1.0 | 70.1 | 1,423,500 | 48 |
| Adm. pública, educación y salud | 1,527 | 25.1 | 17.30 | 10.9 | 6.1 | 16.8 | 10.2 | 2,500,000 | 48 |
| Activ. profesionales y admin. | 1,058 | 16.9 | 11.68 | 69.2 | 64.7 | 8.7 | 80.0 | 1,300,000 | 40 |
| Construcción | 946 | 16.5 | 11.38 | 79.3 | 78.3 | 1.6 | 83.4 | 1,423,500 | 46 |
| Alojamiento y comidas | 799 | 13.0 | 8.97 | 78.5 | 83.0 | 0.3 | 85.6 | 1,200,000 | 40 |
| Artísticas y otros servicios | 696 | 11.2 | 7.75 | 69.7 | 71.8 | 2.6 | 83.9 | 1,400,000 | 40 |
| Transporte y almacenamiento | 673 | 10.8 | 7.44 | 67.9 | 65.1 | 0.9 | 73.8 | 1,400,000 | 46 |
| Industria manufacturera | 580 | 9.7 | 6.67 | 50.2 | 52.3 | 0.6 | 60.5 | 1,423,500 | 46 |
| Financiero e inmobiliario | 274 | 4.6 | 3.19 | 7.6 | 8.9 | 2.2 | 24.7 | 1,600,000 | 48 |
| Electricidad, gas y agua | 175 | 2.9 | 1.99 | 31.9 | 31.1 | 4.4 | 32.3 | 1,423,500 | 46 |
| Minas y canteras | 117 | 2.2 | 1.50 | 1.4 | 1.4 | 0.9 | 5.1 | 4,000,000 | 48 |
| Información y comunicaciones | 125 | 2.1 | 1.45 | 18.0 | 13.5 | 7.4 | 24.7 | 1,600,000 | 48 |
| Agropecuario | 116 | 1.9 | 1.31 | 52.5 | 50.3 | 1.6 | 63.9 | 1,500,000 | 48 |

### Comparativo sectorial: Neiva vs. Armenia, Villavicencio e Ibagué (Top 8 ramas de Neiva)

| Rama económica | Neiva % (Inf%) | Armenia % (Inf%) | Villavicencio % (Inf%) | Ibagué % (Inf%) |
| :--- | :---: | :---: | :---: | :---: |
| Comercio y vehículos | 19.4% (49.2%) | 22.0% (44.4%) | 25.2% (51.0%) | 21.9% (48.9%) |
| Adm. pública, educación y salud | 17.3% (10.9%) | 14.6% (8.4%) | 14.1% (11.4%) | 17.9% (11.0%) |
| Activ. profesionales y admin. | 11.7% (69.2%) | 9.1% (57.6%) | 7.7% (64.8%) | 8.3% (57.2%) |
| Construcción | 11.4% (79.3%) | 7.7% (68.5%) | 9.1% (74.1%) | 7.7% (63.7%) |
| Alojamiento y comidas | 9.0% (78.5%) | 9.6% (56.8%) | 10.7% (79.0%) | 8.6% (73.8%) |
| Artísticas y otros servicios | 7.7% (69.7%) | 9.4% (62.6%) | 9.1% (70.3%) | 8.5% (70.8%) |
| Transporte y almacenamiento | 7.4% (67.9%) | 6.4% (61.2%) | 7.9% (68.2%) | 8.1% (66.9%) |
| Industria manufacturera | 6.7% (50.2%) | 10.0% (36.1%) | 7.5% (50.4%) | 10.4% (54.7%) |

### Lupa sobre el desajuste estructural `Mujer × Técnica/Tecnológica` en Neiva

En las mujeres técnicas/tecnólogas desocupadas (`n = 111`), el **87.1%** son cesantes con experiencia previa. Principales ramas donde trabajan las ocupadas (`n = 493`) vs. hombres técnicos/tecnólogos (`n = 385`):

**Mujeres Técnica/Tecnológica (Top 6 ramas):** Adm. pública, educación y salud (42.0%, Inf 10%) · Comercio y vehículos (18.1%, Inf 26%) · Artísticas y otros servicios (10.1%, Inf 65%) · Industria manufacturera (7.1%, Inf 41%) · Alojamiento y comidas (6.5%, Inf 67%) · Activ. profesionales y admin. (5.7%, Inf 53%)

**Hombres Técnica/Tecnológica (Top 6 ramas):** Adm. pública, educación y salud (23.6%, Inf 9%) · Comercio y vehículos (17.9%, Inf 22%) · Industria manufacturera (8.9%, Inf 32%) · Construcción (8.8%, Inf 49%) · Activ. profesionales y admin. (6.9%, Inf 31%) · Transporte y almacenamiento (6.2%, Inf 41%)

**Motivos de salida (`P7450`) de mujeres técnicas/tecnólogas cesantes:** 8. Trabajo temporal terminado (75.5%, n=72) · 3. Responsabilidades familiares (14.4%, n=12) · 4. Enfermedad o accidente (3.1%, n=3) · 9. Otra razón (2.4%, n=2) · 7. Cierre o dificultades empresa (2.1%, n=3)

## 2. Anatomía del desempleo y duración de búsqueda (`P7250`, `P7430`) en Neiva

| Dimensión | Categoría | `n` DSI | % Cesantes | % Aspirantes | Mediana sem. | p75 sem. | Media sem. | ≥26 sem. (%) | ≥52 sem. (%) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Total | Neiva (41) | 886 | 82.1 | 17.9 | 12.0 | 32.0 | 26.0 | 26.8 | 12.2 |
| Sexo | 1. Hombre | 422 | 80.7 | 19.3 | 12.0 | 24.0 | 22.7 | 23.4 | 9.3 |
| Sexo | 2. Mujer | 464 | 83.4 | 16.6 | 16.0 | 36.0 | 29.1 | 30.0 | 14.9 |
| Edad | 1. 15-24 | 206 | 52.6 | 47.4 | 12.0 | 24.0 | 19.7 | 21.3 | 9.1 |
| Edad | 2. 25-34 | 280 | 86.4 | 13.6 | 12.0 | 25.0 | 24.2 | 24.4 | 10.1 |
| Edad | 3. 35-54 | 308 | 94.1 | 5.9 | 16.0 | 40.0 | 31.2 | 33.3 | 15.9 |
| Edad | 4. 55+ | 92 | 96.8 | 3.2 | 12.0 | 24.0 | 28.7 | 24.5 | 13.7 |
| Educación | 1. Básica o menos | 158 | 87.4 | 12.6 | 12.0 | 24.0 | 22.1 | 20.1 | 6.2 |
| Educación | 2. Media | 340 | 79.1 | 20.9 | 12.0 | 25.0 | 22.9 | 24.9 | 8.8 |
| Educación | 3. Técnica/Tecnológica | 152 | 85.6 | 14.4 | 12.0 | 40.0 | 31.3 | 28.4 | 19.7 |
| Educación | 4. Universitaria/Posgrado | 236 | 80.8 | 19.2 | 16.0 | 40.0 | 29.8 | 33.2 | 16.6 |

- **Cesantes (`n = 717`):** mediana `12.0` sem., p75 `25.0` sem., media `24.9` sem., ≥26 sem. `24.7%`, ≥52 sem. `11.2%`.
- **Aspirantes / primer empleo (`n = 159`):** mediana `16.0` sem., p75 `48.0` sem., media `30.9` sem., ≥26 sem. `36.9%`, ≥52 sem. `17.3%`.

### Duración de búsqueda comparada: Neiva vs. 5 ciudades pares (2025)

| Ciudad | `n` DSI válido | % Cesantes | Mediana (sem.) | p75 (sem.) | Media (sem.) | ≥26 sem. (%) | ≥52 sem. (%) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Neiva (41) | 876 | 82.1 | 12.0 | 32.0 | 26.0 | 26.8 | 12.2 |
| Ibagué (73) | 1,128 | 85.8 | 12.0 | 30.0 | 26.2 | 29.1 | 14.2 |
| Armenia (63) | 1,150 | 94.2 | 8.0 | 16.0 | 14.7 | 12.8 | 5.6 |
| Popayán (19) | 1,045 | 86.3 | 12.0 | 24.0 | 20.8 | 22.1 | 7.6 |
| Villavicencio (50) | 895 | 91.9 | 8.0 | 20.0 | 17.7 | 19.4 | 9.8 |
| Valledupar (20) | 897 | 84.8 | 8.0 | 18.0 | 15.1 | 14.7 | 5.4 |

### Motivo de salida (`P7450`) y tamaño de última empresa (`P7360`) en cesantes de Neiva (`n = 722`)

| Motivo de salida (`P7450`) | `n` | % Ponderado |
| :--- | ---: | ---: |
| 8. Trabajo temporal terminado | 516 | 71.2% |
| 1. Despido | 61 | 8.6% |
| 3. Responsabilidades familiares | 56 | 8.4% |
| 6. Condiciones insatisfactorias | 34 | 4.7% |
| 4. Enfermedad o accidente | 18 | 2.4% |
| 7. Cierre o dificultades empresa | 16 | 2.2% |
| 9. Otra razón | 11 | 1.5% |
| 2. Dedicarse a estudiar | 9 | 1.1% |
| 5. Jubilación o retiro | 1 | 0.1% |

| Tamaño última empresa (`P7360`) | `n` | % Ponderado |
| :--- | ---: | ---: |
| 1. Solo / micro (1-5) | 278 | 38.2% |
| 2. Pequeña (6-10) | 71 | 10.6% |
| 3. Pequeña-mediana (11-50) | 177 | 23.7% |
| 4. Grande (51+) | 196 | 27.6% |

## 3. Estacionalidad trimestral 2025 en Neiva (`FEX_C18 / 3`)

| Trimestre 2025 | TGP (%) | TO (%) | TD (%) | Inf. DANE (%) | OPS (%) | Mediana INGLABO | `n` DSI | `n_eff` DSI |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Q1 (Ene–Mar) | 58.86 | 53.28 | 9.48 | 52.03 | 3.96 | 1,423,500 | 245 | 211.6 |
| Q2 (Abr–Jun) | 57.87 | 52.39 | 9.47 | 49.26 | 5.92 | 1,500,000 | 206 | 169.8 |
| Q3 (Jul–Sep) | 58.58 | 53.06 | 9.42 | 52.25 | 5.54 | 1,424,500 | 229 | 203.5 |
| Q4 (Oct–Dic) | 60.43 | 55.41 | 8.30 | 51.32 | 4.39 | 1,423,500 | 206 | 177.3 |
