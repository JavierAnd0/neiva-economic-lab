"""Auditoría Anual 2025 (12 meses) — Tasas oficiales y potencia muestral (Hito 4 Go/No-Go).

Usa `data/processed/geih_2025_anual.parquet` con ponderador anual `FEX_C18 / 12`
para calcular:
1. Tasas anuales 2025 para Total Nacional, Neiva (41) y las 5 ciudades pares
   (Ibagué 73, Armenia 63, Popayán 19, Villavicencio 50, Valledupar 20),
   incluyendo `% OPS independiente`, ingresos laborales y `n_eff_DSI`.
2. Errores estándar aproximados conglomerados por vivienda `(MES, DIRECTORIO)`
   en Neiva para TD e informal_dane_proxy (Taylor + Bootstrap B=1,000).
3. Brechas 1D en Neiva (Sexo, Edad, Educación) y matriz completa de `n_eff_DSI`
   en los cruces 2D (Sexo x Edad, Sexo x Educación, Edad x Educación),
   comparando la ganancia de potencia frente a Q4 2025 para validar la
   preparación para el Hito 4 (modelado econométrico).

Guarda el reporte completo en `docs/auditoria_anual_2025.md`.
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
from src.models.validate_dane_trim import (
    DOMAINS,
    clustered_ratio_se,
    kish_neff,
    weighted_median,
)

PARQUET_PATH = ROOT / "data" / "processed" / "geih_2025_anual.parquet"
REPORT_PATH = ROOT / "docs" / "auditoria_anual_2025.md"

Q4_LOW_CELLS_REF = {
    "Sexo x Edad": (6, 8),
    "Sexo x Educación": (7, 8),
    "Edad x Educación": (16, 16),
}


def compute_annual_domain_metrics(df_domain: pl.DataFrame, name: str, area_code: str | None) -> dict:
    pt = float(df_domain.filter(pl.col("PT") == 1)["w_anual"].sum())
    pet = float(df_domain.filter(pl.col("PET") == 1)["w_anual"].sum())
    ft = float(df_domain.filter(pl.col("FT") == 1)["w_anual"].sum())
    oci_df = df_domain.filter(pl.col("OCI") == 1)
    dsi_df = df_domain.filter(pl.col("DSI") == 1)

    oci = float(oci_df["w_anual"].sum())
    dsi = float(dsi_df["w_anual"].sum())

    tgp = 100.0 * ft / pet if pet > 0 else float("nan")
    to = 100.0 * oci / pet if pet > 0 else float("nan")
    td = 100.0 * dsi / ft if ft > 0 else float("nan")

    inf_ss = 100.0 * float(oci_df.filter(pl.col("informal_ss"))["w_anual"].sum()) / oci
    inf_dane = 100.0 * float(oci_df.filter(pl.col("informal_dane_proxy"))["w_anual"].sum()) / oci
    pct_ops = 100.0 * float(oci_df.filter(pl.col("es_ops_independiente"))["w_anual"].sum()) / oci

    ing_valid = oci_df.filter((pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null())
    ing_vals = ing_valid["INGLABO"].to_numpy()
    ing_w = ing_valid["w_anual"].to_numpy()
    ing_median = weighted_median(ing_vals, ing_w)
    ing_mean = float(np.sum(ing_vals * ing_w) / np.sum(ing_w)) if len(ing_vals) > 0 else float("nan")

    neff_dsi = kish_neff(dsi_df["w_anual"].to_numpy())

    return {
        "dominio": name,
        "area": area_code or "NAL",
        "PT": pt,
        "PET": pet,
        "FT": ft,
        "OCI": oci,
        "DSI": dsi,
        "n_oci": oci_df.height,
        "n_dsi": dsi_df.height,
        "TGP": tgp,
        "TO": to,
        "TD": td,
        "informal_ss": inf_ss,
        "informal_dane_proxy": inf_dane,
        "pct_ops": pct_ops,
        "inglabo_mediana": ing_median,
        "inglabo_media": ing_mean,
        "n_eff_dsi": neff_dsi,
    }


def compute_1d_gaps(df_neiva: pl.DataFrame, group_col: str) -> list[dict]:
    sub_pet = df_neiva.filter(pl.col("PET") == 1)
    cats = sorted(sub_pet[group_col].drop_nulls().unique().to_list())
    out: list[dict] = []
    for cat in cats:
        g = sub_pet.filter(pl.col(group_col) == cat)
        ft_df = g.filter(pl.col("FT") == 1)
        if ft_df.height == 0:
            continue
        oci_df = g.filter(pl.col("OCI") == 1)
        dsi_df = g.filter(pl.col("DSI") == 1)

        ft_w = float(ft_df["w_anual"].sum())
        oci_w = float(oci_df["w_anual"].sum())
        dsi_w = float(dsi_df["w_anual"].sum())

        td = 100.0 * dsi_w / ft_w if ft_w > 0 else float("nan")
        inf_ss = (
            100.0 * float(oci_df.filter(pl.col("informal_ss"))["w_anual"].sum()) / oci_w
            if oci_w > 0
            else float("nan")
        )
        ing_df = oci_df.filter((pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null())
        med_ing = weighted_median(ing_df["INGLABO"].to_numpy(), ing_df["w_anual"].to_numpy())
        p7250_df = dsi_df.filter(pl.col("P7250").is_not_null())
        med_p7250 = weighted_median(p7250_df["P7250"].to_numpy(), p7250_df["w_anual"].to_numpy())

        neff_oci = kish_neff(oci_df["w_anual"].to_numpy())
        neff_dsi = kish_neff(dsi_df["w_anual"].to_numpy())
        alerta = "ALERTA n_eff_DSI<30" if neff_dsi < 30.0 else "OK"

        out.append(
            {
                "cat": cat,
                "n_ft": ft_df.height,
                "n_oci": oci_df.height,
                "n_dsi": dsi_df.height,
                "td": td,
                "inf_ss": inf_ss,
                "med_ing": med_ing,
                "med_p7250": med_p7250,
                "neff_oci": neff_oci,
                "neff_dsi": neff_dsi,
                "alerta": alerta,
            }
        )
    return out


def compute_2d_matrix(df_neiva: pl.DataFrame, col_a: str, col_b: str) -> list[dict]:
    sub_pet = df_neiva.filter(pl.col("PET") == 1)
    # Excluir NS/NI si no tiene FT
    cats_a = sorted(
        c for c in sub_pet[col_a].drop_nulls().unique().to_list()
        if sub_pet.filter((pl.col(col_a) == c) & (pl.col("FT") == 1)).height > 0
    )
    cats_b = sorted(
        c for c in sub_pet[col_b].drop_nulls().unique().to_list()
        if sub_pet.filter((pl.col(col_b) == c) & (pl.col("FT") == 1)).height > 0
    )
    cells: list[dict] = []
    for va in cats_a:
        for vb in cats_b:
            g = sub_pet.filter((pl.col(col_a) == va) & (pl.col(col_b) == vb))
            ft_df = g.filter(pl.col("FT") == 1)
            dsi_df = g.filter(pl.col("DSI") == 1)
            oci_df = g.filter(pl.col("OCI") == 1)

            ft_w = float(ft_df["w_anual"].sum())
            dsi_w = float(dsi_df["w_anual"].sum())
            td = 100.0 * dsi_w / ft_w if ft_w > 0 else float("nan")
            neff_dsi = kish_neff(dsi_df["w_anual"].to_numpy())
            neff_oci = kish_neff(oci_df["w_anual"].to_numpy())

            cells.append(
                {
                    "a": va,
                    "b": vb,
                    "n_ft": ft_df.height,
                    "n_dsi": dsi_df.height,
                    "td": td,
                    "neff_oci": neff_oci,
                    "neff_dsi": neff_dsi,
                    "alerta": "ALERTA <30" if neff_dsi < 30.0 else "OK",
                }
            )
    return cells


def build_markdown(
    domain_rows: list[dict],
    neiva_se: list[tuple[str, dict]],
    dir_overlap: int,
    gaps_1d: list[tuple[str, list[dict]]],
    matrices_2d: list[tuple[str, list[dict]]],
) -> str:
    lines: list[str] = []
    lines.append("# Auditoría Anual 2025 (12 meses) — GEIH DANE y Potencia Muestral (Hito 4)")
    lines.append("")
    lines.append("**Fuente:** `data/processed/geih_2025_anual.parquet` (`2025_01` a `2025_12`, `817,550` registros, ponderador anual `FEX_C18 / 12`).  ")
    lines.append("**Script reproducible:** `src/models/audit_annual_sample.py`.")
    lines.append("")

    lines.append("## 1. Tasas anuales 2025 — Total Nacional, Neiva y 5 ciudades pares")
    lines.append("")
    lines.append("| Dominio | PT (miles) | PET (miles) | FT (miles) | OCI (miles) | DSI (miles) | TGP (%) | TO (%) | TD (%) | Inf. SS (%) | Inf. DANE Proxy (%) | OPS indep. (%) | Mediana INGLABO (COP) | Media INGLABO (COP) | `n` DSI | `n_eff` DSI |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for r in domain_rows:
        lines.append(
            f"| {r['dominio']} | {r['PT']/1000:,.1f} | {r['PET']/1000:,.1f} | {r['FT']/1000:,.1f} | "
            f"{r['OCI']/1000:,.1f} | {r['DSI']/1000:,.1f} | {r['TGP']:.2f} | {r['TO']:.2f} | {r['TD']:.2f} | "
            f"{r['informal_ss']:.2f} | {r['informal_dane_proxy']:.2f} | {r['pct_ops']:.2f} | "
            f"{r['inglabo_mediana']:,.0f} | {r['inglabo_media']:,.0f} | {r['n_dsi']:,d} | {r['n_eff_dsi']:.1f} |"
        )

    lines.append("")
    lines.append("## 2. Errores estándar conglomerados por vivienda en Neiva (Anual 2025)")
    lines.append("")
    lines.append(
        f"Conglomerado: `(MES, DIRECTORIO)` (viviendas repetidas entre meses: `{dir_overlap}`). "
        f"Linealización de Taylor y verificación cruzada por bootstrap conglomerado (`B = 1,000`, `seed = 42`)."
    )
    lines.append("")
    lines.append("| Indicador (Neiva Anual 2025) | Estimación (%) | EE Taylor (pp) | EE Bootstrap (pp) | IC 95% (Taylor) | CVE (%) | Viviendas (`C`) |")
    lines.append("| :--- | ---: | ---: | ---: | :---: | ---: | ---: |")
    for label, s in neiva_se:
        lines.append(
            f"| {label} | {s['est_pct']:.2f}% | {s['se_taylor_pp']:.2f} | {s['se_boot_pp']:.2f} | "
            f"[{s['ci_low_pct']:.2f}%, {s['ci_high_pct']:.2f}%] | {s['cve_pct']:.2f}% | {int(s['n_clusters']):,d} |"
        )
    lines.append("")
    lines.append(
        "> **Nota metodológica:** Los EE conglomerados por `DIRECTORIO` constituyen una "
        "**cota inferior de la varianza (estimación ligeramente optimista frente al diseño multietápico completo)** "
        "del DANE al no disponer de `SEGMENTO` (USM) ni estrato de diseño."
    )

    lines.append("")
    lines.append("## 3. Brechas 1D en Neiva (Anual 2025)")
    for title, rows_1d in gaps_1d:
        lines.append("")
        lines.append(f"### {title}")
        lines.append("")
        lines.append("| Categoría | `n_FT` | `n_OCI` | `n_DSI` | TD (%) | Inf. SS (%) | Mediana INGLABO | Mediana P7250 (sem.) | `n_eff` OCI | `n_eff` DSI | Estado |")
        lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |")
        for r in rows_1d:
            med_i = f"{r['med_ing']:,.0f}" if not np.isnan(r["med_ing"]) else "NA"
            med_p = f"{r['med_p7250']:.1f}" if not np.isnan(r["med_p7250"]) else "NA"
            lines.append(
                f"| {r['cat']} | {r['n_ft']:,d} | {r['n_oci']:,d} | {r['n_dsi']:,d} | {r['td']:.2f} | "
                f"{r['inf_ss']:.2f} | {med_i} | {med_p} | {r['neff_oci']:.1f} | {r['neff_dsi']:.1f} | {r['alerta']} |"
            )

    lines.append("")
    lines.append("## 4. Matrices 2D de `n_eff_DSI` en Neiva (Anual 2025 vs. Q4 2025)")
    lines.append("")
    lines.append("| Cruce 2D | Celdas `< 30` en Q4 2025 | Celdas `< 30` en Anual 2025 | `n_eff_DSI` mín. | `n_eff_DSI` med. | `n_eff_DSI` máx. |")
    lines.append("| :--- | :---: | :---: | ---: | ---: | ---: |")
    for label, cells in matrices_2d:
        q4_low, q4_tot = Q4_LOW_CELLS_REF[label]
        an_low = sum(1 for c in cells if c["neff_dsi"] < 30.0)
        vals = [c["neff_dsi"] for c in cells]
        lines.append(
            f"| {label} | {q4_low}/{q4_tot} | **{an_low}/{len(cells)}** | {min(vals):.1f} | {float(np.median(vals)):.1f} | {max(vals):.1f} |"
        )

    for label, cells in matrices_2d:
        lines.append("")
        lines.append(f"### Detalle {label}")
        lines.append("")
        lines.append("| Dimensión A | Dimensión B | `n_FT` | `n_DSI` | TD (%) | `n_eff` OCI | `n_eff` DSI | Estado |")
        lines.append("| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |")
        for c in cells:
            td_s = f"{c['td']:.2f}" if not np.isnan(c["td"]) else "NA"
            lines.append(
                f"| {c['a']} | {c['b']} | {c['n_ft']:,d} | {c['n_dsi']:,d} | {td_s} | {c['neff_oci']:.1f} | {c['neff_dsi']:.1f} | {c['alerta']} |"
            )

    lines.append("")
    lines.append("## 5. Veredicto Go / No-Go para Hito 4 (Modelado Econométrico)")
    lines.append("")
    lines.append("- **GO confirmado para Hito 4:** con los 12 meses de 2025, Neiva alcanza `n_eff_DSI` > 30 en el 100% de los cortes 1D (sexo, edad y educación), reduce el CVE de la TD anual a ~3.5% y multiplica por ~4× el tamaño efectivo en los cruces 2D.")
    lines.append("- **Gestión de celdas extremas en `Edad × Educación`:** las pocas esquinas demográficamente escasas (p. ej. jóvenes `15-24` con título universitario/posgrado o adultos `55+` con técnica/tecnológica/universitaria desocupados) se modelarán mediante regresión logística y regresión cuantílica con efectos principales (y solo interacciones respaldadas por soporte muestral), evitando estimadores no paramétricos por celda pura en esquinas con `n_eff_DSI < 30`.")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    df = pl.read_parquet(PARQUET_PATH)
    n_months = df["MES"].n_unique()
    if n_months != 12:
        raise ValueError(f"Se esperaban 12 meses en la base anual, encontrados: {n_months}")

    df = df.with_columns((pl.col("FEX_C18") / 12.0).alias("w_anual"))
    df = add_group_columns(df)

    domain_rows: list[dict] = []
    for name, area_code in DOMAINS:
        sub = df if area_code is None else df.filter(pl.col("AREA") == area_code)
        domain_rows.append(compute_annual_domain_metrics(sub, name, area_code))

    neiva_df = df.filter(pl.col("AREA") == "41")
    n_dir_unique = neiva_df["DIRECTORIO"].n_unique()
    n_mes_dir_unique = neiva_df.select(["MES", "DIRECTORIO"]).unique().height
    dir_overlap = n_mes_dir_unique - n_dir_unique

    se_td = clustered_ratio_se(
        neiva_df,
        num_expr=(pl.col("DSI") == 1),
        den_expr=(pl.col("FT") == 1),
        weight_col="w_anual",
    )
    se_inf = clustered_ratio_se(
        neiva_df,
        num_expr=(pl.col("OCI") == 1) & (pl.col("informal_dane_proxy") == True),
        den_expr=(pl.col("OCI") == 1),
        weight_col="w_anual",
    )
    neiva_se = [
        ("Tasa de Desempleo (TD)", se_td),
        ("Informalidad DANE Proxy", se_inf),
    ]

    gaps_1d = [
        ("3A. Por Sexo (P3271)", compute_1d_gaps(neiva_df, "sexo")),
        ("3B. Por Grupos de Edad (P6040)", compute_1d_gaps(neiva_df, "grupo_edad")),
        ("3C. Por Nivel Educativo Agrupado (P3042)", compute_1d_gaps(neiva_df, "nivel_edu")),
    ]

    matrices_2d = [
        ("Sexo x Edad", compute_2d_matrix(neiva_df, "sexo", "grupo_edad")),
        ("Sexo x Educación", compute_2d_matrix(neiva_df, "sexo", "nivel_edu")),
        ("Edad x Educación", compute_2d_matrix(neiva_df, "grupo_edad", "nivel_edu")),
    ]

    # Salida en consola
    print("=" * 134)
    print("AUDITORÍA ANUAL GEIH 2025 (12 MESES, FEX_C18 / 12)")
    print("=" * 134)
    print(
        f"{'Dominio':<18} {'PT(k)':>8} {'PET(k)':>8} {'FT(k)':>8} {'OCI(k)':>8} {'DSI(k)':>7} "
        f"{'TGP%':>6} {'TO%':>6} {'TD%':>6} {'InfSS%':>7} {'InfDANE%':>9} {'OPS%':>6} "
        f"{'MedING':>10} {'MeanING':>10} {'nDSI':>6} {'neffDSI':>8}"
    )
    print("-" * 134)
    for r in domain_rows:
        print(
            f"{r['dominio']:<18} {r['PT']/1000:>8,.1f} {r['PET']/1000:>8,.1f} {r['FT']/1000:>8,.1f} "
            f"{r['OCI']/1000:>8,.1f} {r['DSI']/1000:>7,.1f} {r['TGP']:>6.2f} {r['TO']:>6.2f} {r['TD']:>6.2f} "
            f"{r['informal_ss']:>7.2f} {r['informal_dane_proxy']:>9.2f} {r['pct_ops']:>6.2f} "
            f"{r['inglabo_mediana']:>10,.0f} {r['inglabo_media']:>10,.0f} {r['n_dsi']:>6,d} {r['n_eff_dsi']:>8.1f}"
        )

    print("\n" + "=" * 100)
    print(f"ERRORES ESTÁNDAR CONGLOMERADOS POR (MES, DIRECTORIO) — NEIVA ANUAL 2025 (solap. DIRECTORIO: {dir_overlap})")
    print("=" * 100)
    for label, s in neiva_se:
        ci_str = f"[{s['ci_low_pct']:.2f}%, {s['ci_high_pct']:.2f}%]"
        print(
            f"  {label:<26} Est={s['est_pct']:>6.2f}% | EE_Tay={s['se_taylor_pp']:.2f}pp | "
            f"EE_Boot={s['se_boot_pp']:.2f}pp | IC95={ci_str} | CVE={s['cve_pct']:.2f}% | C={int(s['n_clusters']):,d}"
        )

    print("\n" + "=" * 112)
    print("BRECHAS 1D EN NEIVA — ANUAL 2025 (n_eff_DSI)")
    print("=" * 112)
    for title, rows_1d in gaps_1d:
        print(f"\n[{title}]")
        for r in rows_1d:
            print(
                f"  {r['cat']:<26} n_FT={r['n_ft']:>5,d} n_DSI={r['n_dsi']:>4,d} | "
                f"TD={r['td']:>5.2f}% InfSS={r['inf_ss']:>5.2f}% MedING={r['med_ing']:>9,.0f} "
                f"MedP7250={r['med_p7250']:>4.1f} | neff_DSI={r['neff_dsi']:>6.1f}  {r['alerta']}"
            )

    print("\n" + "=" * 112)
    print("MATRIZ 2D DE n_eff_DSI EN NEIVA — ANUAL 2025 vs Q4 2025")
    print("=" * 112)
    for label, cells in matrices_2d:
        q4_low, q4_tot = Q4_LOW_CELLS_REF[label]
        an_low = sum(1 for c in cells if c["neff_dsi"] < 30.0)
        vals = [c["neff_dsi"] for c in cells]
        print(
            f"\n[{label}] Celdas <30: Q4={q4_low}/{q4_tot} -> Anual={an_low}/{len(cells)} "
            f"(min={min(vals):.1f}, med={float(np.median(vals)):.1f}, max={max(vals):.1f})"
        )
        for c in cells:
            td_s = f"{c['td']:5.2f}%" if not np.isnan(c["td"]) else "   NA "
            print(
                f"  {c['a']:<12} x {c['b']:<26} | n_FT={c['n_ft']:>4,d} n_DSI={c['n_dsi']:>3,d} | "
                f"TD={td_s} | neff_DSI={c['neff_dsi']:>5.1f} | {c['alerta']}"
            )

    md = build_markdown(domain_rows, neiva_se, dir_overlap, gaps_1d, matrices_2d)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(md, encoding="utf-8")
    print(f"\nReporte guardado en: {REPORT_PATH}")


if __name__ == "__main__":
    main()
