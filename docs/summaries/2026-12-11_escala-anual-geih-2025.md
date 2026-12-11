# Resumen de tarea — Escalamiento anual GEIH 2025 (12 meses) y auditoría de potencia muestral

**Fecha:** 2026-12-11  
**Alcance:** Extracción limpia de Enero–Septiembre 2025 con `zipfile`, consolidación anual de los 12 meses (`geih_2025_anual.parquet`) con auditoría de esquema y bandera `es_ops_independiente`, auditoría anual de tasas y `n_eff_DSI` (Go/No-Go Hito 4), y pruebas unitarias multi-mes.

---

## 1. Qué se hizo

### Entregables creados / modificados
- **[.gitignore](file:///Users/javier/neiva-economic-lab/.gitignore)**: añadida explícitamente la ruta `data/raw/geih_zips/`.
- **[extract_geih_zips.py](file:///Users/javier/neiva-economic-lab/src/etl/extract_geih_zips.py)**: extractor reutilizable basado exclusivamente en `zipfile` de Python (preservando bytes originales y tildes UTF-8). Extraídos los 9 meses pendientes (`2025_01` a `2025_09`, 8 CSV por mes, `463.36 MB` totales, `Core4 = OK`).
- **[build_geih_parquet.py](file:///Users/javier/neiva-economic-lab/src/etl/build_geih_parquet.py)**: extendido para descubrir automáticamente `data/raw/geih/2025_*`, auditar consistencia de esquema entre meses, añadir `es_ops_independiente` (`P6430 == 4 & P6765 == 1`) y exportar `data/processed/geih_2025_anual.parquet` (**817,550 filas × 77 cols, 14.83 MB**) manteniendo intacto `geih_2025_trim_oct_dic.parquet`.
- **[audit_annual_sample.py](file:///Users/javier/neiva-economic-lab/src/models/audit_annual_sample.py)** y **[auditoria_anual_2025.md](file:///Users/javier/neiva-economic-lab/docs/auditoria_anual_2025.md)**: tasas anuales 2025 (`FEX_C18 / 12`) para Total Nacional, Neiva y 5 ciudades pares, EE conglomerados por vivienda en Neiva y matrices completas 1D/2D de `n_eff_DSI`.
- **[test_geih_etl.py](file:///Users/javier/neiva-economic-lab/tests/test_geih_etl.py)**: ampliado a **18 pruebas** cubriendo Q4, los 12 meses de la base anual y pruebas sintéticas (incluyendo `es_ops_independiente`).
- **[ai_log.md](file:///Users/javier/neiva-economic-lab/docs/ai_log.md)**: registro del escalamiento anual 2025.

### Resultados clave
- **Auditoría de esquema (Ene–Dic 2025 vs. Dic 2025):** `0` variaciones de codificación, `0` de delimitador, `0` de casing, `0` de dtype crudo; únicamente apareció el código válido `P3042 == 99` (NS/NI) en abril, mayo y noviembre. Se limpiaron `307` registros con `P7250 >= 998` en el año.
- **Neiva Anual 2025 (`FEX_C18 / 12`, `C = 7,772` viviendas únicas):** `TGP 58.94%`, `TO 53.54%`, **`TD 9.16%`** (`EE Taylor 0.32 pp`, `EE Boot 0.31 pp`, IC 95% `[8.54%, 9.79%]`, **`CVE 3.48%`**), `InfSS 51.21%`, **`InfDANE Proxy 51.22%`** (`EE Taylor 0.65 pp`, `CVE 1.27%`), `OPS indep. 4.94%`, mediana `INGLABO` \$1,423,500, media \$1,875,422, `n_DSI = 886` (`n_eff_DSI = 757.6`).
- **Potencia muestral en Neiva (Anual vs. Q4 — Veredicto GO para Hito 4):**
  - Cortes 1D (`Sexo`, `Edad`, `Educación`): **100% OK** (`n_eff_DSI` entre `77.6` y `392.0`).
  - `Sexo × Edad`: de `6/8` celdas `< 30` en Q4 → **`1/8`** en Anual (solo `Mujer × 55+` con `29.0`).
  - `Sexo × Educación`: de `7/8` en Q4 → **`0/8`** en Anual (`100% OK`, mínimo `37.2`).
  - `Edad × Educación`: de `16/16` en Q4 → **`6/16`** en Anual (solo esquinas demográficamente escasas, manejables mediante modelos paramétricos con efectos principales en Hito 4).

---

## 2. Cómo se hizo

- **Extracción segura en Python:** decodificación de nombres ZIP verificando bandera UTF-8 (`flag_bits & 0x800`) con respaldo `cp437 -> utf-8/cp850/cp1252` normalizado a NFC, escribiendo bytes originales intactos en `data/raw/geih/2025_MM/`.
- **Validaciones ejecutadas:**
  - `.venv/bin/python src/etl/extract_geih_zips.py --zips ...` → `exit 0` (9 meses extraídos).
  - `.venv/bin/python src/etl/build_geih_parquet.py` → `exit 0` (12 meses consolidados, 0 errores de integridad).
  - `.venv/bin/python src/models/audit_annual_sample.py` → `exit 0` (`docs/auditoria_anual_2025.md` generado).
  - `.venv/bin/python -m unittest discover -s tests -v` → **18/18 pruebas `OK`** en `0.321s`.
  - `git status -uall --short` → confirmado que ningún `.zip`, `.CSV` ni `.parquet` queda rastreado.
