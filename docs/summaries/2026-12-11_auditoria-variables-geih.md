# Resumen de tarea — Auditoría de variables GEIH 2025-12

**Fecha:** 2026-12-11  
**Alcance:** Auditoría en modo solo lectura de los microdatos GEIH DANE (diciembre 2025), el diccionario oficial `DSO-GEIH-DDT-001` y la documentación DDI para los 4 ejes solicitados.

---

## 1. Qué se hizo

### Entregables creados / actualizados
- **[audit_variables_geih.py](file:///Users/javier/neiva-economic-lab/src/etl/audit_variables_geih.py)**: script reproducible en Polars (modo solo lectura) que cruza `docs/Diccionario_de_datos_-_GEIH_2025.xlsx` con los 8 CSV de `data/raw/geih/2025_12/` para auditar los 4 puntos.
- **[geih_variable_map.md](file:///Users/javier/neiva-economic-lab/docs/geih_variable_map.md)**: mapa técnico de variables con tablas de categorías válidas, cobertura empírica (Nacional y Neiva `AREA == "41"`), discrepancias detectadas entre Excel/PDF/CSV, reglas de limpieza para `INGLABO` y estrategia de inferencia muestral.
- **[ai_log.md](file:///Users/javier/neiva-economic-lab/docs/ai_log.md)**: registro de la auditoría de variables en la bitácora del proyecto.

### Resultados clave
1. **Simulador Laboral:**
   - Verificadas las variables exactas en `Características generales` (`P3271`, `P6040`, `P3042`, `P3042S1`, `P3042S2`, `P3043`, `P6050`), `Ocupados` (`P6800`, `P6850`, `P7040`, `P7045`) y `No ocupados` (`P7250`, `P7430`, `P7440S1`, `P7440S2`, `P7450`, `P7350`, `P7360`).
   - Confirmado que `DSCY` **no existe**; la distinción cesante vs. aspirante se obtiene con `P7430` dentro de `DSI == 1` (0% nulos; en Neiva `n=56`: 47 cesantes / 85.4% y 9 aspirantes / 14.6%).
   - Discrepancias documentadas: `P6050` tiene 13 categorías (`1..13`) en Excel/CSV vs. 9 en el PDF; `P7250` incluye el código especial `998` (5 casos a nivel nacional); `P7440` viene 100% nula; `P7350` trae `8` para "Otro" en CSV vs. `9` en Excel.
2. **Informalidad oficial DANE (post-2022):**
   - Las variables de salud (`P6090`, `P6100`, `P6110`) están en `Características generales` y deben cruzarse con `Ocupados` (`P6920`, `P6930`, `P6940`, `P6990`, `P9450`, `P6430` `1..8`, `P3069` `1..10`) mediante `(DIRECTORIO, SECUENCIA_P, ORDEN)`.
   - Inventariadas las columnas de registro/contabilidad presentes en 2025: asalariados (`P3045S1`–`S3`, `P3046`), independientes sin negocio (`P3065`, `P3066`) e independientes con negocio `P6765 == 7` (`P3067`, `P3067S1`, `P3067S2`, `P6775`, `P3068` con código `3=NS/NI`).
   - **Omisión crítica en 2025:** las preguntas de RUT y Personería Jurídica para independientes (46B y 47E del PDF p. 12) **no están presentes** en los microdatos anonimizados de 2025.
   - Chequeo de sanidad (salud cotizante + pensión/pensionado): 48.13% de ocupados en Neiva no cumple ambos criterios (55.17% Nacional).
3. **Auditoría de `INGLABO` en Neiva (`AREA == "41"`, `n=753`):**
   - 750 positivos (99.60%; mediana \$1,423,500; media ponderada \$2,080,213), **0 ceros** y **3 nulos** (0.40%).
   - De los 3 nulos: **2** son trabajadores familiares sin remuneración (`P6430 == 6`, estructuralmente sin ingreso) y solo **1** (`P6430 == 5`, patrón/empleador con `P6500` y `P6750` nulos) es no-respuesta real (0.13%).
4. **Diseño muestral:**
   - Presentes en los 8 CSV: `PERIODO`, `MES`, `PER`, `DIRECTORIO` (630 viviendas en Neiva), `SECUENCIA_P` (631 hogares), `ORDEN`, `HOGAR`, `REGIS`, `AREA`, `CLASE`, `DPTO`, `FEX_C18` (y `P4030S1A1` tarifa eléctrica en `hog`, que **no** es estrato muestral).
   - Confirmada la supresión por anonimización (PDF p. 25) de `SEGMENTO` (USM), `ESTRATO` de diseño, `UPM`, `MANZANA`, `BARRIO`, `MUNICIPIO` y réplicas.
   - Métricas Kish en Neiva: `DEFF_w ≈ 1.12–1.15`; `n_eff` de desocupados (`DSI`) es solo `48.8` (`n=56`), lo que respalda operar el simulador con **trimestre móvil** y errores estándar conglomerados por `DIRECTORIO` (cota inferior conservadora).

---

## 2. Cómo se hizo

- **Lectura del diccionario sin dependencias externas:** se implementó un parser en `stdlib` (`zipfile` + `xml.etree.ElementTree`) sobre `xl/sharedStrings.xml` y `xl/worksheets/sheet1.xml` de `Diccionario_de_datos_-_GEIH_2025.xlsx` (511 variables extraídas), evitando instalar `openpyxl`.
- **Carga robusta de CSV crudos:** normalización de nombres de archivo (espacios `\xa0` y acentos), detección automática de codificación (`utf-8` vs. `cp1252`) con decodificación en memoria y `schema_overrides` para preservar códigos geográficos y CIIU/CIUO como `pl.String`.
- **Validaciones ejecutadas:**
  - Ejecución limpia de `.venv/bin/python src/etl/audit_variables_geih.py` (código de salida `0`), verificando cobertura, valores únicos, códigos especiales, cruces `INGLABO × P6430` y métricas de Kish.
  - Verificación de `git status -uall --short` para confirmar que `data/raw/geih/` permanece intacto y excluido del repositorio.
