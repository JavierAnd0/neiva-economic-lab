# Resumen de tarea — Auditoría técnica y pulido ciudadano del MVP Web (`web/`)

**Fecha:** 2026-12-11  
**Alcance:** Auditoría técnica previa de `city_mirror`, `ops_prob` y enlace de repositorio; capa de lenguaje ciudadano + interruptor `Vista ciudadana` / `Vista técnica`; 4 casos rápidos de Neiva, sincronización de URL y botón de compartir; Open Graph y accesibilidad SVG/WCAG; QA visual final en desktop y móvil.

---

## 1. Qué se hizo

### Auditoría técnica previa (Paso 1)
1. **Especificación de `city_mirror` ([train_labor_models.py](file:///Users/javier/neiva-economic-lab/src/models/train_labor_models.py#L72)):** proviene de modelos pooled sobre las 6 ciudades con **efectos fijos de ciudad** y pendientes demográficas/trimestrales comunes (**sin** interacciones `ciudad × perfil`). Documentado explícitamente en [MethodologyModal.tsx](file:///Users/javier/neiva-economic-lab/web/src/components/MethodologyModal.tsx).
2. **Denominador exacto de `ops_prob` ([train_labor_models.py](file:///Users/javier/neiva-economic-lab/src/models/train_labor_models.py#L593-L594)):** estimado sobre el **total de ocupados en Neiva (`OCI == 1`, `n = 8,816`)**, no únicamente sobre independientes. Aclarado explícitamente tanto en Vista ciudadana como en Vista técnica y en el modal metodológico.
3. **Enlace de repositorio en `MethodologyModal.tsx`:** no había `<a href>` (solo texto plano porque `git remote -v` está vacío). Se dejó soporte limpio para `VITE_REPO_URL` como enlace clicable en despliegue, manteniendo el nombre y rutas verificadas en local sin inventar URLs rotas.

### Mejoras implementadas en `web/`
- **Interruptor `Vista ciudadana` (default) / `Vista técnica`** en [App.tsx](file:///Users/javier/neiva-economic-lab/web/src/App.tsx):
  - **Vista ciudadana:** traduce tasas a *"X de cada 100"*, banda salarial a *"La mitad gana menos de $X al mes"* y *"1 de cada 4 gana menos de / supera"*, explicita el denominador de `ops_prob` y sustituye jerga (`CVE`, `soporte paramétrico`) por *"Dato con menos encuestados: mire el rango aproximado"*.
  - **Vista técnica:** revela inline `IC 95%`, `CVE`, `n_eff_DSI`, `Proxy DANE` vs. `Seguridad Social`, códigos DANE (`P3271`, `P6040`, `P3042`, `P6050`), soporte de celda en el panel izquierdo y brechas condicionales (`AME pp` / `p50 %`) del Modelo 4.
- **4 "Casos reales de Neiva"** en 1 clic en [ProfileSidebar.tsx](file:///Users/javier/neiva-economic-lab/web/src/components/ProfileSidebar.tsx) (`Joven técnica`, `Profesional joven`, `Jefe sin bachillerato`, `Joven bachiller`).
- **URL compartible + botón "Copiar enlace de este perfil"** en [App.tsx](file:///Users/javier/neiva-economic-lab/web/src/App.tsx) y [PrecisionRibbon.tsx](file:///Users/javier/neiva-economic-lab/web/src/components/PrecisionRibbon.tsx) (query params `?sexo=&edad=&edu=&jefe=&par=&vista=` sincronizados vía `history.replaceState`, con confirmación accesible `aria-live="polite"`).
- **Open Graph + accesibilidad:** meta tags OG/Twitter en [index.html](file:///Users/javier/neiva-economic-lab/web/index.html), tarjeta gráfica editorial [og-image.svg](file:///Users/javier/neiva-economic-lab/web/public/og-image.svg) (`1200×630`), `role="img"` + `aria-label` + `<title>` en los 3 gráficos SVG de [RealityCards.tsx](file:///Users/javier/neiva-economic-lab/web/src/components/RealityCards.tsx), contraste WCAG AA/AAA en badges ámbar/alerta ([tokens.css](file:///Users/javier/neiva-economic-lab/web/src/styles/tokens.css)) y gestión de foco + cierre con `Escape` en [MethodologyModal.tsx](file:///Users/javier/neiva-economic-lab/web/src/components/MethodologyModal.tsx).
- **[ai_log.md](file:///Users/javier/neiva-economic-lab/docs/ai_log.md)**: fila añadida con esta auditoría y pulido.

---

## 2. Cómo se hizo

- **Validaciones ejecutadas:**
  - `npm --prefix web run build` (`tsc --noEmit && vite build`) → `exit 0` (`98.45 KB` gzip JS, `3.37 KB` gzip CSS).
  - `.venv/bin/python -m unittest discover -s tests -v` → **23/23 pruebas `OK`**.
  - **QA visual e interactivo en navegador real** (`1280×800` y `390×844`): verificado en Vista ciudadana, Vista técnica, preset `Joven técnica`, botón `Copiar enlace`, modal con tecla `Escape` y la celda extrema `Mujer / 55+ / Técnica/Tecnológica / No jefe` (`n_eff_DSI = 2.0`, `CVE = 15.2%`) — **PASS completo**, 0 errores de consola, 0 overflow horizontal y 0 solapamientos en SVG.
