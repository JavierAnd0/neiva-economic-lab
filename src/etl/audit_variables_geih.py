"""Auditoría en modo solo lectura de variables GEIH DANE (Diciembre 2025).

Cubre 4 ejes:
1. Variables del Simulador Laboral (demografía, educación, parentesco, horas,
   búsqueda de empleo y cesante vs. aspirante).
2. Informalidad oficial DANE (metodología vigente post-2022): salud, pensión,
   posición ocupacional, tamaño de establecimiento y registro mercantil/RUT/
   contabilidad en los microdatos 2025.
3. Auditoría de INGLABO en Neiva (AREA == '41') cruzada contra P6430.
4. Inventario de variables de diseño muestral, anonimización y tamaños
   efectivos de muestra (Kish) para Neiva.

No modifica ningún archivo en data/raw/.
"""

from __future__ import annotations

import io
import math
import re
import unicodedata
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import polars as pl

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw" / "geih" / "2025_12"
DICT_XLSX = ROOT / "docs" / "Diccionario_de_datos_-_GEIH_2025.xlsx"

STRING_COLS = {
    "PERIODO": pl.String,
    "MES": pl.String,
    "PER": pl.String,
    "DPTO": pl.String,
    "AREA": pl.String,
    "CLASE": pl.String,
    "RAMA2D_R4": pl.String,
    "RAMA4D_R4": pl.String,
    "RAMA2D_D_R4": pl.String,
    "RAMA4D_D_R4": pl.String,
    "OFICIO_C8": pl.String,
    "OFICIO1_C8": pl.String,
    "OFICIO2_C8": pl.String,
}

JOIN_KEYS = ["DIRECTORIO", "SECUENCIA_P", "ORDEN"]


def normalize_text(value: str) -> str:
    cleaned = value.replace("\xa0", " ")
    nfkd = unicodedata.normalize("NFKD", cleaned)
    ascii_only = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", ascii_only).strip().lower()


def find_module_files(raw_dir: Path) -> dict[str, Path]:
    mapping: dict[str, Path] = {}
    targets = {
        "cg": "caracteristicas generales",
        "ft": "fuerza de trabajo",
        "oc": "ocupados",
        "no": "no ocupados",
        "hog": "datos del hogar",
        "mig": "migracion",
        "oft": "otras formas de trabajo",
        "oii": "otros ingresos e impuestos",
    }
    for path in sorted(raw_dir.glob("*.CSV")):
        norm = normalize_text(path.name)
        for key, needle in targets.items():
            if norm.startswith(needle):
                mapping[key] = path
                break
    return mapping


def load_csv(path: Path) -> tuple[pl.DataFrame, str]:
    raw_bytes = path.read_bytes()
    try:
        raw_bytes.decode("utf-8")
        encoding = "utf-8"
        buf = io.BytesIO(raw_bytes)
    except UnicodeDecodeError:
        encoding = "cp1252"
        buf = io.BytesIO(raw_bytes.decode("cp1252").encode("utf-8"))

    # Inspect header first to apply schema_overrides only for present columns
    first_line = buf.getvalue().split(b"\n", 1)[0].decode("utf-8", errors="replace").strip()
    headers = [h.strip().strip('"') for h in first_line.split(";")]
    overrides = {col: dtype for col, dtype in STRING_COLS.items() if col in headers}

    df = pl.read_csv(
        buf,
        separator=";",
        schema_overrides=overrides,
        infer_schema_length=10000,
        null_values=["", "NA"],
    )
    return df, encoding


def parse_excel_dictionary(xlsx_path: Path) -> dict[str, dict]:
    """Lee Diccionario_de_datos_-_GEIH_2025.xlsx usando solo stdlib."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(xlsx_path, "r") as zf:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root_ss = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root_ss.findall("m:si", ns):
                parts = [t.text or "" for t in si.findall(".//m:t", ns)]
                shared.append("".join(parts))

        root_sheet = ET.fromstring(zf.read("xl/worksheets/sheet1.xml"))
        rows_data: list[dict[str, str]] = []
        for row in root_sheet.findall(".//m:sheetData/m:row", ns):
            cell_map: dict[str, str] = {}
            for c in row.findall("m:c", ns):
                ref = c.attrib.get("r", "")
                col_letters = "".join(ch for ch in ref if ch.isalpha())
                c_type = c.attrib.get("t", "")
                v_el = c.find("m:v", ns)
                if v_el is None or v_el.text is None:
                    is_el = c.find("m:is", ns)
                    if is_el is not None:
                        val = "".join(t.text or "" for t in is_el.findall(".//m:t", ns))
                    else:
                        continue
                elif c_type == "s":
                    val = shared[int(v_el.text)]
                else:
                    val = v_el.text
                cell_map[col_letters] = val.strip()
            if cell_map:
                rows_data.append(cell_map)

    variables: dict[str, dict] = {}
    cur_mod = ""
    cur_var = ""
    for row in rows_data:
        col_c = row.get("C", "")
        col_e = row.get("E", "")
        col_f = row.get("F", "")
        col_l = row.get("L", "")
        col_m = row.get("M", "")
        col_n = row.get("N", "")

        # Skip metadata and header rows
        if col_e.upper() == "NOMBRE DE LA VARIABLE O LA COLUMNA":
            continue
        if col_c.upper().startswith("DICCIONARIO DE DATOS"):
            continue
        if not col_c and not col_e and not col_l and not col_m:
            continue

        if col_c:
            cur_mod = col_c
        if col_e:
            cur_var = col_e.strip().upper()
            if cur_var not in variables:
                variables[cur_var] = {
                    "module": cur_mod,
                    "label": col_f,
                    "definition": col_f,
                    "question": col_f,
                    "categories": [],
                    "notes": [],
                }
        if cur_var and cur_var in variables:
            if col_l or col_m:
                cat_pair = (col_l, col_m)
                if cat_pair not in variables[cur_var]["categories"]:
                    variables[cur_var]["categories"].append(cat_pair)
            if col_n and col_n not in variables[cur_var]["notes"]:
                variables[cur_var]["notes"].append(col_n)

    return variables


def section(title: str) -> None:
    print("\n" + "=" * 88)
    print(title)
    print("=" * 88)


def summarize_var(df: pl.DataFrame, col: str, label: str = "") -> str:
    if col not in df.columns:
        return f"  {col} ({label}): AUSENTE EN CSV"
    s = df[col]
    n_total = len(s)
    n_null = s.null_count()
    n_non_null = n_total - n_null
    non_null = s.drop_nulls()
    if n_non_null == 0:
        return f"  {col} ({label}): n_valid=0 / {n_total} (100% nulo)"
    n_unique = non_null.n_unique()
    if s.dtype.is_numeric():
        vmin = non_null.min()
        vmax = non_null.max()
        if n_unique <= 20:
            vals = sorted(non_null.unique().to_list())
            val_str = f"valores={vals}"
        else:
            specials = [v for v in (98, 99, 998, 999) if (non_null == v).any()]
            val_str = f"min={vmin}, max={vmax}, unique={n_unique}, especiales={specials}"
    else:
        vals = sorted(non_null.unique().to_list())
        val_str = f"valores={vals[:15]}" + ("..." if len(vals) > 15 else "")
    return (
        f"  {col} ({label}): dtype={s.dtype}, valid={n_non_null}/{n_total} "
        f"(nulos={n_null}, {100.0 * n_null / n_total:.1f}%), {val_str}"
    )


def print_dict_entry(dict_vars: dict[str, dict], var_name: str) -> None:
    info = dict_vars.get(var_name.upper())
    if not info:
        print(f"  [Diccionario Excel] {var_name}: NO ENCONTRADA")
        return
    cats = ", ".join(f"{k}={v}" for k, v in info["categories"][:15])
    if len(info["categories"]) > 15:
        cats += f" ... (+{len(info['categories']) - 15})"
    print(f"  [Diccionario Excel] {var_name} | Mod: {info['module']} | Etiq: {info['label']}")
    if cats:
        print(f"    Categorías ({len(info['categories'])}): {cats}")


def kish_metrics(df: pl.DataFrame, weight_col: str = "FEX_C18") -> dict[str, float]:
    w = df[weight_col].drop_nulls()
    n = len(w)
    if n == 0:
        return {"n": 0, "sum_w": 0.0, "n_eff": 0.0, "deff_w": 0.0, "cv_w": 0.0, "min_w": 0.0, "max_w": 0.0}
    sum_w = float(w.sum())
    sum_w2 = float((w * w).sum())
    n_eff = (sum_w * sum_w) / sum_w2 if sum_w2 > 0 else 0.0
    deff_w = n / n_eff if n_eff > 0 else 0.0
    mean_w = sum_w / n
    var_w = float(((w - mean_w) ** 2).sum()) / n
    cv_w = math.sqrt(var_w) / mean_w if mean_w > 0 else 0.0
    return {
        "n": n,
        "sum_w": sum_w,
        "n_eff": n_eff,
        "deff_w": deff_w,
        "cv_w": cv_w,
        "min_w": float(w.min()),
        "max_w": float(w.max()),
    }


def main() -> None:
    print("GEIH DANE 2025-12 — AUDITORÍA DE VARIABLES (MODO SOLO LECTURA)")
    print(f"Directorio CSV: {RAW_DIR}")
    print(f"Diccionario:    {DICT_XLSX}")

    dict_vars = parse_excel_dictionary(DICT_XLSX)
    print(f"Variables cargadas desde diccionario Excel: {len(dict_vars)}")

    mod_files = find_module_files(RAW_DIR)
    dfs: dict[str, pl.DataFrame] = {}
    encodings: dict[str, str] = {}
    for key, path in mod_files.items():
        df, enc = load_csv(path)
        dfs[key] = df
        encodings[key] = enc
        print(f"  [{key}] {path.name} -> {df.height:,} filas x {df.width} cols ({enc})")

    cg = dfs["cg"]
    ft = dfs["ft"]
    oc = dfs["oc"]
    no = dfs["no"]
    hog = dfs["hog"]

    cg_n = cg.filter(pl.col("AREA") == "41")
    ft_n = ft.filter(pl.col("AREA") == "41")
    oc_n = oc.filter(pl.col("AREA") == "41")
    no_n = no.filter(pl.col("AREA") == "41")
    hog_n = hog.filter(pl.col("AREA") == "41")

    # =========================================================================
    # PUNTO 1: VARIABLES DEL SIMULADOR LABORAL
    # =========================================================================
    section("PUNTO 1: VARIABLES DEL SIMULADOR LABORAL")

    p1_specs = [
        ("cg", "P3271", "Sexo"),
        ("cg", "P6040", "Edad"),
        ("cg", "P3042", "Mayor nivel educativo"),
        ("cg", "P3042S1", "Grado/semestre aprobado"),
        ("cg", "P3042S2", "Campo educativo"),
        ("cg", "P3043", "Título o diploma"),
        ("cg", "P6050", "Parentesco con jefe"),
        ("oc", "P6800", "Horas normales/semana trabajo principal"),
        ("oc", "P6850", "Horas efectivas semana pasada trabajo principal"),
        ("oc", "P7040", "Tuvo segundo trabajo"),
        ("oc", "P7045", "Horas semana pasada segundo trabajo"),
        ("no", "P7250", "Semanas buscando trabajo"),
        ("no", "P7430", "Ha trabajado >= 2 semanas (Cesante vs Aspirante)"),
        ("no", "P7440", "Hace cuánto dejó último trabajo"),
        ("no", "P7440S1", "Meses desde último trabajo"),
        ("no", "P7440S2", "Semanas desde último trabajo"),
        ("no", "P7450", "Motivo salida último trabajo"),
        ("no", "P7350", "Posición ocupacional último trabajo"),
        ("no", "P7360", "Tamaño empresa último trabajo"),
    ]

    for mod_key, var, desc in p1_specs:
        print(f"\n--- {var} ({desc}) [Módulo: {mod_key}] ---")
        print_dict_entry(dict_vars, var)
        print("  Nacional: " + summarize_var(dfs[mod_key], var, desc).strip())
        neiva_df = dfs[mod_key].filter(pl.col("AREA") == "41")
        print("  Neiva:    " + summarize_var(neiva_df, var, desc).strip())

    # Verificación explícita de DSCY
    dscy_in_csvs = [k for k, d in dfs.items() if "DSCY" in d.columns]
    dscy_in_dict = "DSCY" in dict_vars
    print(f"\n[Verificación DSCY] En CSVs: {dscy_in_csvs} | En diccionario Excel: {dscy_in_dict}")

    # P7430 x DSI / FFT en No ocupados
    print("\n[Cruce P7430 x (DSI, FFT) en No ocupados — Nacional]")
    p7430_nac = (
        no.group_by(["DSI", "FFT", "P7430"])
        .agg(
            pl.len().alias("n"),
            pl.col("FEX_C18").sum().round(1).alias("ponderado"),
        )
        .sort(["DSI", "FFT", "P7430"])
    )
    print(p7430_nac)

    print("\n[Cruce P7430 x (DSI, FFT) en No ocupados — Neiva (AREA == '41')]")
    p7430_neiva = (
        no_n.group_by(["DSI", "FFT", "P7430"])
        .agg(
            pl.len().alias("n"),
            pl.col("FEX_C18").sum().round(1).alias("ponderado"),
        )
        .sort(["DSI", "FFT", "P7430"])
    )
    print(p7430_neiva)

    # Valores especiales en P7250 y P7045
    print("\n[Distribución valores altos P7250 (semanas buscando) en DSI==1]")
    p7250_dsi = no.filter(pl.col("DSI") == 1)["P7250"]
    print(
        f"  Nacional DSI==1: n={len(p7250_dsi)}, nulos={p7250_dsi.null_count()}, "
        f"min={p7250_dsi.min()}, max={p7250_dsi.max()}, "
        f"==998: {(p7250_dsi == 998).sum()}, ==999: {(p7250_dsi == 999).sum()}"
    )
    p7250_dsi_n = no_n.filter(pl.col("DSI") == 1)["P7250"]
    print(
        f"  Neiva DSI==1:    n={len(p7250_dsi_n)}, nulos={p7250_dsi_n.null_count()}, "
        f"min={p7250_dsi_n.min()}, max={p7250_dsi_n.max()}, "
        f"mediana={p7250_dsi_n.median()}"
    )

    # =========================================================================
    # PUNTO 2: INFORMALIDAD OFICIAL DANE (METODOLOGÍA POST-2022)
    # =========================================================================
    section("PUNTO 2: INFORMALIDAD OFICIAL DANE (METODOLOGÍA VIGENTE POST-2022)")

    p2_specs = [
        ("cg", "P6090", "Afiliación a salud"),
        ("cg", "P6100", "Régimen de salud"),
        ("cg", "P6110", "Quién paga salud (cotizante vs beneficiario)"),
        ("cg", "P6120", "Cuánto paga por salud"),
        ("oc", "P6915", "Cobertura gastos salud si enferma"),
        ("oc", "P6920", "Cotización a fondo de pensiones"),
        ("oc", "P6930", "Tipo de fondo de pensiones"),
        ("oc", "P6940", "Quién paga pensión"),
        ("oc", "P6990", "Afiliación a ARL"),
        ("oc", "P9450", "Afiliación a caja de compensación"),
        ("oc", "P6424S1", "Vacaciones con sueldo"),
        ("oc", "P6424S2", "Prima de navidad"),
        ("oc", "P6424S3", "Cesantías"),
        ("oc", "P6424S5", "Licencia por enfermedad pagada"),
        ("oc", "P6430", "Posición ocupacional"),
        ("oc", "P3069", "Tamaño del establecimiento"),
        ("oc", "P6440", "Tiene contrato de trabajo"),
        ("oc", "P6450", "Tipo de contrato (verbal/escrito)"),
        ("oc", "P6460", "Término del contrato"),
        ("oc", "P6765", "Forma de trabajo independiente"),
        ("oc", "P3045S1", "Asalariados: Cámara de comercio"),
        ("oc", "P3045S2", "Asalariados: RUT"),
        ("oc", "P3045S3", "Asalariados: Personería jurídica"),
        ("oc", "P3046", "Asalariados: Contabilidad/contador"),
        ("oc", "P3065", "Indep. sin negocio: Cámara de comercio"),
        ("oc", "P3066", "Indep. sin negocio: Contabilidad/contador"),
        ("oc", "P3067", "Indep. con negocio: Registro mercantil"),
        ("oc", "P3067S1", "Indep. con negocio: Renovó registro mercantil"),
        ("oc", "P3067S2", "Indep. con negocio: Último año renovación"),
        ("oc", "P6775", "Indep. con negocio: Lleva contabilidad/libro diario"),
        ("oc", "P3068", "Indep. con negocio: Separa gastos negocio/hogar"),
    ]

    for mod_key, var, desc in p2_specs:
        print(f"\n--- {var} ({desc}) [Módulo: {mod_key}] ---")
        print_dict_entry(dict_vars, var)
        print("  Nacional: " + summarize_var(dfs[mod_key], var, desc).strip())
        neiva_df = dfs[mod_key].filter(pl.col("AREA") == "41")
        print("  Neiva:    " + summarize_var(neiva_df, var, desc).strip())

    # Búsqueda exhaustiva en las 202 columnas de Ocupados.CSV por palabras clave de registro/RUT/contabilidad
    print("\n[Búsqueda exhaustiva en diccionario Excel para columnas de Ocupados.CSV: RUT / mercantil / jurídica / contabilidad / cámara]")
    keywords = ("rut", "mercantil", "camara", "juridica", "contab", "libro diario", "personeria", "46b", "47e")
    hits = []
    for col in oc.columns:
        info = dict_vars.get(col.upper(), {})
        blob = normalize_text(
            f"{info.get('label', '')} {info.get('definition', '')} {info.get('question', '')}"
        )
        if any(kw in blob for kw in keywords):
            hits.append((col, info.get("label", "")))
    for col, lbl in hits:
        print(f"  {col}: {lbl}")

    # Cobertura de variables de registro/contabilidad por P6430 (Nacional)
    print("\n[Cobertura (conteo no nulo) de registro/RUT/contabilidad por P6430 — Nacional]")
    reg_cols = ["P3045S1", "P3045S2", "P3045S3", "P3046", "P3065", "P3066", "P3067", "P6775", "P3068"]
    cov_by_p6430 = (
        oc.group_by("P6430")
        .agg(
            [pl.len().alias("n")]
            + [pl.col(c).is_not_null().sum().alias(c) for c in reg_cols if c in oc.columns]
        )
        .sort("P6430")
    )
    print(cov_by_p6430)

    print("\n[Cobertura para independientes (P6430 in [4,5]) según P6765 == 7 (negocio) vs != 7 — Nacional]")
    indep_cov = (
        oc.filter(pl.col("P6430").is_in([4, 5]))
        .with_columns((pl.col("P6765") == 7).alias("es_negocio_p6765_7"))
        .group_by("es_negocio_p6765_7")
        .agg(
            [pl.len().alias("n")]
            + [pl.col(c).is_not_null().sum().alias(c) for c in ["P3065", "P3066", "P3067", "P3067S1", "P6775", "P3068"] if c in oc.columns]
        )
        .sort("es_negocio_p6765_7")
    )
    print(indep_cov)

    # Cruce Salud (CG) + Pensión (OC) en Neiva y Nacional (chequeo de sanidad)
    oc_cg = oc.join(
        cg.select(JOIN_KEYS + ["P6090", "P6100", "P6110"]),
        on=JOIN_KEYS,
        how="left",
    )
    for scope_name, df_scope in [("Nacional", oc_cg), ("Neiva (AREA == '41')", oc_cg.filter(pl.col("AREA") == "41"))]:
        # Definición simplificada de seguridad social (cotizante salud contributivo/especial Y cotiza/pensionado pensión)
        df_ss = df_scope.with_columns(
            (
                (pl.col("P6090") == 1)
                & (pl.col("P6100").is_in([1, 2]))
                & (pl.col("P6110").is_in([1, 2, 3, 4]))
            ).alias("cotiza_salud"),
            (pl.col("P6920").is_in([1, 3])).alias("cotiza_o_pensionado"),
        ).with_columns(
            (pl.col("cotiza_salud") & pl.col("cotiza_o_pensionado")).alias("formal_ss_estricta")
        )
        tot_w = float(df_ss["FEX_C18"].sum())
        form_w = float(df_ss.filter(pl.col("formal_ss_estricta"))["FEX_C18"].sum())
        inf_ss_pct = 100.0 * (1.0 - form_w / tot_w) if tot_w > 0 else 0.0
        sal_w = float(df_ss.filter(pl.col("cotiza_salud"))["FEX_C18"].sum())
        pen_w = float(df_ss.filter(pl.col("cotiza_o_pensionado"))["FEX_C18"].sum())
        print(
            f"\n[Chequeo Seguridad Social Ocupados — {scope_name}] n={df_ss.height:,}, pop_oci={tot_w:,.1f}\n"
            f"  Cotizante salud (P6090=1 & P6100 in [1,2] & P6110 in [1..4]): {100.0*sal_w/tot_w:.2f}%\n"
            f"  Cotiza o pensionado (P6920 in [1,3]):                        {100.0*pen_w/tot_w:.2f}%\n"
            f"  Ambos (formalidad por SS estricta):                          {100.0*form_w/tot_w:.2f}% "
            f"(no cumple ambos: {inf_ss_pct:.2f}%)"
        )

    # =========================================================================
    # PUNTO 3: AUDITORÍA DE INGLABO EN NEIVA (AREA == '41')
    # =========================================================================
    section("PUNTO 3: AUDITORÍA DE INGLABO EN NEIVA (AREA == '41')")

    def classify_inglabo(df: pl.DataFrame) -> pl.DataFrame:
        return df.with_columns(
            pl.when(pl.col("INGLABO").is_null())
            .then(pl.lit("1_Nulo"))
            .when(pl.col("INGLABO") == 0)
            .then(pl.lit("2_Cero"))
            .when(pl.col("INGLABO") > 0)
            .then(pl.lit("3_Positivo"))
            .otherwise(pl.lit("4_Negativo"))
            .alias("inglabo_estado")
        )

    for scope_name, df_scope in [("Neiva (AREA == '41')", oc_n), ("Nacional", oc)]:
        df_c = classify_inglabo(df_scope)
        tot_n = df_c.height
        tot_w = float(df_c["FEX_C18"].sum())
        print(f"\n[Resumen general INGLABO — {scope_name}]")
        res = (
            df_c.group_by("inglabo_estado")
            .agg(
                pl.len().alias("n"),
                (pl.len() * 100.0 / tot_n).round(2).alias("pct_n"),
                pl.col("FEX_C18").sum().round(1).alias("ponderado"),
                (pl.col("FEX_C18").sum() * 100.0 / tot_w).round(2).alias("pct_w"),
            )
            .sort("inglabo_estado")
        )
        print(res)

    print("\n[Cruce INGLABO estado x P6430 — Neiva (AREA == '41')]")
    oc_n_c = classify_inglabo(oc_n)
    cross_neiva = (
        oc_n_c.group_by(["P6430", "inglabo_estado"])
        .agg(
            pl.len().alias("n"),
            pl.col("FEX_C18").sum().round(1).alias("ponderado"),
        )
        .sort(["P6430", "inglabo_estado"])
    )
    with pl.Config(tbl_rows=50):
        print(cross_neiva)

    print("\n[Cruce INGLABO estado x P6430 — Nacional]")
    oc_c = classify_inglabo(oc)
    cross_nac = (
        oc_c.group_by(["P6430", "inglabo_estado"])
        .agg(
            pl.len().alias("n"),
            pl.col("FEX_C18").sum().round(1).alias("ponderado"),
        )
        .sort(["P6430", "inglabo_estado"])
    )
    with pl.Config(tbl_rows=50):
        print(cross_nac)

    # Diagnóstico detallado de registros con INGLABO nulo o 0 en Neiva
    print("\n[Detalle de registros con INGLABO nulo o 0 en Neiva: P6430, P6500 (salario), P6750 (ganancia)]")
    null_zero_n = oc_n_c.filter(pl.col("inglabo_estado").is_in(["1_Nulo", "2_Cero"]))
    detail_nz = (
        null_zero_n.group_by(["inglabo_estado", "P6430"])
        .agg(
            pl.len().alias("n"),
            pl.col("FEX_C18").sum().round(1).alias("ponderado"),
            pl.col("P6500").is_not_null().sum().alias("p6500_nonnull"),
            (pl.col("P6500") == 0).sum().alias("p6500_zero"),
            pl.col("P6750").is_not_null().sum().alias("p6750_nonnull"),
            (pl.col("P6750") == 0).sum().alias("p6750_zero"),
        )
        .sort(["inglabo_estado", "P6430"])
    )
    with pl.Config(tbl_rows=50):
        print(detail_nz)

    # Estadísticos de INGLABO > 0 en Neiva
    pos_n = oc_n.filter(pl.col("INGLABO") > 0)
    w_mean_ing = float((pos_n["INGLABO"] * pos_n["FEX_C18"]).sum() / pos_n["FEX_C18"].sum())
    print("\n[Distribución INGLABO > 0 en Neiva (AREA == '41')]")
    print(
        f"  n={pos_n.height}, min={pos_n['INGLABO'].min():,.0f}, "
        f"p25={pos_n['INGLABO'].quantile(0.25):,.0f}, "
        f"mediana={pos_n['INGLABO'].median():,.0f}, "
        f"p75={pos_n['INGLABO'].quantile(0.75):,.0f}, "
        f"max={pos_n['INGLABO'].max():,.0f}, "
        f"media_ponderada={w_mean_ing:,.0f}"
    )

    # =========================================================================
    # PUNTO 4: VARIABLES DE DISEÑO MUESTRAL
    # =========================================================================
    section("PUNTO 4: VARIABLES DE DISEÑO MUESTRAL Y TAMAÑOS EFECTIVOS")

    design_candidates = [
        "PERIODO", "MES", "PER", "DIRECTORIO", "SECUENCIA_P", "ORDEN",
        "HOGAR", "REGIS", "AREA", "CLASE", "DPTO", "FEX_C18", "FEX_DPTP",
        "P4030S1A1",
    ]
    print("\n[Presencia de columnas de identificación, geo, tiempo y ponderación por módulo]")
    header_line = f"{'Columna':<14} " + " ".join(f"{k:<5}" for k in sorted(dfs.keys()))
    print(header_line)
    for col in design_candidates:
        flags = " ".join(f"{'SI' if col in dfs[k].columns else '-':<5}" for k in sorted(dfs.keys()))
        print(f"{col:<14} {flags}")

    # Búsqueda de columnas de diseño suprimidas en TODOS los CSVs
    suppressed_terms = (
        "ESTRATO", "SEGMENTO", "UPM", "USM", "CONGLOM", "MANZANA",
        "SECTOR", "SECCION", "BARRIO", "MUNICIPIO", "MPIO", "DEFF",
        "REPLICA", "PSU", "SSU", "WEIGHT", "PONDERA", "STRATA", "CLUSTER",
    )
    found_suppressed: list[tuple[str, str]] = []
    for k, df in dfs.items():
        for c in df.columns:
            cu = c.upper()
            if any(term in cu for term in suppressed_terms):
                found_suppressed.append((k, c))
    print(f"\n[Búsqueda de columnas de diseño/conglomerado suprimidas en los 8 CSV]: {found_suppressed}")

    # Valores de PERIODO, MES, PER
    print("\n[Valores de PERIODO, MES, PER en Características generales]")
    print("  Nacional PERIODO:", cg.group_by("PERIODO").len().sort("PERIODO").to_dicts())
    print("  Neiva PERIODO:   ", cg_n.group_by("PERIODO").len().sort("PERIODO").to_dicts())
    print("  Neiva MES/PER/CLASE/DPTO:", cg_n.select(["MES", "PER", "CLASE", "DPTO"]).unique().to_dicts())

    # Estructura de viviendas y hogares en Neiva
    n_viv_n = cg_n["DIRECTORIO"].n_unique()
    n_hog_n = cg_n.select(["DIRECTORIO", "SECUENCIA_P"]).unique().height
    print(
        f"\n[Estructura muestral en Neiva (AREA == '41')]\n"
        f"  Personas (CG): {cg_n.height:,} | Viviendas únicas (DIRECTORIO): {n_viv_n:,} | "
        f"Hogares únicos (DIRECTORIO, SECUENCIA_P): {n_hog_n:,}\n"
        f"  Promedio personas/vivienda: {cg_n.height / n_viv_n:.2f} | "
        f"personas/hogar: {cg_n.height / n_hog_n:.2f}"
    )

    # P4030S1A1 (estrato socioeconómico tarifa energía) en Datos del hogar - Neiva
    print("\n[Distribución P4030S1A1 (estrato tarifa energía, NO estrato muestral) — Neiva Hogares]")
    if "P4030S1A1" in hog_n.columns:
        print_dict_entry(dict_vars, "P4030S1A1")
        est_n = (
            hog_n.group_by("P4030S1A1")
            .agg(
                pl.len().alias("n_hogares"),
                pl.col("FEX_C18").sum().round(1).alias("hogares_ponderados"),
            )
            .sort("P4030S1A1")
        )
        print(est_n)

    # Métricas Kish de FEX_C18 en Neiva
    print("\n[Métricas de diseño por ponderación (Kish) para Neiva (AREA == '41')]")
    subpops = [
        ("PT (Total población)", cg_n),
        ("PET (15+ años, FT CSV)", ft_n),
        ("FT (Fuerza de trabajo)", ft_n.filter(pl.col("FT") == 1)),
        ("OCI (Ocupados)", oc_n),
        ("DSI (Desocupados)", no_n.filter(pl.col("DSI") == 1)),
    ]
    print(f"  {'Subpoblación':<26} {'n':>6} {'Pop_expand':>12} {'n_eff':>8} {'DEFF_w':>7} {'CV_w':>7} {'min_w':>8} {'max_w':>8}")
    for name, df_sub in subpops:
        m = kish_metrics(df_sub)
        print(
            f"  {name:<26} {m['n']:>6,d} {m['sum_w']:>12,.1f} {m['n_eff']:>8,.1f} "
            f"{m['deff_w']:>7.3f} {m['cv_w']:>7.3f} {m['min_w']:>8.2f} {m['max_w']:>8.2f}"
        )


if __name__ == "__main__":
    main()
