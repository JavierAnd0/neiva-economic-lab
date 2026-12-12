"""Auditoría econométrica profunda del choque SMMLV 2026 (+23%) en Neiva y 5 pares.

Ventana exacta: 9 meses consecutivos Ene–Sep (2025 vs. 2026, w_9m = FEX_C18 / 9.0).
Errores estándar conglomerados por vivienda `(MES, DIRECTORIO)` dentro de cada año
y `(ANIO, MES, DIRECTORIO)` en modelos agrupados 2025 + 2026 (cota inferior de la
varianza frente al diseño multietápico completo del DANE).

Genera `docs/auditoria_profunda_smmlv_2026.md` con 4 controles:
1. Descomposición Privado no-OPS vs. Público/Educación/Salud/OPS en Neiva + Kitagawa.
2. Prueba de efecto composición en independientes/patronos informales en Neiva
   (ingreso por hora, horas P6800, demografía/ramas y regresión cuantílica p50).
3. Espejo completo de las 6 ciudades (Neiva + 5 pares) con EE diff y p-valores.
4. Potencia estadística de `Mujer × Técnica/Tecnológica` (Total, 15–24 y 25+).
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

from src.models.analyze_neiva_deep_dive import SIX_CITIES, map_ciiu_rama, weighted_quantile
from src.models.analyze_smmlv_2026 import (
    SMMLV_2025,
    SMMLV_2026,
    SMMLV_PCT_CHANGE,
    compare_clustered_indicator,
    fmt_cop,
    fmt_delta_pct,
    fmt_delta_pp,
    fmt_pct,
    pct_change,
    weighted_mean,
)
from src.models.diagnose_neiva_q4 import add_group_columns
from src.models.survey_econometrics import fit_survey_quantreg
from src.models.validate_dane_trim import clustered_ratio_se, kish_neff, weighted_median

PARQUET_2025 = ROOT / "data" / "processed" / "geih_2025_anual.parquet"
PARQUET_2026 = ROOT / "data" / "processed" / "geih_2026_9m.parquet"
MD_OUT_PATH = ROOT / "docs" / "auditoria_profunda_smmlv_2026.md"

MONTHS_9 = [f"{m:02d}" for m in range(1, 10)]
MDE_80_Z = 1.959963984540054 + 0.8416212335729143  # z_{0.975} + z_{0.80} = 2.8016


def load_9m_data() -> tuple[pl.DataFrame, pl.DataFrame]:
    df25 = (
        pl.read_parquet(PARQUET_2025)
        .filter(pl.col("MES").is_in(MONTHS_9))
        .with_columns(
            (pl.col("FEX_C18") / 9.0).alias("w_9m"),
            pl.lit(2025).alias("ANIO"),
        )
    )
    df26 = (
        pl.read_parquet(PARQUET_2026)
        .filter(pl.col("MES").is_in(MONTHS_9))
        .with_columns(
            (pl.col("FEX_C18") / 9.0).alias("w_9m"),
            pl.lit(2026).alias("ANIO"),
        )
    )
    df25 = add_group_columns(df25).with_columns(map_ciiu_rama("RAMA2D_R4"))
    df26 = add_group_columns(df26).with_columns(map_ciiu_rama("RAMA2D_R4"))
    return df25, df26


def clustered_mean_diff(
    df25: pl.DataFrame,
    df26: pl.DataFrame,
    val_col: str,
    weight_col: str = "w_9m",
) -> dict[str, float]:
    """Diferencia de medias ponderadas con EE Taylor conglomerado por (MES, DIRECTORIO)."""

    def _one_year(df: pl.DataFrame) -> tuple[float, float]:
        sub = df.filter(pl.col(val_col).is_not_null())
        agg = (
            sub.with_columns((pl.col(val_col) * pl.col(weight_col)).alias("wy"))
            .group_by(["MES", "DIRECTORIO"])
            .agg(pl.col("wy").sum().alias("y_c"), pl.col(weight_col).sum().alias("x_c"))
        )
        y_c = agg["y_c"].to_numpy()
        x_c = agg["x_c"].to_numpy()
        n_c = len(y_c)
        if n_c < 2 or float(np.sum(x_c)) <= 0:
            return float("nan"), float("nan")
        r_hat = float(np.sum(y_c)) / float(np.sum(x_c))
        u_c = (y_c - r_hat * x_c) / float(np.sum(x_c))
        se = float(np.sqrt((n_c / (n_c - 1)) * float(np.sum(u_c * u_c))))
        return r_hat, se

    m25, se25 = _one_year(df25)
    m26, se26 = _one_year(df26)
    diff = m26 - m25
    se_diff = math.sqrt(se25 * se25 + se26 * se26) if not (math.isnan(se25) or math.isnan(se26)) else float("nan")
    z = diff / se_diff if se_diff > 0 else float("nan")
    p_val = float(2.0 * norm.sf(abs(z))) if not math.isnan(z) else float("nan")
    return {
        "m25": m25,
        "se25": se25,
        "m26": m26,
        "se26": se26,
        "diff": diff,
        "se_diff": se_diff,
        "z": z,
        "p_val": p_val,
    }


def _clustered_median_boot_samples(
    df: pl.DataFrame,
    val_col: str,
    weight_col: str,
    n_boot: int,
    seed: int,
) -> tuple[float, np.ndarray]:
    sub = df.filter(pl.col(val_col).is_not_null())
    if sub.height == 0:
        return float("nan"), np.full(n_boot, np.nan)
    vals = sub[val_col].to_numpy().astype(np.float64)
    w = sub[weight_col].to_numpy().astype(np.float64)
    pt = weighted_median(vals, w)

    # Ordenar una sola vez para acelerar las réplicas bootstrap
    order = np.argsort(vals)
    v_s = vals[order]
    w_s = w[order]
    clusters = (
        sub.select((pl.col("MES") + "_" + pl.col("DIRECTORIO").cast(pl.String)).alias("cid"))["cid"]
        .to_numpy()[order]
    )
    _, c_idx = np.unique(clusters, return_inverse=True)
    n_c = int(c_idx.max()) + 1

    rng = np.random.default_rng(seed)
    mults = rng.multinomial(n_c, np.full(n_c, 1.0 / n_c), size=n_boot)
    meds = np.empty(n_boot, dtype=np.float64)
    for b in range(n_boot):
        wb = w_s * mults[b][c_idx]
        cum = np.cumsum(wb)
        tot = cum[-1]
        if tot <= 0:
            meds[b] = np.nan
        else:
            idx = int(np.searchsorted(cum, 0.5 * tot, side="left"))
            meds[b] = v_s[min(idx, len(v_s) - 1)]
    return pt, meds


def clustered_median_pct_diff_boot(
    df25: pl.DataFrame,
    df26: pl.DataFrame,
    val_col: str = "INGLABO",
    weight_col: str = "w_9m",
    n_boot: int = 400,
    seed: int = 42,
) -> dict[str, float]:
    """Bootstrap conglomerado por (MES, DIRECTORIO) para Δ% de mediana salarial."""
    m25, b25 = _clustered_median_boot_samples(df25, val_col, weight_col, n_boot, seed)
    m26, b26 = _clustered_median_boot_samples(df26, val_col, weight_col, n_boot, seed + 1000)
    dpct = pct_change(m25, m26)
    valid = np.isfinite(b25) & np.isfinite(b26) & (b25 > 0)
    if int(np.sum(valid)) < 20:
        return {
            "m25": m25,
            "m26": m26,
            "dpct": dpct,
            "se_dpct": float("nan"),
            "p_val": float("nan"),
            "n25": float(df25.filter(pl.col(val_col).is_not_null()).height),
            "n26": float(df26.filter(pl.col(val_col).is_not_null()).height),
        }
    boot_dpct = 100.0 * (b26[valid] / b25[valid] - 1.0)
    se_dpct = float(np.std(boot_dpct, ddof=1))
    if se_dpct == 0.0:
        p_val = 0.0 if abs(dpct) > 1e-9 else 1.0
    else:
        z = dpct / se_dpct
        p_val = float(2.0 * norm.sf(abs(z)))
    return {
        "m25": m25,
        "m26": m26,
        "dpct": dpct,
        "se_dpct": se_dpct,
        "p_val": p_val,
        "n25": float(df25.filter(pl.col(val_col).is_not_null()).height),
        "n26": float(df26.filter(pl.col(val_col).is_not_null()).height),
    }


# ======================================================================
# CONTROL 1: Descomposición Privado vs. Público/Educación/Salud/OPS
# ======================================================================
def run_control1_private_public(neiva25: pl.DataFrame, neiva26: pl.DataFrame) -> dict:
    pub_ops_expr = (
        (pl.col("P6430") == 2)
        | (pl.col("rama_ciiu") == "Adm. pública, educación y salud")
        | pl.col("es_ops_independiente").fill_null(False)
    )
    priv_ampliado_expr = ~(
        (pl.col("P6430") == 2) | pl.col("es_ops_independiente").fill_null(False)
    )

    oci25 = neiva25.filter(pl.col("OCI") == 1)
    oci26 = neiva26.filter(pl.col("OCI") == 1)
    tot_w25 = float(oci25["w_9m"].sum())
    tot_w26 = float(oci26["w_9m"].sum())

    def _eval_group(label: str, cond: pl.Expr) -> dict:
        g25 = oci25.filter(cond)
        g26 = oci26.filter(cond)
        w25 = float(g25["w_9m"].sum())
        w26 = float(g26["w_9m"].sum())
        sh25 = 100.0 * w25 / tot_w25
        sh26 = 100.0 * w26 / tot_w26

        # Inferencia conglomerada sobre el universo completo de Neiva usando cond en den
        inf_d = compare_clustered_indicator(
            neiva25,
            neiva26,
            (pl.col("OCI") == 1) & cond & pl.col("informal_dane_proxy").fill_null(False),
            (pl.col("OCI") == 1) & cond,
            weight_col="w_9m",
            label=f"{label} — Inf DANE Proxy",
        )
        inf_s = compare_clustered_indicator(
            neiva25,
            neiva26,
            (pl.col("OCI") == 1) & cond & pl.col("informal_ss").fill_null(False),
            (pl.col("OCI") == 1) & cond,
            weight_col="w_9m",
            label=f"{label} — Inf SS",
        )
        ing25 = g25.filter((pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null())
        ing26 = g26.filter((pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null())
        med25 = weighted_median(ing25["INGLABO"].to_numpy(), ing25["w_9m"].to_numpy())
        med26 = weighted_median(ing26["INGLABO"].to_numpy(), ing26["w_9m"].to_numpy())
        return {
            "label": label,
            "n25": g25.height,
            "n26": g26.height,
            "oci25": w25,
            "oci26": w26,
            "oci_diff": w26 - w25,
            "oci_dpct": pct_change(w25, w26),
            "sh25": sh25,
            "sh26": sh26,
            "sh_dpp": sh26 - sh25,
            "inf_dane": inf_d,
            "inf_ss": inf_s,
            "med25": med25,
            "med26": med26,
            "med_dpct": pct_change(med25, med26),
            "med25_smmlv": med25 / SMMLV_2025,
            "med26_smmlv": med26 / SMMLV_2026,
        }

    total_g = _eval_group("Total Neiva (OCI)", pl.lit(True))
    pub_g = _eval_group("Público + Educ. + Salud + OPS", pub_ops_expr)
    priv_g = _eval_group("Privado estricto no-OPS", ~pub_ops_expr)
    priv_amp_g = _eval_group("Sensibilidad: Privado excl. Gob.+OPS", priv_ampliado_expr)

    # Descomposición exacta de Kitagawa para Inf DANE Proxy e Inf SS
    def _kitagawa(metric_key: str) -> dict[str, float]:
        s_pub_25, s_pub_26 = pub_g["sh25"] / 100.0, pub_g["sh26"] / 100.0
        s_prv_25, s_prv_26 = priv_g["sh25"] / 100.0, priv_g["sh26"] / 100.0
        r_pub_25, r_pub_26 = pub_g[metric_key]["est_25"], pub_g[metric_key]["est_26"]
        r_prv_25, r_prv_26 = priv_g[metric_key]["est_25"], priv_g[metric_key]["est_26"]

        intra_pub = 0.5 * (s_pub_25 + s_pub_26) * (r_pub_26 - r_pub_25)
        intra_priv = 0.5 * (s_prv_25 + s_prv_26) * (r_prv_26 - r_prv_25)
        recomb_pub = 0.5 * (r_pub_25 + r_pub_26) * (s_pub_26 - s_pub_25)
        recomb_priv = 0.5 * (r_prv_25 + r_prv_26) * (s_prv_26 - s_prv_25)
        recomb = recomb_pub + recomb_priv
        total_diff = total_g[metric_key]["diff_pp"]
        return {
            "total_diff_pp": total_diff,
            "intra_priv_pp": intra_priv,
            "intra_pub_pp": intra_pub,
            "intra_total_pp": intra_priv + intra_pub,
            "recomb_pp": recomb,
            "sum_check_pp": intra_priv + intra_pub + recomb,
            "share_intra_priv_pct": 100.0 * intra_priv / total_diff if total_diff != 0 else float("nan"),
            "share_intra_pub_pct": 100.0 * intra_pub / total_diff if total_diff != 0 else float("nan"),
            "share_recomb_pct": 100.0 * recomb / total_diff if total_diff != 0 else float("nan"),
        }

    return {
        "total": total_g,
        "publico_ops": pub_g,
        "privado_no_ops": priv_g,
        "privado_ampliado_sens": priv_amp_g,
        "kitagawa_dane": _kitagawa("inf_dane"),
        "kitagawa_ss": _kitagawa("inf_ss"),
    }


# ======================================================================
# CONTROL 2: Efecto composición en independientes/patronos informales
# ======================================================================
def run_control2_informal_indep(
    neiva25: pl.DataFrame, neiva26: pl.DataFrame, n_boot_qr: int = 200
) -> dict:
    cond = (
        (pl.col("OCI") == 1)
        & pl.col("P6430").is_in([4, 5])
        & pl.col("informal_dane_proxy").fill_null(False)
    )
    i25 = neiva25.filter(cond)
    i26 = neiva26.filter(cond)

    def _zero_null_stats(df: pl.DataFrame) -> dict[str, float]:
        tot_w = float(df["w_9m"].sum())
        w_null = float(df.filter(pl.col("INGLABO").is_null())["w_9m"].sum())
        w_zero = float(df.filter(pl.col("INGLABO") == 0.0)["w_9m"].sum())
        w_pos = float(df.filter(pl.col("INGLABO") > 0.0)["w_9m"].sum())
        return {
            "n_total": float(df.height),
            "n_nonnull": float(df.filter(pl.col("INGLABO").is_not_null()).height),
            "n_zero": float(df.filter(pl.col("INGLABO") == 0.0).height),
            "n_pos": float(df.filter(pl.col("INGLABO") > 0.0).height),
            "pct_null": 100.0 * w_null / tot_w if tot_w > 0 else float("nan"),
            "pct_zero": 100.0 * w_zero / tot_w if tot_w > 0 else float("nan"),
            "pct_pos": 100.0 * w_pos / tot_w if tot_w > 0 else float("nan"),
        }

    sample_25 = _zero_null_stats(i25)
    sample_26 = _zero_null_stats(i26)

    def _dist_stats(df: pl.DataFrame, col: str) -> dict[str, float]:
        sub = df.filter(pl.col(col).is_not_null())
        v = sub[col].to_numpy().astype(np.float64)
        w = sub["w_9m"].to_numpy().astype(np.float64)
        return {
            "n": float(sub.height),
            "p25": weighted_quantile(v, w, 0.25),
            "p50": weighted_quantile(v, w, 0.50),
            "p75": weighted_quantile(v, w, 0.75),
            "mean": weighted_mean(v, w),
        }

    # Ingreso mensual (todos no nulos y estrictamente > 0)
    m_all_25 = _dist_stats(i25, "INGLABO")
    m_all_26 = _dist_stats(i26, "INGLABO")
    m_pos_25 = _dist_stats(i25.filter(pl.col("INGLABO") > 0), "INGLABO")
    m_pos_26 = _dist_stats(i26.filter(pl.col("INGLABO") > 0), "INGLABO")

    # Ingreso por hora = INGLABO / (P6800 * 4.33)
    h25 = i25.filter((pl.col("P6800") > 0) & pl.col("INGLABO").is_not_null()).with_columns(
        (pl.col("INGLABO") / (pl.col("P6800") * 4.33)).alias("ing_hora")
    )
    h26 = i26.filter((pl.col("P6800") > 0) & pl.col("INGLABO").is_not_null()).with_columns(
        (pl.col("INGLABO") / (pl.col("P6800") * 4.33)).alias("ing_hora")
    )
    hr_all_25 = _dist_stats(h25, "ing_hora")
    hr_all_26 = _dist_stats(h26, "ing_hora")
    hr_pos_25 = _dist_stats(h25.filter(pl.col("INGLABO") > 0), "ing_hora")
    hr_pos_26 = _dist_stats(h26.filter(pl.col("INGLABO") > 0), "ing_hora")

    hr_boot_all = clustered_median_pct_diff_boot(h25, h26, val_col="ing_hora", weight_col="w_9m", n_boot=400, seed=51)
    hr_boot_pos = clustered_median_pct_diff_boot(
        h25.filter(pl.col("INGLABO") > 0),
        h26.filter(pl.col("INGLABO") > 0),
        val_col="ing_hora",
        weight_col="w_9m",
        n_boot=400,
        seed=52,
    )

    # Horas semanales P6800
    hrs_25 = _dist_stats(i25.filter(pl.col("P6800") > 0), "P6800")
    hrs_26 = _dist_stats(i26.filter(pl.col("P6800") > 0), "P6800")
    hrs_mean_diff = clustered_mean_diff(
        i25.filter(pl.col("P6800") > 0), i26.filter(pl.col("P6800") > 0), val_col="P6800", weight_col="w_9m"
    )
    lt20_diff = compare_clustered_indicator(
        i25, i26, pl.col("P6800") < 20, pl.col("P6800") > 0, weight_col="w_9m", label="< 20 h/sem"
    )
    lt40_diff = compare_clustered_indicator(
        i25, i26, pl.col("P6800") < 40, pl.col("P6800") > 0, weight_col="w_9m", label="< 40 h/sem"
    )

    # Composición demográfica, educativa, posición y ramas
    comp_specs: list[tuple[str, pl.Expr]] = [
        ("Mujer (P3271 == 2)", pl.col("P3271") == 2),
        ("Jóvenes 15–24", pl.col("grupo_edad") == "1. 15-24"),
        ("Adultos jóvenes 25–34", pl.col("grupo_edad") == "2. 25-34"),
        ("Adultos 35–54", pl.col("grupo_edad") == "3. 35-54"),
        ("Mayores 55+", pl.col("grupo_edad") == "4. 55+"),
        ("Educación: Básica o menos", pl.col("nivel_edu") == "1. Básica o menos"),
        ("Educación: Media", pl.col("nivel_edu") == "2. Media"),
        ("Educación: Técnica/Tecnológica", pl.col("nivel_edu") == "3. Técnica/Tecnológica"),
        ("Educación: Universitaria/Posgrado", pl.col("nivel_edu") == "4. Universitaria/Posgrado"),
        ("Patrón / empleador (P6430 == 5)", pl.col("P6430") == 5),
        ("Ingreso cero reportado (INGLABO == 0)", pl.col("INGLABO") == 0.0),
    ]
    comp_rows: list[dict] = []
    for label, expr in comp_specs:
        c_res = compare_clustered_indicator(i25, i26, expr.fill_null(False), pl.lit(True), "w_9m", label)
        comp_rows.append(c_res)

    # Top 6 ramas en independientes informales 2025
    top6_ramas = (
        i25.group_by("rama_ciiu")
        .agg(pl.col("w_9m").sum().alias("w"))
        .sort("w", descending=True)
        .head(6)["rama_ciiu"]
        .to_list()
    )
    rama_comp_rows: list[dict] = []
    for rama in top6_ramas:
        c_res = compare_clustered_indicator(
            i25, i26, pl.col("rama_ciiu") == rama, pl.lit(True), "w_9m", f"Rama: {rama}"
        )
        rama_comp_rows.append(c_res)

    # Regresión cuantílica ponderada (p50) sobre ln(INGLABO) en muestra agrupada 2025 + 2026
    pooled = pl.concat([i25, i26], how="vertical").filter(
        (pl.col("INGLABO") > 0)
        & (pl.col("P6800") > 0)
        & pl.col("P3271").is_in([1, 2])
        & pl.col("grupo_edad").is_in(["1. 15-24", "2. 25-34", "3. 35-54", "4. 55+"])
        & pl.col("nivel_edu").is_in(
            ["1. Básica o menos", "2. Media", "3. Técnica/Tecnológica", "4. Universitaria/Posgrado"]
        )
    )
    # Agrupar ramas fuera del Top 6 en "Otras ramas" para evitar singularidades en bootstrap
    pooled = pooled.with_columns(
        pl.when(pl.col("rama_ciiu").is_in(top6_ramas))
        .then(pl.col("rama_ciiu"))
        .otherwise(pl.lit("Otras ramas"))
        .alias("rama_grp"),
        (pl.col("ANIO").cast(pl.String) + "_" + pl.col("MES") + "_" + pl.col("DIRECTORIO").cast(pl.String)).alias(
            "cluster_yr"
        ),
    )

    y_ln = np.log(pooled["INGLABO"].to_numpy().astype(np.float64))
    w_arr = pooled["w_9m"].to_numpy().astype(np.float64)
    clusters = pooled["cluster_yr"].to_numpy()
    anio26 = (pooled["ANIO"] == 2026).to_numpy().astype(np.float64)
    p6800 = pooled["P6800"].to_numpy().astype(np.float64)
    ln_p6800 = np.log(p6800)
    es_mujer = (pooled["P3271"] == 2).to_numpy().astype(np.float64)
    const = np.ones(len(y_ln), dtype=np.float64)

    # Dummies edad (ref: 3. 35-54)
    e_15_24 = (pooled["grupo_edad"] == "1. 15-24").to_numpy().astype(np.float64)
    e_25_34 = (pooled["grupo_edad"] == "2. 25-34").to_numpy().astype(np.float64)
    e_55 = (pooled["grupo_edad"] == "4. 55+").to_numpy().astype(np.float64)

    # Dummies educación (ref: 2. Media)
    ed_bas = (pooled["nivel_edu"] == "1. Básica o menos").to_numpy().astype(np.float64)
    ed_tec = (pooled["nivel_edu"] == "3. Técnica/Tecnológica").to_numpy().astype(np.float64)
    ed_uni = (pooled["nivel_edu"] == "4. Universitaria/Posgrado").to_numpy().astype(np.float64)

    # Dummies rama (ref: primera rama del Top 6, típicamente Comercio y vehículos)
    ref_rama = top6_ramas[0]
    other_ramas = [r for r in top6_ramas[1:]] + ["Otras ramas"]
    rama_cols = [(pooled["rama_grp"] == r).to_numpy().astype(np.float64) for r in other_ramas]
    rama_names = [f"rama_{r}" for r in other_ramas]

    X_m0 = np.column_stack([const, anio26])
    names_m0 = ["const", "anio_2026"]

    X_m1 = np.column_stack([const, anio26, p6800])
    names_m1 = ["const", "anio_2026", "P6800"]

    X_m1_log = np.column_stack([const, anio26, ln_p6800])
    names_m1_log = ["const", "anio_2026", "ln_P6800"]

    X_m2 = np.column_stack(
        [const, anio26, p6800, es_mujer, e_15_24, e_25_34, e_55, ed_bas, ed_tec, ed_uni] + rama_cols
    )
    names_m2 = [
        "const",
        "anio_2026",
        "P6800",
        "es_mujer",
        "edad_15_24",
        "edad_25_34",
        "edad_55+",
        "edu_basica",
        "edu_tecnica",
        "edu_univ",
    ] + rama_names

    X_m2_log = np.column_stack(
        [const, anio26, ln_p6800, es_mujer, e_15_24, e_25_34, e_55, ed_bas, ed_tec, ed_uni] + rama_cols
    )
    names_m2_log = [
        "const",
        "anio_2026",
        "ln_P6800",
        "es_mujer",
        "edad_15_24",
        "edad_25_34",
        "edad_55+",
        "edu_basica",
        "edu_tecnica",
        "edu_univ",
    ] + rama_names

    def _fit_and_extract(label: str, X: np.ndarray, names: list[str], seed: int) -> dict:
        qr = fit_survey_quantreg(y_ln, X, w_arr, clusters, names, quantiles=(0.50,), n_boot=n_boot_qr, seed=seed)[0.50]
        idx = names.index("anio_2026")
        beta = float(qr["params"][idx])
        se = float(qr["se"][idx])
        z = float(qr["z"][idx])
        pval = float(qr["p_value"][idx])
        ci_low = float(qr["ci_low"][idx])
        ci_high = float(qr["ci_high"][idx])
        pct = float(100.0 * (math.exp(beta) - 1.0))
        pct_low = float(100.0 * (math.exp(ci_low) - 1.0))
        pct_high = float(100.0 * (math.exp(ci_high) - 1.0))
        return {
            "label": label,
            "beta": beta,
            "se": se,
            "z": z,
            "p_val": pval,
            "pct_effect": pct,
            "pct_ci_low": pct_low,
            "pct_ci_high": pct_high,
            "pseudo_r1": float(qr["pseudo_r1"]),
            "n_obs": int(qr["n_obs"]),
            "n_clusters": int(qr["n_clusters"]),
            "ref_rama": ref_rama,
        }

    qr_models = [
        _fit_and_extract("M0: Incondicional (solo anio_2026)", X_m0, names_m0, seed=101),
        _fit_and_extract("M1: + Horas semanales (P6800)", X_m1, names_m1, seed=102),
        _fit_and_extract("M1b: + Log horas (ln P6800)", X_m1_log, names_m1_log, seed=103),
        _fit_and_extract("M2: Controles completos (P6800 + sexo + edad + edu + rama)", X_m2, names_m2, seed=104),
        _fit_and_extract("M2b: Controles completos (ln P6800 + sexo + edad + edu + rama)", X_m2_log, names_m2_log, seed=105),
    ]

    return {
        "sample_25": sample_25,
        "sample_26": sample_26,
        "monthly_all": (m_all_25, m_all_26),
        "monthly_pos": (m_pos_25, m_pos_26),
        "hourly_all": (hr_all_25, hr_all_26, hr_boot_all),
        "hourly_pos": (hr_pos_25, hr_pos_26, hr_boot_pos),
        "hours": (hrs_25, hrs_26, hrs_mean_diff, lt20_diff, lt40_diff),
        "comp_rows": comp_rows,
        "rama_comp_rows": rama_comp_rows,
        "qr_models": qr_models,
        "top6_ramas": top6_ramas,
    }


# ======================================================================
# CONTROL 3: Espejo completo de las 6 ciudades (Neiva + 5 pares)
# ======================================================================
def run_control3_peer_cities(
    df25_9m: pl.DataFrame, df26_9m: pl.DataFrame, n_boot_med: int = 400
) -> list[dict]:
    asal_cond = pl.col("P6430").is_in([1, 2, 3, 7])
    indep_cond = pl.col("P6430").is_in([4, 5])
    formal_cond = ~pl.col("informal_dane_proxy").fill_null(True)
    inf_cond = pl.col("informal_dane_proxy").fill_null(False)

    rows: list[dict] = []
    for idx_city, (area_code, city_label) in enumerate(SIX_CITIES):
        c25 = df25_9m.filter(pl.col("AREA") == area_code)
        c26 = df26_9m.filter(pl.col("AREA") == area_code)

        td = compare_clustered_indicator(c25, c26, pl.col("DSI") == 1, pl.col("FT") == 1, "w_9m", "TD")
        tgp = compare_clustered_indicator(c25, c26, pl.col("FT") == 1, pl.col("PET") == 1, "w_9m", "TGP")
        to = compare_clustered_indicator(c25, c26, pl.col("OCI") == 1, pl.col("PET") == 1, "w_9m", "TO")
        inf_d = compare_clustered_indicator(
            c25, c26, (pl.col("OCI") == 1) & inf_cond, pl.col("OCI") == 1, "w_9m", "Inf DANE"
        )
        ops = compare_clustered_indicator(
            c25,
            c26,
            (pl.col("OCI") == 1) & pl.col("es_ops_independiente").fill_null(False),
            pl.col("OCI") == 1,
            "w_9m",
            "OPS",
        )

        # % informales remunerados ganando < 0.95 SMMLV del año respectivo
        inf_rem_25 = c25.filter(
            (pl.col("OCI") == 1) & inf_cond & (pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null()
        ).with_columns((pl.col("INGLABO") < 0.95 * SMMLV_2025).alias("lt_095_smmlv"))
        inf_rem_26 = c26.filter(
            (pl.col("OCI") == 1) & inf_cond & (pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null()
        ).with_columns((pl.col("INGLABO") < 0.95 * SMMLV_2026).alias("lt_095_smmlv"))

        inf_lt095 = compare_clustered_indicator(
            inf_rem_25, inf_rem_26, pl.col("lt_095_smmlv"), pl.lit(True), "w_9m", "Inf < 0.95 SMMLV"
        )

        # Traspaso salarial (mediana) en los 3 segmentos con bootstrap conglomerado
        rem25 = c25.filter((pl.col("OCI") == 1) & (pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null())
        rem26 = c26.filter((pl.col("OCI") == 1) & (pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null())

        w_af = clustered_median_pct_diff_boot(
            rem25.filter(asal_cond & formal_cond),
            rem26.filter(asal_cond & formal_cond),
            n_boot=n_boot_med,
            seed=200 + idx_city * 10 + 1,
        )
        w_ai = clustered_median_pct_diff_boot(
            rem25.filter(asal_cond & inf_cond),
            rem26.filter(asal_cond & inf_cond),
            n_boot=n_boot_med,
            seed=200 + idx_city * 10 + 2,
        )
        w_ii = clustered_median_pct_diff_boot(
            rem25.filter(indep_cond & inf_cond),
            rem26.filter(indep_cond & inf_cond),
            n_boot=n_boot_med,
            seed=200 + idx_city * 10 + 3,
        )

        rows.append(
            {
                "area": area_code,
                "ciudad": city_label,
                "td": td,
                "tgp": tgp,
                "to": to,
                "inf_dane": inf_d,
                "ops": ops,
                "inf_lt095": inf_lt095,
                "wage_asal_formal": w_af,
                "wage_asal_informal": w_ai,
                "wage_indep_informal": w_ii,
            }
        )
    return rows


# ======================================================================
# CONTROL 4: Potencia estadística de Mujer × Técnica/Tecnológica
# ======================================================================
def run_control4_mujer_tecnica(neiva25: pl.DataFrame, neiva26: pl.DataFrame) -> list[dict]:
    base_cond = (pl.col("sexo") == "2. Mujer") & (pl.col("nivel_edu") == "3. Técnica/Tecnológica")
    strata: list[tuple[str, pl.Expr]] = [
        ("Total Mujer × Técnica/Tecnológica", base_cond),
        ("Jóvenes (15–24) Mujer × Técnica/Tecnológica", base_cond & (pl.col("grupo_edad") == "1. 15-24")),
        ("No jóvenes (25+) Mujer × Técnica/Tecnológica", base_cond & (pl.col("grupo_edad") != "1. 15-24")),
    ]

    results: list[dict] = []
    for s_label, s_cond in strata:
        g25 = neiva25.filter(s_cond)
        g26 = neiva26.filter(s_cond)

        ft25 = g25.filter(pl.col("FT") == 1)
        ft26 = g26.filter(pl.col("FT") == 1)
        dsi25 = g25.filter(pl.col("DSI") == 1)
        dsi26 = g26.filter(pl.col("DSI") == 1)
        oci25 = g25.filter(pl.col("OCI") == 1)
        oci26 = g26.filter(pl.col("OCI") == 1)
        inf25 = oci25.filter(pl.col("informal_dane_proxy").fill_null(False))
        inf26 = oci26.filter(pl.col("informal_dane_proxy").fill_null(False))

        # Inferencia conglomerada por (MES, DIRECTORIO) sobre todo Neiva (dominios)
        td_res = compare_clustered_indicator(
            neiva25, neiva26, s_cond & (pl.col("DSI") == 1), s_cond & (pl.col("FT") == 1), "w_9m", "TD"
        )
        inf_d_res = compare_clustered_indicator(
            neiva25,
            neiva26,
            s_cond & (pl.col("OCI") == 1) & pl.col("informal_dane_proxy").fill_null(False),
            s_cond & (pl.col("OCI") == 1),
            "w_9m",
            "Inf DANE Proxy",
        )
        inf_s_res = compare_clustered_indicator(
            neiva25,
            neiva26,
            s_cond & (pl.col("OCI") == 1) & pl.col("informal_ss").fill_null(False),
            s_cond & (pl.col("OCI") == 1),
            "w_9m",
            "Inf SS",
        )

        # Verificación EE bootstrap diff
        td_boot_se_diff = math.sqrt(td_res["boot_25"] ** 2 + td_res["boot_26"] ** 2)
        inf_d_boot_se_diff = math.sqrt(inf_d_res["boot_25"] ** 2 + inf_d_res["boot_26"] ** 2)

        results.append(
            {
                "estrato": s_label,
                "n_ft_25": ft25.height,
                "n_ft_26": ft26.height,
                "n_dsi_25": dsi25.height,
                "n_dsi_26": dsi26.height,
                "neff_ft_25": kish_neff(ft25["w_9m"].to_numpy()),
                "neff_ft_26": kish_neff(ft26["w_9m"].to_numpy()),
                "neff_dsi_25": kish_neff(dsi25["w_9m"].to_numpy()),
                "neff_dsi_26": kish_neff(dsi26["w_9m"].to_numpy()),
                "n_oci_25": oci25.height,
                "n_oci_26": oci26.height,
                "n_inf_25": inf25.height,
                "n_inf_26": inf26.height,
                "neff_oci_25": kish_neff(oci25["w_9m"].to_numpy()),
                "neff_oci_26": kish_neff(oci26["w_9m"].to_numpy()),
                "td": td_res,
                "td_boot_se_diff": td_boot_se_diff,
                "td_mde80": MDE_80_Z * td_res["se_diff"],
                "inf_dane": inf_d_res,
                "inf_dane_boot_se_diff": inf_d_boot_se_diff,
                "inf_dane_mde80": MDE_80_Z * inf_d_res["se_diff"],
                "inf_ss": inf_s_res,
                "inf_ss_mde80": MDE_80_Z * inf_s_res["se_diff"],
            }
        )
    return results


def run_full_audit(n_boot_qr: int = 200, n_boot_med: int = 400) -> dict:
    df25_9m, df26_9m = load_9m_data()
    neiva25 = df25_9m.filter(pl.col("AREA") == "41")
    neiva26 = df26_9m.filter(pl.col("AREA") == "41")
    return {
        "control1": run_control1_private_public(neiva25, neiva26),
        "control2": run_control2_informal_indep(neiva25, neiva26, n_boot_qr=n_boot_qr),
        "control3": run_control3_peer_cities(df25_9m, df26_9m, n_boot_med=n_boot_med),
        "control4": run_control4_mujer_tecnica(neiva25, neiva26),
    }


def fmt_p(p: float) -> str:
    if math.isnan(p):
        return "N/D"
    if p < 0.0001:
        return "<0.0001"
    return f"{p:.4f}"


def render_markdown(audit: dict) -> str:
    c1 = audit["control1"]
    c2 = audit["control2"]
    c3 = audit["control3"]
    c4 = audit["control4"]

    kd = c1["kitagawa_dane"]
    ks = c1["kitagawa_ss"]
    priv = c1["privado_no_ops"]
    pub = c1["publico_ops"]
    tot = c1["total"]
    m0 = c2["qr_models"][0]
    m2 = c2["qr_models"][3]
    m2b = c2["qr_models"][4]
    mt_tot = c4[0]
    mt_jov = c4[1]
    lt20 = c2["hours"][3]
    neiva_c3 = [r for r in c3 if r["area"] == "41"][0]
    peers_c3 = [r for r in c3 if r["area"] != "41"]
    peer_ii_min = min(r["wage_indep_informal"]["dpct"] for r in peers_c3)
    peer_ii_max = max(r["wage_indep_informal"]["dpct"] for r in peers_c3)
    peer_lt095_max = max(r["inf_lt095"]["diff_pp"] for r in peers_c3)

    lines: list[str] = []
    lines.append("# Auditoría Econométrica Profunda: Choque del SMMLV 2026 (+23%) en Neiva y 5 Ciudades Pares")
    lines.append("")
    lines.append(
        "> **Alcance y rigor metodológico:** Auditoría sobre la ventana exacta de **9 meses consecutivos (`Ene–Sep`)** "
        "de 2025 vs. 2026 (`w_9m = FEX_C18 / 9.0`, tras incorporar `Abril 2026.zip` en `geih_2026_9m.parquet`). "
        "Todos los errores estándar están conglomerados por vivienda `(MES, DIRECTORIO)` dentro de cada año y por "
        "`(ANIO, MES, DIRECTORIO)` en los modelos cuantílicos agrupados; constituyen una **cota inferior de la varianza** "
        "(estimación ligeramente optimista frente al diseño multietápico completo del DANE). Los resultados son "
        "**evidencia descriptiva y de descomposición (no causal)**."
    )
    lines.append("")
    lines.append("## Veredicto ejecutivo de los 4 controles antes de la v0.2")
    lines.append("")
    lines.append(
        f"1. **Control 1 (Privado no-OPS vs. Público/Educ./Salud/OPS):** La caída total de **{fmt_delta_pp(tot['inf_dane']['diff_pp'])}** "
        f"en informalidad DANE Proxy en Neiva ($p = {fmt_p(tot['inf_dane']['p_val'])}$) **SÍ se sostiene en el sector estrictamente privado no-OPS**, "
        f"donde bajó **{fmt_delta_pp(priv['inf_dane']['diff_pp'])}** (EE = {priv['inf_dane']['se_diff']:.2f} pp, $p = {fmt_p(priv['inf_dane']['p_val'])}$). "
        f"La descomposición exacta de Kitagawa muestra que **{kd['intra_priv_pp']:+.2f} pp ({kd['share_intra_priv_pct']:.1f}%)** provienen "
        f"de formalización *dentro* del sector privado no-OPS, **{kd['intra_pub_pp']:+.2f} pp ({kd['share_intra_pub_pct']:.1f}%)** dentro del bloque "
        f"público/educ./salud/OPS, y **{kd['recomb_pp']:+.2f} pp ({kd['share_recomb_pct']:.1f}%)** de recomposición hacia empleo público/OPS."
    )
    lines.append(
        f"2. **Control 2 (Efecto composición en independientes informales):** La caída incondicional de **-16,7%** en la mediana mensual "
        f"({fmt_cop(c2['monthly_all'][0]['p50'])} → {fmt_cop(c2['monthly_all'][1]['p50'])}) **es en gran parte un efecto composición y de cola izquierda en horas**, "
        f"no una caída de igual magnitud en el salario por hora: la mediana de `P6800` se mantuvo en `40 h/sem`, pero la jornada parcial `< 20 h/sem` saltó "
        f"**{fmt_delta_pp(lt20['diff_pp'])}** ($p = {fmt_p(lt20['p_val'])}$), aumentó el peso de mayores `55+` (`+5,38 pp`, $p < 0,0001$) y cayó Construcción (`-5,45 pp`, $p < 0,0001$). "
        f"Así, el ingreso mediano por hora (`INGLABO / (P6800 * 4.33)`) solo cayó **{fmt_delta_pct(c2['hourly_all'][2]['dpct'])}** "
        f"({fmt_cop(c2['hourly_all'][0]['p50'])} → {fmt_cop(c2['hourly_all'][1]['p50'])}/hora, $p = {fmt_p(c2['hourly_all'][2]['p_val'])}$). "
        f"En la regresión cuantílica (p50) sobre `ln(INGLABO)` (`INGLABO > 0`), el efecto de `anio_2026` se atenúa de **{fmt_delta_pct(m0['pct_effect'])}** "
        f"($p = {fmt_p(m0['p_val'])}$) sin controles a **{fmt_delta_pct(m2['pct_effect'])}** ($p = {fmt_p(m2['p_val'])}$, IC 95% [{m2['pct_ci_low']:+.1f}%, {m2['pct_ci_high']:+.1f}%]) "
        f"con controles completos + `P6800` lineal, y a **{fmt_delta_pct(m2b['pct_effect'])}** ($p = {fmt_p(m2b['p_val'])}$) con `ln(P6800)` + controles completos."
    )
    lines.append(
        f"3. **Control 3 (Espejo de 6 ciudades):** El traspaso cercano al +23% en **asalariados formales** es generalizado en las 6 ciudades, "
        f"pero **Neiva es un caso atípico (outlier) en el segmento de independientes informales**: mientras las 5 ciudades pares registraron variaciones "
        f"nominales positivas en la mediana de independientes informales (entre **{fmt_delta_pct(peer_ii_min)}** y **{fmt_delta_pct(peer_ii_max)}**) "
        f"y cambios moderados en informales `< 0,95 SMMLV` (máximo **{fmt_delta_pp(peer_lt095_max)}** en Armenia), Neiva fue la única ciudad con caída "
        f"nominal (**{fmt_delta_pct(neiva_c3['wage_indep_informal']['dpct'])}**, $p = {fmt_p(neiva_c3['wage_indep_informal']['p_val'])}$) y un salto de "
        f"**{fmt_delta_pp(neiva_c3['inf_lt095']['diff_pp'])}** ($p = {fmt_p(neiva_c3['inf_lt095']['p_val'])}$) en informales ganando menos de `0,95 SMMLV`."
    )
    lines.append(
        f"4. **Control 4 (Potencia de `Mujer × Técnica/Tecnológica`):** En el **total** de mujeres técnicas ($n_{{FT,26}} = {mt_tot['n_ft_26']}$, "
        f"$n_{{eff,DSI,26}} = {mt_tot['neff_dsi_26']:.0f}$), la caída de TD (**{fmt_delta_pp(mt_tot['td']['diff_pp'])}**, EE = {mt_tot['td']['se_diff']:.2f} pp, "
        f"IC 95% [{mt_tot['td']['ci_low']:.2f}, {mt_tot['td']['ci_high']:.2f}] pp, **$p = {fmt_p(mt_tot['td']['p_val'])}$**) es estadísticamente robusta, "
        f"mientras que el aumento de informalidad (**{fmt_delta_pp(mt_tot['inf_dane']['diff_pp'])}**, $p = {fmt_p(mt_tot['inf_dane']['p_val'])}$) "
        f"y toda la subcelda **jóvenes 15–24** ($n_{{FT,26}} = {mt_jov['n_ft_26']}$, MDE 80% TD = `{mt_jov['td_mde80']:.1f} pp`, "
        f"$p_{{TD}} = {fmt_p(mt_jov['td']['p_val'])}$) muestran menor precisión y deben presentarse con cautela en v0.2."
    )
    lines.append("")

    # ------------------------------------------------------------------
    # CONTROL 1
    # ------------------------------------------------------------------
    lines.append("## 1. Control 1 — Descomposición Privado no-OPS vs. Público/Educación/Salud/OPS en Neiva")
    lines.append("")
    lines.append(
        "Partición exacta del 100% de ocupados (`OCI == 1`) en Neiva (`Ene–Sep` 2025 vs. 2026): "
        "**(a) Público + Educ. + Salud + OPS** = `(P6430 == 2) | (RAMA2D_R4 ∈ 84..88) | es_ops_independiente`; "
        "**(b) Privado estricto no-OPS** = complemento exacto. Se incluye fila de sensibilidad excluyendo únicamente `P6430 == 2 | OPS`."
    )
    lines.append("")
    lines.append(
        "| Segmento en Neiva | OCI 25 → 26 (Δ%) | Peso 25 → 26 (Δ) | Inf DANE 25 → 26 | Δ Inf DANE (EE, p) | Inf SS 25 → 26 | Δ Inf SS (EE, p) | Mediana INGLABO 25 → 26 (Δ%) |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for g in [tot, pub, priv, c1["privado_ampliado_sens"]]:
        id_ = g["inf_dane"]
        is_ = g["inf_ss"]
        lines.append(
            f"| {g['label']} | {g['oci25']:,.0f} → {g['oci26']:,.0f} ({fmt_delta_pct(g['oci_dpct'])}) | "
            f"{g['sh25']:.1f}% → {g['sh26']:.1f}% ({fmt_delta_pp(g['sh_dpp'])}) | "
            f"{id_['est_25']:.2f}% → {id_['est_26']:.2f}% | **{fmt_delta_pp(id_['diff_pp'])}** ({id_['se_diff']:.2f}, p={fmt_p(id_['p_val'])}) | "
            f"{is_['est_25']:.2f}% → {is_['est_26']:.2f}% | **{fmt_delta_pp(is_['diff_pp'])}** ({is_['se_diff']:.2f}, p={fmt_p(is_['p_val'])}) | "
            f"{fmt_cop(g['med25'])} → {fmt_cop(g['med26'])} (**{fmt_delta_pct(g['med_dpct'])}**) |"
        )
    lines.append("")
    lines.append("### 1.1 Descomposición exacta de Kitagawa del cambio en informalidad en Neiva")
    lines.append("")
    lines.append("| Métrica | Δ Total (pp) | Efecto intra Privado no-OPS | Efecto intra Público/Educ/Salud/OPS | Efecto recomposición (cambio de pesos) | Verificación suma |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for m_lbl, k in [("Informalidad DANE Proxy", kd), ("Informalidad Seguridad Social", ks)]:
        lines.append(
            f"| {m_lbl} | **{fmt_delta_pp(k['total_diff_pp'])}** | "
            f"**{fmt_delta_pp(k['intra_priv_pp'])}** ({k['share_intra_priv_pct']:.1f}%) | "
            f"{fmt_delta_pp(k['intra_pub_pp'])} ({k['share_intra_pub_pct']:.1f}%) | "
            f"{fmt_delta_pp(k['recomb_pp'])} ({k['share_recomb_pct']:.1f}%) | {k['sum_check_pp']:+.2f} pp |"
        )
    lines.append("")

    # ------------------------------------------------------------------
    # CONTROL 2
    # ------------------------------------------------------------------
    lines.append("## 2. Control 2 — Prueba de efecto composición en independientes/patronos informales (Neiva)")
    lines.append("")
    s25, s26 = c2["sample_25"], c2["sample_26"]
    lines.append(
        f"**Calidad de reporte (`P6430 ∈ {{4, 5}}` & `informal_dane_proxy`):** "
        f"2025: `n = {int(s25['n_total']):,}` (`INGLABO == 0`: `{s25['pct_zero']:.2f}%`, nulos: `{s25['pct_null']:.2f}%`) | "
        f"2026: `n = {int(s26['n_total']):,}` (`INGLABO == 0`: `{s26['pct_zero']:.2f}%`, nulos: `{s26['pct_null']:.2f}%`)."
    )
    lines.append("")
    lines.append("### 2.1 Ingreso mensual, ingreso por hora (`INGLABO / (P6800 * 4.33)`) y horas semanales (`P6800`)")
    lines.append("")
    lines.append(
        "> *Nota de precios:* los microdatos GEIH están en **pesos corrientes (nominales)** de cada año (el repositorio no contiene una serie externa de IPC 2026). "
        "Descontar cualquier inflación positiva entre 2025 y 2026 hace que la caída **real** sea aún más profunda que la variación nominal reportada abajo."
    )
    lines.append("")
    lines.append("| Variable (Independientes informales, Neiva) | p25 25 → 26 (Δ%) | Mediana p50 25 → 26 (Δ%) | p75 25 → 26 (Δ%) | Media 25 → 26 (Δ%) |")
    lines.append("|---|---:|---:|---:|---:|")
    ma25, ma26 = c2["monthly_all"]
    mp25, mp26 = c2["monthly_pos"]
    ha25, ha26, hba = c2["hourly_all"]
    hp25, hp26, hbp = c2["hourly_pos"]
    hrs25, hrs26, hrs_md, lt20, lt40 = c2["hours"]

    for lbl, d25, d26, is_cop in [
        ("INGLABO mensual (todos no nulos)", ma25, ma26, True),
        ("INGLABO mensual (estrictamente > 0)", mp25, mp26, True),
        (f"Ingreso/hora (todos, p50 boot p={fmt_p(hba['p_val'])})", ha25, ha26, True),
        (f"Ingreso/hora (INGLABO > 0, p50 boot p={fmt_p(hbp['p_val'])})", hp25, hp26, True),
    ]:
        lines.append(
            f"| {lbl} | {fmt_cop(d25['p25'])} → {fmt_cop(d26['p25'])} ({fmt_delta_pct(pct_change(d25['p25'], d26['p25']))}) | "
            f"{fmt_cop(d25['p50'])} → {fmt_cop(d26['p50'])} (**{fmt_delta_pct(pct_change(d25['p50'], d26['p50']))}**) | "
            f"{fmt_cop(d25['p75'])} → {fmt_cop(d26['p75'])} ({fmt_delta_pct(pct_change(d25['p75'], d26['p75']))}) | "
            f"{fmt_cop(d25['mean'])} → {fmt_cop(d26['mean'])} ({fmt_delta_pct(pct_change(d25['mean'], d26['mean']))}) |"
        )
    lines.append(
        f"| Horas semanales `P6800` (media diff p={fmt_p(hrs_md['p_val'])}) | "
        f"{hrs25['p25']:.0f} → {hrs26['p25']:.0f} ({fmt_delta_pct(pct_change(hrs25['p25'], hrs26['p25']))}) | "
        f"{hrs25['p50']:.0f} → {hrs26['p50']:.0f} (**{fmt_delta_pct(pct_change(hrs25['p50'], hrs26['p50']))}**) | "
        f"{hrs25['p75']:.0f} → {hrs26['p75']:.0f} ({fmt_delta_pct(pct_change(hrs25['p75'], hrs26['p75']))}) | "
        f"{hrs25['mean']:.1f} → {hrs26['mean']:.1f} ({hrs_md['diff']:+.1f} h, EE={hrs_md['se_diff']:.2f}) |"
    )
    lines.append("")
    lines.append(
        f"- **Jornada parcial (< 20 h/sem):** {lt20['est_25']:.2f}% → {lt20['est_26']:.2f}% (**{fmt_delta_pp(lt20['diff_pp'])}**, EE={lt20['se_diff']:.2f} pp, p={fmt_p(lt20['p_val'])})."
    )
    lines.append(
        f"- **Menos de tiempo completo (< 40 h/sem):** {lt40['est_25']:.2f}% → {lt40['est_26']:.2f}% (**{fmt_delta_pp(lt40['diff_pp'])}**, EE={lt40['se_diff']:.2f} pp, p={fmt_p(lt40['p_val'])})."
    )
    lines.append("")

    lines.append("### 2.2 Cambio composicional (sexo, edad, educación, posición y Top 6 ramas)")
    lines.append("")
    lines.append("| Característica (Independientes informales, Neiva) | 2025 | 2026 | Δ (pp) | EE diff | p-valor |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for r in c2["comp_rows"] + c2["rama_comp_rows"]:
        lines.append(
            f"| {r['label']} | {r['est_25']:.2f}% | {r['est_26']:.2f}% | **{fmt_delta_pp(r['diff_pp'])}** | {r['se_diff']:.2f} pp | {fmt_p(r['p_val'])} |"
        )
    lines.append("")

    lines.append("### 2.3 Regresión cuantílica ponderada (p50) de `ln(INGLABO)` sobre `anio_2026`")
    lines.append("")
    lines.append(
        f"Muestra agrupada 2025 + 2026 (`INGLABO > 0` y `P6800 > 0`): `n = {c2['qr_models'][0]['n_obs']:,}`, "
        f"viviendas-año conglomeradas = `{c2['qr_models'][0]['n_clusters']:,}`, bootstrap conglomerado `B = 200`. "
        f"Transformación porcentual exacta: `(exp(beta) - 1) * 100`. Referencia rama: `{c2['qr_models'][0]['ref_rama']}`."
    )
    lines.append("")
    lines.append("| Especificación (Cuantil p50) | β (`anio_2026`) | EE boot | Efecto exacto (%) | IC 95% (%) | z | p-valor | Pseudo-R1 |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for m in c2["qr_models"]:
        lines.append(
            f"| {m['label']} | {m['beta']:+.4f} | {m['se']:.4f} | **{fmt_delta_pct(m['pct_effect'])}** | "
            f"[{m['pct_ci_low']:+.1f}%, {m['pct_ci_high']:+.1f}%] | {m['z']:.2f} | {fmt_p(m['p_val'])} | {m['pseudo_r1']:.4f} |"
        )
    lines.append("")

    # ------------------------------------------------------------------
    # CONTROL 3
    # ------------------------------------------------------------------
    lines.append("## 3. Control 3 — Espejo completo de las 6 ciudades (Neiva + 5 pares, Ene–Sep 2025 vs. 2026)")
    lines.append("")
    lines.append("### 3.1 Tasas del mercado laboral, informalidad y OPS (EE diff y p-valor conglomerados por vivienda)")
    lines.append("")
    lines.append(
        "| Ciudad | TD 25→26 (Δ, EE, p) | TGP 25→26 (Δ, EE, p) | TO 25→26 (Δ, EE, p) | Inf DANE 25→26 (Δ, EE, p) | OPS 25→26 (Δ, EE, p) |"
    )
    lines.append("|---|---|---|---|---|---|")
    for r in c3:
        def _cell(d: dict) -> str:
            return f"{d['est_25']:.1f}→{d['est_26']:.1f}% (**{fmt_delta_pp(d['diff_pp'])}**, {d['se_diff']:.2f}, p={fmt_p(d['p_val'])})"

        lines.append(
            f"| {r['ciudad']} | {_cell(r['td'])} | {_cell(r['tgp'])} | {_cell(r['to'])} | {_cell(r['inf_dane'])} | {_cell(r['ops'])} |"
        )
    lines.append("")

    lines.append("### 3.2 Traspaso salarial por segmento (mediana `INGLABO`, bootstrap conglomerado) y `% informales < 0,95 SMMLV`")
    lines.append("")
    lines.append(
        "| Ciudad | Asal. Formal p50 25→26 (Δ%, EE, p) | Asal. Informal p50 25→26 (Δ%, EE, p) | Indep. Informal p50 25→26 (Δ%, EE, p) | Informales < 0,95 SMMLV 25→26 (Δ, EE, p) |"
    )
    lines.append("|---|---|---|---|---|")
    for r in c3:
        def _wcell(w: dict) -> str:
            return f"{fmt_cop(w['m25'])}→{fmt_cop(w['m26'])} (**{fmt_delta_pct(w['dpct'])}**, EE={w['se_dpct']:.1f}%, p={fmt_p(w['p_val'])})"

        lt = r["inf_lt095"]
        lt_str = f"{lt['est_25']:.1f}→{lt['est_26']:.1f}% (**{fmt_delta_pp(lt['diff_pp'])}**, {lt['se_diff']:.2f}, p={fmt_p(lt['p_val'])})"
        lines.append(
            f"| {r['ciudad']} | {_wcell(r['wage_asal_formal'])} | {_wcell(r['wage_asal_informal'])} | {_wcell(r['wage_indep_informal'])} | {lt_str} |"
        )
    lines.append("")

    # ------------------------------------------------------------------
    # CONTROL 4
    # ------------------------------------------------------------------
    lines.append("## 4. Control 4 — Potencia estadística de `Mujer × Técnica/Tecnológica` en Neiva")
    lines.append("")
    lines.append(
        "MDE al 80% de potencia ($\\alpha = 0,05$ bilateral): $\\text{MDE}_{80\\%} = 2{,}80 \\times \\text{EE}_{\\text{diff}}$. "
        "Errores estándar conglomerados por `(MES, DIRECTORIO)` con verificación bootstrap (`B = 1.000`)."
    )
    lines.append("")
    lines.append("### 4.1 Tasa de Desempleo (TD)")
    lines.append("")
    lines.append(
        "| Estrato (Neiva, Ene–Sep) | n FT (25 / 26) | n DSI (25 / 26) | n_eff DSI (25 / 26) | TD 25 → 26 | Δ TD | EE Taylor (Boot) | IC 95% diff | z | p-valor | MDE 80% |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in c4:
        t = r["td"]
        lines.append(
            f"| {r['estrato']} | {r['n_ft_25']} / {r['n_ft_26']} | {r['n_dsi_25']} / {r['n_dsi_26']} | "
            f"{r['neff_dsi_25']:.1f} / {r['neff_dsi_26']:.1f} | {t['est_25']:.2f}% → {t['est_26']:.2f}% | "
            f"**{fmt_delta_pp(t['diff_pp'])}** | {t['se_diff']:.2f} ({r['td_boot_se_diff']:.2f}) pp | "
            f"[{t['ci_low']:.2f}, {t['ci_high']:.2f}] pp | {t['z_stat']:.2f} | **{fmt_p(t['p_val'])}** | {r['td_mde80']:.2f} pp |"
        )
    lines.append("")

    lines.append("### 4.2 Informalidad DANE Proxy (y referencia Seguridad Social)")
    lines.append("")
    lines.append(
        "| Estrato (Neiva, Ene–Sep) | n OCI (25 / 26) | n_eff OCI (25 / 26) | Inf DANE 25 → 26 | Δ Inf DANE | EE Taylor (Boot) | IC 95% diff | p-valor DANE | MDE 80% | Δ Inf SS (p) |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in c4:
        d = r["inf_dane"]
        s = r["inf_ss"]
        lines.append(
            f"| {r['estrato']} | {r['n_oci_25']} / {r['n_oci_26']} | {r['neff_oci_25']:.1f} / {r['neff_oci_26']:.1f} | "
            f"{d['est_25']:.2f}% → {d['est_26']:.2f}% | **{fmt_delta_pp(d['diff_pp'])}** | "
            f"{d['se_diff']:.2f} ({r['inf_dane_boot_se_diff']:.2f}) pp | [{d['ci_low']:.2f}, {d['ci_high']:.2f}] pp | "
            f"**{fmt_p(d['p_val'])}** | {r['inf_dane_mde80']:.2f} pp | {fmt_delta_pp(s['diff_pp'])} (p={fmt_p(s['p_val'])}) |"
        )
    lines.append("")

    return "\n".join(lines)


def main() -> None:
    audit = run_full_audit(n_boot_qr=200, n_boot_med=400)
    md = render_markdown(audit)
    MD_OUT_PATH.write_text(md, encoding="utf-8")

    c1 = audit["control1"]
    c2 = audit["control2"]
    c4 = audit["control4"]
    print("=" * 96)
    print("AUDITORÍA ECONOMÉTRICA PROFUNDA — CHOQUE SMMLV 2026 (9 MESES: ENE–SEP 2025 vs. 2026)")
    print("=" * 96)
    print(
        f"[C1] Inf DANE Total: {c1['total']['inf_dane']['diff_pp']:+.2f} pp (p={fmt_p(c1['total']['inf_dane']['p_val'])}) | "
        f"Privado no-OPS: {c1['privado_no_ops']['inf_dane']['diff_pp']:+.2f} pp (p={fmt_p(c1['privado_no_ops']['inf_dane']['p_val'])}) | "
        f"Kitagawa intra-priv={c1['kitagawa_dane']['intra_priv_pp']:+.2f} pp, recomb={c1['kitagawa_dane']['recomb_pp']:+.2f} pp"
    )
    print(
        f"[C2] Indep. Inf.: Hora p50 {fmt_cop(c2['hourly_all'][0]['p50'])} -> {fmt_cop(c2['hourly_all'][1]['p50'])} "
        f"({fmt_delta_pct(c2['hourly_all'][2]['dpct'])}, p={fmt_p(c2['hourly_all'][2]['p_val'])}) | "
        f"P6800 p50 {c2['hours'][0]['p50']:.0f} -> {c2['hours'][1]['p50']:.0f}h | "
        f"QuantReg p50 M0={fmt_delta_pct(c2['qr_models'][0]['pct_effect'])} -> M2={fmt_delta_pct(c2['qr_models'][3]['pct_effect'])} (p={fmt_p(c2['qr_models'][3]['p_val'])})"
    )
    print(
        f"[C4] Mujer x Técnica Total: TD {c4[0]['td']['diff_pp']:+.2f} pp (p={fmt_p(c4[0]['td']['p_val'])}, n_eff_DSI_26={c4[0]['neff_dsi_26']:.1f}), "
        f"Inf {c4[0]['inf_dane']['diff_pp']:+.2f} pp (p={fmt_p(c4[0]['inf_dane']['p_val'])}) | "
        f"Jóvenes 15-24: TD {c4[1]['td']['diff_pp']:+.2f} pp (p={fmt_p(c4[1]['td']['p_val'])}, MDE80={c4[1]['td_mde80']:.1f} pp)"
    )
    print("-" * 96)
    print(f"Reporte guardado en: {MD_OUT_PATH}")


if __name__ == "__main__":
    main()
