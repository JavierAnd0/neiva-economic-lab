# Resumen: Ingesta GEIH 2026 (8 meses) y evaluación del choque del SMMLV (+23%) en Neiva

## 1. Qué se hizo

- **Extracción de microdatos crudos GEIH 2026 (8 meses):** Se extrajeron 8 archivos ZIP (`Enero`, `Febrero`, `Marzo`, `Mayo`, `Junio`, `Julio`, `Agosto`, `Septiembre 2026`) en `data/raw/geih/2026_MM/` (407,69 MB en total, `Core4 = OK` en los 8 meses, gitignored). *Nota:* `Abril 2026.zip` (`2026_04`) no vino incluido en el lote adjunto.
- **Consolidado Parquet 2026:** Se generó `data/processed/geih_2026_8m.parquet` (532.926 filas × 77 columnas, 9,74 MB, gitignored), con **0 variaciones de esquema** entre los 8 meses y **paridad exacta (77/77 columnas y tipos)** frente a `geih_2025_anual.parquet`, sin modificar `geih_2025_anual.parquet`, `geih_2025_trim_oct_dic.parquet` ni `web/`.
- **Script y reporte de evaluación del choque SMMLV (+23%):**
  - [analyze_smmlv_2026.py](file:///Users/javier/neiva-economic-lab/src/models/analyze_smmlv_2026.py)
  - [analisis_choque_smmlv_2026.md](file:///Users/javier/neiva-economic-lab/docs/analisis_choque_smmlv_2026.md)
- **Resultados clave en Neiva (`AREA == '41'`, exactamente los mismos 8 meses Ene–Mar y May–Sep de 2025 vs. 2026):**
  - **Desempleo (TD):** estadísticamente estable, de `9,46%` a `9,55%` (`+0,09 pp`, EE diff `0,55 pp`, $p = 0,8742$), mientras TGP subió `+3,78 pp` (`58,40% → 62,18%`) y TO subió `+3,38 pp` (`52,87% → 56,25%`).
  - **Informalidad (DANE Proxy):** cayó significativamente de `51,23%` a `46,54%` (`-4,70 pp`, EE diff `1,11 pp`, $p < 0,0001$); `Informal SS` cayó `-4,67 pp` (`51,08% → 46,40%`). El peso de `Adm. pública, educación y salud` subió `+3,09 pp` (`17,47% → 20,57%`) y `OPS` subió `+2,03 pp` (`5,16% → 7,19%`).
  - **Traspaso salarial asimétrico (prueba de la hipótesis v0.1):** frente al alza legal del SMMLV de **+23,0%** (\$1.423.500 → \$1.750.905), la mediana salarial de **asalariados formales** subió **+23,2%** (\$1.623.500 → \$2.000.000; traspaso `101%`), pero la de **asalariados informales** solo subió **+7,7%** (\$1.300.000 → \$1.400.000; traspaso `33%`) y la de **independientes/patronos informales** cayó **-16,7%** (\$1.200.000 → \$1.000.000).
  - **Bunching salarial:** entre trabajadores informales, la proporción con ingresos menores a `0,95 SMMLV` aumentó **+12,31 pp** (`59,3% → 71,6%`), validando empíricamente la decisión de v0.1 de no indexar mecánicamente los salarios de 2025 por +23%.
  - **Celda focal `Mujer × Técnica/Tecnológica`:** la TD cayó `-9,08 pp` (`20,79% → 11,71%`), mientras su informalidad aumentó `+7,21 pp` (`24,17% → 31,39%`).
- **Pruebas unitarias e integridad multi-año:** Se agregó `TestGeih2026ParquetIntegrity` en [test_geih_etl.py](file:///Users/javier/neiva-economic-lab/tests/test_geih_etl.py) y se actualizó [ai_log.md](file:///Users/javier/neiva-economic-lab/docs/ai_log.md).

## 2. Cómo se hizo

- **Extracción segura (bytes + UTF-8):** `.venv/bin/python src/etl/extract_geih_zips.py --zips ...` sobre los 8 ZIPs de 2026.
- **ETL reproducible:** `.venv/bin/python src/etl/build_geih_parquet.py --year 2026 --output data/processed/geih_2026_8m.parquet`, verificando paridad de esquema con `pl.read_parquet_schema(...)`.
- **Comparación libre de sesgo estacional:** En `analyze_smmlv_2026.py` se filtraron exactamente los 8 meses `["01","02","03","05","06","07","08","09"]` en 2025 y 2026 (`w_8m = FEX_C18 / 8.0`), más los trimestres completos `Q1` y `Q3` (`FEX_C18 / 3.0`), reutilizando `clustered_ratio_se` (conglomerado por `(MES, DIRECTORIO)` como cota inferior de varianza + verificación bootstrap `B = 1.000`), `weighted_median`, `weighted_quantile`, `add_group_columns` y `map_ciiu_rama`.
- **Validaciones ejecutadas:**
  - `.venv/bin/python -m unittest discover -s tests -v`: **30/30 OK** (`0.724s`).
  - `git status -uall --short`: confirmado que ningún CSV crudo ni archivo `.parquet` es rastreado por Git.
