"""Análisis comparativo GEIH 2025 vs. 2026 — Choque del SMMLV (+23%) en Neiva.

Compara exactamente los mismos 9 meses consecutivos disponibles en 2026
(Ene–Sep) contra los mismos 9 meses de 2025 (`w_9m = FEX_C18 / 9.0`), más
los tres trimestres calendario completos disponibles: Q1 (Ene–Mar),
Q2 (Abr–Jun) y Q3 (Jul–Sep) con `w_trim = FEX_C18 / 3.0`.

Genera `docs/analisis_choque_smmlv_2026.md` con 4 bloques:
1. Balance macro-laboral (Total Nacional, Neiva y 5 ciudades pares) + inferencia
   conglomerada por vivienda (MES, DIRECTORIO) para Neiva.
2. Prueba directa de traspaso del SMMLV (+23,0%: $1.423.500 -> $1.750.905) por
   segmento ocupacional y distribución alrededor del salario mínimo (bunching).
3. Impacto demográfico (sexo, edad, educación, Mujer x Técnica/Tecnológica) y
   sectorial (Top 8 ramas CIIU) en Neiva.
4. Trayectoria trimestral completa Q1 y Q3 (2025 vs. 2026) en Neiva.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import polars as pl
from scipy.stats import norm

from src.models.analyze_neiva_deep_dive import map_ciiu_rama, weighted_quantile
from src.models.diagnose_neiva_q4 import add_group_columns
from src.models.validate_dane_trim import DOMAINS, clustered_ratio_se, kish_neff, weighted_median

PARQUET_2025 = ROOT / "data" / "processed" / "geih_2025_anual.parquet"
PARQUET_2026 = ROOT / "data" / "processed" / "geih_2026_9m.parquet"
MD_OUT_PATH = ROOT / "docs" / "analisis_choque_smmlv_2026.md"

MONTHS_9 = [f"{m:02d}" for m in range(1, 10)]
SMMLV_2025 = 1_423_500.0
SMMLV_2026 = 1_750_905.0
SMMLV_PCT_CHANGE = 100.0 * (SMMLV_2026 / SMMLV_2025 - 1.0)


def fmt_cop(val: float) -> str:
    if math.isnan(val):
        return "N/D"
    return "${:,.0f}".format(val).replace(",", ".")


def fmt_pct(val: float, decimals: int = 2) -> str:
    if math.isnan(val):
        return "N/D"
    return f"{val:.{decimals}f}%"


def fmt_delta_pp(val: float) -> str:
    if math.isnan(val):
        return "N/D"
    sign = "+" if val >= 0 else ""
    return f"{sign}{val:.2f} pp"


def fmt_delta_pct(val: float) -> str:
    if math.isnan(val):
        return "N/D"
    sign = "+" if val >= 0 else ""
    return f"{sign}{val:.1f}%"


def pct_change(v25: float, v26: float) -> float:
    if math.isnan(v25) or math.isnan(v26) or v25 == 0:
        return float("nan")
    return 100.0 * (v26 / v25 - 1.0)


def weighted_mean(values: np.ndarray, weights: np.ndarray) -> float:
    if len(values) == 0:
        return float("nan")
    w_sum = float(np.sum(weights))
    if w_sum <= 0:
        return float("nan")
    return float(np.sum(values * weights) / w_sum)


def compute_domain_metrics(df_domain: pl.DataFrame, weight_col: str) -> dict[str, float]:
    pt = float(df_domain.filter(pl.col("PT") == 1)[weight_col].sum())
    pet = float(df_domain.filter(pl.col("PET") == 1)[weight_col].sum())
    ft = float(df_domain.filter(pl.col("FT") == 1)[weight_col].sum())
    oci = float(df_domain.filter(pl.col("OCI") == 1)[weight_col].sum())
    dsi = float(df_domain.filter(pl.col("DSI") == 1)[weight_col].sum())

    tgp = 100.0 * ft / pet if pet > 0 else float("nan")
    to = 100.0 * oci / pet if pet > 0 else float("nan")
    td = 100.0 * dsi / ft if ft > 0 else float("nan")

    df_oci = df_domain.filter(pl.col("OCI") == 1)
    inf_dane = (
        100.0 * float(df_oci.filter(pl.col("informal_dane_proxy"))[weight_col].sum()) / oci
        if oci > 0
        else float("nan")
    )
    inf_ss = (
        100.0 * float(df_oci.filter(pl.col("informal_ss"))[weight_col].sum()) / oci
        if oci > 0
        else float("nan")
    )
    ops_pct = (
        100.0 * float(df_oci.filter(pl.col("es_ops_independiente"))[weight_col].sum()) / oci
        if oci > 0
        else float("nan")
    )

    df_ing = df_oci.filter((pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null())
    ing_vals = df_ing["INGLABO"].to_numpy()
    ing_w = df_ing[weight_col].to_numpy()
    med_ing = weighted_median(ing_vals, ing_w)
    mean_ing = weighted_mean(ing_vals, ing_w)

    dsi_w = df_domain.filter(pl.col("DSI") == 1)[weight_col].to_numpy()
    neff_dsi = kish_neff(dsi_w)
    n_dsi = len(dsi_w)

    return {
        "pt": pt,
        "pet": pet,
        "ft": ft,
        "oci": oci,
        "dsi": dsi,
        "tgp": tgp,
        "to": to,
        "td": td,
        "inf_dane": inf_dane,
        "inf_ss": inf_ss,
        "ops_pct": ops_pct,
        "med_ing": med_ing,
        "mean_ing": mean_ing,
        "neff_dsi": neff_dsi,
        "n_dsi": float(n_dsi),
    }


def compare_clustered_indicator(
    df25: pl.DataFrame,
    df26: pl.DataFrame,
    num_expr: pl.Expr,
    den_expr: pl.Expr,
    weight_col: str,
    label: str,
) -> dict[str, float | str]:
    r25 = clustered_ratio_se(df25, num_expr, den_expr, weight_col=weight_col, n_boot=1000, seed=42)
    r26 = clustered_ratio_se(df26, num_expr, den_expr, weight_col=weight_col, n_boot=1000, seed=43)
    diff_pp = r26["est_pct"] - r25["est_pct"]
    se_diff = math.sqrt(r25["se_taylor_pp"] ** 2 + r26["se_taylor_pp"] ** 2)
    z_stat = diff_pp / se_diff if se_diff > 0 else float("nan")
    p_val = float(2.0 * norm.sf(abs(z_stat))) if not math.isnan(z_stat) else float("nan")
    ci_low = diff_pp - 1.96 * se_diff
    ci_high = diff_pp + 1.96 * se_diff
    return {
        "label": label,
        "est_25": r25["est_pct"],
        "se_25": r25["se_taylor_pp"],
        "boot_25": r25["se_boot_pp"],
        "est_26": r26["est_pct"],
        "se_26": r26["se_taylor_pp"],
        "boot_26": r26["se_boot_pp"],
        "diff_pp": diff_pp,
        "se_diff": se_diff,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "z_stat": z_stat,
        "p_val": p_val,
        "clusters_25": r25["n_clusters"],
        "clusters_26": r26["n_clusters"],
    }


def compute_wage_segment(df_oci_rem: pl.DataFrame, weight_col: str, smmlv: float) -> dict[str, float]:
    n_obs = df_oci_rem.height
    vals = df_oci_rem["INGLABO"].to_numpy()
    w = df_oci_rem[weight_col].to_numpy()
    p25 = weighted_quantile(vals, w, 0.25)
    p50 = weighted_quantile(vals, w, 0.50)
    p75 = weighted_quantile(vals, w, 0.75)
    mean_v = weighted_mean(vals, w)
    w_sum = float(np.sum(w))
    return {
        "n": float(n_obs),
        "w_sum": w_sum,
        "p25": p25,
        "p50": p50,
        "p75": p75,
        "mean": mean_v,
        "p50_smmlv": p50 / smmlv if not math.isnan(p50) else float("nan"),
    }


def compute_bunching(df_oci_rem: pl.DataFrame, weight_col: str, smmlv: float) -> dict[str, float]:
    vals = df_oci_rem["INGLABO"].to_numpy()
    w = df_oci_rem[weight_col].to_numpy()
    tot_w = float(np.sum(w))
    if tot_w <= 0:
        return {"lt_095": float("nan"), "band_100": float("nan"), "mid_150": float("nan"), "gt_150": float("nan")}
    ratio = vals / smmlv
    b1 = 100.0 * float(np.sum(w[ratio < 0.95])) / tot_w
    b2 = 100.0 * float(np.sum(w[(ratio >= 0.95) & (ratio <= 1.05)])) / tot_w
    b3 = 100.0 * float(np.sum(w[(ratio > 1.05) & (ratio <= 1.50)])) / tot_w
    b4 = 100.0 * float(np.sum(w[ratio > 1.50])) / tot_w
    return {"lt_095": b1, "band_100": b2, "mid_150": b3, "gt_150": b4}


def compute_group_comparison(
    df25: pl.DataFrame,
    df26: pl.DataFrame,
    group_col: str,
    group_values: list[str],
    weight_col: str,
) -> list[dict]:
    rows: list[dict] = []
    for val in group_values:
        g25 = df25.filter(pl.col(group_col) == val)
        g26 = df26.filter(pl.col(group_col) == val)
        m25 = compute_domain_metrics(g25, weight_col)
        m26 = compute_domain_metrics(g26, weight_col)
        rows.append(
            {
                "grupo": val,
                "td_25": m25["td"],
                "td_26": m26["td"],
                "td_dpp": m26["td"] - m25["td"],
                "neff_dsi_26": m26["neff_dsi"],
                "inf_25": m25["inf_dane"],
                "inf_26": m26["inf_dane"],
                "inf_dpp": m26["inf_dane"] - m25["inf_dane"],
                "med_25": m25["med_ing"],
                "med_26": m26["med_ing"],
                "med_dpct": pct_change(m25["med_ing"], m26["med_ing"]),
            }
        )
    return rows


def main() -> None:
    df25_full = pl.read_parquet(PARQUET_2025)
    df26_full = pl.read_parquet(PARQUET_2026)

    # Ventana comparable exacta: 9 meses consecutivos (Ene-Sep)
    df25_9m = (
        df25_full.filter(pl.col("MES").is_in(MONTHS_9))
        .with_columns((pl.col("FEX_C18") / 9.0).alias("w_9m"))
    )
    df26_9m = (
        df26_full.filter(pl.col("MES").is_in(MONTHS_9))
        .with_columns((pl.col("FEX_C18") / 9.0).alias("w_9m"))
    )

    # ------------------------------------------------------------------
    # BLOQUE 1: Balance macro-laboral 2025 vs. 2026 (7 dominios)
    # ------------------------------------------------------------------
    macro_rows: list[dict] = []
    for name, area in DOMAINS:
        d25 = df25_9m if area is None else df25_9m.filter(pl.col("AREA") == area)
        d26 = df26_9m if area is None else df26_9m.filter(pl.col("AREA") == area)
        m25 = compute_domain_metrics(d25, "w_9m")
        m26 = compute_domain_metrics(d26, "w_9m")
        macro_rows.append(
            {
                "dominio": name,
                "area": area,
                "m25": m25,
                "m26": m26,
            }
        )

    neiva25_9m = df25_9m.filter(pl.col("AREA") == "41")
    neiva26_9m = df26_9m.filter(pl.col("AREA") == "41")

    inf_tests = [
        compare_clustered_indicator(
            neiva25_9m,
            neiva26_9m,
            pl.col("DSI") == 1,
            pl.col("FT") == 1,
            weight_col="w_9m",
            label="Tasa de Desempleo (TD)",
        ),
        compare_clustered_indicator(
            neiva25_9m,
            neiva26_9m,
            (pl.col("OCI") == 1) & pl.col("informal_dane_proxy").fill_null(False),
            pl.col("OCI") == 1,
            weight_col="w_9m",
            label="Informalidad DANE Proxy",
        ),
        compare_clustered_indicator(
            neiva25_9m,
            neiva26_9m,
            (pl.col("OCI") == 1) & pl.col("informal_ss").fill_null(False),
            pl.col("OCI") == 1,
            weight_col="w_9m",
            label="Informalidad Seguridad Social",
        ),
    ]

    # ------------------------------------------------------------------
    # BLOQUE 2: Traspaso SMMLV +23% y bunching en Neiva
    # ------------------------------------------------------------------
    rem25 = neiva25_9m.filter(
        (pl.col("OCI") == 1) & (pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null()
    )
    rem26 = neiva26_9m.filter(
        (pl.col("OCI") == 1) & (pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null()
    )

    asal_cond = pl.col("P6430").is_in([1, 2, 3, 7])
    indep_cond = pl.col("P6430").is_in([4, 5])
    formal_cond = ~pl.col("informal_dane_proxy").fill_null(True)
    inf_cond = pl.col("informal_dane_proxy").fill_null(False)

    segments: list[tuple[str, pl.Expr]] = [
        ("Total ocupados remunerados", pl.lit(True)),
        ("Asalariados formales (DANE Proxy)", asal_cond & formal_cond),
        ("Asalariados informales (DANE Proxy)", asal_cond & inf_cond),
        ("Independientes / patronos formales", indep_cond & formal_cond),
        ("Subgrupo OPS independientes", pl.col("es_ops_independiente").fill_null(False)),
        ("Independientes / patronos informales", indep_cond & inf_cond),
    ]

    wage_rows: list[dict] = []
    for seg_name, cond in segments:
        s25 = compute_wage_segment(rem25.filter(cond), "w_9m", SMMLV_2025)
        s26 = compute_wage_segment(rem26.filter(cond), "w_9m", SMMLV_2026)
        dp25 = pct_change(s25["p25"], s26["p25"])
        dp50 = pct_change(s25["p50"], s26["p50"])
        dp75 = pct_change(s25["p75"], s26["p75"])
        dmean = pct_change(s25["mean"], s26["mean"])
        passthrough = (dp50 / SMMLV_PCT_CHANGE) * 100.0 if not math.isnan(dp50) else float("nan")
        wage_rows.append(
            {
                "segmento": seg_name,
                "s25": s25,
                "s26": s26,
                "dp25": dp25,
                "dp50": dp50,
                "dp75": dp75,
                "dmean": dmean,
                "passthrough": passthrough,
            }
        )

    bunching_groups: list[tuple[str, pl.Expr]] = [
        ("Total ocupados remunerados", pl.lit(True)),
        ("Formales (DANE Proxy)", formal_cond),
        ("Asalariados formales", asal_cond & formal_cond),
        ("Informales (DANE Proxy)", inf_cond),
    ]
    bunching_rows: list[dict] = []
    for b_name, cond in bunching_groups:
        b25 = compute_bunching(rem25.filter(cond), "w_9m", SMMLV_2025)
        b26 = compute_bunching(rem26.filter(cond), "w_9m", SMMLV_2026)
        bunching_rows.append({"grupo": b_name, "b25": b25, "b26": b26})

    # ------------------------------------------------------------------
    # BLOQUE 3: Impacto demográfico y sectorial en Neiva
    # ------------------------------------------------------------------
    n25_grp = add_group_columns(neiva25_9m).with_columns(map_ciiu_rama("RAMA2D_R4"))
    n26_grp = add_group_columns(neiva26_9m).with_columns(map_ciiu_rama("RAMA2D_R4"))

    sexo_rows = compute_group_comparison(n25_grp, n26_grp, "sexo", ["1. Hombre", "2. Mujer"], "w_9m")
    edad_rows = compute_group_comparison(
        n25_grp, n26_grp, "grupo_edad", ["1. 15-24", "2. 25-34", "3. 35-54", "4. 55+"], "w_9m"
    )
    edu_rows = compute_group_comparison(
        n25_grp,
        n26_grp,
        "nivel_edu",
        ["1. Básica o menos", "2. Media", "3. Técnica/Tecnológica", "4. Universitaria/Posgrado"],
        "w_9m",
    )

    # Celda focal: Mujer x Técnica/Tecnológica
    mt25 = n25_grp.filter(
        (pl.col("sexo") == "2. Mujer") & (pl.col("nivel_edu") == "3. Técnica/Tecnológica")
    )
    mt26 = n26_grp.filter(
        (pl.col("sexo") == "2. Mujer") & (pl.col("nivel_edu") == "3. Técnica/Tecnológica")
    )
    mt_m25 = compute_domain_metrics(mt25, "w_9m")
    mt_m26 = compute_domain_metrics(mt26, "w_9m")
    mt_row = {
        "grupo": "Mujer × Técnica/Tecnológica",
        "td_25": mt_m25["td"],
        "td_26": mt_m26["td"],
        "td_dpp": mt_m26["td"] - mt_m25["td"],
        "neff_dsi_26": mt_m26["neff_dsi"],
        "inf_25": mt_m25["inf_dane"],
        "inf_26": mt_m26["inf_dane"],
        "inf_dpp": mt_m26["inf_dane"] - mt_m25["inf_dane"],
        "med_25": mt_m25["med_ing"],
        "med_26": mt_m26["med_ing"],
        "med_dpct": pct_change(mt_m25["med_ing"], mt_m26["med_ing"]),
    }

    # Top 8 ramas CIIU por peso de empleo en Neiva 2025 (mismos 9 meses)
    oci25_neiva = n25_grp.filter(pl.col("OCI") == 1)
    oci26_neiva = n26_grp.filter(pl.col("OCI") == 1)
    tot_oci25 = float(oci25_neiva["w_9m"].sum())
    tot_oci26 = float(oci26_neiva["w_9m"].sum())

    rama_ranking = (
        oci25_neiva.group_by("rama_ciiu")
        .agg(pl.col("w_9m").sum().alias("w_25"))
        .sort("w_25", descending=True)
        .head(8)["rama_ciiu"]
        .to_list()
    )
    sector_rows: list[dict] = []
    for rama in rama_ranking:
        r25 = oci25_neiva.filter(pl.col("rama_ciiu") == rama)
        r26 = oci26_neiva.filter(pl.col("rama_ciiu") == rama)
        w25 = float(r25["w_9m"].sum())
        w26 = float(r26["w_9m"].sum())
        sh25 = 100.0 * w25 / tot_oci25
        sh26 = 100.0 * w26 / tot_oci26
        inf25 = 100.0 * float(r25.filter(pl.col("informal_dane_proxy"))["w_9m"].sum()) / w25
        inf26 = 100.0 * float(r26.filter(pl.col("informal_dane_proxy"))["w_9m"].sum()) / w26
        ing25 = r25.filter((pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null())
        ing26 = r26.filter((pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null())
        med25 = weighted_median(ing25["INGLABO"].to_numpy(), ing25["w_9m"].to_numpy())
        med26 = weighted_median(ing26["INGLABO"].to_numpy(), ing26["w_9m"].to_numpy())
        sector_rows.append(
            {
                "rama": rama,
                "sh_25": sh25,
                "sh_26": sh26,
                "sh_dpp": sh26 - sh25,
                "inf_25": inf25,
                "inf_26": inf26,
                "inf_dpp": inf26 - inf25,
                "med_25": med25,
                "med_26": med26,
                "med_dpct": pct_change(med25, med26),
                "n_26": r26.height,
            }
        )

    # ------------------------------------------------------------------
    # BLOQUE 4: Trayectoria trimestral completa Q1, Q2 y Q3
    # ------------------------------------------------------------------
    quarters = [
        ("Q1 (Ene–Mar)", ["01", "02", "03"]),
        ("Q2 (Abr–Jun)", ["04", "05", "06"]),
        ("Q3 (Jul–Sep)", ["07", "08", "09"]),
    ]
    q_rows: list[dict] = []
    for q_label, q_months in quarters:
        dq25 = (
            df25_full.filter((pl.col("AREA") == "41") & pl.col("MES").is_in(q_months))
            .with_columns((pl.col("FEX_C18") / 3.0).alias("w_trim"))
        )
        dq26 = (
            df26_full.filter((pl.col("AREA") == "41") & pl.col("MES").is_in(q_months))
            .with_columns((pl.col("FEX_C18") / 3.0).alias("w_trim"))
        )
        mq25 = compute_domain_metrics(dq25, "w_trim")
        mq26 = compute_domain_metrics(dq26, "w_trim")
        q_rows.append({"trimestre": q_label, "m25": mq25, "m26": mq26})

    # ------------------------------------------------------------------
    # Render Markdown Report
    # ------------------------------------------------------------------
    neiva_macro = [r for r in macro_rows if r["area"] == "41"][0]
    nac_macro = [r for r in macro_rows if r["area"] is None][0]
    asal_f = [r for r in wage_rows if r["segmento"].startswith("Asalariados formales")][0]
    asal_i = [r for r in wage_rows if r["segmento"].startswith("Asalariados informales")][0]
    ind_i = [r for r in wage_rows if r["segmento"].startswith("Independientes / patronos informales")][0]
    ops_seg = [r for r in wage_rows if r["segmento"].startswith("Subgrupo OPS")][0]

    lines: list[str] = []
    lines.append("# Evaluación empírica GEIH 2025 vs. 2026: Choque del SMMLV (+23%) en Neiva")
    lines.append("")
    lines.append(
        "> **Nota metodológica de comparabilidad y rigor:** Este reporte compara exactamente los **mismos 9 meses consecutivos** "
        "(`Ene–Sep`) en 2025 y 2026 usando `w_9m = FEX_C18 / 9` —eliminando sesgos estacionales— más los tres trimestres "
        "calendario completos disponibles: **Q1 (Ene–Mar)**, **Q2 (Abr–Jun)** y **Q3 (Jul–Sep)** con `FEX_C18 / 3`. "
        "El salario mínimo legal mensual vigente (SMMLV) pasó de **$1.423.500** en 2025 a **$1.750.905** "
        "en 2026 (**+23,00% nominal**). Las comparaciones interanuales sobre cortes transversales repetidos son "
        "**descriptivas (no causales)** y los errores estándar conglomerados por vivienda `(MES, DIRECTORIO)` representan "
        "una **cota inferior de la varianza** (estimación ligeramente optimista frente al diseño multietápico completo del DANE)."
    )
    lines.append("")
    lines.append("## Resumen ejecutivo de hallazgos (Neiva, mismos 9 meses Ene–Sep 2025 vs. 2026)")
    lines.append("")
    lines.append(
        f"- **Desempleo (TD) en Neiva:** pasó de **{fmt_pct(neiva_macro['m25']['td'])}** a **{fmt_pct(neiva_macro['m26']['td'])}** "
        f"(**{fmt_delta_pp(neiva_macro['m26']['td'] - neiva_macro['m25']['td'])}**; EE diff = {inf_tests[0]['se_diff']:.2f} pp, "
        f"p = {inf_tests[0]['p_val']:.4f}). En Total Nacional cambió **{fmt_delta_pp(nac_macro['m26']['td'] - nac_macro['m25']['td'])}**."
    )
    lines.append(
        f"- **Informalidad (DANE Proxy) en Neiva:** pasó de **{fmt_pct(neiva_macro['m25']['inf_dane'])}** a **{fmt_pct(neiva_macro['m26']['inf_dane'])}** "
        f"(**{fmt_delta_pp(neiva_macro['m26']['inf_dane'] - neiva_macro['m25']['inf_dane'])}**; EE diff = {inf_tests[1]['se_diff']:.2f} pp, "
        f"p = {inf_tests[1]['p_val']:.4f}). Informalidad SS pasó de {fmt_pct(neiva_macro['m25']['inf_ss'])} a {fmt_pct(neiva_macro['m26']['inf_ss'])}."
    )
    lines.append(
        f"- **Traspaso salarial asimétrico (prueba directa de la hipótesis v0.1):** frente al alza legal de **+23,0%** del SMMLV, "
        f"la mediana salarial de **asalariados formales** en Neiva creció **{fmt_delta_pct(asal_f['dp50'])}** "
        f"({fmt_cop(asal_f['s25']['p50'])} -> {fmt_cop(asal_f['s26']['p50'])}; traspaso implícito {asal_f['passthrough']:.0f}%), "
        f"mientras que en **asalariados informales** creció **{fmt_delta_pct(asal_i['dp50'])}** "
        f"({fmt_cop(asal_i['s25']['p50'])} -> {fmt_cop(asal_i['s26']['p50'])}) y en **independientes informales** "
        f"**{fmt_delta_pct(ind_i['dp50'])}** ({fmt_cop(ind_i['s25']['p50'])} -> {fmt_cop(ind_i['s26']['p50'])}). "
        f"En el subgrupo **OPS independientes**, la mediana varió **{fmt_delta_pct(ops_seg['dp50'])}** "
        f"({fmt_cop(ops_seg['s25']['p50'])} -> {fmt_cop(ops_seg['s26']['p50'])})."
    )
    lines.append("")

    # Bloque 1
    lines.append("## 1. Balance macro-laboral 2025 vs. 2026 (mismos 9 meses: Ene–Sep)")
    lines.append("")
    lines.append(
        "| Dominio | TGP 25 | TGP 26 | TO 25 | TO 26 | TD 25 | TD 26 | Δ TD | Inf DANE 25 | Inf DANE 26 | Δ Inf | OPS 25 | OPS 26 | Mediana INGLABO 25 | Mediana INGLABO 26 | Δ Mediana | Media 26 (Δ%) |"
    )
    lines.append(
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"
    )
    for r in macro_rows:
        m25 = r["m25"]
        m26 = r["m26"]
        d_td = m26["td"] - m25["td"]
        d_inf = m26["inf_dane"] - m25["inf_dane"]
        d_med = pct_change(m25["med_ing"], m26["med_ing"])
        d_mean = pct_change(m25["mean_ing"], m26["mean_ing"])
        lines.append(
            f"| {r['dominio']} | {fmt_pct(m25['tgp'])} | {fmt_pct(m26['tgp'])} | "
            f"{fmt_pct(m25['to'])} | {fmt_pct(m26['to'])} | "
            f"{fmt_pct(m25['td'])} | {fmt_pct(m26['td'])} | **{fmt_delta_pp(d_td)}** | "
            f"{fmt_pct(m25['inf_dane'])} | {fmt_pct(m26['inf_dane'])} | **{fmt_delta_pp(d_inf)}** | "
            f"{fmt_pct(m25['ops_pct'])} | {fmt_pct(m26['ops_pct'])} | "
            f"{fmt_cop(m25['med_ing'])} | {fmt_cop(m26['med_ing'])} | **{fmt_delta_pct(d_med)}** | "
            f"{fmt_cop(m26['mean_ing'])} ({fmt_delta_pct(d_mean)}) |"
        )
    lines.append("")
    lines.append("### 1.1 Inferencia estadística conglomerada por vivienda `(MES, DIRECTORIO)` en Neiva")
    lines.append("")
    lines.append(
        "| Indicador (Neiva, 9 meses) | 2025 (EE Taylor) | 2026 (EE Taylor) | Diferencia (2026 − 2025) | EE diff | IC 95% diferencia | z | p-valor |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for t in inf_tests:
        lines.append(
            f"| {t['label']} | {t['est_25']:.2f}% ({t['se_25']:.2f}) | {t['est_26']:.2f}% ({t['se_26']:.2f}) | "
            f"**{fmt_delta_pp(t['diff_pp'])}** | {t['se_diff']:.2f} pp | "
            f"[{t['ci_low']:.2f}, {t['ci_high']:.2f}] pp | {t['z_stat']:.2f} | {t['p_val']:.4f} |"
        )
    lines.append("")
    lines.append(
        f"*Viviendas-mes conglomeradas en Neiva:* 2025 = `{int(inf_tests[0]['clusters_25']):,}` | "
        f"2026 = `{int(inf_tests[0]['clusters_26']):,}`. Verificación bootstrap (`B = 1.000`): "
        f"EE boot TD 2025 = `{inf_tests[0]['boot_25']:.2f}` pp, 2026 = `{inf_tests[0]['boot_26']:.2f}` pp; "
        f"EE boot Inf DANE 2025 = `{inf_tests[1]['boot_25']:.2f}` pp, 2026 = `{inf_tests[1]['boot_26']:.2f}` pp."
    )
    lines.append("")

    # Bloque 2
    lines.append("## 2. Prueba directa del traspaso del SMMLV (+23,0%) y *bunching* salarial en Neiva")
    lines.append("")
    lines.append(
        "Referencia legal: SMMLV 2025 = **$1.423.500** → SMMLV 2026 = **$1.750.905** (**+23,0%**). "
        "Excluye trabajadores familiares sin remuneración (`P6430 == 6`) y registros con `INGLABO` nulo."
    )
    lines.append("")
    lines.append(
        "| Segmento laboral (Neiva) | n (25 / 26) | p25 25 → 26 (Δ%) | Mediana p50 25 | Mediana p50 26 | Δ% p50 | Traspaso vs +23% | p50 en SMMLV (25 → 26) | p75 25 → 26 (Δ%) | Media 25 → 26 (Δ%) |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in wage_rows:
        s25 = r["s25"]
        s26 = r["s26"]
        lines.append(
            f"| {r['segmento']} | {int(s25['n']):,} / {int(s26['n']):,} | "
            f"{fmt_cop(s25['p25'])} → {fmt_cop(s26['p25'])} ({fmt_delta_pct(r['dp25'])}) | "
            f"{fmt_cop(s25['p50'])} | {fmt_cop(s26['p50'])} | **{fmt_delta_pct(r['dp50'])}** | "
            f"{r['passthrough']:.0f}% | {s25['p50_smmlv']:.2f} → {s26['p50_smmlv']:.2f} | "
            f"{fmt_cop(s25['p75'])} → {fmt_cop(s26['p75'])} ({fmt_delta_pct(r['dp75'])}) | "
            f"{fmt_cop(s25['mean'])} → {fmt_cop(s26['mean'])} ({fmt_delta_pct(r['dmean'])}) |"
        )
    lines.append("")
    lines.append("### 2.1 Distribución alrededor del SMMLV (*bunching*) en Neiva (2025 vs. 2026)")
    lines.append("")
    lines.append(
        "Cada año se expresa como proporción de su propio SMMLV (`INGLABO / SMMLV_año`) para medir si el aumento de +23% "
        "desplazó masa salarial hacia abajo del nuevo piso legal o mantuvo el apilamiento en 1 SMMLV."
    )
    lines.append("")
    lines.append(
        "| Grupo en Neiva | < 0,95 SMMLV (25 → 26, Δ) | [0,95, 1,05] SMMLV (25 → 26, Δ) | (1,05, 1,50] SMMLV (25 → 26, Δ) | > 1,50 SMMLV (25 → 26, Δ) |"
    )
    lines.append("|---|---:|---:|---:|---:|")
    for r in bunching_rows:
        b25 = r["b25"]
        b26 = r["b26"]
        lines.append(
            f"| {r['grupo']} | "
            f"{b25['lt_095']:.1f}% → {b26['lt_095']:.1f}% (**{fmt_delta_pp(b26['lt_095'] - b25['lt_095'])}**) | "
            f"{b25['band_100']:.1f}% → {b26['band_100']:.1f}% (**{fmt_delta_pp(b26['band_100'] - b25['band_100'])}**) | "
            f"{b25['mid_150']:.1f}% → {b26['mid_150']:.1f}% ({fmt_delta_pp(b26['mid_150'] - b25['mid_150'])}) | "
            f"{b25['gt_150']:.1f}% → {b26['gt_150']:.1f}% ({fmt_delta_pp(b26['gt_150'] - b25['gt_150'])}) |"
        )
    lines.append("")

    # Bloque 3
    lines.append("## 3. Impacto demográfico y sectorial en Neiva (mismos 9 meses 2025 vs. 2026)")
    lines.append("")
    lines.append("### 3.1 Brechas por sexo, edad, educación y celda focal `Mujer × Técnica/Tecnológica`")
    lines.append("")
    lines.append(
        "| Grupo demográfico (Neiva) | TD 25 | TD 26 | Δ TD | n_eff DSI 26 | Inf DANE 25 | Inf DANE 26 | Δ Inf | Mediana 25 | Mediana 26 | Δ% Mediana |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for section_rows in [sexo_rows, edad_rows, edu_rows, [mt_row]]:
        for r in section_rows:
            lines.append(
                f"| {r['grupo']} | {fmt_pct(r['td_25'])} | {fmt_pct(r['td_26'])} | **{fmt_delta_pp(r['td_dpp'])}** | "
                f"{r['neff_dsi_26']:.0f} | {fmt_pct(r['inf_25'])} | {fmt_pct(r['inf_26'])} | **{fmt_delta_pp(r['inf_dpp'])}** | "
                f"{fmt_cop(r['med_25'])} | {fmt_cop(r['med_26'])} | **{fmt_delta_pct(r['med_dpct'])}** |"
            )
    lines.append("")
    lines.append("### 3.2 Top 8 ramas CIIU (`RAMA2D_R4`) en Neiva (2025 vs. 2026)")
    lines.append("")
    lines.append(
        "| Rama CIIU (Neiva) | Peso empleo 25 | Peso empleo 26 | Δ Peso | Inf DANE 25 | Inf DANE 26 | Δ Inf | Mediana 25 | Mediana 26 | Δ% Mediana | n OCI 26 |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in sector_rows:
        lines.append(
            f"| {r['rama']} | {fmt_pct(r['sh_25'])} | {fmt_pct(r['sh_26'])} | {fmt_delta_pp(r['sh_dpp'])} | "
            f"{fmt_pct(r['inf_25'])} | {fmt_pct(r['inf_26'])} | **{fmt_delta_pp(r['inf_dpp'])}** | "
            f"{fmt_cop(r['med_25'])} | {fmt_cop(r['med_26'])} | **{fmt_delta_pct(r['med_dpct'])}** | {r['n_26']:,} |"
        )
    lines.append("")

    # Bloque 4
    lines.append("## 4. Trayectoria trimestral completa en Neiva: Q1, Q2 y Q3 (2025 vs. 2026)")
    lines.append("")
    lines.append(
        "Cálculo con `FEX_C18 / 3` para los tres trimestres calendario completos disponibles en 2026 (`Ene–Mar`, `Abr–Jun` y `Jul–Sep`)."
    )
    lines.append("")
    lines.append(
        "| Trimestre (Neiva) | TGP 25 → 26 | TO 25 → 26 | TD 25 → 26 (Δ) | Inf DANE 25 → 26 (Δ) | Inf SS 25 → 26 | OPS 25 → 26 | Mediana INGLABO 25 → 26 (Δ%) |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for r in q_rows:
        m25 = r["m25"]
        m26 = r["m26"]
        lines.append(
            f"| {r['trimestre']} | {fmt_pct(m25['tgp'])} → {fmt_pct(m26['tgp'])} | "
            f"{fmt_pct(m25['to'])} → {fmt_pct(m26['to'])} | "
            f"{fmt_pct(m25['td'])} → {fmt_pct(m26['td'])} (**{fmt_delta_pp(m26['td'] - m25['td'])}**) | "
            f"{fmt_pct(m25['inf_dane'])} → {fmt_pct(m26['inf_dane'])} (**{fmt_delta_pp(m26['inf_dane'] - m25['inf_dane'])}**) | "
            f"{fmt_pct(m25['inf_ss'])} → {fmt_pct(m26['inf_ss'])} | "
            f"{fmt_pct(m25['ops_pct'])} → {fmt_pct(m26['ops_pct'])} | "
            f"{fmt_cop(m25['med_ing'])} → {fmt_cop(m26['med_ing'])} (**{fmt_delta_pct(pct_change(m25['med_ing'], m26['med_ing']))}**) |"
        )
    lines.append("")

    report_text = "\n".join(lines)
    MD_OUT_PATH.write_text(report_text, encoding="utf-8")

    # Consola: resumen conciso
    print("=" * 96)
    print("ANÁLISIS GEIH 2025 vs. 2026 (MISMOS 9 MESES: ENE-SEP) — CHOQUE SMMLV +23%")
    print("=" * 96)
    print(f"Neiva TD:       {neiva_macro['m25']['td']:.2f}% -> {neiva_macro['m26']['td']:.2f}% ({fmt_delta_pp(neiva_macro['m26']['td'] - neiva_macro['m25']['td'])}, p={inf_tests[0]['p_val']:.4f})")
    print(f"Neiva Inf DANE: {neiva_macro['m25']['inf_dane']:.2f}% -> {neiva_macro['m26']['inf_dane']:.2f}% ({fmt_delta_pp(neiva_macro['m26']['inf_dane'] - neiva_macro['m25']['inf_dane'])}, p={inf_tests[1]['p_val']:.4f})")
    print(f"Neiva Inf SS:   {neiva_macro['m25']['inf_ss']:.2f}% -> {neiva_macro['m26']['inf_ss']:.2f}% ({fmt_delta_pp(neiva_macro['m26']['inf_ss'] - neiva_macro['m25']['inf_ss'])}, p={inf_tests[2]['p_val']:.4f})")
    print(f"Neiva Mediana:  {fmt_cop(neiva_macro['m25']['med_ing'])} -> {fmt_cop(neiva_macro['m26']['med_ing'])} ({fmt_delta_pct(pct_change(neiva_macro['m25']['med_ing'], neiva_macro['m26']['med_ing']))})")
    print("-" * 96)
    print("TRASPASO POR SEGMENTO EN NEIVA (vs. +23.0% SMMLV):")
    for r in wage_rows:
        print(f"  {r['segmento']:<38} p50: {fmt_cop(r['s25']['p50']):>10} -> {fmt_cop(r['s26']['p50']):>10} ({fmt_delta_pct(r['dp50']):>6}, traspaso {r['passthrough']:>4.0f}%)")
    print("-" * 96)
    print(f"Reporte guardado en: {MD_OUT_PATH}")


if __name__ == "__main__":
    main()
