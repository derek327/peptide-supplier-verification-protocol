#!/usr/bin/env python3
"""Build out/labeling-reconciliation/ (CSV + JSON + README) from label_math.py."""
import csv
import datetime as dt
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import label_math as lm  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), "out", "labeling-reconciliation")
os.makedirs(OUT, exist_ok=True)

REF_DATE = dt.date(2026, 12, 21)


def write_csv(name, header, rows):
    path = os.path.join(OUT, name)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print(f"  {name}: {len(rows)} rows, {os.path.getsize(path)} B")


def r4(x):
    return round(x, 4)


# 1. fill / overfill reconciliation ------------------------------------------
rows = []
for claim in (5, 10, 15, 20, 30):
    for content in (1.00, 0.90, 0.85, 0.80, 0.75):
        tol = 0.03
        no_tol = lm.required_fill_mg(claim, content, 0.0)
        with_tol = lm.required_fill_mg(claim, content, tol)
        lo_f, hi_f = lm.fill_window(no_tol, tol)
        lo_p, hi_p = lm.peptide_mg(lo_f, content), lm.peptide_mg(hi_f, content)
        rows.append([claim, f"{content:.2f}", f"{tol:.2f}", r4(no_tol), r4(with_tol),
                     f"{lm.overfill_pct(with_tol, claim):.2f}",
                     r4(lo_p), r4(hi_p),
                     "short" if lo_p < claim - 1e-9 else "meets_claim"])
write_csv("fill-overfill-reconciliation.csv",
          ["label_claim_mg", "content_frac", "fill_tol_frac", "fill_target_no_tol_mg",
           "fill_target_with_tol_mg", "overfill_pct",
           "delivered_low_if_no_overfill_mg", "delivered_high_if_no_overfill_mg",
           "no_overfill_verdict"], rows)

# 2. claim basis conversion ---------------------------------------------------
rows = []
for claim in (5, 10, 15, 20, 30):
    for content in (1.00, 0.90, 0.85, 0.80, 0.75):
        needed = lm.required_fill_mg(claim, content, 0.0)
        as_powder = lm.peptide_mg(claim, content)
        gap = (as_powder / claim - 1.0) * 100.0
        rows.append([claim, f"{content:.2f}", r4(needed), r4(as_powder), f"{gap:.2f}"])
write_csv("claim-basis-conversion.csv",
          ["label_claim_mg", "content_frac", "powder_needed_for_peptide_claim_mg",
           "peptide_if_label_reads_as_powder_mg", "reading_gap_pct"], rows)

# 3. declared fill margin at a fixed claim -----------------------------------
rows = []
for fill in (10.0, 10.5, 11.0, 11.5, 12.0, 12.13, 12.5, 13.0):
    content, tol, claim = 0.85, 0.03, 10.0
    lo_f, hi_f = lm.fill_window(fill, tol)
    lo_p, hi_p = lm.peptide_mg(lo_f, content), lm.peptide_mg(hi_f, content)
    rows.append([fill, r4(lo_f), r4(hi_f), r4(lo_p), r4(hi_p),
                 r4(lo_p - claim), "short" if lo_p < claim - 1e-9 else "meets_claim"])
write_csv("declared-fill-margin.csv",
          ["declared_fill_mg", "fill_low_mg", "fill_high_mg", "peptide_low_mg",
           "peptide_high_mg", "low_bound_minus_claim_mg", "verdict"], rows)

# 4. GTIN-14 check digits -----------------------------------------------------
bases = [
    ("gtin13_body", "0001234560001"),
    ("gtin13_body", "0001234567890"),
    ("gtin13_body", "0950110153000"),
    ("gtin13_body", "0000000000001"),
    ("gtin13_body", "0000000000099"),
    ("gtin13_body", "0000000012340"),
    ("gtin13_body", "0000000100000"),
    ("gtin13_body", "0123456789012"),
    ("upc12_padded", "00" + "03600029145"),
    ("upc12_padded", "00" + "00012345600"),
]
rows = []
for kind, base in bases:
    code = lm.gtin14(base)
    # tamper: change the last DATA digit, keep the printed check digit
    tampered = base[:-1] + str((int(base[-1]) + 1) % 10) + code[13]
    rows.append([kind, base, code[13], code, "yes" if lm.validate_gtin14(code) else "no",
                 tampered, "yes" if lm.validate_gtin14(tampered) else "no",
                 code[13] != lm.gtin14_check_digit(tampered[:13])])
write_csv("gtin14-checkdigit.csv",
          ["base_kind", "base13", "check_digit", "gtin14", "valid",
           "tampered_gtin14", "tampered_valid", "check_digit_changed"], rows)

# 5. GS1 AI structure ---------------------------------------------------------
rows = []
for a in lm.GS1_AI:
    rows.append([a["ai"], a["name"], a["mode"], a["len"] if a["len"] else "",
                 a["max_len"], a["meaning"], a["example"], a["note"]])
write_csv("gs1-ai-structure.csv",
          ["ai", "name", "length_mode", "fixed_len", "max_len", "meaning",
           "example_element", "parsing_note"], rows)

# 6. expiry date arithmetic ---------------------------------------------------
pairs = [
    ("2024-01-15", 24), ("2024-02-29", 24), ("2024-06-30", 18), ("2024-11-30", 12),
    ("2025-01-31", 12), ("2025-03-15", 36), ("2025-07-01", 6), ("2026-01-01", 12),
    ("2026-12-15", 24), ("2023-08-31", 36),
]
rows = []
for iso, months in pairs:
    prod = dt.date.fromisoformat(iso)
    eom = lm.add_months(prod, months, "end_of_month")
    same = lm.add_months(prod, months, "same_day")
    rows.append([iso, months, eom.isoformat(), lm.format_yymmdd(eom),
                 same.isoformat(), lm.format_yymmdd(same),
                 lm.days_between(same, eom),
                 lm.days_between(REF_DATE, eom), lm.days_between(REF_DATE, same),
                 "end_of_month" if lm.format_yymmdd(eom) != lm.format_yymmdd(same) else "identical"])
write_csv("expiry-date-arithmetic.csv",
          ["production_date", "shelf_life_months", "expiry_end_of_month", "yymmdd_eom",
           "expiry_same_day", "yymmdd_same_day", "gap_days",
           "days_from_2026_12_21_to_eom", "days_from_2026_12_21_to_same_day",
           "distinguishing_convention"], rows)

# 7. reconciliation matrix ----------------------------------------------------
matrix = [
    ["L01", "lot number identical on vial, carton and CoA", "vial vs carton vs CoA",
     "normalise then exact", "blocking", "L2412A vs L2412B", "hold batch; request CoA reissue"],
    ["L02", "lot differs only by case, spaces or separators", "vial vs carton vs CoA",
     "norm_lot() before compare", "query", "L-2412-A vs L2412A", "record normalisation in review file"],
    ["L02b", "CoA lot number absent", "CoA",
     "field present", "query", "blank lot field", "request complete CoA"],
    ["L03", "labelled mass identical on vial label and CoA", "vial label vs CoA",
     "abs diff <= 0.01 mg", "blocking", "10 mg vial vs 12 mg CoA", "hold; mass disagreement"],
    ["L03b", "vial label mass absent", "vial label",
     "field present", "query", "vial says 10 mg? no unit", "request label proof"],
    ["L04", "claim basis stated (peptide / as-is powder)", "vial label vs CoA assay basis",
     "explicit field", "query", "10 mg with no basis", "request written basis statement"],
    ["L05", "lower fill bound x content >= claim", "label claim vs fill spec and assay",
     "claim / (content x (1-tol))", "blocking",
     "10 mg claim, 10.5 mg fill, 85 % content -> 8.66 mg", "shortfall; renegotiate fill spec"],
    ["L06", "as-is label carries less peptide than the number suggests", "label vs CoA content",
     "claim x content", "query", "10 mg as-is at 85 % = 8.50 mg peptide", "state both numbers"],
    ["L07", "storage statement identical on all three documents", "vial vs carton vs CoA",
     "norm_storage() then compare", "blocking", "2-8 C vs 15-25 C",
     "hold; storage contradiction"],
    ["L07b", "storage statement present on CoA", "CoA", "field present", "query",
     "CoA omits storage", "request complete CoA"],
    ["L08", "label version present", "vial label / carton artwork",
     "field present", "query", "no V-number on artwork", "request artwork revision record"],
    ["L09", "expiry date is a real calendar date", "label / CoA",
     "YYMMDD calendar validation", "blocking", "260230 (30 Feb)", "hold; reprint label"],
    ["L09b", "expiry field present", "label / CoA", "field present", "query",
     "no 17 field", "request expiry in YYMMDD"],
    ["L10", "expiry <= production + shelf life (month end)", "label vs CoA shelf life",
     "add_months(prod, months, end_of_month)", "blocking",
     "prod 2024-01-15 + 24 mo but expiry 260601", "hold; arithmetic contradiction"],
    ["L10b", "expiry uses same-day instead of month-end convention",
     "label vs CoA shelf life", "compare same_day vs end_of_month", "query",
     "260115 when month-end gives 260131", "16 days of claim left unstated; ask convention"],
    ["L11", "GTIN-14 check digit valid", "2D code on label",
     "mod-10 weights 3,1 from the right", "blocking", "00012345600013", "hold; reprint 2D code"],
    ["L11b", "GTIN / 2D identifier present", "vial or carton label", "field present",
     "query", "no DataMatrix", "request machine-readable identifier"],
    ["L12", "serial present on unit label", "vial label", "AI 21 present", "query",
     "batch lot only", "request unit-level serial"],
    ["L13", "pack quantity identical on carton and CoA", "carton vs CoA",
     "integer equality", "blocking", "carton 10 vials vs CoA 12", "hold; quantity disagreement"],
]
write_csv("label-reconciliation-matrix.csv",
          ["check_id", "check", "documents_compared", "rule", "severity",
           "example_mismatch", "action"], matrix)

# 8. decision cases -----------------------------------------------------------
BASE = dict(coa_lot="L2412A", vial_lot="L2412A", carton_lot="L2412A",
            vial_mass_mg=10.0, coa_mass_mg=10.0, claim_kind="peptide",
            content_frac=0.85, fill_tol_frac=0.03, declared_fill_mg=12.13,
            storage_vial="2-8 C", storage_carton="2-8 C", storage_coa="2-8 C",
            label_version="V03", expiry_yymmdd="260131",
            prod_date="2024-01-15", shelf_life_months=24, gtin14="00012345600012",
            serial="SN000123", pack_qty_carton=10, pack_qty_coa=10)


def case(cid, desc, overrides, exp_verdict, exp_codes):
    rec = dict(BASE)
    rec.update(overrides)
    out = lm.reconcile(rec)
    return {
        "id": cid, "description": desc, "overrides": overrides,
        "expected_verdict": exp_verdict, "expected_codes": exp_codes,
        "computed_verdict": out["verdict"], "computed_codes": out["codes"],
        "peptide_span_mg": [round(x, 4) for x in out["peptide_span_mg"]]
        if out["peptide_span_mg"] else None,
    }


cases = [
    case("LC-01", "all three documents agree; fill covers the claim at the low bound",
         {}, "consistent", []),
    case("LC-02", "CoA lot differs from vial/carton lot",
         {"coa_lot": "L2412B"}, "blocked", ["L01_LOT_MISMATCH"]),
    case("LC-03", "lot differs only by case and space",
         {"vial_lot": " l2412a "}, "query", ["L02_LOT_FORMAT_ONLY"]),
    case("LC-04", "10.5 mg declared fill at 85 % content cannot carry a 10 mg peptide claim",
         {"declared_fill_mg": 10.5}, "blocked", ["L05_PEPTIDE_SHORTFALL"]),
    case("LC-05", "12.13 mg fill at 85 % content and 3 % tolerance clears the 10 mg claim",
         {"declared_fill_mg": 12.13}, "consistent", []),
    case("LC-06", "label states 10 mg with no basis",
         {"claim_kind": "unspecified"}, "query", ["L04_CLAIM_BASIS_UNSPECIFIED"]),
    case("LC-07", "label states 10 mg as-is powder at 85 % content",
         {"claim_kind": "as-is", "declared_fill_mg": 10.0}, "query",
         ["L06_BASIS_READING_GAP"]),
    case("LC-08", "CoA storage statement contradicts label storage statement",
         {"storage_coa": "15-25 C"}, "blocked", ["L07_STORAGE_MISMATCH"]),
    case("LC-09", "expiry encoded as 30 February",
         {"expiry_yymmdd": "260230"}, "blocked", ["L09_EXPIRY_INVALID"]),
    case("LC-10", "expiry uses the same-day convention (260115) instead of month end (260131)",
         {"expiry_yymmdd": "260115"}, "query", ["L10b_EXPIRY_SAME_DAY_CONVENTION"]),
    case("LC-11", "expiry 260601 is past the 24-month shelf-life end 260131",
         {"expiry_yymmdd": "260601"}, "blocked", ["L10_EXPIRY_BEYOND_SHELF_LIFE"]),
    case("LC-12", "GTIN check digit fails after a single digit change",
         {"gtin14": "00012345600013"}, "blocked", ["L11_GTIN_CHECKSUM_INVALID"]),
    case("LC-13", "label version missing from artwork record",
         {"label_version": ""}, "query", ["L08_LABEL_VERSION_MISSING"]),
    case("LC-14", "carton says 12 vials, CoA says 10",
         {"pack_qty_carton": 12}, "blocked", ["L13_PACK_QTY_MISMATCH"]),
    case("LC-15", "no unit serial on the vial label",
         {"serial": None}, "query", ["L12_SERIAL_MISSING"]),
    case("LC-16", "storage wording differs only by dash and degree sign",
         {"storage_coa": "2 \u2013 8 \u00b0C"}, "consistent", []),
]
for c in cases:
    assert c["computed_verdict"] == c["expected_verdict"], c
    assert sorted(c["computed_codes"]) == sorted(c["expected_codes"]), c

with open(os.path.join(OUT, "labeling-cases.json"), "w", encoding="utf-8") as fh:
    json.dump({"record_base": BASE, "cases": cases}, fh, ensure_ascii=False, indent=2)
print(f"  labeling-cases.json: {len(cases)} cases, {os.path.getsize(os.path.join(OUT, 'labeling-cases.json'))} B")

# 9. calculator copy -----------------------------------------------------------
shutil.copyfile(os.path.join(HERE, "label_math.py"), os.path.join(OUT, "label_check.py"))
print(f"  label_check.py: {os.path.getsize(os.path.join(OUT, 'label_check.py'))} B")

# 10. README -------------------------------------------------------------------
# anchors recomputed here so the prose cannot drift from the tables
req_10_85 = lm.required_fill_mg(10, 0.85, 0.0)
req_10_85_3 = lm.required_fill_mg(10, 0.85, 0.03)
of_10_85_3 = lm.overfill_pct(req_10_85_3, 10)
lo_no, hi_no = lm.delivered_bounds(10, 0.85, 0.03)
lo_12_13, hi_12_13 = lm.delivered_bounds(12.13, 0.85, 0.03)
prod = dt.date(2024, 1, 15)
eom24 = lm.add_months(prod, 24, "end_of_month")
same24 = lm.add_months(prod, 24, "same_day")

README = f"""# Label, carton and CoA reconciliation arithmetic

Everything in this directory is a deterministic function of stated inputs: a
label claim, a net-peptide content fraction, a fill tolerance, GS1 element
strings, a production date and a shelf-life in months.  No measured or fitted
data is used, so every number can be re-derived with `label_check.py`.

## Files

- `fill-overfill-reconciliation.csv` — claim 5-30 mg x content 1.00-0.75 at a
  3 % fill tolerance: fill target without and with tolerance, overfill %, and
  the peptide actually delivered if the powder is filled at the untoleranced
  target (the low and high bounds of that fill).
- `claim-basis-conversion.csv` — the same claim x content grid with zero
  tolerance, showing the powder needed for a peptide claim and the peptide
  actually present if the label number is read as powder (the reading gap).
- `declared-fill-margin.csv` — declared fill 10.0-13.0 mg at 85 % content and
  3 % tolerance: low/high peptide and the margin against a 10 mg claim.
- `gtin14-checkdigit.csv` — ten GTIN-14 bodies with computed check digit, a
  single-digit tamper row and whether the tampered code still validates.
- `gs1-ai-structure.csv` — eleven Application Identifiers seen on vial and
  carton labels: fixed or variable length, digit count, meaning, example and
  parsing note (including the FNC1 termination rule).
- `expiry-date-arithmetic.csv` — production date x shelf-life months under the
  month-end and same-day conventions, with the gap in days, the YYMMDD encodings
  and days to expiry from 2026-12-21.
- `label-reconciliation-matrix.csv` — nineteen checks across vial label, carton
  label and CoA with severity (blocking or query), example mismatch and action.
- `labeling-cases.json` — sixteen fixed review cases with expected verdict,
  expected codes and computed result.
- `label_check.py` — the functions, plus a `--selftest` (60 checks) and a CLI
  (`--gtin`, `--fill`, `--expiry`).

## Six findings a buyer can check

1. **The label number needs a basis.** A 10 mg claim read as peptide mass needs
   {req_10_85:.4f} mg of powder at 85 % net peptide content with no tolerance,
   and {req_10_85_3:.4f} mg once a 3 % fill tolerance must be covered at the low
   bound — an overfill of {of_10_85_3:.2f} %. Read as powder instead, the same
   10 mg vial contains 8.50 mg of peptide, a 15 % gap.
2. **No overfill means the low bound is short.** Filling 10 mg of powder to a
   10 mg label at 85 % content and 3 % tolerance delivers {lo_no:.3f} to
   {hi_no:.3f} mg of peptide — never the claimed 10 mg. Filling 12.13 mg
   delivers {lo_12_13:.3f} to {hi_12_13:.3f} mg and only just clears the claim.
3. **The check digit is one digit of arithmetic, not a formality.** The GTIN-14
   body 0001234560001 carries check digit 2; changing the last data digit to 2
   changes the check digit and the old code fails validation. A label whose 2D
   code fails mod-10 has never been through a print verification.
4. **Variable-length AIs need FNC1.** A lot of `L2412A` followed by serial
   `SN000123` without the FNC1 separator parses as one AI 10 value containing
   the serial; the scanner still beeps. Fixed-length AIs (01, 17, 11, 15, 20)
   do not have this problem.
5. **YYMMDD has two silent conventions.** Production 2024-01-15 plus 24 months
   is {eom24.isoformat()} under the month-end convention (260131) but
   {same24.isoformat()} under the same-day convention (260115) — a
   {lm.days_between(same24, eom24)}-day difference on the same label, and DD=00
   encodes the month end explicitly.
6. **Expiry is capped by the shelf-life arithmetic.** An expiry encoded past the
   month-end of production plus shelf life (for example 260601 against 24 months
   from 2024-01-15) cannot come from the stated shelf life. A date like 260230
   is not a calendar date at all.

## Boundaries

Values are arithmetic examples, not a substitute for a label-proof approval, a
transcript of a DataMatrix decode, or a regulatory determination.  The supplier
documents compared here are illustrative; the prefix 0950 in the GTIN examples
is a synthetic sequence, not a company prefix.  Nothing here is a handling
instruction, a storage instruction, a dose or a statement about any biological
effect.
"""
with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8") as fh:
    fh.write(README)
print(f"  README.md: {os.path.getsize(os.path.join(OUT, 'README.md'))} B")
print("done ->", OUT)
