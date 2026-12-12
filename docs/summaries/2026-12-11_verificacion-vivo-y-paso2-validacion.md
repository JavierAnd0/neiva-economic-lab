# Resumen de tarea — Verificación en vivo v0.1 y Documentos del Paso 2

**Fecha:** 2026-12-11  
**Alcance:** Verificación end-to-end en producción sobre `https://javierand0.github.io/neiva-economic-lab/` y creación de los 3 documentos de validación ciudadana y filtro experto.

---

## 1. Qué se hizo

### Verificación en producción (`https://javierand0.github.io/neiva-economic-lab/`) — **PASS**
- **Meta tags Open Graph (HTML vivo):** confirmados `og:url="https://javierand0.github.io/neiva-economic-lab/"`, `og:image` y `twitter:image` apuntando a `https://javierand0.github.io/neiva-economic-lab/og-image.png` (`image/png`, `1200×630`).
- **Enlace al repositorio (`VITE_REPO_URL`):** en el modal *Metodología y código* el enlace `neiva-economic-lab` apunta exactamente a `https://github.com/JavierAnd0/neiva-economic-lab` (`target="_blank"`, clicable).
- **Deep Link compartible:** el preset *Joven técnica* actualiza la URL a `?sexo=M&edad=15-24&edu=tecnica&jefe=0&par=73&vista=ciudadana`; cargado en una pestaña limpia restauró exactamente `Mujer · 15-24 años · Técnica/Tecnológica · No jefe(a)` (`37 de cada 100`, alerta *"Dato con menos encuestados: mire el rango aproximado"* y aviso de brecha estructural), con 0 errores de consola.

### Documentos del Paso 2 creados
- **[guia_prueba_ciudadana.md](file:///Users/javier/neiva-economic-lab/docs/guia_prueba_ciudadana.md)**: protocolo moderado de 10 minutos en celular (5 tareas cronometradas, reglas para el moderador, preguntas de comprensión y ficha de captura) para 3 ciudadanos no técnicos de Neiva.
- **[resumen_ejecutivo_m1.md](file:///Users/javier/neiva-economic-lab/docs/resumen_ejecutivo_m1.md)**: resumen ejecutivo de 1–2 páginas con enlace vivo, repositorio, ficha técnica GEIH 2025, 5 hallazgos clave, comparativo contra 5 ciudades pares, limitaciones declaradas, 4 preguntas para crítica metodológica y plantilla de invitación para USCO / Cámara de Comercio del Huila.
- **[feedback_externo.md](file:///Users/javier/neiva-economic-lab/docs/feedback_externo.md)**: bitácora estructurada para registrar las 3 sesiones ciudadanas y 2–3 revisiones expertas, con tabla maestra de hallazgos y criterios de cierre antes del manuscrito.
- **[ai_log.md](file:///Users/javier/neiva-economic-lab/docs/ai_log.md)**: fila añadida con la verificación en vivo y el Paso 2.

---

## 2. Cómo se hizo

- **Validación en vivo:** inspección directa del HTML publicado con `curl -s` y verificación interactiva real sobre `https://javierand0.github.io/neiva-economic-lab/` (carga inicial, modal metodológico, preset `Joven técnica` y recarga limpia del Deep Link).
- **Coherencia estadística:** todas las cifras en `docs/resumen_ejecutivo_m1.md` se tomaron directamente de `docs/auditoria_anual_2025.md` y `docs/modelos_econometricos_m1.md`.
- **Higiene Git:** `git status -uall --short` confirmado sin archivos crudos ni artefactos pesados rastreados.
