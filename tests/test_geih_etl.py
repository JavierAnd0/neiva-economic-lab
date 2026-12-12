"""Pruebas unitarias y de integridad multi-mes del ETL GEIH (Q4 y Anual 2025).

Verifica:
1. Integridad sobre `data/processed/geih_2025_trim_oct_dic.parquet` (intacto):
   - Presencia de los 3 meses ("10", "11", "12").
   - Unicidad exacta de llaves, 0 solapamientos e identidades contables por mes.
2. Integridad multi-mes sobre `data/processed/geih_2025_anual.parquet` (12 meses):
   - Presencia exacta de los 12 meses ("01".."12").
   - Unicidad global de llaves (MES, DIRECTORIO, SECUENCIA_P, ORDEN).
   - Cero solapamientos OCI ∩ DSI en cada mes.
   - Identidades exactas OCI + DSI == FT y FT + FFT == PET en CADA UNO de los 12 meses.
   - Limpieza de P7250 >= 998, manejo de INGLABO en P6430 == 6 y consistencia
     de informal_ss, informal_dane_proxy y es_ops_independiente.
   - Consistencia de conteo de filas de Q4 entre la base anual y el parquet trimestral.
3. Pruebas sintéticas unitarias sobre `apply_cleaning_and_flags()`:
   - Recodificación de P7250 == 998 y 999 a nulo preservando valores válidos.
   - Marcado explícito de INGLABO en P6430 == 6 como `sin_remuneracion`.
   - Lógica de informal_ss, informal_dane_proxy y es_ops_independiente.
"""

from __future__ import annotations

import unittest
from pathlib import Path

import polars as pl

from src.etl.build_geih_parquet import JOIN_KEYS, apply_cleaning_and_flags

ROOT = Path(__file__).resolve().parents[1]
Q4_PARQUET_PATH = ROOT / "data" / "processed" / "geih_2025_trim_oct_dic.parquet"
ANNUAL_PARQUET_PATH = ROOT / "data" / "processed" / "geih_2025_anual.parquet"
PARQUET_2026_9M_PATH = ROOT / "data" / "processed" / "geih_2026_9m.parquet"
ALL_12_MONTHS = [f"{m:02d}" for m in range(1, 13)]
MONTHS_2026_9M = [f"{m:02d}" for m in range(1, 10)]


class TestGeihParquetIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not Q4_PARQUET_PATH.exists():
            raise FileNotFoundError(f"Parquet Q4 no encontrado para pruebas: {Q4_PARQUET_PATH}")
        cls.df = pl.read_parquet(Q4_PARQUET_PATH)

    def test_three_months_present(self) -> None:
        months = sorted(self.df["MES"].unique().to_list())
        self.assertEqual(months, ["10", "11", "12"])

    def test_key_uniqueness(self) -> None:
        n_unique = self.df.select(JOIN_KEYS).unique().height
        self.assertEqual(n_unique, self.df.height)

    def test_zero_overlap_oci_dsi(self) -> None:
        overlap = int(((self.df["OCI"] == 1) & (self.df["DSI"] == 1)).sum())
        self.assertEqual(overlap, 0)

    def test_labor_force_identities_by_month(self) -> None:
        for mes in ("10", "11", "12"):
            sub = self.df.filter(pl.col("MES") == mes)
            bad_ft = int(((sub["OCI"] + sub["DSI"]) != sub["FT"]).sum())
            bad_pet = int(((sub["FT"] + sub["FFT"]) != sub["PET"]).sum())
            self.assertEqual(bad_ft, 0, f"Fallo OCI + DSI == FT en mes {mes}")
            self.assertEqual(bad_pet, 0, f"Fallo FT + FFT == PET en mes {mes}")

    def test_p7250_nsni_cleaned(self) -> None:
        ge_998 = int((self.df["P7250"] >= 998).fill_null(False).sum())
        self.assertEqual(ge_998, 0)

    def test_inglabo_unpaid_family_workers(self) -> None:
        unpaid = self.df.filter((pl.col("OCI") == 1) & (pl.col("P6430") == 6))
        self.assertGreater(unpaid.height, 0)
        self.assertEqual(unpaid["INGLABO"].null_count(), unpaid.height)
        self.assertEqual(unpaid["inglabo_estado"].unique().to_list(), ["sin_remuneracion"])
        self.assertEqual(unpaid["informal_dane_proxy"].unique().to_list(), [True])

    def test_informality_flags_non_null_on_oci_and_null_otherwise(self) -> None:
        oci = self.df.filter(pl.col("OCI") == 1)
        non_oci = self.df.filter(pl.col("OCI") == 0)
        self.assertEqual(oci["informal_ss"].null_count(), 0)
        self.assertEqual(oci["informal_dane_proxy"].null_count(), 0)
        self.assertEqual(non_oci["informal_ss"].null_count(), non_oci.height)
        self.assertEqual(non_oci["informal_dane_proxy"].null_count(), non_oci.height)


class TestGeihAnnualParquetIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not ANNUAL_PARQUET_PATH.exists():
            raise FileNotFoundError(f"Parquet anual no encontrado: {ANNUAL_PARQUET_PATH}")
        cls.df = pl.read_parquet(ANNUAL_PARQUET_PATH)

    def test_all_twelve_months_present(self) -> None:
        months = sorted(self.df["MES"].unique().to_list())
        self.assertEqual(months, ALL_12_MONTHS)

    def test_global_key_uniqueness(self) -> None:
        n_unique = self.df.select(JOIN_KEYS).unique().height
        self.assertEqual(n_unique, self.df.height)

    def test_zero_overlap_and_exact_identities_each_month(self) -> None:
        for mes in ALL_12_MONTHS:
            sub = self.df.filter(pl.col("MES") == mes)
            self.assertGreater(sub.height, 50000, f"Conteo anormalmente bajo en mes {mes}")
            overlap = int(((sub["OCI"] == 1) & (sub["DSI"] == 1)).sum())
            bad_ft = int(((sub["OCI"] + sub["DSI"]) != sub["FT"]).sum())
            bad_pet = int(((sub["FT"] + sub["FFT"]) != sub["PET"]).sum())
            self.assertEqual(overlap, 0, f"Solapamiento OCI/DSI en mes {mes}")
            self.assertEqual(bad_ft, 0, f"Fallo OCI + DSI == FT en mes {mes}")
            self.assertEqual(bad_pet, 0, f"Fallo FT + FFT == PET en mes {mes}")

    def test_p7250_nsni_cleaned_all_year(self) -> None:
        ge_998 = int((self.df["P7250"] >= 998).fill_null(False).sum())
        self.assertEqual(ge_998, 0)

    def test_inglabo_unpaid_family_workers_all_year(self) -> None:
        unpaid = self.df.filter((pl.col("OCI") == 1) & (pl.col("P6430") == 6))
        self.assertGreater(unpaid.height, 0)
        self.assertEqual(unpaid["INGLABO"].null_count(), unpaid.height)
        self.assertEqual(unpaid["inglabo_estado"].unique().to_list(), ["sin_remuneracion"])
        self.assertEqual(unpaid["informal_dane_proxy"].unique().to_list(), [True])

    def test_flags_and_ops_non_null_on_oci_and_null_otherwise(self) -> None:
        oci = self.df.filter(pl.col("OCI") == 1)
        non_oci = self.df.filter(pl.col("OCI") == 0)
        for col in ("informal_ss", "informal_dane_proxy", "es_ops_independiente"):
            self.assertEqual(oci[col].null_count(), 0, f"Nulos inesperados en {col} para OCI==1")
            self.assertEqual(non_oci[col].null_count(), non_oci.height, f"No nulos en {col} para OCI==0")

    def test_q4_parquet_preserved_and_matches_annual_q4_rows(self) -> None:
        df_q4 = pl.read_parquet(Q4_PARQUET_PATH)
        annual_q4 = self.df.filter(pl.col("MES").is_in(["10", "11", "12"]))
        self.assertEqual(df_q4.height, annual_q4.height)


class TestGeih2026ParquetIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not PARQUET_2026_9M_PATH.exists():
            raise FileNotFoundError(f"Parquet 2026 (9m) no encontrado: {PARQUET_2026_9M_PATH}")
        cls.df = pl.read_parquet(PARQUET_2026_9M_PATH)

    def test_nine_consecutive_months_present(self) -> None:
        months = sorted(self.df["MES"].unique().to_list())
        self.assertEqual(months, MONTHS_2026_9M)

    def test_global_key_uniqueness_2026(self) -> None:
        n_unique = self.df.select(JOIN_KEYS).unique().height
        self.assertEqual(n_unique, self.df.height)

    def test_zero_overlap_and_exact_identities_each_month_2026(self) -> None:
        for mes in MONTHS_2026_9M:
            sub = self.df.filter(pl.col("MES") == mes)
            self.assertGreater(sub.height, 50000, f"Conteo anormalmente bajo en 2026_{mes}")
            overlap = int(((sub["OCI"] == 1) & (sub["DSI"] == 1)).sum())
            bad_ft = int(((sub["OCI"] + sub["DSI"]) != sub["FT"]).sum())
            bad_pet = int(((sub["FT"] + sub["FFT"]) != sub["PET"]).sum())
            self.assertEqual(overlap, 0, f"Solapamiento OCI/DSI en 2026_{mes}")
            self.assertEqual(bad_ft, 0, f"Fallo OCI + DSI == FT en 2026_{mes}")
            self.assertEqual(bad_pet, 0, f"Fallo FT + FFT == PET en 2026_{mes}")

    def test_p7250_nsni_cleaned_2026(self) -> None:
        ge_998 = int((self.df["P7250"] >= 998).fill_null(False).sum())
        self.assertEqual(ge_998, 0)

    def test_inglabo_unpaid_family_workers_2026(self) -> None:
        unpaid = self.df.filter((pl.col("OCI") == 1) & (pl.col("P6430") == 6))
        self.assertGreater(unpaid.height, 0)
        self.assertEqual(unpaid["INGLABO"].null_count(), unpaid.height)
        self.assertEqual(unpaid["inglabo_estado"].unique().to_list(), ["sin_remuneracion"])
        self.assertEqual(unpaid["informal_dane_proxy"].unique().to_list(), [True])

    def test_flags_and_ops_non_null_on_oci_and_null_otherwise_2026(self) -> None:
        oci = self.df.filter(pl.col("OCI") == 1)
        non_oci = self.df.filter(pl.col("OCI") == 0)
        for col in ("informal_ss", "informal_dane_proxy", "es_ops_independiente"):
            self.assertEqual(oci[col].null_count(), 0, f"Nulos inesperados en {col} para OCI==1")
            self.assertEqual(non_oci[col].null_count(), non_oci.height, f"No nulos en {col} para OCI==0")

    def test_schema_parity_with_2025_annual(self) -> None:
        schema_2025 = pl.read_parquet_schema(ANNUAL_PARQUET_PATH)
        schema_2026 = pl.read_parquet_schema(PARQUET_2026_9M_PATH)
        self.assertEqual(schema_2026, schema_2025)


class TestGeihCleaningRulesUnit(unittest.TestCase):
    def _base_row(self, **overrides: object) -> dict[str, object]:
        row: dict[str, object] = {
            "PT": 1,
            "PET": 1,
            "FT": 1,
            "FFT": 0,
            "OCI": 1,
            "DSI": 0,
            "P6090": 1,
            "P6100": 1,
            "P6110": 1,
            "P6920": 1,
            "P6430": 1,
            "P6765": None,
            "P3065": None,
            "P3066": None,
            "P3067": None,
            "P6775": None,
            "P3068": None,
            "P7250": None,
            "P7430": None,
            "P7350": None,
            "INGLABO": 1500000.0,
        }
        row.update(overrides)
        return row

    def test_p7250_998_and_999_recoded_to_null(self) -> None:
        df = pl.DataFrame(
            [
                self._base_row(OCI=0, DSI=1, P7250=998, P7430=1, INGLABO=None),
                self._base_row(OCI=0, DSI=1, P7250=999, P7430=2, INGLABO=None),
                self._base_row(OCI=0, DSI=1, P7250=12, P7430=1, INGLABO=None),
            ]
        )
        out = apply_cleaning_and_flags(df)
        self.assertEqual(out["P7250"].to_list(), [None, None, 12])
        self.assertEqual(out["cesante_aspirante"].to_list(), ["cesante", "aspirante", "cesante"])

    def test_inglabo_p6430_6_forced_null_and_marked_sin_remuneracion(self) -> None:
        df = pl.DataFrame(
            [
                self._base_row(P6430=6, INGLABO=0.0),
                self._base_row(P6430=4, INGLABO=0.0),
                self._base_row(P6430=5, INGLABO=None),
                self._base_row(P6430=1, INGLABO=2000000.0),
            ]
        )
        out = apply_cleaning_and_flags(df)
        self.assertEqual(
            out["inglabo_estado"].to_list(),
            ["sin_remuneracion", "cero", "no_respuesta", "positivo"],
        )
        self.assertIsNone(out["INGLABO"][0])
        self.assertTrue(out["informal_dane_proxy"][0])

    def test_informality_flags_subsidized_null_p6110_and_independents(self) -> None:
        df = pl.DataFrame(
            [
                # 0: Asalariado formal (salud cotizante + pensión)
                self._base_row(P6430=1, P6090=1, P6100=1, P6110=1, P6920=1),
                # 1: Asalariado régimen subsidiado (P6110 es null) -> informal (NO null)
                self._base_row(P6430=1, P6090=1, P6100=3, P6110=None, P6920=2),
                # 2: Independiente con registro mercantil (P3065=1) aunque no cotiza SS
                self._base_row(P6430=4, P6090=1, P6100=3, P6110=None, P6920=2, P3065=1),
                # 3: Independiente con negocio y contabilidad (P6775=1)
                self._base_row(P6430=5, P6090=2, P6100=None, P6110=None, P6920=2, P6775=1),
                # 4: Independiente sin registro ni contabilidad -> informal en ambas
                self._base_row(P6430=4, P6090=1, P6100=3, P6110=None, P6920=2, P3065=2, P3066=2),
            ]
        )
        out = apply_cleaning_and_flags(df)
        self.assertEqual(out["informal_ss"].to_list(), [False, True, True, True, True])
        self.assertEqual(out["informal_dane_proxy"].to_list(), [False, True, False, False, True])

    def test_es_ops_independiente_flag(self) -> None:
        df = pl.DataFrame(
            [
                # 0: Cuenta propia por honorarios/OPS -> True
                self._base_row(OCI=1, P6430=4, P6765=1),
                # 1: Cuenta propia en su oficio -> False
                self._base_row(OCI=1, P6430=4, P6765=6),
                # 2: Patrón/empleador con P6765=1 -> False (no es cuenta propia)
                self._base_row(OCI=1, P6430=5, P6765=1),
                # 3: No ocupado -> None
                self._base_row(OCI=0, DSI=1, P6430=None, P6765=None, INGLABO=None),
            ]
        )
        out = apply_cleaning_and_flags(df)
        self.assertEqual(out["es_ops_independiente"].to_list(), [True, False, False, None])


if __name__ == "__main__":
    unittest.main()
