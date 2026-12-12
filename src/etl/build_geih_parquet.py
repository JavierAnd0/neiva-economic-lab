"""ETL reproducible de microdatos GEIH DANE a formato Parquet (mensual / trimestral / anual).

Lee dinámicamente las carpetas mensuales disponibles en `data/raw/geih/2025_*`
(o una lista explícita vía `--months`), audita la consistencia de esquema entre
meses (nombres/casing, tipos crudos, codificación, delimitador y dominios
categóricos), une a nivel persona `(MES, DIRECTORIO, SECUENCIA_P, ORDEN)` los
4 módulos principales (Características generales, Fuerza de trabajo, Ocupados y
No ocupados), aplica las reglas de limpieza documentadas en
`docs/geih_variable_map.md` y construye:

- `informal_ss`: criterio estricto de seguridad social (salud cotizante en
  régimen contributivo/especial Y cotización a pensión o pensionado).
- `informal_dane_proxy`: aproximación a la metodología oficial DANE post-2022
  con microdatos públicos anonimizados (asalariados `P6430 ∈ {1,2,3,7}` por
  salud+pensión; `P6430 == 6` siempre informal; independientes/empleadores
  `P6430 ∈ {4,5,8}` formales si reportan registro mercantil `P3065==1` o
  `P3067==1` o contabilidad `P3066==1` o `P6775==1`; documentando la ausencia
  de RUT/PJ 46B y 47E en 2025).
- `es_ops_independiente`: `True` para ocupados cuenta propia por honorarios /
  prestación de servicios (`P6430 == 4 & P6765 == 1`), `False` para otros
  ocupados y `null` para no ocupados (`OCI != 1`).

Cuando están presentes los 12 meses de 2025 exporta por defecto
`data/processed/geih_2025_anual.parquet` manteniendo intacto
`data/processed/geih_2025_trim_oct_dic.parquet`.

No modifica ningún archivo en `data/raw/`.
"""

from __future__ import annotations

import argparse
import io
import re
import unicodedata
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RAW_ROOT = ROOT / "data" / "raw" / "geih"
DEFAULT_ANNUAL_OUTPUT = ROOT / "data" / "processed" / "geih_2025_anual.parquet"
DEFAULT_Q4_OUTPUT = ROOT / "data" / "processed" / "geih_2025_trim_oct_dic.parquet"

JOIN_KEYS = ["MES", "DIRECTORIO", "SECUENCIA_P", "ORDEN"]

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

FLOAT_COLS = {"FEX_C18", "INGLABO", "P6500", "P6750", "P6120"}

# Columnas estrictamente mapeadas en docs/geih_variable_map.md + RAMA2D_R4, OFICIO_C8, P6500, P6750
CG_COLS = [
    "PERIODO",
    "MES",
    "PER",
    "DIRECTORIO",
    "SECUENCIA_P",
    "ORDEN",
    "HOGAR",
    "AREA",
    "CLASE",
    "DPTO",
    "FEX_C18",
    "PT",
    "P3271",
    "P6040",
    "P3042",
    "P3042S1",
    "P3042S2",
    "P3043",
    "P6050",
    "P6090",
    "P6100",
    "P6110",
    "P6120",
]

FT_COLS = JOIN_KEYS + ["PET", "FT", "FFT"]

OC_COLS = JOIN_KEYS + [
    "OCI",
    "INGLABO",
    "RAMA2D_R4",
    "OFICIO_C8",
    "P6500",
    "P6750",
    "P6800",
    "P6850",
    "P7040",
    "P7045",
    "P6915",
    "P6920",
    "P6930",
    "P6940",
    "P6990",
    "P9450",
    "P6424S1",
    "P6424S2",
    "P6424S3",
    "P6424S5",
    "P6430",
    "P3069",
    "P6440",
    "P6450",
    "P6460",
    "P6765",
    "P3045S1",
    "P3045S2",
    "P3045S3",
    "P3046",
    "P3065",
    "P3066",
    "P3067",
    "P3067S1",
    "P3067S2",
    "P6775",
    "P3068",
]

NO_COLS = JOIN_KEYS + [
    "DSI",
    "P7250",
    "P7430",
    "P7440S1",
    "P7440S2",
    "P7450",
    "P7350",
    "P7360",
]

AUDIT_CATEGORICAL_COLS = [
    "P3271",
    "P3042",
    "P6050",
    "P6090",
    "P6100",
    "P6110",
    "P6430",
    "P6765",
    "P6920",
    "P3069",
    "P3065",
    "P3066",
    "P3067",
    "P6775",
    "P3068",
    "P7430",
    "P7350",
]


def normalize_text(value: str) -> str:
    cleaned = value.replace("\xa0", " ")
    nfkd = unicodedata.normalize("NFKD", cleaned)
    ascii_only = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", ascii_only).strip().lower()


def find_module_files(month_dir: Path) -> dict[str, Path]:
    targets = {
        "cg": "caracteristicas generales",
        "ft": "fuerza de trabajo",
        "oc": "ocupados",
        "no": "no ocupados",
    }
    mapping: dict[str, Path] = {}
    csv_files = sorted(
        p for p in month_dir.iterdir() if p.is_file() and p.suffix.lower() == ".csv"
    )
    for path in csv_files:
        norm = normalize_text(path.name)
        for key, needle in targets.items():
            matched = (needle in norm) if key == "cg" else norm.startswith(needle)
            if matched:
                mapping[key] = path
                break
    missing = [k for k in targets if k not in mapping]
    if missing:
        raise FileNotFoundError(
            f"Faltan módulos {missing} en {month_dir}. Archivos hallados: {[p.name for p in csv_files]}"
        )
    return mapping


def load_csv(path: Path) -> tuple[pl.DataFrame, dict]:
    """Carga un CSV GEIH manejando utf-8/cp1252, delimitador ;/, casing y FEX_C18."""
    raw_bytes = path.read_bytes()
    try:
        raw_bytes.decode("utf-8")
        encoding = "utf-8"
        buf = io.BytesIO(raw_bytes)
    except UnicodeDecodeError:
        encoding = "cp1252"
        buf = io.BytesIO(raw_bytes.decode("cp1252").encode("utf-8"))

    first_line = buf.getvalue().split(b"\n", 1)[0].decode("utf-8", errors="replace").strip()
    sep = ";" if first_line.count(";") >= first_line.count(",") else ","
    raw_headers = [h.strip().strip('"').lstrip("\ufeff") for h in first_line.split(sep)]

    # Detectar si algún encabezado difiere en mayúsculas respecto a su forma canónica
    case_renames: dict[str, str] = {}
    overrides: dict[str, pl.DataType] = {}
    for h in raw_headers:
        hu = h.upper()
        if h != hu:
            case_renames[h] = hu
        if hu in STRING_COLS:
            overrides[h] = STRING_COLS[hu]
        elif hu == "FEX_C18":
            overrides[h] = pl.String

    df = pl.read_csv(
        buf,
        separator=sep,
        schema_overrides=overrides,
        infer_schema_length=10000,
        null_values=["", "NA", " "],
    )
    # Limpiar BOM/espacios y normalizar a MAYÚSCULAS
    clean_names = {c: c.lstrip("\ufeff").strip().upper() for c in df.columns}
    df = df.rename(clean_names)

    # Capturar dtypes crudos (antes de casteos de normalización)
    raw_dtypes = {c: str(dt) for c, dt in zip(df.columns, df.dtypes)}

    if "FEX_C18" in df.columns:
        df = df.with_columns(
            pl.col("FEX_C18")
            .cast(pl.String)
            .str.strip_chars()
            .str.replace(",", ".")
            .cast(pl.Float64)
            .alias("FEX_C18")
        )

    meta = {
        "encoding": encoding,
        "sep": sep,
        "case_renames": case_renames,
        "raw_dtypes": raw_dtypes,
    }
    return df, meta


def standardize_keys(df: pl.DataFrame) -> pl.DataFrame:
    exprs = [
        pl.col("MES").cast(pl.String).str.strip_chars().str.zfill(2).alias("MES"),
        pl.col("DIRECTORIO").cast(pl.Int64).alias("DIRECTORIO"),
        pl.col("SECUENCIA_P").cast(pl.Int64).alias("SECUENCIA_P"),
        pl.col("ORDEN").cast(pl.Int64).alias("ORDEN"),
    ]
    for geo_col in ("AREA", "DPTO", "CLASE", "PERIODO", "PER"):
        if geo_col in df.columns:
            exprs.append(
                pl.when(pl.col(geo_col).cast(pl.String).str.strip_chars() == "")
                .then(None)
                .otherwise(pl.col(geo_col).cast(pl.String).str.strip_chars())
                .alias(geo_col)
            )
    return df.with_columns(exprs)


def validate_module_integrity(
    cg: pl.DataFrame,
    ft: pl.DataFrame,
    oc: pl.DataFrame,
    no: pl.DataFrame,
    month_label: str,
) -> None:
    for name, df in (("cg", cg), ("ft", ft), ("oc", oc), ("no", no)):
        n_unique = df.select(JOIN_KEYS).unique().height
        if n_unique != df.height:
            raise ValueError(
                f"[{month_label}] Llave duplicada en {name}: {df.height} filas vs {n_unique} únicas"
            )

    cg_keys_w = cg.select(JOIN_KEYS + ["FEX_C18"])
    for name, df in (("ft", ft), ("oc", oc), ("no", no)):
        orphans = df.select(JOIN_KEYS).join(cg.select(JOIN_KEYS), on=JOIN_KEYS, how="anti").height
        if orphans > 0:
            raise ValueError(f"[{month_label}] {orphans} registros huérfanos en {name} respecto a cg")

        if "FEX_C18" in df.columns:
            cmp_w = (
                df.select(JOIN_KEYS + [pl.col("FEX_C18").alias("w_mod")])
                .join(cg_keys_w, on=JOIN_KEYS, how="inner")
                .with_columns((pl.col("w_mod") - pl.col("FEX_C18")).abs().alias("diff"))
            )
            max_diff = cmp_w["diff"].max()
            if max_diff is not None and max_diff > 1e-4:
                raise ValueError(
                    f"[{month_label}] FEX_C18 difiere entre cg y {name}: max_diff={max_diff}"
                )


def apply_cleaning_and_flags(df: pl.DataFrame) -> pl.DataFrame:
    """Aplica reglas de limpieza documentadas y construye banderas de informalidad y OPS."""
    # 1. Indicadores binarios sin nulos
    bin_exprs = [
        pl.col(c).fill_null(0).cast(pl.Int8).alias(c)
        for c in ("PT", "PET", "FT", "FFT", "OCI", "DSI")
        if c in df.columns
    ]
    df = df.with_columns(bin_exprs)

    # 2. Estandarizar tipos flotantes y códigos discretos
    cast_exprs = []
    for c in FLOAT_COLS:
        if c in df.columns:
            cast_exprs.append(pl.col(c).cast(pl.Float64).alias(c))
    if cast_exprs:
        df = df.with_columns(cast_exprs)

    # 3. Limpieza de P7250 (>= 998 -> null) y estandarización de códigos verificados
    clean_exprs = []
    if "P7250" in df.columns:
        clean_exprs.append(
            pl.when(pl.col("P7250") >= 998)
            .then(None)
            .otherwise(pl.col("P7250"))
            .cast(pl.Int64)
            .alias("P7250")
        )
    if "P7350" in df.columns:
        clean_exprs.append(
            pl.when(pl.col("P7350") == 9)
            .then(8)
            .otherwise(pl.col("P7350"))
            .cast(pl.Int64)
            .alias("P7350")
        )
    if "P3068" in df.columns:
        clean_exprs.append(
            pl.when(pl.col("P3068") == 9)
            .then(3)
            .otherwise(pl.col("P3068"))
            .cast(pl.Int64)
            .alias("P3068")
        )
    if clean_exprs:
        df = df.with_columns(clean_exprs)

    # 4. Clasificación explícita de INGLABO (marcando P6430 == 6 como sin_remuneracion)
    inglabo_estado_expr = (
        pl.when(pl.col("OCI") != 1)
        .then(pl.lit("no_aplica"))
        .when(pl.col("P6430") == 6)
        .then(pl.lit("sin_remuneracion"))
        .when(pl.col("INGLABO").is_null())
        .then(pl.lit("no_respuesta"))
        .when(pl.col("INGLABO") == 0)
        .then(pl.lit("cero"))
        .when(pl.col("INGLABO") > 0)
        .then(pl.lit("positivo"))
        .otherwise(pl.lit("negativo"))
        .alias("inglabo_estado")
    )

    inglabo_clean_expr = (
        pl.when((pl.col("OCI") == 1) & (pl.col("P6430") == 6))
        .then(None)
        .otherwise(pl.col("INGLABO").cast(pl.Float64))
        .alias("INGLABO")
    )

    cesante_expr = (
        pl.when((pl.col("DSI") == 1) & (pl.col("P7430") == 1))
        .then(pl.lit("cesante"))
        .when((pl.col("DSI") == 1) & (pl.col("P7430") == 2))
        .then(pl.lit("aspirante"))
        .otherwise(None)
        .alias("cesante_aspirante")
    )

    # 5. Banderas de informalidad y OPS para OCI == 1 (usando fill_null(False) en cada subcondición)
    cotiza_salud = (
        (pl.col("P6090") == 1).fill_null(False)
        & pl.col("P6100").is_in([1, 2]).fill_null(False)
        & pl.col("P6110").is_in([1, 2, 3, 4]).fill_null(False)
    )
    cotiza_pension = pl.col("P6920").is_in([1, 3]).fill_null(False)
    formal_ss = cotiza_salud & cotiza_pension

    formal_unidad_indep = (
        (pl.col("P3065") == 1).fill_null(False)
        | (pl.col("P3067") == 1).fill_null(False)
        | (pl.col("P3066") == 1).fill_null(False)
        | (pl.col("P6775") == 1).fill_null(False)
    )

    informal_ss_expr = (
        pl.when(pl.col("OCI") == 1)
        .then(~formal_ss)
        .otherwise(None)
        .alias("informal_ss")
    )

    informal_dane_proxy_expr = (
        pl.when(pl.col("OCI") != 1)
        .then(None)
        .when(pl.col("P6430").is_in([1, 2, 3, 7]))
        .then(~formal_ss)
        .when(pl.col("P6430") == 6)
        .then(pl.lit(True))
        .when(pl.col("P6430").is_in([4, 5, 8]))
        .then(~formal_unidad_indep)
        .otherwise(None)
        .alias("informal_dane_proxy")
    )

    es_ops_expr = (
        pl.when(pl.col("OCI") == 1)
        .then((pl.col("P6430") == 4).fill_null(False) & (pl.col("P6765") == 1).fill_null(False))
        .otherwise(None)
        .alias("es_ops_independiente")
    )

    return df.with_columns(
        [
            inglabo_estado_expr,
            inglabo_clean_expr,
            cesante_expr,
            informal_ss_expr,
            informal_dane_proxy_expr,
            es_ops_expr,
        ]
    )


def select_available(df: pl.DataFrame, wanted: list[str], mod_name: str, month_label: str) -> pl.DataFrame:
    missing = [c for c in wanted if c not in df.columns]
    if missing:
        raise KeyError(f"[{month_label}] Columnas faltantes en {mod_name}: {missing}")
    return df.select(wanted)


def process_month(month_dir: Path) -> tuple[pl.DataFrame, dict]:
    month_label = month_dir.name
    mod_files = find_module_files(month_dir)

    cg_raw, meta_cg = load_csv(mod_files["cg"])
    ft_raw, meta_ft = load_csv(mod_files["ft"])
    oc_raw, meta_oc = load_csv(mod_files["oc"])
    no_raw, meta_no = load_csv(mod_files["no"])

    cg = standardize_keys(cg_raw)
    ft = standardize_keys(ft_raw)
    oc = standardize_keys(oc_raw)
    no = standardize_keys(no_raw)

    validate_module_integrity(cg, ft, oc, no, month_label)

    # Registrar dtypes crudos de columnas mapeadas y valores categóricos antes de limpiar
    mapped_dtypes: dict[str, str] = {}
    for cols, meta in ((CG_COLS, meta_cg), (FT_COLS, meta_ft), (OC_COLS, meta_oc), (NO_COLS, meta_no)):
        for c in cols:
            if c in meta["raw_dtypes"]:
                mapped_dtypes[c] = meta["raw_dtypes"][c]

    p7250_nsni_count = int((no["P7250"] >= 998).sum()) if "P7250" in no.columns else 0

    cg_s = select_available(cg, CG_COLS, "cg", month_label)
    ft_s = select_available(ft, FT_COLS, "ft", month_label)
    oc_s = select_available(oc, OC_COLS, "oc", month_label)
    no_s = select_available(no, NO_COLS, "no", month_label)

    joined = (
        cg_s.join(ft_s, on=JOIN_KEYS, how="left")
        .join(oc_s, on=JOIN_KEYS, how="left")
        .join(no_s, on=JOIN_KEYS, how="left")
        .with_columns(pl.lit(month_label).alias("PERIODO_MES"))
    )

    cat_domains: dict[str, set] = {}
    for c in AUDIT_CATEGORICAL_COLS:
        if c in joined.columns:
            cat_domains[c] = set(joined[c].drop_nulls().unique().to_list())

    cleaned = apply_cleaning_and_flags(joined)

    # Validación de identidades contables del mes
    overlap = int(((cleaned["OCI"] == 1) & (cleaned["DSI"] == 1)).sum())
    bad_ft = int(((cleaned["OCI"] + cleaned["DSI"]) != cleaned["FT"]).sum())
    bad_pet = int(((cleaned["FT"] + cleaned["FFT"]) != cleaned["PET"]).sum())
    null_inf = int(cleaned.filter(pl.col("OCI") == 1)["informal_dane_proxy"].null_count())
    null_ops = int(cleaned.filter(pl.col("OCI") == 1)["es_ops_independiente"].null_count())

    if overlap != 0 or bad_ft != 0 or bad_pet != 0 or null_inf != 0 or null_ops != 0:
        raise AssertionError(
            f"[{month_label}] Fallo de integridad: overlap={overlap}, "
            f"bad_ft={bad_ft}, bad_pet={bad_pet}, null_inf={null_inf}, null_ops={null_ops}"
        )

    stats = {
        "month": month_label,
        "rows": cleaned.height,
        "encodings": {
            "cg": meta_cg["encoding"],
            "ft": meta_ft["encoding"],
            "oc": meta_oc["encoding"],
            "no": meta_no["encoding"],
        },
        "seps": {
            "cg": meta_cg["sep"],
            "ft": meta_ft["sep"],
            "oc": meta_oc["sep"],
            "no": meta_no["sep"],
        },
        "case_renames": {
            "cg": {k: v for k, v in meta_cg["case_renames"].items() if v in CG_COLS},
            "ft": {k: v for k, v in meta_ft["case_renames"].items() if v in FT_COLS},
            "oc": {k: v for k, v in meta_oc["case_renames"].items() if v in OC_COLS},
            "no": {k: v for k, v in meta_no["case_renames"].items() if v in NO_COLS},
        },
        "mapped_dtypes": mapped_dtypes,
        "cat_domains": cat_domains,
        "p7250_ge_998_cleaned": p7250_nsni_count,
        "PT": float(cleaned.filter(pl.col("PT") == 1)["FEX_C18"].sum()),
        "PET": float(cleaned.filter(pl.col("PET") == 1)["FEX_C18"].sum()),
        "FT": float(cleaned.filter(pl.col("FT") == 1)["FEX_C18"].sum()),
        "OCI": float(cleaned.filter(pl.col("OCI") == 1)["FEX_C18"].sum()),
        "DSI": float(cleaned.filter(pl.col("DSI") == 1)["FEX_C18"].sum()),
    }
    return cleaned, stats


def audit_cross_month_schema(all_stats: list[dict]) -> None:
    """Compara nombres/casing, tipos crudos, codificación, delimitador y dominios contra el mes base."""
    ref = all_stats[-1]
    ref_month = ref["month"]
    print("\n" + "=" * 96)
    print(f"AUDITORÍA DE CONSISTENCIA DE ESQUEMA ENTRE MESES (referencia: {ref_month})")
    print("=" * 96)

    dtype_diffs: list[str] = []
    enc_diffs: list[str] = []
    sep_diffs: list[str] = []
    case_diffs: list[str] = []
    domain_diffs: list[str] = []

    for st in all_stats:
        m = st["month"]
        if st["encodings"] != ref["encodings"]:
            enc_diffs.append(f"  [{m}] codificaciones={st['encodings']} vs ref={ref['encodings']}")
        if st["seps"] != ref["seps"]:
            sep_diffs.append(f"  [{m}] delimitadores={st['seps']} vs ref={ref['seps']}")
        for mod, ren in st["case_renames"].items():
            if ren:
                case_diffs.append(f"  [{m}][{mod}] renombrado casing: {ren}")
        for col, dt in st["mapped_dtypes"].items():
            ref_dt = ref["mapped_dtypes"].get(col)
            if dt != ref_dt:
                dtype_diffs.append(f"  [{m}] {col}: {dt} (ref {ref_month}: {ref_dt})")
        for col, vals in st["cat_domains"].items():
            ref_vals = ref["cat_domains"].get(col, set())
            extra = sorted(vals - ref_vals)
            if extra:
                domain_diffs.append(f"  [{m}] {col}: valores nuevos no vistos en {ref_month}: {extra}")

    print(f"  Variaciones de codificación: {len(enc_diffs)}")
    for line in enc_diffs:
        print(line)
    print(f"  Variaciones de delimitador:  {len(sep_diffs)}")
    for line in sep_diffs:
        print(line)
    print(f"  Variaciones de casing col.:  {len(case_diffs)}")
    for line in case_diffs:
        print(line)
    print(f"  Variaciones de dtype crudo:  {len(dtype_diffs)}")
    for line in dtype_diffs:
        print(line)
    print(f"  Códigos categóricos nuevos:  {len(domain_diffs)}")
    for line in domain_diffs:
        print(line)


def discover_month_dirs(
    raw_root: Path,
    months: list[str] | None,
    year_prefix: str = "2025",
) -> list[Path]:
    if months:
        dirs = [raw_root / m for m in months]
        missing = [str(d) for d in dirs if not d.is_dir()]
        if missing:
            raise FileNotFoundError(f"Carpetas mensuales no encontradas: {missing}")
        return sorted(dirs, key=lambda p: p.name)

    pattern = re.compile(rf"^{re.escape(year_prefix)}_\d{{2}}$")
    dirs = sorted(
        (p for p in raw_root.iterdir() if p.is_dir() and pattern.match(p.name)),
        key=lambda p: p.name,
    )
    if not dirs:
        raise FileNotFoundError(f"No se encontraron carpetas {year_prefix}_MM en {raw_root}")
    return dirs


def build_parquet(
    raw_root: Path = DEFAULT_RAW_ROOT,
    months: list[str] | None = None,
    output_path: Path | None = None,
    year_prefix: str = "2025",
) -> pl.DataFrame:
    month_dirs = discover_month_dirs(raw_root, months, year_prefix=year_prefix)

    if output_path is None:
        if len(month_dirs) == 12 and year_prefix == "2025":
            output_path = DEFAULT_ANNUAL_OUTPUT
        elif [d.name for d in month_dirs] == ["2025_10", "2025_11", "2025_12"]:
            output_path = DEFAULT_Q4_OUTPUT
        else:
            output_path = ROOT / "data" / "processed" / f"geih_{year_prefix}_{len(month_dirs)}m.parquet"

    frames: list[pl.DataFrame] = []
    all_stats: list[dict] = []
    print("=" * 96)
    print(f"ETL GEIH DANE -> PARQUET CONSOLIDADO ({len(month_dirs)} meses)")
    print("=" * 96)
    for mdir in month_dirs:
        df_m, st = process_month(mdir)
        frames.append(df_m)
        all_stats.append(st)
        print(
            f"  [{st['month']}] filas={st['rows']:,} | P7250>=998={st['p7250_ge_998_cleaned']:>2d} | "
            f"PT={st['PT']:>10,.0f} | FT={st['FT']:>10,.0f} | OCI={st['OCI']:>10,.0f} | DSI={st['DSI']:>9,.0f}"
        )

    audit_cross_month_schema(all_stats)

    combined = pl.concat(frames, how="vertical_relaxed")

    # Unicidad global de llave (MES, DIRECTORIO, SECUENCIA_P, ORDEN)
    n_unique = combined.select(JOIN_KEYS).unique().height
    if n_unique != combined.height:
        raise ValueError(
            f"Llaves duplicadas al concatenar meses: {combined.height} filas vs {n_unique} únicas"
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    combined.write_parquet(output_path, compression="zstd")
    size_mb = output_path.stat().st_size / (1024 * 1024)
    print("-" * 96)
    print(
        f"Exportado: {output_path} ({combined.height:,} filas x {combined.width} cols, "
        f"{size_mb:.2f} MB)"
    )
    return combined


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Construye Parquet consolidado de la GEIH DANE.")
    parser.add_argument("--raw-root", type=Path, default=DEFAULT_RAW_ROOT)
    parser.add_argument(
        "--months",
        nargs="*",
        default=None,
        help="Lista opcional de carpetas YYYY_MM (por defecto procesa todos los 2025_*).",
    )
    parser.add_argument("--year", type=str, default="2025")
    parser.add_argument("--output", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    build_parquet(
        raw_root=args.raw_root,
        months=args.months,
        output_path=args.output,
        year_prefix=args.year,
    )


if __name__ == "__main__":
    main()
