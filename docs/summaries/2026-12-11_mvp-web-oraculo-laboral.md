# Resumen de tarea — Verificación Pre-UI y MVP Estático del Oráculo Laboral (`web/`)

**Fecha:** 2026-12-11  
**Alcance:** Verificación previa del artefacto `oraculo_laboral_neiva_2025.json` y de las transformaciones cuantílicas, enriquecimiento con `ops_prob` y espejo regional de 6 ciudades, y construcción del MVP estático React + Vite + TypeScript en `web/` siguiendo `/impeccable`.

---

## 1. Qué se hizo

### Verificación previa completada
1. **Transformación exacta en QuantReg:** confirmada en [survey_econometrics.py](file:///Users/javier/neiva-economic-lab/src/models/survey_econometrics.py#L245) (`"pct_effect": 100.0 * (np.exp(beta) - 1.0)`), aplicada en `3A`, `3B` y `4C`.
2. **Esquema de los 64 perfiles (enriquecido a 28 claves):** `sexo`, `grupo_edad`, `nivel_edu`, `jefe_hogar`, `support_n_ft`, `support_n_oci`, `support_n_dsi`, `support_neff_dsi`, `support_flag`, `td_prob`, `td_ci_low`, `td_ci_high`, `td_cve_pct`, `inf_dane_prob`, `inf_dane_ci_low`, `inf_dane_ci_high`, `inf_ss_prob`, `inf_ss_ci_low`, `inf_ss_ci_high`, `ops_prob`, `ops_ci_low`, `ops_ci_high`, `ing_p25`, `ing_p50`, `ing_p75`, `ing_p50_ci_low`, `ing_p50_ci_high`, y `city_mirror` (`41, 73, 63, 19, 50, 20`).
3. **Top 5 perfiles con IC 95% de TD más amplio (pp) y umbral de alerta definido:**
   - `Mujer / 15-24 / Técnica/Tecnológica / No jefe`: `37.0% [30.7–43.8%]` (**`13.10 pp`**, `CVE 9.08%`).
   - `Hombre / 15-24 / Técnica/Tecnológica / No jefe`: `22.3% [16.6–29.3%]` (**`12.70 pp`**, `CVE 14.52%`).
   - `Mujer / 15-24 / Técnica/Tecnológica / Jefe`: `21.6% [16.9–27.3%]` (**`10.40 pp`**, `CVE 12.28%`).
   - `Mujer / 25-34 / Técnica/Tecnológica / No jefe`: `25.7% [20.9–31.0%]` (**`10.13 pp`**, `CVE 10.09%`).
   - `Mujer / 55+ / Técnica/Tecnológica / No jefe`: `16.4% [12.1–21.8%]` (**`9.76 pp`**, `CVE 15.15%`).
   - **Umbral de alerta implementado en UI:** badge ámbar *IC amplio* si amplitud `IC 95% TD ≥ 8.0 pp` **o** `CVE TD ≥ 15.0%` **o** amplitud relativa `IC 95% p50 ≥ 14.0%`.

### Entregables construidos
- **[train_labor_models.py](file:///Users/javier/neiva-economic-lab/src/models/train_labor_models.py)** y **[test_labor_models.py](file:///Users/javier/neiva-economic-lab/tests/test_labor_models.py)**: añadido modelo `m2c_ops_neiva` (`AUC = 0.8420`) y predicciones por perfil para las 6 ciudades (`city_mirror`); copia versionada de agregados en [oraculo_laboral_neiva_2025.json](file:///Users/javier/neiva-economic-lab/web/src/data/oraculo_laboral_neiva_2025.json) (`160.2 KB`, cero microdatos personales).
- **MVP estático en `web/` (React 19 + Vite 6 + TypeScript, `base: "./"`):**
  - [ProfileSidebar.tsx](file:///Users/javier/neiva-economic-lab/web/src/components/ProfileSidebar.tsx): formulario anónimo (64 perfiles), selector de ciudad par, toggle irónico deshabilitado de "palanca" en Alcaldía/Gobernación y soporte muestral de celda.
  - [PrecisionRibbon.tsx](file:///Users/javier/neiva-economic-lab/web/src/components/PrecisionRibbon.tsx): resumen del perfil, badge de alerta `IC amplio`, etiqueta de soporte paramétrico y descargo estructural/no-causal.
  - [RealityCards.tsx](file:///Users/javier/neiva-economic-lab/web/src/components/RealityCards.tsx): los **4 Golpes de Realidad** con gráficos SVG limpios (Desempleo vs. Neiva `9.16%`, Informalidad DANE/SS + peso OPS, Banda Salarial `p25–p50–p75` vs. SMMLV 2025 con nota sobre penalidad asimétrica y trampa bruto/neto OPS, y Espejo Regional con selector TD / Informalidad / Salario `p50`).
  - [MethodologyModal.tsx](file:///Users/javier/neiva-economic-lab/web/src/components/MethodologyModal.tsx): ficha metodológica accesible (fuente GEIH 2025, varianza conglomerada por `DIRECTORIO` como cota inferior, ausencia RUT/PJ 46B–47E, umbrales y repositorio reproducible).
  - [tokens.css](file:///Users/javier/neiva-economic-lab/web/src/styles/tokens.css) y [app.css](file:///Users/javier/neiva-economic-lab/web/src/styles/app.css): sistema visual editorial diurno (`Source Serif 4` + `Public Sans` + `JetBrains Mono`, paleta mineral + azul pizarra `#12262F` + petróleo `#195872`).
- **[.gitignore](file:///Users/javier/neiva-economic-lab/.gitignore)** y **[ai_log.md](file:///Users/javier/neiva-economic-lab/docs/ai_log.md)**: ignorados `web/node_modules/` y `web/dist/` (manteniendo versionado `web/src/data/*.json`).

---

## 2. Cómo se hizo

- **Arquitectura sin backend:** Vite empaqueta el JSON versionado de 64 perfiles en un bundle estático (`~96 KB` gzip total) desplegable directamente en GitHub Pages, Cloudflare Pages o Netlify (`base: "./"`).
- **Validaciones ejecutadas:**
  - `.venv/bin/python -m unittest discover -s tests -v` → **23/23 pruebas `OK`**.
  - `npm --prefix web run build` (`tsc --noEmit && vite build`) → `exit 0` (`web/dist/` generado limpio).
  - **QA visual e interactivo en navegador real (`http://127.0.0.1:4173/`):** verificado en desktop (`1280×800`) y móvil (`390×844`) sin errores de consola ni overflow horizontal; detectada y corregida una intersección menor entre la línea vertical `SMMLV` y las etiquetas superiores del SVG salarial (más fila tabular `p25`/`p75` legible en móvil), con recompilación limpia posterior.
