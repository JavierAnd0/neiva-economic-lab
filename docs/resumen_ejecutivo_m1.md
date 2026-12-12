# Resumen Ejecutivo — Módulo 1: Mercado Laboral de Neiva (GEIH DANE 2025)

**Observatorio interactivo (v0.1 en vivo):** https://javierand0.github.io/neiva-economic-lab/  
**Repositorio reproducible (código, ETL y 23 pruebas):** https://github.com/JavierAnd0/neiva-economic-lab  
**Documento técnico completo:** `docs/modelos_econometricos_m1.md` y `docs/auditoria_anual_2025.md`

---

## 1. Propósito del proyecto

**Neiva Economic Lab** es una iniciativa independiente y de código abierto orientada a responder con rigor empírico una pregunta central: *¿qué factores estructurales explican las brechas de desempleo, informalidad e ingresos laborales en Neiva frente a cinco ciudades intermedias comparables (Ibagué, Armenia, Popayán, Villavicencio y Valledupar)?*

El Módulo 1 entrega una línea base reproducible sobre la **Gran Encuesta Integrada de Hogares (GEIH 2025, 12 meses)** del DANE y una herramienta pública anónima (*Oráculo Laboral*) que traduce estimaciones econométricas ponderadas a un formato comprensible para la ciudadanía sin sacrificar transparencia estadística.

---

## 2. Ficha técnica y diseño econométrico

- **Fuente:** Microdatos oficiales anonimizados GEIH DANE, 12 meses de 2025 (`2025_01` a `2025_12`, `817,550` registros nacionales; 0 inconsistencias de esquema entre enero y diciembre).
- **Muestra analítica:** Neiva (`AREA == '41'`): `9,702` personas en fuerza de trabajo (`FT`), `8,816` ocupados (`OCI`), `886` desocupados (`DSI`, tamaño efectivo de Kish `n_eff = 757.6`) en `7,772` viviendas únicas. Comparativo pooled de 6 ciudades: `60,341` personas en `FT`.
- **Ponderación e inferencia:** factor anual oficial `FEX_C18 / 12`. Regresiones logísticas ponderadas (cuasi-ML) con matriz de varianza sándwich exacta de Binder (1983) conglomerada por vivienda `(MES, DIRECTORIO)`. Regresión cuantílica ponderada (`p25`, `p50`, `p75`) sobre `ln(INGLABO)` (excluyendo `P6430 == 6`, transformación exacta `(exp(β) - 1) × 100`) con bootstrap conglomerado por vivienda (`B = 200`).
- **Validación:** 23 pruebas automatizadas (`unittest`) verificando unicidad de llaves, identidades contables `OCI + DSI == FT` y `FT + FFT == PET` en cada uno de los 12 meses, calibración agregada exacta en Neiva (`TD = 9.16%`, `Inf. DANE Proxy = 51.22%`) y ordenamiento estricto de cuantiles en los 64 perfiles.

---

## 3. Cinco hallazgos estructurales clave (Neiva Anual 2025)

1. **Desempleo general moderado, pero fuerte desajuste juvenil y de género técnico:**
   - Neiva registró una TD anual de **`9.16%`** (IC 95% `[8.54%, 9.79%]`, CVE `3.48%`), con **`19.41%`** en jóvenes `15–24` años.
   - Se detectó una interacción estadísticamente significativa en **`Mujer × Técnica/Tecnológica`** ($\hat{\beta} = +0.5679$, $z = +2.49$, $p = 0.0128$): la TD observada en mujeres técnicas/tecnólogas (`18.59%`) casi duplica la de sus pares hombres (`9.63%`). En el perfil `Mujer / 15-24 / Técnica/Tecnológica / No jefe`, la TD estructural asciende a **`37.0%`** (IC 95% `[30.7%, 43.8%]`).
2. **Informalidad superior a la mitad del empleo y peso relevante de contratos OPS:**
   - La informalidad en Neiva alcanza **`51.22%`** bajo el proxy DANE (`51.21%` por seguridad social estricta).
   - El **`4.94%`** del **total de ocupados (`OCI == 1`)** trabaja como cuenta propia por honorarios / prestación de servicios (`es_ops_independiente`: `P6430 == 4 & P6765 == 1`), concentrado en población universitaria/posgrado que cotiza PILA sin registro mercantil ni contabilidad formal.
3. **Penalidad salarial asimétrica de la informalidad y trampa bruto vs. neto en OPS:**
   - La mediana salarial mensual observada en Neiva fue exactamente **\$1.423.500** (`1,00 SMMLV` de 2025; media ponderada \$1.875.422).
   - Controlando por demografía y horas trabajadas (`ln(P6800)`), la informalidad se asocia con ingresos **`-23.2%`** menores en `p25`, **`-13.3%`** en `p50` y **`-11.0%`** en `p75`: el castigo salarial es más del doble en la cola baja que en la cola alta.
   - Los contratistas independientes OPS presentan un ingreso **bruto** condicional **`+32.1%`** superior en mediana (`+43.7%` en `p25`), pero sin prestaciones sociales ni aporte patronal a seguridad social.
4. **Posición condicional de Neiva frente a las 5 ciudades pares (Modelo 4, ref: Neiva):**

| Ciudad par (vs. Neiva) | TD anual obs. (%) | Brecha TD condicional (AME pp) | Informalidad DANE Proxy (%) | Brecha Inf. condicional (AME pp) | Brecha salario mediano `p50` (%) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **Neiva (41 — Ref.)** | **9.16%** | *Referencia* | **51.22%** | *Referencia* | *Referencia* |
| **Ibagué (73)** | 12.56% | **+3.23 pp** ($p < 0.001$) | 47.70% | -1.01 pp ($p = 0.20$) | -1.50% ($p = 0.19$) |
| **Armenia (63)** | 9.96% | +0.60 pp ($p = 0.19$) | 43.18% | **-7.69 pp** ($p < 0.001$) | **-2.99%** ($p = 0.003$) |
| **Popayán (19)** | 10.01% | **+1.12 pp** ($p = 0.017$) | 56.73% | **+9.38 pp** ($p < 0.001$) | **-16.65%** ($p < 0.001$) |
| **Villavicencio (50)** | 7.66% | **-1.94 pp** ($p < 0.001$) | 52.72% | -0.15 pp ($p = 0.84$) | +2.21% ($p = 0.053$) |
| **Valledupar (20)** | 9.68% | +0.43 pp ($p = 0.36$) | 64.16% | **+14.10 pp** ($p < 0.001$) | **-17.09%** ($p < 0.001$) |

5. **Transparencia nominal 2025 vs. 2026:** los ingresos se mantienen en pesos observados de 2025 junto con su múltiplo de SMMLV 2025 (`$1.423.500`), evitando indexarlos mecánicamente al alza del 23% de 2026 (`$1.750.905`) dado que ~51% del empleo local es informal y no ajusta por decreto.

---

## 4. Limitaciones metodológicas declaradas de frente

1. **No causalidad:** los modelos estiman asociaciones condicionales sobre cortes transversales repetidos (GEIH 2025), nunca efectos causales.
2. **Varianza muestral:** los microdatos públicos del DANE suprimen `SEGMENTO` (USM) y el estrato de diseño; por ello los EE conglomerados por vivienda `(MES, DIRECTORIO)` constituyen una **cota inferior de la varianza (estimación ligeramente optimista frente al diseño multietápico completo)**.
3. **Proxy de informalidad 2025:** las preguntas 46B y 47E (RUT y Personería Jurídica para independientes) no se publican en los microdatos anonimizados de 2025; la formalidad de independientes se aproxima por registro mercantil (`P3065`/`P3067`) o contabilidad (`P3066`/`P6775`).
4. **Espejo regional (`city_mirror`):** estimado mediante modelos pooled con **efectos fijos de ciudad** y pendientes demográficas comunes (sin interacciones `ciudad × perfil`), lo que supone desplazamientos paralelos entre ciudades en escala logit y log-salarial.

---

## 5. Preguntas para la revisión crítica (20–30 minutos)

Agradecemos especialmente tu crítica sobre estos cuatro puntos antes de redactar el manuscrito y abrir el Módulo 2 (EMICRON):
1. **Especificación y brechas locales:** ¿ves alguna omisión crítica en las covariables del Módulo 1 (por ejemplo, rama de actividad `RAMA2D_R4` o duración de búsqueda `P7250`) o hipótesis locales que expliquen la brecha `Mujer × Técnica/Tecnológica` en Neiva?
2. **Proxy de informalidad y OPS:** ¿te parece metodológicamente defendible presentar en paralelo `Informal DANE Proxy`, `Informal Seguridad Social` y el peso de `OPS` sobre ocupados (`OCI == 1`)?
3. **Comparativo regional:** ¿resulta útil mantener efectos fijos de ciudad para el Espejo Regional o recomendarías estimar modelos separados por ciudad en la v0.2?
4. **Prioridad de la siguiente fase:** para el debate económico del Huila en 2026, ¿qué aporta más valor inmediato: incorporar **GEIH 2026** (efecto del SMMLV +23%) o cruzar con **EMICRON 2025** (productividad y digitalización de micronegocios)?

---

## 6. Plantilla corta de invitación (correo o WhatsApp)

> Hola [Nombre], estoy desarrollando un observatorio abierto y reproducible sobre el mercado laboral de Neiva con microdatos oficiales de la GEIH 2025 del DANE (12 meses), comparando Neiva frente a Ibagué, Armenia, Popayán, Villavicencio y Valledupar.  
> Ya tenemos en vivo la primera versión interactiva (https://javierand0.github.io/neiva-economic-lab/) y el código completo en GitHub (https://github.com/JavierAnd0/neiva-economic-lab).  
> Te comparto este resumen ejecutivo de 2 páginas. ¿Tendrías 20–30 minutos esta semana o la próxima para recibir tu crítica metodológica honesta antes de pasar a la fase de manuscrito y micronegocios (EMICRON)?
