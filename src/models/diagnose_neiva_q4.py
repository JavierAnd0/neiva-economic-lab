"""Diagnóstico exploratorio de Neiva — Trimestre Móvil Oct–Dic 2025 (GEIH).

Verifica dos puntos antes de descargar los 12 meses de 2025:
1. Descomposición de la inversión `informal_dane_proxy > informal_ss` en Neiva
   (`AREA == '41'`) cruzando `informal_ss × informal_dane_proxy × P6430 × P3042`
   (y `P6765`) y comparando contra Ibagué (`73`) y Armenia (`63`).
2. Chequeo exploratorio de brechas en Neiva (TD, informal_ss, mediana INGLABO
   y mediana P7250) por sexo (`P3271`), grupos de edad (`P6040`) y nivel
   educativo agrupado (`P3042`), marcando explícitamente celdas con `n_eff < 30`
   (incluyendo diagnóstico de cruces bidimensionales para justificar la base anual).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

ROOT = Path(__file__).resolve().parents[2]
PARQUET_PATH = ROOT / "data" / "processed" / "geih_2025_trim_oct_dic.parquet"

P6430_LABELS = {
    1: "1. Emp. particular",
    2: "2. Gobierno",
    3: "3. Doméstico",
    4: "4. Cuenta propia",
    5: "5. Patrón/empleador",
    6: "6. Fam. sin rem.",
    7: "7. Jornalero/peón",
    8: "8. Otro",
}

P6765_LABELS = {
    1: "1. Honorarios / OPS",
    2: "2. Por obra",
    3: "3. Piezas / destajo",
    4: "4. Comisión",
    5: "5. Catálogo",
    6: "6. En su oficio",
    7: "7. Negocio / finca",
    8: "8. Otro",
}

P3042_DETAIL_LABELS = {
    1: "1. Ninguno",
    2: "2. Preescolar",
    3: "3. Primaria",
    4: "4. Secundaria",
    5: "5. Media académica",
    6: "6. Media técnica",
    7: "7. Normalista",
    8: "8. Técnica prof.",
    9: "9. Tecnológica",
    10: "10. Universitaria",
    11: "11. Especialización",
    12: "12. Maestría",
    13: "13. Doctorado",
    99: "99. NS/NI",
}


def weighted_median(values: np.ndarray, weights: np.ndarray) -> float:
    if len(values) == 0:
        return float("nan")
    order = np.argsort(values)
    v_sorted = values[order]
    w_sorted = weights[order]
    cum_w = np.cumsum(w_sorted)
    cutoff = 0.5 * cum_w[-1]
    idx = int(np.searchsorted(cum_w, cutoff, side="left"))
    idx = min(idx, len(v_sorted) - 1)
    return float(v_sorted[idx])


def kish_neff(weights: np.ndarray) -> float:
    if len(weights) == 0:
        return 0.0
    s1 = float(np.sum(weights))
    s2 = float(np.sum(weights * weights))
    return (s1 * s1) / s2 if s2 > 0 else 0.0


def add_group_columns(df: pl.DataFrame) -> pl.DataFrame:
    sexo_expr = (
        pl.when(pl.col("P3271") == 1)
        .then(pl.lit("1. Hombre"))
        .when(pl.col("P3271") == 2)
        .then(pl.lit("2. Mujer"))
        .otherwise(pl.lit("NS/NI"))
        .alias("sexo")
    )

    edad_expr = (
        pl.when((pl.col("P6040") >= 15) & (pl.col("P6040") <= 24))
        .then(pl.lit("1. 15-24"))
        .when((pl.col("P6040") >= 25) & (pl.col("P6040") <= 34))
        .then(pl.lit("2. 25-34"))
        .when((pl.col("P6040") >= 35) & (pl.col("P6040") <= 54))
        .then(pl.lit("3. 35-54"))
        .when(pl.col("P6040") >= 55)
        .then(pl.lit("4. 55+"))
        .otherwise(pl.lit("0. <15"))
        .alias("grupo_edad")
    )

    edu_expr = (
        pl.when(pl.col("P3042").is_in([1, 2, 3, 4]))
        .then(pl.lit("1. Básica o menos"))
        .when(pl.col("P3042").is_in([5, 6, 7]))
        .then(pl.lit("2. Media"))
        .when(pl.col("P3042").is_in([8, 9]))
        .then(pl.lit("3. Técnica/Tecnológica"))
        .when(pl.col("P3042").is_in([10, 11, 12, 13]))
        .then(pl.lit("4. Universitaria/Posgrado"))
        .otherwise(pl.lit("5. NS/NI"))
        .alias("nivel_edu")
    )

    cruce_inf_expr = (
        pl.when(pl.col("OCI") != 1)
        .then(None)
        .when((~pl.col("informal_ss")) & (~pl.col("informal_dane_proxy")))
        .then(pl.lit("1. Formal SS & Formal Proxy"))
        .when((~pl.col("informal_ss")) & pl.col("informal_dane_proxy"))
        .then(pl.lit("2. Formal SS & Informal Proxy"))
        .when(pl.col("informal_ss") & (~pl.col("informal_dane_proxy")))
        .then(pl.lit("3. Informal SS & Formal Proxy"))
        .otherwise(pl.lit("4. Informal SS & Informal Proxy"))
        .alias("cruce_inf")
    )

    return df.with_columns([sexo_expr, edad_expr, edu_expr, cruce_inf_expr])


def section(title: str) -> None:
    print("\n" + "=" * 108)
    print(title)
    print("=" * 108)


def diagnose_informality_inversion(df: pl.DataFrame) -> None:
    section("1. DESCOMPOSICIÓN DE LA INVERSIÓN Informal DANE Proxy > Informal SS (NEIVA vs IBAGUÉ vs ARMENIA)")

    cities = [("Neiva (41)", "41"), ("Ibagué (73)", "73"), ("Armenia (63)", "63")]
    print("\n[1A. Matriz 2x2 informal_ss x informal_dane_proxy (% sobre OCI ponderados)]")
    print(
        f"{'Ciudad':<15} {'InfSS%':>7} {'InfDANE%':>9} {'Diff(pp)':>9} | "
        f"{'Form/Form%':>10} {'FormSS/InfPrx%':>15} {'InfSS/FormPrx%':>15} {'Inf/Inf%':>9} | "
        f"{'n_FormSS_InfPrx':>15}"
    )
    print("-" * 114)

    for cname, code in cities:
        oci = df.filter((pl.col("AREA") == code) & (pl.col("OCI") == 1))
        tot_w = float(oci["w_trim"].sum())
        inf_ss = 100.0 * float(oci.filter(pl.col("informal_ss"))["w_trim"].sum()) / tot_w
        inf_dane = 100.0 * float(oci.filter(pl.col("informal_dane_proxy"))["w_trim"].sum()) / tot_w

        by_cell = {
            r["cruce_inf"]: (r["n"], r["w"], 100.0 * r["w"] / tot_w)
            for r in oci.group_by("cruce_inf")
            .agg(pl.len().alias("n"), pl.col("w_trim").sum().alias("w"))
            .to_dicts()
        }
        ff = by_cell.get("1. Formal SS & Formal Proxy", (0, 0.0, 0.0))
        fi = by_cell.get("2. Formal SS & Informal Proxy", (0, 0.0, 0.0))
        if_ = by_cell.get("3. Informal SS & Formal Proxy", (0, 0.0, 0.0))
        ii = by_cell.get("4. Informal SS & Informal Proxy", (0, 0.0, 0.0))
        print(
            f"{cname:<15} {inf_ss:>7.2f} {inf_dane:>9.2f} {inf_dane - inf_ss:>+9.2f} | "
            f"{ff[2]:>10.2f} {fi[2]:>15.2f} {if_[2]:>15.2f} {ii[2]:>9.2f} | "
            f"{fi[0]:>15,d}"
        )

    # 1B. Cruce completo informal_ss x informal_dane_proxy x P6430 en Neiva
    neiva_oci = df.filter((pl.col("AREA") == "41") & (pl.col("OCI") == 1))
    tot_w_n = float(neiva_oci["w_trim"].sum())
    print("\n[1B. Neiva (AREA == '41'): Cruce informal_ss x informal_dane_proxy x P6430]")
    p6430_cross = (
        neiva_oci.group_by(["cruce_inf", "P6430"])
        .agg(
            pl.len().alias("n"),
            pl.col("w_trim").sum().alias("oci_w"),
        )
        .with_columns((pl.col("oci_w") * 100.0 / tot_w_n).alias("pct_oci"))
        .sort(["cruce_inf", "P6430"])
    )
    print(f"  {'Cruce':<34} {'P6430':<22} {'n':>5} {'OCI_pond':>10} {'%OCI':>7}")
    for r in p6430_cross.to_dicts():
        lbl = P6430_LABELS.get(r["P6430"], str(r["P6430"]))
        print(f"  {r['cruce_inf']:<34} {lbl:<22} {r['n']:>5,d} {r['oci_w']:>10,.1f} {r['pct_oci']:>7.2f}")

    # 1C. Perfil del grupo divergente 'Formal SS & Informal Proxy' en Neiva
    div_n = neiva_oci.filter(pl.col("cruce_inf") == "2. Formal SS & Informal Proxy")
    tot_div_n = float(div_n["w_trim"].sum())
    print(
        f"\n[1C. Perfil en Neiva de 'Formal SS & Informal Proxy' "
        f"(n={div_n.height}, OCI_pond={tot_div_n:,.1f}, {100.0*tot_div_n/tot_w_n:.2f}% de OCI)]"
    )

    print("\n  Por P6430 x Nivel educativo agrupado:")
    edu_grp = (
        div_n.group_by(["P6430", "nivel_edu"])
        .agg(pl.len().alias("n"), pl.col("w_trim").sum().alias("w"))
        .with_columns((pl.col("w") * 100.0 / tot_div_n).alias("pct_grupo"))
        .sort(["P6430", "nivel_edu"])
    )
    for r in edu_grp.to_dicts():
        lbl = P6430_LABELS.get(r["P6430"], str(r["P6430"]))
        print(f"    {lbl:<22} | {r['nivel_edu']:<26} | n={r['n']:>3,d} | w={r['w']:>7,.1f} | {r['pct_grupo']:>5.1f}%")

    print("\n  Por P6765 (forma de trabajo independiente):")
    p6765_grp = (
        div_n.group_by("P6765")
        .agg(pl.len().alias("n"), pl.col("w_trim").sum().alias("w"))
        .with_columns((pl.col("w") * 100.0 / tot_div_n).alias("pct_grupo"))
        .sort("w", descending=True)
    )
    for r in p6765_grp.to_dicts():
        lbl = P6765_LABELS.get(r["P6765"], "Nulo / No indep.")
        print(f"    {lbl:<24} | n={r['n']:>3,d} | w={r['w']:>7,.1f} | {r['pct_grupo']:>5.1f}%")

    print("\n  Por P3042 detallado (top niveles educativos):")
    p3042_grp = (
        div_n.group_by("P3042")
        .agg(pl.len().alias("n"), pl.col("w_trim").sum().alias("w"))
        .with_columns((pl.col("w") * 100.0 / tot_div_n).alias("pct_grupo"))
        .sort("w", descending=True)
    )
    for r in p3042_grp.to_dicts():
        lbl = P3042_DETAIL_LABELS.get(r["P3042"], str(r["P3042"]))
        print(f"    {lbl:<24} | n={r['n']:>3,d} | w={r['w']:>7,.1f} | {r['pct_grupo']:>5.1f}%")

    # 1D. Comparación del perfil del grupo divergente entre Neiva, Ibagué y Armenia
    print("\n[1D. Comparación del grupo 'Formal SS & Informal Proxy': Neiva vs Ibagué vs Armenia]")
    print(
        f"  {'Ciudad':<15} {'n':>5} {'%OCI':>7} | {'%CtaProp(4)':>11} {'%Univ/Posg':>11} "
        f"{'%OPS(P6765=1)':>14} {'%Oficio(P6765=6)':>17} | {'MedING_grupo':>13}"
    )
    for cname, code in cities:
        oci_c = df.filter((pl.col("AREA") == code) & (pl.col("OCI") == 1))
        tot_w_c = float(oci_c["w_trim"].sum())
        div_c = oci_c.filter(pl.col("cruce_inf") == "2. Formal SS & Informal Proxy")
        w_div = float(div_c["w_trim"].sum())
        pct_oci = 100.0 * w_div / tot_w_c
        pct_cp = 100.0 * float(div_c.filter(pl.col("P6430") == 4)["w_trim"].sum()) / w_div
        pct_uni = 100.0 * float(div_c.filter(pl.col("nivel_edu") == "4. Universitaria/Posgrado")["w_trim"].sum()) / w_div
        pct_ops = 100.0 * float(div_c.filter(pl.col("P6765") == 1)["w_trim"].sum()) / w_div
        pct_ofi = 100.0 * float(div_c.filter(pl.col("P6765") == 6)["w_trim"].sum()) / w_div
        ing_v = div_c.filter((pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null())
        med_ing = weighted_median(ing_v["INGLABO"].to_numpy(), ing_v["w_trim"].to_numpy())
        print(
            f"  {cname:<15} {div_c.height:>5,d} {pct_oci:>7.2f} | {pct_cp:>11.1f} {pct_uni:>11.1f} "
            f"{pct_ops:>14.1f} {pct_ofi:>17.1f} | {med_ing:>13,.0f}"
        )


def gap_table(df_neiva: pl.DataFrame, group_col: str, title: str) -> None:
    print(f"\n[{title}]")
    print(
        f"  {'Categoría':<26} {'n_FT':>5} {'n_OCI':>5} {'n_DSI':>5} | "
        f"{'TD%':>6} {'InfSS%':>7} {'MedING':>10} {'MedP7250':>9} | "
        f"{'neff_OCI':>8} {'neff_DSI':>8} {'Alerta'}"
    )
    print("  " + "-" * 106)

    # Filtrar PET (15+) para evitar grupo <15
    sub_pet = df_neiva.filter(pl.col("PET") == 1)
    cats = sorted(sub_pet[group_col].drop_nulls().unique().to_list())
    for cat in cats:
        g = sub_pet.filter(pl.col(group_col) == cat)
        ft_df = g.filter(pl.col("FT") == 1)
        oci_df = g.filter(pl.col("OCI") == 1)
        dsi_df = g.filter(pl.col("DSI") == 1)

        ft_w = float(ft_df["w_trim"].sum())
        oci_w = float(oci_df["w_trim"].sum())
        dsi_w = float(dsi_df["w_trim"].sum())

        td = 100.0 * dsi_w / ft_w if ft_w > 0 else float("nan")
        inf_ss = (
            100.0 * float(oci_df.filter(pl.col("informal_ss"))["w_trim"].sum()) / oci_w
            if oci_w > 0
            else float("nan")
        )

        ing_df = oci_df.filter((pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null())
        med_ing = weighted_median(ing_df["INGLABO"].to_numpy(), ing_df["w_trim"].to_numpy())

        p7250_df = dsi_df.filter(pl.col("P7250").is_not_null())
        med_p7250 = weighted_median(p7250_df["P7250"].to_numpy(), p7250_df["w_trim"].to_numpy())

        neff_oci = kish_neff(oci_df["w_trim"].to_numpy())
        neff_dsi = kish_neff(dsi_df["w_trim"].to_numpy())

        flags = []
        if neff_dsi < 30.0:
            flags.append("ALERTA n_eff_DSI<30")
        if neff_oci < 30.0:
            flags.append("ALERTA n_eff_OCI<30")
        alerta = ", ".join(flags) if flags else "OK"

        med_ing_s = f"{med_ing:,.0f}" if not np.isnan(med_ing) else "NA"
        med_p_s = f"{med_p7250:.1f}" if not np.isnan(med_p7250) else "NA"
        print(
            f"  {cat:<26} {ft_df.height:>5,d} {oci_df.height:>5,d} {dsi_df.height:>5,d} | "
            f"{td:>6.2f} {inf_ss:>7.2f} {med_ing_s:>10} {med_p_s:>9} | "
            f"{neff_oci:>8.1f} {neff_dsi:>8.1f} {alerta}"
        )


def check_2way_sparsity(df_neiva: pl.DataFrame, col_a: str, col_b: str, label: str) -> None:
    sub_pet = df_neiva.filter(pl.col("PET") == 1)
    pairs = (
        sub_pet.select([col_a, col_b])
        .drop_nulls()
        .unique()
        .sort([col_a, col_b])
        .to_dicts()
    )
    neffs_dsi: list[tuple[str, str, int, float]] = []
    for p in pairs:
        va, vb = p[col_a], p[col_b]
        dsi_cell = sub_pet.filter(
            (pl.col(col_a) == va) & (pl.col(col_b) == vb) & (pl.col("DSI") == 1)
        )
        neff = kish_neff(dsi_cell["w_trim"].to_numpy())
        neffs_dsi.append((va, vb, dsi_cell.height, neff))

    total_cells = len(neffs_dsi)
    low_cells = [x for x in neffs_dsi if x[3] < 30.0]
    vals = [x[3] for x in neffs_dsi]
    print(
        f"  Cruce {label:<24}: {len(low_cells)}/{total_cells} celdas con n_eff_DSI < 30 "
        f"(min={min(vals):.1f}, mediana={float(np.median(vals)):.1f}, max={max(vals):.1f})"
    )


def main() -> None:
    df = pl.read_parquet(PARQUET_PATH)
    n_months = df["MES"].n_unique()
    df = df.with_columns((pl.col("FEX_C18") / float(n_months)).alias("w_trim"))
    df = add_group_columns(df)

    # Parte 1: Descomposición informalidad
    diagnose_informality_inversion(df)

    # Parte 2: Brechas en Neiva
    section("2. CHEQUEO EXPLORATORIO DE BRECHAS EN NEIVA (AREA == '41', OCT–DIC 2025)")
    neiva = df.filter(pl.col("AREA") == "41")

    gap_table(neiva, "sexo", "2A. Por Sexo (P3271)")
    gap_table(neiva, "grupo_edad", "2B. Por Grupos de Edad (P6040)")
    gap_table(neiva, "nivel_edu", "2C. Por Nivel Educativo Agrupado (P3042)")

    print("\n[2D. Diagnóstico de dispersión en cruces bidimensionales del Simulador Laboral (Neiva, 1 trimestre)]")
    check_2way_sparsity(neiva, "sexo", "grupo_edad", "Sexo x Edad")
    check_2way_sparsity(neiva, "sexo", "nivel_edu", "Sexo x Educación")
    check_2way_sparsity(neiva, "grupo_edad", "nivel_edu", "Edad x Educación")


if __name__ == "__main__":
    main()
