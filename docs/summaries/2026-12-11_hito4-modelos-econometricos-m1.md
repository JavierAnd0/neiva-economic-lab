# Resumen de tarea — Hito 4: Modelado Econométrico del Módulo 1 ("Oráculo Laboral" GEIH 2025)

**Fecha:** 2026-12-11  
**Alcance:** Estimación de modelos econométricos ponderados con errores estándar conglomerados por vivienda `(MES, DIRECTORIO)` sobre la base anual GEIH 2025 (12 meses), pre-cálculo del artefacto JSON del Oráculo Laboral (64 perfiles) y pruebas unitarias.

---

## 1. Qué se hizo

### Entregables creados / actualizados
- **[survey_econometrics.py](file:///Users/javier/neiva-economic-lab/src/models/survey_econometrics.py)**: librería reutilizable de econometría muestral (Logit ponderado + sándwich exacto de Binder 1983 conglomerado por vivienda, IC 95% en escala logit→sigmoide, AME ponderados, y Regresión Cuantílica ponderada `p25/p50/p75` con bootstrap conglomerado por vivienda).
- **[train_labor_models.py](file:///Users/javier/neiva-economic-lab/src/models/train_labor_models.py)**: entrena los 4 bloques de modelos sobre `data/processed/geih_2025_anual.parquet` (`FEX_C18 / 12`), exporta el artefacto estático `data/processed/oraculo_laboral_neiva_2025.json` (`78.0 KB`, 64 perfiles + coeficientes + benchmarks de 5 ciudades pares) y genera el reporte técnico.
- **[modelos_econometricos_m1.md](file:///Users/javier/neiva-economic-lab/docs/modelos_econometricos_m1.md)**: tablas completas de coeficientes, EE conglomerados, OR, AME, cuantiles salariales (`p25`, `p50`, `p75`), calibración en Neiva, perfiles ilustrativos y limitaciones metodológicas.
- **[test_labor_models.py](file:///Users/javier/neiva-economic-lab/tests/test_labor_models.py)**: 5 pruebas unitarias y de integridad sobre invariancia de escala, ordenamiento de cuantiles, los 64 perfiles JSON y calibración agregada.
- **[ai_log.md](file:///Users/javier/neiva-economic-lab/docs/ai_log.md)**: registro del Hito 4.

### Resultados clave
1. **Modelo 1 — Desempleo en Neiva (`n = 9,702`, `FT`):** interacción `Mujer × Técnica/Tecnológica` estadísticamente significativa ($\hat{\beta} = +0.5679$, $z = +2.49$, $p = 0.0128$), incluida en el simulador; calibración exacta (`TD obs = 9.16%`, `pred = 9.16%`, `AUC = 0.6829`).
2. **Modelo 2 — Informalidad en Neiva (`n = 8,816`, `OCI`):** `Inf DANE Proxy` calibrado (`51.22%`, `pseudo_R2 = 0.2129`, `AUC = 0.7924`); sensibilidad `Inf SS` (`51.21%`, `pseudo_R2 = 0.2592`, `AUC = 0.8230`).
3. **Modelo 3 — Ingresos (`ln(INGLABO)`, `n = 8,737`, `p25/p50/p75`, `B = 200`):** en la especificación estructural (controlando por sexo, edad, educación, jefatura, OPS y `ln(P6800)`), la **penalidad condicional de la informalidad** es **`-23.2%` en `p25`**, **`-13.3%` en `p50`** y **`-11.0%` en `p75`**; los contratistas **OPS independientes** muestran un diferencial bruto condicional de **`+43.7%` (`p25`), `+32.1%` (`p50`) y `+21.9%` (`p75`)**.
4. **Modelo 4 — Comparativo condicional (ref: Neiva `41`, `FT n = 60,341`):**
   - **Ibagué:** TD `+3.23 pp` ($p=0.0000$); informalidad y `p50` sin diferencia significativa frente a Neiva.
   - **Armenia:** informalidad `-7.69 pp` ($p=0.0000$) y `p50` `-2.99%` ($p=0.0026$); TD sin diferencia significativa.
   - **Popayán:** peor en las 3 dimensiones (`TD +1.12 pp`, `Inf +9.38 pp`, `p50 -16.65%`).
   - **Villavicencio:** mejor TD condicional (`-1.94 pp`, $p=0.0000$) y `p50` `+2.21%` ($p=0.0527$); informalidad igual a Neiva.
   - **Valledupar:** mayor informalidad (`+14.10 pp`, $p=0.0000$) y menor `p50` (`-17.09%`, $p=0.0000$).

---

## 2. Cómo se hizo

- **Logit muestral exacto sin advertencias:** estimación puntual cuasi-ML con `statsmodels.GLM(Binomial, freq_weights=w_norm)` + sándwich exacto de Binder (1983) vectorizado con `np.add.at` sobre `(MES, DIRECTORIO)`.
- **Regresión cuantílica ponderada:** escalamiento exacto `(y * w_norm, X * w_norm)` en `statsmodels.QuantReg` + bootstrap conglomerado por vivienda mediante multiplicadores multinomiales de cluster (`B = 200`, `seed = 42`).
- **Validaciones ejecutadas:**
  - `.venv/bin/python src/models/train_labor_models.py` → `exit 0`.
  - `.venv/bin/python -m unittest discover -s tests -v` → **23/23 pruebas `OK`** en `0.338s`.
  - `git status -uall --short` → verificado que `data/processed/oraculo_laboral_neiva_2025.json` y los `.parquet`/`.CSV` siguen ignorados por Git.
