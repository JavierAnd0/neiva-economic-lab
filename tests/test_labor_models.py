"""Pruebas unitarias econométricas y de integridad del Oráculo Laboral (Hito 4).

Verifica:
1. Propiedades matemáticas de `src/models/survey_econometrics.py`:
   - Invariancia a escala de pesos en `fit_survey_logit` (coeficientes y EE Binder).
   - `predict_logit_with_ci` garantiza 0 < ci_low < prob < ci_high < 1.
   - `fit_survey_quantreg` + `predict_quantreg_cop` garantiza ordenamiento p25 <= p50 <= p75.
2. Integridad del artefacto precalculado `data/processed/oraculo_laboral_neiva_2025.json`:
   - Exactamente 64 perfiles demográficos únicos (2 x 4 x 4 x 2).
   - Cero valores NaN, Inf o nulos en predicciones e IC 95%.
   - Invariantes probabilísticos y ordenamiento de cuantiles salariales en los 64 perfiles.
   - Calibración agregada en Neiva dentro de +-0.25 pp de las tasas oficiales anuales
     (TD = 9.16%, Informalidad DANE Proxy = 51.22%).
"""

from __future__ import annotations

import json
import math
import unittest
from pathlib import Path

import numpy as np

from src.models.survey_econometrics import (
    fit_survey_logit,
    fit_survey_quantreg,
    predict_logit_with_ci,
    predict_quantreg_cop,
)

ROOT = Path(__file__).resolve().parents[1]
JSON_PATH = ROOT / "data" / "processed" / "oraculo_laboral_neiva_2025.json"


class TestSurveyEconometricsMath(unittest.TestCase):
    def test_survey_logit_weight_scale_invariance(self) -> None:
        rng = np.random.default_rng(123)
        n = 400
        clusters = rng.integers(0, 100, size=n)
        X = np.column_stack([np.ones(n), rng.normal(size=(n, 2))])
        w = rng.uniform(50.0, 350.0, size=n)
        logits = -1.2 + 0.7 * X[:, 1] - 0.4 * X[:, 2]
        y = rng.binomial(1, 1.0 / (1.0 + np.exp(-logits)))

        m1 = fit_survey_logit(y, X, w, clusters, ["const", "x1", "x2"])
        m2 = fit_survey_logit(y, X, w * 100.0, clusters, ["const", "x1", "x2"])

        np.testing.assert_allclose(m1["params"], m2["params"], rtol=1e-7, atol=1e-8)
        np.testing.assert_allclose(m1["se"], m2["se"], rtol=1e-7, atol=1e-8)

        pred = predict_logit_with_ci(m1, X[:10])
        self.assertTrue(np.all(pred["ci_low"] > 0.0))
        self.assertTrue(np.all(pred["ci_low"] < pred["prob"]))
        self.assertTrue(np.all(pred["prob"] < pred["ci_high"]))
        self.assertTrue(np.all(pred["ci_high"] < 1.0))

    def test_survey_quantreg_ordering(self) -> None:
        rng = np.random.default_rng(456)
        n = 300
        clusters = rng.integers(0, 80, size=n)
        x1 = rng.binomial(1, 0.5, size=n).astype(np.float64)
        X = np.column_stack([np.ones(n), x1])
        w = rng.uniform(80.0, 300.0, size=n)
        y = 14.0 + 0.35 * x1 + rng.normal(scale=0.35, size=n)

        qr = fit_survey_quantreg(y, X, w, clusters, ["const", "x1"], n_boot=30, seed=42)
        pred = predict_quantreg_cop(qr, np.array([[1.0, 0.0], [1.0, 1.0]]))
        self.assertTrue(np.all(pred["p25"] <= pred["p50"]))
        self.assertTrue(np.all(pred["p50"] <= pred["p75"]))


class TestOraculoLaboralJsonIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not JSON_PATH.exists():
            raise FileNotFoundError(f"JSON del Oráculo Laboral no encontrado: {JSON_PATH}")
        cls.data = json.loads(JSON_PATH.read_text(encoding="utf-8"))

    def test_sixty_four_unique_profiles(self) -> None:
        profiles = self.data["profiles"]
        self.assertEqual(len(profiles), 64)
        keys = {
            (p["sexo"], p["grupo_edad"], p["nivel_edu"], p["jefe_hogar"])
            for p in profiles
        }
        self.assertEqual(len(keys), 64)

    def test_profile_probabilities_cis_and_quantile_ordering(self) -> None:
        numeric_fields = [
            "td_prob", "td_ci_low", "td_ci_high", "td_cve_pct",
            "inf_dane_prob", "inf_dane_ci_low", "inf_dane_ci_high",
            "inf_ss_prob", "inf_ss_ci_low", "inf_ss_ci_high",
            "ops_prob", "ops_ci_low", "ops_ci_high",
            "ing_p25", "ing_p50", "ing_p75", "ing_p50_ci_low", "ing_p50_ci_high",
        ]
        for p in self.data["profiles"]:
            for f in numeric_fields:
                val = p[f]
                self.assertIsNotNone(val, f"Nulo en campo {f} para {p}")
                self.assertTrue(math.isfinite(val), f"No finito en {f} para {p}")

            self.assertTrue(0.0 < p["td_ci_low"] < p["td_prob"] < p["td_ci_high"] < 1.0)
            self.assertTrue(0.0 < p["inf_dane_ci_low"] < p["inf_dane_prob"] < p["inf_dane_ci_high"] < 1.0)
            self.assertTrue(0.0 < p["inf_ss_ci_low"] < p["inf_ss_prob"] < p["inf_ss_ci_high"] < 1.0)
            self.assertTrue(0.0 <= p["ops_ci_low"] <= p["ops_prob"] <= p["ops_ci_high"] < 1.0)
            self.assertLessEqual(p["ing_p25"], p["ing_p50"])
            self.assertLessEqual(p["ing_p50"], p["ing_p75"])
            self.assertLessEqual(p["ing_p50_ci_low"], p["ing_p50"])
            self.assertLessEqual(p["ing_p50"], p["ing_p50_ci_high"])
            self.assertIn(p["support_flag"], ("directo", "modelo_parametrico"))
            self.assertEqual(set(p["city_mirror"].keys()), {"41", "73", "63", "19", "50", "20"})

    def test_neiva_aggregate_calibration(self) -> None:
        m1 = self.data["model_summaries"]["m1_td_neiva"]
        m2a = self.data["model_summaries"]["m2a_inf_dane_neiva"]
        self.assertAlmostEqual(m1["weighted_mean_pred_pct"], 9.16, delta=0.25)
        self.assertAlmostEqual(m2a["weighted_mean_pred_pct"], 51.22, delta=0.25)


if __name__ == "__main__":
    unittest.main()
