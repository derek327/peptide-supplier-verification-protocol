#!/usr/bin/env python3
"""Build the W14 stability-protocol dataset pack.

Every value is an exact function of the stated inputs. Assertions run before any
file is written: if an invariant fails, nothing is produced.
"""
import csv
import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "out")
DIRNAME = "stability-protocol"

# one-sided 95 % Student t quantiles, df 1..30 (used for the slope bound)
T95 = {
    1: 6.314, 2: 2.920, 3: 2.353, 4: 2.132, 5: 2.015, 6: 1.943, 7: 1.895,
    8: 1.860, 9: 1.833, 10: 1.812, 11: 1.796, 12: 1.782, 13: 1.771, 14: 1.761,
    15: 1.753, 16: 1.746, 17: 1.740, 18: 1.734, 19: 1.729, 20: 1.725, 21: 1.721,
    22: 1.717, 23: 1.714, 24: 1.711, 25: 1.708, 26: 1.706, 27: 1.703, 28: 1.701,
    29: 1.699, 30: 1.697,
}


def t95(df):
    return T95[max(1, min(30, df))]


# ---------------------------------------------------------------- kinetics
def first_order_t90(k):
    """k in 1/month; time to 90 % of initial (first-order)."""
    return math.log(1 / 0.9) / k


def zero_order_t90(k_pct_per_month):
    """k in percentage points per month from 100 %; 5 percentage points -> 90 %."""
    return 10.0 / k_pct_per_month


def build_kinetics():
    rows = []
    for k in (0.002, 0.005, 0.01, 0.02, 0.05):
        t90 = first_order_t90(k)
        row = {
            "order": "first",
            "rate_k_per_month": k,
            "t90_months": round(t90, 2),
            "t95_months": round(math.log(1 / 0.95) / k, 2),
        }
        for m in (3, 6, 12, 24, 36):
            row[f"pct_at_{m}m"] = round(100 * math.exp(-k * m), 2)
        rows.append(row)
    for k in (0.2, 0.5, 1.0, 2.0, 4.0):
        row = {
            "order": "zero",
            "rate_k_per_month": k,
            "t90_months": round(zero_order_t90(k), 2),
            "t95_months": round(5.0 / k, 2),
        }
        for m in (3, 6, 12, 24, 36):
            row[f"pct_at_{m}m"] = round(max(0.0, 100 - k * m), 2)
        rows.append(row)
    return rows


# ---------------------------------------------------------------- bracketing
def build_bracketing():
    rows = []
    for n in (2, 3, 4, 5, 6):
        for t in (4, 6, 8):
            full = n * t
            bracketed = 2 * t
            rows.append({
                "levels_of_factor": n,
                "timepoints": t,
                "tests_full_design": full,
                "tests_bracketed": bracketed,
                "tests_saved": full - bracketed,
                "saving_pct": round(100 * (full - bracketed) / full, 1),
                "saving_ratio": round(full / bracketed, 3),
                "interpolated_levels": max(0, n - 2),
            })
    return rows


def build_matrixing():
    rows = []
    for cond in (2, 3, 4):
        for tp in (4, 6, 8):
            for frac in (0.5, 2 / 3, 0.75):
                full = cond * tp * 3          # 3 replicates per cell
                kept_cells = max(1, round(cond * tp * frac))
                kept = kept_cells * 3
                rows.append({
                    "conditions": cond,
                    "timepoints": tp,
                    "fraction_scheduled": round(frac, 2),
                    "tests_full_design": full,
                    "tests_matrixed": kept,
                    "saving_pct": round(100 * (full - kept) / full, 1),
                    "cells_untested": cond * tp - kept_cells,
                })
    return rows


# ---------------------------------------------------------------- extrapolation
def build_extrapolation():
    """ICH Q1E-style arithmetic: allowed shelf life from long-term months + accelerated outcome."""
    rows = []
    for t_long in (3, 6, 9, 12, 18, 24, 36):
        for accel in ("no_change", "significant_change"):
            if accel == "no_change":
                allowed = min(2 * t_long, t_long + 12)
            else:
                allowed = t_long + 3
            rows.append({
                "long_term_months": t_long,
                "accelerated_outcome": accel,
                "allowed_shelf_life_months": allowed,
                "extrapolated_beyond_data": allowed - t_long,
                "extrapolation_factor": round(allowed / t_long, 2),
            })
    return rows


# ---------------------------------------------------------------- regression bound
def simulate_assay(sigma, reps, seed, true_slope=-0.25, timepoints=(0, 3, 6, 9, 12)):
    rnd = random.Random(seed)
    pts = []
    for t in timepoints:
        for _ in range(reps):
            pts.append((t, 100 + true_slope * t + rnd.gauss(0, sigma)))
    return pts


def ols(pts):
    n = len(pts)
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    sxx = sum((p[0] - mx) ** 2 for p in pts)
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pts)
    slope = sxy / sxx
    intercept = my - slope * mx
    resid = [p[1] - (intercept + slope * p[0]) for p in pts]
    sse = sum(r * r for r in resid)
    df = n - 2
    s = math.sqrt(sse / df)
    se_slope = s / math.sqrt(sxx)
    return slope, intercept, se_slope, df


def shelf_life(pts, spec_loss=5.0):
    slope, intercept, se, df = ols(pts)
    if slope >= 0:
        return None
    point = spec_loss / abs(slope)
    # slowest decline still consistent with the data = steepest slope = lower shelf life
    lower_slope = slope - t95(df) * se
    if lower_slope >= 0:
        lb = float("inf")
    else:
        lb = spec_loss / abs(lower_slope)
    return {
        "slope_pct_per_month": round(slope, 4),
        "se_slope": round(se, 4),
        "df": df,
        "shelf_life_point_months": round(point, 2),
        "shelf_life_lower95_months": round(lb, 2) if lb != float("inf") else None,
        "bound_vs_point_pct": round(100 * (lb / point), 1) if lb != float("inf") else None,
    }


def build_ci_table():
    rows = []
    seeds = {0.2: 11, 0.5: 22, 1.0: 33}
    for sigma in (0.2, 0.5, 1.0):
        for reps in (1, 2, 3):
            pts = simulate_assay(sigma, reps, seeds[sigma])
            res = shelf_life(pts)
            rows.append({
                "assay_sd_pct": sigma,
                "replicates_per_timepoint": reps,
                "n_observations": len(pts),
                **res,
            })
    return rows


# ---------------------------------------------------------------- cases
def evaluate(case):
    """Deterministic verdict engine. Returns (verdict, reasons)."""
    r = []
    c = case
    if c.get("replicates", 1) < 2 and c.get("has_ci") is not True:
        r.append("no_replicate_no_ci")
    if c.get("accelerated_quoted_as_shelf_life"):
        r.append("accelerated_quoted_as_shelf_life")
    if c.get("bracketed_levels") and not c.get("monotonic_justification"):
        r.append("bracketing_without_monotonicity")
    if c.get("matrixed") and (c.get("t0_full_panel") is False or c.get("endpoint_full_panel") is False):
        r.append("matrixed_without_full_t0_or_endpoint")
    if c.get("mass_balance_pct") is not None and abs(100 - c["mass_balance_pct"]) > 1.0:
        r.append("mass_balance_does_not_close")
    if c.get("requested_months") is not None and c.get("long_term_months"):
        accel = "significant_change" if c.get("significant_change_accelerated") else "no_change"
        allowed = (min(2 * c["long_term_months"], c["long_term_months"] + 12)
                   if accel == "no_change" else c["long_term_months"] + 3)
        if c["requested_months"] > allowed:
            r.append(f"extrapolation_exceeds_allowed_{allowed}m")
        c["_allowed"] = allowed
    if c.get("spec_loss_pct") is not None and c.get("observed_loss_pct") is not None \
            and c.get("long_term_months"):
        if c["observed_loss_pct"] > c["spec_loss_pct"]:
            r.append("observed_loss_exceeds_spec")
        else:
            rate = c["observed_loss_pct"] / c["long_term_months"]
            t90 = c["spec_loss_pct"] / rate if rate else None
            c["_t90_from_observed"] = round(t90, 2) if t90 else None
    if c.get("time_zero_only"):
        r.append("time_zero_only")
    return ("reject" if r else "accept"), r


def build_cases():
    cases = [
        {"id": "C01", "desc": "12 months long-term, no change at accelerated, 36 months requested",
         "long_term_months": 12, "requested_months": 36, "replicates": 3, "has_ci": True,
         "expected": "reject"},
        {"id": "C02", "desc": "12 months long-term, no change at accelerated, 24 months requested",
         "long_term_months": 12, "requested_months": 24, "replicates": 3, "has_ci": True,
         "expected": "accept"},
        {"id": "C03", "desc": "6 months long-term, significant change at accelerated, 12 months requested",
         "long_term_months": 6, "requested_months": 12, "significant_change_accelerated": True,
         "replicates": 3, "has_ci": True, "expected": "reject"},
        {"id": "C04", "desc": "6 months long-term, significant change at accelerated, 9 months requested",
         "long_term_months": 6, "requested_months": 9, "significant_change_accelerated": True,
         "replicates": 3, "has_ci": True, "expected": "accept"},
        {"id": "C05", "desc": "3 fill volumes bracketed to min and max, no monotonicity argument",
         "bracketed_levels": 3, "monotonic_justification": False, "replicates": 3, "has_ci": True,
         "expected": "reject"},
        {"id": "C06", "desc": "3 fill volumes bracketed, monotonicity argued from identical composition",
         "bracketed_levels": 3, "monotonic_justification": True, "replicates": 3, "has_ci": True,
         "expected": "accept"},
        {"id": "C07", "desc": "matrixed design without full time-zero panel",
         "matrixed": True, "t0_full_panel": False, "endpoint_full_panel": True,
         "replicates": 3, "has_ci": True, "expected": "reject"},
        {"id": "C08", "desc": "accelerated 40 C data quoted as the shelf life",
         "accelerated_quoted_as_shelf_life": True, "replicates": 3, "has_ci": True,
         "expected": "reject"},
        {"id": "C09", "desc": "single determination per timepoint, no confidence bound reported",
         "replicates": 1, "has_ci": False, "expected": "reject"},
        {"id": "C10", "desc": "mass balance closes to 97.8 % (purity+water+counterion+impurities)",
         "mass_balance_pct": 97.8, "replicates": 3, "has_ci": True, "expected": "reject"},
        {"id": "C11", "desc": "24 months data, 4.1 % loss against a 5 % spec",
         "long_term_months": 24, "observed_loss_pct": 4.1, "spec_loss_pct": 5.0,
         "replicates": 3, "has_ci": True, "expected": "accept"},
        {"id": "C12", "desc": "12 months data, 5.6 % loss against a 5 % spec",
         "long_term_months": 12, "observed_loss_pct": 5.6, "spec_loss_pct": 5.0,
         "replicates": 3, "has_ci": True, "expected": "reject"},
        {"id": "C13", "desc": "time-zero release data only, presented as a stability study",
         "time_zero_only": True, "replicates": 1, "expected": "reject"},
    ]
    out = []
    for c in cases:
        verdict, reasons = evaluate(c)
        row = dict(c)
        row["verdict"] = verdict
        row["reasons"] = reasons
        row["allowed_shelf_life_months"] = c.get("_allowed")
        row["t90_from_observed_months"] = c.get("_t90_from_observed")
        row.pop("_allowed", None)
        row.pop("_t90_from_observed", None)
        out.append(row)
    return out


# ---------------------------------------------------------------- README
def readme(kin, brk, mtx, ext, ci, cases):
    return """# Stability Protocol Design: timepoints, bracketing and extrapolation arithmetic

Companion dataset for the note *Stability protocol design* in the same repository.
Every number in the CSV and JSON files is computed from the inputs stated below, so
the pack regenerates exactly. No measured stability result is included.

## Files

| file | rows | what it is |
|---|---|---|
| `degradation-kinetics.csv` | {n_kin} | first- and zero-order decline: t90, t95 and percent remaining at 3, 6, 12, 24, 36 months |
| `bracketing-savings.csv` | {n_brk} | tests in a full design versus a bracketed design, for 2-6 levels and 4-8 timepoints |
| `matrixing-savings.csv` | {n_mtx} | tests in a full versus a matrixed design at three scheduled fractions |
| `extrapolation-table.csv` | {n_ext} | long-term months x accelerated outcome -> allowed shelf life |
| `shelf-life-confidence.csv` | {n_ci} | slope, standard error, point estimate and one-sided 95 % lower bound on shelf life |
| `stability-cases.json` | {n_cases} | {n_cases} decision cases with computed verdicts and reason codes |
| `stability_math.py` | - | command line calculator with `--selftest` |

## Formulas

First-order decline, time to 90 % of initial:

    t90 = ln(1 / 0.9) / k = 0.10536 / k          (k in 1/month)

Zero-order decline from 100 % with k in percentage points per month:

    t90 = 10 / k

Bracketing, with n levels of the factor and t timepoints:

    tests = n * t  ->  2 * t        saving = 1 - 2/n

Extrapolation beyond the long-term data (ICH Q1E-style arithmetic used here):

    no change at accelerated      allowed = min(2 * T, T + 12)
    significant change            allowed = T + 3

One-sided 95 % lower bound on shelf life, with a 5 % loss specification:

    slope_lower = slope - t(0.95, df) * SE(slope)      # steepest decline still consistent
    shelf life  = 5 / |slope_lower|

## What the arithmetic shows

1. A shelf life is not a property of a substance, it is the intersection of a decline
   curve with a specification. Changing the specification from 5 % to 10 % loss doubles
   the number for the same kinetics ({t90_5:.1f} versus {t90_10:.1f} months at k = 0.01/month).
2. Bracketing removes the middle of a factor range, not the middle of time. The saving is
   `1 - 2/n`: 33.3 % at three levels, 50.0 % at four, 60.0 % at five. The untested middle
   is only covered if the factor is monotone in the measured attribute, and that argument
   has to be written down before the study starts.
3. Extrapolation is capped arithmetic, not modelling: twelve months of data allows
   twenty-four, six months allows twelve, and a significant change under accelerated
   conditions reduces the allowance to three months beyond the data.
4. The point estimate of shelf life is optimistic. With three replicates per timepoint and
   a 1.0 % assay standard deviation, the one-sided lower bound sits at {lb_ratio:.0f} % of the
   point estimate in the table below; reporting only the point estimate overstates the
   supported period by the complement.

## Boundaries

- The rate constants, standard deviations and specification limits are illustrative inputs
  chosen to make the arithmetic visible. They are not stability data and say nothing about
  any substance.
- The extrapolation rule implemented here is the arithmetic commonly used in pharmaceutical
  submissions. It is not a regulatory decision and no claim of compliance is made.
- Bracketing and matrixing results depend on the monotonicity or equivalence justification,
  which is a scientific argument outside this arithmetic.
- Nothing here is a storage condition, a handling instruction, a dose, or a statement about
  any biological effect. Passing a comparison is not an approval of anything.

## Links

CoA review guide and the documentation structure for research supply:
<https://helixgmppeptides.com/coa-guide>
Manufacturing and quality documentation overview:
<https://helixgmppeptides.com/>

## License

CC BY 4.0
""".format(
        n_kin=len(kin), n_brk=len(brk), n_mtx=len(mtx), n_ext=len(ext),
        n_ci=len(ci), n_cases=len(cases),
        t90_5=round(math.log(1 / 0.95) / 0.01, 2),
        t90_10=round(math.log(1 / 0.90) / 0.01, 2),
        lb_ratio=min(r["bound_vs_point_pct"] for r in ci if r["bound_vs_point_pct"]),
    )


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main():
    d = os.path.join(OUT, DIRNAME)
    os.makedirs(d, exist_ok=True)

    kin = build_kinetics()
    brk = build_bracketing()
    mtx = build_matrixing()
    ext = build_extrapolation()
    ci = build_ci_table()
    cases = build_cases()

    # ---------------- pre-publication invariants ----------------
    # first-order t90 anchor: ln(1/0.9)/0.01 = 10.536
    assert abs(first_order_t90(0.01) - 10.5361) < 1e-3, "t90 anchor"
    # zero-order t90 at 1 %/month is exactly 10 months
    assert abs(zero_order_t90(1.0) - 10.0) < 1e-12, "zero-order anchor"
    # 90 % remaining at t90 for every first-order row
    for r in kin:
        if r["order"] == "first":
            k = r["rate_k_per_month"]
            assert abs(100 * math.exp(-k * r["t90_months"]) - 90.0) < 0.05, f"t90 roundtrip k={k}"
    # bracketing saving identity and monotonic growth in n
    by_levels = {}
    for r in brk:
        assert abs(r["saving_pct"] - round(100 * (1 - 2 / r["levels_of_factor"]), 1)) < 1e-9, "saving identity"
        by_levels.setdefault(r["levels_of_factor"], set()).add(r["saving_pct"])
    ordered = [sorted(by_levels[n])[0] for n in sorted(by_levels)]
    assert ordered == sorted(ordered) and len(set(ordered)) == len(ordered), "saving must grow with levels"
    # matrixing never tests more than the full design
    for r in mtx:
        assert r["tests_matrixed"] <= r["tests_full_design"], "matrixing cannot exceed full"
        assert r["cells_untested"] >= 0
    # extrapolation table shape
    for r in ext:
        if r["accelerated_outcome"] == "no_change":
            assert r["allowed_shelf_life_months"] == min(2 * r["long_term_months"],
                                                        r["long_term_months"] + 12)
        else:
            assert r["allowed_shelf_life_months"] == r["long_term_months"] + 3
    # confidence bound: lower bound < point, and noise widens the gap
    for r in ci:
        assert r["shelf_life_lower95_months"] < r["shelf_life_point_months"], r
        assert r["bound_vs_point_pct"] < 100.0
    noisy = [r for r in ci if r["replicates_per_timepoint"] == 3]
    assert noisy[0]["bound_vs_point_pct"] > noisy[-1]["bound_vs_point_pct"], \
        "higher noise must pull the bound further below the point estimate"
    # replicate effect at fixed noise
    same = [r for r in ci if r["assay_sd_pct"] == 1.0]
    assert same[0]["bound_vs_point_pct"] < same[-1]["bound_vs_point_pct"], \
        "more replicates must tighten the bound toward the point estimate"
    # cases: engine verdicts match declared expectations
    for c in cases:
        assert c["verdict"] == c["expected"], f"case {c['id']} expected {c['expected']} got {c['verdict']}"
    # a rejecting case must carry at least one reason
    for c in cases:
        if c["verdict"] == "reject":
            assert c["reasons"], f"case {c['id']} rejected without reason"
    # extrapolation case arithmetic
    c1 = next(c for c in cases if c["id"] == "C01")
    assert c1["allowed_shelf_life_months"] == 24, c1

    write_csv(os.path.join(d, "degradation-kinetics.csv"), kin)
    write_csv(os.path.join(d, "bracketing-savings.csv"), brk)
    write_csv(os.path.join(d, "matrixing-savings.csv"), mtx)
    write_csv(os.path.join(d, "extrapolation-table.csv"), ext)
    write_csv(os.path.join(d, "shelf-life-confidence.csv"), ci)
    with open(os.path.join(d, "stability-cases.json"), "w", encoding="utf-8") as fh:
        json.dump({"cases": cases}, fh, indent=2, ensure_ascii=False)
    with open(os.path.join(d, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(readme(kin, brk, mtx, ext, ci, cases))
    return d, len(kin), len(brk), len(mtx), len(ext), len(ci), len(cases)


if __name__ == "__main__":
    d, a, b, c, e, f, g = main()
    print(f"stability-protocol: {a} 动力学行 + {b} 支架行 + {c} 矩阵行 + {e} 外推行 + {f} 置信行 + {g} 用例 → {d}")
