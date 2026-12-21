# Label, carton and CoA reconciliation arithmetic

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
   11.7647 mg of powder at 85 % net peptide content with no tolerance,
   and 12.1286 mg once a 3 % fill tolerance must be covered at the low
   bound — an overfill of 21.29 %. Read as powder instead, the same
   10 mg vial contains 8.50 mg of peptide, a 15 % gap.
2. **No overfill means the low bound is short.** Filling 10 mg of powder to a
   10 mg label at 85 % content and 3 % tolerance delivers 8.245 to
   8.755 mg of peptide — never the claimed 10 mg. Filling 12.13 mg
   delivers 10.001 to 10.620 mg and only just clears the claim.
3. **The check digit is one digit of arithmetic, not a formality.** The GTIN-14
   body 0001234560001 carries check digit 2; changing the last data digit to 2
   changes the check digit and the old code fails validation. A label whose 2D
   code fails mod-10 has never been through a print verification.
4. **Variable-length AIs need FNC1.** A lot of `L2412A` followed by serial
   `SN000123` without the FNC1 separator parses as one AI 10 value containing
   the serial; the scanner still beeps. Fixed-length AIs (01, 17, 11, 15, 20)
   do not have this problem.
5. **YYMMDD has two silent conventions.** Production 2024-01-15 plus 24 months
   is 2026-01-31 under the month-end convention (260131) but
   2026-01-15 under the same-day convention (260115) — a
   16-day difference on the same label, and DD=00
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
