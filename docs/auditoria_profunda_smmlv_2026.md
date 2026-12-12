# Auditoría Econométrica Profunda: Choque del SMMLV 2026 (+23%) en Neiva y 5 Ciudades Pares

> **Alcance y rigor metodológico:** Auditoría sobre la ventana exacta de **9 meses consecutivos (`Ene–Sep`)** de 2025 vs. 2026 (`w_9m = FEX_C18 / 9.0`, tras incorporar `Abril 2026.zip` en `geih_2026_9m.parquet`). Todos los errores estándar están conglomerados por vivienda `(MES, DIRECTORIO)` dentro de cada año y por `(ANIO, MES, DIRECTORIO)` en los modelos cuantílicos agrupados; constituyen una **cota inferior de la varianza** (estimación ligeramente optimista frente al diseño multietápico completo del DANE). Los resultados son **evidencia descriptiva y de descomposición (no causal)**.

## Veredicto ejecutivo de los 4 controles antes de la v0.2

1. **Control 1 (Privado no-OPS vs. Público/Educ./Salud/OPS):** La caída total de **-4.37 pp** en informalidad DANE Proxy en Neiva ($p = <0.0001$) **SÍ se sostiene en el sector estrictamente privado no-OPS**, donde bajó **-2.94 pp** (EE = 1.13 pp, $p = 0.0097$). La descomposición exacta de Kitagawa muestra que **-2.31 pp (52.8%)** provienen de formalización *dentro* del sector privado no-OPS, **-0.52 pp (11.9%)** dentro del bloque público/educ./salud/OPS, y **-1.54 pp (35.3%)** de recomposición hacia empleo público/OPS.
2. **Control 2 (Efecto composición en independientes informales):** La caída incondicional de **-16,7%** en la mediana mensual ($1.200.000 → $1.000.000) **es en gran parte un efecto composición y de cola izquierda en horas**, no una caída de igual magnitud en el salario por hora: la mediana de `P6800` se mantuvo en `40 h/sem`, pero la jornada parcial `< 20 h/sem` saltó **+3.56 pp** ($p = <0.0001$), aumentó el peso de mayores `55+` (`+5,38 pp`, $p < 0,0001$) y cayó Construcción (`-5,45 pp`, $p < 0,0001$). Así, el ingreso mediano por hora (`INGLABO / (P6800 * 4.33)`) solo cayó **-4.8%** ($6.928 → $6.598/hora, $p = 0.0489$). En la regresión cuantílica (p50) sobre `ln(INGLABO)` (`INGLABO > 0`), el efecto de `anio_2026` se atenúa de **-16.7%** ($p = 0.0061$) sin controles a **-4.6%** ($p = 0.0398$, IC 95% [-8.6%, -0.6%]) con controles completos + `P6800` lineal, y a **-2.0%** ($p = 0.3192$) con `ln(P6800)` + controles completos.
3. **Control 3 (Espejo de 6 ciudades):** El traspaso cercano al +23% en **asalariados formales** es generalizado en las 6 ciudades, pero **Neiva es un caso atípico (outlier) en el segmento de independientes informales**: mientras las 5 ciudades pares registraron variaciones nominales positivas en la mediana de independientes informales (entre **+11.1%** y **+38.9%**) y cambios moderados en informales `< 0,95 SMMLV` (máximo **+3.44 pp** en Armenia), Neiva fue la única ciudad con caída nominal (**-16.7%**, $p = 0.0116$) y un salto de **+12.29 pp** ($p = <0.0001$) en informales ganando menos de `0,95 SMMLV`.
4. **Control 4 (Potencia de `Mujer × Técnica/Tecnológica`):** En el **total** de mujeres técnicas ($n_{FT,26} = 532$, $n_{eff,DSI,26} = 55$), la caída de TD (**-8.46 pp**, EE = 2.55 pp, IC 95% [-13.45, -3.46] pp, **$p = 0.0009$**) es estadísticamente robusta, mientras que el aumento de informalidad (**+5.54 pp**, $p = 0.1047$) y toda la subcelda **jóvenes 15–24** ($n_{FT,26} = 74$, MDE 80% TD = `19.1 pp`, $p_{TD} = 0.2572$) muestran menor precisión y deben presentarse con cautela en v0.2.

## 1. Control 1 — Descomposición Privado no-OPS vs. Público/Educación/Salud/OPS en Neiva

Partición exacta del 100% de ocupados (`OCI == 1`) en Neiva (`Ene–Sep` 2025 vs. 2026): **(a) Público + Educ. + Salud + OPS** = `(P6430 == 2) | (RAMA2D_R4 ∈ 84..88) | es_ops_independiente`; **(b) Privado estricto no-OPS** = complemento exacto. Se incluye fila de sensibilidad excluyendo únicamente `P6430 == 2 | OPS`.

| Segmento en Neiva | OCI 25 → 26 (Δ%) | Peso 25 → 26 (Δ) | Inf DANE 25 → 26 | Δ Inf DANE (EE, p) | Inf SS 25 → 26 | Δ Inf SS (EE, p) | Mediana INGLABO 25 → 26 (Δ%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Total Neiva (OCI) | 142,990 → 153,876 (+7.6%) | 100.0% → 100.0% (+0.00 pp) | 51.19% → 46.82% | **-4.37 pp** (1.04, p=<0.0001) | 51.19% → 46.64% | **-4.56 pp** (1.06, p=<0.0001) | $1.424.500 → $1.750.905 (**+22.9%**) |
| Público + Educ. + Salud + OPS | 28,256 → 35,627 (+26.1%) | 19.8% → 23.2% (+3.39 pp) | 14.51% → 12.09% | **-2.41 pp** (1.39, p=0.0830) | 7.21% → 7.40% | **+0.19 pp** (1.06, p=0.8589) | $2.500.000 → $3.000.000 (**+20.0%**) |
| Privado estricto no-OPS | 114,734 → 118,249 (+3.1%) | 80.2% → 76.8% (-3.39 pp) | 60.22% → 57.29% | **-2.94 pp** (1.13, p=0.0097) | 62.03% → 58.46% | **-3.57 pp** (1.13, p=0.0016) | $1.423.500 → $1.750.000 (**+22.9%**) |
| Sensibilidad: Privado excl. Gob.+OPS | 126,629 → 132,133 (+4.3%) | 88.6% → 85.9% (-2.69 pp) | 55.81% → 52.44% | **-3.37 pp** (1.10, p=0.0022) | 57.35% → 53.33% | **-4.02 pp** (1.11, p=0.0003) | $1.423.500 → $1.750.000 (**+22.9%**) |

### 1.1 Descomposición exacta de Kitagawa del cambio en informalidad en Neiva

| Métrica | Δ Total (pp) | Efecto intra Privado no-OPS | Efecto intra Público/Educ/Salud/OPS | Efecto recomposición (cambio de pesos) | Verificación suma |
|---|---:|---:|---:|---:|---:|
| Informalidad DANE Proxy | **-4.37 pp** | **-2.31 pp** (52.8%) | -0.52 pp (11.9%) | -1.54 pp (35.3%) | -4.37 pp |
| Informalidad Seguridad Social | **-4.56 pp** | **-2.80 pp** (61.5%) | +0.04 pp (-0.9%) | -1.80 pp (39.4%) | -4.56 pp |

## 2. Control 2 — Prueba de efecto composición en independientes/patronos informales (Neiva)

**Calidad de reporte (`P6430 ∈ {4, 5}` & `informal_dane_proxy`):** 2025: `n = 2,469` (`INGLABO == 0`: `0.07%`, nulos: `0.07%`) | 2026: `n = 2,194` (`INGLABO == 0`: `0.18%`, nulos: `0.05%`).

### 2.1 Ingreso mensual, ingreso por hora (`INGLABO / (P6800 * 4.33)`) y horas semanales (`P6800`)

> *Nota de precios:* los microdatos GEIH están en **pesos corrientes (nominales)** de cada año (el repositorio no contiene una serie externa de IPC 2026). Descontar cualquier inflación positiva entre 2025 y 2026 hace que la caída **real** sea aún más profunda que la variación nominal reportada abajo.

| Variable (Independientes informales, Neiva) | p25 25 → 26 (Δ%) | Mediana p50 25 → 26 (Δ%) | p75 25 → 26 (Δ%) | Media 25 → 26 (Δ%) |
|---|---:|---:|---:|---:|
| INGLABO mensual (todos no nulos) | $750.000 → $600.000 (-20.0%) | $1.200.000 → $1.000.000 (**-16.7%**) | $1.600.000 → $1.700.000 (+6.2%) | $1.259.614 → $1.363.624 (+8.3%) |
| INGLABO mensual (estrictamente > 0) | $750.000 → $600.000 (-20.0%) | $1.200.000 → $1.000.000 (**-16.7%**) | $1.600.000 → $1.700.000 (+6.2%) | $1.260.482 → $1.366.020 (+8.4%) |
| Ingreso/hora (todos, p50 boot p=0.0489) | $4.811 → $4.619 (-4.0%) | $6.928 → $6.598 (**-4.8%**) | $8.219 → $9.238 (+12.4%) | $7.680 → $8.578 (+11.7%) |
| Ingreso/hora (INGLABO > 0, p50 boot p=0.0535) | $4.811 → $4.619 (-4.0%) | $6.928 → $6.598 (**-4.8%**) | $8.219 → $9.238 (+12.4%) | $7.685 → $8.593 (+11.8%) |
| Horas semanales `P6800` (media diff p=0.9587) | 30 → 30 (+0.0%) | 40 → 40 (**+0.0%**) | 48 → 48 (+0.0%) | 38.3 → 38.3 (+0.0 h, EE=0.43) |

- **Jornada parcial (< 20 h/sem):** 5.71% → 9.27% (**+3.56 pp**, EE=0.86 pp, p=<0.0001).
- **Menos de tiempo completo (< 40 h/sem):** 34.61% → 37.59% (**+2.97 pp**, EE=1.60 pp, p=0.0626).

### 2.2 Cambio composicional (sexo, edad, educación, posición y Top 6 ramas)

| Característica (Independientes informales, Neiva) | 2025 | 2026 | Δ (pp) | EE diff | p-valor |
|---|---:|---:|---:|---:|---:|
| Mujer (P3271 == 2) | 38.43% | 38.66% | **+0.23 pp** | 1.42 pp | 0.8731 |
| Jóvenes 15–24 | 7.24% | 7.62% | **+0.38 pp** | 0.86 pp | 0.6571 |
| Adultos jóvenes 25–34 | 22.00% | 19.79% | **-2.21 pp** | 1.35 pp | 0.1012 |
| Adultos 35–54 | 47.53% | 43.98% | **-3.55 pp** | 1.61 pp | 0.0270 |
| Mayores 55+ | 23.23% | 28.61% | **+5.38 pp** | 1.34 pp | <0.0001 |
| Educación: Básica o menos | 47.05% | 46.62% | **-0.42 pp** | 1.67 pp | 0.8004 |
| Educación: Media | 39.34% | 34.44% | **-4.90 pp** | 1.57 pp | 0.0018 |
| Educación: Técnica/Tecnológica | 3.81% | 6.93% | **+3.13 pp** | 0.71 pp | <0.0001 |
| Educación: Universitaria/Posgrado | 9.81% | 12.00% | **+2.19 pp** | 1.03 pp | 0.0339 |
| Patrón / empleador (P6430 == 5) | 0.17% | 0.54% | **+0.37 pp** | 0.19 pp | 0.0565 |
| Ingreso cero reportado (INGLABO == 0) | 0.07% | 0.18% | **+0.11 pp** | 0.10 pp | 0.3000 |
| Rama: Construcción | 23.05% | 17.61% | **-5.45 pp** | 1.33 pp | <0.0001 |
| Rama: Activ. profesionales y admin. | 20.75% | 17.25% | **-3.50 pp** | 1.19 pp | 0.0033 |
| Rama: Comercio y vehículos | 15.20% | 16.50% | **+1.30 pp** | 1.19 pp | 0.2745 |
| Rama: Transporte y almacenamiento | 12.24% | 14.93% | **+2.69 pp** | 1.09 pp | 0.0137 |
| Rama: Artísticas y otros servicios | 8.64% | 8.59% | **-0.05 pp** | 0.92 pp | 0.9590 |
| Rama: Alojamiento y comidas | 7.15% | 8.18% | **+1.04 pp** | 0.84 pp | 0.2164 |

### 2.3 Regresión cuantílica ponderada (p50) de `ln(INGLABO)` sobre `anio_2026`

Muestra agrupada 2025 + 2026 (`INGLABO > 0` y `P6800 > 0`): `n = 4,655`, viviendas-año conglomeradas = `3,908`, bootstrap conglomerado `B = 200`. Transformación porcentual exacta: `(exp(beta) - 1) * 100`. Referencia rama: `Construcción`.

| Especificación (Cuantil p50) | β (`anio_2026`) | EE boot | Efecto exacto (%) | IC 95% (%) | z | p-valor | Pseudo-R1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| M0: Incondicional (solo anio_2026) | -0.1823 | 0.0665 | **-16.7%** | [-16.7%, +0.0%] | -2.74 | 0.0061 | 0.0036 |
| M1: + Horas semanales (P6800) | -0.0690 | 0.0333 | **-6.7%** | [-12.9%, -0.8%] | -2.07 | 0.0386 | 0.1753 |
| M1b: + Log horas (ln P6800) | -0.0480 | 0.0242 | **-4.7%** | [-9.4%, -0.6%] | -1.98 | 0.0474 | 0.1897 |
| M2: Controles completos (P6800 + sexo + edad + edu + rama) | -0.0469 | 0.0228 | **-4.6%** | [-8.6%, -0.6%] | -2.06 | 0.0398 | 0.2555 |
| M2b: Controles completos (ln P6800 + sexo + edad + edu + rama) | -0.0206 | 0.0206 | **-2.0%** | [-6.4%, +2.5%] | -1.00 | 0.3192 | 0.2689 |

## 3. Control 3 — Espejo completo de las 6 ciudades (Neiva + 5 pares, Ene–Sep 2025 vs. 2026)

### 3.1 Tasas del mercado laboral, informalidad y OPS (EE diff y p-valor conglomerados por vivienda)

| Ciudad | TD 25→26 (Δ, EE, p) | TGP 25→26 (Δ, EE, p) | TO 25→26 (Δ, EE, p) | Inf DANE 25→26 (Δ, EE, p) | OPS 25→26 (Δ, EE, p) |
|---|---|---|---|---|---|
| Neiva (41) | 9.5→9.2% (**-0.27 pp**, 0.52, p=0.6021) | 58.4→62.1% (**+3.69 pp**, 0.65, p=<0.0001) | 52.9→56.4% (**+3.51 pp**, 0.65, p=<0.0001) | 51.2→46.8% (**-4.37 pp**, 1.04, p=<0.0001) | 5.1→7.1% (**+1.93 pp**, 0.47, p=<0.0001) |
| Ibagué (73) | 13.3→12.1% (**-1.25 pp**, 0.64, p=0.0503) | 60.0→57.8% (**-2.18 pp**, 0.70, p=0.0019) | 52.0→50.8% (**-1.17 pp**, 0.72, p=0.1032) | 47.7→45.5% (**-2.24 pp**, 1.13, p=0.0477) | 4.4→5.3% (**+0.85 pp**, 0.48, p=0.0745) |
| Armenia (63) | 10.0→10.6% (**+0.62 pp**, 0.54, p=0.2502) | 60.2→60.4% (**+0.13 pp**, 0.62, p=0.8317) | 54.2→54.0% (**-0.26 pp**, 0.64, p=0.6886) | 43.2→40.6% (**-2.51 pp**, 0.96, p=0.0085) | 6.0→7.0% (**+0.99 pp**, 0.46, p=0.0309) |
| Popayán (19) | 10.2→9.5% (**-0.72 pp**, 0.52, p=0.1656) | 60.9→61.2% (**+0.23 pp**, 0.65, p=0.7193) | 54.7→55.3% (**+0.65 pp**, 0.66, p=0.3274) | 56.8→51.3% (**-5.48 pp**, 1.02, p=<0.0001) | 8.6→9.5% (**+0.94 pp**, 0.56, p=0.0956) |
| Villavicencio (50) | 7.9→7.9% (**-0.01 pp**, 0.45, p=0.9892) | 66.2→67.6% (**+1.40 pp**, 0.61, p=0.0225) | 61.0→62.3% (**+1.29 pp**, 0.64, p=0.0429) | 52.3→52.0% (**-0.31 pp**, 0.92, p=0.7339) | 5.9→7.1% (**+1.15 pp**, 0.44, p=0.0095) |
| Valledupar (20) | 9.9→10.0% (**+0.15 pp**, 0.55, p=0.7840) | 58.5→58.2% (**-0.23 pp**, 0.65, p=0.7169) | 52.7→52.4% (**-0.30 pp**, 0.66, p=0.6507) | 63.8→60.1% (**-3.78 pp**, 1.05, p=0.0003) | 5.4→5.9% (**+0.49 pp**, 0.49, p=0.3108) |

### 3.2 Traspaso salarial por segmento (mediana `INGLABO`, bootstrap conglomerado) y `% informales < 0,95 SMMLV`

| Ciudad | Asal. Formal p50 25→26 (Δ%, EE, p) | Asal. Informal p50 25→26 (Δ%, EE, p) | Indep. Informal p50 25→26 (Δ%, EE, p) | Informales < 0,95 SMMLV 25→26 (Δ, EE, p) |
|---|---|---|---|---|
| Neiva (41) | $1.623.500→$2.000.000 (**+23.2%**, EE=3.6%, p=<0.0001) | $1.300.000→$1.400.000 (**+7.7%**, EE=5.1%, p=0.1352) | $1.200.000→$1.000.000 (**-16.7%**, EE=6.6%, p=0.0116) | 59.3→71.6% (**+12.29 pp**, 1.35, p=<0.0001) |
| Ibagué (73) | $1.623.000→$2.000.000 (**+23.2%**, EE=1.9%, p=<0.0001) | $1.300.000→$1.540.000 (**+18.5%**, EE=5.0%, p=0.0002) | $1.000.000→$1.280.000 (**+28.0%**, EE=7.3%, p=0.0001) | 60.3→62.6% (**+2.25 pp**, 1.56, p=0.1483) |
| Armenia (63) | $1.500.000→$2.000.000 (**+33.3%**, EE=3.8%, p=<0.0001) | $1.320.000→$1.470.000 (**+11.4%**, EE=4.7%, p=0.0160) | $900.000→$1.000.000 (**+11.1%**, EE=3.2%, p=0.0005) | 67.2→70.6% (**+3.44 pp**, 1.32, p=0.0092) |
| Popayán (19) | $2.000.000→$2.500.000 (**+25.0%**, EE=5.6%, p=<0.0001) | $1.000.000→$1.200.000 (**+20.0%**, EE=2.0%, p=<0.0001) | $720.000→$1.000.000 (**+38.9%**, EE=8.1%, p=<0.0001) | 79.0→77.8% (**-1.21 pp**, 1.11, p=0.2730) |
| Villavicencio (50) | $1.623.500→$2.000.000 (**+23.2%**, EE=1.0%, p=<0.0001) | $1.300.000→$1.500.000 (**+15.4%**, EE=4.5%, p=0.0006) | $1.000.000→$1.200.000 (**+20.0%**, EE=5.4%, p=0.0002) | 60.7→62.2% (**+1.52 pp**, 1.21, p=0.2075) |
| Valledupar (20) | $1.700.000→$2.000.000 (**+17.6%**, EE=3.1%, p=<0.0001) | $1.000.000→$1.200.000 (**+20.0%**, EE=1.0%, p=<0.0001) | $800.000→$1.000.000 (**+25.0%**, EE=3.7%, p=<0.0001) | 76.1→75.8% (**-0.34 pp**, 1.13, p=0.7604) |

## 4. Control 4 — Potencia estadística de `Mujer × Técnica/Tecnológica` en Neiva

MDE al 80% de potencia ($\alpha = 0,05$ bilateral): $\text{MDE}_{80\%} = 2{,}80 \times \text{EE}_{\text{diff}}$. Errores estándar conglomerados por `(MES, DIRECTORIO)` con verificación bootstrap (`B = 1.000`).

### 4.1 Tasa de Desempleo (TD)

| Estrato (Neiva, Ene–Sep) | n FT (25 / 26) | n DSI (25 / 26) | n_eff DSI (25 / 26) | TD 25 → 26 | Δ TD | EE Taylor (Boot) | IC 95% diff | z | p-valor | MDE 80% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Total Mujer × Técnica/Tecnológica | 428 / 532 | 86 / 61 | 73.1 / 54.7 | 20.05% → 11.59% | **-8.46 pp** | 2.55 (2.57) pp | [-13.45, -3.46] pp | -3.32 | **0.0009** | 7.13 pp |
| Jóvenes (15–24) Mujer × Técnica/Tecnológica | 57 / 74 | 13 / 12 | 12.7 / 10.8 | 22.02% → 14.29% | **-7.73 pp** | 6.82 (7.08) pp | [-21.09, 5.64] pp | -1.13 | **0.2572** | 19.11 pp |
| No jóvenes (25+) Mujer × Técnica/Tecnológica | 371 / 458 | 73 / 49 | 61.1 / 44.1 | 19.77% → 11.15% | **-8.62 pp** | 2.75 (2.74) pp | [-14.01, -3.23] pp | -3.13 | **0.0017** | 7.70 pp |

### 4.2 Informalidad DANE Proxy (y referencia Seguridad Social)

| Estrato (Neiva, Ene–Sep) | n OCI (25 / 26) | n_eff OCI (25 / 26) | Inf DANE 25 → 26 | Δ Inf DANE | EE Taylor (Boot) | IC 95% diff | p-valor DANE | MDE 80% | Δ Inf SS (p) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Total Mujer × Técnica/Tecnológica | 342 / 471 | 296.4 / 416.5 | 25.91% → 31.45% | **+5.54 pp** | 3.42 (3.44) pp | [-1.15, 12.23] pp | **0.1047** | 9.57 pp | +6.33 pp (p=0.0683) |
| Jóvenes (15–24) Mujer × Técnica/Tecnológica | 44 / 62 | 38.6 / 54.2 | 36.71% → 37.54% | **+0.84 pp** | 10.18 (10.54) pp | [-19.12, 20.79] pp | **0.9346** | 28.52 pp | -0.62 pp (p=0.9521) |
| No jóvenes (25+) Mujer × Técnica/Tecnológica | 298 / 409 | 258.0 / 362.6 | 24.42% → 30.48% | **+6.06 pp** | 3.62 (3.70) pp | [-1.03, 13.15] pp | **0.0938** | 10.13 pp | +7.21 pp (p=0.0505) |
