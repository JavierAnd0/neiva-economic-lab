"""Utilidades de econometría con pesos muestrales y conglomeración por vivienda.

Implementa:
1. Regresión logística ponderada (cuasi-ML) con matriz de varianza-covarianza
   sándwich exacta de Binder (1983) / `svyglm` conglomerada por vivienda
   `(MES, DIRECTORIO)`, 100% invariante a escala de pesos.
2. Predicción de probabilidades e intervalos de confianza al 95% en escala
   logit transformados mediante sigmoide (garantizando IC estrictamente en
   (0, 1)), más EE por método Delta y CVE (%).
3. Regresión cuantílica ponderada (p25, p50, p75) mediante `statsmodels.QuantReg`
   sobre observaciones escaladas por peso muestral + bootstrap conglomerado por
   vivienda (remuestreo multinomial de frecuencias de cluster) para EE e IC 95%.

Nota metodológica: dado que los microdatos públicos del DANE suprimen el
identificador de `SEGMENTO` (USM) y el estrato de diseño muestral, los errores
estándar conglomerados por vivienda constituyen una cota inferior de la varianza
(estimación ligeramente optimista frente al diseño multietápico completo).
"""

from __future__ import annotations

import numpy as np
import statsmodels.api as sm
from scipy.stats import norm


def sigmoid(z: np.ndarray) -> np.ndarray:
    z_clip = np.clip(z, -500.0, 500.0)
    return 1.0 / (1.0 + np.exp(-z_clip))


def weighted_auc(y: np.ndarray, scores: np.ndarray, weights: np.ndarray) -> float:
    """AUC ponderado (concordancia ponderada entre positivos y negativos)."""
    order = np.argsort(scores)
    y_s = y[order]
    w_s = weights[order]
    pos_w = w_s * y_s
    neg_w = w_s * (1.0 - y_s)
    total_pos = float(np.sum(pos_w))
    total_neg = float(np.sum(neg_w))
    if total_pos <= 0.0 or total_neg <= 0.0:
        return float("nan")
    cum_neg = np.cumsum(neg_w) - 0.5 * neg_w
    return float(np.sum(pos_w * cum_neg) / (total_pos * total_neg))


def fit_survey_logit(
    y: np.ndarray,
    X: np.ndarray,
    weights: np.ndarray,
    clusters: np.ndarray,
    col_names: list[str],
) -> dict:
    """Ajusta logit ponderado + varianza sándwich de Binder (1983) conglomerada."""
    y_arr = np.asarray(y, dtype=np.float64)
    X_arr = np.asarray(X, dtype=np.float64)
    w_arr = np.asarray(weights, dtype=np.float64)
    w_norm = w_arr / float(np.mean(w_arr))

    glm = sm.GLM(y_arr, X_arr, family=sm.families.Binomial(), freq_weights=w_norm)
    res = glm.fit(maxiter=100, tol=1e-10)
    beta = np.asarray(res.params, dtype=np.float64)
    mu = sigmoid(X_arr @ beta)

    # Sándwich exacto de Binder (1983) conglomerado por vivienda
    w_var = w_norm * mu * (1.0 - mu)
    H = (X_arr.T * w_var) @ X_arr
    H_inv = np.linalg.inv(H)

    _, cluster_idx = np.unique(clusters, return_inverse=True)
    n_clusters = int(cluster_idx.max()) + 1
    k = X_arr.shape[1]

    score_i = X_arr * (w_norm * (y_arr - mu))[:, None]
    cluster_scores = np.zeros((n_clusters, k), dtype=np.float64)
    np.add.at(cluster_scores, cluster_idx, score_i)

    meat = cluster_scores.T @ cluster_scores
    dof_scale = n_clusters / float(n_clusters - 1)
    cov_cluster = dof_scale * (H_inv @ meat @ H_inv)
    se = np.sqrt(np.diag(cov_cluster))

    z_stat = beta / se
    p_vals = 2.0 * (1.0 - norm.cdf(np.abs(z_stat)))

    ci_low = beta - 1.96 * se
    ci_high = beta + 1.96 * se
    or_est = np.exp(beta)
    or_low = np.exp(ci_low)
    or_high = np.exp(ci_high)

    # Bondad de ajuste ponderada
    sum_w = float(np.sum(w_norm))
    p_bar = float(np.sum(w_norm * y_arr) / sum_w)
    eps = 1e-15
    mu_clip = np.clip(mu, eps, 1.0 - eps)
    ll_full = float(np.sum(w_norm * (y_arr * np.log(mu_clip) + (1.0 - y_arr) * np.log(1.0 - mu_clip))))
    ll_null = float(sum_w * (p_bar * np.log(p_bar) + (1.0 - p_bar) * np.log(1.0 - p_bar)))
    pseudo_r2 = 1.0 - (ll_full / ll_null) if ll_null != 0.0 else float("nan")
    brier = float(np.sum(w_norm * (y_arr - mu) ** 2) / sum_w)
    auc = weighted_auc(y_arr, mu, w_norm)

    # Average Marginal Effects (AME) ponderados en puntos porcentuales
    ame_pp: list[float | None] = []
    for j, name in enumerate(col_names):
        if name == "const":
            ame_pp.append(None)
            continue
        col_vals = X_arr[:, j]
        uniq_vals = np.unique(col_vals)
        if len(uniq_vals) <= 2 and set(uniq_vals.tolist()).issubset({0.0, 1.0}):
            X1 = X_arr.copy()
            X0 = X_arr.copy()
            X1[:, j] = 1.0
            X0[:, j] = 0.0
            diff = sigmoid(X1 @ beta) - sigmoid(X0 @ beta)
            ame_pp.append(100.0 * float(np.sum(w_norm * diff) / sum_w))
        else:
            deriv = mu * (1.0 - mu) * beta[j]
            ame_pp.append(100.0 * float(np.sum(w_norm * deriv) / sum_w))

    return {
        "col_names": list(col_names),
        "params": beta,
        "cov": cov_cluster,
        "se": se,
        "z": z_stat,
        "p_value": p_vals,
        "odds_ratio": or_est,
        "or_ci_low": or_low,
        "or_ci_high": or_high,
        "ame_pp": ame_pp,
        "n_obs": int(len(y_arr)),
        "n_clusters": n_clusters,
        "weighted_mean_y": p_bar,
        "weighted_mean_pred": float(np.sum(w_norm * mu) / sum_w),
        "pseudo_r2": pseudo_r2,
        "brier": brier,
        "auc": auc,
        "converged": bool(res.converged),
    }


def predict_logit_with_ci(model: dict, X_new: np.ndarray) -> dict:
    """Predice probabilidades e IC 95% en escala logit -> sigmoide + CVE (%)."""
    X_arr = np.asarray(X_new, dtype=np.float64)
    beta = model["params"]
    cov = model["cov"]

    eta = X_arr @ beta
    var_eta = np.einsum("ij,jk,ik->i", X_arr, cov, X_arr)
    se_eta = np.sqrt(np.maximum(var_eta, 0.0))

    prob = sigmoid(eta)
    ci_low = sigmoid(eta - 1.96 * se_eta)
    ci_high = sigmoid(eta + 1.96 * se_eta)
    se_prob = prob * (1.0 - prob) * se_eta
    cve_pct = np.where(prob > 0.0, 100.0 * se_prob / prob, np.nan)

    return {
        "prob": prob,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "se_prob": se_prob,
        "cve_pct": cve_pct,
    }


def _weighted_pinball_loss(resid: np.ndarray, weights: np.ndarray, tau: float) -> float:
    return float(np.sum(weights * resid * (tau - (resid < 0.0).astype(np.float64))))


def fit_survey_quantreg(
    y: np.ndarray,
    X: np.ndarray,
    weights: np.ndarray,
    clusters: np.ndarray,
    col_names: list[str],
    quantiles: tuple[float, ...] = (0.25, 0.50, 0.75),
    n_boot: int = 200,
    seed: int = 42,
) -> dict:
    """Regresión cuantílica ponderada + bootstrap conglomerado por vivienda."""
    y_arr = np.asarray(y, dtype=np.float64)
    X_arr = np.asarray(X, dtype=np.float64)
    w_arr = np.asarray(weights, dtype=np.float64)
    w_norm = w_arr / float(np.mean(w_arr))

    _, cluster_idx = np.unique(clusters, return_inverse=True)
    n_clusters = int(cluster_idx.max()) + 1
    k = X_arr.shape[1]

    # Pre-generar pesos de bootstrap conglomerado (reutilizados para todos los cuantiles)
    rng = np.random.default_rng(seed)
    boot_cluster_mults = rng.multinomial(
        n_clusters, np.full(n_clusters, 1.0 / n_clusters), size=n_boot
    )

    results_by_q: dict[float, dict] = {}
    for q in quantiles:
        # Estimación puntual exacta
        qr_pt = sm.QuantReg(y_arr * w_norm, X_arr * w_norm[:, None]).fit(
            q=q, max_iter=2000, p_tol=1e-6
        )
        beta = np.asarray(qr_pt.params, dtype=np.float64)

        # Pseudo R1 de Koenker-Machado ponderado
        resid_full = y_arr - X_arr @ beta
        loss_full = _weighted_pinball_loss(resid_full, w_norm, q)
        # Cuantil nulo ponderado
        order = np.argsort(y_arr)
        cum_w = np.cumsum(w_norm[order])
        q_idx = int(np.searchsorted(cum_w, q * cum_w[-1], side="left"))
        q_idx = min(q_idx, len(y_arr) - 1)
        y_q_null = float(y_arr[order[q_idx]])
        loss_null = _weighted_pinball_loss(y_arr - y_q_null, w_norm, q)
        pseudo_r1 = 1.0 - (loss_full / loss_null) if loss_null > 0.0 else float("nan")

        # Bootstrap conglomerado por vivienda
        boot_params = np.empty((n_boot, k), dtype=np.float64)
        for b in range(n_boot):
            obs_mult = boot_cluster_mults[b][cluster_idx]
            mask = obs_mult > 0
            wb = w_norm[mask] * obs_mult[mask]
            qr_b = sm.QuantReg(y_arr[mask] * wb, X_arr[mask] * wb[:, None]).fit(
                q=q, max_iter=2000, p_tol=1e-5
            )
            boot_params[b] = qr_b.params

        se = np.std(boot_params, axis=0, ddof=1)
        z_stat = np.where(se > 0.0, beta / se, np.nan)
        p_vals = 2.0 * (1.0 - norm.cdf(np.abs(z_stat)))
        ci_low = np.percentile(boot_params, 2.5, axis=0)
        ci_high = np.percentile(boot_params, 97.5, axis=0)

        results_by_q[q] = {
            "q": q,
            "col_names": list(col_names),
            "params": beta,
            "se": se,
            "z": z_stat,
            "p_value": p_vals,
            "ci_low": ci_low,
            "ci_high": ci_high,
            "pct_effect": 100.0 * (np.exp(beta) - 1.0),
            "boot_params": boot_params,
            "pseudo_r1": pseudo_r1,
            "n_obs": int(len(y_arr)),
            "n_clusters": n_clusters,
            "n_boot": n_boot,
        }

    return results_by_q


def predict_quantreg_cop(qr_results: dict, X_new: np.ndarray) -> dict:
    """Predice cuantiles salariales en COP y sus IC 95% bootstrap."""
    X_arr = np.asarray(X_new, dtype=np.float64)
    out: dict[str, np.ndarray] = {}
    for q, label in ((0.25, "p25"), (0.50, "p50"), (0.75, "p75")):
        if q not in qr_results:
            continue
        res = qr_results[q]
        pred_cop = np.exp(X_arr @ res["params"])
        boot_cop = np.exp(X_arr @ res["boot_params"].T)
        out[label] = pred_cop
        out[f"{label}_ci_low"] = np.percentile(boot_cop, 2.5, axis=1)
        out[f"{label}_ci_high"] = np.percentile(boot_cop, 97.5, axis=1)
    return out
