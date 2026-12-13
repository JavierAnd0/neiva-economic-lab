# Resumen: Observatorio Web v0.2 — Oráculo Laboral 2025 + Choque SMMLV 2026 (Ene–Sep)

## 1. Qué se hizo

- **Exportador reproducible de agregados 2026 (cero números hardcodeados, cero microdatos):**
  - Se creó [export_smmlv_2026_json.py](file:///Users/javier/neiva-economic-lab/src/models/export_smmlv_2026_json.py), que reutiliza `audit_smmlv_2026_deep.py` y `analyze_smmlv_2026.py` para exportar [choque_smmlv_2026.json](file:///Users/javier/neiva-economic-lab/web/src/data/choque_smmlv_2026.json) (30,2 KB) con: resumen macro 9 meses + Q1–Q3 de Neiva, descomposición Kitagawa (`Inf DANE` e `Inf SS`), fractura salarial + control de composición (`ingreso/hora`, `< 20 h/sem`, `55+`, `Construcción` y 5 modelos `QuantReg p50`), espejo de 6 ciudades (marcando a Neiva como único *outlier* negativo en independientes informales y en el salto `+12,29 pp` de informales `< 0,95 SMMLV`) y bloque `Mujer × Técnica/Tecnológica` con bandera determinista `has_sufficient_power`.
  - Se agregó `TestChoqueSmmlv2026Json` en [test_audit_smmlv_2026.py](file:///Users/javier/neiva-economic-lab/tests/test_audit_smmlv_2026.py) verificando esquema, ausencia de microdatos, banderas de potencia y consistencia exacta al decimal contra [auditoria_profunda_smmlv_2026.md](file:///Users/javier/neiva-economic-lab/docs/auditoria_profunda_smmlv_2026.md).
- **Interfaz editorial v0.2 en `web/` (misma paleta, tipografía y toggle `Vista ciudadana` / `Vista técnica`):**
  - [App.tsx](file:///Users/javier/neiva-economic-lab/web/src/App.tsx) y [types.ts](file:///Users/javier/neiva-economic-lab/web/src/types.ts): navegación de 2 pestañas sincronizada con `?tab=oraculo` (por defecto) y `?tab=smmlv2026`, preservando compatibilidad 100% con los *deep links* clásicos del Oráculo 2025.
  - [RealityCards.tsx](file:///Users/javier/neiva-economic-lab/web/src/components/RealityCards.tsx): botón directo *"Ver qué pasó realmente en Ene–Sep 2026 →"* dentro de la nota del SMMLV en la Pestaña 1.
  - [SmmlvShock2026View.tsx](file:///Users/javier/neiva-economic-lab/web/src/components/SmmlvShock2026View.tsx): 4 bloques visuales en SVG accesibles (`role="img"`, `aria-label`, `<title>`) con modo ciudadano y tablas técnicas:
    1. *La fractura salarial* (+23% SMMLV vs. `+23,2%` formal, `+7,7%` informal asalariado, `-16,7%` independiente informal + explicación composicional y tabla `QuantReg p50` `M0..M2b`).
    2. *Neiva, el único outlier entre 6 ciudades* (2 paneles SVG comparativos + tabla técnica completa de 6 ciudades).
    3. *¿Se formalizó Neiva o creció el Estado?* (barra apilada Kitagawa `52,8%` privada no-OPS / `35,3%` recomposición Estado+OPS / `11,9%` intra-público + sensibilidad `Inf SS`).
    4. *Lupa de rigor (`Mujer × Técnica/Tecnológica`)* (*forest plot* IC 95% con badge **"Cambio estadísticamente robusto"** en TD Total `-8,46 pp` y badge **"Sin potencia estadística suficiente"** en Informalidad Total `p = 0,1047` y Jóvenes 15–24 `p = 0,2572`, `MDE 19,11 pp`).
  - [MethodologyModal.tsx](file:///Users/javier/neiva-economic-lab/web/src/components/MethodologyModal.tsx): nueva sección metodológica para la ventana 9 meses (`Ene–Sep`), Kitagawa, bootstrap conglomerado por `(ANIO, MES, DIRECTORIO)` y regla `MDE 80%`.
  - [og-image.svg](file:///Users/javier/neiva-economic-lab/web/public/og-image.svg), [og-image.png](file:///Users/javier/neiva-economic-lab/web/public/og-image.png) (`1200×630` px exactos) e [index.html](file:///Users/javier/neiva-economic-lab/web/index.html) actualizados a *"Oráculo 2025 + Choque SMMLV 2026"*.
  - [app.css](file:///Users/javier/neiva-economic-lab/web/src/styles/app.css) y [ai_log.md](file:///Users/javier/neiva-economic-lab/docs/ai_log.md) actualizados.

## 2. Cómo se hizo

- **Exportación y pruebas Python:** `.venv/bin/python src/models/export_smmlv_2026_json.py` y `.venv/bin/python -m unittest discover -s tests -v` (**37/37 OK** en `4.932s`).
- **Build y OG PNG:** renderizado pixel-perfecto de `og-image.svg` → `og-image.png` (`1200×630`) con Chrome headless (`--window-size=1200,630 --force-device-scale-factor=1`), verificado con `sips` y lectura visual directa; build estático con `npm --prefix web run build` (`tsc --noEmit && vite build`, 0 errores).
- **QA visual real en navegador (`browser` subagent):** probado contra `vite preview` en `1280×800` y `390×844` en ambas pestañas y ambos modos; se detectó y corrigió el solapamiento de barras de error (IC) en el Bloque 1 en Vista técnica y el ajuste compacto de pestañas en `390px`, confirmando revalidación **100% PASS** sin desbordamiento horizontal ni errores de consola.
