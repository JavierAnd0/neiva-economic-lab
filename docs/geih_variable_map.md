# Mapa de Variables GEIH DANE 2025 — Auditoría Técnica (Neiva, Dic 2025)

**Fuentes verificadas (modo solo lectura):**
- Diccionario oficial Excel: `docs/Diccionario_de_datos_-_GEIH_2025.xlsx` (`DSO-GEIH-DDT-001`, v1, 511 variables).
- Documentación metodológica DDI: `docs/ddi-documentation-spanish-853.pdf` (`DANE-DIMPE-GEIH-2025`, 469 pp.).
- Microdatos crudos: `data/raw/geih/2025_12/*.CSV` (8 módulos, delimitador `;`, codificaciones mixtas `utf-8` y `cp1252`, espacios no separables `\xa0` en 3 nombres de archivo).
- Script reproducible de auditoría: `src/etl/audit_variables_geih.py`.

**Llaves de cruce exactas entre módulos de personas:** `(DIRECTORIO, SECUENCIA_P, ORDEN)` (100% únicas, 0 huérfanos).  
**Filtro exclusivo de Neiva (cabecera / área metropolitana):** `AREA == "41"` (no confundir con `DPTO == "41"`, que incluye todo el Huila). En diciembre 2025: `PT n=1,679` (`352,639.0`), `PET n=1,350` (`271,729.0`), `FT n=809` (`165,451.2`), `OCI n=753` (`154,166.0`), `DSI n=56` (`11,285.2`).

---

## 1. Variables del Simulador Laboral

### 1.1 Inventario consolidado

| Concepto | Variable | Módulo CSV | Tipo / Rango observado (Nac / Neiva) | Nulos Neiva | Notas clave y reglas de limpieza |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Sexo al nacer | `P3271` | Características generales (`cg`) | `Int64` `{1, 2}` | 0 (0.0%) | `1=Masculino`, `2=Femenino`. |
| Edad (años cumplidos) | `P6040` | Características generales (`cg`) | `Int64` `0..106` / `0..95` | 0 (0.0%) | Continua; sin códigos especiales en Neiva. |
| Mayor nivel educativo | `P3042` | Características generales (`cg`) | `Int64` `1..13` / `1..6, 8..12` | 34 (2.0%) | Nulos corresponden a menores sin pregunta educativa; `99=NS/NI`. |
| Grado / semestre aprobado | `P3042S1` | Características generales (`cg`) | `Int64` `0..18` / `0..10` | 34 (2.0%) | Complemento de `P3042` (año/grado/semestre). |
| Campo educativo | `P3042S2` | Características generales (`cg`) | `Int64` `11..2198` / `111..2198` | 1,239 (73.8%) | Aplica a educación técnica/tecnológica/superior. |
| Título o diploma | `P3043` | Características generales (`cg`) | `Int64` `1..10, 99` / `1..3, 5..9` | 758 (45.1%) | Solo se pregunta cuando `P3042 > 4` (media o superior). |
| Parentesco con jefe | `P6050` | Características generales (`cg`) | `Int64` `1..13` / `1..10, 13` | 0 (0.0%) | **Discrepancia**: 13 categorías en Excel/CSV vs. 9 en PDF DDI. |
| Horas normales/semana (principal) | `P6800` | Ocupados (`oc`) | `Int64` `1..130` / `8..84` | 0 (0.0%) | Referencia estándar para jornada laboral habitual. |
| Horas efectivas semana pasada | `P6850` | Ocupados (`oc`) | `Int64` `0..130` / `0..84` | 0 (0.0%) | Puede ser `0` (ausencia temporal con vínculo laboral). |
| Tuvo segundo trabajo | `P7040` | Ocupados (`oc`) | `Int64` `{1, 2}` | 0 (0.0%) | `1=Sí`, `2=No`. |
| Horas segundo trabajo | `P7045` | Ocupados (`oc`) | `Int64` `0..64` / `12..25` | 747 (99.2%) | Solo para `P7040 == 1` (`n=6` en Neiva, `810` Nacional). |
| Semanas buscando empleo | `P7250` | No ocupados (`no`) | `Int64` `1..998` / `2..208` | 0 en `DSI==1` | **Alerta**: en Nacional hay 5 registros con `998` (NS/NI); filtrar `>=998`. Mediana Neiva `DSI==1`: `8.0` semanas. |
| Cesante vs. Aspirante | `P7430` | No ocupados (`no`) | `Int64` `{1, 2}` | 0 (0.0%) | **`DSCY` NO existe** en CSV ni Excel. Usar `P7430` dentro de `DSI == 1`. |
| Tiempo desde último trabajo | `P7440S1` / `P7440S2` | No ocupados (`no`) | Meses (`0..942`) / Semanas (`0..5`) | 309 (51.8%) | `P7440` está 100% nula en el CSV; usar `P7440S1` (meses) y `P7440S2` (semanas) para `P7430 == 1`. |
| Motivo salida último trabajo | `P7450` | No ocupados (`no`) | `Int64` `1..9` | 309 (51.8%) | Aplica a quienes trabajaron antes (`P7430 == 1`). |
| Posición / tamaño último trabajo | `P7350` / `P7360` | No ocupados (`no`) | `1..8` / `1..10` | 309 (51.8%) | **Discrepancia en `P7350`**: Excel documenta `9=Otro`, pero el CSV trae código `8`. |

### 1.2 Tablas de categorías válidas (verificadas contra `DSO-GEIH-DDT-001`)

- **`P3271` (Sexo al nacer):** `1` Masculino | `2` Femenino.
- **`P3042` (Mayor nivel educativo alcanzado):**
  `1` Ninguno | `2` Preescolar | `3` Básica primaria (1º–5º) | `4` Básica secundaria (6º–9º) | `5` Media académica (bachillerato clásico) | `6` Media técnica (bachillerato técnico) | `7` Normalista | `8` Técnica profesional | `9` Tecnológica | `10` Universitaria | `11` Especialización | `12` Maestría | `13` Doctorado | `99` No sabe, no informa.
- **`P3043` (Título o diploma recibido, si `P3042 > 4`):**
  `1` Ninguno | `2` Media académica | `3` Media técnica | `4` Normalista | `5` Técnica profesional | `6` Tecnológica | `7` Universitaria | `8` Especialización | `9` Maestría | `10` Doctorado | `99` No sabe, no informa.
- **`P6050` (Parentesco con el jefe o jefa del hogar — 13 categorías en 2025):**
  `1` Jefe(a) del hogar | `2` Pareja, esposo(a), cónyuge, compañero(a) | `3` Hijo(a), hijastro(a) | `4` Padre o madre | `5` Suegro(a) | `6` Hermano(a) o hermanastro(a) | `7` Yerno o nuera | `8` Nieto(a) | `9` Otro pariente | `10` Empleado(a) del servicio doméstico y sus parientes | `11` Pensionista | `12` Trabajador | `13` Otro no pariente.
- **`P7430` (Distinción Cesante vs. Aspirante en `No ocupados.CSV`):**
  *Pregunta:* ¿Ha trabajado alguna vez por lo menos durante dos semanas consecutivas?
  - `1 = Sí` → **Cesante** (desocupado con experiencia laboral previa, cuando `DSI == 1`).
  - `2 = No` → **Aspirante** (desocupado que busca trabajo por primera vez, cuando `DSI == 1`).
  - **Validación empírica (`DSI == 1`, 0 nulos):**
    - **Nacional (`n=3,147`):** Cesantes `n=2,635` (`1,773,522.4` ponderados, 84.5%) | Aspirantes `n=512` (`326,330.8`, 15.5%).
    - **Neiva (`n=56`):** Cesantes `n=47` (`9,633.9` ponderados, 85.4%) | Aspirantes `n=9` (`1,651.3`, 14.6%).
  - Confirmación explícita: `DSCY` no existe en ninguno de los 8 CSV ni en `DSO-GEIH-DDT-001`.
- **`P7450` (Motivo salida último trabajo):**
  `1` Por despido | `2` Para dedicarse a estudiar | `3` Responsabilidades familiares | `4` Enfermedad o accidente | `5` Jubilación o retiro | `6` Condiciones de trabajo insatisfactorias | `7` Cierre o dificultades de la empresa | `8` Trabajo temporal terminado | `9` Otra.

---

## 2. Informalidad Oficial DANE (Metodología Vigente Post-2022)

La metodología vigente del DANE (adoptada desde 2022, alineada con la 17ª/19ª CIET de la OIT) combina criterios de **unidad económica** (sector informal: registro mercantil / contabilidad / personería jurídica para independientes y empleadores) y **puesto de trabajo** (empleo informal: cotización a salud y pensión para asalariados, y clasificación directa de trabajadores familiares sin remuneración).

### 2.1 Variables disponibles en los microdatos 2025

#### A. Seguridad social en salud (¡Atención: están en `Características generales`, NO en `Ocupados.CSV`!)

| Variable | Módulo | Descripción (`DSO-GEIH-DDT-001`) | Categorías válidas |
| :--- | :--- | :--- | :--- |
| `P6090` | `cg` | Afiliado/cotizante/beneficiario a salud (EPS) | `1` Sí \| `2` No \| `9` NS/NI |
| `P6100` | `cg` | Régimen de salud | `1` Contributivo (EPS) \| `2` Especial (FFMM, Ecopetrol, univ. públicas) \| `3` Subsidiado (EPS-S) \| `9` NS/NI |
| `P6110` | `cg` | Quién paga mensualmente la afiliación | `1` Paga una parte y otra la empresa \| `2` Descuentan de pensión \| `3` Paga la totalidad \| `4` Paga completamente la empresa \| `5` No paga, es beneficiario \| `9` NS/NI |
| `P6120` | `cg` | Monto pagado/descontado mensualmente | Numérica (`98`, `99` especiales en Nacional) |
| `P6915` | `oc` | Cómo cubriría costos médicos si enferma | `1..12` (secundaria; `1` cotizante contributivo, `2` subsidiado, `3` beneficiario, ...) |

> **Regla de cruce obligatoria:** Para evaluar formalidad en salud de los ocupados se debe unir `Ocupados.CSV` con `Características generales...CSV` mediante `(DIRECTORIO, SECUENCIA_P, ORDEN)`. Un ocupado es **cotizante en salud** cuando `P6090 == 1`, `P6100 ∈ {1, 2}` y `P6110 ∈ {1, 2, 3, 4}` (excluyendo beneficiarios `P6110 == 5`).

#### B. Pensión, riesgos laborales y prestaciones (`Ocupados.CSV`)

| Variable | Descripción (`DSO-GEIH-DDT-001`) | Categorías válidas | Nulos (Nac / Neiva) |
| :--- | :--- | :--- | :--- |
| `P6920` | Cotiza actualmente a fondo de pensiones | `1` Sí \| `2` No \| `3` Ya es pensionado | 0% / 0% |
| `P6930` | Tipo de fondo al que cotiza | `1` Privado \| `2` Colpensiones \| `3` Regímenes especiales \| `4` Subsidiado (Prosperar, etc.) | 58.2% / 51.3% (`P6920==1`) |
| `P6940` | Quién paga la afiliación a pensión | `1` Parte trabajador y parte empresa \| `2` Totalidad trabajador \| `3` Totalidad empresa \| `4` No paga | 58.2% / 51.3% (`P6920==1`) |
| `P6990` | Afiliado a ARL | `1` Sí \| `2` No \| `9` NS/NI | 0% / 0% |
| `P9450` | Afiliado a caja de compensación familiar | `1` Sí \| `2` No \| `9` NS/NI | 0% / 0% |
| `P6424S1` | Derecho a vacaciones con sueldo | `1` Sí \| `2` No | 39.3% / 41.4% (con contrato) |
| `P6424S2` | Derecho a prima de navidad | `1` Sí \| `2` No | 39.3% / 41.4% |
| `P6424S3` | Derecho a cesantías | `1` Sí \| `2` No | 39.3% / 41.4% |
| `P6424S5` | Derecho a licencia por enfermedad pagada | `1` Sí \| `2` No | 39.3% / 41.4% |

#### C. Posición ocupacional, contrato y tamaño de establecimiento (`Ocupados.CSV`)

- **`P6430` (Posición ocupacional — 8 categorías en Excel y CSV 2025; 0% nulos):**
  `1` Obrero o empleado de empresa particular | `2` Obrero o empleado del gobierno | `3` Empleado doméstico | `4` Trabajador por cuenta propia | `5` Patrón o empleador | `6` Trabajador familiar sin remuneración | `7` Jornalero o peón | `8` Otro.
  *(Discrepancia: el PDF DDI p. 35/142 listaba `1..9`, pero tanto `DSO-GEIH-DDT-001` como los CSV 2025 usan `1..8`.)*
- **`P3069` (Tamaño del establecimiento — 10 categorías; 0% nulos):**
  `1` Trabaja solo | `2` 2 a 3 personas | `3` 4 a 5 personas | `4` 6 a 10 personas | `5` 11 a 19 personas | `6` 20 a 30 personas | `7` 31 a 50 personas | `8` 51 a 100 personas | `9` 101 a 200 personas | `10` 201 o más personas.
- **Contrato y forma independiente:** `P6440` (tiene contrato `1=Sí, 2=No`), `P6450` (`1=Verbal, 2=Escrito, 9=NS/NI`), `P6460` (`1=Indefinido, 2=Fijo, 9=NS/NI`), `P6765` (forma de trabajo independiente `1..8`, donde **`7` = Tiene un negocio de industria, comercio, servicios o una finca**).

#### D. Registro mercantil, RUT, personería jurídica y contabilidad en `Ocupados.CSV` (búsqueda exhaustiva en las 202 columnas)

| Subgrupo de ocupados | Variable | Descripción (`DSO-GEIH-DDT-001`) | Categorías válidas | Cobertura Nacional (`n`) | Cobertura Neiva (`n`) |
| :--- | :--- | :--- | :--- | ---: | ---: |
| **Asalariados** (`P6430 ∈ {1,2,3,7}`) | `P3045S1` | Empresa registrada en Cámara de comercio | `1` Sí, `2` No, `9` NS/NI | 15,913 | 403 |
| **Asalariados** (`P6430 ∈ {1,2,3,7}`) | `P3045S2` | Empresa tiene RUT | `1` Sí, `2` No, `9` NS/NI | 15,913 | 403 |
| **Asalariados** (`P6430 ∈ {1,2,3,7}`) | `P3045S3` | Empresa tiene Personería Jurídica | `1` Sí, `2` No, `9` NS/NI | 15,913 | 403 |
| **Asalariados** (`P6430 ∈ {1,2,3,7}`) | `P3046` | Empresa tiene oficina de contabilidad / contador | `1` Sí, `2` No, `9` NS/NI | 15,913 | 403 |
| **Indep. SIN negocio** (`P6430 ∈ {4,5,8}`, `P6765 ≠ 7`) | `P3065` | Registro ante Cámara de comercio (registro mercantil) | `1` Sí, `2` No, `9` NS/NI | 11,356 | 318 |
| **Indep. SIN negocio** (`P6430 ∈ {4,5,8}`, `P6765 ≠ 7`) | `P3066` | Oficina de contabilidad o contador *(typo en PDF p. 43/216)* | `1` Sí, `2` No, `9` NS/NI | 11,356 | 318 |
| **Indep. CON negocio** (`P6430 ∈ {4,5}`, `P6765 == 7`) | `P3067` | Registró el negocio ante Cámara de comercio | `1` Sí, `2` No | 1,842 | 30 |
| **Indep. CON negocio** (`P3067 == 1`) | `P3067S1` | Renovó el registro mercantil | `1` Sí, `2` No | 787 | 17 |
| **Indep. CON negocio** (`P3067S1 == 1`) | `P3067S2` | Último año de renovación del registro | Año (`2020..2025`) | 707 | 15 |
| **Indep. CON negocio** (`P6765 == 7`) | `P6775` | Lleva contabilidad o libro diario de operaciones | `1` Sí, `2` No, `3` No aplica, `9` No sabe | 1,842 | 30 |
| **Indep. CON negocio** (`P6775 == 1`) | `P3068` | Separa gastos del negocio y del hogar | `1` Sí, `2` No, **`3` NS/NI** *(no `9`)* | 488 | 8 |

> **Hallazgo crítico de 2025 (omisión de variables de RUT y Personería Jurídica en independientes):**  
> Aunque el PDF metodológico DDI (p. 12) menciona preguntas de RUT y Personería Jurídica para independientes (preguntas 46B y 47E del cuestionario), la búsqueda exhaustiva sobre las 202 columnas de `Ocupados.CSV` y las 511 variables de `DSO-GEIH-DDT-001` confirma que **dichas columnas NO se publican en los microdatos anonimizados de 2025**. Para independientes (`P6430 ∈ {4, 5}`), la formalidad de la unidad económica en microdatos públicos 2025 se mide con **registro mercantil (`P3065` / `P3067` + `P3067S1`)** y **contabilidad (`P3066` / `P6775` + `P3068`)**, más la seguridad social (`P6090`–`P6110`, `P6920`).

### 2.2 Chequeo de sanidad (Seguridad Social combinada, Dic 2025)

| Ámbito | Ocupados (`n`) | Ocupados ponderados | Cotizante salud (`P6090=1 & P6100∈{1,2} & P6110∈{1..4}`) | Cotiza o pensionado (`P6920∈{1,3}`) | Cumple ambos (formal SS) | No cumple ambos (informal SS) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Nacional | 29,611 | 24,223,650.0 | 46.62% | 45.10% | 44.83% | 55.17% |
| Neiva (`AREA=='41'`) | 753 | 154,166.0 | 53.02% | 51.97% | 51.87% | **48.13%** |

---

## 3. Auditoría de `INGLABO` en Neiva (`AREA == "41"`)

### 3.1 Resumen general (`Ocupados.CSV`)

| Estado `INGLABO` | Neiva `n` | Neiva `% n` | Neiva ponderado | Neiva `% pond.` | Nacional `n` | Nacional `% n` | Nacional `% pond.` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Nulo` | 3 | 0.40% | 545.9 | 0.35% | 601 | 2.03% | 2.36% |
| `Cero (== 0)` | 0 | 0.00% | 0.0 | 0.00% | 168 | 0.57% | 0.71% |
| `Positivo (> 0)` | 750 | 99.60% | 153,620.1 | 99.65% | 28,842 | 97.40% | 96.93% |
| **Total** | **753** | **100.00%** | **154,166.0** | **100.00%** | **29,611** | **100.00%** | **100.00%** |

### 3.2 Cruce `INGLABO` × `P6430` en Neiva (`AREA == "41"`)

| `P6430` (Posición ocupacional) | Estado `INGLABO` | `n` | Ponderado (`FEX_C18`) | Diagnóstico |
| :--- | :--- | ---: | ---: | :--- |
| `1` Empleado empresa particular | Positivo (`> 0`) | 329 | 69,438.9 | 100% con ingreso positivo |
| `2` Empleado del gobierno | Positivo (`> 0`) | 60 | 14,325.9 | 100% con ingreso positivo |
| `3` Empleado doméstico | Positivo (`> 0`) | 13 | 1,903.2 | 100% con ingreso positivo |
| `4` Trabajador por cuenta propia | Positivo (`> 0`) | 340 | 66,131.2 | 100% con ingreso positivo |
| `5` Patrón o empleador | **Nulo** | **1** | **145.6** | **Única no-respuesta real** (`P6500` y `P6750` nulos) |
| `5` Patrón o empleador | Positivo (`> 0`) | 7 | 1,691.9 | Con ingreso positivo |
| `6` Trabajador familiar sin remuneración | **Nulo** | **2** | **400.2** | **Estructuralmente sin remuneración** (no es no-respuesta) |
| `7` Jornalero o peón | Positivo (`> 0`) | 1 | 129.1 | 100% con ingreso positivo |

- **Verificación Nacional de respaldo:** Los 500 registros de `P6430 == 6` a nivel nacional tienen 100% `INGLABO` nulo; los 168 registros con `INGLABO == 0` a nivel nacional están concentrados exclusivamente en independientes (`P6430 == 4`: 149; `P6430 == 5`: 19), reflejando ganancia neta cero en el mes.
- **Distribución de `INGLABO > 0` en Neiva (`n=750`):** min \$50,000 | p25 \$1,200,000 | **mediana \$1,423,500** (1 SMMLV 2025) | p75 \$2,000,000 | max \$40,000,000 | media ponderada \$2,080,213.
- **Regla de limpieza para el Simulador Laboral:**
  1. Excluir `P6430 == 6` del cálculo de métricas de ingreso laboral (son trabajadores sin remuneración por definición).
  2. Reportar la tasa de no-respuesta real (`INGLABO is null` con `P6430 != 6`: apenas 1 caso / 0.13% en Neiva Dic 2025).
  3. Al trabajar con múltiples meses (trimestre móvil), diferenciar explícitamente `INGLABO == 0` (ganancia cero en independientes) de `INGLABO is null` (no respuesta).

---

## 4. Variables de Diseño Muestral y Estrategia de Inferencia

### 4.1 Columnas presentes en los 8 CSV de `2025_12/`

| Columna | Módulos donde aparece | Rol |
| :--- | :--- | :--- |
| `PERIODO` | Todos (8/8) | Año-mes-semana de recolección (`20251249`, `20251250`, `20251251`, `20251252`). |
| `MES` / `PER` | Todos (8/8) | Mes (`"12"`) y año (`"2025"`). |
| `DIRECTORIO` | Todos (8/8) | Identificador anonimizado de vivienda (630 viviendas únicas en Neiva). |
| `SECUENCIA_P` | Todos (8/8) | Identificador del hogar dentro de la vivienda (631 hogares únicos en Neiva; 2.66 personas/hogar). |
| `ORDEN` | 7/8 (todos excepto `hog`) | Identificador de persona dentro del hogar. |
| `HOGAR` / `REGIS` | Todos (8/8) | Número de hogar en vivienda y código de registro/módulo. |
| `AREA` / `CLASE` / `DPTO` | Todos (8/8) | Geografía anonimizada (`AREA="41"`, `CLASE="1"`, `DPTO="41"` para Neiva). |
| `FEX_C18` | Todos (8/8) | Factor de expansión mensual calibrado a proyecciones CNPV 2018. |
| `P4030S1A1` | Solo `hog` (`Datos del hogar`) | Estrato socioeconómico de tarifa eléctrica (`0..5` en Neiva). **NO es estrato de diseño muestral.** |

### 4.2 Variables de diseño suprimidas por anonimización

La búsqueda exhaustiva sobre los 8 CSV confirma `[]` (cero columnas) para `ESTRATO`, `SEGMENTO`, `UPM`, `USM`, `CONGLOMERADO`, `MANZANA`, `SECTOR`, `SECCION`, `BARRIO`, `MUNICIPIO`, `DEFF` y `REPLICA`.  
Esto coincide exactamente con la documentación oficial (`ddi-documentation-spanish-853.pdf`, p. 25, *Anonimización de microdatos*): por reserva estadística, el DANE elimina del microdato público el identificador de **Segmento** (USM de ~10 viviendas), el **estrato de diseño muestral** y la geografía submunicipal.

### 4.3 Tamaños efectivos de muestra (Kish) para Neiva (`AREA == "41"`, Dic 2025)

$$n_{\text{eff}} = \frac{\left(\sum w_i\right)^2}{\sum w_i^2}, \qquad \text{DEFF}_w = \frac{n}{n_{\text{eff}}} = 1 + \text{CV}(w)^2$$

| Subpoblación (Neiva) | `n` sin ponderar | Población expandida | `n_eff` (Kish) | `DEFF_w` | `CV(w)` | `min(FEX_C18)` | `max(FEX_C18)` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `PT` (Población total) | 1,679 | 352,639.0 | 1,493.8 | 1.124 | 0.352 | 78.79 | 509.81 |
| `PET` (15+ años) | 1,350 | 271,729.0 | 1,202.4 | 1.123 | 0.350 | 78.79 | 509.81 |
| `FT` (Fuerza de trabajo) | 809 | 165,451.2 | 718.3 | 1.126 | 0.355 | 78.79 | 509.81 |
| `OCI` (Ocupados) | 753 | 154,166.0 | 669.5 | 1.125 | 0.353 | 86.14 | 509.81 |
| `DSI` (Desocupados) | **56** | 11,285.2 | **48.8** | 1.148 | 0.385 | 78.79 | 395.21 |

### 4.4 Implicaciones metodológicas para errores estándar e IC rigurosos

1. **Estimaciones puntuales:** usar siempre `FEX_C18` (y al acumular `k` meses en trimestre móvil, dividir `FEX_C18 / k` para niveles poblacionales).
2. **Errores estándar e intervalos de confianza:** al no disponer del `SEGMENTO` (USM) ni del estrato de diseño, calcular errores estándar conglomerados por **`DIRECTORIO`** (vivienda) mediante linealización de Taylor o bootstrap por vivienda ponderado con `FEX_C18`. Documentar explícitamente que estos EE constituyen una **cota inferior de la varianza (estimación ligeramente optimista frente al diseño multietápico completo)** del DANE (que adicionalmente agrupa ~10 viviendas por segmento).
3. **Regla de confiabilidad y ventana temporal:** con solo `n=56` (`n_eff=48.8`) desocupados en un único mes para Neiva, cualquier subcruce (ej. desempleo juvenil por sexo y nivel educativo) violaría la regla de calidad del DANE (`ddi-documentation-spanish-853.pdf`, p. 25: estimaciones `<10%` de la FT tienen error muestral `>5%`). Por ello, los cruces del Simulador Laboral deben operar sobre **trimestres móviles** (3 meses) o acumulados anuales, ocultando o marcando celdas con `n_eff < 30` o `CVE > 15%`.

---

## 5. Resumen de discrepancias detectadas (Excel vs. PDF DDI vs. CSV 2025)

| Variable | PDF DDI (`ddi-documentation-spanish-853.pdf`) | Excel (`DSO-GEIH-DDT-001`) | CSV real (`2025_12`) | Fuente de verdad |
| :--- | :--- | :--- | :--- | :--- |
| `P6050` | 9 categorías (`1..9`) | 13 categorías (`1..13`) | `1..13` | **Excel + CSV** |
| `P6430` | 9 categorías (`1..9`) | 8 categorías (`1..8`) | `1..8` | **Excel + CSV** |
| `P7350` | `8=Otro` / `9=Otro` | Etiqueta `9=Otro` | Código `8` | **CSV (`8=Otro`)** |
| `P3066` | Typo en p. 43/216 (repite Cámara de comercio) | Contabilidad / contador | `1, 2, 9` | **Excel + PDF p. 12** |
| `P3068` | `9=NS/NI` | `3=NS/NI` | `1, 2, 3` | **Excel + CSV** |
| `DSCY` | No publicada | Ausente | Ausente | **Usar `P7430` en `DSI==1`** |
| `P7440` | Pregunta raíz | Ausente | 100% nula | **Usar `P7440S1` / `P7440S2`** |
| RUT / PJ indep. (46B, 47E) | Mencionadas en rediseño (p. 12) | Ausentes | Ausentes en 2025 | **No disponibles en microdato público 2025** |
