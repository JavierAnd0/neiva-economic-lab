"""Pruebas de consistencia econométrica de la auditoría profunda SMMLV 2026.

Verifica las identidades matemáticas y cobertura de los 4 controles en
`src/models/audit_smmlv_2026_deep.py` sobre la ventana de 9 meses (Ene–Sep):
1. Control 1: Partición exacta Público/Educ/Salud/OPS + Privado no-OPS == Total OCI
   en 2025 y 2026, e identidad exacta de la descomposición de Kitagawa.
2. Control 2: Convergencia sin NaN de las regresiones cuantílicas (p50) y fórmula
   exacta `(exp(beta) - 1) * 100`.
3. Control 3: Cobertura completa de las 6 ciudades (Neiva + 5 pares) con EE > 0 y
   p-valores válidos en [0, 1].
4. Control 4: Partición exacta de conteos `Jóvenes (15-24) + No jóvenes (25+) == Total`
   en `Mujer × Técnica/Tecnológica`, MDE > 0 e IC 95% coherente.
"""

from __future__ import annotations

import math
import unittest

from src.models.audit_smmlv_2026_deep import run_full_audit


class TestAuditSmmlv2026Deep(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        # Bootstrap reducido (B=40/60) para mantener la suite rápida (<5s) sin perder validación matemática
        cls.audit = run_full_audit(n_boot_qr=40, n_boot_med=60)

    def test_control1_partition_and_kitagawa_identity(self) -> None:
        c1 = self.audit["control1"]
        tot = c1["total"]
        pub = c1["publico_ops"]
        prv = c1["privado_no_ops"]

        # Partición exacta de conteos y población expandida
        self.assertEqual(pub["n25"] + prv["n25"], tot["n25"])
        self.assertEqual(pub["n26"] + prv["n26"], tot["n26"])
        self.assertAlmostEqual(pub["oci25"] + prv["oci25"], tot["oci25"], places=4)
        self.assertAlmostEqual(pub["oci26"] + prv["oci26"], tot["oci26"], places=4)
        self.assertAlmostEqual(pub["sh25"] + prv["sh25"], 100.0, places=6)
        self.assertAlmostEqual(pub["sh26"] + prv["sh26"], 100.0, places=6)

        # Identidad exacta de Kitagawa para DANE Proxy y SS
        for key in ("kitagawa_dane", "kitagawa_ss"):
            k = c1[key]
            self.assertAlmostEqual(k["sum_check_pp"], k["total_diff_pp"], places=6)
            self.assertAlmostEqual(
                k["intra_priv_pp"] + k["intra_pub_pp"] + k["recomb_pp"],
                k["total_diff_pp"],
                places=6,
            )

    def test_control2_quantreg_exact_pct_formula_and_no_nan(self) -> None:
        c2 = self.audit["control2"]
        self.assertEqual(len(c2["qr_models"]), 5)
        for m in c2["qr_models"]:
            self.assertFalse(math.isnan(m["beta"]))
            self.assertFalse(math.isnan(m["se"]))
            self.assertGreater(m["se"], 0.0)
            self.assertTrue(0.0 <= m["p_val"] <= 1.0)
            expected_pct = 100.0 * (math.exp(m["beta"]) - 1.0)
            self.assertAlmostEqual(m["pct_effect"], expected_pct, places=6)
            self.assertLessEqual(m["pct_ci_low"], m["pct_ci_high"])

    def test_control3_six_cities_complete_and_valid_inference(self) -> None:
        c3 = self.audit["control3"]
        areas = [r["area"] for r in c3]
        self.assertEqual(areas, ["41", "73", "63", "19", "50", "20"])
        for r in c3:
            for rate_key in ("td", "tgp", "to", "inf_dane", "ops", "inf_lt095"):
                d = r[rate_key]
                self.assertFalse(math.isnan(d["diff_pp"]))
                self.assertGreater(d["se_diff"], 0.0)
                self.assertTrue(0.0 <= d["p_val"] <= 1.0)
            for wage_key in ("wage_asal_formal", "wage_asal_informal", "wage_indep_informal"):
                w = r[wage_key]
                self.assertFalse(math.isnan(w["dpct"]))
                self.assertGreaterEqual(w["se_dpct"], 0.0)
                self.assertTrue(0.0 <= w["p_val"] <= 1.0)

    def test_control4_mujer_tecnica_partition_and_power_bounds(self) -> None:
        c4 = self.audit["control4"]
        self.assertEqual(len(c4), 3)
        tot, jov, n25 = c4[0], c4[1], c4[2]

        # Partición exacta Jóvenes (15-24) + No jóvenes (25+) == Total
        self.assertEqual(jov["n_ft_25"] + n25["n_ft_25"], tot["n_ft_25"])
        self.assertEqual(jov["n_ft_26"] + n25["n_ft_26"], tot["n_ft_26"])
        self.assertEqual(jov["n_dsi_25"] + n25["n_dsi_25"], tot["n_dsi_25"])
        self.assertEqual(jov["n_dsi_26"] + n25["n_dsi_26"], tot["n_dsi_26"])
        self.assertEqual(jov["n_oci_25"] + n25["n_oci_25"], tot["n_oci_25"])
        self.assertEqual(jov["n_oci_26"] + n25["n_oci_26"], tot["n_oci_26"])

        for row in c4:
            self.assertGreater(row["td_mde80"], 0.0)
            self.assertGreater(row["inf_dane_mde80"], 0.0)
            self.assertLess(row["td"]["ci_low"], row["td"]["diff_pp"])
            self.assertLess(row["td"]["diff_pp"], row["td"]["ci_high"])
            self.assertTrue(0.0 <= row["td"]["p_val"] <= 1.0)
            self.assertTrue(0.0 <= row["inf_dane"]["p_val"] <= 1.0)


if __name__ == "__main__":
    unittest.main()
