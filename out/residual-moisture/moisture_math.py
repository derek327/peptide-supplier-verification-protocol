#!/usr/bin/env python3
"""Residual-moisture arithmetic for lyophilised research peptides (arithmetic only).

    python3 moisture_math.py --selftest
    python3 moisture_math.py --kf 8.0                       # volumetric sample budget
    python3 moisture_math.py --basis 6.0                    # content basis conversion
    python3 moisture_math.py --stoich 3.0                   # water per peptide
    python3 moisture_math.py --aw 3.0                       # illustrative GAB inversion
    python3 moisture_math.py --closure 5.0 --fill 10        # stopper versus headspace

No measured data and no biological claim is involved. Every output is a closed-form
function of the arguments.
"""
import argparse
import math

M_WATER = 18.01528
SAT_UG_PER_ML_25C = 23.0


def kf_volumetric(water_pct, target_water_mg=3.0, titer=2.000, titer_rel=0.010,
                  u_balance_mg=0.1, u_volume_mL=0.010, drift_ug_per_min=10.0,
                  minutes=2.0):
    mass = target_water_mg / (water_pct / 100.0)
    vol = target_water_mg / titer
    terms = {
        "balance": u_balance_mg / mass,
        "burette": u_volume_mL / vol,
        "titer": titer_rel,
        "drift": (drift_ug_per_min * minutes / 1000.0) / target_water_mg,
    }
    comb = math.sqrt(sum(v * v for v in terms.values()))
    return {
        "sample_mg": mass,
        "titrant_mL": vol,
        "terms_pct_rel": {k: v * 100 for k, v in terms.items()},
        "combined_pct_rel": comb * 100,
        "absolute_pct_points": water_pct * comb,
    }


def content_basis(water_pct, purity=98.0, counterion=15.0, residual=0.5, label_mg=10.0):
    as_is = (purity / 100.0) * (1.0 - water_pct / 100.0
                                - counterion / 100.0 - residual / 100.0)
    dried = as_is / (1.0 - water_pct / 100.0)
    return {
        "net_peptide_pct_as_is": as_is * 100,
        "net_peptide_mg_per_vial": as_is * label_mg,
        "net_peptide_pct_on_dried": dried * 100,
        "counterion_pct_on_dried": counterion / (1.0 - water_pct / 100.0),
    }


def water_per_peptide(water_pct, peptide_mw=1200.0, peptide_fraction=0.850):
    water_mol = (water_pct / 100.0) / M_WATER
    peptide_mol = peptide_fraction / peptide_mw
    return {
        "water_molarity_M": (water_pct / 100.0) * 1000.0 / M_WATER,
        "water_mol_per_g": water_mol,
        "molecules_per_peptide": water_mol / peptide_mol,
        "g_per_g_dry_solids": (water_pct / 100.0) / (1.0 - water_pct / 100.0),
    }


def gab_db(aw, m0=5.0, C=10.0, K=0.8):
    return (m0 * C * K * aw) / ((1.0 - K * aw) * (1.0 + (C - 1.0) * K * aw))


def aw_for_water_pct(water_pct, m0=5.0, C=10.0, K=0.8, lo=1e-9, hi=0.95):
    target_db = water_pct / (100.0 - water_pct) * 100.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if gab_db(mid, m0, C, K) < target_db:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def closure_budget(powder_water_pct, fill_mg=10.0, headspace_mL=2.0,
                   stopper_mg=1200.0, stopper_water_pct=0.8):
    powder_water = fill_mg * powder_water_pct / 100.0
    headspace = SAT_UG_PER_ML_25C * headspace_mL / 1000.0
    stopper = stopper_mg * stopper_water_pct / 100.0
    return {
        "powder_water_mg": powder_water,
        "headspace_saturated_mg": headspace,
        "headspace_share_of_powder_pct": headspace / powder_water * 100.0,
        "stopper_water_mg": stopper,
        "stopper_to_powder": stopper / powder_water,
        "stopper_equivalent_pct_points": stopper / fill_mg * 100.0,
    }


def selftest():
    checks = []

    def ok(name, condition, value=None):
        checks.append((name, bool(condition), value))

    r = kf_volumetric(8.0)
    ok("8 % needs 37.5 mg", abs(r["sample_mg"] - 37.5) < 1e-9, r["sample_mg"])
    ok("3 mg at 2.000 mg/mL reads 1.5 mL", abs(r["titrant_mL"] - 1.5) < 1e-9)
    ok("combined near 1.40 %", abs(r["combined_pct_rel"] - 1.400) < 0.01,
       r["combined_pct_rel"])
    ok("titer is the largest term",
       max(r["terms_pct_rel"].values()) == r["terms_pct_rel"]["titer"])
    better = kf_volumetric(8.0, titer_rel=0.003)
    ok("a tighter titer lowers uncertainty", better["combined_pct_rel"] < r["combined_pct_rel"],
       better["combined_pct_rel"])
    low = kf_volumetric(0.5)
    ok("0.5 % needs 600 mg", abs(low["sample_mg"] - 600.0) < 1e-9)
    ok("absolute uncertainty grows with level",
       low["absolute_pct_points"] < r["absolute_pct_points"])

    c = content_basis(0.0)
    ok("0 % water: 82.81 % as-is", abs(c["net_peptide_pct_as_is"] - 82.81) < 1e-6)
    ok("10 mg label: 8.281 mg peptide", abs(c["net_peptide_mg_per_vial"] - 8.281) < 1e-6)
    c10 = content_basis(10.0)
    ok("10 % water: 73.01 % as-is", abs(c10["net_peptide_pct_as_is"] - 73.01) < 1e-6)
    ok("10 % water: dried basis 81.12 %", abs(c10["net_peptide_pct_on_dried"] - 81.122) < 5e-3)
    ok("dried basis rescales counterion up",
       c10["counterion_pct_on_dried"] > c["counterion_pct_on_dried"])

    s = water_per_peptide(1.0)
    ok("1 % water = 0.555 M", abs(s["water_molarity_M"] - 0.5551) < 5e-4)
    ok("1 % water < 1 molecule per peptide", s["molecules_per_peptide"] < 1.0,
       s["molecules_per_peptide"])
    ok("3 % water > 1 molecule per peptide",
       water_per_peptide(3.0)["molecules_per_peptide"] > 1.0)

    for aw in (0.1, 0.3, 0.6):
        db = gab_db(aw)
        back = aw_for_water_pct(db / (100.0 + db) * 100.0)
        ok("GAB inversion round-trips at aw %.1f" % aw, abs(back - aw) < 1e-6, back)

    b = closure_budget(5.0)
    ok("10 mg at 5 % holds 0.5 mg water", abs(b["powder_water_mg"] - 0.5) < 1e-12)
    ok("2 mL headspace holds 0.046 mg at saturation",
       abs(b["headspace_saturated_mg"] - 0.046) < 1e-12)
    ok("stopper dwarfs powder water", b["stopper_to_powder"] > 19.0, b["stopper_to_powder"])
    ok("stopper equivalent equals 96 points", abs(b["stopper_equivalent_pct_points"] - 96.0) < 1e-9)

    failed = [c for c in checks if not c[1]]
    for name, passed, value in checks:
        print("%s %s%s" % ("ok  " if passed else "FAIL", name,
                           "" if value is None else "  -> %s" % (round(value, 6)
                                                                if isinstance(value, float)
                                                                else value)))
    print("\n%d checks, %d failed" % (len(checks), len(failed)))
    return 0 if not failed else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--kf", type=float, metavar="WATER_PCT")
    ap.add_argument("--titer-rel", type=float, default=0.010)
    ap.add_argument("--basis", type=float, metavar="WATER_PCT")
    ap.add_argument("--stoich", type=float, metavar="WATER_PCT")
    ap.add_argument("--aw", type=float, metavar="WATER_PCT")
    ap.add_argument("--closure", type=float, metavar="WATER_PCT")
    ap.add_argument("--fill", type=float, default=10.0, metavar="MG")
    args = ap.parse_args()

    if args.selftest:
        return selftest()
    if args.kf is not None:
        r = kf_volumetric(args.kf, titer_rel=args.titer_rel)
        print("sample %.2f mg, titrant %.3f mL, combined u %.3f %% rel (%.4f pp)"
              % (r["sample_mg"], r["titrant_mL"], r["combined_pct_rel"],
                 r["absolute_pct_points"]))
        for k, v in r["terms_pct_rel"].items():
            print("  %-8s %.3f %% rel" % (k, v))
        return 0
    if args.basis is not None:
        r = content_basis(args.basis)
        print("as-is %.3f %%, %.4f mg per 10 mg label, on dried %.3f %%, "
              "counterion on dried %.3f %%"
              % (r["net_peptide_pct_as_is"], r["net_peptide_mg_per_vial"],
                 r["net_peptide_pct_on_dried"], r["counterion_pct_on_dried"]))
        return 0
    if args.stoich is not None:
        r = water_per_peptide(args.stoich)
        print("%.3f M water, %.3f molecules per peptide"
              % (r["water_molarity_M"], r["molecules_per_peptide"]))
        return 0
    if args.aw is not None:
        print("water activity %.3f for %.2f %% water (illustrative GAB)"
              % (aw_for_water_pct(args.aw), args.aw))
        return 0
    if args.closure is not None:
        r = closure_budget(args.closure, args.fill)
        print("powder %.4f mg, headspace %.4f mg (%.1f %%), stopper %.2f mg (%.1f x powder)"
              % (r["powder_water_mg"], r["headspace_saturated_mg"],
                 r["headspace_share_of_powder_pct"], r["stopper_water_mg"],
                 r["stopper_to_powder"]))
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
