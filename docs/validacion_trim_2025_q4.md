# Validación Trimestre Móvil Oct–Dic 2025 — GEIH DANE (Prueba de Ácido)

**Fuente:** `data/processed/geih_2025_trim_oct_dic.parquet` (meses `2025_10`, `2025_11`, `2025_12`, ponderador trimestral `FEX_C18 / 3`).  
**Script reproducible:** `src/models/validate_dane_trim.py`.

## 1. Indicadores laborales principales (Oct–Dic 2025)

| Dominio | PT (miles) | PET (miles) | FT (miles) | OCI (miles) | DSI (miles) | TGP (%) | TO (%) | TD (%) | Informal SS (%) | Informal DANE Proxy (%) | Mediana INGLABO (COP) | Media INGLABO (COP) | `n` DSI | `n_eff` DSI |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Total Nacional | 52,254.4 | 40,879.8 | 26,442.7 | 24,397.3 | 2,045.4 | 64.68 | 59.68 | 7.74 | 55.43 | 55.06 | 1,423,500 | 1,952,213 | 9,246 | 2886.1 |
| Neiva (41) | 352.5 | 271.5 | 164.1 | 150.5 | 13.6 | 60.43 | 55.41 | 8.30 | 51.27 | 51.32 | 1,423,500 | 1,790,485 | 206 | 177.3 |
| Ibagué (73) | 511.8 | 423.1 | 248.9 | 223.5 | 25.4 | 58.84 | 52.83 | 10.21 | 49.20 | 47.70 | 1,423,500 | 1,887,158 | 217 | 193.6 |
| Armenia (63) | 318.2 | 264.8 | 159.5 | 143.8 | 15.7 | 60.24 | 54.32 | 9.83 | 47.65 | 43.23 | 1,423,500 | 1,803,527 | 284 | 246.9 |
| Popayán (19) | 274.5 | 225.5 | 135.9 | 123.3 | 12.7 | 60.28 | 54.67 | 9.31 | 58.66 | 56.50 | 1,400,000 | 1,810,199 | 232 | 202.5 |
| Villavicencio (50) | 521.3 | 413.8 | 280.1 | 260.6 | 19.6 | 67.71 | 62.98 | 6.98 | 56.93 | 54.00 | 1,423,500 | 2,004,621 | 212 | 189.8 |
| Valledupar (20) | 504.2 | 379.1 | 222.7 | 202.3 | 20.4 | 58.75 | 53.37 | 9.15 | 66.76 | 65.10 | 1,400,000 | 1,632,535 | 215 | 184.5 |

## 2. Errores estándar aproximados conglomerados por vivienda en Neiva (`AREA == '41'`)

Conglomerado utilizado: `(MES, DIRECTORIO)` (viviendas repetidas entre meses en Neiva: `0`). Se reporta linealización de Taylor para estimadores de razón y verificación cruzada por bootstrap conglomerado (`B = 1,000`, `seed = 42`).

| Indicador (Neiva Oct–Dic 2025) | Estimación (%) | EE Taylor (pp) | EE Bootstrap (pp) | IC 95% (Taylor) | CVE (%) | Viviendas (`C`) |
| :--- | ---: | ---: | ---: | :---: | ---: | ---: |
| Tasa de Desempleo (TD) | 8.30% | 0.59 | 0.59 | [7.15%, 9.46%] | 7.13% | 1,924 |
| Informalidad DANE Proxy | 51.32% | 1.28 | 1.30 | [48.81%, 53.84%] | 2.50% | 1,924 |

> **Nota metodológica de varianza:** Dado que los microdatos públicos anonimizados del DANE suprimen el identificador de `SEGMENTO` (USM de ~10 viviendas) y el estrato de diseño muestral, los errores estándar conglomerados por `DIRECTORIO` constituyen una **cota inferior de la varianza (estimación ligeramente optimista frente al diseño multietápico completo)** del DANE.

## 3. Auditoría de cobertura de `INGLABO` en el trimestre (excluyendo `P6430 == 6`)

| Dominio | `n` OCI total | `sin_remuneracion` (`P6430==6`) | `no_respuesta` real | `INGLABO == 0` (ganancia cero) |
| :--- | ---: | ---: | ---: | ---: |
| Total Nacional | 91,357 | 1,535 | 353 | 617 |
| Neiva (41) | 2,270 | 11 | 1 | 0 |
| Ibagué (73) | 1,764 | 30 | 3 | 4 |
| Armenia (63) | 2,621 | 45 | 8 | 7 |
| Popayán (19) | 2,152 | 29 | 29 | 12 |
| Villavicencio (50) | 2,734 | 59 | 7 | 9 |
| Valledupar (20) | 2,100 | 31 | 5 | 5 |

## 4. Notas metodológicas para contraste contra el boletín oficial DANE

1. **Ponderador trimestral:** `FEX_C18 / 3` aplicado sobre octubre, noviembre y diciembre de 2025; las tasas (`TGP`, `TO`, `TD`, informalidad) y estadísticos salariales son invariantes al factor `1/3`, mientras que los niveles (`PT`, `PET`, `FT`, `OCI`, `DSI`) representan el promedio trimestral oficial.
2. **`informal_dane_proxy` vs. boletín oficial:** En los microdatos públicos anonimizados 2025 no se publican las preguntas 46B y 47E (RUT y Personería Jurídica para independientes). Por tanto, la formalidad de independientes/empleadores (`P6430 ∈ {4, 5, 8}`) se aproxima con registro mercantil (`P3065==1` o `P3067==1`) o contabilidad (`P3066==1` o `P6775==1`); diferencias pequeñas (del orden de décimas o ~1–2 pp) frente al boletín DANE reflejan principalmente esa omisión de anonimización.
3. **`INGLABO`:** Las medianas y medias ponderadas excluyen a los trabajadores familiares sin remuneración (`P6430 == 6`) y los registros con no-respuesta (`INGLABO is null`), manteniendo los casos de ganancia neta cero (`INGLABO == 0`) en independientes.
4. **Confiabilidad de `DSI` en Neiva:** Al pasar de 1 mes (`n=56`, `n_eff=48.8`) al trimestre móvil Oct–Dic 2025 (`n_dsi` y `n_eff` en la tabla 1), el tamaño efectivo de desocupados prácticamente se triplica, reduciendo el CVE de la TD a un rango apto para publicación y modelado.
