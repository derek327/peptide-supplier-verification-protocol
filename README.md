# Helix Peptide — Research Supplier Verification Protocol

Open reference document for institutional and laboratory buyers evaluating
research-grade peptide suppliers. Published by Helix Peptide as part of our
documentation-first procurement standard.

**Site:** https://gethelixpeptide.com
**CoA / QA standard:** https://helixgmppeptides.com/coa-guide
**OEM / private label:** https://helixpeptideoem.com
**Wholesale / bulk:** https://helixpeptidesupply.com

## Repository contents

- `docs/coa-field-guide.md` — field-by-field guide to verifying a Certificate of Analysis
- `docs/coa-document-forensics.md` — detecting recycled, templated and edited CoAs (cross-reference checks, PDF metadata, chromatogram reuse)
- `docs/hplc-method-notes.md` — how to judge whether an HPLC purity figure is meaningful
- `docs/lc-ms-identity-reading-guide.md` — how to read an LC-MS mass confirmation report (charge states, adducts, acceptance thresholds)
- `docs/lot-documentation-package-spec.md` — minimum lot file set for receiving / OEM handoff
- `docs/shipping-packaging-requirements.md` — packaging layers, temperature recording, and receiving inspection for research peptide shipments
- `docs/supplier-audit-questionnaire.md` — first-order questions for a new research-peptide supplier
- `docs/bpc-157-procurement-notes.md` — procurement documentation notes for BPC-157 research lots
- `docs/tirzepatide-procurement-notes.md` — C-terminal amidation, mass, and handling notes for tirzepatide lots
- `docs/ghk-cu-procurement-notes.md` — copper-complex verification notes for GHK-Cu lots
- `docs/retatrutide-procurement-notes.md` — procurement documentation checklist for retatrutide research lots
- `docs/lyophilized-stability-notes.md` — storage / reconstitution / documentation notes for lyophilized peptides
- `docs/temperature-excursion-protocol.md` — what to do when a shipment's temperature record shows an excursion (triage matrix, MKT arithmetic, its limits)
- `docs/purity-vs-peptide-content-math.md` — why HPLC area purity is not peptide content, and what determines the latter
- `docs/counterion-and-salt-forms.md` — how salt form and counterion move the peptide mass inside a labelled milligram
- `docs/synthesis-to-shelf-traceability.md` — testing whether a batch record connects a vial to one synthesis run (lot identifier scheme, five record sets, mass and date arithmetic)
- `docs/reconstitution-buffer-primer.md` — choosing a reconstitution diluent: pKa windows, buffer capacity, ionic strength versus osmolarity, and the arithmetic from label mass to concentration
- `docs/solubility-screen-design.md` — designing and reading a solubility screen: buffer-by-pH matrix with an adequacy column, concentration ladder mass budget, and the rules that turn observations into bounds
- `docs/sub-visible-particle-limits.md` — reading a particle statement: the 10/25 µm bins versus the 150 µm visibility convention, per-container versus per-mL limits across fills, Poisson counting resolution, dilution arithmetic, and what each counting method cannot see
- `docs/extractables-leachables-container-closure.md` — reading a container-closure E&L figure: surface-to-volume geometry, surface load to per-day exposure, why a first extract is a fraction of the total, migration kinetics over shelf life, and how the Arrhenius factor depends on the activation-energy assumption
- `docs/stability-protocol-design.md` — reading a stability protocol: five inputs behind a shelf life, timepoint structure, bracketing saving 1−2/n and its monotonicity debt, matrixing limits, capped extrapolation, and the confidence bound that sits well below the point estimate
- `docs/residual-moisture-notes.md` — reading a water-content figure: what five methods actually measure, the Karl Fischer sample budget where the titrant dominates, why a coulometric sample at 8 % water carries 8 points of weighing error, as-is versus dried basis, water in molar terms, and why the closure rather than the headspace is the water reservoir
- `docs/freeze-drying-cycle-audit.md` — reading a freeze-drying cycle claim: water load and sublimation energy, fill height versus ice thickness, the heat-transfer ceiling that sets the schedule, the useful chamber-pressure band, collapse margin, and secondary-drying kinetics
- `docs/label-carton-coa-reconciliation.md` — reconciling the vial label, carton label and CoA: label claim basis, overfill arithmetic at a fill tolerance, GTIN-14 check digits, GS1 element strings (fixed versus variable length, FNC1), expiry-date conventions and the nineteen-check severity matrix
- `scripts/coa_checklist.py` — CLI checklist that scores a CoA against a research-grade acceptance baseline (purity threshold, lot match, identity method, method statement)
- `scripts/reconstitution_calc.py` — buffer capacity, ionic strength, osmolarity and reconstitution-volume calculator with `--selftest`
- `scripts/solubility_screen.py` — buffer-adequacy, mass-budget and plate-reading engine with `--selftest`
- `scripts/particle_math.py` — particle limit table, per-container/per-mL conversion across fills, exact Poisson bounds, dilution arithmetic and a decision engine with `--selftest`
- `scripts/el_math.py` — container geometry (S/V), surface load to per-day exposure, sequential-extraction totals, first-order migration and Arrhenius factors, with a ten-case decision engine and `--selftest`
- `scripts/stability_math.py` — t90 for first- and zero-order decline, bracketing savings, extrapolation allowance, and a confidence-bounded shelf life from raw timepoints, with `--selftest`
- `scripts/build_moisture_datasets.py` / `out/residual-moisture/moisture_math.py` — build the residual-moisture pack under invariant assertions, and recompute any single figure (`--selftest`, 22 checks)
- `scripts/label_math.py` / `out/labeling-reconciliation/label_check.py` — GTIN-14 check digit, GS1 element-string parser, YYMMDD and shelf-life date arithmetic, fill/overfill arithmetic and the three-document reconciliation engine (`--selftest`, 60 checks; CLI `--gtin`, `--fill`, `--expiry`)
- `scripts/build_labeling_datasets.py` — build the labeling-reconciliation pack (7 CSV, 16 decision cases, README) from `label_math.py`

```bash
python3 scripts/coa_checklist.py --json coa.json   # exit 0 pass / 1 review / 2 fail
```

---

---

## 1. Lot-Specific Documentation

A catalog purity number is not sufficient. For each lot, request:

- Certificate of Analysis (CoA) for the **exact lot** to be shipped
- HPLC purity integration with chromatogram
- Identity confirmation by mass spectrometry (LC-MS or equivalent)
- Lot number printed on the vial **matching** the CoA

## 2. Analytical Acceptance Baseline

| Parameter | Research-grade expectation |
|---|---|
| HPLC purity | ≥ 95% (many buyers specify ≥ 98%) |
| Identity | Mass confirmation, not visual label check |
| Appearance | Documented per lot (color / physical form) |
| Residual solvents | Checked where applicable |

## 3. Verification Checklist Before Ordering

- [ ] CoA is lot-specific (not a generic "batch range")
- [ ] Named analytical lab or in-house method stated
- [ ] Vial label lot number will match CoA lot number
- [ ] Storage / stability statement provided
- [ ] Research-use-only permitted-use statement clear
- [ ] QA contact responsive within one business day

## 4. Construct Precision

Confirm the **exact construct** — sequence, salt/counter-ion form, and any
modification. Examples where catalogs are commonly confused:

- GHK-Cu (copper tripeptide complex) vs AHK-Cu vs Copper Tripeptide-1 (CTP-1)
- BPC-157 vs BPC-157 salts/acetate forms
- TB-500 fragment (Ac-LKKTETQ-NH2) vs full-length Thymosin Beta-4
- Retatrutide (tri-agonist) vs tirzepatide (dual) vs semaglutide (GLP-1)

Sequence confirmation is the first checkpoint before any protocol work.

## 5. Red Flags

- CoA without a matching lot number
- No identity method (HPLC "purity" with no mass confirmation)
- Pressure to order before documentation review
- Vague answers about the analytical lab or method

---

*This document is published for laboratory and research procurement use.
Helix Peptide supplies research-grade catalog peptides with batch
documentation. Buyers are responsible for compliance with local regulations
and permitted-use statements.*

License: CC BY 4.0 — free to cite with attribution.
