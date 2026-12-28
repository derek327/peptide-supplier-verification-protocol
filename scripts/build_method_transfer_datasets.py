#!/usr/bin/env python3
"""Build out/method-transfer/ (CSV + JSON + README + calculator copy)."""
import csv
import json
import math
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import method_transfer_math as mt  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), "out", "method-transfer")
os.makedirs(OUT, exist_ok=True)
REF_DATE = "2026-12-28"


def write_csv(name, header, rows):
    path = os.path.join(OUT, name)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print(f"  {name}: {len(rows)} rows, {os.path.getsize(path)} B")


def r(x, n=4):
    return round(x, n)


N1 = N2 = 6
FCRIT_5_5 = mt.f_ppf(0.95, 5, 5)

# 1. pooled sd and variance ratio ---------------------------------------------
rows = []
for sa in (0.30, 0.42, 0.55):
    for sb in (0.42, 0.61, 0.85):
        sp = mt.pooled_sd(sa, N1, sb, N2)
        f = mt.variance_ratio(sa, sb)
        rows.append([f"{sa:.2f}", f"{sb:.2f}", N1, N2, r(sp), r(f), r(FCRIT_5_5),
                     "precision_mismatch" if f > FCRIT_5_5 else "precision_ok"])
write_csv("pooled-sd-and-f-ratio.csv",
          ["sd_lab_a", "sd_lab_b", "n_a", "n_b", "pooled_sd", "f_ratio", "f_crit_95_5_5",
           "precision_verdict"], rows)

# 2. two-lab mean comparison at fixed pooled sd -------------------------------
SP = mt.pooled_sd(0.42, N1, 0.61, N2)
rows = []
for diff in (0.00, 0.20, 0.38, 0.60, 0.90):
    c = mt.two_lab_compare(99.12, 0.42, N1, 99.12 - diff, 0.61, N2)
    rows.append([f"{diff:.2f}", r(c["pooled_sd"]), r(c["se"]), r(c["t"]), c["df"], r(c["p"]),
                 r(c["ci_half"]), r(c["ci_low"]), r(c["ci_high"]),
                 "yes" if mt.equivalence_at(c, 0.5) else "no",
                 "yes" if mt.equivalence_at(c, 1.0) else "no"])
write_csv("two-lab-mean-comparison.csv",
          ["mean_difference", "pooled_sd", "se_of_difference", "t_stat", "df", "p_two_sided",
           "ci_half_width_95", "ci_low", "ci_high", "equivalent_at_delta_0.5",
           "equivalent_at_delta_1.0"], rows)

# 3. sample size per group -----------------------------------------------------
rows = []
for ratio in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0):
    sigma, delta = 0.5, 0.5 * ratio
    n80 = math.ceil(mt.sample_size_per_group(sigma, delta, 0.05, 0.80))
    n90 = math.ceil(mt.sample_size_per_group(sigma, delta, 0.05, 0.90))
    n95 = math.ceil(mt.sample_size_per_group(sigma, delta, 0.05, 0.95))
    rows.append([f"{ratio:.1f}", sigma, delta, r(mt.sample_size_per_group(sigma, delta, 0.05, 0.80), 2),
                 n80, n90, n95, 2 * n80])
write_csv("equivalence-sample-size.csv",
          ["delta_over_sigma", "sigma", "delta", "n_per_group_unrounded_80pct",
           "n_per_group_80pct", "n_per_group_90pct", "n_per_group_95pct", "total_80pct"], rows)

# 4. variance components -------------------------------------------------------
rows = []
for sr in (0.30, 0.45, 0.60):
    for sL in (0.10, 0.30, 0.60):
        vc = mt.variance_components(sr, sL)
        rows.append([f"{sr:.2f}", f"{sL:.2f}", r(vc["s_R"]), r(vc["pct_lab"], 2),
                     r(mt.repeatability_limit(sr), 3), r(mt.reproducibility_limit(sr, sL), 3),
                     "lab_dominated" if vc["pct_lab"] >= 50 else "method_dominated"])
write_csv("variance-components.csv",
          ["s_r", "s_L", "s_R", "pct_variance_from_lab", "repeatability_limit_2.8sr",
           "reproducibility_limit_2.8sR", "reading"], rows)

# 5. confidence interval vs prediction interval ---------------------------------
rows = []
for n in (3, 5, 6, 10, 20):
    ch = mt.ci_half(0.53, n)
    ph = mt.prediction_half(0.53, n)
    rows.append([n, r(mt.t_ppf(0.975, n - 1)), r(ch), r(ph), r(ph / ch),
                 r(99.12 - ch), r(99.12 + ch), r(99.12 - ph), r(99.12 + ph)])
write_csv("ci-vs-prediction-interval.csv",
          ["n_per_lab", "t_0.975", "ci_half_width", "pi_half_width", "pi_over_ci",
           "ci_low_around_99.12", "ci_high_around_99.12", "pi_low_around_99.12",
           "pi_high_around_99.12"], rows)

# 6. power vs n at fixed sigma and true difference -------------------------------
rows = []
for n in (3, 4, 6, 10, 13, 20):
    rows.append([n, r(0.5 * math.sqrt(2.0 / n)), r(mt.power_two_sided(0.5, 0.5, n)),
                 r(mt.power_two_sided(1.0, 0.5, n)),
                 r(mt.t_ppf(0.975, 2 * n - 2) * 0.5 * math.sqrt(2.0 / n))])
write_csv("power-vs-n.csv",
          ["n_per_lab", "se_of_difference_sigma0.5", "power_true_diff_0.5",
           "power_true_diff_1.0", "ci_half_width_sigma0.5"], rows)

# 7. decision cases -------------------------------------------------------------
CASES = [
    {"id": "MT-01", "kind": "mean", "scenario": "Lab B mean 0.38 below Lab A at 99.12 vs 98.74, "
     "s 0.42/0.61, n=6, delta declared 1.0, spec 95.0-105.0",
     "inputs": {"m1": 99.12, "s1": 0.42, "n1": 6, "m2": 98.74, "s2": 0.61, "n2": 6, "delta": 1.0,
                "spec_lo": 95.0, "spec_hi": 105.0}, "expect": "query"},
    {"id": "MT-02", "kind": "mean", "scenario": "Same data, delta declared 1.2 (CI upper 1.054 fits)",
     "inputs": {"m1": 99.12, "s1": 0.42, "n1": 6, "m2": 98.74, "s2": 0.61, "n2": 6, "delta": 1.2,
                "spec_lo": 95.0, "spec_hi": 105.0}, "expect": "consistent"},
    {"id": "MT-03", "kind": "mean", "scenario": "Identical means, delta 0.5, n=6, s=0.42/0.61 -> CI "
     "half 0.674 larger than delta, equivalence cannot be shown",
     "inputs": {"m1": 99.12, "s1": 0.42, "n1": 6, "m2": 99.12, "s2": 0.61, "n2": 6, "delta": 0.5,
                "spec_lo": 95.0, "spec_hi": 105.0}, "expect": "query"},
    {"id": "MT-04", "kind": "mean", "scenario": "Lab B mean 98.90 at s 0.42/0.61 n=6, delta 1.0: "
     "diff 0.22, CI (-0.45, 0.89) inside delta",
     "inputs": {"m1": 99.12, "s1": 0.42, "n1": 6, "m2": 98.90, "s2": 0.61, "n2": 6, "delta": 1.0,
                "spec_lo": 95.0, "spec_hi": 105.0}, "expect": "consistent"},
    {"id": "MT-05", "kind": "mean", "scenario": "Lab B mean 93.5 outside the 95.0-105.0 spec, delta 1.0",
     "inputs": {"m1": 99.12, "s1": 0.42, "n1": 6, "m2": 93.50, "s2": 0.61, "n2": 6, "delta": 1.0,
                "spec_lo": 95.0, "spec_hi": 105.0}, "expect": "blocked"},
    {"id": "MT-06", "kind": "mean", "scenario": "Precision mismatch: s 0.30 vs 0.85, F 8.03 > 5.05, "
     "means close (99.12 vs 99.0) and delta 1.0",
     "inputs": {"m1": 99.12, "s1": 0.30, "n1": 6, "m2": 99.00, "s2": 0.85, "n2": 6, "delta": 1.0,
                "spec_lo": 95.0, "spec_hi": 105.0}, "expect": "query"},
    {"id": "MT-07", "kind": "equivalence_n", "scenario": "sigma 0.53, delta 0.5, only 6 per lab; "
     "needs 23 per lab at 80 % power",
     "inputs": {"sigma": 0.53, "delta": 0.5, "n": 6}, "expect": "query"},
    {"id": "MT-08", "kind": "equivalence_n", "scenario": "sigma 0.53, delta 2.0, 6 per lab: needs 2",
     "inputs": {"sigma": 0.53, "delta": 2.0, "n": 6}, "expect": "consistent"},
    {"id": "MT-09", "kind": "variance_split", "scenario": "s_r 0.45, s_L 0.60 -> 64 % of variance is "
     "the laboratory", "inputs": {"sr": 0.45, "sL": 0.60}, "expect": "query"},
    {"id": "MT-10", "kind": "variance_split", "scenario": "s_r 0.45, s_L 0.10 -> 4.7 % lab variance",
     "inputs": {"sr": 0.45, "sL": 0.10}, "expect": "consistent"},
    {"id": "MT-11", "kind": "prediction", "scenario": "Lab A mean 99.12, s 0.53, n=6; single check "
     "result 97.5 sits below the PI low 97.65", "inputs": {"mean": 99.12, "s": 0.53, "n": 6,
                                                             "check": 97.5}, "expect": "query"},
    {"id": "MT-12", "kind": "prediction", "scenario": "Same Lab A; single check result 98.4 inside the PI",
     "inputs": {"mean": 99.12, "s": 0.53, "n": 6, "check": 98.4}, "expect": "consistent"},
    {"id": "MT-13", "kind": "rounding", "scenario": "diff 0.38 reported to one decimal as 0.4 against "
     "delta 0.4: rounding alone crosses the limit", "inputs": {"diff": 0.38, "digits": 1, "delta": 0.4},
     "expect": "query"},
    {"id": "MT-14", "kind": "rounding", "scenario": "diff 0.34 reported to one decimal as 0.3 against "
     "delta 0.4", "inputs": {"diff": 0.34, "digits": 1, "delta": 0.4}, "expect": "consistent"},
]


def evaluate_case(case):
    k, x = case["kind"], case["inputs"]
    if k == "mean":
        if not (x["spec_lo"] <= x["m1"] <= x["spec_hi"] and x["spec_lo"] <= x["m2"] <= x["spec_hi"]):
            return "blocked", {"reason": "result_outside_spec"}
        f = mt.variance_ratio(x["s1"], x["s2"])
        fc = mt.f_ppf(0.95, x["n1"] - 1, x["n2"] - 1)
        if f > fc:
            return "query", {"reason": "precision_mismatch", "f": round(f, 4), "f_crit": round(fc, 4)}
        c = mt.two_lab_compare(x["m1"], x["s1"], x["n1"], x["m2"], x["s2"], x["n2"])
        if mt.equivalence_at(c, x["delta"]):
            return "consistent", {"reason": "ci_within_delta", "ci_low": round(c["ci_low"], 4),
                                  "ci_high": round(c["ci_high"], 4), "delta": x["delta"]}
        return "query", {"reason": "equivalence_not_shown", "ci_low": round(c["ci_low"], 4),
                         "ci_high": round(c["ci_high"], 4), "delta": x["delta"]}
    if k == "equivalence_n":
        need = math.ceil(mt.sample_size_per_group(x["sigma"], x["delta"], 0.05, 0.80))
        if x["n"] >= need:
            return "consistent", {"reason": "n_sufficient", "n_needed_80pct": need, "n": x["n"]}
        return "query", {"reason": "n_below_requirement", "n_needed_80pct": need, "n": x["n"]}
    if k == "variance_split":
        vc = mt.variance_components(x["sr"], x["sL"])
        if vc["pct_lab"] > 50:
            return "query", {"reason": "lab_dominated_variance",
                             "pct_lab": round(vc["pct_lab"], 2), "s_R": round(vc["s_R"], 4)}
        return "consistent", {"reason": "method_dominated_variance",
                              "pct_lab": round(vc["pct_lab"], 2), "s_R": round(vc["s_R"], 4)}
    if k == "prediction":
        lo = x["mean"] - mt.prediction_half(x["s"], x["n"])
        hi = x["mean"] + mt.prediction_half(x["s"], x["n"])
        if lo <= x["check"] <= hi:
            return "consistent", {"reason": "check_inside_prediction_interval",
                                  "pi_low": round(lo, 4), "pi_high": round(hi, 4)}
        return "query", {"reason": "check_outside_prediction_interval",
                         "pi_low": round(lo, 4), "pi_high": round(hi, 4)}
    if k == "rounding":
        rounded = round(x["diff"], x["digits"])
        if rounded >= x["delta"] > x["diff"]:
            return "query", {"reason": "rounding_crosses_delta", "rounded": rounded,
                             "raw": x["diff"], "delta": x["delta"]}
        return "consistent", {"reason": "rounding_does_not_cross", "rounded": rounded,
                              "raw": x["diff"], "delta": x["delta"]}
    raise ValueError(k)


cases_out = []
for case in CASES:
    verdict, detail = evaluate_case(case)
    assert verdict == case["expect"], (case["id"], verdict, case["expect"])
    rec = dict(case)
    rec["computed"] = verdict
    rec["detail"] = detail
    cases_out.append(rec)
with open(os.path.join(OUT, "transfer-cases.json"), "w", encoding="utf-8") as fh:
    json.dump({"generated": REF_DATE, "cases": cases_out}, fh, indent=2)
print(f"  transfer-cases.json: {len(cases_out)} cases, "
      f"{os.path.getsize(os.path.join(OUT, 'transfer-cases.json'))} B")

# 8. calculator copy + README -----------------------------------------------------
shutil.copy(os.path.join(HERE, "method_transfer_math.py"),
            os.path.join(OUT, "method_transfer_math.py"))

print(f"  README.md: {os.path.getsize(os.path.join(OUT, 'README.md'))} B" if
      os.path.exists(os.path.join(OUT, "README.md")) else "  README.md missing (write next)")
