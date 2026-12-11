"""Extractor reutilizable de archivos ZIP mensuales de la GEIH (DANE ANDA).

Usa exclusivamente `zipfile` de Python (sin `unzip` de macOS) para:
- Inferir automáticamente la carpeta destino `data/raw/geih/YYYY_MM/` a partir
  del nombre del archivo ZIP (ej. `Enero 2025.zip` -> `2025_01`).
- Extraer únicamente los archivos `.CSV` / `.csv` (ignorando `__MACOSX/` y
  otros formatos como `.sav` o `.dta`), aplanando subcarpetas internas.
- Preservar los bytes originales exactos y las tildes UTF-8 en los nombres de
  archivo (corrigiendo cabeceras CP437/CP850/CP1252 cuando el ZIP fue creado
  en Windows sin bandera UTF-8).
"""

from __future__ import annotations

import argparse
import re
import unicodedata
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE_DIR = ROOT / "data" / "raw" / "geih_zips"
DEFAULT_DEST_ROOT = ROOT / "data" / "raw" / "geih"

SPANISH_MONTHS = {
    "enero": "01",
    "febrero": "02",
    "marzo": "03",
    "abril": "04",
    "mayo": "05",
    "junio": "06",
    "julio": "07",
    "agosto": "08",
    "septiembre": "09",
    "setiembre": "09",
    "octubre": "10",
    "noviembre": "11",
    "diciembre": "12",
}

CORE_MODULES = {
    "cg": "caracteristicas generales",
    "ft": "fuerza de trabajo",
    "oc": "ocupados",
    "no": "no ocupados",
}


def normalize_ascii(text: str) -> str:
    cleaned = text.replace("\xa0", " ")
    nfkd = unicodedata.normalize("NFKD", cleaned)
    ascii_only = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", ascii_only).strip().lower()


def infer_year_month(zip_path: Path) -> str:
    norm = normalize_ascii(zip_path.stem)
    year_match = re.search(r"\b(20\d{2})\b", norm)
    if not year_match:
        raise ValueError(f"No se pudo inferir el año en: {zip_path.name}")
    year = year_match.group(1)

    for month_name, month_num in SPANISH_MONTHS.items():
        if re.search(rf"\b{month_name}\b", norm):
            return f"{year}_{month_num}"

    # Fallback: formato numérico YYYY_MM o YYYY-MM
    num_match = re.search(r"\b(20\d{2})[_-](0[1-9]|1[0-2])\b", norm)
    if num_match:
        return f"{num_match.group(1)}_{num_match.group(2)}"

    raise ValueError(f"No se pudo inferir el mes en: {zip_path.name}")


def decode_zip_member_name(info: zipfile.ZipInfo) -> str:
    """Preserva tildes UTF-8 limpias en nombres de archivos dentro del ZIP."""
    raw_name = info.filename
    if info.flag_bits & 0x800:
        # Bandera UTF-8 activa según especificación ZIP
        return unicodedata.normalize("NFC", raw_name)

    # Si no tiene bandera UTF-8, zipfile decodificó los bytes como cp437
    try:
        raw_bytes = raw_name.encode("cp437")
    except UnicodeEncodeError:
        return unicodedata.normalize("NFC", raw_name)

    for enc in ("utf-8", "cp850", "cp1252"):
        try:
            decoded = raw_bytes.decode(enc)
            return unicodedata.normalize("NFC", decoded)
        except UnicodeDecodeError:
            continue
    return unicodedata.normalize("NFC", raw_name)


def extract_zip(zip_path: Path, dest_root: Path, overwrite: bool = False) -> dict:
    ym = infer_year_month(zip_path)
    out_dir = dest_root / ym
    out_dir.mkdir(parents=True, exist_ok=True)

    extracted = 0
    skipped = 0
    total_bytes = 0
    csv_names: list[str] = []

    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            decoded_path = decode_zip_member_name(info)
            if decoded_path.startswith("__MACOSX/") or "/__MACOSX/" in decoded_path:
                continue
            fname = Path(decoded_path).name
            if not fname or fname.startswith("._") or not fname.lower().endswith(".csv"):
                continue

            target = out_dir / fname
            data = zf.read(info)
            total_bytes += len(data)
            csv_names.append(fname)

            if target.exists() and not overwrite:
                skipped += 1
            else:
                target.write_bytes(data)
                extracted += 1

    norm_names = [normalize_ascii(n) for n in csv_names]
    found_core = [
        k for k, needle in CORE_MODULES.items() if any(n.startswith(needle) for n in norm_names)
    ]

    return {
        "ym": ym,
        "zip_name": zip_path.name,
        "out_dir": str(out_dir),
        "total_csv": len(csv_names),
        "extracted": extracted,
        "skipped": skipped,
        "mb": total_bytes / (1024 * 1024),
        "core_ok": len(found_core) == len(CORE_MODULES),
        "core_found": found_core,
        "csv_names": sorted(csv_names),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extrae CSVs mensuales GEIH desde archivos ZIP usando zipfile."
    )
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=DEFAULT_SOURCE_DIR,
        help="Directorio con archivos .zip (usado si no se pasa --zips).",
    )
    parser.add_argument(
        "--zips",
        nargs="*",
        type=Path,
        default=None,
        help="Rutas explícitas a archivos .zip mensuales.",
    )
    parser.add_argument(
        "--dest-root",
        type=Path,
        default=DEFAULT_DEST_ROOT,
        help="Carpeta raíz destino (crea subcarpetas YYYY_MM).",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Sobrescribir CSVs existentes.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.zips:
        zip_paths = [p for p in args.zips]
    else:
        if not args.source_dir.is_dir():
            raise FileNotFoundError(f"No existe el directorio fuente: {args.source_dir}")
        zip_paths = sorted(args.source_dir.glob("*.zip"))

    if not zip_paths:
        raise FileNotFoundError("No se encontraron archivos .zip para extraer.")

    results = [extract_zip(zp, args.dest_root, overwrite=args.overwrite) for zp in zip_paths]
    results.sort(key=lambda r: r["ym"])

    print("=" * 98)
    print("EXTRACCIÓN DE MICRODATOS GEIH (zipfile Python — bytes originales + UTF-8)")
    print("=" * 98)
    print(
        f"{'Periodo':<9} {'Archivo ZIP':<24} {'CSVs':>5} {'Nuevos':>7} {'Omit.':>6} "
        f"{'MB':>7} {'Core4':>6}  Carpeta destino"
    )
    print("-" * 98)
    for r in results:
        core_flag = "OK" if r["core_ok"] else f"FALTA({r['core_found']})"
        print(
            f"{r['ym']:<9} {r['zip_name']:<24} {r['total_csv']:>5d} {r['extracted']:>7d} "
            f"{r['skipped']:>6d} {r['mb']:>7.2f} {core_flag:>6}  {r['out_dir']}"
        )
    print("-" * 98)
    print(f"Total ZIPs procesados: {len(results)} | Total MB CSV: {sum(r['mb'] for r in results):.2f} MB")


if __name__ == "__main__":
    main()
