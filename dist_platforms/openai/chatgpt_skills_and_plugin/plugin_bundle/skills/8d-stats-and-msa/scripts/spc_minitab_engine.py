#!/usr/bin/env python3
"""Minitab-Grade SPC, Sigma Estimation, 14-Distribution ID, Transformations & Capability Engine.

Zero extra dependencies beyond pre-installed ClickHouse/LibreChat sandbox stack (`numpy`, `scipy`, stdlib).
Implements:
1. Exact AIAG / Minitab control chart & unbiasing constants (`n = 2..25`) + exact Gamma `c4(df + 1)`.
2. All 4 Minitab Within-Sigma estimators (`average_mr`, `median_mr`, `mssd` for `n=1`; `pooled_sd`, `rbar`,
   `sbar` for `n>1` including unequal subgroup sizes), Overall Sigma, and Between/Within Sigma.
3. Minitab Individual Distribution Identification across 14 parametric distributions (`scipy.stats`),
   Anderson-Darling `A^2`, D'Agostino & Stephens analytic p-values + deterministic parametric bootstrap
   (`B=400`, `seed=42`) for Gamma & 3P models, 3P-vs-2P Likelihood-Ratio Tests (`lrt_p`), Box-Cox, and
   Chou-Polansky-Mason (1998) Johnson Transformation (`SU`, `SB`, `SL`).
4. All 8 Minitab / Nelson Special-Cause Tests (`mode="minitab"` vs. `mode="aiag"`).
5. Full Minitab Process Capability (`normal`, `box_cox`, `johnson`, `between_within`, `nonnormal` via
   ISO 22514-2 `.G` quantiles and Minitab `.Z` Z-score/Bothe method, 95% CIs, Z.Bench, and PPM tables).
"""

from __future__ import annotations

__author__ = "drgoyo"
__license__ = "MIT"

import math
from typing import Any, Sequence

import numpy as np
from scipy import integrate, optimize, special, stats

# Official AIAG / Minitab d2 and d3 constants for subgroup sizes n = 2..25
_D2_TABLE: dict[int, float] = {
    2: 1.12838,
    3: 1.69257,
    4: 2.05875,
    5: 2.32593,
    6: 2.53441,
    7: 2.70436,
    8: 2.84720,
    9: 2.97003,
    10: 3.07751,
    11: 3.17287,
    12: 3.25846,
    13: 3.33598,
    14: 3.40676,
    15: 3.47183,
    16: 3.53198,
    17: 3.58788,
    18: 3.64006,
    19: 3.68896,
    20: 3.73495,
    21: 3.77834,
    22: 3.81938,
    23: 3.85832,
    24: 3.89535,
    25: 3.93063,
}

_D3_TABLE: dict[int, float] = {
    2: 0.85250,
    3: 0.88837,
    4: 0.87981,
    5: 0.86408,
    6: 0.84804,
    7: 0.83321,
    8: 0.81983,
    9: 0.80783,
    10: 0.79705,
    11: 0.78732,
    12: 0.77848,
    13: 0.77043,
    14: 0.76303,
    15: 0.75622,
    16: 0.74992,
    17: 0.74406,
    18: 0.73860,
    19: 0.73349,
    20: 0.72869,
    21: 0.72417,
    22: 0.71990,
    23: 0.71586,
    24: 0.71203,
    25: 0.70839,
}

# Median of standard normal range d4(w) for w = 2..10 (exact for w=2, high-precision quadrature/MC for 3..10)
_D4_MEDIAN_RANGE_TABLE: dict[int, float] = {
    2: float(math.sqrt(2.0) * stats.norm.ppf(0.75)),  # 0.9538725524097443
    3: 1.58779,
    4: 1.97832,
    5: 2.25692,
    6: 2.47171,
    7: 2.64598,
    8: 2.79187,
    9: 2.91716,
    10: 3.02674,
}


def c4_exact(m: float) -> float:
    """Exact Minitab unbiasing constant c4(m) where df = m - 1 (`m >= 2`)."""
    if m <= 1.0:
        raise ValueError(f"c4_exact requires m > 1 (df = m - 1 > 0), got {m}")
    df = m - 1.0
    return float(math.sqrt(2.0 / df) * math.exp(special.gammaln(m / 2.0) - special.gammaln(df / 2.0)))


def d2_constant(n: int) -> float:
    """Exact d2(n) for subgroup size n >= 2 (table for 2..25, exact Tippett integral for n > 25)."""
    if n < 2:
        raise ValueError(f"d2_constant requires n >= 2, got {n}")
    if n in _D2_TABLE:
        return _D2_TABLE[n]
    val, _ = integrate.quad(
        lambda x: 1.0 - (1.0 - stats.norm.cdf(x)) ** n - (stats.norm.cdf(x)) ** n,
        -12.0,
        12.0,
    )
    return float(val)


def d3_constant(n: int) -> float:
    """Exact d3(n) for subgroup size n >= 2."""
    if n < 2:
        raise ValueError(f"d3_constant requires n >= 2, got {n}")
    if n in _D3_TABLE:
        return _D3_TABLE[n]
    d2 = d2_constant(n)
    # Asymptotic high-precision fallback for n > 25
    val, _ = integrate.dblquad(
        lambda y, x: 2.0 * (1.0 - (stats.norm.cdf(y)) ** n - (1.0 - stats.norm.cdf(x)) ** n + (stats.norm.cdf(y) - stats.norm.cdf(x)) ** n),
        -10.0,
        10.0,
        lambda x: x,
        lambda _: 10.0,
    )
    var_r = max(1e-12, float(val) - d2 * d2)
    return float(math.sqrt(var_r))


def get_minitab_constants(n: int) -> dict[str, float]:
    """Return full AIAG / Minitab control chart constant row for subgroup size `n >= 2`."""
    if n < 2:
        raise ValueError(f"Control chart constants require subgroup size n >= 2, got {n}")
    d2 = d2_constant(n)
    d3 = d3_constant(n)
    c4 = c4_exact(n)
    sq_n = math.sqrt(n)
    s_ratio = math.sqrt(max(0.0, 1.0 - c4 * c4)) / c4
    return {
        "n": float(n),
        "d2": round(d2, 6),
        "d3": round(d3, 6),
        "c4": round(c4, 6),
        "A2": round(3.0 / (d2 * sq_n), 6),
        "A3": round(3.0 / (c4 * sq_n), 6),
        "B3": round(max(0.0, 1.0 - 3.0 * s_ratio), 6),
        "B4": round(1.0 + 3.0 * s_ratio, 6),
        "D3": round(max(0.0, 1.0 - 3.0 * d3 / d2), 6),
        "D4": round(1.0 + 3.0 * d3 / d2, 6),
        "E2": round(3.0 / d2, 6),
    }


MINITAB_SPC_CONSTANTS: dict[int, dict[str, float]] = {n: get_minitab_constants(n) for n in range(2, 26)}


def _normalize_subgroups(
    data: Sequence[float] | Sequence[Sequence[float]],
    subgroup_size: int = 1,
) -> tuple[np.ndarray, list[np.ndarray], bool]:
    """Parse either flat array + subgroup_size or explicit list of (possibly unequal) subgroups."""
    if len(data) == 0:
        raise ValueError("Input data cannot be empty")
    first = data[0]
    if isinstance(first, (list, tuple, np.ndarray)) and not isinstance(first, (str, bytes)):
        subs = [np.asarray(g, dtype=float).ravel() for g in data if len(g) > 0]  # type: ignore[arg-type]
        if not subs:
            raise ValueError("No non-empty subgroups provided")
        flat = np.concatenate(subs)
    else:
        flat = np.asarray(data, dtype=float).ravel()
        if not np.all(np.isfinite(flat)):
            raise ValueError("Input data contains NaN or Inf values")
        if subgroup_size < 1:
            raise ValueError(f"subgroup_size must be >= 1, got {subgroup_size}")
        if subgroup_size == 1:
            subs = [flat[i : i + 1] for i in range(flat.size)]
        else:
            subs = [flat[i : i + subgroup_size] for i in range(0, flat.size, subgroup_size) if flat[i : i + subgroup_size].size > 0]
    if not np.all(np.isfinite(flat)):
        raise ValueError("Input data contains NaN or Inf values")
    if flat.size < 2:
        raise ValueError("At least 2 total observations are required")
    sizes = {g.size for g in subs}
    equal_sizes = len(sizes) == 1
    return flat, subs, equal_sizes


def estimate_sigma_minitab(
    data: Sequence[float] | Sequence[Sequence[float]],
    subgroup_size: int = 1,
    within_method: str | None = None,
    mr_span: int = 2,
    use_unbiasing_constants: bool = True,
) -> dict[str, Any]:
    """Replicate Minitab Within, Overall, and Between/Within standard deviation estimators."""
    flat, subs, equal_sizes = _normalize_subgroups(data, subgroup_size=subgroup_size)
    n_total = int(flat.size)
    max_sub_n = max(g.size for g in subs)
    is_individuals = max_sub_n == 1

    # Overall standard deviation (Minitab uses c4(N_total) unbiasing by default)
    s_overall_raw = float(np.std(flat, ddof=1))
    c4_tot = c4_exact(n_total) if use_unbiasing_constants else 1.0
    sigma_overall = s_overall_raw / c4_tot

    if is_individuals:
        method = (within_method or "average_mr").strip().lower()
        if mr_span < 2 or mr_span > n_total:
            raise ValueError(f"mr_span must be in [2, {n_total}], got {mr_span}")
        mrs = np.array(
            [float(np.max(flat[i - mr_span + 1 : i + 1]) - np.min(flat[i - mr_span + 1 : i + 1])) for i in range(mr_span - 1, n_total)],
            dtype=float,
        )
        if method == "average_mr":
            d2_w = d2_constant(mr_span) if use_unbiasing_constants else 1.0
            sigma_within = float(np.mean(mrs)) / d2_w
            df_within = max(1.0, 0.9 * (n_total - mr_span + 1)) if mr_span == 2 else max(1.0, float(n_total - mr_span))
        elif method == "median_mr":
            d4_w = _D4_MEDIAN_RANGE_TABLE.get(mr_span, d2_constant(mr_span) * 0.8453) if use_unbiasing_constants else 1.0
            sigma_within = float(np.median(mrs)) / d4_w
            df_within = max(1.0, 0.62 * (n_total - mr_span + 1))
        elif method == "mssd":
            diffs = np.diff(flat)
            s_mssd = math.sqrt(float(np.sum(diffs * diffs)) / (2.0 * (n_total - 1)))
            # Minitab unbiasing constant for MSSD approximates c4(n_total) (Hald / Cryer-Ryan)
            c4_m = c4_exact(n_total) if use_unbiasing_constants else 1.0
            sigma_within = s_mssd / c4_m
            df_within = max(1.0, 0.75 * (n_total - 1))
        else:
            raise ValueError(f"Unsupported n=1 within_method {within_method!r}; expected average_mr, median_mr, or mssd")

        sigma_between = 0.0
        sigma_total_bw = sigma_within
        dispersion_series = mrs.tolist()
        location_series = flat.tolist()
    else:
        method = (within_method or "pooled_sd").strip().lower()
        valid_subs = [g for g in subs if g.size >= 2]
        if not valid_subs:
            raise ValueError("Subgroup mode requires at least one subgroup with size >= 2")
        df_sum = sum(g.size - 1 for g in valid_subs)
        df_within = float(df_sum)

        if method == "pooled_sd":
            ss_within = sum(float(np.sum((g - np.mean(g)) ** 2)) for g in valid_subs)
            sp = math.sqrt(ss_within / df_sum)
            c4_df = c4_exact(df_sum + 1) if use_unbiasing_constants else 1.0
            sigma_within = sp / c4_df
        elif method == "rbar":
            if equal_sizes:
                n_g = valid_subs[0].size
                r_bar = float(np.mean([np.max(g) - np.min(g) for g in valid_subs]))
                d2_g = d2_constant(n_g) if use_unbiasing_constants else 1.0
                sigma_within = r_bar / d2_g
            else:
                num = 0.0
                den = 0.0
                for g in valid_subs:
                    n_i = g.size
                    d2_i = d2_constant(n_i)
                    d3_i = d3_constant(n_i)
                    f_i = (d2_i / d3_i) ** 2
                    r_i = float(np.max(g) - np.min(g))
                    est_i = (r_i / d2_i) if use_unbiasing_constants else r_i
                    num += f_i * est_i
                    den += f_i
                sigma_within = num / den
        elif method == "sbar":
            if equal_sizes:
                n_g = valid_subs[0].size
                s_bar = float(np.mean([np.std(g, ddof=1) for g in valid_subs]))
                c4_g = c4_exact(n_g) if use_unbiasing_constants else 1.0
                sigma_within = s_bar / c4_g
            else:
                num = 0.0
                den = 0.0
                for g in valid_subs:
                    n_i = g.size
                    c4_i = c4_exact(n_i)
                    h_i = (c4_i * c4_i) / max(1e-12, 1.0 - c4_i * c4_i)
                    s_i = float(np.std(g, ddof=1))
                    est_i = (s_i / c4_i) if use_unbiasing_constants else s_i
                    num += h_i * est_i
                    den += h_i
                sigma_within = num / den
        else:
            raise ValueError(f"Unsupported n>1 within_method {within_method!r}; expected pooled_sd, rbar, or sbar")

        sub_means = np.array([float(np.mean(g)) for g in subs], dtype=float)
        location_series = sub_means.tolist()
        if max_sub_n <= 8:
            dispersion_series = [float(np.max(g) - np.min(g)) if g.size >= 2 else 0.0 for g in subs]
        else:
            dispersion_series = [float(np.std(g, ddof=1)) if g.size >= 2 else 0.0 for g in subs]

        # Minitab Between/Within sigma via moving range of subgroup means
        if sub_means.size >= 2:
            mr_xbar = np.abs(np.diff(sub_means))
            sigma_xbar_mr = float(np.mean(mr_xbar)) / d2_constant(2)
            n_eff = float(len(subs)) / sum(1.0 / g.size for g in subs)
            var_between = max(0.0, sigma_xbar_mr * sigma_xbar_mr - (sigma_within * sigma_within) / n_eff)
            sigma_between = math.sqrt(var_between)
            sigma_total_bw = math.hypot(sigma_within, sigma_between)
        else:
            sigma_between = 0.0
            sigma_total_bw = sigma_within

    return {
        "n_total": n_total,
        "k_subgroups": len(subs),
        "subgroup_sizes": [int(g.size) for g in subs],
        "equal_subgroup_sizes": equal_sizes,
        "is_individuals": is_individuals,
        "within_method": method,
        "mr_span": mr_span if is_individuals else None,
        "use_unbiasing_constants": use_unbiasing_constants,
        "mean": float(np.mean(flat)),
        "s_overall_sample": s_overall_raw,
        "sigma_within": float(sigma_within),
        "sigma_overall": float(sigma_overall),
        "sigma_between": float(sigma_between),
        "sigma_total_bw": float(sigma_total_bw),
        "df_within": float(df_within),
        "df_overall": float(n_total - 1),
        "location_series": location_series,
        "dispersion_series": dispersion_series,
    }


def _anderson_darling_a2_from_cdf(cdf_sorted: np.ndarray) -> float:
    """Compute Anderson-Darling A^2 on pre-sorted observations' CDF values with [1e-12, 1-1e-12] clipping."""
    u = np.clip(np.asarray(cdf_sorted, dtype=float), 1e-12, 1.0 - 1e-12)
    n = u.size
    idx = np.arange(1, n + 1, dtype=float)
    term = (2.0 * idx - 1.0) * (np.log(u) + np.log(1.0 - u[::-1]))
    a2 = -float(n) - float(np.sum(term)) / float(n)
    return max(0.0, a2)


def _anderson_darling_a2_matrix(u_matrix: np.ndarray) -> np.ndarray:
    """Vectorized A^2 for matrix of shape `(B, n)` with rows sorted along axis=1."""
    u = np.clip(u_matrix, 1e-12, 1.0 - 1e-12)
    n = u.shape[1]
    w = (2.0 * np.arange(1, n + 1, dtype=float) - 1.0)[None, :]
    term = w * (np.log(u) + np.log(1.0 - u[:, ::-1]))
    return np.maximum(0.0, -float(n) - np.sum(term, axis=1) / float(n))


def _ad_pvalue_normal_stephens(a2: float, n: int) -> float:
    """D'Agostino & Stephens (1986) Table 4.7 p-value for Normal (unknown mu, sigma)."""
    a2s = a2 * (1.0 + 0.75 / n + 2.25 / (n * n))
    if a2s >= 0.60:
        p = math.exp(1.2937 - 5.709 * a2s + 0.0186 * a2s * a2s)
    elif a2s > 0.34:
        p = math.exp(0.9177 - 4.279 * a2s - 1.38 * a2s * a2s)
    elif a2s > 0.20:
        p = 1.0 - math.exp(-8.318 + 42.796 * a2s - 59.938 * a2s * a2s)
    else:
        p = 1.0 - math.exp(-13.436 + 101.14 * a2s - 223.73 * a2s * a2s)
    return float(np.clip(p, 0.0, 1.0))


def _ad_pvalue_expon1p_stephens(a2: float, n: int) -> float:
    """D'Agostino & Stephens (1986) Table 4.11 p-value for 1P Exponential (origin=0, unknown scale)."""
    a2s = a2 * (1.0 + 0.6 / n)
    if a2s > 0.95:
        p = math.exp(0.731 - 3.009 * a2s + 0.15 * a2s * a2s)
    elif a2s > 0.51:
        p = math.exp(0.9209 - 3.353 * a2s + 0.30 * a2s * a2s)
    elif a2s > 0.26:
        p = 1.0 - math.exp(-6.1327 + 20.218 * a2s - 18.663 * a2s * a2s)
    else:
        p = 1.0 - math.exp(-12.2204 + 67.459 * a2s - 110.3 * a2s * a2s)
    return float(np.clip(p, 0.0, 1.0))


def _interp_log_tail_table(a2s: float, crit_pts: Sequence[tuple[float, float]], tail_slope: float) -> float:
    """Monotone log-linear p-value interpolation across Stephens critical tables + exponential upper/lower tail."""
    if a2s <= crit_pts[0][0]:
        c0, p0 = crit_pts[0]
        # Smooth approach toward 1.0 as A*^2 -> 0
        ratio = max(0.0, a2s / max(1e-9, c0))
        return float(np.clip(1.0 - (1.0 - p0) * (ratio ** 2.5), p0, 0.999))
    for (c_lo, p_lo), (c_hi, p_hi) in zip(crit_pts[:-1], crit_pts[1:]):
        if c_lo <= a2s <= c_hi:
            t = (a2s - c_lo) / (c_hi - c_lo)
            lp = math.log(p_lo) + t * (math.log(p_hi) - math.log(p_lo))
            return float(np.clip(math.exp(lp), 0.0, 1.0))
    c_last, p_last = crit_pts[-1]
    p = p_last * math.exp(-tail_slope * (a2s - c_last))
    return float(np.clip(p, 0.0, 1.0))


def _ad_pvalue_ev_weibull2p_stephens(a2: float, n: int) -> float:
    """D'Agostino & Stephens (1986) Table 4.17 p-value for SEV / LEV / Weibull 2P."""
    a2s = a2 * (1.0 + 0.2 / math.sqrt(n))
    # Stephens (1977, 1986) Table 4.17 upper tail critical points (A*^2, p)
    table = [
        (0.200, 0.90),
        (0.280, 0.75),
        (0.390, 0.50),
        (0.545, 0.25),
        (0.637, 0.10),
        (0.757, 0.05),
        (0.877, 0.025),
        (1.038, 0.01),
        (1.159, 0.005),
    ]
    return _interp_log_tail_table(a2s, table, tail_slope=5.75)


def _ad_pvalue_logistic_stephens(a2: float, n: int) -> float:
    """D'Agostino & Stephens (1986) Table 4.21 p-value for Logistic / Loglogistic 2P."""
    a2s = a2 * (1.0 + 0.25 / n)
    table = [
        (0.185, 0.90),
        (0.260, 0.75),
        (0.350, 0.50),
        (0.426, 0.25),
        (0.563, 0.10),
        (0.660, 0.05),
        (0.769, 0.025),
        (0.906, 0.01),
        (1.010, 0.005),
    ]
    return _interp_log_tail_table(a2s, table, tail_slope=6.55)


def _bootstrap_ad_pvalue(
    dist_key: str,
    scipy_dist: Any,
    params: tuple[float, ...],
    n: int,
    observed_a2: float,
    bootstrap_b: int = 400,
    seed: int = 42,
) -> float:
    """Fast deterministic parametric bootstrap (`B=400`, `seed=42`) for Gamma & 3P distributions."""
    rng = np.random.default_rng(seed)
    samples = scipy_dist.rvs(*params, size=(bootstrap_b, n), random_state=rng)
    samples.sort(axis=1)

    if dist_key == "exponential_2p":
        # Exact closed-form MLE: loc_hat = min(X), scale_hat = mean(X - loc_hat)
        loc_hat = samples[:, 0:1]
        scale_hat = np.maximum(1e-12, np.mean(samples - loc_hat, axis=1, keepdims=True))
        u_mat = 1.0 - np.exp(-(samples - loc_hat) / scale_hat)
        a2_boot = _anderson_darling_a2_matrix(u_mat)
    elif dist_key == "gamma_2p":
        # Fast vectorized Choi-Wette / Minka Newton MLE for Gamma(a, floc=0, scale)
        x_pos = np.maximum(1e-12, samples)
        mean_x = np.mean(x_pos, axis=1)
        mean_ln = np.mean(np.log(x_pos), axis=1)
        s = np.maximum(1e-8, np.log(mean_x) - mean_ln)
        a_hat = (3.0 - s + np.sqrt((s - 3.0) ** 2 + 24.0 * s)) / (12.0 * s)
        for _ in range(4):
            num = np.log(a_hat) - special.digamma(a_hat) - s
            den = (1.0 / a_hat) - special.polygamma(1, a_hat)
            a_hat = np.maximum(1e-4, a_hat - num / np.where(np.abs(den) < 1e-12, -1e-12, den))
        scale_hat = np.maximum(1e-12, mean_x / a_hat)
        u_mat = special.gammainc(a_hat[:, None], x_pos / scale_hat[:, None])
        a2_boot = _anderson_darling_a2_matrix(u_mat)
    else:
        # 3-parameter distributions: profile threshold slightly below sample min + fast vectorized 2P refit
        x_min = samples[:, 0]
        x_span = np.maximum(1e-9, samples[:, -1] - x_min)
        # Order-statistic spacing unbiased threshold estimator: loc_hat = x_(1) - (x_(2) - x_(1))
        gap = np.maximum(1e-7 * x_span, samples[:, 1] - samples[:, 0])
        loc_hat = (x_min - gap)[:, None]
        shifted = np.maximum(1e-12, samples - loc_hat)
        ln_s = np.log(shifted)

        if dist_key == "lognormal_3p":
            mu = np.mean(ln_s, axis=1, keepdims=True)
            sd = np.maximum(1e-9, np.std(ln_s, axis=1, ddof=1, keepdims=True))
            u_mat = stats.norm.cdf((ln_s - mu) / sd)
        elif dist_key == "weibull_3p":
            # ln(shifted) follows SEV(loc=ln(scale), scale=1/c); fast moment + 2 Newton steps
            m_l = np.mean(ln_s, axis=1)
            s_l = np.maximum(1e-9, np.std(ln_s, axis=1, ddof=1))
            b_hat = s_l * math.sqrt(6.0) / math.pi  # b = 1/c
            for _ in range(3):
                eb = np.exp(np.clip((ln_s - m_l[:, None]) / b_hat[:, None], -40.0, 40.0))
                s0 = np.mean(eb, axis=1)
                s1 = np.mean(ln_s * eb, axis=1)
                s2 = np.mean((ln_s ** 2) * eb, axis=1)
                f = b_hat + m_l - s1 / s0
                df = 1.0 - (s1 * s0 * b_hat - s2 * s0 + s1 * s1) / np.maximum(1e-12, (s0 * b_hat) ** 2)
                b_hat = np.maximum(1e-4, b_hat - 0.5 * f / np.where(np.abs(df) < 1e-6, 1.0, df))
            c_hat = np.clip(1.0 / np.maximum(1e-4, b_hat), 0.1, 40.0)
            ln_lam = (special.logsumexp(c_hat[:, None] * ln_s, axis=1) - math.log(float(n))) / c_hat
            z_exp = np.exp(np.clip(c_hat[:, None] * (ln_s - ln_lam[:, None]), -40.0, 40.0))
            u_mat = 1.0 - np.exp(-z_exp)
        elif dist_key == "gamma_3p":
            mean_x = np.mean(shifted, axis=1)
            s = np.maximum(1e-8, np.log(mean_x) - np.mean(ln_s, axis=1))
            a_hat = (3.0 - s + np.sqrt((s - 3.0) ** 2 + 24.0 * s)) / (12.0 * s)
            for _ in range(3):
                num = np.log(a_hat) - special.digamma(a_hat) - s
                den = (1.0 / a_hat) - special.polygamma(1, a_hat)
                a_hat = np.maximum(1e-4, a_hat - num / np.where(np.abs(den) < 1e-12, -1e-12, den))
            sc_hat = np.maximum(1e-12, mean_x / a_hat)
            u_mat = special.gammainc(a_hat[:, None], shifted / sc_hat[:, None])
        elif dist_key == "loglogistic_3p":
            # ln(shifted) follows Logistic(loc=mu, scale=s)
            mu = np.median(ln_s, axis=1, keepdims=True)
            sc = np.maximum(1e-9, np.std(ln_s, axis=1, ddof=1, keepdims=True) * math.sqrt(3.0) / math.pi)
            u_mat = special.expit((ln_s - mu) / sc)
        else:
            a2_list = []
            for row in samples:
                p_b = scipy_dist.fit(row)
                a2_list.append(_anderson_darling_a2_from_cdf(scipy_dist.cdf(row, *p_b)))
            a2_boot = np.asarray(a2_list, dtype=float)
            return float((np.sum(a2_boot >= observed_a2) + 1.0) / (bootstrap_b + 1.0))

        a2_boot = _anderson_darling_a2_matrix(u_mat)

    return float((np.sum(a2_boot >= observed_a2) + 1.0) / (bootstrap_b + 1.0))


_MINITAB_14_SPECS: list[dict[str, Any]] = [
    {"key": "normal", "label": "Normal", "dist": stats.norm, "k_params": 2, "floc_zero": False, "requires_positive": False, "is_3p": False, "base_2p": None, "p_analytic": "normal"},
    {"key": "lognormal_2p", "label": "Lognormal (2P)", "dist": stats.lognorm, "k_params": 2, "floc_zero": True, "requires_positive": True, "is_3p": False, "base_2p": None, "p_analytic": "normal"},
    {"key": "lognormal_3p", "label": "3-Parameter Lognormal", "dist": stats.lognorm, "k_params": 3, "floc_zero": False, "requires_positive": False, "is_3p": True, "base_2p": "lognormal_2p", "p_analytic": None},
    {"key": "exponential_1p", "label": "Exponential (1P)", "dist": stats.expon, "k_params": 1, "floc_zero": True, "requires_positive": True, "is_3p": False, "base_2p": None, "p_analytic": "expon1p"},
    {"key": "exponential_2p", "label": "2-Parameter Exponential", "dist": stats.expon, "k_params": 2, "floc_zero": False, "requires_positive": False, "is_3p": True, "base_2p": "exponential_1p", "p_analytic": None},
    {"key": "weibull_2p", "label": "Weibull (2P)", "dist": stats.weibull_min, "k_params": 2, "floc_zero": True, "requires_positive": True, "is_3p": False, "base_2p": None, "p_analytic": "ev"},
    {"key": "weibull_3p", "label": "3-Parameter Weibull", "dist": stats.weibull_min, "k_params": 3, "floc_zero": False, "requires_positive": False, "is_3p": True, "base_2p": "weibull_2p", "p_analytic": None},
    {"key": "sev", "label": "Smallest Extreme Value", "dist": stats.gumbel_l, "k_params": 2, "floc_zero": False, "requires_positive": False, "is_3p": False, "base_2p": None, "p_analytic": "ev"},
    {"key": "lev", "label": "Largest Extreme Value", "dist": stats.gumbel_r, "k_params": 2, "floc_zero": False, "requires_positive": False, "is_3p": False, "base_2p": None, "p_analytic": "ev"},
    {"key": "gamma_2p", "label": "Gamma (2P)", "dist": stats.gamma, "k_params": 2, "floc_zero": True, "requires_positive": True, "is_3p": False, "base_2p": None, "p_analytic": None},
    {"key": "gamma_3p", "label": "3-Parameter Gamma", "dist": stats.gamma, "k_params": 3, "floc_zero": False, "requires_positive": False, "is_3p": True, "base_2p": "gamma_2p", "p_analytic": None},
    {"key": "logistic", "label": "Logistic", "dist": stats.logistic, "k_params": 2, "floc_zero": False, "requires_positive": False, "is_3p": False, "base_2p": None, "p_analytic": "logistic"},
    {"key": "loglogistic_2p", "label": "Loglogistic (2P)", "dist": stats.fisk, "k_params": 2, "floc_zero": True, "requires_positive": True, "is_3p": False, "base_2p": None, "p_analytic": "logistic"},
    {"key": "loglogistic_3p", "label": "3-Parameter Loglogistic", "dist": stats.fisk, "k_params": 3, "floc_zero": False, "requires_positive": False, "is_3p": True, "base_2p": "loglogistic_2p", "p_analytic": None},
]


def _check_3p_degenerate_boundary(
    key: str,
    dist: Any,
    params: tuple[float, ...],
    x_sorted: np.ndarray,
    eps_min: float,
    raw_ll_finite: bool,
) -> tuple[bool, str | None]:
    """Detect 3P-MLE boundary collapse (`loc -> min(x)`, extreme shape, or exploding 99.865% tail quantile, v1.5.0)."""
    if len(params) != 3:
        return False, None
    shape_val, loc_val, scale_val = float(params[0]), float(params[1]), float(params[2])
    x_min = float(x_sorted[0])
    x_span = max(1e-9, float(x_sorted[-1] - x_min))
    reasons: list[str] = []

    if not all(math.isfinite(v) for v in params) or scale_val <= 1e-11:
        reasons.append("non_finite_or_zero_scale")
    if loc_val >= x_min - 1e-9:
        reasons.append(f"loc_at_or_above_min(loc={loc_val:.6g},min={x_min:.6g})")
    loc_hugged = (x_min - loc_val) <= 1.5 * eps_min
    if key == "lognormal_3p":
        # For scipy.stats.lognorm, shape `s` is sigma of ln(X - loc): s > 3.5 explodes upper 99.865% quantile (> e^10)
        if shape_val > 3.2 or shape_val < 0.015:
            reasons.append(f"extreme_lognorm_sigma({shape_val:.4g})")
    elif key in {"weibull_3p", "gamma_3p", "loglogistic_3p"}:
        if shape_val < 0.28 or shape_val > 120.0:
            reasons.append(f"extreme_shape({shape_val:.4g})")
        elif loc_hugged and (shape_val < 0.55 or not raw_ll_finite):
            reasons.append(f"boundary_loc_collapse(gap={x_min - loc_val:.3e},shape={shape_val:.4g})")

    try:
        q_low = float(dist.ppf(0.0013498980316300935, *params))
        q_med = float(dist.ppf(0.50, *params))
        q_high = float(dist.ppf(0.9986501019683699, *params))
        if not (math.isfinite(q_low) and math.isfinite(q_med) and math.isfinite(q_high)):
            reasons.append("non_finite_iso_quantiles")
        elif (q_high - x_min) > 1e3 * x_span or (q_high - q_med) <= 1e-14:
            reasons.append(f"exploding_or_collapsed_tail(q99.865={q_high:.6g},span={x_span:.6g})")
    except Exception as exc:
        reasons.append(f"quantile_eval_error({exc})")

    return (len(reasons) > 0), ("; ".join(reasons) if reasons else None)


def _fit_single_distribution(
    x_sorted: np.ndarray,
    spec: dict[str, Any],
    bootstrap_b: int = 400,
    seed: int = 42,
) -> dict[str, Any]:
    key = spec["key"]
    dist = spec["dist"]
    n = int(x_sorted.size)
    x_min = float(x_sorted[0])
    x_span = max(1e-9, float(x_sorted[-1] - x_min))
    fit_status = "OK"
    degeneracy_reason: str | None = None

    if spec["requires_positive"] and x_min <= 0.0:
        return {
            "distribution": key,
            "label": spec["label"],
            "status": "SKIPPED_NON_POSITIVE_DATA",
            "fit_status": "SKIPPED_NON_POSITIVE_DATA",
            "reason": f"{spec['label']} requires strictly positive values (min={x_min:.6g} <= 0).",
        }

    try:
        if spec["floc_zero"]:
            params = tuple(float(v) for v in dist.fit(x_sorted, floc=0.0))
            numerical_stable = True
        elif key == "exponential_2p":
            # Unbiased / Minitab threshold MLE for 2P Exponential
            loc_hat = x_min - max(1e-9 * x_span, float(x_sorted[1] - x_sorted[0]) * 0.5)
            scale_hat = float(np.mean(x_sorted - loc_hat))
            params = (loc_hat, max(1e-12, scale_hat))
            numerical_stable = scale_hat > 0.0 and math.isfinite(scale_hat)
        elif spec["is_3p"]:
            # Profile log-likelihood over threshold loc < x_min to avoid boundary singularity at loc == x_min
            eps_min = 1e-5 * x_span
            lo_bound = x_min - 5.0 * x_span

            def _neg_profile_ll(loc_val: float) -> float:
                if loc_val >= x_min - eps_min:
                    return 1e18
                shifted = x_sorted - loc_val
                try:
                    p2 = dist.fit(shifted, floc=0.0)
                    ll_v = float(np.sum(dist.logpdf(shifted, *p2)))
                    return -ll_v if math.isfinite(ll_v) else 1e18
                except Exception:
                    return 1e18

            opt = optimize.minimize_scalar(
                _neg_profile_ll,
                bounds=(lo_bound, x_min - eps_min),
                method="bounded",
                options={"xatol": 1e-6 * x_span, "maxiter": 60},
            )
            loc_best = float(opt.x)
            p2_best = dist.fit(x_sorted - loc_best, floc=0.0)
            shape_val = float(p2_best[0])
            scale_val = float(p2_best[2])
            params = (shape_val, loc_best, scale_val)
            raw_logpdf = dist.logpdf(x_sorted, *params)
            raw_ll_ok = bool(np.all(np.isfinite(raw_logpdf)) and float(opt.fun) < 1e17)
            is_degen, degen_msg = _check_3p_degenerate_boundary(key, dist, params, x_sorted, eps_min, raw_ll_ok)
            if is_degen:
                fit_status = "DEGENERATE_BOUNDARY_REJECTED"
                degeneracy_reason = degen_msg
                numerical_stable = False
            else:
                numerical_stable = (
                    0.08 <= shape_val <= 80.0
                    and scale_val > 1e-11
                    and (x_min - loc_best) > 1.5 * eps_min
                    and math.isfinite(float(opt.fun))
                )
        else:
            params = tuple(float(v) for v in dist.fit(x_sorted))
            numerical_stable = all(math.isfinite(v) for v in params) and params[-1] > 0.0

        logpdf_vals = dist.logpdf(x_sorted, *params)
        if not np.all(np.isfinite(logpdf_vals)):
            logpdf_vals = np.where(np.isfinite(logpdf_vals), logpdf_vals, -50.0)
        ll = float(np.sum(logpdf_vals))
        cdf_vals = dist.cdf(x_sorted, *params)
        a2 = _anderson_darling_a2_from_cdf(cdf_vals)

        p_analytic = spec["p_analytic"]
        if p_analytic == "normal":
            p_val = _ad_pvalue_normal_stephens(a2, n)
            p_method = "STEPHENS_ANALYTIC"
        elif p_analytic == "expon1p":
            p_val = _ad_pvalue_expon1p_stephens(a2, n)
            p_method = "STEPHENS_ANALYTIC"
        elif p_analytic == "ev":
            p_val = _ad_pvalue_ev_weibull2p_stephens(a2, n)
            p_method = "STEPHENS_ANALYTIC"
        elif p_analytic == "logistic":
            p_val = _ad_pvalue_logistic_stephens(a2, n)
            p_method = "STEPHENS_ANALYTIC"
        else:
            p_val = _bootstrap_ad_pvalue(key, dist, params, n, a2, bootstrap_b=bootstrap_b, seed=seed)
            p_method = "PARAMETRIC_BOOTSTRAP"

        k = spec["k_params"]
        aic = 2.0 * k - 2.0 * ll
        bic = k * math.log(n) - 2.0 * ll

        if len(params) == 2:
            param_dict = {"loc": round(params[0], 6), "scale": round(params[1], 6)}
        else:
            param_dict = {"shape": round(params[0], 6), "loc": round(params[1], 6), "scale": round(params[2], 6)}

        return {
            "distribution": key,
            "label": spec["label"],
            "status": "OK",
            "fit_status": fit_status,
            "degeneracy_reason": degeneracy_reason,
            "params": params,
            "params_named": param_dict,
            "k_params": k,
            "is_3p": spec["is_3p"],
            "base_2p": spec["base_2p"],
            "numerical_stable": bool(numerical_stable),
            "ad_statistic": round(a2, 4),
            "p_value": round(p_val, 4),
            "p_method": p_method,
            "log_likelihood": round(ll, 4),
            "aic": round(aic, 4),
            "bic": round(bic, 4),
            "lrt_stat": None,
            "lrt_p": None,
        }
    except Exception as exc:
        err_status = "DEGENERATE_BOUNDARY_REJECTED" if spec["is_3p"] else "FIT_FAILED"
        return {
            "distribution": key,
            "label": spec["label"],
            "status": err_status,
            "fit_status": err_status,
            "degeneracy_reason": str(exc) if spec["is_3p"] else None,
            "reason": str(exc),
        }


def _transform_box_cox_value(val: float | np.ndarray, lam: float) -> float | np.ndarray:
    """Monotonic Box-Cox transformation `(x^lambda - 1) / lambda` (preserves LSL < Target < USL for all lambda)."""
    if abs(lam) < 1e-9:
        return np.log(val) if isinstance(val, np.ndarray) else math.log(float(val))
    if isinstance(val, np.ndarray):
        return (np.power(val, lam) - 1.0) / lam
    return (math.pow(float(val), lam) - 1.0) / lam


def fit_box_cox_minitab(
    values: Sequence[float],
    lsl: float | None = None,
    usl: float | None = None,
    target: float | None = None,
) -> dict[str, Any]:
    """Fit Minitab Box-Cox transformation (`x > 0`), including rounded lambda in {-2,-1,-0.5,0,0.5,1,2}."""
    x = np.asarray(values, dtype=float).ravel()
    if np.min(x) <= 0.0:
        return {
            "status": "SKIPPED_NON_POSITIVE_DATA",
            "reason": f"Box-Cox requires strictly positive observations (min={float(np.min(x)):.6g} <= 0).",
        }
    if (lsl is not None and lsl <= 0.0) or (usl is not None and usl <= 0.0):
        return {
            "status": "SKIPPED_NON_POSITIVE_SPECS",
            "reason": "Box-Cox capability requires positive specification limits (LSL/USL > 0).",
        }

    _, opt_lam = stats.boxcox(x)
    opt_lam = float(opt_lam)
    grid = [-2.0, -1.0, -0.5, 0.0, 0.5, 1.0, 2.0]
    rounded_lam = min(grid, key=lambda g: abs(g - opt_lam))

    y_opt = np.asarray(_transform_box_cox_value(x, opt_lam), dtype=float)
    y_rnd = np.asarray(_transform_box_cox_value(x, rounded_lam), dtype=float)

    def _norm_ad(arr: np.ndarray) -> tuple[float, float]:
        s = np.sort(arr)
        mu, sd = float(np.mean(s)), max(1e-12, float(np.std(s, ddof=1)))
        a2 = _anderson_darling_a2_from_cdf(stats.norm.cdf(s, loc=mu, scale=sd))
        return a2, _ad_pvalue_normal_stephens(a2, s.size)

    a2_opt, p_opt = _norm_ad(y_opt)
    a2_rnd, p_rnd = _norm_ad(y_rnd)
    # Use Minitab rounded lambda if it passes normality (p > 0.05) and is close, else exact optimal lambda
    use_lam = rounded_lam if (p_rnd > 0.05 and abs(rounded_lam - opt_lam) <= 0.35 and p_rnd >= 0.5 * p_opt) else opt_lam
    y_use = y_rnd if use_lam == rounded_lam else y_opt
    a2_use, p_use = (a2_rnd, p_rnd) if use_lam == rounded_lam else (a2_opt, p_opt)

    return {
        "status": "OK",
        "optimal_lambda": round(opt_lam, 4),
        "rounded_lambda": rounded_lam,
        "selected_lambda": round(use_lam, 4),
        "ad_statistic": round(a2_use, 4),
        "p_value": round(p_use, 4),
        "optimal_ad_p_value": round(p_opt, 4),
        "rounded_ad_p_value": round(p_rnd, 4),
        "transformed_values": y_use.tolist(),
        "lsl_transformed": float(_transform_box_cox_value(lsl, use_lam)) if lsl is not None else None,
        "usl_transformed": float(_transform_box_cox_value(usl, use_lam)) if usl is not None else None,
        "target_transformed": float(_transform_box_cox_value(target, use_lam)) if target is not None else None,
    }


def _apply_johnson_transform(
    val: float | np.ndarray,
    family: str,
    gamma_p: float,
    eta_p: float,
    eps_p: float,
    lam_p: float,
) -> float | np.ndarray:
    arr = np.asarray(val, dtype=float)
    if family == "SU":
        res = gamma_p + eta_p * np.arcsinh((arr - eps_p) / lam_p)
    elif family == "SB":
        u = (arr - eps_p) / (lam_p + eps_p - arr)
        res = gamma_p + eta_p * np.log(u)
    elif family == "SL":
        # lam_p stores sign (+1 for lower bound eps_p, -1 for upper bound eps_p) with monotone increasing orientation
        u = lam_p * (arr - eps_p)
        res = lam_p * (gamma_p + eta_p * np.log(u))
    else:
        raise ValueError(f"Unknown Johnson family {family!r}")
    return float(res) if np.ndim(val) == 0 else res


def fit_johnson_minitab(
    values: Sequence[float],
    lsl: float | None = None,
    usl: float | None = None,
    target: float | None = None,
    p_value_threshold: float = 0.10,
) -> dict[str, Any]:
    """Fit Johnson Transformation (Chou, Polansky & Mason 1998) over z in [0.25, 1.25] maximizing AD p-value."""
    x = np.asarray(values, dtype=float).ravel()
    n = x.size
    if n < 7:
        return {"status": "INSUFFICIENT_DATA", "reason": "Johnson transformation requires n >= 7 observations."}

    x_sorted = np.sort(x)
    best: dict[str, Any] | None = None

    # Minitab order-statistic empirical quantile interpolation `(i - 0.5) / n`
    p_emp = (np.arange(1, n + 1, dtype=float) - 0.5) / float(n)

    for z_val in np.round(np.arange(0.25, 1.255, 0.01), 2):
        probs = stats.norm.cdf([-3.0 * z_val, -z_val, z_val, 3.0 * z_val])
        x_m3, x_m1, x_p1, x_p3 = np.interp(probs, p_emp, x_sorted)
        m = float(x_p3 - x_p1)
        ns = float(x_m1 - x_m3)
        ps = float(x_p1 - x_m1)
        if m <= 1e-11 or ns <= 1e-11 or ps <= 1e-11:
            continue

        qr = (m * ns) / (ps * ps)
        candidates: list[tuple[str, float, float, float, float]] = []

        if qr > 1.0001:
            mp = ps / m
            np_r = ps / ns
            prod = (1.0 + mp) * (1.0 + np_r)
            if prod > 4.00001 and abs(denom_prod := (mp * np_r - 1.0)) > 1e-9 and (mp + np_r - 2.0) > 1e-9:
                ac = math.acosh(0.5 * math.sqrt(prod))
                if ac > 1e-9:
                    eta_p = 2.0 * float(z_val) / ac
                    arg_sh = ((np_r - mp) * math.sqrt(prod - 4.0)) / (2.0 * denom_prod)
                    gamma_p = eta_p * math.asinh(arg_sh)
                    lam_p = (2.0 * ps * math.sqrt(prod - 4.0)) / ((mp + np_r - 2.0) * math.sqrt(mp + np_r + 2.0))
                    eps_p = 0.5 * (x_p1 + x_m1) + (ps * (np_r - mp)) / (2.0 * (mp + np_r - 2.0))
                    if lam_p > 1e-11:
                        candidates.append(("SU", gamma_p, eta_p, eps_p, lam_p))
        elif qr < 0.9999:
            mp = m / ps
            np_r = ns / ps
            prod = (1.0 + mp) * (1.0 + np_r)
            denom_prod = mp * np_r - 1.0
            if prod > 4.00001 and abs(denom_prod) > 1e-9:
                ac = math.acosh(0.5 * math.sqrt(prod))
                rad = (prod - 2.0) ** 2 - 4.0
                if ac > 1e-9 and rad > 0.0:
                    eta_p = float(z_val) / ac
                    arg_sh = ((np_r - mp) * math.sqrt(prod - 4.0)) / (2.0 * denom_prod)
                    gamma_p = eta_p * math.asinh(arg_sh)
                    lam_p = (ps * math.sqrt(rad)) / abs(denom_prod)
                    if denom_prod < 0:
                        # Ensure positive lam_p with proper location
                        lam_p = abs(lam_p)
                    eps_p = 0.5 * (x_p1 + x_m1) - 0.5 * lam_p + (ps * (np_r - mp)) / (2.0 * denom_prod)
                    candidates.append(("SB", gamma_p, eta_p, eps_p, lam_p))

        # Also evaluate SL (lognormal boundary family) when skewed
        if m / ps > 1.01:
            r_sl = m / ps
            eta_p = 2.0 * float(z_val) / math.log(r_sl)
            eps_p = 0.5 * (x_p1 + x_m1) - 0.5 * ps * ((r_sl + 1.0) / (r_sl - 1.0))
            gamma_p = eta_p * math.log((r_sl - 1.0) / (ps * math.sqrt(r_sl)))
            candidates.append(("SL", gamma_p, eta_p, eps_p, 1.0))
        elif ns / ps > 1.01:
            r_sl = ns / ps
            eta_p = 2.0 * float(z_val) / math.log(r_sl)
            eps_p = 0.5 * (x_p1 + x_m1) + 0.5 * ps * ((r_sl + 1.0) / (r_sl - 1.0))
            gamma_p = eta_p * math.log((r_sl - 1.0) / (ps * math.sqrt(r_sl)))
            candidates.append(("SL", gamma_p, eta_p, eps_p, -1.0))

        check_pts = list(x)
        for sp_v in (lsl, usl, target):
            if sp_v is not None:
                check_pts.append(float(sp_v))
        chk_arr = np.asarray(check_pts, dtype=float)

        for fam, g_p, e_p, ep_p, l_p in candidates:
            if fam == "SB" and (np.min(chk_arr) <= ep_p + 1e-11 or np.max(chk_arr) >= ep_p + l_p - 1e-11):
                continue
            if fam == "SL" and np.min(l_p * (chk_arr - ep_p)) <= 1e-11:
                continue
            try:
                z_data = np.asarray(_apply_johnson_transform(x, fam, g_p, e_p, ep_p, l_p), dtype=float)
                if not np.all(np.isfinite(z_data)):
                    continue
                z_sort = np.sort(z_data)
                mu_z = float(np.mean(z_sort))
                sd_z = max(1e-12, float(np.std(z_sort, ddof=1)))
                # Minitab tests transformed series against standard normal / fitted normal AD test
                a2_z = _anderson_darling_a2_from_cdf(stats.norm.cdf(z_sort, loc=mu_z, scale=sd_z))
                p_z = _ad_pvalue_normal_stephens(a2_z, n)
                cand = {
                    "status": "OK",
                    "family": fam,
                    "z_grid_value": float(z_val),
                    "params": {
                        "gamma": round(g_p, 6),
                        "eta": round(e_p, 6),
                        "epsilon": round(ep_p, 6),
                        "lambda": round(l_p, 6),
                    },
                    "ad_statistic": round(a2_z, 4),
                    "p_value": round(p_z, 4),
                    "meets_minitab_0_10_criterion": bool(p_z >= p_value_threshold),
                    "transformed_values": z_data.tolist(),
                    "lsl_transformed": float(_apply_johnson_transform(lsl, fam, g_p, e_p, ep_p, l_p)) if lsl is not None else None,
                    "usl_transformed": float(_apply_johnson_transform(usl, fam, g_p, e_p, ep_p, l_p)) if usl is not None else None,
                    "target_transformed": float(_apply_johnson_transform(target, fam, g_p, e_p, ep_p, l_p)) if target is not None else None,
                }
                if best is None or (p_z, -a2_z) > (best["p_value"], -best["ad_statistic"]):
                    best = cand
            except Exception:
                continue

    if best is None:
        return {"status": "NO_VALID_JOHNSON_FIT", "reason": "No bounded/unbounded Johnson solution satisfied data & spec domain."}
    return best


def identify_distribution_minitab(
    values: Sequence[float],
    lsl: float | None = None,
    usl: float | None = None,
    target: float | None = None,
    bootstrap_b: int = 400,
    seed: int = 42,
) -> dict[str, Any]:
    """Run Minitab Individual Distribution Identification across 14 parametric models + Box-Cox & Johnson."""
    x = np.asarray(values, dtype=float).ravel()
    if x.size < 5 or not np.all(np.isfinite(x)):
        raise ValueError("identify_distribution_minitab requires >= 5 finite numeric observations")
    x_sorted = np.sort(x)
    n = int(x_sorted.size)

    fits: dict[str, dict[str, Any]] = {}
    for spec in _MINITAB_14_SPECS:
        fits[spec["key"]] = _fit_single_distribution(x_sorted, spec, bootstrap_b=bootstrap_b, seed=seed)

    # Compute 3P vs. 2P Likelihood-Ratio Test (2*(ll_3p - ll_2p) ~ chi2(df=1))
    for spec in _MINITAB_14_SPECS:
        if spec["is_3p"] and spec["base_2p"]:
            f3 = fits[spec["key"]]
            f2 = fits[spec["base_2p"]]
            if f3.get("status") == "OK" and f2.get("status") == "OK":
                lrt_stat = max(0.0, 2.0 * (float(f3["log_likelihood"]) - float(f2["log_likelihood"])))
                lrt_p = float(stats.chi2.sf(lrt_stat, df=1))
                f3["lrt_stat"] = round(lrt_stat, 4)
                f3["lrt_p"] = round(lrt_p, 4)
                f3["prefer_over_2p"] = bool(lrt_p < 0.05 and f3.get("numerical_stable", False))
            elif f3.get("status") == "OK":
                f3["prefer_over_2p"] = bool(f3.get("numerical_stable", False))

    box_cox = fit_box_cox_minitab(x, lsl=lsl, usl=usl, target=target)
    johnson = fit_johnson_minitab(x, lsl=lsl, usl=usl, target=target)

    # Ranking: Normal first if Normal AD p > 0.05; otherwise highest p-value (tie-broken by lowest AD, 2P before non-significant 3P)
    valid_models = [m for m in fits.values() if m.get("status") == "OK"]
    eligible_models = [
        m
        for m in valid_models
        if (not m["is_3p"]) or m.get("prefer_over_2p", False)
    ] or valid_models

    ranked = sorted(
        eligible_models,
        key=lambda m: (-float(m["p_value"]), float(m["ad_statistic"]), int(m["k_params"])),
    )

    normal_fit = fits.get("normal", {})
    if normal_fit.get("status") == "OK" and float(normal_fit.get("p_value", 0.0)) > 0.05:
        recommended = "normal"
        rationale = (
            f"Normal distribution is plausible (AD={normal_fit['ad_statistic']}, p={normal_fit['p_value']} > 0.05) -> "
            "standard Normal Sixpack recommended."
        )
    elif ranked and float(ranked[0]["p_value"]) > 0.05:
        top = ranked[0]
        recommended = top["distribution"]
        lrt_note = f", LRT-p vs. 2P = {top['lrt_p']}" if top.get("lrt_p") is not None else ""
        rationale = (
            f"Normality rejected (Normal AD-p={normal_fit.get('p_value')}); best parametric fit: "
            f"{top['label']} (AD={top['ad_statistic']}, p={top['p_value']}{lrt_note}). "
            "Verify against physical failure mechanism and Probability Plot."
        )
    elif johnson.get("status") == "OK" and float(johnson.get("p_value", 0.0)) > 0.05:
        recommended = f"johnson_{johnson['family']}"
        rationale = (
            f"No standard parametric model achieved p > 0.05; Johnson {johnson['family']} transformation achieves "
            f"normality (AD={johnson['ad_statistic']}, p={johnson['p_value']})."
        )
    elif box_cox.get("status") == "OK" and float(box_cox.get("p_value", 0.0)) > 0.05:
        recommended = "box_cox"
        rationale = (
            f"Box-Cox transformation (lambda={box_cox['selected_lambda']}) achieves normality "
            f"(AD={box_cox['ad_statistic']}, p={box_cox['p_value']})."
        )
    else:
        recommended = ranked[0]["distribution"] if ranked else "nonparametric_review_required"
        rationale = (
            "All tested parametric distributions and transformations yielded p <= 0.05 -> check for bimodal mixture (Test 8), "
            "outliers (Test 1), or unstable process streams!"
        )

    sample_size_warning: str | None = None
    if n < 30:
        sample_size_warning = (
            f"LOW_POWER_SMALL_SAMPLE (n={n} < 30): Low statistical power of Anderson-Darling at small n; "
            "non-normality may go undetected -> target n >= 50..125 for a robust capability study."
        )
    elif n > 500:
        sample_size_warning = (
            f"OVERSENSITIVE_LARGE_SAMPLE (n={n} > 500): High statistical power at large n can reject practically negligible "
            "tail deviations at p < 0.05 -> evaluate the Probability Plot visually and physically!"
        )

    all_ranked = sorted(
        valid_models,
        key=lambda m: (-float(m["p_value"]), float(m["ad_statistic"]), int(m["k_params"])),
    )

    return {
        "n": n,
        "min": float(x_sorted[0]),
        "max": float(x_sorted[-1]),
        "recommended_model": recommended,
        "rationale": rationale,
        "sample_size_warning": sample_size_warning,
        "distributions": {k: {kk: vv for kk, vv in v.items() if kk != "params"} for k, v in fits.items()},
        "fitted_params_raw": {k: v["params"] for k, v in fits.items() if v.get("status") == "OK"},
        "ranking": [
            {
                "rank": idx + 1,
                "distribution": m["distribution"],
                "label": m["label"],
                "ad_statistic": m["ad_statistic"],
                "p_value": m["p_value"],
                "p_method": m["p_method"],
                "lrt_p": m["lrt_p"],
                "aic": m["aic"],
                "bic": m["bic"],
                "eligible_3p_gate": (not m["is_3p"]) or bool(m.get("prefer_over_2p", False)),
            }
            for idx, m in enumerate(all_ranked)
        ],
        "transformations": {
            "box_cox": {k: v for k, v in box_cox.items() if k != "transformed_values"},
            "johnson": {k: v for k, v in johnson.items() if k != "transformed_values"},
        },
        "_box_cox_full": box_cox,
        "_johnson_full": johnson,
    }


_SPECIAL_CAUSE_CATALOG: dict[int, dict[str, str]] = {
    1: {
        "diagnosis_code": "BEYOND_3SIGMA_OUTLIER",
        "shopfloor_meaning": "Acute single outlier / special cause (> 3 sigma from center line).",
        "d4_investigation_clue": "Check measurement/recording glitch, tool breakage, raw-material lot jump, startup piece, or power/pressure spike.",
    },
    2: {
        "diagnosis_code": "MEAN_SHIFT_SAME_SIDE",
        "shopfloor_meaning": "Sustained mean shift on one side of the center line.",
        "d4_investigation_clue": "Check new raw-material batch, setup/offset change, fixture reseating, or gauge calibration shift.",
    },
    3: {
        "diagnosis_code": "TREND_DRIFT_MONOTONIC",
        "shopfloor_meaning": "Continuous monotonic trend / process drift (6 points increasing or decreasing).",
        "d4_investigation_clue": "Check progressive tool wear, thermal drift, chemical bath aging, or gradual clamping relaxation.",
    },
    4: {
        "diagnosis_code": "ALTERNATING_SAW_TOOTH",
        "shopfloor_meaning": "Systematic sawtooth oscillation (14 points alternating up and down).",
        "d4_investigation_clue": "Check two alternating spindles/nests/test stations or systematic over-adjustment (process tampering).",
    },
    5: {
        "diagnosis_code": "EARLY_MEDIUM_SHIFT_2OF3_2SIGMA",
        "shopfloor_meaning": "Early warning of moderate process shift (2 of 3 points > 2 sigma on same side).",
        "d4_investigation_clue": "Check incipient tooling wear or fluctuating material feed conditions.",
    },
    6: {
        "diagnosis_code": "PERSISTENT_SMALL_SHIFT_4OF5_1SIGMA",
        "shopfloor_meaning": "Persistent small location shift (4 of 5 points > 1 sigma on same side).",
        "d4_investigation_clue": "Check gradual coolant/ambient shift or minor fixture wear.",
    },
    7: {
        "diagnosis_code": "STRATIFICATION_WIDE_LIMITS",
        "shopfloor_meaning": "ANTI-TRAP Stratification (15 points within +-1 sigma): NOT an ultra-tight process — control limits are artificially inflated!",
        "d4_investigation_clue": "Audit subgroup formation: are multiple cavities/spindles/streams systematically mixed inside EVERY subgroup, inflating sigma_within?",
    },
    8: {
        "diagnosis_code": "MIXTURE_BIMODAL_STREAMS",
        "shopfloor_meaning": "Bimodal mixture (8 points outside +-1 sigma on both sides, avoiding center Zone C).",
        "d4_investigation_clue": "Disaggregate two distinct process streams (e.g., 2 machines, 2 supplier lots, or 2 offset cavities)!",
    },
}


VALID_ALARM_PROFILES = ("standard_rule1", "aiag_core", "full_nelson_8")


def run_special_cause_tests(
    series: Sequence[float],
    center_line: float,
    sigma_step: float,
    *,
    chart_type: str = "I",
    mode: str = "minitab",
    ucl: float | None = None,
    lcl: float | None = None,
    tests_to_run: Sequence[int] | None = None,
    alarm_profile: str | None = None,
) -> dict[str, Any]:
    """Run Minitab / Nelson Special-Cause Tests with Anti-Alert-Fatigue `alarm_profile` (v1.5.0).

    - `alarm_profile='standard_rule1'` (default when `tests_to_run is None`): ONLY Test 1 (>3 sigma) sets
      `process_in_control=False`; hits on Tests 2..8 are returned as calm, non-blocking `diagnostic_hints`.
    - `alarm_profile='aiag_core'`: Tests 1, 2, and 3 trigger instability alarms; Tests 4..8 are `diagnostic_hints`.
    - `alarm_profile='full_nelson_8'`: All 8 Minitab/Nelson tests trigger instability alarms.
    """
    y = np.asarray(series, dtype=float).ravel()
    m_low = mode.strip().lower()
    if m_low not in {"minitab", "aiag"}:
        raise ValueError(f"Unsupported mode {mode!r}; expected 'minitab' or 'aiag'")
    k_same_side = 9 if m_low == "minitab" else 7

    if alarm_profile is None:
        eff_profile = "full_nelson_8" if tests_to_run is not None else "standard_rule1"
    else:
        eff_profile = str(alarm_profile).strip().lower()
        if eff_profile not in VALID_ALARM_PROFILES:
            raise ValueError(f"Unsupported alarm_profile {alarm_profile!r}; expected one of {VALID_ALARM_PROFILES}")

    if eff_profile == "standard_rule1":
        alarm_test_ids = {1}
    elif eff_profile == "aiag_core":
        alarm_test_ids = {1, 2, 3}
    else:
        alarm_test_ids = {1, 2, 3, 4, 5, 6, 7, 8}

    ct = chart_type.strip().upper()
    default_tests = [1, 2, 3, 4] if ct in {"MR", "R", "S"} else [1, 2, 3, 4, 5, 6, 7, 8]
    active_tests = sorted(set(tests_to_run if tests_to_run is not None else default_tests))

    eff_ucl = center_line + 3.0 * sigma_step if ucl is None else float(ucl)
    eff_lcl = center_line - 3.0 * sigma_step if lcl is None else float(lcl)
    step = max(1e-15, float(sigma_step))
    z = (y - center_line) / step
    n = y.size

    violations: dict[int, set[int]] = {t: set() for t in active_tests}

    if 1 in active_tests:
        for i in range(n):
            if y[i] > eff_ucl + 1e-12 or (y[i] < eff_lcl - 1e-12 and (ct in {"I", "XBAR"} or eff_lcl > 0.0)):
                violations[1].add(i)

    if 2 in active_tests and n >= k_same_side:
        for i in range(k_same_side - 1, n):
            win = y[i - k_same_side + 1 : i + 1] - center_line
            if np.all(win > 1e-12) or np.all(win < -1e-12):
                violations[2].add(i)

    if 3 in active_tests and n >= 6:
        for i in range(5, n):
            d = np.diff(y[i - 5 : i + 1])
            if np.all(d > 1e-12) or np.all(d < -1e-12):
                violations[3].add(i)

    if 4 in active_tests and n >= 14:
        for i in range(13, n):
            d = np.diff(y[i - 13 : i + 1])
            if np.all(np.abs(d) > 1e-12) and np.all(np.sign(d[:-1]) * np.sign(d[1:]) < 0):
                violations[4].add(i)

    if 5 in active_tests and n >= 3:
        for i in range(2, n):
            w = z[i - 2 : i + 1]
            if np.sum(w > 2.0) >= 2:
                for idx_local in range(3):
                    if w[idx_local] > 2.0:
                        violations[5].add(i - 2 + idx_local)
            if np.sum(w < -2.0) >= 2:
                for idx_local in range(3):
                    if w[idx_local] < -2.0:
                        violations[5].add(i - 2 + idx_local)

    if 6 in active_tests and n >= 5:
        for i in range(4, n):
            w = z[i - 4 : i + 1]
            if np.sum(w > 1.0) >= 4:
                violations[6].add(i)
            if np.sum(w < -1.0) >= 4:
                violations[6].add(i)

    if 7 in active_tests and n >= 15:
        for i in range(14, n):
            w = z[i - 14 : i + 1]
            if np.all(np.abs(w) < 1.0):
                violations[7].add(i)

    if 8 in active_tests and n >= 8:
        for i in range(7, n):
            w = z[i - 7 : i + 1]
            if np.all(np.abs(w) > 1.0):
                violations[8].add(i)

    all_detected: list[dict[str, Any]] = []
    violated_list: list[dict[str, Any]] = []
    diagnostic_hints: list[dict[str, Any]] = []
    point_to_tests: dict[int, list[int]] = {}
    hint_point_to_tests: dict[int, list[int]] = {}

    for t_id in active_tests:
        idxs = sorted(violations[t_id])
        if idxs:
            meta = _SPECIAL_CAUSE_CATALOG[t_id]
            rule_txt = (
                f"Test 2 ({k_same_side} Punkte gleiche Seite, mode={m_low})"
                if t_id == 2
                else f"Test {t_id}"
            )
            is_alarm = t_id in alarm_test_ids
            entry = {
                "test_id": t_id,
                "rule": rule_txt,
                "indices": idxs,
                "count": len(idxs),
                "classification": "STABILITY_ALARM" if is_alarm else "DIAGNOSTIC_HINT",
                "diagnosis_code": meta["diagnosis_code"],
                "shopfloor_meaning": meta["shopfloor_meaning"],
                "d4_investigation_clue": meta["d4_investigation_clue"],
            }
            all_detected.append(entry)
            if is_alarm:
                violated_list.append(entry)
                for ix in idxs:
                    point_to_tests.setdefault(ix, []).append(t_id)
            else:
                diagnostic_hints.append(entry)
                for ix in idxs:
                    hint_point_to_tests.setdefault(ix, []).append(t_id)

    all_flagged = sorted(point_to_tests.keys())
    all_hint_indices = sorted(hint_point_to_tests.keys())
    in_control = len(violated_list) == 0
    return {
        "chart_type": ct,
        "mode": m_low,
        "alarm_profile": eff_profile,
        "center_line": round(float(center_line), 6),
        "ucl": round(eff_ucl, 6),
        "lcl": round(eff_lcl, 6),
        "sigma_step": round(step, 6),
        "process_in_control": in_control,
        "stability_status": "IN_CONTROL" if in_control else "PROVISIONAL_UNSTABLE_PROCESS",
        "violated_tests": violated_list,
        "diagnostic_hints": diagnostic_hints,
        "all_detected_tests": all_detected,
        "flagged_point_indices": all_flagged,
        "hint_point_indices": all_hint_indices,
        "point_test_labels": {str(k): v for k, v in point_to_tests.items()},
    }


def _normal_capability_core(
    flat: np.ndarray,
    *,
    lsl: float | None,
    usl: float | None,
    target: float | None,
    sigma_within: float,
    sigma_overall: float,
    df_within: float,
    df_overall: float,
    confidence: float = 0.95,
    obs_raw_data: np.ndarray | None = None,
    raw_lsl: float | None = None,
    raw_usl: float | None = None,
) -> dict[str, Any]:
    n = int(flat.size)
    mean = float(np.mean(flat))
    alpha = 1.0 - confidence
    z_two = float(stats.norm.ppf(1.0 - alpha / 2.0))
    z_one = float(stats.norm.ppf(confidence))

    sw = max(1e-15, sigma_within)
    so = max(1e-15, sigma_overall)

    cp = ((usl - lsl) / (6.0 * sw)) if (lsl is not None and usl is not None) else None
    cpl = ((mean - lsl) / (3.0 * sw)) if lsl is not None else None
    cpu = ((usl - mean) / (3.0 * sw)) if usl is not None else None
    cpk_cands = [v for v in (cpl, cpu) if v is not None]
    cpk = min(cpk_cands) if cpk_cands else None

    pp = ((usl - lsl) / (6.0 * so)) if (lsl is not None and usl is not None) else None
    ppl = ((mean - lsl) / (3.0 * so)) if lsl is not None else None
    ppu = ((usl - mean) / (3.0 * so)) if usl is not None else None
    ppk_cands = [v for v in (ppl, ppu) if v is not None]
    ppk = min(ppk_cands) if ppk_cands else None

    cpm: float | None = None
    cpm_ci: dict[str, float] | None = None
    if target is not None and lsl is not None and usl is not None:
        if not (lsl <= target <= usl):
            raise ValueError(f"Target ({target}) must lie within [LSL={lsl}, USL={usl}]")
        # Minitab Taguchi sigma_T uses sqrt(sum((x - T)^2) / N) (or N-1; Minitab Methods uses sqrt(sum((x-T)^2)/N))
        s_t = math.sqrt(float(np.sum((flat - target) ** 2)) / float(n))
        midpoint = 0.5 * (usl + lsl)
        if abs(target - midpoint) <= 1e-12:
            cpm = (usl - lsl) / (6.0 * max(1e-15, s_t))
        else:
            cpm = min(target - lsl, usl - target) / (3.0 * max(1e-15, s_t))
        s_sample = max(1e-15, float(np.std(flat, ddof=1)))
        a_val = (mean - target) / s_sample
        df_cpm = max(1.0, float(n) * ((1.0 + a_val * a_val) ** 2) / (1.0 + 2.0 * a_val * a_val))
        cpm_ci = {
            "lower_95": round(cpm * math.sqrt(float(stats.chi2.ppf(alpha / 2.0, df_cpm)) / df_cpm), 4),
            "upper_95": round(cpm * math.sqrt(float(stats.chi2.ppf(1.0 - alpha / 2.0, df_cpm)) / df_cpm), 4),
            "lower_95_one_sided": round(cpm * math.sqrt(float(stats.chi2.ppf(alpha, df_cpm)) / df_cpm), 4),
        }

    # Confidence intervals (Chi-square for Cp/Pp, Bissell/Minitab for Cpk/Ppk)
    cis: dict[str, dict[str, float] | None] = {"cp": None, "cpk": None, "pp": None, "ppk": None, "cpm": cpm_ci}
    if cp is not None:
        cis["cp"] = {
            "lower_95": round(cp * math.sqrt(float(stats.chi2.ppf(alpha / 2.0, df_within)) / df_within), 4),
            "upper_95": round(cp * math.sqrt(float(stats.chi2.ppf(1.0 - alpha / 2.0, df_within)) / df_within), 4),
            "lower_95_one_sided": round(cp * math.sqrt(float(stats.chi2.ppf(alpha, df_within)) / df_within), 4),
        }
    if cpk is not None:
        se_cpk = math.sqrt(1.0 / (9.0 * n) + (cpk * cpk) / (2.0 * max(1.0, df_within)))
        cis["cpk"] = {
            "lower_95": round(cpk - z_two * se_cpk, 4),
            "upper_95": round(cpk + z_two * se_cpk, 4),
            "lower_95_one_sided": round(cpk - z_one * se_cpk, 4),
        }
    if pp is not None:
        cis["pp"] = {
            "lower_95": round(pp * math.sqrt(float(stats.chi2.ppf(alpha / 2.0, df_overall)) / df_overall), 4),
            "upper_95": round(pp * math.sqrt(float(stats.chi2.ppf(1.0 - alpha / 2.0, df_overall)) / df_overall), 4),
            "lower_95_one_sided": round(pp * math.sqrt(float(stats.chi2.ppf(alpha, df_overall)) / df_overall), 4),
        }
    if ppk is not None:
        se_ppk = math.sqrt(1.0 / (9.0 * n) + (ppk * ppk) / (2.0 * max(1.0, df_overall)))
        cis["ppk"] = {
            "lower_95": round(ppk - z_two * se_ppk, 4),
            "upper_95": round(ppk + z_two * se_ppk, 4),
            "lower_95_one_sided": round(ppk - z_one * se_ppk, 4),
        }

    # PPM & Z.Bench
    obs_arr = obs_raw_data if obs_raw_data is not None else flat
    o_lsl = raw_lsl if obs_raw_data is not None else lsl
    o_usl = raw_usl if obs_raw_data is not None else usl
    obs_below = (float(np.sum(obs_arr < o_lsl)) / n * 1_000_000.0) if o_lsl is not None else 0.0
    obs_above = (float(np.sum(obs_arr > o_usl)) / n * 1_000_000.0) if o_usl is not None else 0.0

    p_w_low = float(stats.norm.cdf(lsl, loc=mean, scale=sw)) if lsl is not None else 0.0
    p_w_high = float(stats.norm.sf(usl, loc=mean, scale=sw)) if usl is not None else 0.0
    p_w_tot = min(1.0, p_w_low + p_w_high)

    p_o_low = float(stats.norm.cdf(lsl, loc=mean, scale=so)) if lsl is not None else 0.0
    p_o_high = float(stats.norm.sf(usl, loc=mean, scale=so)) if usl is not None else 0.0
    p_o_tot = min(1.0, p_o_low + p_o_high)

    z_bench_within = float(stats.norm.ppf(1.0 - np.clip(p_w_tot, 1e-15, 1.0 - 1e-15)))
    z_bench_overall = float(stats.norm.ppf(1.0 - np.clip(p_o_tot, 1e-15, 1.0 - 1e-15)))

    cpk_rounded = round(cpk, 4) if cpk is not None else None
    return {
        "within": {
            "cp": round(cp, 4) if cp is not None else None,
            "cpl": round(cpl, 4) if cpl is not None else None,
            "cpu": round(cpu, 4) if cpu is not None else None,
            "cpk": cpk_rounded,
            "cwk": cpk_rounded,  # AIAG-VDA SPC (July 2026) within-subgroup centering/capability alias
            "z_bench": round(z_bench_within, 4),
        },
        "overall": {
            "pp": round(pp, 4) if pp is not None else None,
            "ppl": round(ppl, 4) if ppl is not None else None,
            "ppu": round(ppu, 4) if ppu is not None else None,
            "ppk": round(ppk, 4) if ppk is not None else None,
            "cpm": round(cpm, 4) if cpm is not None else None,
            "z_bench": round(z_bench_overall, 4),
        },
        "confidence_intervals_95": cis,
        "ppm": {
            "observed": {
                "below_lsl": round(obs_below, 2) if o_lsl is not None else None,
                "above_usl": round(obs_above, 2) if o_usl is not None else None,
                "total": round(obs_below + obs_above, 2),
            },
            "expected_within": {
                "below_lsl": round(p_w_low * 1_000_000.0, 2) if lsl is not None else None,
                "above_usl": round(p_w_high * 1_000_000.0, 2) if usl is not None else None,
                "total": round(p_w_tot * 1_000_000.0, 2),
            },
            "expected_overall": {
                "below_lsl": round(p_o_low * 1_000_000.0, 2) if lsl is not None else None,
                "above_usl": round(p_o_high * 1_000_000.0, 2) if usl is not None else None,
                "total": round(p_o_tot * 1_000_000.0, 2),
            },
        },
    }


def _build_control_charts_payload(
    subs: list[np.ndarray],
    sigma_info: dict[str, Any],
    special_cause_mode: str = "minitab",
    alarm_profile: str = "standard_rule1",
) -> dict[str, Any]:
    """Build Location (I or Xbar) + Dispersion (MR, R, or S) control chart limits and Special-Cause results."""
    is_ind = bool(sigma_info["is_individuals"])
    loc_series = np.asarray(sigma_info["location_series"], dtype=float)
    disp_series = np.asarray(sigma_info["dispersion_series"], dtype=float)
    sw = float(sigma_info["sigma_within"])

    if is_ind:
        w = int(sigma_info["mr_span"] or 2)
        cl_loc = float(np.mean(loc_series))
        loc_chart = run_special_cause_tests(
            loc_series,
            cl_loc,
            sw,
            chart_type="I",
            mode=special_cause_mode,
            alarm_profile=alarm_profile,
        )
        c_mr = get_minitab_constants(w)
        mr_bar = float(np.mean(disp_series))
        ucl_mr = c_mr["D4"] * mr_bar
        lcl_mr = c_mr["D3"] * mr_bar
        sigma_mr = max(1e-15, (ucl_mr - mr_bar) / 3.0)
        disp_chart = run_special_cause_tests(
            disp_series,
            mr_bar,
            sigma_mr,
            chart_type="MR",
            mode=special_cause_mode,
            ucl=ucl_mr,
            lcl=lcl_mr,
            alarm_profile=alarm_profile,
        )
    else:
        max_n = max(g.size for g in subs)
        n_rep = int(round(float(np.mean([g.size for g in subs]))))
        n_rep = max(2, min(25, n_rep))
        cl_loc = float(sigma_info["mean"])
        sigma_xbar = sw / math.sqrt(n_rep)
        loc_chart = run_special_cause_tests(
            loc_series,
            cl_loc,
            sigma_xbar,
            chart_type="XBAR",
            mode=special_cause_mode,
            alarm_profile=alarm_profile,
        )
        cst = get_minitab_constants(n_rep)
        if max_n <= 8:
            r_bar = float(np.mean(disp_series))
            ucl_r = cst["D4"] * r_bar
            lcl_r = cst["D3"] * r_bar
            disp_chart = run_special_cause_tests(
                disp_series,
                r_bar,
                max(1e-15, (ucl_r - r_bar) / 3.0),
                chart_type="R",
                mode=special_cause_mode,
                ucl=ucl_r,
                lcl=lcl_r,
                alarm_profile=alarm_profile,
            )
        else:
            s_bar = float(np.mean(disp_series))
            ucl_s = cst["B4"] * s_bar
            lcl_s = cst["B3"] * s_bar
            disp_chart = run_special_cause_tests(
                disp_series,
                s_bar,
                max(1e-15, (ucl_s - s_bar) / 3.0),
                chart_type="S",
                mode=special_cause_mode,
                ucl=ucl_s,
                lcl=lcl_s,
                alarm_profile=alarm_profile,
            )

    both_in_control = bool(loc_chart["process_in_control"] and disp_chart["process_in_control"])
    return {
        "alarm_profile": alarm_profile,
        "location_chart": {**loc_chart, "series": loc_series.tolist()},
        "dispersion_chart": {**disp_chart, "series": disp_series.tolist()},
        "diagnostic_hints": list(loc_chart.get("diagnostic_hints", [])) + list(disp_chart.get("diagnostic_hints", [])),
        "process_in_control": both_in_control,
        "stability_status": "IN_CONTROL" if both_in_control else "PROVISIONAL_UNSTABLE_PROCESS",
    }


def compute_capability_minitab(
    data: Sequence[float] | Sequence[Sequence[float]],
    *,
    lsl: float | None = None,
    usl: float | None = None,
    target: float | None = None,
    subgroup_size: int = 1,
    mode: str = "normal",
    distribution: str = "normal",
    within_method: str | None = None,
    mr_span: int = 2,
    box_cox_lambda: float | None = None,
    special_cause_mode: str = "minitab",
    alarm_profile: str = "standard_rule1",
    use_unbiasing_constants: bool = True,
    confidence: float = 0.95,
) -> dict[str, Any]:
    """Compute Minitab Process Capability (Normal, Box-Cox, Johnson, Between/Within, or 14-Model Nonnormal)."""
    if lsl is None and usl is None:
        raise ValueError("At least one specification limit (lsl or usl) must be provided")
    if lsl is not None and usl is not None and usl <= lsl:
        raise ValueError(f"usl ({usl}) must be strictly greater than lsl ({lsl})")
    prof_clean = str(alarm_profile).strip().lower()
    if prof_clean not in VALID_ALARM_PROFILES:
        raise ValueError(f"Unsupported alarm_profile {alarm_profile!r}; expected one of {VALID_ALARM_PROFILES}")

    flat, subs, equal_sizes = _normalize_subgroups(data, subgroup_size=subgroup_size)
    n_total = int(flat.size)
    mode_clean = mode.strip().lower()
    if mode_clean not in {"normal", "box_cox", "johnson", "between_within", "nonnormal"}:
        raise ValueError(f"Unsupported mode {mode!r}; expected normal, box_cox, johnson, between_within, or nonnormal")

    # Baseline normal AD check on raw data
    x_sorted = np.sort(flat)
    s_raw = max(1e-12, float(np.std(x_sorted, ddof=1)))
    ad_norm = _anderson_darling_a2_from_cdf(stats.norm.cdf(x_sorted, loc=float(np.mean(x_sorted)), scale=s_raw))
    p_norm = _ad_pvalue_normal_stephens(ad_norm, n_total)

    if mode_clean in {"normal", "between_within"}:
        sig = estimate_sigma_minitab(
            subs if len(subs) < flat.size else flat,
            subgroup_size=1,
            within_method=within_method,
            mr_span=mr_span,
            use_unbiasing_constants=use_unbiasing_constants,
        )
        charts = _build_control_charts_payload(
            subs,
            sig,
            special_cause_mode=special_cause_mode,
            alarm_profile=prof_clean,
        )
        cap_within_sigma = sig["sigma_total_bw"] if mode_clean == "between_within" else sig["sigma_within"]
        core = _normal_capability_core(
            flat,
            lsl=lsl,
            usl=usl,
            target=target,
            sigma_within=cap_within_sigma,
            sigma_overall=sig["sigma_overall"],
            df_within=sig["df_within"],
            df_overall=sig["df_overall"],
            confidence=confidence,
        )
        return {
            "mode": mode_clean,
            "distribution": "normal",
            "alarm_profile": prof_clean,
            "n_total": n_total,
            "k_subgroups": len(subs),
            "specs": {"lsl": lsl, "usl": usl, "target": target},
            "sigma": sig,
            "normality_test": {"ad_statistic": round(ad_norm, 4), "p_value": round(p_norm, 4), "plausible_0_05": bool(p_norm > 0.05)},
            "control_charts": charts,
            "diagnostic_hints": charts["diagnostic_hints"],
            "process_in_control": charts["process_in_control"],
            "stability_status": charts["stability_status"],
            **core,
            "_raw_flat": flat.tolist(),
            "_subgroups": [g.tolist() for g in subs],
        }

    if mode_clean == "box_cox":
        bc = fit_box_cox_minitab(flat, lsl=lsl, usl=usl, target=target)
        if bc.get("status") != "OK":
            raise ValueError(f"Box-Cox transformation unavailable: {bc.get('reason')}")
        lam = float(box_cox_lambda) if box_cox_lambda is not None else float(bc["selected_lambda"])
        t_subs = [np.asarray(_transform_box_cox_value(g, lam), dtype=float) for g in subs]
        t_flat = np.concatenate(t_subs)
        lsl_t = float(_transform_box_cox_value(lsl, lam)) if lsl is not None else None
        usl_t = float(_transform_box_cox_value(usl, lam)) if usl is not None else None
        tgt_t = float(_transform_box_cox_value(target, lam)) if target is not None else None

        sig_t = estimate_sigma_minitab(
            t_subs if len(t_subs) < t_flat.size else t_flat,
            subgroup_size=1,
            within_method=within_method,
            mr_span=mr_span,
            use_unbiasing_constants=use_unbiasing_constants,
        )
        charts_t = _build_control_charts_payload(
            t_subs,
            sig_t,
            special_cause_mode=special_cause_mode,
            alarm_profile=prof_clean,
        )
        core_t = _normal_capability_core(
            t_flat,
            lsl=lsl_t,
            usl=usl_t,
            target=tgt_t,
            sigma_within=sig_t["sigma_within"],
            sigma_overall=sig_t["sigma_overall"],
            df_within=sig_t["df_within"],
            df_overall=sig_t["df_overall"],
            confidence=confidence,
            obs_raw_data=flat,
            raw_lsl=lsl,
            raw_usl=usl,
        )
        t_sort = np.sort(t_flat)
        ad_t = _anderson_darling_a2_from_cdf(stats.norm.cdf(t_sort, loc=float(np.mean(t_sort)), scale=max(1e-12, float(np.std(t_sort, ddof=1)))))
        p_t = _ad_pvalue_normal_stephens(ad_t, n_total)
        return {
            "mode": "box_cox",
            "distribution": f"box_cox(lambda={lam})",
            "alarm_profile": prof_clean,
            "n_total": n_total,
            "k_subgroups": len(t_subs),
            "specs": {"lsl": lsl, "usl": usl, "target": target, "lsl_transformed": lsl_t, "usl_transformed": usl_t, "target_transformed": tgt_t},
            "transformation": {k: v for k, v in bc.items() if k != "transformed_values"},
            "sigma": sig_t,
            "normality_test": {"ad_statistic": round(ad_t, 4), "p_value": round(p_t, 4), "plausible_0_05": bool(p_t > 0.05), "raw_normal_p_value": round(p_norm, 4)},
            "control_charts": charts_t,
            "diagnostic_hints": charts_t["diagnostic_hints"],
            "process_in_control": charts_t["process_in_control"],
            "stability_status": charts_t["stability_status"],
            **core_t,
            "_raw_flat": t_flat.tolist(),
            "_subgroups": [g.tolist() for g in t_subs],
        }

    if mode_clean == "johnson":
        jn = fit_johnson_minitab(flat, lsl=lsl, usl=usl, target=target)
        if jn.get("status") != "OK":
            raise ValueError(f"Johnson transformation unavailable: {jn.get('reason')}")
        fam = jn["family"]
        prm = jn["params"]
        t_subs = [
            np.asarray(_apply_johnson_transform(g, fam, prm["gamma"], prm["eta"], prm["epsilon"], prm["lambda"]), dtype=float)
            for g in subs
        ]
        t_flat = np.concatenate(t_subs)
        lsl_t = jn["lsl_transformed"]
        usl_t = jn["usl_transformed"]
        tgt_t = jn["target_transformed"]

        sig_t = estimate_sigma_minitab(
            t_subs if len(t_subs) < t_flat.size else t_flat,
            subgroup_size=1,
            within_method=within_method,
            mr_span=mr_span,
            use_unbiasing_constants=use_unbiasing_constants,
        )
        charts_t = _build_control_charts_payload(
            t_subs,
            sig_t,
            special_cause_mode=special_cause_mode,
            alarm_profile=prof_clean,
        )
        core_t = _normal_capability_core(
            t_flat,
            lsl=lsl_t,
            usl=usl_t,
            target=tgt_t,
            sigma_within=sig_t["sigma_within"],
            sigma_overall=sig_t["sigma_overall"],
            df_within=sig_t["df_within"],
            df_overall=sig_t["df_overall"],
            confidence=confidence,
            obs_raw_data=flat,
            raw_lsl=lsl,
            raw_usl=usl,
        )
        return {
            "mode": "johnson",
            "distribution": f"johnson_{fam}",
            "alarm_profile": prof_clean,
            "n_total": n_total,
            "k_subgroups": len(t_subs),
            "specs": {"lsl": lsl, "usl": usl, "target": target, "lsl_transformed": lsl_t, "usl_transformed": usl_t, "target_transformed": tgt_t},
            "transformation": {k: v for k, v in jn.items() if k != "transformed_values"},
            "sigma": sig_t,
            "normality_test": {"ad_statistic": jn["ad_statistic"], "p_value": jn["p_value"], "plausible_0_05": bool(jn["p_value"] > 0.05), "raw_normal_p_value": round(p_norm, 4)},
            "control_charts": charts_t,
            "diagnostic_hints": charts_t["diagnostic_hints"],
            "process_in_control": charts_t["process_in_control"],
            "stability_status": charts_t["stability_status"],
            **core_t,
            "_raw_flat": t_flat.tolist(),
            "_subgroups": [g.tolist() for g in t_subs],
        }

    # mode_clean == "nonnormal": fit specified distribution from _MINITAB_14_SPECS
    dist_key = distribution.strip().lower()
    spec = next((s for s in _MINITAB_14_SPECS if s["key"] == dist_key), None)
    if spec is None:
        raise ValueError(f"Unknown nonnormal distribution {distribution!r}; expected one of {[s['key'] for s in _MINITAB_14_SPECS]}")

    fit_res = _fit_single_distribution(x_sorted, spec)
    degenerate_3p_fallback: dict[str, Any] | None = None
    if spec["is_3p"] and (
        fit_res.get("fit_status") == "DEGENERATE_BOUNDARY_REJECTED"
        or fit_res.get("status") != "OK"
    ):
        degen_reason = fit_res.get("degeneracy_reason") or fit_res.get("reason") or "3P boundary/tail degeneracy"
        base_2p_key = spec.get("base_2p")
        base_2p_spec = next((s for s in _MINITAB_14_SPECS if s["key"] == base_2p_key), None) if base_2p_key else None
        if base_2p_spec is not None and float(x_sorted[0]) > 0.0:
            fit_2p = _fit_single_distribution(x_sorted, base_2p_spec)
            if fit_2p.get("status") == "OK":
                degenerate_3p_fallback = {
                    "triggered": True,
                    "requested_distribution": dist_key,
                    "fit_status": "DEGENERATE_BOUNDARY_REJECTED",
                    "fallback_model": base_2p_key,
                    "reason": degen_reason,
                }
                spec = base_2p_spec
                dist_key = str(base_2p_key)
                fit_res = fit_2p
        if degenerate_3p_fallback is None:
            jn_check = fit_johnson_minitab(flat, lsl=lsl, usl=usl, target=target)
            if jn_check.get("status") == "OK":
                jn_res = compute_capability_minitab(
                    data,
                    lsl=lsl,
                    usl=usl,
                    target=target,
                    subgroup_size=subgroup_size,
                    mode="johnson",
                    within_method=within_method,
                    mr_span=mr_span,
                    special_cause_mode=special_cause_mode,
                    alarm_profile=prof_clean,
                    use_unbiasing_constants=use_unbiasing_constants,
                    confidence=confidence,
                )
                jn_res["fit_status"] = "DEGENERATE_BOUNDARY_REJECTED"
                jn_res["degenerate_3p_fallback"] = {
                    "triggered": True,
                    "requested_distribution": dist_key,
                    "fit_status": "DEGENERATE_BOUNDARY_REJECTED",
                    "fallback_model": jn_res["distribution"],
                    "reason": degen_reason,
                }
                return jn_res
            # Last-resort normal fallback so Ppk is never NaN/Inf
            nm_res = compute_capability_minitab(
                data,
                lsl=lsl,
                usl=usl,
                target=target,
                subgroup_size=subgroup_size,
                mode="normal",
                within_method=within_method,
                mr_span=mr_span,
                special_cause_mode=special_cause_mode,
                alarm_profile=prof_clean,
                use_unbiasing_constants=use_unbiasing_constants,
                confidence=confidence,
            )
            nm_res["fit_status"] = "DEGENERATE_BOUNDARY_REJECTED"
            nm_res["degenerate_3p_fallback"] = {
                "triggered": True,
                "requested_distribution": dist_key,
                "fit_status": "DEGENERATE_BOUNDARY_REJECTED",
                "fallback_model": "normal",
                "reason": degen_reason,
            }
            return nm_res

    if fit_res.get("status") != "OK":
        raise ValueError(f"Distribution fit failed for {dist_key}: {fit_res.get('reason')}")
    scipy_dist = spec["dist"]
    params = fit_res["params"]

    # Control charts on raw observations/subgroups for stability check
    sig_raw = estimate_sigma_minitab(
        subs if len(subs) < flat.size else flat,
        subgroup_size=1,
        within_method=within_method,
        mr_span=mr_span,
        use_unbiasing_constants=use_unbiasing_constants,
    )
    charts_raw = _build_control_charts_payload(
        subs,
        sig_raw,
        special_cause_mode=special_cause_mode,
        alarm_profile=prof_clean,
    )

    # ISO 22514-2 Quantile Method (.G)
    x_0135 = float(scipy_dist.ppf(0.0013498980316300935, *params))
    x_5000 = float(scipy_dist.ppf(0.50, *params))
    x_99865 = float(scipy_dist.ppf(0.9986501019683699, *params))

    pp_g = ((usl - lsl) / max(1e-15, x_99865 - x_0135)) if (lsl is not None and usl is not None) else None
    ppl_g = ((x_5000 - lsl) / max(1e-15, x_5000 - x_0135)) if lsl is not None else None
    ppu_g = ((usl - x_5000) / max(1e-15, x_99865 - x_5000)) if usl is not None else None
    ppk_g_cands = [v for v in (ppl_g, ppu_g) if v is not None]
    ppk_g = min(ppk_g_cands) if ppk_g_cands else None

    # Minitab Z-Score / Bothe Method (.Z)
    p_low = float(scipy_dist.cdf(lsl, *params)) if lsl is not None else 0.0
    p_high = float(1.0 - scipy_dist.cdf(usl, *params)) if usl is not None else 0.0
    p_tot = min(1.0, max(0.0, p_low + p_high))

    z_lsl = float(stats.norm.ppf(1.0 - np.clip(p_low, 1e-15, 1.0 - 1e-15))) if lsl is not None else None
    z_usl = float(stats.norm.ppf(1.0 - np.clip(p_high, 1e-15, 1.0 - 1e-15))) if usl is not None else None
    z_bench_ov = float(stats.norm.ppf(1.0 - np.clip(p_tot, 1e-15, 1.0 - 1e-15)))

    ppl_z = (z_lsl / 3.0) if z_lsl is not None else None
    ppu_z = (z_usl / 3.0) if z_usl is not None else None
    ppk_z_cands = [v for v in (ppl_z, ppu_z) if v is not None]
    ppk_z = min(ppk_z_cands) if ppk_z_cands else None
    pp_z = ((z_usl + z_lsl) / 6.0) if (z_lsl is not None and z_usl is not None) else None

    obs_below = (float(np.sum(flat < lsl)) / n_total * 1_000_000.0) if lsl is not None else 0.0
    obs_above = (float(np.sum(flat > usl)) / n_total * 1_000_000.0) if usl is not None else 0.0

    return {
        "mode": "nonnormal",
        "distribution": dist_key,
        "distribution_label": spec["label"],
        "alarm_profile": prof_clean,
        "fit_status": "DEGENERATE_BOUNDARY_REJECTED" if degenerate_3p_fallback else fit_res.get("fit_status", "OK"),
        "degenerate_3p_fallback": degenerate_3p_fallback,
        "fitted_params": fit_res["params_named"],
        "_fitted_params_tuple": params,
        "n_total": n_total,
        "k_subgroups": len(subs),
        "specs": {"lsl": lsl, "usl": usl, "target": target},
        "quantiles_iso_22514_2": {
            "x_0_135_pct": round(x_0135, 6),
            "x_50_pct_median": round(x_5000, 6),
            "x_99_865_pct": round(x_99865, 6),
        },
        "sigma": sig_raw,
        "goodness_of_fit": {
            "ad_statistic": fit_res["ad_statistic"],
            "p_value": fit_res["p_value"],
            "p_method": fit_res["p_method"],
            "plausible_0_05": bool(fit_res["p_value"] > 0.05),
            "raw_normal_p_value": round(p_norm, 4),
        },
        "control_charts": charts_raw,
        "diagnostic_hints": charts_raw["diagnostic_hints"],
        "process_in_control": charts_raw["process_in_control"],
        "stability_status": charts_raw["stability_status"],
        # Minitab Honesty Rule: Nonnormal without transformation reports ONLY Overall capability; Within (Cp/Cpk/Cwk) is None
        "within": {
            "cp": None,
            "cpl": None,
            "cpu": None,
            "cpk": None,
            "cwk": None,
            "z_bench": None,
            "note": "NOT_APPLICABLE_FOR_UNTRANSFORMED_NONNORMAL",
        },
        "overall": {
            "pp": round(pp_g, 4) if pp_g is not None else None,
            "ppl": round(ppl_g, 4) if ppl_g is not None else None,
            "ppu": round(ppu_g, 4) if ppu_g is not None else None,
            "ppk": round(ppk_g, 4) if ppk_g is not None else None,
            "cpm": None,
            "z_bench": round(z_bench_ov, 4),
            "iso_quantile_method": {
                "pp_g": round(pp_g, 4) if pp_g is not None else None,
                "ppl_g": round(ppl_g, 4) if ppl_g is not None else None,
                "ppu_g": round(ppu_g, 4) if ppu_g is not None else None,
                "ppk_g": round(ppk_g, 4) if ppk_g is not None else None,
            },
            "z_score_method": {
                "pp_z": round(pp_z, 4) if pp_z is not None else None,
                "ppl_z": round(ppl_z, 4) if ppl_z is not None else None,
                "ppu_z": round(ppu_z, 4) if ppu_z is not None else None,
                "ppk_z": round(ppk_z, 4) if ppk_z is not None else None,
                "z_lsl": round(z_lsl, 4) if z_lsl is not None else None,
                "z_usl": round(z_usl, 4) if z_usl is not None else None,
                "z_bench": round(z_bench_ov, 4),
            },
        },
        "confidence_intervals_95": {"cp": None, "cpk": None, "pp": None, "ppk": None, "cpm": None},
        "ppm": {
            "observed": {
                "below_lsl": round(obs_below, 2) if lsl is not None else None,
                "above_usl": round(obs_above, 2) if usl is not None else None,
                "total": round(obs_below + obs_above, 2),
            },
            "expected_within": None,
            "expected_overall": {
                "below_lsl": round(p_low * 1_000_000.0, 2) if lsl is not None else None,
                "above_usl": round(p_high * 1_000_000.0, 2) if usl is not None else None,
                "total": round(p_tot * 1_000_000.0, 2),
            },
        },
        "_raw_flat": flat.tolist(),
        "_subgroups": [g.tolist() for g in subs],
    }
