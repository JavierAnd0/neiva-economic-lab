# Neiva Economic Lab

Observatorio abierto y reproducible sobre brechas estructurales de mercado laboral, informalidad, ingresos y tejido empresarial en **Neiva (Huila)** frente a cinco capitales intermedias comparables de Colombia (**Ibagué, Armenia, Popayán, Villavicencio y Valledupar**).

- **Oráculo Laboral en vivo (v0.1):** https://javierand0.github.io/neiva-economic-lab/
- **Fuente oficial Módulo 1:** Microdatos anuales GEIH DANE 2025 (12 meses consolidados, `n = 817,550`, factor oficial `FEX_C18 / 12`).
- **Principio de privacidad:** el sitio web es 100% estático, anónimo y sin backend; únicamente embebe agregados y predicciones estadísticas precalculadas (cero datos personales ni hojas de vida).

---

## Hallazgos clave — Módulo 1 (Neiva Anual 2025)

| Indicador (Neiva, `AREA == '41'`) | Estimación 2025 | Referencia / Contexto verificado |
| :--- | :---: | :--- |
| **Tasa de Desempleo (TD)** | **9.16%** | IC 95% `[8.54%, 9.79%]` · Jóvenes 15–24: `19.41%` · Nacional: `8.89%` |
| **Desajuste `Mujer × Técnica/Tecnológica`** | **18.59%** vs. `9.63%` | Interacción significativa ($p = 0.0128$); `42.0%` concentrado en sector público/salud |
| **Desempleo prolongado (≥ 6 meses)** | **26.8%** | `12.2%` ≥ 1 año · `71.2%` de cesantes salió por terminación de trabajo temporal |
| **Informalidad (Proxy DANE / SS)** | **51.22%** / `51.21%` | IC 95% `[49.95%, 52.49%]` · `4.94%` del total de ocupados en contratos OPS |
| **Mediana salarial mensual (`INGLABO`)** | **\$1.423.500** | `1,00 SMMLV` de 2025 (excluye `P6430 == 6`) · Media ponderada: \$1.875.422 |
| **Penalidad condicional de informalidad** | **-23.2% (p25)** | `-13.3%` en mediana (`p50`) y `-11.0%` en `p75` (controlando horas y demografía) |
| **Brechas condicionales vs. 5 pares** | — | Mejor TD que Ibagué (`+3.23 pp`); menor TD en Villavicencio (`-1.94 pp`) y menor informalidad en Armenia (`-7.69 pp`) |

---

## Arquitectura del repositorio

```text
neiva-economic-lab/
├── src/
│   ├── etl/
│   │   ├── extract_geih_zips.py       # Extractor ZIP reproducible (zipfile Python, UTF-8)
│   │   ├── build_geih_parquet.py      # ETL multi-mes -> Parquet + auditoría de esquema
│   │   ├── inspect_geih.py            # Auditoría inicial de llaves, FEX_C18 y geografía
│   │   └── audit_variables_geih.py    # Cruce automático contra DSO-GEIH-DDT-001
│   └── models/
│       ├── survey_econometrics.py     # Logit + sándwich Binder y QuantReg + Bootstrap
│       ├── train_labor_models.py      # Modelos 1–4 + exportación JSON del Oráculo (64 perfiles)
│       ├── validate_dane_trim.py      # Prueba de Ácido Q4 2025 vs. boletín DANE
│       ├── audit_annual_sample.py     # Auditoría anual 2025 y matrices n_eff_DSI (1D/2D)
│       └── analyze_neiva_deep_dive.py # Análisis sectorial (RAMA2D_R4), P7250 y estacionalidad
├── tests/
│   ├── test_geih_etl.py               # 18 pruebas de integridad multi-mes (12 meses)
│   └── test_labor_models.py           # 5 pruebas econométricas, cuantiles y calibración
├── web/                               # MVP estático React + Vite + TypeScript (GitHub Pages)
│   └── src/data/oraculo_laboral_neiva_2025.json
└── docs/
    ├── SCOPE.md                       # Alcance Fase 1 y reglas de rigor
    ├── geih_variable_map.md           # Mapa verificado de variables GEIH 2025
    ├── auditoria_anual_2025.md        # Tasas anuales y potencia muestral (n_eff_DSI)
    ├── modelos_econometricos_m1.md    # Tablas econométricas completas y calibración
    ├── analisis_sectorial_y_desempleo_neiva_2025.md
    ├── manuscrito_m1_borrador.md      # Borrador v0.1 del documento de trabajo (Módulo 1)
    ├── resumen_ejecutivo_m1.md        # Resumen ejecutivo para crítica experta (USCO / CCH)
    ├── guia_prueba_ciudadana.md       # Protocolo de prueba móvil (10 min) con ciudadanos
    ├── feedback_externo.md            # Bitácora de observaciones externas
    └── ai_log.md                      # Bitácora transparente de uso de IA y validación humana
```

---

## Reproducción local

Los microdatos crudos del DANE (`data/raw/`) y los archivos Parquet (`data/processed/`) están excluidos en `.gitignore` por tamaño y licencia de redistribución. Para reproducir el pipeline completo desde los archivos `.zip` descargados de [DANE ANDA](https://microdatos.dane.gov.co/):

```bash
# 1. Extraer ZIPs mensuales de GEIH 2025 hacia data/raw/geih/2025_MM/
.venv/bin/python src/etl/extract_geih_zips.py --source-dir data/raw/geih_zips

# 2. Construir base anual consolidada (817,550 filas) con auditoría de esquema
.venv/bin/python src/etl/build_geih_parquet.py

# 3. Entrenar modelos econométricos y generar oraculo_laboral_neiva_2025.json
.venv/bin/python src/models/train_labor_models.py

# 4. Ejecutar profundización sectorial, duración de búsqueda y estacionalidad
.venv/bin/python src/models/analyze_neiva_deep_dive.py

# 5. Ejecutar las 23 pruebas unitarias y de integridad
.venv/bin/python -m unittest discover -s tests -v

# 6. Correr la interfaz web estática localmente
npm --prefix web ci
npm --prefix web run dev
```

---

## Reglas de rigor y transparencia

- **Cero afirmaciones causales:** todos los estimadores reflejan asociaciones condicionales sobre cortes transversales repetidos (GEIH 2025).
- **Varianza muestral honesta:** al suprimir el DANE `SEGMENTO` (USM) y el estrato de diseño en los microdatos públicos, los errores estándar conglomerados por vivienda `(MES, DIRECTORIO)` se declaran explícitamente como **cota inferior de la varianza (estimación ligeramente optimista frente al diseño multietápico completo)**.
- **Transparencia nominal (SMMLV 2025 vs. 2026):** los ingresos se presentan en pesos observados de 2025 (`SMMLV 2025 = $1.423.500`) junto con sus múltiplos, sin indexación automática al aumento de 2026 (`$1.750.905`).
- **Bitácora de IA:** cada hito asistido con herramientas de IA y su validación se documenta en [`docs/ai_log.md`](docs/ai_log.md).
