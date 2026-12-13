# Resumen Ejecutivo v0.2 — Mercado Laboral de Neiva (GEIH 2025 y Choque SMMLV 2026)

**Observatorio en vivo (v0.2):** https://javierand0.github.io/neiva-economic-lab/  
**Acceso directo Pestaña 2 (Vista técnica):** https://javierand0.github.io/neiva-economic-lab/?tab=smmlv2026&vista=tecnica  
**Repositorio reproducible (ETL, modelos y 37 pruebas):** https://github.com/JavierAnd0/neiva-economic-lab  
**Documentos técnicos base:** `docs/modelos_econometricos_m1.md` y `docs/auditoria_profunda_smmlv_2026.md`

---

## 1. Propósito y arquitectura reproducible

**Neiva Economic Lab** es un observatorio abierto e independiente que analiza las brechas estructurales del mercado laboral de Neiva (`AREA == '41'`) frente a cinco ciudades intermedias pares (Ibagué, Armenia, Popayán, Villavicencio y Valledupar) usando exclusivamente microdatos oficiales anonimizados de la **GEIH del DANE**. La versión **v0.2** integra dos módulos en una interfaz estática sin microdatos personales, con cambio entre *Vista ciudadana* y *Vista técnica* y **37 pruebas automatizadas** (`unittest`):

- **Pestaña 1 — Oráculo Laboral 2025 (línea base anual, 12 meses, `FEX_C18 / 12`):** `817.550` registros nacionales; en Neiva `9.702` en fuerza de trabajo (`FT`), `8.816` ocupados (`OCI`), `886` desocupados (`DSI`, `n_eff = 757,6`) en `7.772` viviendas. Logit ponderado con varianza sándwich de Binder (1983) conglomerada por `(MES, DIRECTORIO)` y regresión cuantílica ponderada (`p25`, `p50`, `p75`) sobre `ln(INGLABO)` con bootstrap conglomerado (`B = 200`) y transformación exacta `(exp(β) - 1) × 100`.
- **Pestaña 2 — Choque SMMLV 2026 (auditoría `Ene–Sep 2025 vs. 2026`, 9 meses consecutivos, `FEX_C18 / 9`):** `600.275` registros nacionales en 2026 (`Q1`, `Q2` y `Q3` completos), **0 discrepancias de esquema** y paridad exacta `77/77` columnas frente a 2025. Evalúa el alza legal del salario mínimo de **\$1.423.500 a \$1.750.905 (+23,0% nominal)**.

---

## 2. Línea base estructural: Oráculo Laboral 2025 (Neiva)

- **Desempleo e interacción de género técnico:** TD anual de **`9,16%`** (IC 95% `[8,54%, 9,79%]`), juvenil (`15–24`) de **`19,41%`** e interacción significativa en **`Mujer × Técnica/Tecnológica`** ($\hat{\beta} = +0,5679$, $p = 0,0128$; TD observada `18,59%` vs. `9,63%` en hombres técnicos).
- **Informalidad y contratos OPS:** informalidad de **`51,22%`** (Proxy DANE; `51,21%` en Seguridad Social); **`4,94%`** del **total de ocupados (`OCI == 1`)** trabaja por honorarios/OPS (`P6430 == 4 & P6765 == 1`).
- **Penalidad salarial asimétrica y trampa OPS:** mediana mensual de **\$1.423.500** (`1,00 SMMLV 2025`; media \$1.875.422). Controlando por demografía y `ln(P6800)`, la informalidad penaliza **`-23,2%`** en `p25`, **`-13,3%`** en `p50` y **`-11,0%`** en `p75`; los OPS facturan **`+32,1%`** más en mediana bruta (`+43,7%` en `p25`) pero asumen toda la PILA sin prestaciones.
- **Espejo regional 2025 (Modelo 4, ref. Neiva):** frente a Neiva, Villavicencio tiene menor TD condicional (`-1,94 pp`, $p < 0,001$), Ibagué mayor TD (`+3,23 pp`, $p < 0,001$), Armenia menor informalidad (`-7,69 pp`, $p < 0,001$), mientras Popayán (`+9,38 pp` inf., `-16,65%` p50) y Valledupar (`+14,10 pp` inf., `-17,09%` p50) muestran mayor precariedad.

---

## 3. Cuatro hallazgos auditados del Choque SMMLV 2026 (Ene–Sep 2025 vs. 2026)

1. **Descomposición Kitagawa (Privado no-OPS vs. Público/Educación/Salud/OPS):** en Neiva la TD se mantuvo estable (`9,46% → 9,19%`, `-0,27 pp`, $p = 0,6021$), pero la informalidad DANE Proxy cayó **`-4,37 pp`** (`51,19% → 46,82%`, $p < 0,0001$). La caída **sí se sostiene** en el sector estrictamente privado no-OPS (**`-2,94 pp`**, EE = `1,13`, $p = 0,0097$; en Seguridad Social **`-3,57 pp`**, $p = 0,0016$). Por descomposición exacta de Kitagawa, **`52,8%`** (`-2,31 pp`) corresponde a formalización *dentro* del sector privado no-OPS, **`35,3%`** (`-1,54 pp`) a recomposición hacia Público + Educación + Salud + OPS (`+26,1%` en ocupados, peso `19,8% → 23,2%`) y **`11,9%`** (`-0,52 pp`) a formalización intra-público/OPS.
2. **Prueba de composición en independientes informales (`-16,7%` mensual):** mientras los asalariados formales absorbieron el **`+23,2%`** (\$1.623.500 → \$2.000.000, traspaso `101%`) y los asalariados informales solo **`+7,7%`** (\$1.300.000 → \$1.400.000), los independientes/patronos informales cayeron **`-16,7%`** en mediana mensual (\$1.200.000 → \$1.000.000). Al auditar el ingreso por hora (`INGLABO / (P6800 × 4,33)`), la caída mediana fue solo **`-4,8%`** (\$6.928 → \$6.598/h, $p = 0,0489$): saltaron las jornadas cortas `< 20 h/sem` (`+3,56 pp`, $p < 0,0001$), los mayores `55+` (`+5,38 pp`, $p < 0,0001$) y cayó Construcción (`-5,45 pp`, $p < 0,0001$). En `QuantReg p50` agrupada (`n = 4.655`, `3.908` viviendas-año, bootstrap `B = 200`), `anio_2026` se atenúa de **`-16,7%`** ($p = 0,0061$) sin controles a **`-4,6%`** ($p = 0,0398$) con `P6800` + controles y a **`-2,0%`** ($p = 0,3192$) con `ln(P6800)` + controles.
3. **Neiva, único *outlier* negativo entre 6 ciudades intermedias:**

| Ciudad (`Ene–Sep` 25 → 26) | Δ TD (p) | Δ Inf. DANE (p) | Asal. Formal p50 | Asal. Informal p50 | Indep. Informal p50 (p) | Informales `< 0,95 SMMLV` (p) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Neiva (41)** | -0,27 pp (0,602) | **-4,37 pp** (<0,001) | **+23,2%** | +7,7% | **-16,7%** (0,012) | **+12,29 pp** (<0,001) |
| Ibagué (73) | -1,25 pp (0,050) | -2,24 pp (0,048) | +23,2% | +18,5% | +28,0% (<0,001) | +2,25 pp (0,148) |
| Armenia (63) | +0,62 pp (0,250) | -2,51 pp (0,009) | +33,3% | +11,4% | +11,1% (0,001) | +3,44 pp (0,009) |
| Popayán (19) | -0,72 pp (0,166) | -5,48 pp (<0,001) | +25,0% | +20,0% | +38,9% (<0,001) | -1,21 pp (0,273) |
| Villavicencio (50) | -0,01 pp (0,989) | -0,31 pp (0,734) | +23,2% | +15,4% | +20,0% (<0,001) | +1,52 pp (0,208) |
| Valledupar (20) | +0,15 pp (0,784) | -3,78 pp (<0,001) | +17,6% | +20,0% | +25,0% (<0,001) | -0,34 pp (0,760) |

4. **Disciplina de potencia estadística (`Mujer × Técnica/Tecnológica`):** en el total del segmento (`n_FT = 532`, `n_eff DSI = 54,7`), la caída de TD (**`-8,46 pp`**, IC 95% `[-13,45, -3,46] pp`, $p = 0,0009$, `MDE 80% = 7,13 pp`) es estadísticamente robusta. En contraste, el aparente aumento en informalidad (`+5,54 pp`, $p = 0,1047$) y toda la subcelda **jóvenes 15–24** (`n_FT = 74`, `n_eff DSI = 10,8`, TD `-7,73 pp`, $p = 0,2572$, `MDE 80% = 19,11 pp`) se etiquetan explícitamente como **"Sin potencia estadística suficiente"** para evitar sobreinterpretación.

---

## 4. Limitaciones metodológicas explícitas

1. **No causalidad:** los resultados son asociaciones y descomposiciones sobre cortes transversales repetidos de la GEIH, no identificación causal del decreto del SMMLV 2026.
2. **Varianza muestral:** al suprimirse `SEGMENTO` (USM) y el estrato de diseño en los microdatos públicos, los EE conglomerados por `(MES, DIRECTORIO)` y `(ANIO, MES, DIRECTORIO)` constituyen una **cota inferior de la varianza (estimación ligeramente optimista frente al diseño multietápico completo)**.
3. **Proxy de informalidad y precios:** en microdatos públicos faltan las preguntas 46B/47E (RUT y Personería Jurídica para independientes), por lo que se aproxima mediante registro mercantil (`P3065`/`P3067`) o contabilidad (`P3066`/`P6775`); además, los ingresos 2025–2026 se reportan en pesos corrientes (descontar IPC positivo haría la pérdida real informal aún mayor).
4. **Espejo regional 2025 (`city_mirror`):** usa efectos fijos de ciudad sin interacciones `ciudad × perfil` (desplazamientos paralelos en escala logit/log-salarial).

---

## 5. Tres preguntas de crítica técnica (sesión de 20–30 minutos)

1. **Mecanismo local del *outlier* de Neiva:** ¿qué factores coyunturales del Huila en 2026 (caída de Construcción `-5,45 pp`, dinámica de micronegocios o ciclo de contratación pública) explicarían que Neiva sea la única de las 6 ciudades con caída nominal en independientes informales (`-16,7%`) y salto de `+12,29 pp` en `< 0,95 SMMLV`?
2. **Robustez econométrica (Kitagawa + QuantReg):** ¿consideras defendible la partición `Público/Educ./Salud/OPS vs. Privado no-OPS` y reportar juntas las especificaciones `P6800` lineal (`-4,6%`, $p = 0,0398$) y `ln(P6800)` (`-2,0%`, $p = 0,3192$) para mostrar la sensibilidad a la forma funcional de las horas?
3. **Cierre del manuscrito y puente a EMICRON (Módulo 2):** ¿qué validación adicional exigirías antes de someter el manuscrito del Módulo 1, y qué hipótesis concreta deberíamos priorizar al cruzar con **EMICRON** (productividad, registro mercantil y absorción formal en micronegocios de Neiva)?

---

## 6. Dos mensajes listos para enviar (≤ 110 palabras cada uno)

### A. Correo formal (profesores USCO / dirección económica Cámara de Comercio)
> **Asunto:** Revisión metodológica (20 min) — Observatorio abierto del mercado laboral de Neiva (GEIH 2025–2026)
>
> Estimado(a) [Nombre]:
>
> Estoy desarrollando **Neiva Economic Lab**, un observatorio abierto y reproducible sobre el mercado laboral de Neiva con microdatos oficiales de la GEIH del DANE (2025 completo y Ene–Sep 2026 frente a 5 ciudades pares). Ya está en vivo la versión v0.2 (https://javierand0.github.io/neiva-economic-lab/) con código y 37 pruebas en GitHub (https://github.com/JavierAnd0/neiva-economic-lab).
>
> Adjunto un resumen ejecutivo de 2 páginas sobre el Oráculo 2025 y la auditoría del choque SMMLV 2026. ¿Tendría 20–30 minutos esta semana para recibir su crítica técnica antes del manuscrito y de EMICRON?
>
> Cordial saludo, [Tu Nombre].

### B. Mensaje corto para WhatsApp o LinkedIn
> Hola [Nombre], estoy construyendo un observatorio abierto del mercado laboral de Neiva con microdatos oficiales GEIH del DANE (2025 y Ene–Sep 2026 frente a 5 ciudades pares). Ya publicamos la v0.2 interactiva (https://javierand0.github.io/neiva-economic-lab/), incluyendo la auditoría del alza +23% del salario mínimo y código reproducible en GitHub (https://github.com/JavierAnd0/neiva-economic-lab). Te comparto este resumen técnico de 2 páginas: Neiva resultó ser el único outlier entre 6 ciudades en independientes informales. ¿Tendrías 20 minutos esta semana para darme tu crítica honesta antes de pasar al manuscrito y a EMICRON?
