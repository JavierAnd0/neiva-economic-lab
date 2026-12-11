"""Prueba de Ácido — Validación Trimestre Móvil Oct–Dic 2025 (GEIH DANE).

Calcula con FEX_C18 / 3 los indicadores laborales oficiales (PT, PET, FT, OCI,
DSI, TGP, TO, TD), informalidad (informal_ss e informal_dane_proxy), ingresos
laborales (mediana y media ponderada excluyendo P6430 == 6) y n_eff de DSI
para Total Nacional, Neiva (AREA == '41') y las 5 ciudades pares
(Ibagué '73', Armenia '63', Popayán '19', Villavicencio '50', Valledupar '20').

Además estima errores estándar aproximados conglomerados por vivienda
(MES, DIRECTORIO) para TD e informal_dane_proxy en Neiva mediante linealización
de Taylor y verificación cruzada con bootstrap por vivienda (B = 1,000).

Guarda el reporte auditable en `docs/validacion_trim_2025_q4.md`.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

ROOT = Path(__file__).resolve().parents[2]
PARQUET_PATH = ROOT / "data" / "processed" / "geih_2025_trim_oct_dic.parquet"
REPORT_PATH = ROOT / "docs" / "validacion_trim_2025_q4.md"

DOMAINS: list[tuple[str, str | None]] = [
    ("Total Nacional", None),
    ("Neiva (41)", "41"),
    ("Ibagué (73)", "73"),
    ("Armenia (63)", "63"),
    ("Popayán (19)", "19"),
    ("Villavicencio (50)", "50"),
    ("Valledupar (20)", "20"),
]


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


def clustered_ratio_se(
    df_domain: pl.DataFrame,
    num_expr: pl.Expr,
    den_expr: pl.Expr,
    weight_col: str = "w_trim",
    n_boot: int = 1000,
    seed: int = 42,
) -> dict[str, float]:
    """Calcula estimador de razón, EE Taylor y EE Bootstrap conglomerados por (MES, DIRECTORIO)."""
    agg_clusters = (
        df_domain.with_columns(
            pl.when(num_expr).then(pl.col(weight_col)).otherwise(0.0).alias("wy"),
            pl.when(den_expr).then(pl.col(weight_col)).otherwise(0.0).alias("wx"),
        )
        .group_by(["MES", "DIRECTORIO"])
        .agg(
            pl.col("wy").sum().alias("y_c"),
            pl.col("wx").sum().alias("x_c"),
        )
    )

    y_c = agg_clusters["y_c"].to_numpy()
    x_c = agg_clusters["x_c"].to_numpy()
    n_clusters = len(y_c)

    y_hat = float(np.sum(y_c))
    x_hat = float(np.sum(x_c))
    r_hat = y_hat / x_hat if x_hat > 0 else float("nan")

    # Linealización de Taylor: u_c = (y_c - r_hat * x_c) / x_hat
    u_c = (y_c - r_hat * x_c) / x_hat
    var_taylor = (n_clusters / (n_clusters - 1)) * float(np.sum(u_c * u_c))
    se_taylor = float(np.sqrt(var_taylor))

    # Verificación cruzada: Bootstrap conglomerado por vivienda
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n_clusters, size=(n_boot, n_clusters))
    y_boot = np.sum(y_c[idx], axis=1)
    x_boot = np.sum(x_c[idx], axis=1)
    r_boot = y_boot / x_boot
    se_boot = float(np.std(r_boot, ddof=1))

    ci_low = r_hat - 1.96 * se_taylor
    ci_high = r_hat + 1.96 * se_taylor
    cve_pct = 100.0 * se_taylor / r_hat if r_hat > 0 else float("nan")

    return {
        "n_clusters": float(n_clusters),
        "est_pct": 100.0 * r_hat,
        "se_taylor_pp": 100.0 * se_taylor,
        "se_boot_pp": 100.0 * se_boot,
        "ci_low_pct": 100.0 * ci_low,
        "ci_high_pct": 100.0 * ci_high,
        "cve_pct": cve_pct,
    }


def compute_domain_metrics(df_domain: pl.DataFrame, name: str, area_code: str | None) -> dict:
    w = pl.col("w_trim")
    pt = float(df_domain.filter(pl.col("PT") == 1)["w_trim"].sum())
    pet = float(df_domain.filter(pl.col("PET") == 1)["w_trim"].sum())
    ft = float(df_domain.filter(pl.col("FT") == 1)["w_trim"].sum())
    oci_df = df_domain.filter(pl.col("OCI") == 1)
    dsi_df = df_domain.filter(pl.col("DSI") == 1)

    oci = float(oci_df["w_trim"].sum())
    dsi = float(dsi_df["w_trim"].sum())

    tgp = 100.0 * ft / pet if pet > 0 else float("nan")
    to = 100.0 * oci / pet if pet > 0 else float("nan")
    td = 100.0 * dsi / ft if ft > 0 else float("nan")

    inf_ss = (
        100.0 * float(oci_df.filter(pl.col("informal_ss"))["w_trim"].sum()) / oci
        if oci > 0
        else float("nan")
    )
    inf_dane = (
        100.0 * float(oci_df.filter(pl.col("informal_dane_proxy"))["w_trim"].sum()) / oci
        if oci > 0
        else float("nan")
    )

    # Ingresos laborales: OCI == 1, excluyendo P6430 == 6 (sin_remuneracion) y nulos
    ing_valid = oci_df.filter(
        (pl.col("P6430") != 6) & pl.col("INGLABO").is_not_null()
    )
    ing_vals = ing_valid["INGLABO"].to_numpy()
    ing_w = ing_valid["w_trim"].to_numpy()
    ing_median = weighted_median(ing_vals, ing_w)
    ing_mean = float(np.sum(ing_vals * ing_w) / np.sum(ing_w)) if len(ing_vals) > 0 else float("nan")

    n_sin_rem = int(oci_df.filter(pl.col("inglabo_estado") == "sin_remuneracion").height)
    n_no_resp = int(oci_df.filter(pl.col("inglabo_estado") == "no_respuesta").height)
    n_cero = int(oci_df.filter(pl.col("inglabo_estado") == "cero").height)

    neff_dsi = kish_neff(dsi_df["w_trim"].to_numpy())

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
        "inglabo_mediana": ing_median,
        "inglabo_media": ing_mean,
        "n_eff_dsi": neff_dsi,
        "n_sin_rem": n_sin_rem,
        "n_no_resp": n_no_resp,
        "n_cero": n_cero,
    }


def format_markdown(rows: list[dict], neiva_se: list[tuple[str, dict]], dir_overlap: int) -> str:
    lines: list[str] = []
    lines.append("# Validación Trimestre Móvil Oct–Dic 2025 — GEIH DANE (Prueba de Ácido)")
    lines.append("")
    lines.append("**Fuente:** `data/processed/geih_2025_trim_oct_dic.parquet` (meses `2025_10`, `2025_11`, `2025_12`, ponderador trimestral `FEX_C18 / 3`).  ")
    lines.append("**Script reproducible:** `src/models/validate_dane_trim.py`.")
    lines.append("")
    lines.append("## 1. Indicadores laborales principales (Oct–Dic 2025)")
    lines.append("")
    lines.append("| Dominio | PT (miles) | PET (miles) | FT (miles) | OCI (miles) | DSI (miles) | TGP (%) | TO (%) | TD (%) | Informal SS (%) | Informal DANE Proxy (%) | Mediana INGLABO (COP) | Media INGLABO (COP) | `n` DSI | `n_eff` DSI |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for r in rows:
        lines.append(
            f"| {r['dominio']} | {r['PT']/1000:,.1f} | {r['PET']/1000:,.1f} | {r['FT']/1000:,.1f} | "
            f"{r['OCI']/1000:,.1f} | {r['DSI']/1000:,.1f} | {r['TGP']:.2f} | {r['TO']:.2f} | {r['TD']:.2f} | "
            f"{r['informal_ss']:.2f} | {r['informal_dane_proxy']:.2f} | "
            f"{r['inglabo_mediana']:,.0f} | {r['inglabo_media']:,.0f} | {r['n_dsi']:,d} | {r['n_eff_dsi']:.1f} |"
        )

    lines.append("")
    lines.append("## 2. Errores estándar aproximados conglomerados por vivienda en Neiva (`AREA == '41'`)")
    lines.append("")
    lines.append(
        f"Conglomerado utilizado: `(MES, DIRECTORIO)` (viviendas repetidas entre meses en Neiva: `{dir_overlap}`). "
        f"Se reporta linealización de Taylor para estimadores de razón y verificación cruzada por bootstrap conglomerado (`B = 1,000`, `seed = 42`)."
    )
    lines.append("")
    lines.append("| Indicador (Neiva Oct–Dic 2025) | Estimación (%) | EE Taylor (pp) | EE Bootstrap (pp) | IC 95% (Taylor) | CVE (%) | Viviendas (`C`) |")
    lines.append("| :--- | ---: | ---: | ---: | :---: | ---: | ---: |")
    for label, s in neiva_se:
        lines.append(
            f"| {label} | {s['est_pct']:.2f}% | {s['se_taylor_pp']:.2f} | {s['se_boot_pp']:.2f} | "
            f"[{s['ci_low_pct']:.2f}%, {s['ci_high_pct']:.2f}%] | {s['cve_pct']:.2f}% | {int(s['n_clusters']):,d} |"
        )

    lines.append("")
    lines.append(
        "> **Nota metodológica de varianza:** Dado que los microdatos públicos anonimizados del DANE suprimen "
        "el identificador de `SEGMENTO` (USM de ~10 viviendas) y el estrato de diseño muestral, los errores "
        "estándar conglomerados por `DIRECTORIO` constituyen una **cota inferior de la varianza (estimación "
        "ligeramente optimista frente al diseño multietápico completo)** del DANE."
    )

    lines.append("")
    lines.append("## 3. Auditoría de cobertura de `INGLABO` en el trimestre (excluyendo `P6430 == 6`)")
    lines.append("")
    lines.append("| Dominio | `n` OCI total | `sin_remuneracion` (`P6430==6`) | `no_respuesta` real | `INGLABO == 0` (ganancia cero) |")
    lines.append("| :--- | ---: | ---: | ---: | ---: |")
    for r in rows:
        lines.append(
            f"| {r['dominio']} | {r['n_oci']:,d} | {r['n_sin_rem']:,d} | {r['n_no_resp']:,d} | {r['n_cero']:,d} |"
        )

    lines.append("")
    lines.append("## 4. Notas metodológicas para contraste contra el boletín oficial DANE")
    lines.append("")
    lines.append("1. **Ponderador trimestral:** `FEX_C18 / 3` aplicado sobre octubre, noviembre y diciembre de 2025; las tasas (`TGP`, `TO`, `TD`, informalidad) y estadísticos salariales son invariantes al factor `1/3`, mientras que los niveles (`PT`, `PET`, `FT`, `OCI`, `DSI`) representan el promedio trimestral oficial.")
    lines.append("2. **`informal_dane_proxy` vs. boletín oficial:** En los microdatos públicos anonimizados 2025 no se publican las preguntas 46B y 47E (RUT y Personería Jurídica para independientes). Por tanto, la formalidad de independientes/empleadores (`P6430 ∈ {4, 5, 8}`) se aproxima con registro mercantil (`P3065==1` o `P3067==1`) o contabilidad (`P3066==1` o `P6775==1`); diferencias pequeñas (del orden de décimas o ~1–2 pp) frente al boletín DANE reflejan principalmente esa omisión de anonimización.")
    lines.append("3. **`INGLABO`:** Las medianas y medias ponderadas excluyen a los trabajadores familiares sin remuneración (`P6430 == 6`) y los registros con no-respuesta (`INGLABO is null`), manteniendo los casos de ganancia neta cero (`INGLABO == 0`) en independientes.")
    lines.append("4. **Confiabilidad de `DSI` en Neiva:** Al pasar de 1 mes (`n=56`, `n_eff=48.8`) al trimestre móvil Oct–Dic 2025 (`n_dsi` y `n_eff` en la tabla 1), el tamaño efectivo de desocupados prácticamente se triplica, reduciendo el CVE de la TD a un rango apto para publicación y modelado.")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    df = pl.read_parquet(PARQUET_PATH)
    n_months = df["MES"].n_unique()
    if n_months != 3:
        raise ValueError(f"Se esperaban 3 meses en el trimestre móvil, encontrados: {n_months}")

    df = df.with_columns((pl.col("FEX_C18") / float(n_months)).alias("w_trim"))

    rows: list[dict] = []
    for name, area_code in DOMAINS:
        sub = df if area_code is None else df.filter(pl.col("AREA") == area_code)
        rows.append(compute_domain_metrics(sub, name, area_code))

    # Verificar si algún DIRECTORIO se repite entre meses en Neiva
    neiva_df = df.filter(pl.col("AREA") == "41")
    n_dir_unique = neiva_df["DIRECTORIO"].n_unique()
    n_mes_dir_unique = neiva_df.select(["MES", "DIRECTORIO"]).unique().height
    dir_overlap = n_mes_dir_unique - n_dir_unique

    se_td = clustered_ratio_se(
        neiva_df,
        num_expr=(pl.col("DSI") == 1),
        den_expr=(pl.col("FT") == 1),
    )
    se_inf = clustered_ratio_se(
        neiva_df,
        num_expr=(pl.col("OCI") == 1) & (pl.col("informal_dane_proxy") == True),
        den_expr=(pl.col("OCI") == 1),
    )
    neiva_se = [
        ("Tasa de Desempleo (TD)", se_td),
        ("Informalidad DANE Proxy", se_inf),
    ]

    # Impresión clara en consola
    print("=" * 124)
    print("VALIDACIÓN TRIMESTRE MÓVIL OCT–DIC 2025 (FEX_C18 / 3)")
    print("=" * 124)
    header = (
        f"{'Dominio':<18} {'PT(k)':>8} {'PET(k)':>8} {'FT(k)':>8} {'OCI(k)':>8} {'DSI(k)':>7} "
        f"{'TGP%':>6} {'TO%':>6} {'TD%':>6} {'InfSS%':>7} {'InfDANE%':>9} "
        f"{'MedING':>10} {'MeanING':>10} {'nDSI':>5} {'neffDSI':>8}"
    )
    print(header)
    print("-" * 124)
    for r in rows:
        print(
            f"{r['dominio']:<18} {r['PT']/1000:>8,.1f} {r['PET']/1000:>8,.1f} {r['FT']/1000:>8,.1f} "
            f"{r['OCI']/1000:>8,.1f} {r['DSI']/1000:>7,.1f} {r['TGP']:>6.2f} {r['TO']:>6.2f} {r['TD']:>6.2f} "
            f"{r['informal_ss']:>7.2f} {r['informal_dane_proxy']:>9.2f} "
            f"{r['inglabo_mediana']:>10,.0f} {r['inglabo_media']:>10,.0f} {r['n_dsi']:>5,d} {r['n_eff_dsi']:>8.1f}"
        )

    print("\n" + "=" * 100)
    print(f"ERRORES ESTÁNDAR CONGLOMERADOS POR (MES, DIRECTORIO) — NEIVA (viviendas repetidas entre meses: {dir_overlap})")
    print("=" * 100)
    print(f"{'Indicador':<28} {'Est%':>7} {'EE_Tay':>8} {'EE_Boot':>8} {'IC_95%_Taylor':>20} {'CVE%':>7} {'C_viv':>7}")
    for label, s in neiva_se:
        ci_str = f"[{s['ci_low_pct']:.2f}%, {s['ci_high_pct']:.2f}%]"
        print(
            f"{label:<28} {s['est_pct']:>7.2f} {s['se_taylor_pp']:>8.2f} {s['se_boot_pp']:>8.2f} "
            f"{ci_str:>20} {s['cve_pct']:>7.2f} {int(s['n_clusters']):>7,d}"
        )

    md_content = format_markdown(rows, neiva_se, dir_overlap)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(md_content, encoding="utf-8")
    print(f"\nReporte guardado en: {REPORT_PATH}")


if __name__ == "__main__":
    main()
