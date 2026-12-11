"""Hito 4 — Entrenamiento de modelos econométricos del Módulo 1 (GEIH 2025 Anual).

Entrena con pesos oficiales (`FEX_C18 / 12`) y EE conglomerados por vivienda
`(MES, DIRECTORIO)`:
- Modelo 1: Probabilidad de desempleo (`DSI == 1` sobre `FT == 1`, Neiva).
- Modelo 2: Probabilidad de informalidad (`informal_dane_proxy` y sensibilidad
  `informal_ss` sobre `OCI == 1`, Neiva).
- Modelo 3: Regresión cuantílica (`p25`, `p50`, `p75`) de `ln(INGLABO)` en Neiva:
    * 3A: Perfil demográfico (alimenta el Oráculo Laboral).
    * 3B: Estructural con informalidad, OPS (`es_ops_independiente`) y `ln(P6800)`.
- Modelo 4: Comparativo condicional Neiva vs. 5 ciudades pares (`73, 63, 19, 50, 20`)
  para TD, informalidad DANE proxy y salario mediano (`p50`).

Exporta:
- `data/processed/oraculo_laboral_neiva_2025.json` (64 perfiles + coeficientes + benchmarks).
- `docs/modelos_econometricos_m1.md` (reporte técnico completo y calibración).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import polars as pl

from src.models.survey_econometrics import (
    fit_survey_logit,
    fit_survey_quantreg,
    predict_logit_with_ci,
    predict_quantreg_cop,
)
from src.models.validate_dane_trim import kish_neff

PARQUET_PATH = ROOT / "data" / "processed" / "geih_2025_anual.parquet"
JSON_OUT_PATH = ROOT / "data" / "processed" / "oraculo_laboral_neiva_2025.json"
MD_OUT_PATH = ROOT / "docs" / "modelos_econometricos_m1.md"

SIX_CITIES = ["41", "73", "63", "19", "50", "20"]
PEER_CITIES = [
    ("73", "ciudad_ibague", "Ibagué (73)"),
    ("63", "ciudad_armenia", "Armenia (63)"),
    ("19", "ciudad_popayan", "Popayán (19)"),
    ("50", "ciudad_villavicencio", "Villavicencio (50)"),
    ("20", "ciudad_valledupar", "Valledupar (20)"),
]

BASE_DEMO_COLS = [
    "const",
    "mujer",
    "edad_15_24",
    "edad_25_34",
    "edad_55_mas",
    "edu_basica",
    "edu_tecnica",
    "edu_univ",
    "es_jefe_hogar",
    "q1",
    "q2",
    "q3",
]

TD_INTERACT_COLS = BASE_DEMO_COLS + ["mujer_x_edu_tecnica"]

STRUCT_ING_COLS = BASE_DEMO_COLS + [
    "inf_dane_num",
    "ops_num",
    "ln_horas",
]

POOLED_CITY_COLS = BASE_DEMO_COLS + [c[1] for c in PEER_CITIES]


def prepare_features(df: pl.DataFrame) -> pl.DataFrame:
    """Construye matriz de covariables limpias para modelado econométrico."""
    return df.with_columns(
        [
            (pl.col("FEX_C18") / 12.0).alias("w_anual"),
            (pl.col("MES") + pl.lit("_") + pl.col("DIRECTORIO").cast(pl.String)).alias("cluster_id"),
            pl.lit(1.0).alias("const"),
            (pl.col("P3271") == 2).cast(pl.Float64).alias("mujer"),
            ((pl.col("P6040") >= 15) & (pl.col("P6040") <= 24)).cast(pl.Float64).alias("edad_15_24"),
            ((pl.col("P6040") >= 25) & (pl.col("P6040") <= 34)).cast(pl.Float64).alias("edad_25_34"),
            (pl.col("P6040") >= 55).cast(pl.Float64).alias("edad_55_mas"),
            pl.col("P3042").is_in([1, 2, 3, 4]).cast(pl.Float64).alias("edu_basica"),
            pl.col("P3042").is_in([8, 9]).cast(pl.Float64).alias("edu_tecnica"),
            pl.col("P3042").is_in([10, 11, 12, 13]).cast(pl.Float64).alias("edu_univ"),
            (pl.col("P6050") == 1).cast(pl.Float64).alias("es_jefe_hogar"),
            pl.col("MES").is_in(["01", "02", "03"]).cast(pl.Float64).alias("q1"),
            pl.col("MES").is_in(["04", "05", "06"]).cast(pl.Float64).alias("q2"),
            pl.col("MES").is_in(["07", "08", "09"]).cast(pl.Float64).alias("q3"),
            ((pl.col("P3271") == 2) & pl.col("P3042").is_in([8, 9])).cast(pl.Float64).alias("mujer_x_edu_tecnica"),
            pl.col("informal_dane_proxy").fill_null(False).cast(pl.Float64).alias("inf_dane_num"),
            pl.col("es_ops_independiente").fill_null(False).cast(pl.Float64).alias("ops_num"),
            pl.when(pl.col("P6800") > 0).then(pl.col("P6800").cast(pl.Float64).log()).otherwise(None).alias("ln_horas"),
            pl.when(pl.col("INGLABO") > 0).then(pl.col("INGLABO").cast(pl.Float64).log()).otherwise(None).alias("ln_inglabo"),
            # Etiquetas legibles para calibración y soporte de perfiles
            pl.when(pl.col("P3271") == 1).then(pl.lit("Hombre")).otherwise(pl.lit("Mujer")).alias("sexo_lbl"),
            pl.when((pl.col("P6040") >= 15) & (pl.col("P6040") <= 24))
            .then(pl.lit("15-24"))
            .when((pl.col("P6040") >= 25) & (pl.col("P6040") <= 34))
            .then(pl.lit("25-34"))
            .when((pl.col("P6040") >= 35) & (pl.col("P6040") <= 54))
            .then(pl.lit("35-54"))
            .otherwise(pl.lit("55+"))
            .alias("edad_lbl"),
            pl.when(pl.col("P3042").is_in([1, 2, 3, 4]))
            .then(pl.lit("Básica o menos"))
            .when(pl.col("P3042").is_in([5, 6, 7]))
            .then(pl.lit("Media"))
            .when(pl.col("P3042").is_in([8, 9]))
            .then(pl.lit("Técnica/Tecnológica"))
            .when(pl.col("P3042").is_in([10, 11, 12, 13]))
            .then(pl.lit("Universitaria/Posgrado"))
            .otherwise(pl.lit("NS/NI"))
            .alias("edu_lbl"),
            pl.when(pl.col("P6050") == 1).then(pl.lit("Jefe")).otherwise(pl.lit("No jefe")).alias("jefe_lbl"),
        ]
        + [
            (pl.col("AREA") == code).cast(pl.Float64).alias(col_name)
            for code, col_name, _ in PEER_CITIES
        ]
    )


def extract_arrays(df: pl.DataFrame, target_col: str, x_cols: list[str]) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    y = df[target_col].to_numpy().astype(np.float64)
    X = df.select(x_cols).to_numpy().astype(np.float64)
    w = df["w_anual"].to_numpy().astype(np.float64)
    clusters = df["cluster_id"].to_numpy()
    return y, X, w, clusters


def serialize_logit(res: dict) -> dict:
    coefs = []
    for i, name in enumerate(res["col_names"]):
        ame = res["ame_pp"][i]
        coefs.append(
            {
                "variable": name,
                "beta": round(float(res["params"][i]), 5),
                "se_cluster": round(float(res["se"][i]), 5),
                "z": round(float(res["z"][i]), 3),
                "p_value": round(float(res["p_value"][i]), 5),
                "odds_ratio": round(float(res["odds_ratio"][i]), 4),
                "or_ci_low": round(float(res["or_ci_low"][i]), 4),
                "or_ci_high": round(float(res["or_ci_high"][i]), 4),
                "ame_pp": round(float(ame), 3) if ame is not None else None,
            }
        )
    return {
        "n_obs": res["n_obs"],
        "n_clusters": res["n_clusters"],
        "weighted_mean_y_pct": round(100.0 * res["weighted_mean_y"], 3),
        "weighted_mean_pred_pct": round(100.0 * res["weighted_mean_pred"], 3),
        "pseudo_r2": round(float(res["pseudo_r2"]), 4),
        "brier": round(float(res["brier"]), 5),
        "auc": round(float(res["auc"]), 4),
        "converged": res["converged"],
        "coefficients": coefs,
    }


def serialize_quantreg(qr_dict: dict) -> dict:
    out: dict[str, dict] = {}
    for q, res in qr_dict.items():
        key = f"p{int(round(q * 100))}"
        coefs = []
        for i, name in enumerate(res["col_names"]):
            coefs.append(
                {
                    "variable": name,
                    "beta": round(float(res["params"][i]), 5),
                    "se_boot": round(float(res["se"][i]), 5),
                    "z": round(float(res["z"][i]), 3),
                    "p_value": round(float(res["p_value"][i]), 5),
                    "pct_effect": round(float(res["pct_effect"][i]), 2) if name != "const" else None,
                }
            )
        out[key] = {
            "q": q,
            "n_obs": res["n_obs"],
            "n_clusters": res["n_clusters"],
            "n_boot": res["n_boot"],
            "pseudo_r1": round(float(res["pseudo_r1"]), 4),
            "coefficients": coefs,
        }
    return out


def build_profile_grid(
    neiva_ft: pl.DataFrame,
    neiva_oci: pl.DataFrame,
    m_td: dict,
    use_td_interaction: bool,
    m_inf_dane: dict,
    m_inf_ss: dict,
    m_ops: dict,
    m_ing_3a: dict,
    m4a_td: dict,
    m4b_inf: dict,
    m4c_ing: dict,
) -> list[dict]:
    """Genera los 64 perfiles demográficos del Oráculo Laboral de Neiva + espejo regional."""
    sexos = [("Hombre", 0.0), ("Mujer", 1.0)]
    edades = [
        ("15-24", 1.0, 0.0, 0.0),
        ("25-34", 0.0, 1.0, 0.0),
        ("35-54", 0.0, 0.0, 0.0),
        ("55+", 0.0, 0.0, 1.0),
    ]
    edus = [
        ("Básica o menos", 1.0, 0.0, 0.0),
        ("Media", 0.0, 0.0, 0.0),
        ("Técnica/Tecnológica", 0.0, 1.0, 0.0),
        ("Universitaria/Posgrado", 0.0, 0.0, 1.0),
    ]
    jefes = [("No jefe", 0.0), ("Jefe", 1.0)]

    meta_rows: list[dict] = []
    X_base_list: list[list[float]] = []
    X_td_list: list[list[float]] = []

    for sexo_lbl, mujer in sexos:
        for edad_lbl, e15, e25, e55 in edades:
            for edu_lbl, eb, et, eu in edus:
                for jefe_lbl, jefe in jefes:
                    # Balance anual de trimestres (0.25 cada trimestre)
                    base_vec = [1.0, mujer, e15, e25, e55, eb, et, eu, jefe, 0.25, 0.25, 0.25]
                    X_base_list.append(base_vec)
                    if use_td_interaction:
                        X_td_list.append(base_vec + [mujer * et])
                    else:
                        X_td_list.append(base_vec)

                    # Soporte muestral real del perfil en la base anual de Neiva
                    sub_ft = neiva_ft.filter(
                        (pl.col("sexo_lbl") == sexo_lbl)
                        & (pl.col("edad_lbl") == edad_lbl)
                        & (pl.col("edu_lbl") == edu_lbl)
                        & (pl.col("jefe_lbl") == jefe_lbl)
                    )
                    sub_oci = neiva_oci.filter(
                        (pl.col("sexo_lbl") == sexo_lbl)
                        & (pl.col("edad_lbl") == edad_lbl)
                        & (pl.col("edu_lbl") == edu_lbl)
                        & (pl.col("jefe_lbl") == jefe_lbl)
                    )
                    sub_dsi = sub_ft.filter(pl.col("DSI") == 1)
                    neff_dsi = kish_neff(sub_dsi["w_anual"].to_numpy())
                    meta_rows.append(
                        {
                            "sexo": sexo_lbl,
                            "grupo_edad": edad_lbl,
                            "nivel_edu": edu_lbl,
                            "jefe_hogar": jefe_lbl,
                            "support_n_ft": sub_ft.height,
                            "support_n_oci": sub_oci.height,
                            "support_n_dsi": sub_dsi.height,
                            "support_neff_dsi": round(float(neff_dsi), 1),
                            "support_flag": "directo" if neff_dsi >= 30.0 else "modelo_parametrico",
                        }
                    )

    X_base = np.asarray(X_base_list, dtype=np.float64)
    X_td = np.asarray(X_td_list, dtype=np.float64)

    pred_td = predict_logit_with_ci(m_td, X_td)
    pred_inf_d = predict_logit_with_ci(m_inf_dane, X_base)
    pred_inf_s = predict_logit_with_ci(m_inf_ss, X_base)
    pred_ops = predict_logit_with_ci(m_ops, X_base)
    pred_ing = predict_quantreg_cop(m_ing_3a, X_base)

    # Predicciones del espejo regional para los 64 perfiles en las 6 ciudades (Modelo 4)
    city_mirror_preds: dict[str, dict] = {}
    peer_codes = [c[0] for c in PEER_CITIES]
    for code in SIX_CITIES:
        city_dummies = np.zeros((X_base.shape[0], len(peer_codes)), dtype=np.float64)
        if code in peer_codes:
            city_dummies[:, peer_codes.index(code)] = 1.0
        X_city = np.hstack([X_base, city_dummies])
        p_td_c = predict_logit_with_ci(m4a_td, X_city)
        p_inf_c = predict_logit_with_ci(m4b_inf, X_city)
        p_ing_c = predict_quantreg_cop(m4c_ing, X_city)
        city_mirror_preds[code] = {
            "td_prob": p_td_c["prob"],
            "td_ci_low": p_td_c["ci_low"],
            "td_ci_high": p_td_c["ci_high"],
            "inf_dane_prob": p_inf_c["prob"],
            "ing_p50": p_ing_c["p50"],
        }

    profiles: list[dict] = []
    for i, m in enumerate(meta_rows):
        mirror_i = {
            code: {
                "td_prob": round(float(city_mirror_preds[code]["td_prob"][i]), 5),
                "td_ci_low": round(float(city_mirror_preds[code]["td_ci_low"][i]), 5),
                "td_ci_high": round(float(city_mirror_preds[code]["td_ci_high"][i]), 5),
                "inf_dane_prob": round(float(city_mirror_preds[code]["inf_dane_prob"][i]), 5),
                "ing_p50": int(round(float(city_mirror_preds[code]["ing_p50"][i]))),
            }
            for code in SIX_CITIES
        }
        p = dict(m)
        p.update(
            {
                "td_prob": round(float(pred_td["prob"][i]), 5),
                "td_ci_low": round(float(pred_td["ci_low"][i]), 5),
                "td_ci_high": round(float(pred_td["ci_high"][i]), 5),
                "td_cve_pct": round(float(pred_td["cve_pct"][i]), 2),
                "inf_dane_prob": round(float(pred_inf_d["prob"][i]), 5),
                "inf_dane_ci_low": round(float(pred_inf_d["ci_low"][i]), 5),
                "inf_dane_ci_high": round(float(pred_inf_d["ci_high"][i]), 5),
                "inf_ss_prob": round(float(pred_inf_s["prob"][i]), 5),
                "inf_ss_ci_low": round(float(pred_inf_s["ci_low"][i]), 5),
                "inf_ss_ci_high": round(float(pred_inf_s["ci_high"][i]), 5),
                "ops_prob": round(float(pred_ops["prob"][i]), 5),
                "ops_ci_low": round(float(pred_ops["ci_low"][i]), 5),
                "ops_ci_high": round(float(pred_ops["ci_high"][i]), 5),
                "ing_p25": int(round(float(pred_ing["p25"][i]))),
                "ing_p50": int(round(float(pred_ing["p50"][i]))),
                "ing_p75": int(round(float(pred_ing["p75"][i]))),
                "ing_p50_ci_low": int(round(float(pred_ing["p50_ci_low"][i]))),
                "ing_p50_ci_high": int(round(float(pred_ing["p50_ci_high"][i]))),
                "city_mirror": mirror_i,
            }
        )
        profiles.append(p)
    return profiles


def compute_calibration_table(neiva_ft: pl.DataFrame, m_td: dict, td_cols: list[str]) -> list[dict]:
    _, X_ft, w_ft, _ = extract_arrays(neiva_ft, "DSI", td_cols)
    pred_p = predict_logit_with_ci(m_td, X_ft)["prob"]
    df_cal = neiva_ft.with_columns(pl.Series("td_pred", pred_p))

    rows: list[dict] = []
    # Total Neiva
    tot_w = float(df_cal["w_anual"].sum())
    obs_tot = 100.0 * float((df_cal["DSI"] * df_cal["w_anual"]).sum()) / tot_w
    pred_tot = 100.0 * float((df_cal["td_pred"] * df_cal["w_anual"]).sum()) / tot_w
    rows.append({"dim": "Total", "cat": "Neiva (41)", "obs_pct": obs_tot, "pred_pct": pred_tot, "diff_pp": pred_tot - obs_tot})

    for dim_lbl, col in (("Sexo", "sexo_lbl"), ("Edad", "edad_lbl"), ("Educación", "edu_lbl")):
        for cat in sorted(df_cal[col].unique().to_list()):
            g = df_cal.filter(pl.col(col) == cat)
            gw = float(g["w_anual"].sum())
            obs = 100.0 * float((g["DSI"] * g["w_anual"]).sum()) / gw
            pred = 100.0 * float((g["td_pred"] * g["w_anual"]).sum()) / gw
            rows.append({"dim": dim_lbl, "cat": cat, "obs_pct": obs, "pred_pct": pred, "diff_pp": pred - obs})
    return rows


def render_logit_md_table(res: dict) -> list[str]:
    lines = [
        "| Variable | $\\hat{\\beta}$ | EE (vivienda) | $z$ | $p$-valor | Odds Ratio | IC 95% OR | AME (pp) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | :---: | ---: |",
    ]
    for i, name in enumerate(res["col_names"]):
        ame = res["ame_pp"][i]
        ame_s = f"{ame:+.2f}" if ame is not None else "—"
        lines.append(
            f"| `{name}` | {res['params'][i]:+.4f} | {res['se'][i]:.4f} | {res['z'][i]:+.2f} | "
            f"{res['p_value'][i]:.4f} | {res['odds_ratio'][i]:.3f} | "
            f"[{res['or_ci_low'][i]:.3f}, {res['or_ci_high'][i]:.3f}] | {ame_s} |"
        )
    return lines


def render_quantreg_md_table(qr_dict: dict) -> list[str]:
    lines = [
        "| Variable | p25 $\\hat{\\beta}$ (% ef.) | p25 $p$ | p50 $\\hat{\\beta}$ (% ef.) | p50 $p$ | p75 $\\hat{\\beta}$ (% ef.) | p75 $p$ |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    cols = qr_dict[0.50]["col_names"]
    for i, name in enumerate(cols):
        cells = []
        for q in (0.25, 0.50, 0.75):
            r = qr_dict[q]
            b = r["params"][i]
            p = r["p_value"][i]
            if name == "const":
                cells.append(f"{b:+.4f}")
            else:
                ef = r["pct_effect"][i]
                cells.append(f"{b:+.4f} ({ef:+.1f}%)")
            cells.append(f"{p:.4f}")
        lines.append(f"| `{name}` | " + " | ".join(cells) + " |")
    return lines


def build_markdown_report(
    m_td_base: dict,
    m_td_int: dict,
    use_td_interaction: bool,
    cal_rows: list[dict],
    m_inf_dane: dict,
    m_inf_ss: dict,
    m_ing_3a: dict,
    m_ing_3b: dict,
    city_benchmarks: list[dict],
    profiles: list[dict],
) -> str:
    lines: list[str] = []
    lines.append("# Modelos Econométricos del Módulo 1 — Oráculo Laboral (GEIH 2025 Anual)")
    lines.append("")
    lines.append("**Base:** `data/processed/geih_2025_anual.parquet` (12 meses de 2025, `FEX_C18 / 12`).  ")
    lines.append("**Scripts:** `src/models/survey_econometrics.py` y `src/models/train_labor_models.py`.  ")
    lines.append("**Artefacto estático MVP:** `data/processed/oraculo_laboral_neiva_2025.json` (64 perfiles precalculados).")
    lines.append("")
    lines.append("> **Reglas de rigor (`docs/SCOPE.md`):** Todas las estimaciones son asociaciones condicionales sobre cortes transversales repetidos (**cero afirmaciones causales**). Los errores estándar conglomerados por vivienda `(MES, DIRECTORIO)` (sándwich exacto de Binder para Logit y bootstrap conglomerado `B = 200` para QuantReg) constituyen una **cota inferior de la varianza (estimación ligeramente optimista frente al diseño multietápico completo)** al no disponer de `SEGMENTO` (USM) ni estrato de diseño en los microdatos públicos.")
    lines.append("")

    # Modelo 1
    m_td = m_td_int if use_td_interaction else m_td_base
    idx_int = m_td_int["col_names"].index("mujer_x_edu_tecnica")
    lines.append("## 1. Modelo 1 — Probabilidad de Desempleo en Neiva (`DSI == 1` sobre `FT == 1`)")
    lines.append("")
    lines.append(
        f"- **Muestra:** `n = {m_td['n_obs']:,d}` personas en FT, `C = {m_td['n_clusters']:,d}` viviendas únicas. "
        f"**Categoría base:** Hombre, 35–54 años, Media, No jefe de hogar, Q4."
    )
    lines.append(
        f"- **Test Wald interacción `Mujer × Técnica/Tecnológica`:** "
        f"$\\hat{{\\beta}} = {m_td_int['params'][idx_int]:+.4f}$, EE = `{m_td_int['se'][idx_int]:.4f}`, "
        f"$z = {m_td_int['z'][idx_int]:+.2f}$, $p = {m_td_int['p_value'][idx_int]:.4f}$ "
        f"(seleccionada en el simulador: **{'Sí' if use_td_interaction else 'No'}**)."
    )
    lines.append(
        f"- **Bondad de ajuste ponderada:** Pseudo-$R^2$ McFadden = `{m_td['pseudo_r2']:.4f}`, "
        f"AUC = `{m_td['auc']:.4f}`, Brier = `{m_td['brier']:.5f}`."
    )
    lines.append("")
    lines.extend(render_logit_md_table(m_td))

    lines.append("")
    lines.append("### Calibración Modelo 1 (TD predicha ponderada vs. TD observada en Neiva)")
    lines.append("")
    lines.append("| Dimensión | Categoría | TD Observada (%) | TD Predicha (%) | Diferencia (pp) |")
    lines.append("| :--- | :--- | ---: | ---: | ---: |")
    for r in cal_rows:
        lines.append(f"| {r['dim']} | {r['cat']} | {r['obs_pct']:.2f} | {r['pred_pct']:.2f} | {r['diff_pp']:+.2f} |")

    # Modelo 2
    lines.append("")
    lines.append("## 2. Modelo 2 — Probabilidad de Informalidad en Neiva (`OCI == 1`)")
    lines.append("")
    lines.append(
        f"- **2A Principal (`informal_dane_proxy`):** `n = {m_inf_dane['n_obs']:,d}`, `C = {m_inf_dane['n_clusters']:,d}`, "
        f"Pseudo-$R^2$ = `{m_inf_dane['pseudo_r2']:.4f}`, AUC = `{m_inf_dane['auc']:.4f}`."
    )
    lines.append("")
    lines.extend(render_logit_md_table(m_inf_dane))
    lines.append("")
    lines.append(
        f"- **2B Sensibilidad (`informal_ss`):** Pseudo-$R^2$ = `{m_inf_ss['pseudo_r2']:.4f}`, AUC = `{m_inf_ss['auc']:.4f}`. "
        f"AME de `edu_univ`: `{m_inf_ss['ame_pp'][m_inf_ss['col_names'].index('edu_univ')]:+.2f} pp` (vs. "
        f"`{m_inf_dane['ame_pp'][m_inf_dane['col_names'].index('edu_univ')]:+.2f} pp` en `informal_dane_proxy`), "
        f"confirmando consistencia estructural con un leve matiz por contratistas OPS sin registro mercantil."
    )

    # Modelo 3
    lines.append("")
    lines.append("## 3. Modelo 3 — Regresión Cuantílica Ponderada de Ingresos (`ln(INGLABO)`, Neiva)")
    lines.append("")
    lines.append(
        f"Muestra: `n = {m_ing_3a[0.50]['n_obs']:,d}` ocupados remunerados con `INGLABO > 0` (`P6430 != 6`), "
        f"`C = {m_ing_3a[0.50]['n_clusters']:,d}` viviendas, bootstrap conglomerado `B = {m_ing_3a[0.50]['n_boot']}`."
    )
    lines.append("")
    lines.append("### 3A. Especificación Demográfica (Oráculo Laboral)")
    lines.append(
        f"Pseudo-$R_1$ (Koenker-Machado): `p25 = {m_ing_3a[0.25]['pseudo_r1']:.4f}`, "
        f"`p50 = {m_ing_3a[0.50]['pseudo_r1']:.4f}`, `p75 = {m_ing_3a[0.75]['pseudo_r1']:.4f}`."
    )
    lines.append("")
    lines.extend(render_quantreg_md_table(m_ing_3a))

    lines.append("")
    lines.append("### 3B. Especificación Estructural (Penalidad de Informalidad, OPS y Horas)")
    lines.append(
        f"Pseudo-$R_1$: `p25 = {m_ing_3b[0.25]['pseudo_r1']:.4f}`, "
        f"`p50 = {m_ing_3b[0.50]['pseudo_r1']:.4f}`, `p75 = {m_ing_3b[0.75]['pseudo_r1']:.4f}`. "
        f"Controla adicionalmente por `informal_dane_proxy`, `es_ops_independiente` y `ln(P6800)` (horas normales semanales)."
    )
    lines.append("")
    lines.extend(render_quantreg_md_table(m_ing_3b))

    # Modelo 4
    lines.append("")
    lines.append("## 4. Modelo 4 — Comparativo Condicional: Neiva vs. 5 Ciudades Pares (Ref: Neiva)")
    lines.append("")
    lines.append("Diferencia condicional de cada ciudad par frente a **Neiva (`AREA == '41'`)** controlando por sexo, edad, educación, jefatura de hogar y estacionalidad trimestral:")
    lines.append("")
    lines.append("| Ciudad par (vs. Neiva) | Brecha TD AME (pp) | $p$ TD | Brecha Inf. DANE AME (pp) | $p$ Inf. | Brecha Salario Mediano p50 (%) | $p$ p50 |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for b in city_benchmarks:
        lines.append(
            f"| {b['ciudad']} | {b['td_ame_pp']:+.2f} | {b['td_p']:.4f} | "
            f"{b['inf_ame_pp']:+.2f} | {b['inf_p']:.4f} | {b['ing_p50_pct']:+.2f}% | {b['ing_p50_p']:.4f} |"
        )

    # Perfiles ilustrativos
    lines.append("")
    lines.append("## 5. Perfiles ilustrativos del Oráculo Laboral de Neiva (64 perfiles en JSON)")
    lines.append("")
    sample_keys = [
        ("Hombre", "15-24", "Media", "No jefe"),
        ("Mujer", "15-24", "Media", "No jefe"),
        ("Mujer", "25-34", "Técnica/Tecnológica", "No jefe"),
        ("Hombre", "25-34", "Técnica/Tecnológica", "No jefe"),
        ("Mujer", "25-34", "Universitaria/Posgrado", "No jefe"),
        ("Hombre", "35-54", "Básica o menos", "Jefe"),
        ("Hombre", "35-54", "Universitaria/Posgrado", "Jefe"),
        ("Mujer", "55+", "Básica o menos", "Jefe"),
    ]
    prof_map = {(p["sexo"], p["grupo_edad"], p["nivel_edu"], p["jefe_hogar"]): p for p in profiles}
    lines.append("| Perfil (Sexo / Edad / Educación / Jefatura) | TD (%) [IC 95%] | Inf. DANE (%) | Salario p25–p50–p75 (COP) | Soporte |")
    lines.append("| :--- | :---: | ---: | :---: | :--- |")
    for k in sample_keys:
        p = prof_map[k]
        lbl = f"{k[0]} / {k[1]} / {k[2]} / {k[3]}"
        td_s = f"{100*p['td_prob']:.1f}% [{100*p['td_ci_low']:.1f}–{100*p['td_ci_high']:.1f}%]"
        ing_s = f"{p['ing_p25']:,} / **{p['ing_p50']:,}** / {p['ing_p75']:,}"
        lines.append(f"| {lbl} | {td_s} | {100*p['inf_dane_prob']:.1f}% | {ing_s} | `{p['support_flag']}` |")

    lines.append("")
    lines.append("## 6. Limitaciones metodológicas explícitas")
    lines.append("")
    lines.append("1. **Asociación condicional, no causalidad:** la GEIH es una encuesta transversal repetida; los efectos estimados describen diferencias esperadas condicionales en el mercado laboral de Neiva en 2025, no efectos causales.")
    lines.append("2. **Varianza muestral:** la conglomeración por `(MES, DIRECTORIO)` es una cota inferior de la varianza al carecer de `SEGMENTO` (USM) y estrato de diseño.")
    lines.append("3. **Proxy de informalidad:** `informal_dane_proxy` omite RUT y Personería Jurídica para independientes (preguntas 46B y 47E no publicadas en microdatos 2025).")
    lines.append("4. **Perfiles con soporte paramétrico:** los perfiles marcados como `modelo_parametrico` tienen `n_eff_DSI < 30` en la celda exacta de 4 dimensiones y se estiman mediante la estructura paramétrica suavizada del modelo.")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    print("=" * 96)
    print("HITO 4 — MODELADO ECONOMÉTRICO MÓDULO 1 (GEIH ANUAL 2025)")
    print("=" * 96)

    df_raw = pl.read_parquet(PARQUET_PATH)
    df = prepare_features(df_raw)

    # Subconjuntos de Neiva (filtrando P3042 válido != 99)
    neiva = df.filter((pl.col("AREA") == "41") & (pl.col("edu_lbl") != "NS/NI"))
    neiva_ft = neiva.filter(pl.col("FT") == 1)
    neiva_oci = neiva.filter(pl.col("OCI") == 1)
    neiva_ing = neiva_oci.filter(
        (pl.col("P6430") != 6) & (pl.col("INGLABO") > 0) & pl.col("ln_horas").is_not_null()
    )

    # 1. Modelo 1: Desempleo en Neiva
    print("\n[Modelo 1] Ajustando Logit ponderado de Desempleo (Neiva FT)...")
    y_td, X_td_base, w_td, cl_td = extract_arrays(neiva_ft, "DSI", BASE_DEMO_COLS)
    m_td_base = fit_survey_logit(y_td, X_td_base, w_td, cl_td, BASE_DEMO_COLS)

    _, X_td_int, _, _ = extract_arrays(neiva_ft, "DSI", TD_INTERACT_COLS)
    m_td_int = fit_survey_logit(y_td, X_td_int, w_td, cl_td, TD_INTERACT_COLS)

    idx_int = TD_INTERACT_COLS.index("mujer_x_edu_tecnica")
    p_int = float(m_td_int["p_value"][idx_int])
    use_td_interaction = p_int < 0.05
    m_td = m_td_int if use_td_interaction else m_td_base
    td_cols_used = TD_INTERACT_COLS if use_td_interaction else BASE_DEMO_COLS
    print(
        f"  Interacción mujer_x_edu_tecnica: beta={m_td_int['params'][idx_int]:+.4f}, "
        f"z={m_td_int['z'][idx_int]:+.2f}, p={p_int:.4f} -> usada={use_td_interaction}"
    )
    print(
        f"  TD Neiva: obs={100*m_td['weighted_mean_y']:.2f}%, pred={100*m_td['weighted_mean_pred']:.2f}%, "
        f"pseudo_R2={m_td['pseudo_r2']:.4f}, AUC={m_td['auc']:.4f}"
    )

    cal_rows = compute_calibration_table(neiva_ft, m_td, td_cols_used)

    # 2. Modelo 2: Informalidad en Neiva
    print("\n[Modelo 2] Ajustando Logit ponderado de Informalidad (Neiva OCI)...")
    y_inf_d, X_inf, w_inf, cl_inf = extract_arrays(neiva_oci, "inf_dane_num", BASE_DEMO_COLS)
    m_inf_dane = fit_survey_logit(y_inf_d, X_inf, w_inf, cl_inf, BASE_DEMO_COLS)

    neiva_oci_ss = neiva_oci.with_columns(pl.col("informal_ss").cast(pl.Float64).alias("inf_ss_num"))
    y_inf_s, _, _, _ = extract_arrays(neiva_oci_ss, "inf_ss_num", BASE_DEMO_COLS)
    m_inf_ss = fit_survey_logit(y_inf_s, X_inf, w_inf, cl_inf, BASE_DEMO_COLS)

    y_ops, _, _, _ = extract_arrays(neiva_oci, "ops_num", BASE_DEMO_COLS)
    m_ops = fit_survey_logit(y_ops, X_inf, w_inf, cl_inf, BASE_DEMO_COLS)
    print(
        f"  Inf DANE Proxy: obs={100*m_inf_dane['weighted_mean_y']:.2f}%, "
        f"pred={100*m_inf_dane['weighted_mean_pred']:.2f}%, pseudo_R2={m_inf_dane['pseudo_r2']:.4f}, AUC={m_inf_dane['auc']:.4f}"
    )
    print(
        f"  Inf SS:         obs={100*m_inf_ss['weighted_mean_y']:.2f}%, "
        f"pred={100*m_inf_ss['weighted_mean_pred']:.2f}%, pseudo_R2={m_inf_ss['pseudo_r2']:.4f}, AUC={m_inf_ss['auc']:.4f}"
    )
    print(
        f"  OPS indep.:     obs={100*m_ops['weighted_mean_y']:.2f}%, "
        f"pred={100*m_ops['weighted_mean_pred']:.2f}%, pseudo_R2={m_ops['pseudo_r2']:.4f}, AUC={m_ops['auc']:.4f}"
    )

    # 3. Modelo 3: Regresión cuantílica de ingresos en Neiva
    print("\n[Modelo 3] Ajustando QuantReg ponderada p25/p50/p75 de ln(INGLABO) (Neiva, B=200)...")
    y_ing, X_ing_3a, w_ing, cl_ing = extract_arrays(neiva_ing, "ln_inglabo", BASE_DEMO_COLS)
    m_ing_3a = fit_survey_quantreg(y_ing, X_ing_3a, w_ing, cl_ing, BASE_DEMO_COLS, n_boot=200, seed=42)

    _, X_ing_3b, _, _ = extract_arrays(neiva_ing, "ln_inglabo", STRUCT_ING_COLS)
    m_ing_3b = fit_survey_quantreg(y_ing, X_ing_3b, w_ing, cl_ing, STRUCT_ING_COLS, n_boot=200, seed=42)

    idx_inf_3b = STRUCT_ING_COLS.index("inf_dane_num")
    idx_ops_3b = STRUCT_ING_COLS.index("ops_num")
    print(
        f"  3B Penalidad informalidad: p25={m_ing_3b[0.25]['pct_effect'][idx_inf_3b]:+.1f}%, "
        f"p50={m_ing_3b[0.50]['pct_effect'][idx_inf_3b]:+.1f}%, "
        f"p75={m_ing_3b[0.75]['pct_effect'][idx_inf_3b]:+.1f}%"
    )
    print(
        f"  3B Efecto OPS indep.:      p25={m_ing_3b[0.25]['pct_effect'][idx_ops_3b]:+.1f}%, "
        f"p50={m_ing_3b[0.50]['pct_effect'][idx_ops_3b]:+.1f}%, "
        f"p75={m_ing_3b[0.75]['pct_effect'][idx_ops_3b]:+.1f}%"
    )

    # 4. Modelo 4: Comparativo condicional 6 ciudades (ref: Neiva)
    print("\n[Modelo 4] Ajustando comparativo condicional Neiva vs. 5 ciudades pares...")
    six = df.filter(pl.col("AREA").is_in(SIX_CITIES) & (pl.col("edu_lbl") != "NS/NI"))
    six_ft = six.filter(pl.col("FT") == 1)
    six_oci = six.filter(pl.col("OCI") == 1)
    six_ing = six_oci.filter((pl.col("P6430") != 6) & (pl.col("INGLABO") > 0))

    y4a, X4a, w4a, cl4a = extract_arrays(six_ft, "DSI", POOLED_CITY_COLS)
    m4a_td = fit_survey_logit(y4a, X4a, w4a, cl4a, POOLED_CITY_COLS)

    y4b, X4b, w4b, cl4b = extract_arrays(six_oci, "inf_dane_num", POOLED_CITY_COLS)
    m4b_inf = fit_survey_logit(y4b, X4b, w4b, cl4b, POOLED_CITY_COLS)

    y4c, X4c, w4c, cl4c = extract_arrays(six_ing, "ln_inglabo", POOLED_CITY_COLS)
    m4c_ing = fit_survey_quantreg(y4c, X4c, w4c, cl4c, POOLED_CITY_COLS, quantiles=(0.50,), n_boot=100, seed=42)

    city_benchmarks: list[dict] = []
    for code, col_name, label in PEER_CITIES:
        i_a = POOLED_CITY_COLS.index(col_name)
        city_benchmarks.append(
            {
                "area": code,
                "ciudad": label,
                "td_ame_pp": round(float(m4a_td["ame_pp"][i_a]), 2),
                "td_p": round(float(m4a_td["p_value"][i_a]), 4),
                "inf_ame_pp": round(float(m4b_inf["ame_pp"][i_a]), 2),
                "inf_p": round(float(m4b_inf["p_value"][i_a]), 4),
                "ing_p50_pct": round(float(m4c_ing[0.50]["pct_effect"][i_a]), 2),
                "ing_p50_p": round(float(m4c_ing[0.50]["p_value"][i_a]), 4),
            }
        )
    for b in city_benchmarks:
        print(
            f"  {b['ciudad']:<20} | TD AME={b['td_ame_pp']:+5.2f}pp (p={b['td_p']:.4f}) | "
            f"Inf AME={b['inf_ame_pp']:+6.2f}pp (p={b['inf_p']:.4f}) | "
            f"p50={b['ing_p50_pct']:+6.2f}% (p={b['ing_p50_p']:.4f})"
        )

    # 5. Grilla de 64 perfiles para el Oráculo Laboral
    print("\n[Oráculo Laboral] Precalculando grilla de 64 perfiles demográficos de Neiva + Espejo Regional...")
    profiles = build_profile_grid(
        neiva_ft,
        neiva_oci,
        m_td,
        use_td_interaction,
        m_inf_dane,
        m_inf_ss,
        m_ops,
        m_ing_3a,
        m4a_td,
        m4b_inf,
        m4c_ing,
    )
    n_direct = sum(1 for p in profiles if p["support_flag"] == "directo")
    print(f"  Perfiles generados: {len(profiles)} (soporte directo={n_direct}, paramétrico={len(profiles) - n_direct})")

    widest_ci = sorted(profiles, key=lambda p: (p["td_ci_high"] - p["td_ci_low"]), reverse=True)[:5]
    widest_summary = [
        {
            "perfil": f"{p['sexo']} / {p['grupo_edad']} / {p['nivel_edu']} / {p['jefe_hogar']}",
            "td_prob_pct": round(100.0 * p["td_prob"], 2),
            "td_ci_width_pp": round(100.0 * (p["td_ci_high"] - p["td_ci_low"]), 2),
            "td_cve_pct": p["td_cve_pct"],
        }
        for p in widest_ci
    ]

    payload = {
        "metadata": {
            "source": "GEIH DANE 2025 (12 meses consolidados, FEX_C18 / 12)",
            "city": "Neiva (AREA == '41')",
            "n_profiles": len(profiles),
            "td_interaction_included": use_td_interaction,
            "neiva_annual_td_pct": round(100.0 * m_td["weighted_mean_y"], 2),
            "neiva_annual_inf_dane_pct": round(100.0 * m_inf_dane["weighted_mean_y"], 2),
            "neiva_annual_ops_pct": round(100.0 * m_ops["weighted_mean_y"], 2),
            "smmlv_2025": 1423500,
            "precision_thresholds": {
                "td_ci_width_pp": 8.0,
                "td_cve_pct": 15.0,
                "ing_p50_rel_width_pct": 14.0,
            },
            "structural_highlights": {
                "informality_penalty_pct": {
                    "p25": round(float(m_ing_3b[0.25]["pct_effect"][idx_inf_3b]), 1),
                    "p50": round(float(m_ing_3b[0.50]["pct_effect"][idx_inf_3b]), 1),
                    "p75": round(float(m_ing_3b[0.75]["pct_effect"][idx_inf_3b]), 1),
                },
                "ops_gross_diff_pct": {
                    "p25": round(float(m_ing_3b[0.25]["pct_effect"][idx_ops_3b]), 1),
                    "p50": round(float(m_ing_3b[0.50]["pct_effect"][idx_ops_3b]), 1),
                    "p75": round(float(m_ing_3b[0.75]["pct_effect"][idx_ops_3b]), 1),
                },
            },
            "widest_ci_profiles": widest_summary,
            "causal_disclaimer": "Estimaciones condicionales sobre cortes transversales repetidos; no implican causalidad.",
            "variance_note": (
                "Errores estándar conglomerados por vivienda (MES, DIRECTORIO): cota inferior de la "
                "varianza (estimación ligeramente optimista frente al diseño multietápico completo)."
            ),
            "informality_note": (
                "informal_dane_proxy omite RUT y Personería Jurídica en independientes (preguntas 46B y 47E "
                "no publicadas en microdatos anonimizados 2025)."
            ),
        },
        "calibration_neiva": [
            {
                "dim": r["dim"],
                "cat": r["cat"],
                "obs_pct": round(r["obs_pct"], 3),
                "pred_pct": round(r["pred_pct"], 3),
                "diff_pp": round(r["diff_pp"], 3),
            }
            for r in cal_rows
        ],
        "model_summaries": {
            "m1_td_neiva": serialize_logit(m_td),
            "m2a_inf_dane_neiva": serialize_logit(m_inf_dane),
            "m2b_inf_ss_neiva": serialize_logit(m_inf_ss),
            "m2c_ops_neiva": serialize_logit(m_ops),
            "m3a_ing_demo_neiva": serialize_quantreg(m_ing_3a),
            "m3b_ing_struct_neiva": serialize_quantreg(m_ing_3b),
        },
        "city_benchmarks": city_benchmarks,
        "profiles": profiles,
    }

    JSON_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    JSON_OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  JSON exportado: {JSON_OUT_PATH} ({JSON_OUT_PATH.stat().st_size / 1024:.1f} KB)")

    md_text = build_markdown_report(
        m_td_base,
        m_td_int,
        use_td_interaction,
        cal_rows,
        m_inf_dane,
        m_inf_ss,
        m_ing_3a,
        m_ing_3b,
        city_benchmarks,
        profiles,
    )
    MD_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    MD_OUT_PATH.write_text(md_text, encoding="utf-8")
    print(f"  Reporte técnico guardado: {MD_OUT_PATH}")


if __name__ == "__main__":
    main()
