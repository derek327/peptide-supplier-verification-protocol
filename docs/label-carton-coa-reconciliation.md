# Label, carton and CoA reconciliation: the three-document arithmetic of a research peptide vial

A research peptide order arrives with three documents that describe the same physical object:
the **vial label**, the **carton label** and the **certificate of analysis (CoA)**. Most buyer
reviews read only the CoA and check the certificate number. That habit misses the fact that the
three documents make *different* kinds of claim, and that several of their disagreements can be
settled by arithmetic alone — before anyone opens the box, and without a laboratory.

This note sets out the arithmetic that connects the three documents: what a label mass means
when the powder is not 100 % peptide, how much powder a claim of "10 mg" actually requires once
fill tolerance is included, how a GTIN-14 check digit and a GS1 element string are constructed,
how a `YYMMDD` expiry date is bounded by the shelf life, and which mismatches between the three
documents should stop a batch rather than raise a question.

Everything below is closed-form. Companion files in `out/labeling-reconciliation/` and the
calculator `scripts/label_math.py` reproduce every number (`--selftest`, 60 checks).

---

## 1. The three documents claim different things

| document | what it asserts | fields that must agree | fields unique to it |
|---|---|---|---|
| vial label | identity of **this unit** | product name, labelled mass, lot, storage | unit serial (AI 21), 2D identifier |
| carton label | identity of the **pack** | same lot, same mass, same storage | pack quantity, GTIN on the carton |
| CoA | what **analysis** found on the lot | lot, mass basis, storage | purity, assay, water, counterion, release date |

Two consequences follow directly.

First, **the lot number must be identical on all three**. A laboratory result is only about a
lot; if the vial label says `L2412A` and the CoA says `L2412B`, the CoA describes a different
material and nothing else in the review matters. Case, spacing and separators (`L-2412-A` vs
`L2412A`) are normalisation, not a mismatch — but they still deserve a note in the review file,
because two formats for one lot number is how a traceability chain starts to drift.

Second, **only some fields are allowed to differ**. The carton carries a pack quantity the vial
cannot; the vial carries a serial the carton cannot. A disagreement on a field that *should* be
shared — lot, labelled mass, storage statement — is a contradiction, not a formatting
difference. The matrix below assigns every check a severity on that basis: **blocking** when
the arithmetic or the identity contradicts itself, **query** when the document is incomplete or
ambiguous.

---

## 2. The label number needs a basis

A vial label says **10 mg**. Ten milligrams of what?

Three readings are in ordinary use:

1. **peptide mass** — the number is the net peptide in the vial;
2. **as-is powder mass** — the number is the powder weighed into the vial, including
   counterion, residual water and residual solvents;
3. **unspecified** — the label does not say.

The gap between readings 1 and 2 is the net peptide content, and it is not small. With
counterion at 15 % and residuals around 0.5 %, a lyophilised peptide typically sits at 80–85 %
net content on an as-is basis. The `claim-basis-conversion.csv` table makes the conversion
explicit at zero tolerance:

| label claim | content 100 % | 90 % | 85 % | 80 % | 75 % |
|---|---|---|---|---|---|
| 10 mg, read as peptide → powder needed | 10.0000 | 11.1111 | 11.7647 | 12.5000 | 13.3333 |
| 10 mg, read as powder → peptide present | 10.00 | 9.00 | 8.50 | 8.00 | 7.50 |
| reading gap | 0 % | −10 % | −15 % | −20 % | −25 % |

At 85 % content, a label of "10 mg" that means *peptide* needs 11.7647 mg of powder, while the
same 10 mg read as powder carries only **8.50 mg of peptide** — a 15 % gap that no analytical
result on the CoA will announce, because the CoA purity figure (say 98.0 % by HPLC area) is not
peptide content and does not include counterion or water.

So the first check is qualitative, and it comes before any arithmetic: **does the label state
the basis?** If it does not, the number is not a specification. That is a query to the supplier,
not a rounding argument.

---

## 3. Overfill is arithmetic, not generosity

Once the basis is "peptide", the fill target has to cover two losses: the non-peptide fraction
(content) and the fill tolerance. The powder mass that still delivers the claimed peptide at
the **low** bound of a symmetric fill tolerance `t` is

```
fill_target = claim / (content * (1 - t))
```

and the deliberate overfill over the label claim is `fill_target / claim - 1`.

For a 10 mg peptide claim at 85 % content:

| tolerance | fill target | overfill |
|---|---|---|
| 0 % | 11.7647 mg | 17.65 % |
| 2 % | 12.0048 mg | 20.05 % |
| 3 % | 12.1286 mg | 21.29 % |
| 5 % | 12.3839 mg | 23.84 % |

`fill-overfill-reconciliation.csv` repeats this across claim 5–30 mg and content 1.00–0.75 at a
3 % tolerance: without the tolerance term the low bound falls below the claim at every content
below 100 %, and the overfill needed runs from 3.09 % (content 1.00) to 37.46 % (content 0.75).

The other direction is the useful audit: **given the fill the supplier declares, is the label
claim met at the low bound?** `declared-fill-margin.csv` answers it for a 10 mg peptide claim
at 85 % content and ±3 % tolerance:

| declared fill | fill window | peptide at low bound | peptide at high bound | vs 10 mg claim |
|---|---|---|---|---|
| 10.00 mg | 9.700–10.300 | 8.245 | 8.755 | −1.755 short |
| 10.50 mg | 10.185–10.815 | 8.657 | 9.193 | −1.343 short |
| 11.50 mg | 11.155–11.845 | 9.482 | 10.068 | −0.518 short |
| 12.00 mg | 11.640–12.360 | 9.894 | 10.506 | −0.106 short |
| 12.13 mg | 11.766–12.494 | 10.001 | 10.620 | meets |
| 13.00 mg | 12.610–13.390 | 10.719 | 11.382 | meets |

Note the shape. A vial filled to 12.00 mg — which *looks* like a 20 % overfill over the 10 mg
label — still fails at the low bound by 0.106 mg, because the tolerance and the content losses
compound. The threshold sits at 12.1286 mg, between the 12.00 and 12.13 rows. A supplier who
declares "10 mg label, 11 mg fill" has declared, in arithmetic, a vial that cannot contain
10 mg of peptide.

Two caveats keep this honest. The content figure used here must be the **as-is** net peptide
content from the CoA, not the HPLC purity figure. And if the supplier does not state a fill
tolerance at all, the low bound is unknown — which is itself a query: an unspecified fill
window cannot be reconciled with any claim.

---

## 4. The GTIN-14 check digit is one line of arithmetic

Unit-level 2D codes on vial labels and carton labels normally carry a GTIN-14 under AI 01.
Fourteen digits are thirteen data digits plus one check digit, computed by the GS1 mod-10 rule:
multiply the thirteen data digits by alternating weights **3, 1, 3, 1 …** starting with 3 at the
leftmost digit, sum, and take `(10 - sum mod 10) mod 10`.

Worked rows from `gtin14-checkdigit.csv`:

| base13 | check digit | GTIN-14 | one data digit changed | still valid? |
|---|---|---|---|---|
| 0001234560001 | 2 | 00012345600012 | 00012345600022 | no |
| 0001234567890 | 5 | 00012345678905 | 00012345678915 | no |
| 0950110153000 | 3 | 09501101530003 | 09501101530013 | no |
| 0000000000001 | 7 | 00000000000017 | 00000000000027 | no |
| 0123456789012 | 8 | 01234567890128 | 01234567890138 | no |

For the first row: 3×0+1×0+3×0+1×1+3×2+1×3+3×4+1×5+3×6+1×0+3×0+1×0+3×1 = 48, and
(10 − 8) mod 10 = 2.

Two practical points:

- **UPC-12 to GTIN-14 is padding, not recomputation.** A 12-digit UPC-A becomes a GTIN-14 by
  prefixing two zeros; the check digit is unchanged. `036000291452` (UPC-A) is
  `00036000291452` (GTIN-14).
- **A failing check digit means the code never passed a print check.** Every 2D verifier and
  every label print system validates mod-10; a code that fails it was either transcribed by
  hand or printed without verification. That is a blocking finding on a unit-level label even
  though it says nothing about the peptide itself, because the identifier is what the whole
  traceability chain is keyed to.

---

## 5. GS1 element strings: fixed length, variable length and the separator

What the 2D symbol actually encodes is an **element string**: a sequence of Application
Identifiers (AI) each followed by a value. Eleven AIs cover what normally appears on a vial or
carton label (`gs1-ai-structure.csv`):

| AI | meaning | length | digits |
|---|---|---|---|
| 00 | SSCC (logistics unit) | fixed | 18 |
| 01 | GTIN | fixed | 14 |
| 10 | batch / lot | variable | ≤ 20 |
| 11 | production date | fixed | 6 (YYMMDD) |
| 15 | best before | fixed | 6 |
| 17 | expiry | fixed | 6 |
| 20 | variant | fixed | 2 |
| 21 | serial | variable | ≤ 20 |
| 30 | variable count | variable | ≤ 8 |
| 37 | count | variable | ≤ 8 |
| 90 | internal (agreed) | variable | ≤ 30 |

The parsing rule that matters: **fixed-length fields need no separator, variable-length fields
do.** In the raw symbol a variable field in the middle of the string is terminated by the FNC1
character; a variable field at the very end runs to the end of the symbol.

Take `01 00012345600012`, `17 260131`, `10 L2412A`, `21 SN000123`:

- **with** FNC1 after the lot — `0100012345600012 17260131 10L2412A ⟨FNC1⟩ 21SN000123` —
  parses as four AIs: (`01`, `00012345600012`), (`17`, `260131`), (`10`, `L2412A`),
  (`21`, `SN000123`).
- **without** FNC1 — `…10L2412A21SN000123` — parses as three AIs, and the lot value becomes
  `L2412A21SN000123`. The scanner beeps, the field looks populated, and the lot number is wrong.

This is a silent failure in the literal sense: no checksum covers it. The way to catch it is to
compare the decoded lot with the human-readable lot on the same label; if the decoded value
contains the serial prefix, the encoder omitted FNC1.

One more parsing convention sits in the date fields: **a day of `00` means "last day of the
month"**. `260100` is 2026-01-31, `260200` is 2026-02-28, and `280200` is 2028-02-29 (leap
year). A date field of `260230` is not a date at all and should stop the review — no calendar
has 30 February, so the label cannot have been verified.

The two-digit year follows the GS1 century rule: a `YY` greater than the current year's last
two digits plus 49 belongs to the 1900s. With 2026 as the reference year, `75` is 2075 and `76`
is 1976. In practice a label written today (`260131`) is unambiguous, but the rule matters when
a parser reads an old lot or a system default, and a 1976 date on a peptide label should be
treated as an encoding error rather than a very old batch.

---

## 6. Expiry dates: two conventions, up to 30 days apart

Most labels compute expiry as **production date + shelf life in months, at the end of that
month**. Some compute it as **production date + months, same day**, clamping to the month
length. `expiry-date-arithmetic.csv` runs both:

| production | shelf life | month-end expiry | same-day expiry | gap |
|---|---|---|---|---|
| 2024-01-15 | 24 mo | 2026-01-31 (`260131`) | 2026-01-15 (`260115`) | 16 d |
| 2024-06-30 | 18 mo | 2025-12-31 (`251231`) | 2025-12-30 (`251230`) | 1 d |
| 2025-03-15 | 36 mo | 2028-03-31 (`280331`) | 2028-03-15 (`280315`) | 16 d |
| 2025-07-01 | 6 mo | 2026-01-31 (`260131`) | 2026-01-01 (`260101`) | 30 d |
| 2026-01-01 | 12 mo | 2027-01-31 (`270131`) | 2027-01-01 (`270101`) | 30 d |
| 2024-02-29 | 24 mo | 2026-02-28 (`260228`) | 2026-02-28 (`260228`) | 0 d |

Three things follow.

1. **A date on its own does not tell you the convention** unless it falls at a month end, in
   which case it is identical under both. The distinguishing rows are the ones where the day is
   not the last day of a month: `260115` implies same-day, `260131` implies month-end.
2. **The gap is real shelf life.** Against a 2026-12-21 reference date, `270131` has 41 days
   remaining and `270101` has 11 — the same production date and the same "12 months" statement
   differ by 30 days of claim. A CoA that states "expiry: 12 months from manufacture" and a label
   that encodes the same-day reading has quietly given away a month.
3. **Expiry is bounded by the shelf life.** If production is 2024-01-15 and the shelf life is
   24 months, the latest defensible expiry is 2026-01-31. An encoded `260601` is five months
   beyond anything the shelf-life statement supports — a blocking contradiction regardless of
   which convention the supplier claims to use.

The reconciliation engine therefore checks three things on the expiry field, in order: is it a
valid calendar date; is it later than production + shelf life (blocking); and does it use the
same-day reading where that differs from month-end (query, with the gap in days).

---

## 7. The reconciliation matrix: nineteen checks, two severities

`label-reconciliation-matrix.csv` lists the checks with the documents they compare, the rule
and the action. The severity split is the part worth quoting:

**Blocking** (the documents contradict themselves or each other):

- `L01` lot differs between vial, carton and CoA;
- `L03` labelled mass differs between the vial label and the CoA (more than 0.01 mg);
- `L05` the low bound of the declared fill × content is below a peptide claim;
- `L07` storage statements differ (e.g. `2-8 C` on the label, `15-25 C` on the CoA);
- `L09` expiry is not a calendar date;
- `L10` expiry is later than production + shelf life;
- `L11` the GTIN-14 check digit fails;
- `L13` pack quantity differs between carton and CoA.

**Query** (the document is incomplete or ambiguous):

- `L02` lot differs only by case, spaces or separators — record the normalisation;
- `L02b` CoA lot missing; `L03b` vial mass missing; `L04` claim basis not stated;
- `L06` as-is label carries less peptide than the number suggests;
- `L07b` CoA omits storage; `L08` label version missing from the artwork record;
- `L09b` expiry missing; `L10b` same-day expiry convention;
- `L11b` no machine-readable identifier; `L12` no unit serial on the vial.

The split is not cosmetic. A lot mismatch and a storage contradiction mean the batch cannot be
released against these documents at all; an unspecified basis or a missing label version means
the documents are not yet reviewable. Mixing the two is how a review ends up either ignoring a
real contradiction or escalating a formatting difference.

---

## 8. Failure modes the arithmetic identifies without a laboratory

`labeling-cases.json` runs sixteen fixed cases through the engine, each with an expected
verdict and reason codes. The eight patterns they illustrate:

1. **Basis gap** — label "10 mg", basis unspecified, content 85 %. Query. The 15 % gap between
   readings 1 and 2 is invisible until the basis is written down.
2. **Peptide shortfall** — 10 mg peptide claim, 10.5 mg declared fill, 85 % content, ±3 %:
   low bound 8.657 mg. Blocking.
3. **Threshold effect** — the same claim with 12.00 mg fill still fails (9.894 mg), while
   12.13 mg passes (10.001 mg). The pass/fail line is 12.1286 mg, not 12 mg.
4. **Check-digit failure** — one data digit changed on a valid GTIN; the printed check digit no
   longer matches. Blocking: the identifier was never verified.
5. **FNC1 swallow** — lot value decodes as `L2412A21SN000123`. The symbol scans; the lot is
   wrong. Caught by comparing decoded and human-readable lot.
6. **Impossible date** — `260230`. Blocking; no verification step ran.
7. **Convention drift** — expiry `260115` against a month-end shelf life ending `260131`. Query,
   with 16 days of claim left unstated.
8. **Expiry beyond shelf life** — `260601` against 24 months from 2024-01-15. Blocking; expiry
   cannot exceed what the shelf-life statement supports.

Each of these is a statement about the documents, not about the peptide. That is the point:
documentation review is an arithmetic exercise first, and a laboratory exercise only for the
questions arithmetic cannot reach (identity by mass spectrometry, purity by HPLC, water by Karl
Fischer, content by assay).

---

## 9. Eight questions for the supplier

1. Does the label mass mean net peptide, as-is powder, or something else — and is the basis
   printed on the label, not just in email?
2. What is the fill target and its tolerance, in mg of powder, for each labelled claim?
3. What is the as-is net peptide content of this lot, and does the CoA state it next to the
   purity figure?
4. Which of the three documents carries the GTIN-14, and can you send a decode dump of the
   actual 2D symbol (with separators shown) for this lot?
5. Is the lot number on the CoA character-for-character the one printed on the vial and carton?
6. Which expiry convention do you use — month-end or same-day — and what shelf life in months
   does the CoA state?
7. What is the label version, and which artwork revision does this batch correspond to?
8. Does the vial carry a unit serial (AI 21) or only the lot?

---

## 10. How to reproduce the numbers

```
python3 scripts/label_math.py --selftest
python3 scripts/label_math.py --gtin 0001234560001          # -> GTIN-14 00012345600012
python3 scripts/label_math.py --gtin 00012345600013         # -> valid=False
python3 scripts/label_math.py --fill 10 0.85 0.03           # -> 12.1286 mg, overfill 21.29 %
python3 scripts/label_math.py --expiry 2024-01-15 24 260115 # -> gap_days=16
python3 scripts/build_labeling_datasets.py                  # rebuilds the CSV/JSON/README
```

The calculator also exposes the reconciliation engine (`reconcile(record)`) which returns
`consistent`, `query` or `blocked` with the reason codes used throughout this note.

---

## 11. Boundaries

These are arithmetic examples, not a label-proof approval, a decode transcript of any particular
DataMatrix, or a regulatory determination. The supplier documents compared here are illustrative
inputs; the GTIN prefixes used in the examples are synthetic sequences, not company prefixes.
The tolerances and content values used here are example inputs whose sensitivity the tables
quantify but do not measure. Nothing here is a handling instruction, a storage instruction, a
dose, or a statement about any biological effect. Passing every check in the matrix means the
three documents are internally consistent — it does not establish that the powder matches them.

*Reference pages for this note and for the review workflow:*
**<https://gethelixpeptide.com/quality>** *(documentation structure and review workflow)* and
**<https://gethelixpeptide.com/news/lot-traceability-beats-anonymous-rankings>** *(why the lot
identifier is the unit of traceability)*.
