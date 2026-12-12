# Resumen de tarea — Profundización Módulo 1, Borrador de Manuscrito, README raíz y Push a GitHub

**Fecha:** 2026-12-11  
**Alcance:** Análisis sectorial (`RAMA2D_R4`), anatomía del desempleo y duración de búsqueda (`P7250`, `P7430`, `P7450`, `P7360`), estacionalidad Q1–Q4 2025, borrador v0.1 del manuscrito del Módulo 1, `README.md` raíz del repositorio y publicación de toda la documentación en GitHub (`main`).

---

## 1. Qué se hizo

### Entregables creados / actualizados
- **[analyze_neiva_deep_dive.py](file:///Users/javier/neiva-economic-lab/src/models/analyze_neiva_deep_dive.py)** y **[analisis_sectorial_y_desempleo_neiva_2025.md](file:///Users/javier/neiva-economic-lab/docs/analisis_sectorial_y_desempleo_neiva_2025.md)**:
  - **Estructura sectorial (13 ramas CIIU Rev. 4 A.C.):** `Comercio y vehículos` (`19.4%`), `Adm. pública, educación y salud` (`17.3%`, informalidad `10.9%`, mediana \$2.500.000, concentra **`16.8%` de OPS**), `Activ. profesionales y admin.` (`11.7%`, `69.2%` informal), `Construcción` (`11.4%`, `79.3%` informal) y `Alojamiento y comidas` (`9.0%`, `78.5%` informal, `85.6%` en microempresas ≤10).
  - **Lupa `Mujer × Técnica/Tecnológica`:** el **`42.0%`** de las ocupadas se concentra en `Adm. pública, educación y salud` (vs. `23.6%` en hombres técnicos), el **`75.5%`** de las cesantes salió por **terminación de trabajo temporal** (`P7450 == 8`) y el **`19.7%`** de desocupados técnicos/tecnólogos lleva **≥ 1 año** buscando empleo.
  - **Anatomía del desempleo en Neiva (`n = 886`):** `82.1%` cesantes (`71.2%` por trabajo temporal terminado, `48.8%` provenientes de microempresas ≤10) y `17.9%` aspirantes; **`26.8%`** busca hace **≥ 6 meses** y **`12.2%`** hace **≥ 1 año** (el doble que Armenia: `12.8%` y `5.6%`, y casi idéntico a Ibagué: `29.1%` y `14.2%`).
  - **Estacionalidad 2025:** TD estable en Q1–Q3 (`9.48%`, `9.47%`, `9.42%`) con caída estacional en Q4 (`8.30%`).
- **[manuscrito_m1_borrador.md](file:///Users/javier/neiva-economic-lab/docs/manuscrito_m1_borrador.md)**: documento de trabajo v0.1 completo (Resumen, Introducción, Datos/Metodología, Hechos estilizados y estructura sectorial, Anatomía del desempleo, Resultados econométricos, Limitaciones explícitas e Implicaciones/Agenda).
- **[README.md](file:///Users/javier/neiva-economic-lab/README.md)**: portada profesional del repositorio GitHub con enlace al observatorio vivo, tabla de hallazgos 2025, arquitectura, comandos de reproducción y reglas de rigor.
- **[ai_log.md](file:///Users/javier/neiva-economic-lab/docs/ai_log.md)**: fila añadida y subida a `origin/main` junto con los documentos del Paso 2.

---

## 2. Cómo se hizo

- **Procesamiento reproducible:** mapeo completo de `RAMA2D_R4` a las 13 ramas CIIU Rev. 4 A.C. (0 registros sin clasificar), cuantiles ponderados exactos (`p50`, `p75`) y métricas de Kish sobre `data/processed/geih_2025_anual.parquet`.
- **Validaciones ejecutadas:**
  - `.venv/bin/python src/models/analyze_neiva_deep_dive.py` → `exit 0`.
  - `.venv/bin/python -m unittest discover -s tests -v` → **23/23 pruebas `OK`**.
  - `git add` selectivo (`README.md`, `src/models/analyze_neiva_deep_dive.py`, `docs/`) + `git commit` + `git push origin main` (sin tocar `web/` ni disparar rebuild innecesario de GitHub Pages).
