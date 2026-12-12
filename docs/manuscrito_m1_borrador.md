# Brechas estructurales de desempleo, informalidad e ingresos laborales en Neiva (2025): evidencia comparada con cinco ciudades intermedias de Colombia

**Estado:** Borrador de documento de trabajo v0.1 (Módulo 1 — Neiva Economic Lab)  
**Fecha:** 2026-12-11  
**Herramienta interactiva pública:** https://javierand0.github.io/neiva-economic-lab/  
**Repositorio reproducible:** https://github.com/JavierAnd0/neiva-economic-lab  

---

## Resumen

Este documento examina las brechas estructurales de desempleo, informalidad e ingresos laborales en Neiva durante 2025 frente a cinco capitales intermedias comparables del dominio 24 ciudades del DANE (Ibagué, Armenia, Popayán, Villavicencio y Valledupar), utilizando los 12 meses consolidados de microdatos de la Gran Encuesta Integrada de Hogares (GEIH 2025; `n = 817,550` registros nacionales, `n = 9,702` en fuerza de trabajo de Neiva y `n = 60,341` en las seis ciudades). Empleando estimadores ponderados con el factor anual oficial (`FEX_C18 / 12`), regresiones logísticas con varianza sándwich de Binder (1983) conglomerada por vivienda `(MES, DIRECTORIO)` y regresiones cuantílicas ponderadas (`p25`, `p50`, `p75`) con bootstrap conglomerado, se documentan cinco resultados principales. Primero, aunque la tasa de desempleo anual de Neiva (`9.16%`) se ubica cerca del promedio nacional (`8.89%`), oculta una brecha de género estadísticamente significativa en el segmento *Mujer × Técnica/Tecnológica* (`18.59%` frente a `9.63%` en hombres; $p = 0.0128$), asociada a una alta concentración ocupacional en administración pública, educación y salud (`42.0%`) y a la terminación de contratos temporales (`75.5%` de sus cesantes). Segundo, Neiva comparte con Ibagué un patrón de desempleo prolongado: el `26.8%` de los desocupados busca empleo hace 6 meses o más (`12.2%` hace un año o más), el doble que Armenia (`12.8%`). Tercero, el `51.22%` de los ocupados trabaja en la informalidad y el `4.94%` del total de ocupados se vincula por honorarios/OPS (`16.8%` en administración pública, educación y salud). Cuarto, la penalidad salarial condicional de la informalidad es fuertemente asimétrica (`-23.2%` en `p25`, `-13.3%` en `p50` y `-11.0%` en `p75`), mientras los contratos OPS exhiben un diferencial bruto condicional de `+32.1%` en mediana sin prestaciones ni aporte patronal. Quinto, controlando por composición demográfica y estacionalidad, Neiva supera a Popayán y Valledupar en informalidad y salarios y a Ibagué en desempleo (`+3.23 pp`), pero se rezaga frente a Villavicencio en desempleo (`-1.94 pp`) y frente a Armenia en informalidad (`-7.69 pp`). Todos los resultados corresponden a asociaciones condicionales sobre cortes transversales repetidos y no implican causalidad.

---

## 1. Introducción y pregunta de investigación

Las capitales intermedias colombianas enfrentan una tensión persistente entre la expansión de la oferta educativa técnica y universitaria y un tejido productivo urbano dominado por microempresas de baja escala y alta rotación contractual. En el caso de Neiva (Huila), los boletines trimestrales agregados del DANE suelen resumir la coyuntura laboral en tres tasas globales —participación, ocupación y desempleo—, pero dejan en la sombra qué grupos concentran la exclusión laboral, cuánto tiempo permanecen buscando empleo, cómo castiga la informalidad a lo largo de la distribución salarial y cuánto de la brecha regional responde a la estructura productiva local frente a la composición demográfica.

Este trabajo aborda la primera parte de la pregunta central de **Neiva Economic Lab**: *¿qué factores estructurales explican las brechas de desempleo, informalidad e ingresos laborales en Neiva en 2025 frente a Ibagué, Armenia, Popayán, Villavicencio y Valledupar?* Más allá del diagnóstico académico, el proyecto traduce cada estimación econométrica a una aplicación web estática y anónima (*Oráculo Laboral*, https://javierand0.github.io/neiva-economic-lab/) respaldada por un pipeline 100% reproducible y auditado.

---

## 2. Datos, definiciones operativas y estrategia empírica

### 2.1 Microdatos y verificación de integridad
Se consolidaron los 12 meses de 2025 de la GEIH DANE (`2025_01` a `2025_12`) uniendo a nivel persona `(MES, DIRECTORIO, SECUENCIA_P, ORDEN)` los módulos *Características generales*, *Fuerza de trabajo*, *Ocupados* y *No ocupados* (`src/etl/build_geih_parquet.py`). La auditoría de esquema entre enero y diciembre registró **cero variaciones** de codificación, delimitador, nombres de columna o tipos crudos, con unicidad del 100% de llaves y cumplimiento exacto de las identidades contables `OCI + DSI == FT` y `FT + FFT == PET` en cada uno de los 12 meses (verificado por 23 pruebas automatizadas en `tests/`).

La acumulación anual (`w_anual = FEX_C18 / 12`) resulta indispensable para la inferencia desagregada en ciudades intermedias: en un solo trimestre (Oct–Dic 2025), Neiva registraba apenas `n = 206` desocupados (`n_eff = 177.3`), dejando `6/8` celdas de *Sexo × Edad*, `7/8` de *Sexo × Educación* y `16/16` de *Edad × Educación* por debajo de `n_eff < 30`. Con los 12 meses de 2025, la muestra de Neiva (`AREA == '41'`) alcanza `9,702` personas en fuerza de trabajo, `8,816` ocupados, `886` desocupados (`n_eff = 757.6`) y `7,772` viviendas únicas, logrando `100%` de celdas unidimensionales y `8/8` de *Sexo × Educación* con `n_eff >= 30`.

### 2.2 Definiciones operativas clave
- **Informalidad (`informal_dane_proxy` y `informal_ss`):** en los microdatos públicos anonimizados de 2025 no se publican las preguntas 46B y 47E (RUT y Personería Jurídica para independientes). Por transparencia se construyen dos medidas sobre `OCI == 1`: (i) `informal_ss`, que clasifica como informal a quien no cotiza simultáneamente a salud (régimen contributivo/especial, excluyendo beneficiarios `P6110 == 5`) y pensión (`P6920 ∈ {1, 3}`); y (ii) `informal_dane_proxy`, que aplica el criterio de seguridad social a asalariados (`P6430 ∈ {1, 2, 3, 7}`), clasifica siempre como informales a trabajadores familiares sin remuneración (`P6430 == 6`) y clasifica como formales a independientes/empleadores (`P6430 ∈ {4, 5, 8}`) si reportan registro mercantil (`P3065 == 1` o `P3067 == 1`) o contabilidad (`P3066 == 1` o `P6775 == 1`).
- **Contratación independiente por honorarios / OPS (`es_ops_independiente`):** indicador binario `P6430 == 4 & P6765 == 1` estimado sobre el **total de ocupados (`OCI == 1`)**.
- **Ingresos laborales (`INGLABO`):** se excluyen estructuralmente los trabajadores familiares sin remuneración (`P6430 == 6`), se retienen en pesos observados de 2025 (`SMMLV 2025 = $1.423.500`) y no se indexan automáticamente al incremento del 23% del SMMLV de 2026 (`$1.750.905`), pues más de la mitad del empleo local es informal y no recibe ese ajuste por decreto.
- **Duración de búsqueda (`P7250`):** se recodifican a nulo los códigos especiales `>= 998` (307 registros nacionales en el año; 10 nulos finales en Neiva `DSI == 1`).

### 2.3 Estrategia econométrica
1. **Modelos de probabilidad (Desempleo, Informalidad y OPS):** regresión logística ponderada (cuasi-ML) con matriz de varianza sándwich exacta de Binder (1983) conglomerada por vivienda `(MES, DIRECTORIO)`. Se reportan efectos marginales promedio (AME) ponderados en puntos porcentuales e intervalos de confianza al 95% transformados desde la escala logit.
2. **Regresión cuantílica de ingresos (`p25`, `p50`, `p75`):** regresión cuantílica ponderada sobre `ln(INGLABO)` (`INGLABO > 0`, `P6430 != 6`, `n = 8,737` en Neiva) con efectos porcentuales exactos `(exp(β) - 1) × 100` e intervalos de confianza mediante bootstrap conglomerado por vivienda (`B = 200`). Se estiman una especificación demográfica (3A) y una estructural (3B) controlando por `informal_dane_proxy`, `es_ops_independiente` y `ln(P6800)`.
3. **Comparativo regional (Modelo 4):** modelos pooled sobre las 6 ciudades (`FT n = 60,341`) con **efectos fijos de ciudad** (referencia: Neiva `41`) y pendientes demográficas y trimestrales comunes (sin interacciones `ciudad × perfil`).

---

## 3. Hechos estilizados, estacionalidad y estructura sectorial

Durante 2025, Neiva exhibió una tasa global de participación (TGP) de **`58.94%`**, tasa de ocupación (TO) de **`53.54%`**, tasa de desempleo (TD) de **`9.16%`** (IC 95% `[8.54%, 9.79%]`), informalidad DANE proxy de **`51.22%`** (IC 95% `[49.95%, 52.49%]`) y mediana salarial mensual de **\$1.423.500** (`1,00 SMMLV` de 2025). La dinámica trimestral revela una TD prácticamente plana entre Q1 y Q3 (`9.48%`, `9.47%` y `9.42%`) seguida de una caída estacional de `1.1 pp` en Q4 (`8.30%`, con expansión de la TO a `55.41%`).

El desglose por rama de actividad (`RAMA2D_R4` → CIIU Rev. 4 A.C.) expone una **economía urbana fuertemente dual**:

| Rama económica (Top 8 en Neiva) | % Empleo | Inf. DANE (%) | OPS (%) | Microemp. ≤10 (%) | Mediana INGLABO (COP) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Comercio y vehículos | 19.38% | 49.2% | 1.0% | 70.1% | 1,423,500 |
| Adm. pública, educación y salud | 17.30% | 10.9% | **16.8%** | 10.2% | 2,500,000 |
| Activ. profesionales y administrativas | 11.68% | 69.2% | 8.7% | 80.0% | 1,300,000 |
| Construcción | 11.38% | 79.3% | 1.6% | 83.4% | 1,423,500 |
| Alojamiento y comidas | 8.97% | 78.5% | 0.3% | 85.6% | 1,200,000 |
| Artísticas y otros servicios | 7.75% | 69.7% | 2.6% | 83.9% | 1,400,000 |
| Transporte y almacenamiento | 7.44% | 67.9% | 0.9% | 73.8% | 1,400,000 |
| Industria manufacturera | 6.67% | 50.2% | 0.6% | 60.5% | 1,423,500 |

El contraste sectorial frente a Armenia (`43.18%` de informalidad) ilumina el origen estructural de la brecha: Neiva presenta una menor base industrial (`6.7%` vs. `10.0%` en Armenia) y mayor peso relativo e informalidad en *Construcción* (`11.4%` con `79.3%` de informalidad vs. `7.7%` y `68.5%` en Armenia), *Actividades profesionales y administrativas* (`11.7%` con `69.2%` vs. `9.1%` y `57.6%`) y *Alojamiento y comidas* (`78.5%` vs. `56.8%`). Paralelamente, *Administración pública, educación y salud* concentra el núcleo formal (`10.9%` informalidad, mediana \$2.500.000), pero también el **`16.8%` de vinculación por OPS**.

---

## 4. Anatomía del desempleo: cesantes, rotación temporal y duración de búsqueda

En Neiva, el **`82.1%`** de los desocupados son cesantes con experiencia laboral previa (`P7430 == 1`) y el `17.9%` son aspirantes a primer empleo (`P7430 == 2`; proporción que sube a `47.4%` entre jóvenes `15–24`). Dos rasgos distinguen la precariedad del desempleo local:

1. **Rotación por contratos temporales:** entre los 722 cesantes de Neiva, el **`71.2%`** (`n = 516`) perdió su último empleo por **terminación de trabajo temporal (`P7450 == 8`)**, muy por encima del despido (`8.6%`) o el cierre de empresa (`2.2%`). Casi la mitad (`48.8%`) provino de microempresas de hasta 10 personas (`38.2%` de unidades de 1 a 5 personas).
2. **Desempleo prolongado en el corredor Huila–Tolima:** la duración media de búsqueda en Neiva es de **`26.0` semanas** (mediana `12.0`, `p75 = 32.0`); el **`26.8%`** lleva 6 meses o más (`>= 26` semanas) y el **`12.2%`** supera el año (`>= 52` semanas). Estas cifras casi duplican a Armenia (`>= 26` sem.: `12.8%`; `>= 52` sem.: `5.6%`) y Valledupar (`14.7%` y `5.4%`), y se asemejan estrechamente a Ibagué (`29.1%` y `14.2%`). La duración es mayor en mujeres (`30.0%` ≥26 sem. vs. `23.4%` en hombres), en aspirantes (`36.9%` vs. `24.7%` en cesantes) y en personas con educación superior (`33.2%` en universitaria/posgrado y **`19.7%` ≥52 semanas** en técnica/tecnológica).

### Lupa sobre el desajuste `Mujer × Técnica/Tecnológica`
El cruce sectorial explica por qué el segmento *Mujer × Técnica/Tecnológica* presenta la tasa de desempleo más alta entre los niveles educativos (`18.59%` vs. `9.63%` en hombres técnicos): el **`42.0%`** de las mujeres técnicas ocupadas en Neiva se concentra en *Administración pública, educación y salud* (frente a `23.6%` en hombres técnicos, cuya inserción se diversifica en industria, construcción y transporte), y el **`75.5%`** de las mujeres técnicas cesantes salió por **terminación de trabajo temporal** (más un `14.4%` por responsabilidades familiares).

---

## 5. Resultados econométricos

1. **Desempleo en Neiva (Modelo 1, `FT n = 9,702`, `AUC = 0.6829`, calibración exacta `9.16%`):**
   - La interacción `Mujer × Técnica/Tecnológica` es positiva y significativa ($\hat{\beta} = +0.5679$, $z = +2.49$, $p = 0.0128$).
   - Los jóvenes `15–24` y `25–34` enfrentan probabilidades condicionales sustancialmente mayores frente al grupo `35–54`, mientras la jefatura de hogar (`P6050 == 1`) se asocia con menor probabilidad de desempleo condicional.
2. **Informalidad en Neiva (Modelo 2, `OCI n = 8,816`, `AUC = 0.7924` DANE Proxy / `0.8230` SS):**
   - La educación es el predictor dominante de formalización: pasar de *Media* a *Universitaria/Posgrado* reduce fuertemente la probabilidad condicional de informalidad bajo ambos criterios, mientras *Básica o menos* eleva el riesgo hacia niveles cercanos al 90%.
   - El modelo de contratos OPS (`m2c_ops_neiva`, `AUC = 0.8420`) confirma que la vinculación por honorarios se concentra de forma marcada en perfiles universitarios/posgrado.
3. **Cuantiles salariales en Neiva (Modelo 3B estructural, `n = 8,737`, `B = 200`):**
   - Controlando por sexo, edad, educación, jefatura de hogar, OPS y `ln(P6800)`, la **penalidad condicional de la informalidad** es decreciente a lo largo de la distribución: **`-23.2%` en `p25`**, **`-13.3%` en `p50`** y **`-11.0%` en `p75`**.
   - El **diferencial bruto de los contratos OPS** es **`+43.7%` en `p25`**, **`+32.1%` en `p50`** y **`+21.9%` en `p75`**, reflejando ingresos facturados antes de asumir el costo total de la PILA y sin prestaciones sociales.
4. **Comparativo condicional Neiva vs. 5 ciudades pares (Modelo 4, `FT n = 60,341`, ref: Neiva):**
   - A igualdad de perfil demográfico y trimestre: **Ibagué** registra `+3.23 pp` más desempleo ($p < 0.001$) sin diferencias significativas en informalidad ni salario mediano; **Armenia** exhibe `-7.69 pp` menos informalidad ($p < 0.001$) y `-2.99%` en `p50`; **Popayán** y **Valledupar** presentan mayor informalidad (`+9.38 pp` y `+14.10 pp`) y salarios medianos ~17% inferiores (`-16.65%` y `-17.09%`, $p < 0.001$); y **Villavicencio** supera a Neiva en menor desempleo (`-1.94 pp`, $p < 0.001$) con `p50` `+2.21%` ($p = 0.053$).

---

## 6. Limitaciones metodológicas explícitas

1. **Corte transversal sin identificación causal:** los coeficientes capturan asociaciones condicionales en 2025; no deben interpretarse como efectos causales de la educación, el sexo o la ciudad.
2. **Cota inferior de la varianza muestral:** al suprimir el DANE el identificador de `SEGMENTO` (USM) y el estrato de diseño en los microdatos públicos, los errores estándar conglomerados por vivienda `(MES, DIRECTORIO)` representan una **cota inferior de la varianza (estimación ligeramente optimista frente al diseño multietápico completo)**.
3. **Omisión de RUT y Personería Jurídica en independientes (2025):** las preguntas 46B y 47E no están presentes en `Ocupados.CSV` 2025; `informal_dane_proxy` aproxima la formalidad de la unidad económica independiente mediante registro mercantil y contabilidad.
4. **Efectos fijos de ciudad en `city_mirror`:** el comparativo regional del simulador impone pendientes demográficas comunes entre las 6 ciudades (sin interacciones `ciudad × perfil`).

---

## 7. Implicaciones para el debate local y agenda de investigación

Sin pretender prescripciones causales, los datos sugieren tres prioridades concretas para la discusión pública en Neiva y el Huila: (1) diversificar la inserción privada de mujeres con formación técnica y tecnológica más allá de la rotación contractual en el sector público/salud; (2) atender el desempleo prolongado (`26.8%` ≥6 meses) y la terminación recurrente de contratos temporales (`71.2%` de cesantes); y (3) enfocar los esfuerzos de formalización en la base de microempresas de comercio, construcción, alojamiento y servicios profesionales donde se concentra el castigo salarial de `-23.2%` en el cuartil inferior.

La agenda inmediata de **Neiva Economic Lab** contempla: (i) validación ciudadana móvil y filtro metodológico experto con la Universidad Surcolombiana y la Cámara de Comercio del Huila (`docs/guia_prueba_ciudadana.md`, `docs/feedback_externo.md`); (ii) incorporación de **GEIH 2026** para medir el ajuste real del mercado tras el alza del 23% del SMMLV; y (iii) apertura del **Módulo 2 (EMICRON 2025)** para vincular estas brechas laborales con la digitalización y productividad de los micronegocios de Neiva.
