"""Profundización estructural de Neiva (GEIH Anual 2025): sectores, duración de desempleo y estacionalidad.

Genera `docs/analisis_sectorial_y_desempleo_neiva_2025.md` cubriendo:
A. Estructura sectorial (13 grandes ramas CIIU Rev. 4 A.C. a partir de RAMA2D_R4):
   participación en empleo, informalidad DANE/SS, peso OPS, microempresas (<=10),
   mediana salarial, horas semanales; comparativo Neiva vs. Armenia/Villavicencio/Ibagué;
   y lupa sobre el segmento Mujer x Técnica/Tecnológica.
B. Anatomía del desempleo en Neiva (DSI == 1, n = 886): cesantes vs. aspirantes (P7430),
   duración de búsqueda (P7250: mediana, p75, media, >=26 sem., >=52 sem.) vs. 5 pares,
   motivos de salida (P7450) y tamaño de empresa previa (P7360).
C. Estacionalidad trimestral 2025 en Neiva (Q1, Q2, Q3, Q4 con FEX_C18 / 3).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import polars as pl

from src.models.diagnose_neiva_q4 import add_group_columns
from src.models.validate_dane_trim import kish_neff, weighted_median

PARQUET_PATH = ROOT / "data" / "processed" / "geih_2025_anual.parquet"
MD_OUT_PATH = ROOT / "docs" / "analisis_sectorial_y_desempleo_neiva_2025.md"

P7450_LABELS = {
    1: "1. Despido",
    2: "2. Dedicarse a estudiar",
    3: "3. Responsabilidades familiares",
    4: "4. Enfermedad o accidente",
    5: "5. Jubilación o retiro",
    6: "6. Condiciones insatisfactorias",
    7: "7. Cierre o dificultades empresa",
    8: "8. Trabajo temporal terminado",
    9: "9. Otra razón",
}

P7360_GROUPS = {
    1: "1. Solo / micro (1-5)",
    2: "1. Solo / micro (1-5)",
    3: "1. Solo / micro (1-5)",
    4: "2. Pequeña (6-10)",
    5: "3. Pequeña-mediana (11-50)",
    6: "3. Pequeña-mediana (11-50)",
    7: "3. Pequeña-mediana (11-50)",
    8: "4. Grande (51+)",
    9: "4. Grande (51+)",
    10: "4. Grande (51+)",
}

SIX_CITIES = [
    ("41", "Neiva (41)"),
    ("73", "Ibagué (73)"),
    ("63", "Armenia (63)"),
    ("19", "Popayán (19)"),
    ("50", "Villavicencio (50)"),
    ("20", "Valledupar (20)"),
]


def weighted_quantile(values: np.ndarray, weights: np.ndarray, q: float) -> float:
    if len(values) == 0:
        return float("nan")
    order = np.argsort(values)
    v_s = values[order]
    w_s = weights[order]
    cum = np.cumsum(w_s)
    idx = int(np.searchsorted(cum, q * cum[-1], side="left"))
    idx = min(idx, len(v_s) - 1)
    return float(v_s[idx])


def map_ciiu_rama(col_name: str = "RAMA2D_R4") -> pl.Expr:
    code = pl.col(col_name).cast(pl.Int64, strict=False)
    return (
        pl.when((code >= 1) & (code <= 3))
        .then(pl.lit("Agropecuario"))
        .when((code >= 5) & (code <= 9))
        .then(pl.lit("Minas y canteras"))
        .when((code >= 10) & (code <= 33))
        .then(pl.lit("Industria manufacturera"))
        .when((code >= 35) & (code <= 39))
        .then(pl.lit("Electricidad, gas y agua"))
        .when((code >= 41) & (code <= 43))
        .then(pl.lit("Construcción"))
        .when((code >= 45) & (code <= 47))
        .then(pl.lit("Comercio y vehículos"))
        .when((code >= 49) & (code <= 53))
        .then(pl.lit("Transporte y almacenamiento"))
        .when((code >= 55) & (code <= 56))
        .then(pl.lit("Alojamiento y comidas"))
        .when((code >= 58) & (code <= 63))
        .then(pl.lit("Información y comunicaciones"))
        .when((code >= 64) & (code <= 68))
        .then(pl.lit("Financiero e inmobiliario"))
        .when((code >= 69) & (code <= 82))
        .then(pl.lit("Activ. profesionales y admin."))
        .when((code >= 84) & (code <= 88))
        .then(pl.lit("Adm. pública, educación y salud"))
        .when((code >= 90) & (code <= 99))
        .then(pl.lit("Artísticas y otros servicios"))
        .otherwise(pl.lit("Sin clasificar"))
        .alias("rama_ciiu")
    )


def compute_sector_table(df_oci: pl.DataFrame) -> list[dict]:
    tot_w = float(df_oci["w_anual"].sum())
    ramas = sorted(df_oci["rama_ciiu"].unique().to_list())
    rows: list[dict] = []
    for rama in ramas:
        g = df_oci.filter(pl.col("rama_ciiu") == rama)
        gw = float(g["w_anual"].sum())
        share = 100.0 * gw / tot_w
        inf_d = 100.0 * float(g.filter(pl.col("informal_dane_proxy"))["w_anual"].sum()) / gw
        inf_s = 100.0 * float(g.filter(pl.col("informal_ss"))["w_anual"].sum()) / gw
        ops = 100.0 * float(g.filter(pl.col("es_ops_independiente"))["w_anual"].sum()) / gw
        micro = 100.0 * float(g.filter(pl.col("P3069").is_in([1, 2, 3, 4]))["w_anual"].sum()) / gw

        ing = g.filter((pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null())
        med_ing = weighted_median(ing["INGLABO"].to_numpy(), ing["w_anual"].to_numpy())
        med_hrs = weighted_median(g["P6800"].to_numpy(), g["w_anual"].to_numpy())

        rows.append(
            {
                "rama": rama,
                "n_oci": g.height,
                "oci_k": gw / 1000.0,
                "share_pct": share,
                "inf_dane_pct": inf_d,
                "inf_ss_pct": inf_s,
                "ops_pct": ops,
                "micro_pct": micro,
                "med_ing": med_ing,
                "med_hrs": med_hrs,
            }
        )
    rows.sort(key=lambda r: r["share_pct"], reverse=True)
    return rows


def compute_duration_stats(df_dsi: pl.DataFrame) -> dict:
    valid = df_dsi.filter(pl.col("P7250").is_not_null())
    vals = valid["P7250"].to_numpy().astype(np.float64)
    w = valid["w_anual"].to_numpy().astype(np.float64)
    tot_w = float(np.sum(w))
    if len(vals) == 0 or tot_w <= 0:
        return {"n": 0, "med": float("nan"), "p75": float("nan"), "mean": float("nan"), "ge26": float("nan"), "ge52": float("nan")}
    return {
        "n": len(vals),
        "med": weighted_quantile(vals, w, 0.50),
        "p75": weighted_quantile(vals, w, 0.75),
        "mean": float(np.sum(vals * w) / tot_w),
        "ge26": 100.0 * float(np.sum(w[vals >= 26.0]) / tot_w),
        "ge52": 100.0 * float(np.sum(w[vals >= 52.0]) / tot_w),
    }


def main() -> None:
    df = pl.read_parquet(PARQUET_PATH)
    df = df.with_columns(
        [
            (pl.col("FEX_C18") / 12.0).alias("w_anual"),
            map_ciiu_rama("RAMA2D_R4"),
            pl.when(pl.col("MES").is_in(["01", "02", "03"]))
            .then(pl.lit("Q1 (Ene–Mar)"))
            .when(pl.col("MES").is_in(["04", "05", "06"]))
            .then(pl.lit("Q2 (Abr–Jun)"))
            .when(pl.col("MES").is_in(["07", "08", "09"]))
            .then(pl.lit("Q3 (Jul–Sep)"))
            .otherwise(pl.lit("Q4 (Oct–Dic)"))
            .alias("trimestre"),
        ]
    )
    df = add_group_columns(df)

    neiva = df.filter(pl.col("AREA") == "41")
    neiva_oci = neiva.filter(pl.col("OCI") == 1)
    neiva_dsi = neiva.filter(pl.col("DSI") == 1)

    unclassified = int(neiva_oci.filter(pl.col("rama_ciiu") == "Sin clasificar").height)
    if unclassified > 0:
        raise ValueError(f"Se encontraron {unclassified} registros sin clasificar en RAMA2D_R4")

    # === A1. Estructura sectorial Neiva ===
    neiva_sectors = compute_sector_table(neiva_oci)

    # === A2. Comparativo sectorial Neiva vs Armenia, Villavicencio e Ibagué ===
    comp_cities = [("41", "Neiva"), ("63", "Armenia"), ("50", "Villavicencio"), ("73", "Ibagué")]
    city_sector_map: dict[str, dict[str, dict]] = {}
    for code, cname in comp_cities:
        sub_oci = df.filter((pl.col("AREA") == code) & (pl.col("OCI") == 1))
        city_sector_map[cname] = {r["rama"]: r for r in compute_sector_table(sub_oci)}

    # === A3. Lupa Mujer x Técnica/Tecnológica ===
    tec_oci = neiva_oci.filter(pl.col("nivel_edu") == "3. Técnica/Tecnológica")
    tec_m_oci = tec_oci.filter(pl.col("sexo") == "2. Mujer")
    tec_h_oci = tec_oci.filter(pl.col("sexo") == "1. Hombre")
    tec_m_sectors = compute_sector_table(tec_m_oci)[:6]
    tec_h_sectors = compute_sector_table(tec_h_oci)[:6]

    tec_m_dsi = neiva_dsi.filter(
        (pl.col("nivel_edu") == "3. Técnica/Tecnológica") & (pl.col("sexo") == "2. Mujer")
    )
    tec_m_ces_w = float(tec_m_dsi.filter(pl.col("P7430") == 1)["w_anual"].sum())
    tec_m_tot_w = float(tec_m_dsi["w_anual"].sum())
    tec_m_motivos = (
        tec_m_dsi.filter(pl.col("P7430") == 1)
        .group_by("P7450")
        .agg(pl.len().alias("n"), pl.col("w_anual").sum().alias("w"))
        .with_columns((pl.col("w") * 100.0 / tec_m_ces_w).alias("pct"))
        .sort("w", descending=True)
        .to_dicts()
    )

    # === B1. Cesantes vs Aspirantes en Neiva ===
    ces_rows: list[dict] = []
    for dim_lbl, col in (("Total", None), ("Sexo", "sexo"), ("Edad", "grupo_edad"), ("Educación", "nivel_edu")):
        if col is None:
            tot_w = float(neiva_dsi["w_anual"].sum())
            ces_w = float(neiva_dsi.filter(pl.col("P7430") == 1)["w_anual"].sum())
            st = compute_duration_stats(neiva_dsi)
            ces_rows.append(
                {
                    "dim": "Total",
                    "cat": "Neiva (41)",
                    "n_dsi": neiva_dsi.height,
                    "pct_ces": 100.0 * ces_w / tot_w,
                    "pct_asp": 100.0 * (1.0 - ces_w / tot_w),
                    **st,
                }
            )
        else:
            for cat in sorted(neiva_dsi[col].drop_nulls().unique().to_list()):
                g = neiva_dsi.filter(pl.col(col) == cat)
                gw = float(g["w_anual"].sum())
                ces_w = float(g.filter(pl.col("P7430") == 1)["w_anual"].sum())
                st = compute_duration_stats(g)
                ces_rows.append(
                    {
                        "dim": dim_lbl,
                        "cat": cat,
                        "n_dsi": g.height,
                        "pct_ces": 100.0 * ces_w / gw,
                        "pct_asp": 100.0 * (1.0 - ces_w / gw),
                        **st,
                    }
                )

    # Duración por cesante vs aspirante
    dur_ces = compute_duration_stats(neiva_dsi.filter(pl.col("P7430") == 1))
    dur_asp = compute_duration_stats(neiva_dsi.filter(pl.col("P7430") == 2))

    # === B2. Duración comparativa en las 6 ciudades ===
    city_dur_rows: list[dict] = []
    for code, cname in SIX_CITIES:
        sub_dsi = df.filter((pl.col("AREA") == code) & (pl.col("DSI") == 1))
        tot_w = float(sub_dsi["w_anual"].sum())
        ces_w = float(sub_dsi.filter(pl.col("P7430") == 1)["w_anual"].sum())
        st = compute_duration_stats(sub_dsi)
        city_dur_rows.append({"ciudad": cname, "pct_ces": 100.0 * ces_w / tot_w, **st})

    # === B3. Motivos de salida (P7450) y tamaño última empresa (P7360) en cesantes Neiva ===
    neiva_ces = neiva_dsi.filter(pl.col("P7430") == 1)
    tot_ces_w = float(neiva_ces["w_anual"].sum())
    motivos_all = (
        neiva_ces.group_by("P7450")
        .agg(pl.len().alias("n"), pl.col("w_anual").sum().alias("w"))
        .with_columns((pl.col("w") * 100.0 / tot_ces_w).alias("pct"))
        .sort("w", descending=True)
        .to_dicts()
    )

    neiva_ces_tam = neiva_ces.with_columns(
        pl.col("P7360").replace_strict(P7360_GROUPS, default="Sin dato").alias("tam_prev")
    )
    tam_prev_rows = (
        neiva_ces_tam.group_by("tam_prev")
        .agg(pl.len().alias("n"), pl.col("w_anual").sum().alias("w"))
        .with_columns((pl.col("w") * 100.0 / tot_ces_w).alias("pct"))
        .sort("tam_prev")
        .to_dicts()
    )

    # === C. Estacionalidad Trimestral 2025 en Neiva ===
    q_rows: list[dict] = []
    for q_lbl in ("Q1 (Ene–Mar)", "Q2 (Abr–Jun)", "Q3 (Jul–Sep)", "Q4 (Oct–Dic)"):
        sub = neiva.filter(pl.col("trimestre") == q_lbl).with_columns((pl.col("FEX_C18") / 3.0).alias("wq"))
        pet = float(sub.filter(pl.col("PET") == 1)["wq"].sum())
        ft = float(sub.filter(pl.col("FT") == 1)["wq"].sum())
        oci_df = sub.filter(pl.col("OCI") == 1)
        dsi_df = sub.filter(pl.col("DSI") == 1)
        oci = float(oci_df["wq"].sum())
        dsi = float(dsi_df["wq"].sum())
        inf_d = 100.0 * float(oci_df.filter(pl.col("informal_dane_proxy"))["wq"].sum()) / oci
        ops = 100.0 * float(oci_df.filter(pl.col("es_ops_independiente"))["wq"].sum()) / oci
        ing = oci_df.filter((pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null())
        med_ing = weighted_median(ing["INGLABO"].to_numpy(), ing["wq"].to_numpy())
        neff_dsi = kish_neff(dsi_df["wq"].to_numpy())
        q_rows.append(
            {
                "trimestre": q_lbl,
                "tgp": 100.0 * ft / pet,
                "to": 100.0 * oci / pet,
                "td": 100.0 * dsi / ft,
                "inf_dane": inf_d,
                "ops": ops,
                "med_ing": med_ing,
                "n_dsi": dsi_df.height,
                "neff_dsi": neff_dsi,
            }
        )

    # === Construir reporte Markdown ===
    lines: list[str] = []
    lines.append("# Análisis Sectorial, Anatomía del Desempleo y Estacionalidad — Neiva 2025 (GEIH)")
    lines.append("")
    lines.append("**Fuente:** `data/processed/geih_2025_anual.parquet` (12 meses, `FEX_C18 / 12` anual y `FEX_C18 / 3` trimestral).  ")
    lines.append("**Script reproducible:** `src/models/analyze_neiva_deep_dive.py`.")
    lines.append("")

    lines.append("## 1. Estructura sectorial del empleo en Neiva (`RAMA2D_R4` → CIIU Rev. 4 A.C.)")
    lines.append("")
    lines.append("| Rama económica | `n` OCI | OCI (miles) | % Empleo | Inf. DANE (%) | Inf. SS (%) | OPS (%) | Microemp. ≤10 (%) | Mediana INGLABO | Med. horas |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for r in neiva_sectors:
        lines.append(
            f"| {r['rama']} | {r['n_oci']:,d} | {r['oci_k']:.1f} | {r['share_pct']:.2f} | "
            f"{r['inf_dane_pct']:.1f} | {r['inf_ss_pct']:.1f} | {r['ops_pct']:.1f} | "
            f"{r['micro_pct']:.1f} | {r['med_ing']:,.0f} | {r['med_hrs']:.0f} |"
        )

    lines.append("")
    lines.append("### Comparativo sectorial: Neiva vs. Armenia, Villavicencio e Ibagué (Top 8 ramas de Neiva)")
    lines.append("")
    lines.append("| Rama económica | Neiva % (Inf%) | Armenia % (Inf%) | Villavicencio % (Inf%) | Ibagué % (Inf%) |")
    lines.append("| :--- | :---: | :---: | :---: | :---: |")
    for r in neiva_sectors[:8]:
        rn = r["rama"]
        cells = []
        for _, cname in comp_cities:
            cr = city_sector_map[cname].get(rn)
            if cr:
                cells.append(f"{cr['share_pct']:.1f}% ({cr['inf_dane_pct']:.1f}%)")
            else:
                cells.append("—")
        lines.append(f"| {rn} | " + " | ".join(cells) + " |")

    lines.append("")
    lines.append("### Lupa sobre el desajuste estructural `Mujer × Técnica/Tecnológica` en Neiva")
    lines.append("")
    lines.append(
        f"En las mujeres técnicas/tecnólogas desocupadas (`n = {tec_m_dsi.height}`), el **{100.0*tec_m_ces_w/tec_m_tot_w:.1f}%** son cesantes con experiencia previa. "
        f"Principales ramas donde trabajan las ocupadas (`n = {tec_m_oci.height}`) vs. hombres técnicos/tecnólogos (`n = {tec_h_oci.height}`):"
    )
    lines.append("")
    lines.append("**Mujeres Técnica/Tecnológica (Top 6 ramas):** " + " · ".join(f"{r['rama']} ({r['share_pct']:.1f}%, Inf {r['inf_dane_pct']:.0f}%)" for r in tec_m_sectors))
    lines.append("")
    lines.append("**Hombres Técnica/Tecnológica (Top 6 ramas):** " + " · ".join(f"{r['rama']} ({r['share_pct']:.1f}%, Inf {r['inf_dane_pct']:.0f}%)" for r in tec_h_sectors))
    lines.append("")
    lines.append("**Motivos de salida (`P7450`) de mujeres técnicas/tecnólogas cesantes:** " + " · ".join(f"{P7450_LABELS.get(m['P7450'], m['P7450'])} ({m['pct']:.1f}%, n={m['n']})" for m in tec_m_motivos[:5]))

    lines.append("")
    lines.append("## 2. Anatomía del desempleo y duración de búsqueda (`P7250`, `P7430`) en Neiva")
    lines.append("")
    lines.append("| Dimensión | Categoría | `n` DSI | % Cesantes | % Aspirantes | Mediana sem. | p75 sem. | Media sem. | ≥26 sem. (%) | ≥52 sem. (%) |")
    lines.append("| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for r in ces_rows:
        lines.append(
            f"| {r['dim']} | {r['cat']} | {r['n_dsi']:,d} | {r['pct_ces']:.1f} | {r['pct_asp']:.1f} | "
            f"{r['med']:.1f} | {r['p75']:.1f} | {r['mean']:.1f} | {r['ge26']:.1f} | {r['ge52']:.1f} |"
        )
    lines.append("")
    lines.append(
        f"- **Cesantes (`n = {dur_ces['n']}`):** mediana `{dur_ces['med']:.1f}` sem., p75 `{dur_ces['p75']:.1f}` sem., media `{dur_ces['mean']:.1f}` sem., ≥26 sem. `{dur_ces['ge26']:.1f}%`, ≥52 sem. `{dur_ces['ge52']:.1f}%`."
    )
    lines.append(
        f"- **Aspirantes / primer empleo (`n = {dur_asp['n']}`):** mediana `{dur_asp['med']:.1f}` sem., p75 `{dur_asp['p75']:.1f}` sem., media `{dur_asp['mean']:.1f}` sem., ≥26 sem. `{dur_asp['ge26']:.1f}%`, ≥52 sem. `{dur_asp['ge52']:.1f}%`."
    )

    lines.append("")
    lines.append("### Duración de búsqueda comparada: Neiva vs. 5 ciudades pares (2025)")
    lines.append("")
    lines.append("| Ciudad | `n` DSI válido | % Cesantes | Mediana (sem.) | p75 (sem.) | Media (sem.) | ≥26 sem. (%) | ≥52 sem. (%) |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for r in city_dur_rows:
        lines.append(
            f"| {r['ciudad']} | {r['n']:,d} | {r['pct_ces']:.1f} | {r['med']:.1f} | {r['p75']:.1f} | "
            f"{r['mean']:.1f} | {r['ge26']:.1f} | {r['ge52']:.1f} |"
        )

    lines.append("")
    lines.append("### Motivo de salida (`P7450`) y tamaño de última empresa (`P7360`) en cesantes de Neiva (`n = 722`)")
    lines.append("")
    lines.append("| Motivo de salida (`P7450`) | `n` | % Ponderado |")
    lines.append("| :--- | ---: | ---: |")
    for m in motivos_all:
        lines.append(f"| {P7450_LABELS.get(m['P7450'], str(m['P7450']))} | {m['n']:,d} | {m['pct']:.1f}% |")

    lines.append("")
    lines.append("| Tamaño última empresa (`P7360`) | `n` | % Ponderado |")
    lines.append("| :--- | ---: | ---: |")
    for t in tam_prev_rows:
        lines.append(f"| {t['tam_prev']} | {t['n']:,d} | {t['pct']:.1f}% |")

    lines.append("")
    lines.append("## 3. Estacionalidad trimestral 2025 en Neiva (`FEX_C18 / 3`)")
    lines.append("")
    lines.append("| Trimestre 2025 | TGP (%) | TO (%) | TD (%) | Inf. DANE (%) | OPS (%) | Mediana INGLABO | `n` DSI | `n_eff` DSI |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for q in q_rows:
        lines.append(
            f"| {q['trimestre']} | {q['tgp']:.2f} | {q['to']:.2f} | {q['td']:.2f} | "
            f"{q['inf_dane']:.2f} | {q['ops']:.2f} | {q['med_ing']:,.0f} | {q['n_dsi']:,d} | {q['neff_dsi']:.1f} |"
        )
    lines.append("")

    md_text = "\n".join(lines)
    MD_OUT_PATH.write_text(md_text, encoding="utf-8")

    # Resumen en consola
    print("=" * 98)
    print("PROFUNDIZACIÓN NEIVA 2025 — SECTORES, DESEMPLEO Y ESTACIONALIDAD")
    print("=" * 98)
    print("\n[Top 6 ramas en Neiva (% empleo | Inf DANE% | Micro<=10% | Mediana INGLABO)]")
    for r in neiva_sectors[:6]:
        print(
            f"  {r['rama']:<34} {r['share_pct']:>5.1f}% | Inf={r['inf_dane_pct']:>5.1f}% | "
            f"OPS={r['ops_pct']:>4.1f}% | Micro={r['micro_pct']:>5.1f}% | Med=${r['med_ing']:>9,.0f}"
        )
    print("\n[Duración búsqueda (P7250) — 6 ciudades]")
    for r in city_dur_rows:
        print(
            f"  {r['ciudad']:<20} Ces={r['pct_ces']:>5.1f}% | Med={r['med']:>4.1f}s | p75={r['p75']:>4.1f}s | "
            f"Mean={r['mean']:>4.1f}s | >=26s={r['ge26']:>4.1f}% | >=52s={r['ge52']:>4.1f}%"
        )
    print("\n[Top 4 motivos salida cesantes Neiva (P7450)]")
    for m in motivos_all[:4]:
        print(f"  {P7450_LABELS.get(m['P7450'], str(m['P7450'])):<34} n={m['n']:>3,d} ({m['pct']:>5.1f}%)")
    print("\n[Estacionalidad trimestral Neiva 2025]")
    for q in q_rows:
        print(
            f"  {q['trimestre']:<14} TGP={q['tgp']:>5.2f}% | TO={q['to']:>5.2f}% | TD={q['td']:>5.2f}% | "
            f"Inf={q['inf_dane']:>5.2f}% | Med=${q['med_ing']:>9,.0f}"
        )
    print(f"\nReporte guardado en: {MD_OUT_PATH}")


if __name__ == "__main__":
    main()
