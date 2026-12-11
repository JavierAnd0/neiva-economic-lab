# Resumen de tarea — Hito 2: ETL reproducible (Oct–Dic 2025), Prueba de Ácido DANE y pruebas unitarias

**Fecha:** 2026-12-11  
**Alcance:** Corrección terminológica en `docs/geih_variable_map.md` (sección 4.4), construcción del ETL reproducible a Parquet para el trimestre móvil Oct–Dic 2025, validación trimestral contra ciudades pares y errores estándar conglomerados por vivienda, y batería de pruebas unitarias.

---

## 1. Qué se hizo

### Entregables creados / modificados
- **[geih_variable_map.md](file:///Users/javier/neiva-economic-lab/docs/geih_variable_map.md)** (sección 4.4): se reemplazó *"cota inferior conservadora"* por *"cota inferior de la varianza (estimación ligeramente optimista frente al diseño multietápico completo)"*.
- **Microdatos crudos extraídos (ignorados por Git):** `data/raw/geih/2025_10/` y `data/raw/geih/2025_11/` (8 CSV cada uno, misma estructura que `2025_12/`).
- **[build_geih_parquet.py](file:///Users/javier/neiva-economic-lab/src/etl/build_geih_parquet.py)**: ETL dinámico para cualquier carpeta `data/raw/geih/YYYY_MM/`. Une a nivel persona `(MES, DIRECTORIO, SECUENCIA_P, ORDEN)` los módulos `cg`, `ft`, `oc` y `no` con las columnas mapeadas (+ `RAMA2D_R4`, `OFICIO_C8`, `P6500`, `P6750`), limpia `P7250 >= 998` a nulo (34 registros limpiados en el trimestre), marca `P6430 == 6` como `sin_remuneracion`, construye `informal_ss` e `informal_dane_proxy` y exporta `data/processed/geih_2025_trim_oct_dic.parquet` (**203,851 filas × 76 columnas, 3.64 MB**).
- **[validate_dane_trim.py](file:///Users/javier/neiva-economic-lab/src/models/validate_dane_trim.py)** y **[validacion_trim_2025_q4.md](file:///Users/javier/neiva-economic-lab/docs/validacion_trim_2025_q4.md)**: validación del trimestre móvil Oct–Dic 2025 (`FEX_C18 / 3`) para Total Nacional, Neiva (`41`) y las 5 ciudades pares (`73`, `63`, `19`, `50`, `20`), incluyendo EE conglomerados por `(MES, DIRECTORIO)` (Taylor + Bootstrap `B = 1,000`) para Neiva.
- **[test_geih_etl.py](file:///Users/javier/neiva-economic-lab/tests/test_geih_etl.py)**: 10 pruebas unitarias y de integridad (`unittest`).
- **[ai_log.md](file:///Users/javier/neiva-economic-lab/docs/ai_log.md)**: registro del Hito 2.

### Resultados clave (Oct–Dic 2025, `FEX_C18 / 3`)
- **Total Nacional:** `TGP 64.68%` | `TO 59.68%` | `TD 7.74%` | `Informal SS 55.43%` | `Informal DANE Proxy 55.06%` | Mediana `INGLABO` \$1,423,500 | Media \$1,952,213.
- **Neiva (`AREA == "41"`):** `PT 352.5k` | `PET 271.5k` | `FT 164.1k` | `OCI 150.5k` | `DSI 13.6k` | `TGP 60.43%` | `TO 55.41%` | **`TD 8.30%`** | `Informal SS 51.27%` | **`Informal DANE Proxy 51.32%`** | Mediana `INGLABO` \$1,423,500 | Media \$1,790,485 | `n_dsi = 206` (`n_eff = 177.3`).
- **EE conglomerados por vivienda en Neiva (`C = 1,924` viviendas únicas, 0 repetidas entre meses):**
  - `TD (8.30%)`: EE Taylor `0.59 pp`, EE Bootstrap `0.59 pp`, IC 95% `[7.15%, 9.46%]`, CVE `7.13%`.
  - `Informalidad DANE Proxy (51.32%)`: EE Taylor `1.28 pp`, EE Bootstrap `1.30 pp`, IC 95% `[48.81%, 53.84%]`, CVE `2.50%`.

---

## 2. Cómo se hizo

- **Extracción aislada:** se descomprimieron los `.CSV` de `Octubre 2025.zip` y `Noviembre 2025.zip` hacia `data/raw/geih/2025_10/` y `2025_11/` manteniendo intacto `2025_12/`.
- **ETL robusto en Polars:** autodetección de codificación (`utf-8`/`cp1252`), normalización de `\xa0` y acentos, `schema_overrides` como `pl.String` para códigos geográficos/CIIU/CIUO, `.fill_null(False)` en cada subcondición de informalidad (evitando propagación de nulos en régimen subsidiado `P6110 = null`), y verificación automática de unicidad de llaves, 0 huérfanos, consistencia de `FEX_C18` e identidades `OCI + DSI == FT` y `FT + FFT == PET` por mes.
- **Inferencia muestral:** linealización de Taylor para estimadores de razón conglomerada por `(MES, DIRECTORIO)` contrastada con bootstrap vectorizado en NumPy (`B = 1,000`, `seed = 42`), declarada como cota inferior de la varianza.
- **Validaciones ejecutadas:**
  - `.venv/bin/python src/etl/build_geih_parquet.py` → `exit 0`.
  - `.venv/bin/python src/models/validate_dane_trim.py` → `exit 0`.
  - `.venv/bin/python -m unittest discover -s tests -v` → **10/10 pruebas `OK`** en `0.114s`.
  - `git status -uall --short` → verificado que ningún archivo bajo `data/raw/geih/` ni `data/processed/geih_2025_trim_oct_dic.parquet` queda rastreado.
