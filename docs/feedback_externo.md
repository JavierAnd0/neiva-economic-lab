# Bitácora de Feedback Externo — Neiva Economic Lab (v0.2)

**URL evaluada (v0.2 en vivo):** https://javierand0.github.io/neiva-economic-lab/  
**Pestaña 2 directa (Choque SMMLV 2026):** https://javierand0.github.io/neiva-economic-lab/?tab=smmlv2026&vista=ciudadana  
**Repositorio:** https://github.com/JavierAnd0/neiva-economic-lab  
**Objetivo:** Registrar sistemáticamente los hallazgos de las **3 pruebas ciudadanas en celular** (`docs/guia_prueba_ciudadana.md`) y del **filtro experto** (USCO y Cámara de Comercio del Huila, `docs/resumen_ejecutivo_m1.md`) antes de cerrar el manuscrito del Módulo 1 y arrancar **EMICRON (Módulo 2)**.

---

## 1. Control de sesiones realizadas

### A. Pruebas ciudadanas (meta: 3 personas no técnicas en celular, 10 min c/u, Pestañas 1 y 2)
| Código | Fecha | Perfil del participante | Dispositivo | Pestañas probadas | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `C1` | *(pendiente)* | Joven (18–26 años) | *(Android / iOS)* | P1 + P2 | Pendiente |
| `C2` | *(pendiente)* | Independiente / informal (28–48 años) | *(Android / iOS)* | P1 + P2 | Pendiente |
| `C3` | *(pendiente)* | Adulto 45+ / jefe(a) de hogar | *(Android / iOS)* | P1 + P2 | Pendiente |

### B. Filtro experto (meta: 2–3 pares de USCO y Cámara de Comercio del Huila, 20–30 min c/u)
| Código | Fecha | Institución / Rol | Enfoque de la revisión | Estado |
| :--- | :--- | :--- | :--- | :--- |
| `E1` | *(pendiente)* | Universidad Surcolombiana (USCO) — Economía / Estadística | Econometría (Kitagawa, QuantReg, potencia MDE) | Pendiente |
| `E2` | *(pendiente)* | Cámara de Comercio del Huila — Estudios Económicos | Coyuntura Huila (*outlier* informal, Construcción, EMICRON) | Pendiente |
| `E3` | *(pendiente)* | *(Opcional — par externo)* | Periodismo de datos / política pública | Pendiente |

---

## 2. Matriz rápida de comprensión ciudadana (resumen C1–C3)

| Dimensión evaluada | `C1` | `C2` | `C3` | Acción requerida |
| :--- | :---: | :---: | :---: | :--- |
| **P1:** Entiende "X de cada 100" como promedio del mercado (no predicción individual) | — | — | — | — |
| **P1:** Entiende denominador de OPS (sobre total ocupados `OCI == 1`) | — | — | — | — |
| **P1 → P2:** Encuentra y usa el enlace `"Ver qué pasó realmente en Ene–Sep 2026 →"` | — | — | — | — |
| **P2 (Bloque 1):** Distingue `-16,7%` mensual vs. `-4,8%` por hora / composición | — | — | — | — |
| **P2 (Bloque 2):** Entiende por qué Neiva es *outlier* frente a las 5 ciudades pares | — | — | — | — |
| **P2 (Bloque 3):** Entiende la barra Kitagawa (`52,8%` privada vs. `35,3%` Estado/OPS) | — | — | — | — |
| **P2 (Bloque 4):** Entiende `"Sin potencia estadística suficiente"` en Mujer × Técnica | — | — | — | — |
| **UX móvil:** Cero fricciones de lectura/zoom en celular vertical (`390px`) | — | — | — | — |

---

## 3. Registro maestro de hallazgos y decisiones

> **Escala de severidad:** `Alta` (induce lectura causal falsa, error de interpretación o fallo metodológico; corregir antes de difundir/publicar manuscrito) · `Media` (fricción de claridad o mejora econométrica relevante para v0.2.1 / manuscrito) · `Baja` (ajuste estético o sugerencia menor).

| ID | Fecha | Fuente (`C1..E3`) | Pestaña / Bloque | Categoría | Observación literal / crítica técnica | Severidad | Decisión / Acción | Destino (`v0.2.1` / `Manuscrito` / `EMICRON`) | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `FB-01` | — | — | *(P1 / P2-B1..B4 / Modal)* | *(Claridad / UX / Econometría / Coyuntura)* | *(Anotar cita textual o crítica exacta)* | — | — | — | Pendiente |

---

## 4. Reglas de cierre antes del manuscrito final y de EMICRON (Módulo 2)

1. **Cero hallazgos de severidad `Alta` abiertos:** ninguna frase o gráfico en Pestaña 1 ni Pestaña 2 debe inducir causalidad falsa sobre el SMMLV 2026, confusión entre caída mensual (`-16,7%`) y pago por hora (`-4,8%`), ni sobreinterpretación de celdas sin potencia (`Mujer × Técnica` 15–24 o informalidad).
2. **Trazabilidad de crítica experta:** cada observación de USCO / Cámara de Comercio del Huila queda resuelta o respondida explícitamente en `docs/modelos_econometricos_m1.md`, `docs/auditoria_profunda_smmlv_2026.md` y `MethodologyModal.tsx`.
3. **Hipótesis priorizadas para EMICRON (Módulo 2):** registrar aquí las preguntas concretas surgidas del filtro experto para investigar por qué el tejido de micronegocios de Neiva absorbe tan poco empleo formal y por qué los independientes informales locales se comportaron como *outlier* en 2026.
