# Resumen: Paquete de validación externa v0.2 en `docs/`

## 1. Qué se hizo

Se actualizaron los tres documentos de validación externa a la versión **v0.2** (Oráculo Laboral 2025 + Choque SMMLV 2026 Ene–Sep), con la URL pública real (`https://javierand0.github.io/neiva-economic-lab/`) y el repositorio (`https://github.com/JavierAnd0/neiva-economic-lab`), utilizando exclusivamente cifras verificadas de `docs/modelos_econometricos_m1.md`, `docs/auditoria_profunda_smmlv_2026.md`, `web/src/data/oraculo_laboral_neiva_2025.json` y `web/src/data/choque_smmlv_2026.json`:

1. [guia_prueba_ciudadana.md](file:///Users/javier/neiva-economic-lab/docs/guia_prueba_ciudadana.md): protocolo cronometrado de 10 minutos en celular para 3 ciudadanos no técnicos de Neiva cubriendo **ambas pestañas** (búsqueda de perfil y puente al 2026 en Pestaña 1; fractura salarial vs. ingreso por hora, Neiva *outlier* en 6 ciudades, barra Kitagawa y etiqueta *"Sin potencia estadística suficiente"* en Pestaña 2), más ficha de captura rápida.
2. [resumen_ejecutivo_m1.md](file:///Users/javier/neiva-economic-lab/docs/resumen_ejecutivo_m1.md): documento ejecutivo compacto (≤ 2 páginas) para profesores de Economía/Estadística de la USCO y el equipo económico de la Cámara de Comercio del Huila integrando Oráculo 2025, los 4 hallazgos auditados de Ene–Sep 2026, limitaciones metodológicas explícitas, 3 preguntas de crítica técnica y dos mensajes listos para enviar (correo formal y WhatsApp/LinkedIn, ambos verificados con ≤ 110 palabras).
3. [feedback_externo.md](file:///Users/javier/neiva-economic-lab/docs/feedback_externo.md): bitácora estructurada con control de sesiones `C1–C3` y `E1–E3`, matriz rápida de comprensión para Pestaña 1 y Pestaña 2, registro maestro de hallazgos por severidad y reglas de cierre antes del manuscrito y de EMICRON (Módulo 2).
4. Bitácora actualizada en [ai_log.md](file:///Users/javier/neiva-economic-lab/docs/ai_log.md).

## 2. Cómo se hizo

- Se cruzaron directamente las cifras verificadas de los documentos técnicos y JSON versionados de v0.2, manteniendo consistencia con las reglas de rigor de `docs/SCOPE.md` (no causalidad, EE conglomerados por vivienda como cota inferior de varianza, disciplina `MDE 80%`).
- Se validó mediante script de Python que no quedara ningún placeholder `[PEGA_AQUI...]`, que la URL viva real estuviera presente en los tres archivos y que tanto el correo formal como el mensaje de WhatsApp/LinkedIn cumplieran estrictamente el límite de ≤ 110 palabras.
