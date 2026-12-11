"""Exploratory read-only audit script for DANE GEIH microdata (Polars).

Audits raw CSV files under data/raw/geih/, verifies join keys, expansion factor,
geography (DPTO vs AREA vs CLASE), and key analytical variables against the
GEIH 2025 Data Dictionary (DSO-GEIH-DDT-001), and prints a summary for Neiva
(AREA == "41") and the 6 target cities defined in docs/SCOPE.md.

Strictly read-only: never modifies anything inside data/raw/.
"""

from __future__ import annotations

import argparse
import io
import pathlib
import sys
import unicodedata
from dataclasses import dataclass

import polars as pl

# Columns that must be read as String to preserve leading zeros / exact codes
STRING_CODE_COLS = [
    "MES",
    "DPTO",
    "AREA",
    "CLASE",
    "RAMA2D_R4",
    "RAMA4D_R4",
    "OFICIO_C8",
    "OFICIO1_C8",
    "OFICIO2_C8",
    "RAMA2D_D_R4",
    "RAMA4D_D_R4",
]

PERSON_KEYS_3 = ["DIRECTORIO", "SECUENCIA_P", "ORDEN"]
PERSON_KEYS_4 = ["DIRECTORIO", "SECUENCIA_P", "ORDEN", "HOGAR"]

# Target cities from docs/SCOPE.md (Dominio 24 ciudades DANE — AREA code)
TARGET_CITIES: dict[str, str] = {
    "41": "Neiva",
    "73": "Ibagué",
    "63": "Armenia",
    "19": "Popayán",
    "50": "Villavicencio",
    "20": "Valledupar",
}


@dataclass(frozen=True)
class FileMeta:
    path: pathlib.Path
    rel_path: str
    size_bytes: int
    encoding: str
    delimiter: str
    line_ending: str
    has_nbsp_in_name: bool
    n_rows: int
    n_cols: int
    columns: list[str]


def normalize_name(name: str) -> str:
    """Normalize filename for robust module matching (strip accents, NBSP -> space)."""
    cleaned = name.replace("\xa0", " ")
    decomposed = unicodedata.normalize("NFKD", cleaned)
    ascii_only = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return " ".join(ascii_only.lower().split())


def detect_encoding_and_format(path: pathlib.Path) -> tuple[str, str, str, list[str]]:
    """Detect raw file encoding, delimiter, line endings, and header columns."""
    raw = path.read_bytes()
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    try:
        raw.decode("utf-8")
        encoding = "utf-8-sig" if has_bom else "utf-8"
        decode_codec = encoding
    except UnicodeDecodeError:
        encoding = "cp1252/latin-1"
        decode_codec = "cp1252"

    sample = raw[:8192]
    eol = "CRLF" if b"\r\n" in sample else "LF"
    first_line = sample.decode(decode_codec, errors="replace").splitlines()[0]

    candidates = [";", ",", "\t", "|"]
    delimiter = max(candidates, key=lambda d: first_line.count(d))
    header_cols = [c.strip().lstrip("\ufeff") for c in first_line.split(delimiter)]
    return encoding, delimiter, eol, header_cols


def read_geih_csv(path: pathlib.Path, delimiter: str, encoding: str) -> pl.DataFrame:
    """Read a GEIH CSV into Polars safely without modifying the file on disk."""
    raw = path.read_bytes()
    if encoding == "cp1252/latin-1":
        utf8_bytes = raw.decode("cp1252").encode("utf-8")
        source: pathlib.Path | io.BytesIO = io.BytesIO(utf8_bytes)
        header_line = raw[:8192].decode("cp1252", errors="replace").splitlines()[0]
    else:
        source = path
        header_line = raw[:8192].decode(encoding, errors="replace").splitlines()[0]

    header_cols = [c.strip().lstrip("\ufeff") for c in header_line.split(delimiter)]
    overrides: dict[str, pl.DataType] = {}
    for col in STRING_CODE_COLS:
        if col in header_cols:
            overrides[col] = pl.String
    if "FEX_C18" in header_cols:
        # Read FEX_C18 as String first so we can verify dot vs comma decimals cleanly
        overrides["FEX_C18"] = pl.String

    df = pl.read_csv(
        source,
        separator=delimiter,
        schema_overrides=overrides,
        infer_schema_length=10_000,
        null_values=["", " "],
    )

    # Strip any stray UTF-8 BOM or whitespace from column names
    rename_map = {
        c: c.strip().lstrip("\ufeff")
        for c in df.columns
        if c != c.strip().lstrip("\ufeff")
    }
    if rename_map:
        df = df.rename(rename_map)

    return df


def parse_fex(df: pl.DataFrame) -> pl.DataFrame:
    """Parse FEX_C18 string column into Float64, handling dot or comma decimals."""
    if "FEX_C18" not in df.columns:
        return df
    return df.with_columns(
        pl.col("FEX_C18")
        .cast(pl.String)
        .str.strip_chars()
        .str.replace(",", ".", literal=True)
        .cast(pl.Float64)
        .alias("FEX_C18_NUM")
    )


def norm_geo_code(col_name: str) -> pl.Expr:
    """Normalize 2-digit DANE geographic code (DPTO / AREA) while keeping nulls."""
    cleaned = pl.col(col_name).cast(pl.String).str.strip_chars()
    return (
        pl.when(cleaned.is_null() | (cleaned == ""))
        .then(None)
        .otherwise(cleaned.str.zfill(2))
    )


def match_core_modules(
    files: list[FileMeta],
) -> dict[str, FileMeta | None]:
    """Match the 4 core GEIH modules robustly by normalized filename."""
    matched: dict[str, FileMeta | None] = {
        "caracteristicas": None,
        "fuerza_trabajo": None,
        "ocupados": None,
        "no_ocupados": None,
    }
    for fm in files:
        norm = normalize_name(fm.path.name)
        if "caracteristicas generales" in norm:
            matched["caracteristicas"] = fm
        elif "fuerza de trabajo" in norm:
            matched["fuerza_trabajo"] = fm
        elif "no ocupados" in norm:
            matched["no_ocupados"] = fm
        elif norm.startswith("ocupados"):
            matched["ocupados"] = fm
    return matched


def banner(title: str) -> None:
    print("\n" + "=" * 88)
    print(title)
    print("=" * 88)


def fmt_int(val: int | float | None) -> str:
    if val is None:
        return "N/A"
    return f"{int(round(val)):,}"


def fmt_float(val: float | None, decimals: int = 2) -> str:
    if val is None:
        return "N/A"
    return f"{val:,.{decimals}f}"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only audit of DANE GEIH CSV microdata using Polars."
    )
    parser.add_argument(
        "--dir",
        type=pathlib.Path,
        default=pathlib.Path("data/raw/geih"),
        help="Directory containing GEIH CSV files (searched recursively). Default: data/raw/geih",
    )
    args = parser.parse_args()

    base_dir: pathlib.Path = args.dir
    if not base_dir.exists():
        print(f"ERROR: Directory not found: {base_dir}", file=sys.stderr)
        return 1

    csv_paths = sorted(
        p for p in base_dir.rglob("*") if p.is_file() and p.suffix.lower() == ".csv"
    )
    if not csv_paths:
        print(f"ERROR: No CSV files found under {base_dir}", file=sys.stderr)
        return 1

    # ------------------------------------------------------------------
    # 1. FILE INVENTORY
    # ------------------------------------------------------------------
    banner(f"1. INVENTARIO DE ARCHIVOS EN {base_dir}")
    inventory: list[FileMeta] = []
    dfs_by_path: dict[pathlib.Path, pl.DataFrame] = {}

    header = (
        f"{'Archivo':<62} | {'Tamaño (MB)':>11} | {'Encoding':<14} | "
        f"{'Delim':^5} | {'EOL':^4} | {'Filas':>8} | {'Cols':>4} | {'NBSP'}"
    )
    print(header)
    print("-" * len(header))

    total_bytes = 0
    for p in csv_paths:
        size_bytes = p.stat().st_size
        total_bytes += size_bytes
        enc, delim, eol, _ = detect_encoding_and_format(p)
        df = read_geih_csv(p, delim, enc)
        dfs_by_path[p] = df
        has_nbsp = "\xa0" in p.name
        rel = str(p.relative_to(base_dir))
        fm = FileMeta(
            path=p,
            rel_path=rel,
            size_bytes=size_bytes,
            encoding=enc,
            delimiter=delim,
            line_ending=eol,
            has_nbsp_in_name=has_nbsp,
            n_rows=df.height,
            n_cols=df.width,
            columns=df.columns,
        )
        inventory.append(fm)
        display_name = rel.replace("\xa0", "<NBSP>")
        if len(display_name) > 62:
            display_name = display_name[:59] + "..."
        print(
            f"{display_name:<62} | {size_bytes / (1024 * 1024):>11.2f} | "
            f"{enc:<14} | {delim!r:^5} | {eol:^4} | {df.height:>8,} | "
            f"{df.width:>4} | {'SÍ' if has_nbsp else 'no'}"
        )

    print("-" * len(header))
    print(
        f"Total archivos CSV: {len(inventory)} | "
        f"Tamaño total: {total_bytes / (1024 * 1024):.2f} MB ({total_bytes:,} bytes)"
    )

    # ------------------------------------------------------------------
    # 2. MATCH 4 CORE MODULES
    # ------------------------------------------------------------------
    core_meta = match_core_modules(inventory)
    missing_mods = [k for k, v in core_meta.items() if v is None]
    if missing_mods:
        print(f"ERROR: Missing core modules: {missing_mods}", file=sys.stderr)
        return 1

    core_dfs: dict[str, pl.DataFrame] = {
        name: parse_fex(dfs_by_path[fm.path])  # type: ignore[union-attr]
        for name, fm in core_meta.items()
    }

    # ------------------------------------------------------------------
    # 3. DICTIONARY & SCHEMA VERIFICATION (KEYS, FEX_C18, KEY VARIABLES)
    # ------------------------------------------------------------------
    banner("2. VERIFICACIÓN DE LLAVES DE CRUCE Y FACTOR DE EXPANSIÓN (vs DSO-GEIH-DDT-001)")

    for mod_name, df in core_dfs.items():
        present_keys = [k for k in PERSON_KEYS_4 if k in df.columns]
        null_counts = {k: df[k].null_count() for k in present_keys}
        dtypes = {k: str(df[k].dtype) for k in present_keys}
        n_total = df.height
        n_uniq_3 = df.select(PERSON_KEYS_3).n_unique()
        n_uniq_4 = df.select(PERSON_KEYS_4).n_unique()
        print(f"\n[{mod_name}] filas={n_total:,} | cols={df.width}")
        print(f"  Llaves presentes: {present_keys} | dtypes={dtypes}")
        print(f"  Nulos en llaves:  {null_counts}")
        print(
            f"  Unicidad (DIRECTORIO, SECUENCIA_P, ORDEN):        "
            f"{n_uniq_3:,} / {n_total:,} ({'ÚNICA' if n_uniq_3 == n_total else 'DUPLICADOS'})"
        )
        print(
            f"  Unicidad (DIRECTORIO, SECUENCIA_P, ORDEN, HOGAR): "
            f"{n_uniq_4:,} / {n_total:,} ({'ÚNICA' if n_uniq_4 == n_total else 'DUPLICADOS'})"
        )

    # Cross-module referential integrity
    cg = core_dfs["caracteristicas"]
    ft = core_dfs["fuerza_trabajo"]
    oc = core_dfs["ocupados"]
    no = core_dfs["no_ocupados"]

    print("\nIntegridad referencial entre módulos (llave: DIRECTORIO, SECUENCIA_P, ORDEN):")
    for mod_name, df in [("fuerza_trabajo", ft), ("ocupados", oc), ("no_ocupados", no)]:
        orphans = df.join(cg.select(PERSON_KEYS_3), on=PERSON_KEYS_3, how="anti").height
        print(f"  Huérfanos de {mod_name:<15} en caracteristicas: {orphans:,}")

    overlap_oc_no = oc.join(no.select(PERSON_KEYS_3), on=PERSON_KEYS_3, how="inner").height
    print(f"  Solapamiento ocupados ∩ no_ocupados:              {overlap_oc_no:,}")
    print(
        f"  Suma filas (ocupados + no_ocupados) vs fuerza_trabajo: "
        f"{oc.height:,} + {no.height:,} = {oc.height + no.height:,} vs {ft.height:,} "
        f"(diferencia = {(oc.height + no.height) - ft.height:,})"
    )

    # Expansion factor FEX_C18 verification
    print("\nVerificación de factor de expansión mensual (FEX_C18):")
    raw_fex_sample = cg["FEX_C18"].drop_nulls().head(3).to_list()
    has_comma_dec = cg["FEX_C18"].str.contains(",", literal=True).any()
    print(f"  Muestra cruda FEX_C18: {raw_fex_sample} | usa coma decimal: {has_comma_dec}")
    for mod_name, df in core_dfs.items():
        s = df["FEX_C18_NUM"]
        print(
            f"  [{mod_name:<15}] nulos={s.null_count():,} | "
            f"min={s.min():.4f} | mediana={s.median():.4f} | max={s.max():.4f} | "
            f"suma={s.sum():,.2f}"
        )

    # Verify FEX_C18 equality across modules for identical person keys
    for mod_name, df in [("fuerza_trabajo", ft), ("ocupados", oc), ("no_ocupados", no)]:
        joined = df.select(PERSON_KEYS_3 + ["FEX_C18_NUM"]).join(
            cg.select(PERSON_KEYS_3 + ["FEX_C18_NUM"]),
            on=PERSON_KEYS_3,
            how="inner",
            suffix="_cg",
        )
        max_diff = (
            joined.select((pl.col("FEX_C18_NUM") - pl.col("FEX_C18_NUM_cg")).abs().max())
            .item()
        )
        print(
            f"  Máx diferencia |FEX_C18({mod_name}) - FEX_C18(caracteristicas)|: {max_diff:.10f}"
        )

    # Key analytical variables check against dictionary
    banner("3. VERIFICACIÓN DE VARIABLES ANALÍTICAS CLAVE (vs DICCIONARIO GEIH 2025)")

    var_checks: dict[str, list[str]] = {
        "caracteristicas": ["PT", "POB_MAY18", "P6040", "P3271", "P3042", "P3043", "P6090", "P6100"],
        "fuerza_trabajo": ["PET", "FT", "FFT"],
        "ocupados": [
            "OCI", "FT", "P6430", "P3069", "P6920", "INGLABO", "P6500", "P6750", "P7070",
            "RAMA2D_R4", "RAMA4D_R4", "OFICIO_C8",
        ],
        "no_ocupados": ["DSI", "FFT", "DSCY"],
    }

    for mod_name, cols in var_checks.items():
        df = core_dfs[mod_name]
        print(f"\n[{mod_name}]")
        for col in cols:
            if col not in df.columns:
                print(f"  - {col:<12}: NO PRESENTE EN CSV")
                continue
            s = df[col]
            null_pct = (s.null_count() / df.height) * 100
            uniq = s.drop_nulls().unique().sort().to_list()
            if len(uniq) <= 15:
                detail = f"valores={uniq}"
            else:
                detail = f"n_unicos={len(uniq):,} | min={s.min()} | max={s.max()}"
            print(
                f"  - {col:<12}: dtype={str(s.dtype):<8} | nulos={s.null_count():>6,} "
                f"({null_pct:5.1f}%) | {detail}"
            )

    # Verify PET age cutoff in actual data (join fuerza_trabajo with caracteristicas P6040)
    ft_age = ft.select(PERSON_KEYS_3 + ["PET"]).join(
        cg.select(PERSON_KEYS_3 + ["P6040"]), on=PERSON_KEYS_3, how="inner"
    )
    pet_min_age = ft_age.filter(pl.col("PET") == 1)["P6040"].min()
    pet_max_age = ft_age.filter(pl.col("PET") == 1)["P6040"].max()
    print(f"\nEdad (P6040) para PET == 1: min={pet_min_age}, max={pet_max_age} (esperado min=15)")

    # Check income variables for residual 98/99 sentinel codes and summary stats
    print("\nChequeo de variables de ingreso en Ocupados (nulos, mediana, p95, residuales 98/99):")
    for inc_col in ["INGLABO", "P6500", "P6750", "P7070"]:
        if inc_col in oc.columns:
            s = oc[inc_col].cast(pl.Float64)
            n_98_99 = s.filter((s == 98) | (s == 99)).len()
            n_zero = s.filter(s == 0).len()
            print(
                f"  - {inc_col:<8}: válidos={s.drop_nulls().len():>6,} | ceros={n_zero:>5,} | "
                f"cod_98_99={n_98_99} | min={fmt_float(s.min(), 0)} | "
                f"mediana={fmt_float(s.median(), 0)} | p95={fmt_float(s.quantile(0.95), 0)} | "
                f"max={fmt_float(s.max(), 0)}"
            )

    # ------------------------------------------------------------------
    # 4. GEOGRAPHY VERIFICATION: DPTO vs AREA vs CLASE
    # ------------------------------------------------------------------
    banner("4. GEOGRAFÍA: DPTO vs AREA vs CLASE (NEIVA vs HUILA Y 6 CIUDADES OBJETIVO)")

    cg_geo = cg.with_columns(
        norm_geo_code("DPTO").alias("DPTO_NORM"),
        norm_geo_code("AREA").alias("AREA_NORM"),
        pl.col("CLASE").cast(pl.String).str.strip_chars().alias("CLASE_NORM"),
    )

    raw_dpto_sample = cg["DPTO"].drop_nulls().unique().sort().head(8).to_list()
    raw_area_sample = cg["AREA"].drop_nulls().unique().sort().head(8).to_list()
    raw_clase_vals = cg["CLASE"].drop_nulls().unique().sort().to_list()
    print(f"Formato crudo DPTO (primeros 8): {raw_dpto_sample}")
    print(f"Formato crudo AREA (primeros 8): {raw_area_sample} | total valores únicos no nulos: {cg['AREA'].drop_nulls().n_unique()}")
    print(f"Formato crudo CLASE:             {raw_clase_vals}")
    print(
        f"Registros con AREA nula/vacía en caracteristicas: "
        f"{cg_geo['AREA_NORM'].is_null().sum():,} / {cg_geo.height:,} "
        f"({cg_geo['AREA_NORM'].is_null().mean() * 100:.1f}%)"
    )

    # Compare Huila (DPTO == "41") vs Neiva (AREA == "41")
    huila_all = cg_geo.filter(pl.col("DPTO_NORM") == "41")
    huila_cab = huila_all.filter(pl.col("CLASE_NORM") == "1")
    huila_res = huila_all.filter(pl.col("CLASE_NORM") == "2")
    neiva_area = cg_geo.filter(pl.col("AREA_NORM") == "41")
    huila_no_area = huila_all.filter(pl.col("AREA_NORM").is_null())

    print("\nComparación Huila (DPTO='41') vs Neiva (AREA='41') en Características generales:")
    geo_rows = [
        ("DPTO == '41' (Todo Huila: Cabecera + Resto)", huila_all),
        ("DPTO == '41' & CLASE == '1' (Cabecera Huila)", huila_cab),
        ("DPTO == '41' & CLASE == '2' (Resto/Rural Huila)", huila_res),
        ("DPTO == '41' & AREA es nula (Resto municipios Huila)", huila_no_area),
        ("AREA == '41' (Dominio exclusivo NEIVA)", neiva_area),
    ]
    print(f"{'Filtro geográfico':<54} | {'Registros (n)':>13} | {'Población expandida':>20}")
    print("-" * 93)
    for label, sub in geo_rows:
        print(f"{label:<54} | {sub.height:>13,} | {sub['FEX_C18_NUM'].sum():>20,.1f}")

    # Verify whether 100% of AREA == "41" rows have DPTO == "41" and CLASE == "1"
    neiva_dptos = neiva_area["DPTO_NORM"].unique().to_list()
    neiva_clases = neiva_area["CLASE_NORM"].unique().to_list()
    print(
        f"\nVerificación AREA == '41': valores DPTO={neiva_dptos}, valores CLASE={neiva_clases}"
    )

    # 6 target cities from docs/SCOPE.md
    print("\nLas 6 ciudades objetivo de docs/SCOPE.md (filtradas por AREA en Características generales):")
    print(f"{'AREA':<6} | {'Ciudad':<16} | {'Registros (n)':>13} | {'Población expandida':>20}")
    print("-" * 64)
    for code, city in TARGET_CITIES.items():
        sub = cg_geo.filter(pl.col("AREA_NORM") == code)
        print(f"{code:<6} | {city:<16} | {sub.height:>13,} | {sub['FEX_C18_NUM'].sum():>20,.1f}")

    # ------------------------------------------------------------------
    # 5. CONSOLE SUMMARY FOR NEIVA (AREA == "41") AND TOTAL NACIONAL
    # ------------------------------------------------------------------
    banner("5. RESUMEN DE MERCADO LABORAL — DICIEMBRE 2025 (NEIVA vs TOTAL NACIONAL)")

    def compute_summary(area_code: str | None) -> dict[str, tuple[int, float]]:
        def filt(df: pl.DataFrame) -> pl.DataFrame:
            if area_code is None:
                return df
            return df.filter(norm_geo_code("AREA") == area_code)

        cg_s = filt(cg)
        ft_s = filt(ft)
        oc_s = filt(oc)
        no_s = filt(no)

        pt_df = cg_s.filter(pl.col("PT") == 1)
        pet_df = ft_s.filter(pl.col("PET") == 1)
        ft_in_df = ft_s.filter(pl.col("FT") == 1)
        fft_in_df = ft_s.filter(pl.col("FFT") == 1)
        oci_df = oc_s.filter(pl.col("OCI") == 1)
        dsi_df = no_s.filter(pl.col("DSI") == 1)
        no_fft_df = no_s.filter(pl.col("FFT") == 1)

        return {
            "total_cg": (cg_s.height, float(cg_s["FEX_C18_NUM"].sum())),
            "PT": (pt_df.height, float(pt_df["FEX_C18_NUM"].sum())),
            "PET": (pet_df.height, float(pet_df["FEX_C18_NUM"].sum())),
            "FT": (ft_in_df.height, float(ft_in_df["FEX_C18_NUM"].sum())),
            "FFT_ft": (fft_in_df.height, float(fft_in_df["FEX_C18_NUM"].sum())),
            "OCI": (oci_df.height, float(oci_df["FEX_C18_NUM"].sum())),
            "DSI": (dsi_df.height, float(dsi_df["FEX_C18_NUM"].sum())),
            "FFT_no": (no_fft_df.height, float(no_fft_df["FEX_C18_NUM"].sum())),
            "no_ocupados_total": (no_s.height, float(no_s["FEX_C18_NUM"].sum())),
        }

    neiva_sum = compute_summary("41")
    nal_sum = compute_summary(None)

    print(
        f"{'Indicador / Módulo':<40} | {'Neiva (n)':>10} | {'Neiva (Ponderado)':>18} | "
        f"{'Nacional (n)':>12} | {'Nacional (Ponderado)':>20}"
    )
    print("-" * 112)
    rows_display = [
        ("Total registros (Características gen.)", "total_cg"),
        ("Población Total (PT == 1)", "PT"),
        ("Población en Edad de Trabajar (PET == 1)", "PET"),
        ("Fuerza de Trabajo (FT == 1)", "FT"),
        ("  Ocupados (OCI == 1 en Ocupados)", "OCI"),
        ("  Desocupados (DSI == 1 en No ocupados)", "DSI"),
        ("Fuera de Fuerza Trabajo (FFT == 1, FT)", "FFT_ft"),
        ("Fuera de Fuerza Trabajo (FFT == 1, NoOc)", "FFT_no"),
        ("Total filas módulo No ocupados (DSI+FFT)", "no_ocupados_total"),
    ]
    for label, key in rows_display:
        n_n, n_w = neiva_sum[key]
        t_n, t_w = nal_sum[key]
        print(
            f"{label:<40} | {n_n:>10,} | {n_w:>18,.1f} | {t_n:>12,} | {t_w:>20,.1f}"
        )

    # Accounting identities check for Neiva
    n_oci_n, n_oci_w = neiva_sum["OCI"]
    n_dsi_n, n_dsi_w = neiva_sum["DSI"]
    n_ft_n, n_ft_w = neiva_sum["FT"]
    n_fft_n, n_fft_w = neiva_sum["FFT_ft"]
    n_pet_n, n_pet_w = neiva_sum["PET"]

    print("\nVerificación de identidades contables para Neiva (AREA == '41'):")
    print(
        f"  Sin ponderar: OCI + DSI = {n_oci_n + n_dsi_n:,} vs FT = {n_ft_n:,} "
        f"(diff = {(n_oci_n + n_dsi_n) - n_ft_n})"
    )
    print(
        f"  Ponderado:    OCI + DSI = {n_oci_w + n_dsi_w:,.4f} vs FT = {n_ft_w:,.4f} "
        f"(diff = {(n_oci_w + n_dsi_w) - n_ft_w:.6f})"
    )
    print(
        f"  Sin ponderar: FT + FFT  = {n_ft_n + n_fft_n:,} vs PET = {n_pet_n:,} "
        f"(diff = {(n_ft_n + n_fft_n) - n_pet_n})"
    )
    print(
        f"  Ponderado:    FT + FFT  = {n_ft_w + n_fft_w:,.4f} vs PET = {n_pet_w:,.4f} "
        f"(diff = {(n_ft_w + n_fft_w) - n_pet_w:.6f})"
    )

    # Exploratory single-month rates
    tgp_n = (n_ft_w / n_pet_w) * 100
    to_n = (n_oci_w / n_pet_w) * 100
    td_n = (n_dsi_w / n_ft_w) * 100

    t_ft_w = nal_sum["FT"][1]
    t_pet_w = nal_sum["PET"][1]
    t_oci_w = nal_sum["OCI"][1]
    t_dsi_w = nal_sum["DSI"][1]
    tgp_t = (t_ft_w / t_pet_w) * 100
    to_t = (t_oci_w / t_pet_w) * 100
    td_t = (t_dsi_w / t_ft_w) * 100

    print("\nTasas exploratorias (SOLO 1 MES — Diciembre 2025):")
    print(
        f"  Neiva (AREA='41'): TGP = {tgp_n:.2f}% | TO = {to_n:.2f}% | TD = {td_n:.2f}%"
    )
    print(
        f"  Total Nacional:    TGP = {tgp_t:.2f}% | TO = {to_t:.2f}% | TD = {td_t:.2f}%"
    )
    print(
        "\nNOTA METODOLÓGICA: Para el dominio de 23 ciudades y áreas metropolitanas (incluida Neiva),\n"
        "el DANE publica oficialmente los indicadores en ventanas de TRIMESTRE MÓVIL (3 meses)\n"
        "y exige evaluar el Coeficiente de Variación Estimado (CVE) antes de publicar cruces.\n"
        "Las tasas mensuales de arriba son únicamente un chequeo exploratorio de consistencia."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
