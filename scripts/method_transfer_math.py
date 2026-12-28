#!/usr/bin/env python3
"""Method-transfer arithmetic for research peptide analytical procedures.

Closed-form helpers:

  * pooled standard deviation of two laboratories
  * variance ratio (F) with an exact upper-tail quantile computed here
  * two-sample t comparison of laboratory means, p-value and CI half-width
  * equivalence (two one-sided style) verdict against a pre-declared delta
  * sample size for equal groups at a stated power
  * variance components: repeatability s_r, between-lab s_L, reproducibility s_R
  * confidence interval half-width vs prediction interval half-width
  * power of a two-sided test under the normal approximation

Quantiles are computed by inverting the regularised incomplete beta function
(Numerical Recipes betacf continued fraction + bisection) so no scipy is needed.
Run `python3 method_transfer_math.py --selftest` for the anchor assertions.
"""
import math
import sys

# ---------------------------------------------------------------- beta / quantiles


def _betacf(a, b, x):
    """Continued fraction for the incomplete beta function (Lentz)."""
    tiny = 1e-30
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1.0 / d
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 3e-16:
            break
    return h


def betainc(a, b, x):
    """Regularised incomplete beta I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(lbeta + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def normal_cdf(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def normal_ppf(p):
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if normal_cdf(mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def t_cdf(t, df):
    """CDF of Student's t."""
    x = df / (df + t * t)
    p_two = betainc(df / 2.0, 0.5, x)
    if t >= 0:
        return 1.0 - p_two / 2.0
    return p_two / 2.0


def t_ppf(p, df):
    """Inverse t CDF by bisection on t (handles p in (0,1))."""
    lo, hi = -100.0, 100.0
    for _ in range(300):
        mid = (lo + hi) / 2.0
        if t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def t_two_sided_p(t, df):
    return 2.0 * (1.0 - t_cdf(abs(t), df))


def f_cdf(f, d1, d2):
    if f <= 0:
        return 0.0
    x = (d1 * f) / (d1 * f + d2)
    return betainc(d1 / 2.0, d2 / 2.0, x)


def f_ppf(p, d1, d2):
    lo, hi = 1e-9, 1e5
    for _ in range(300):
        mid = (lo + hi) / 2.0
        if f_cdf(mid, d1, d2) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


# ---------------------------------------------------------------- transfer helpers


def pooled_sd(s1, n1, s2, n2):
    return math.sqrt(((n1 - 1) * s1 * s1 + (n2 - 1) * s2 * s2) / (n1 + n2 - 2))


def variance_ratio(s1, s2):
    """F as larger/smaller so it is always >= 1."""
    a, b = s1 * s1, s2 * s2
    return max(a, b) / min(a, b)


def two_lab_compare(mean1, s1, n1, mean2, s2, n2, alpha=0.05):
    """Two-sided pooled t comparison of two laboratory means."""
    diff = mean1 - mean2
    sp = pooled_sd(s1, n1, s2, n2)
    se = sp * math.sqrt(1.0 / n1 + 1.0 / n2)
    df = n1 + n2 - 2
    t = abs(diff) / se if se > 0 else float("inf")
    p = t_two_sided_p(t, df)
    half = t_ppf(1.0 - alpha / 2.0, df) * se
    return {
        "difference": diff,
        "pooled_sd": sp,
        "se": se,
        "df": df,
        "t": t,
        "p": p,
        "ci_half": half,
        "ci_low": diff - half,
        "ci_high": diff + half,
    }


def equivalence_at(compare, delta):
    """TOST-style verdict on the returned two-sided (1-alpha) CI."""
    return abs(compare["ci_low"]) < delta and abs(compare["ci_high"]) < delta


def sample_size_per_group(sigma, delta, alpha=0.05, power=0.80):
    """Equal-size two-group comparison at a fixed margin (normal approximation)."""
    z_a = normal_ppf(1.0 - alpha)
    z_b = normal_ppf(power)
    return 2.0 * ((z_a + z_b) ** 2) * (sigma / delta) ** 2


def repeatability_limit(sr):
    return 2.8 * sr


def reproducibility_limit(sr, sL):
    return 2.8 * math.sqrt(sr * sr + sL * sL)


def variance_components(sr, sL):
    sR = math.sqrt(sr * sr + sL * sL)
    return {"s_r": sr, "s_L": sL, "s_R": sR, "pct_lab": 100.0 * sL * sL / (sR * sR)}


def ci_half(s, n, level=0.95):
    return t_ppf(1.0 - (1.0 - level) / 2.0, n - 1) * s / math.sqrt(n)


def prediction_half(s, n, level=0.95):
    return t_ppf(1.0 - (1.0 - level) / 2.0, n - 1) * s * math.sqrt(1.0 + 1.0 / n)


def power_two_sided(diff, sigma, n_per_group, alpha=0.05):
    """Normal approximation, ignoring the df of the t reference distribution."""
    se = sigma * math.sqrt(2.0 / n_per_group)
    z = normal_ppf(1.0 - alpha / 2.0)
    return normal_cdf(diff / se - z) + normal_cdf(-diff / se - z)


# ---------------------------------------------------------------- selftest

ANCHORS = [
    # (label, computed, expected, tol)
    ("t(0.975, 10)", t_ppf(0.975, 10), 2.2281, 1e-3),
    ("t(0.95, 5)", t_ppf(0.95, 5), 2.0150, 1e-3),
    ("t(0.975, 4)", t_ppf(0.975, 4), 2.7764, 1e-3),
    ("F(0.95;5,5)", f_ppf(0.95, 5, 5), 5.0503, 2e-3),
    ("F(0.95;10,10)", f_ppf(0.95, 10, 10), 2.9782, 2e-3),
    ("F(0.95;5,10)", f_ppf(0.95, 5, 10), 3.3258, 2e-3),
    ("z(0.95)", normal_ppf(0.95), 1.6449, 1e-4),
    ("z(0.80)", normal_ppf(0.80), 0.8416, 1e-4),
]


def selftest():
    fails = 0
    for label, got, exp, tol in ANCHORS:
        ok = abs(got - exp) <= tol
        fails += 0 if ok else 1
        print(f"{'ok ' if ok else 'FAIL'} {label}: {got:.4f} (anchor {exp})")

    # pooled sd of two labs, n=6 each
    sp = pooled_sd(0.42, 6, 0.61, 6)
    ok = abs(sp - math.sqrt((5 * 0.42 ** 2 + 5 * 0.61 ** 2) / 10)) < 1e-12
    fails += 0 if ok else 1
    print(f"{'ok ' if ok else 'FAIL'} pooled_sd(0.42,6,0.61,6) = {sp:.4f}")

    # F ratio: 0.61 vs 0.42
    f = variance_ratio(0.61, 0.42)
    ok = abs(f - (0.61 ** 2) / (0.42 ** 2)) < 1e-12 and f >= 1.0
    fails += 0 if ok else 1
    print(f"{'ok ' if ok else 'FAIL'} F ratio 0.61 vs 0.42 = {f:.4f} (crit 5.05 at 5,5)")

    # two-lab comparison anchor: means 99.12 vs 98.74, s 0.42/0.61, n=6
    c = two_lab_compare(99.12, 0.42, 6, 98.74, 0.61, 6)
    ok = (abs(c["difference"] - 0.38) < 1e-12 and abs(c["se"] - sp * math.sqrt(1 / 3)) < 1e-12
          and c["df"] == 10 and abs(c["t"] - 0.38 / (sp * math.sqrt(1 / 3))) < 1e-12)
    fails += 0 if ok else 1
    print(f"{'ok ' if ok else 'FAIL'} two-lab: diff={c['difference']:.3f} se={c['se']:.4f} "
          f"t={c['t']:.4f} df={c['df']} p={c['p']:.4f} ci_half={c['ci_half']:.4f}")

    # equivalence verdict is decided by delta alone: the same CI passes only when
    # delta exceeds the larger absolute bound (here |ci_low| = 0.294, ci_high = 1.054)
    bound = max(abs(c["ci_low"]), abs(c["ci_high"]))
    ok = (not equivalence_at(c, 0.5)) and (not equivalence_at(c, 1.0)) and equivalence_at(c, bound + 0.01)
    fails += 0 if ok else 1
    print(f"{'ok ' if ok else 'FAIL'} equivalence: edge={bound:.4f}; delta 0.5 -> "
          f"{equivalence_at(c, 0.5)}, 1.0 -> {equivalence_at(c, 1.0)}, "
          f"{bound + 0.01:.3f} -> {equivalence_at(c, bound + 0.01)}")

    # sample size: sigma=0.5, delta=1.0, 80 % power -> 3.09 per group -> ceil 4
    n = sample_size_per_group(0.5, 1.0, 0.05, 0.80)
    ok = abs(n - 12.3655 * 0.25) < 5e-3
    fails += 0 if ok else 1
    print(f"{'ok ' if ok else 'FAIL'} sample size sigma=0.5 delta=1.0 80%: {n:.4f} per group")

    # variance components
    vc = variance_components(0.45, 0.30)
    ok = abs(vc["s_R"] - math.sqrt(0.45 ** 2 + 0.30 ** 2)) < 1e-12 and abs(vc["pct_lab"] - 30.7692) < 1e-3
    fails += 0 if ok else 1
    print(f"{'ok ' if ok else 'FAIL'} s_R={vc['s_R']:.4f} pct_lab={vc['pct_lab']:.4f} "
          f"r={repeatability_limit(0.45):.3f} R={reproducibility_limit(0.45, 0.30):.3f}")

    # prediction interval wider than CI and ratio grows as n grows
    r6 = prediction_half(0.53, 6) / ci_half(0.53, 6)
    r20 = prediction_half(0.53, 20) / ci_half(0.53, 20)
    ok = r20 > r6 > 1.0
    fails += 0 if ok else 1
    print(f"{'ok ' if ok else 'FAIL'} PI/CI ratio n=6 {r6:.4f} < n=20 {r20:.4f}")

    # power monotone in n
    p1 = power_two_sided(1.0, 0.5, 4)
    p2 = power_two_sided(1.0, 0.5, 13)
    ok = p2 > p1 and abs(power_two_sided(0.0, 0.5, 6, 0.05) - 0.05) < 1e-6
    fails += 0 if ok else 1
    print(f"{'ok ' if ok else 'FAIL'} power(d=1,sigma=0.5): n=4 {p1:.4f} < n=13 {p2:.4f}; "
          f"null power {power_two_sided(0.0, 0.5, 6):.4f}")

    print(f"\n{'ALL OK' if fails == 0 else str(fails) + ' FAILED'} ({len(ANCHORS) + 7} checks)")
    return 1 if fails else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    print(__doc__)
