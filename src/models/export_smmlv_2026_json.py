"""Exportador reproducible de agregados del Choque SMMLV 2026 (Ene–Sep) para la web v0.2.

Reutiliza directamente `src/models/audit_smmlv_2026_deep.py` y
`src/models/analyze_smmlv_2026.py` (cero números hardcodeados y cero microdatos
personales) para generar `web/src/data/choque_smmlv_2026.json`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import polars as pl

from src.models.analyze_smmlv_2026 import (
    SMMLV_2025,
    SMMLV_2026,
    SMMLV_PCT_CHANGE,
    compute_domain_metrics,
    pct_change,
)
from src.models.audit_smmlv_2026_deep import (
    MONTHS_9,
    PARQUET_2025,
    PARQUET_2026,
    load_9m_data,
    run_full_audit,
)

JSON_OUT_PATH = ROOT / "web" / "src" / "data" / "choque_smmlv_2026.json"


def _r(val: float, digits: int = 4) -> float:
    return round(float(val), digits)


def _pack_rate_diff(d: dict) -> dict:
    return {
        "est_25": _r(d["est_25"], 2),
        "est_26": _r(d["est_26"], 2),
        "diff_pp": _r(d["diff_pp"], 2),
        "se_diff": _r(d["se_diff"], 2),
        "ci_low": _r(d["ci_low"], 2),
        "ci_high": _r(d["ci_high"], 2),
        "z": _r(d["z_stat"], 2),
        "p_val": _r(d["p_val"], 6),
    }


def _pack_wage_boot(w: dict) -> dict:
    dpct = float(w["dpct"])
    return {
        "m25": round(float(w["m25"])),
        "m26": round(float(w["m26"])),
        "dpct": _r(dpct, 1),
        "se_dpct": _r(w["se_dpct"], 1),
        "p_val": _r(w["p_val"], 6),
        "passthrough_pct": _r(100.0 * dpct / SMMLV_PCT_CHANGE, 1),
        "n25": int(w["n25"]),
        "n26": int(w["n26"]),
    }


def _pack_dist(d: dict) -> dict:
    return {
        "n": int(d["n"]),
        "p25": round(float(d["p25"])),
        "p50": round(float(d["p50"])),
        "p75": round(float(d["p75"])),
        "mean": round(float(d["mean"])),
    }


def build_payload() -> dict:
    audit = run_full_audit(n_boot_qr=200, n_boot_med=400)
    df25_9m, df26_9m = load_9m_data()

    c1 = audit["control1"]
    c2 = audit["control2"]
    c3 = audit["control3"]
    c4 = audit["control4"]

    neiva_c3 = [r for r in c3 if r["area"] == "41"][0]
    neiva25_9m = df25_9m.filter(pl.col("AREA") == "41")
    neiva26_9m = df26_9m.filter(pl.col("AREA") == "41")
    m25_neiva = compute_domain_metrics(neiva25_9m, "w_9m")
    m26_neiva = compute_domain_metrics(neiva26_9m, "w_9m")

    # Trayectoria trimestral completa Q1, Q2, Q3 en Neiva (FEX_C18 / 3)
    df25_full = pl.read_parquet(PARQUET_2025).filter(pl.col("AREA") == "41")
    df26_full = pl.read_parquet(PARQUET_2026).filter(pl.col("AREA") == "41")
    quarters_out: list[dict] = []
    for q_id, q_label, q_months in [
        ("Q1", "Q1 (Ene–Mar)", ["01", "02", "03"]),
        ("Q2", "Q2 (Abr–Jun)", ["04", "05", "06"]),
        ("Q3", "Q3 (Jul–Sep)", ["07", "08", "09"]),
    ]:
        dq25 = df25_full.filter(pl.col("MES").is_in(q_months)).with_columns((pl.col("FEX_C18") / 3.0).alias("w_trim"))
        dq26 = df26_full.filter(pl.col("MES").is_in(q_months)).with_columns((pl.col("FEX_C18") / 3.0).alias("w_trim"))
        mq25 = compute_domain_metrics(dq25, "w_trim")
        mq26 = compute_domain_metrics(dq26, "w_trim")
        quarters_out.append(
            {
                "id": q_id,
                "label": q_label,
                "td_25": _r(mq25["td"], 2),
                "td_26": _r(mq26["td"], 2),
                "td_dpp": _r(mq26["td"] - mq25["td"], 2),
                "inf_dane_25": _r(mq25["inf_dane"], 2),
                "inf_dane_26": _r(mq26["inf_dane"], 2),
                "inf_dane_dpp": _r(mq26["inf_dane"] - mq25["inf_dane"], 2),
                "ops_25": _r(mq25["ops_pct"], 2),
                "ops_26": _r(mq26["ops_pct"], 2),
                "med_ing_25": round(float(mq25["med_ing"])),
                "med_ing_26": round(float(mq26["med_ing"])),
                "med_ing_dpct": _r(pct_change(mq25["med_ing"], mq26["med_ing"]), 1),
            }
        )

    # Control 1: Kitagawa + segmentos Privado vs Público/OPS
    def _pack_c1_seg(seg: dict) -> dict:
        return {
            "label": seg["label"],
            "n25": int(seg["n25"]),
            "n26": int(seg["n26"]),
            "oci_25": round(float(seg["oci25"])),
            "oci_26": round(float(seg["oci26"])),
            "oci_dpct": _r(seg["oci_dpct"], 1),
            "share_25": _r(seg["sh25"], 1),
            "share_26": _r(seg["sh26"], 1),
            "share_dpp": _r(seg["sh_dpp"], 2),
            "inf_dane": _pack_rate_diff(seg["inf_dane"]),
            "inf_ss": _pack_rate_diff(seg["inf_ss"]),
            "med_25": round(float(seg["med25"])),
            "med_26": round(float(seg["med26"])),
            "med_dpct": _r(seg["med_dpct"], 1),
        }

    def _pack_kitagawa(k: dict) -> dict:
        return {
            "total_diff_pp": _r(k["total_diff_pp"], 2),
            "intra_priv_pp": _r(k["intra_priv_pp"], 2),
            "intra_pub_pp": _r(k["intra_pub_pp"], 2),
            "recomb_pp": _r(k["recomb_pp"], 2),
            "share_intra_priv_pct": _r(k["share_intra_priv_pct"], 1),
            "share_intra_pub_pct": _r(k["share_intra_pub_pct"], 1),
            "share_recomb_pct": _r(k["share_recomb_pct"], 1),
            "sum_check_pp": _r(k["sum_check_pp"], 2),
        }

    # Control 2: Composición y QuantReg de independientes informales
    hr_all_25, hr_all_26, hr_boot_all = c2["hourly_all"]
    hr_pos_25, hr_pos_26, hr_boot_pos = c2["hourly_pos"]
    hrs_25, hrs_26, hrs_md, lt20, lt40 = c2["hours"]

    shift_lookup = {r["label"]: r for r in c2["comp_rows"] + c2["rama_comp_rows"]}
    key_shift_labels = [
        ("Mayores 55+", shift_lookup["Mayores 55+"]),
        ("Rama: Construcción", shift_lookup["Rama: Construcción"]),
        ("Jornada parcial (< 20 h/sem)", lt20),
        ("Educación: Técnica/Tecnológica", shift_lookup["Educación: Técnica/Tecnológica"]),
        ("Educación: Media", shift_lookup["Educación: Media"]),
        ("Rama: Activ. profesionales y admin.", shift_lookup["Rama: Activ. profesionales y admin."]),
        ("Mujer (P3271 == 2)", shift_lookup["Mujer (P3271 == 2)"]),
        ("Jóvenes 15–24", shift_lookup["Jóvenes 15–24"]),
    ]

    qr_ids = ["M0", "M1", "M1b", "M2", "M2b"]
    qr_packed: list[dict] = []
    for qid, m in zip(qr_ids, c2["qr_models"]):
        qr_packed.append(
            {
                "id": qid,
                "label": m["label"],
                "beta": _r(m["beta"], 4),
                "se": _r(m["se"], 4),
                "pct_effect": _r(m["pct_effect"], 1),
                "pct_ci_low": _r(m["pct_ci_low"], 1),
                "pct_ci_high": _r(m["pct_ci_high"], 1),
                "z": _r(m["z"], 2),
                "p_val": _r(m["p_val"], 6),
                "pseudo_r1": _r(m["pseudo_r1"], 4),
                "n_obs": int(m["n_obs"]),
                "n_clusters": int(m["n_clusters"]),
            }
        )

    # Control 3: 6 ciudades pares
    peer_cities_out: list[dict] = []
    for r in c3:
        w_ii = _pack_wage_boot(r["wage_indep_informal"])
        peer_cities_out.append(
            {
                "area": r["area"],
                "name": r["ciudad"].split(" (")[0],
                "label": r["ciudad"],
                "is_neiva": r["area"] == "41",
                "is_outlier_indep_informal": bool(w_ii["dpct"] < 0),
                "td": _pack_rate_diff(r["td"]),
                "tgp": _pack_rate_diff(r["tgp"]),
                "to": _pack_rate_diff(r["to"]),
                "inf_dane": _pack_rate_diff(r["inf_dane"]),
                "ops": _pack_rate_diff(r["ops"]),
                "inf_lt095": _pack_rate_diff(r["inf_lt095"]),
                "wage_asal_formal": _pack_wage_boot(r["wage_asal_formal"]),
                "wage_asal_informal": _pack_wage_boot(r["wage_asal_informal"]),
                "wage_indep_informal": w_ii,
            }
        )

    # Control 4: Mujer x Técnica/Tecnológica con bandera explícita de potencia
    mt_ids = ["total", "jovenes_15_24", "no_jovenes_25_mas"]
    mt_out: list[dict] = []
    for mid, row in zip(mt_ids, c4):
        td_d = _pack_rate_diff(row["td"])
        td_mde = _r(row["td_mde80"], 2)
        td_d["boot_se_diff"] = _r(row["td_boot_se_diff"], 2)
        td_d["mde_80_pp"] = td_mde
        td_d["has_sufficient_power"] = bool(
            (row["td"]["p_val"] < 0.05) and (abs(row["td"]["diff_pp"]) >= row["td_mde80"])
        )

        inf_d = _pack_rate_diff(row["inf_dane"])
        inf_mde = _r(row["inf_dane_mde80"], 2)
        inf_d["boot_se_diff"] = _r(row["inf_dane_boot_se_diff"], 2)
        inf_d["mde_80_pp"] = inf_mde
        inf_d["has_sufficient_power"] = bool(
            (row["inf_dane"]["p_val"] < 0.05) and (abs(row["inf_dane"]["diff_pp"]) >= row["inf_dane_mde80"])
        )

        mt_out.append(
            {
                "id": mid,
                "label": row["estrato"],
                "n_ft_25": int(row["n_ft_25"]),
                "n_ft_26": int(row["n_ft_26"]),
                "n_dsi_25": int(row["n_dsi_25"]),
                "n_dsi_26": int(row["n_dsi_26"]),
                "neff_dsi_25": _r(row["neff_dsi_25"], 1),
                "neff_dsi_26": _r(row["neff_dsi_26"], 1),
                "n_oci_25": int(row["n_oci_25"]),
                "n_oci_26": int(row["n_oci_26"]),
                "neff_oci_25": _r(row["neff_oci_25"], 1),
                "neff_oci_26": _r(row["neff_oci_26"], 1),
                "td": td_d,
                "inf_dane": inf_d,
                "inf_ss": {
                    "diff_pp": _r(row["inf_ss"]["diff_pp"], 2),
                    "p_val": _r(row["inf_ss"]["p_val"], 6),
                },
            }
        )

    payload = {
        "metadata": {
            "version": "0.2",
            "source": "GEIH DANE — Microdatos oficiales Ene–Sep 2025 vs. Ene–Sep 2026 (9 meses consecutivos, w_9m = FEX_C18 / 9)",
            "window": "Ene–Sep (9 meses consecutivos)",
            "months": MONTHS_9,
            "smmlv_2025": int(SMMLV_2025),
            "smmlv_2026": int(SMMLV_2026),
            "smmlv_pct_change": _r(SMMLV_PCT_CHANGE, 1),
            "variance_note": (
                "Errores estándar conglomerados por vivienda (MES, DIRECTORIO) dentro de cada año "
                "y por (ANIO, MES, DIRECTORIO) en regresiones cuantílicas agrupadas (B = 200). "
                "Constituyen una cota inferior de la varianza (estimación ligeramente optimista "
                "frente al diseño multietápico completo del DANE)."
            ),
            "causal_disclaimer": (
                "Comparaciones interanuales descriptivas y de descomposición sobre cortes transversales "
                "repetidos de la GEIH; no constituyen identificación causal del decreto del salario mínimo."
            ),
            "power_rule": (
                "Se clasifica como cambio con potencia estadística robusta únicamente cuando "
                "p < 0.05 y |Δ| >= MDE 80% (2.80 × EE_diff)."
            ),
        },
        "neiva_macro": {
            "td": _pack_rate_diff(neiva_c3["td"]),
            "tgp": _pack_rate_diff(neiva_c3["tgp"]),
            "to": _pack_rate_diff(neiva_c3["to"]),
            "inf_dane": _pack_rate_diff(c1["total"]["inf_dane"]),
            "inf_ss": _pack_rate_diff(c1["total"]["inf_ss"]),
            "ops": _pack_rate_diff(neiva_c3["ops"]),
            "inf_lt095": _pack_rate_diff(neiva_c3["inf_lt095"]),
            "med_ing_25": round(float(m25_neiva["med_ing"])),
            "med_ing_26": round(float(m26_neiva["med_ing"])),
            "med_ing_dpct": _r(pct_change(m25_neiva["med_ing"], m26_neiva["med_ing"]), 1),
            "mean_ing_25": round(float(m25_neiva["mean_ing"])),
            "mean_ing_26": round(float(m26_neiva["mean_ing"])),
            "mean_ing_dpct": _r(pct_change(m25_neiva["mean_ing"], m26_neiva["mean_ing"]), 1),
            "oci_25": round(float(m25_neiva["oci"])),
            "oci_26": round(float(m26_neiva["oci"])),
            "clusters_25": int(neiva_c3["td"]["clusters_25"]),
            "clusters_26": int(neiva_c3["td"]["clusters_26"]),
            "quarters": quarters_out,
        },
        "kitagawa": {
            "segments": {
                "total": _pack_c1_seg(c1["total"]),
                "publico_ops": _pack_c1_seg(c1["publico_ops"]),
                "privado_no_ops": _pack_c1_seg(c1["privado_no_ops"]),
                "privado_ampliado_sens": _pack_c1_seg(c1["privado_ampliado_sens"]),
            },
            "decomposition_dane": _pack_kitagawa(c1["kitagawa_dane"]),
            "decomposition_ss": _pack_kitagawa(c1["kitagawa_ss"]),
        },
        "wage_fracture": {
            "segments": [
                {
                    "id": "asalariados_formales",
                    "label": "Asalariados formales",
                    "short_label": "Asal. formales",
                    **_pack_wage_boot(neiva_c3["wage_asal_formal"]),
                },
                {
                    "id": "asalariados_informales",
                    "label": "Asalariados informales",
                    "short_label": "Asal. informales",
                    **_pack_wage_boot(neiva_c3["wage_asal_informal"]),
                },
                {
                    "id": "independientes_informales",
                    "label": "Independientes informales",
                    "short_label": "Indep. informales",
                    **_pack_wage_boot(neiva_c3["wage_indep_informal"]),
                },
            ],
            "informal_indep_composition": {
                "hourly_all": {
                    "y25": _pack_dist(hr_all_25),
                    "y26": _pack_dist(hr_all_26),
                    "dpct_p50": _r(hr_boot_all["dpct"], 1),
                    "se_dpct": _r(hr_boot_all["se_dpct"], 1),
                    "p_val": _r(hr_boot_all["p_val"], 6),
                },
                "hourly_pos": {
                    "y25": _pack_dist(hr_pos_25),
                    "y26": _pack_dist(hr_pos_26),
                    "dpct_p50": _r(hr_boot_pos["dpct"], 1),
                    "se_dpct": _r(hr_boot_pos["se_dpct"], 1),
                    "p_val": _r(hr_boot_pos["p_val"], 6),
                },
                "hours_p6800": {
                    "p25_25": round(float(hrs_25["p25"])),
                    "p50_25": round(float(hrs_25["p50"])),
                    "p75_25": round(float(hrs_25["p75"])),
                    "p25_26": round(float(hrs_26["p25"])),
                    "p50_26": round(float(hrs_26["p50"])),
                    "p75_26": round(float(hrs_26["p75"])),
                    "mean_25": _r(hrs_25["mean"], 1),
                    "mean_26": _r(hrs_26["mean"], 1),
                    "mean_diff_p": _r(hrs_md["p_val"], 6),
                    "lt_20h": _pack_rate_diff(lt20),
                    "lt_40h": _pack_rate_diff(lt40),
                },
                "key_shifts": [
                    {"label": lbl, **_pack_rate_diff(val)} for lbl, val in key_shift_labels
                ],
                "quantreg_p50": qr_packed,
            },
        },
        "peer_cities": peer_cities_out,
        "mujer_tecnica": mt_out,
    }
    return payload


def main() -> None:
    payload = build_payload()
    JSON_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    JSON_OUT_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    size_kb = JSON_OUT_PATH.stat().st_size / 1024.0
    print(f"Exportado: {JSON_OUT_PATH} ({size_kb:.1f} KB)")
    print(
        f"  Neiva Inf DANE: {payload['neiva_macro']['inf_dane']['diff_pp']:+.2f} pp | "
        f"Kitagawa intra-priv: {payload['kitagawa']['decomposition_dane']['share_intra_priv_pct']:.1f}% | "
        f"Indep. Inf.: {payload['wage_fracture']['segments'][2]['dpct']:+.1f}% | "
        f"QuantReg M2: {payload['wage_fracture']['informal_indep_composition']['quantreg_p50'][3]['pct_effect']:+.1f}%"
    )


if __name__ == "__main__":
    main()
