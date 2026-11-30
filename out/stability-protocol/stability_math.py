#!/usr/bin/env python3
"""Stability protocol arithmetic - command line calculator.

Usage:
  stability_math.py --t90 --order first --k 0.01
  stability_math.py --t90 --order zero --k 1.0
  stability_math.py --bracket --levels 4
  stability_math.py --allowed --long-term 12 [--significant-change]
  stability_math.py --selftest
"""
import argparse
import math

T95 = {1: 6.314, 2: 2.920, 3: 2.353, 4: 2.132, 5: 2.015, 6: 1.943, 7: 1.895,
       8: 1.860, 9: 1.833, 10: 1.812, 11: 1.796, 12: 1.782, 13: 1.771, 14: 1.761,
       15: 1.753, 16: 1.746, 17: 1.740, 18: 1.734, 19: 1.729, 20: 1.725}


def t90_first(k):
    return math.log(1 / 0.9) / k


def t90_zero(k_pct):
    return 10.0 / k_pct


def bracket(levels, timepoints=6):
    full = levels * timepoints
    sparse = 2 * timepoints
    return full, sparse, 100 * (1 - 2 / levels)


def allowed(long_term, significant_change=False):
    if significant_change:
        return long_term + 3
    return min(2 * long_term, long_term + 12)


def ols(pts):
    n = len(pts)
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    sxx = sum((p[0] - mx) ** 2 for p in pts)
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pts)
    slope = sxy / sxx
    b = my - slope * mx
    sse = sum((p[1] - (b + slope * p[0])) ** 2 for p in pts)
    df = n - 2
    se = math.sqrt(sse / df) / math.sqrt(sxx)
    return slope, se, df


def shelf_life(pts, spec_loss=5.0):
    slope, se, df = ols(pts)
    t = T95[max(1, min(20, df))]
    point = spec_loss / abs(slope) if slope < 0 else None
    lower = slope - t * se
    bound = spec_loss / abs(lower) if lower < 0 else None
    return point, bound, slope, se


def selftest():
    checks = []
    checks.append(("t90 first-order k=0.01 = 10.536", abs(t90_first(0.01) - 10.5361) < 1e-3))
    checks.append(("t90 first-order k=0.05 = 2.107", abs(t90_first(0.05) - 2.1072) < 1e-3))
    checks.append(("t90 zero-order 1%/mo = 10", abs(t90_zero(1.0) - 10.0) < 1e-12))
    checks.append(("90% remaining at t90", abs(100 * math.exp(-0.02 * t90_first(0.02)) - 90.0) < 1e-6))
    full, sparse, saving = bracket(3)
    checks.append(("bracket 3 levels saves 33.3%", abs(saving - 33.3333) < 1e-3 and full == 18 and sparse == 12))
    checks.append(("bracket 5 levels saves 60%", abs(bracket(5)[2] - 60.0) < 1e-9))
    checks.append(("allowed 12m no change = 24", allowed(12) == 24))
    checks.append(("allowed 18m no change = 30", allowed(18) == 30))
    checks.append(("allowed 36m capped at +12", allowed(36) == 48))
    checks.append(("allowed 6m with change = 9", allowed(6, True) == 9))
    # perfect line: slope -0.25, no residual -> se 0, bound == point
    pts = [(t, 100 - 0.25 * t) for t in (0, 3, 6, 9, 12)]
    point, bound, slope, se = shelf_life(pts)
    checks.append(("perfect line slope -0.25", abs(slope + 0.25) < 1e-9))
    checks.append(("perfect line shelf life 20", abs(point - 20.0) < 1e-9))
    checks.append(("zero residual -> bound == point", abs(bound - point) < 1e-6))
    # perturb one point: bound must fall below the point estimate
    pts2 = list(pts)
    pts2[4] = (12, 100 - 0.25 * 12 - 1.2)
    point2, bound2, _, _ = shelf_life(pts2)
    checks.append(("noise pulls bound below point", bound2 < point2))
    ok = True
    for name, passed in checks:
        print(("PASS " if passed else "FAIL ") + name)
        ok = ok and passed
    print(f"selftest {'ok' if ok else 'FAILED'} ({sum(1 for _, p in checks if p)}/{len(checks)})")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t90", action="store_true")
    ap.add_argument("--order", choices=["first", "zero"], default="first")
    ap.add_argument("--k", type=float)
    ap.add_argument("--bracket", action="store_true")
    ap.add_argument("--levels", type=int, default=3)
    ap.add_argument("--timepoints", type=int, default=6)
    ap.add_argument("--allowed", action="store_true")
    ap.add_argument("--long-term", type=float)
    ap.add_argument("--significant-change", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()

    if a.selftest:
        return selftest()
    if a.t90:
        if a.k is None:
            ap.error("--t90 needs --k")
        val = t90_first(a.k) if a.order == "first" else t90_zero(a.k)
        print(f"t90 = {val:.2f} months ({a.order} order, k = {a.k})")
    if a.bracket:
        full, sparse, saving = bracket(a.levels, a.timepoints)
        print(f"full {full} tests, bracketed {sparse} tests, saving {saving:.1f} %")
    if a.allowed:
        if a.long_term is None:
            ap.error("--allowed needs --long-term")
        print(f"allowed shelf life {allowed(a.long_term, a.significant_change):.0f} months "
              f"(long-term {a.long_term:.0f} months)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
