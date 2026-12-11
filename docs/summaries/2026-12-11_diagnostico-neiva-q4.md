# Resumen de tarea — Diagnóstico exploratorio de Neiva Q4 2025

**Fecha:** 2026-12-11  
**Alcance:** Diagnóstico exploratorio sobre `data/processed/geih_2025_trim_oct_dic.parquet` antes de descargar los 12 meses de 2025.

---

## 1. Qué se hizo

### Entregables
- **[diagnose_neiva_q4.py](file:///Users/javier/neiva-economic-lab/src/models/diagnose_neiva_q4.py)**: script exploratorio que descompone la inversión `informal_dane_proxy > informal_ss` en Neiva frente a Ibagué y Armenia, y evalúa brechas laborales y tamaños efectivos (`n_eff`) en Neiva.
- **[ai_log.md](file:///Users/javier/neiva-economic-lab/docs/ai_log.md)**: fila añadida con los hallazgos del diagnóstico.

### Hallazgos clave

#### 1) Descomposición de `Informal DANE Proxy > Informal SS` en Neiva (`+0.05 pp`)
| Ciudad | `InfSS%` | `InfDANE%` | Diff (pp) | `Formal SS & Informal Proxy` (%) | `Informal SS & Formal Proxy` (%) | En `FormSS/InfPrx`: `%Univ/Posg` | En `FormSS/InfPrx`: `%OPS (P6765=1)` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Neiva (41)** | 51.27 | 51.32 | **+0.05** | 2.93 (`n=61`) | **2.88** | **50.0%** | **36.6%** |
| **Ibagué (73)** | 49.20 | 47.70 | -1.49 | 3.42 (`n=65`) | 4.91 | 31.8% | 14.2% |
| **Armenia (63)** | 47.65 | 43.23 | -4.42 | 4.09 (`n=114`) | 8.51 | 28.1% | 13.3% |

- **Explicación dual:**
  1. En Neiva, el grupo **`Formal SS & Informal Proxy`** (`2.93%` de OCI, `4,402` ocupados, 97.1% cuenta propia) está fuertemente concentrado en profesionales **universitarios/posgrado (50.0%)** y contratistas por **honorarios/OPS (`P6765 == 1`, 36.6%**, casi 3× el peso de Ibagué y Armenia), con mediana salarial de \$1,900,000, que cotizan a PILA pero no tienen registro mercantil ni contabilidad formal.
  2. Simultáneamente, el flujo opuesto **`Informal SS & Formal Proxy`** (independientes con registro mercantil/contabilidad que no cotizan a ambos en SS) es mucho menor en Neiva (**2.88%**) que en Ibagué (`4.91%`) y Armenia (`8.51%`), lo que invierte el balance neto.

#### 2) Brechas en Neiva (Oct–Dic 2025) y celdas con `n_eff_DSI < 30`
- **Sexo:** Mujeres `TD 9.21%` (mediana búsqueda `16.0` sem.) vs. Hombres `TD 7.54%` (`12.0` sem.); `informal_ss` similar (`50.45%` vs. `51.95%`); mediana `INGLABO` \$1,423,500 en ambos (`n_eff_DSI`: `88.6` y `88.8`, `OK`).
- **Edad:** `15–24` presenta **`TD 17.19%`** (`n_eff_DSI = 39.6`), `25–34` `11.33%` (`64.0`), `35–54` `6.03%` (`57.5`), y **`55+` `3.67%` (`ALERTA n_eff_DSI = 17.4 < 30`)** con la mayor informalidad SS (`66.30%`).
- **Nivel educativo:** fuerte caída de informalidad SS (`89.01%` Básica o menos → `52.49%` Media → `29.43%` Técnica/Tecnológica → `11.85%` Universitaria/Posgrado) y salto salarial (mediana \$2,500,000 en Universitaria/Posgrado), pero mayor desempleo y duración de búsqueda (`16.0` sem.) en **`Técnica/Tecnológica` (`TD 11.06%`, `ALERTA n_eff_DSI = 23.6 < 30`)** y `Universitaria/Posgrado` (`TD 9.48%`).
- **Justificación cuantitativa para la base anual 2025 (12 meses):** en un solo trimestre, además de 2 celdas unidimensionales en alerta, en cruces bidimensionales del Simulador Laboral caen por debajo de `n_eff_DSI < 30`:
  - `Sexo × Edad`: **6/8** celdas (mediana `n_eff_DSI = 22.5`).
  - `Sexo × Educación`: **7/8** celdas (mediana `21.6`).
  - `Edad × Educación`: **16/16** celdas (mediana `8.2`).

---

## 2. Cómo se hizo

- Script en Polars + NumPy sobre `data/processed/geih_2025_trim_oct_dic.parquet` usando `w_trim = FEX_C18 / 3.0`, medianas ponderadas exactas y tamaño efectivo de Kish (`n_eff = (sum w)^2 / sum(w^2)`).
- Validación ejecutada: `.venv/bin/python src/models/diagnose_neiva_q4.py` (`exit 0`), reproduciendo exactamente `InfSS = 51.27%`, `InfDANE = 51.32%` y totales de `docs/validacion_trim_2025_q4.md`.
