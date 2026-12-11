# Resumen de tarea — Preparación Release v0.1 de `web/` para publicación real

**Fecha:** 2026-12-11  
**Alcance:** Ajustes finales de publicación v0.1 en `web/` sin alterar la matemática del JSON ni las 23 pruebas de Python: contexto SMMLV 2025 vs. 2026, Open Graph PNG (`1200×630`) con `VITE_SITE_URL`, despliegue automático en GitHub Pages + guía Cloudflare Pages, y QA visual final.

---

## 1. Qué se hizo

### Entregables creados / actualizados
- **[RealityCards.tsx](file:///Users/javier/neiva-economic-lab/web/src/components/RealityCards.tsx)**, **[MethodologyModal.tsx](file:///Users/javier/neiva-economic-lab/web/src/components/MethodologyModal.tsx)** y **[app.css](file:///Users/javier/neiva-economic-lab/web/src/styles/app.css)**:
  - Añadidos equivalentes en múltiplos del SMMLV 2025 (`$1.423.500`, formato `X,XX SMMLV de 2025`) junto a la mediana `p50` y a los cuartiles `p25` y `p75`.
  - Añadida debajo de la banda salarial (en Vista ciudadana y Vista técnica) la nota sobre pesos observados de 2025 y el porqué de no indexar automáticamente al aumento del 23% de 2026 (`$1.750.905`), documentando la decisión también en `MethodologyModal.tsx`.
- **[og-image.png](file:///Users/javier/neiva-economic-lab/web/public/og-image.png)** (`1200×630 px`, `87.4 KB`), **[vite.config.ts](file:///Users/javier/neiva-economic-lab/web/vite.config.ts)** y **[index.html](file:///Users/javier/neiva-economic-lab/web/index.html)**:
  - Renderizado `web/public/og-image.svg` a PNG raster `1200×630` compatible con WhatsApp, LinkedIn y X.
  - Añadido plugin `openGraphUrlPlugin()` en `vite.config.ts` que inyecta URL absoluta con `VITE_SITE_URL` (o fallback relativo `./og-image.png` en local) junto a `og:image:type="image/png"`, `og:image:width="1200"`, `og:image:height="630"` y `og:url`.
- **[deploy-web.yml](file:///Users/javier/neiva-economic-lab/.github/workflows/deploy-web.yml)** y **[web/README.md](file:///Users/javier/neiva-economic-lab/web/README.md)**:
  - Workflow automático de GitHub Pages en `push` a `main` (`actions/configure-pages@v5` + `upload-pages-artifact@v3` + `deploy-pages@v4`), inyectando `VITE_SITE_URL` y `VITE_REPO_URL` automáticamente desde el contexto/variables del repo.
  - Documentación en `web/README.md` para desarrollo local, GitHub Pages y alternativa en Cloudflare Pages.
- **[ai_log.md](file:///Users/javier/neiva-economic-lab/docs/ai_log.md)**: fila añadida para Release v0.1.

---

## 2. Cómo se hizo

- **Rasterización PNG exacta:** renderizado de `web/public/og-image.svg` vía Google Chrome headless (`--window-size=1200,630 --force-device-scale-factor=1`), verificado con `sips` (`1200×630`) e inspección visual directa de la imagen.
- **Validaciones ejecutadas:**
  - Prueba de build con `VITE_SITE_URL=https://example.org/neiva npm --prefix web run build` → confirmado en `web/dist/index.html` (`https://example.org/neiva/og-image.png` y `image/png`) + rebuild estándar limpio (`542ms`).
  - `.venv/bin/python -m unittest discover -s tests -v` → **23/23 pruebas `OK`**.
  - **QA visual en navegador real** (`1280×800` y `390×844`): **ALL CHECKS PASSED** en Vista ciudadana, Vista técnica y Modal Metodológico (0 errores de consola, 0 overflow horizontal).
  - `git status -uall --short` → confirmado que `data/raw/*`, `data/processed/*`, `web/node_modules/` y `web/dist/` están excluidos, y `web/src/data/oraculo_laboral_neiva_2025.json` + `web/public/og-image.png` + `.github/workflows/deploy-web.yml` quedan listos para versionar.
