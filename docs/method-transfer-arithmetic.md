# Method transfer arithmetic: deciding whether two laboratories measured the same method

A method transfer is the step where a procedure that was developed and shown to work in one
laboratory is placed in a second laboratory (or on a second instrument, or with a second analyst)
and the buyer is handed a short report that says the transfer was successful. The report usually
contains two sets of results on one lot, a sentence saying the difference was not statistically
significant, and a conclusion.

Almost all of the arithmetic that decides whether that conclusion holds is missing from the
report. This note sets out the arithmetic that is missing: how the two laboratories' standard
deviations pool, how large a difference the design could have found, why "not significant" and
"equivalent" are different measurements, what a declared equivalence limit does to the verdict,
how many replicates a given limit actually requires, how the variance splits between method and
laboratory, and why a single check sample cannot carry a transfer on its own.

Every number below is closed form. Companion files in `out/method-transfer/` and the calculator
`scripts/method_transfer_math.py` reproduce all of them (`--selftest`, 15 checks; the t and F
quantiles are computed in the script by inverting the regularised incomplete beta function, so
no statistics package is needed).

---

## 1. What actually travels in a transfer

Four things move from the originating laboratory to the receiving one, and a transfer report is
only interpretable if it names all four:

1. **the procedure** — column, mobile phase, gradient, wavelength, injection volume, integration
   rules, the exact wording of the system suitability criteria;
2. **the equipment** — instrument model, detector, column serial or lot, calibration status;
3. **the operator** — who ran it, and whether they were trained on this procedure;
4. **the sample set** — which lot, how many vials, how many replicate injections, and whether the
   two laboratories received material from the same lot.

The established regulatory framing lists four approaches to a transfer: comparative testing of
the same lot by both laboratories, co-validation of the receiving laboratory against the sending
laboratory's data, a partial revalidation in the receiving laboratory, and a waiver when the
procedure is unchanged and the receiving laboratory is already qualified on it. All four end in
the same arithmetic question — **are the two sets of numbers close enough, and close enough on
which declared limit?** Everything below answers that question; it does not answer whether the
procedure itself is fit for its purpose.

One structural point first: a transfer report compares **two estimates**, not two truths. Each
laboratory's mean has its own standard error, and each laboratory's standard deviation is itself
estimated from a handful of replicates. With six replicates per laboratory (the most common
design in supplier reports) both estimates are noisy, which is exactly why the report has to
carry n, s and df rather than a conclusion alone.

---

## 2. Pooling the two standard deviations, and the F ratio

The first quantity that has to be formed is the pooled standard deviation. With s₁, s₂ and n₁,
n₂ replicates:

```
s_p = sqrt( ((n1 − 1) s1² + (n2 − 1) s2²) / (n1 + n2 − 2) )
df  = n1 + n2 − 2
```

For the worked pair used throughout this note — laboratory A reports 99.12 % with s = 0.42
(n = 6), laboratory B reports 98.74 % with s = 0.61 (n = 6):

```
s_p = sqrt( (5 × 0.42² + 5 × 0.61²) / 10 ) = 0.5237    df = 10
```

The spread between the two laboratories is then tested as a variance ratio:

```
F = larger s² / smaller s² = 0.61² / 0.42² = 2.1094     F(0.95; 5, 5) = 5.0503
```

2.1094 is below the critical value of 5.0503, so the two precisions are **not** significantly
different at 95 %. That sentence is weaker than it sounds. With five degrees of freedom in each
denominator the test only fires when one laboratory's SD is more than √5.0503 = 2.247 times the
other's — a laboratory can be twice as noisy as the sending laboratory and still pass. The
`pooled-sd-and-f-ratio.csv` table walks nine pairs of SDs through this calculation: 0.30 against
0.85 is the only pair in the grid that trips the limit (F = 8.03), and 0.30 against 0.61
(F = 4.13) passes while the SDs still differ by a factor of two.

The practical consequence is that the F test is a **one-sided gate against a gross precision
mismatch**, not evidence of comparable precision. If precision comparability matters, it has to
be stated as an acceptance limit on the ratio of the two SDs (for example "s receiving ≤ 1.5 ×
s sending"), not left to the significance test.

---

## 3. The difference of the two means, and what a p-value does not say

With the pooled SD in hand the standard error of the difference follows directly:

```
SE(diff) = s_p × sqrt(1/n1 + 1/n2) = 0.5237 × sqrt(1/6 + 1/6) = 0.3024
t = |mean1 − mean2| / SE = 0.38 / 0.3024 = 1.2568    df = 10
p (two-sided) = 0.2374
CI 95 % = 0.38 ± t(0.975, 10) × SE = 0.38 ± 2.2281 × 0.3024 = 0.38 ± 0.6737
        = (−0.2937, +1.0537)   (difference expressed as A − B)
```

The report will say "the difference of 0.38 percentage points was not statistically significant".
That statement is correct and it is not an answer to the transfer question. The confidence
interval runs from −0.29 to +1.05. A true difference of one full percentage point is entirely
consistent with these data. So is equality. The data cannot distinguish them.

Put the other way round: this design (n = 6 per laboratory, s_p = 0.52) can only find a
difference of about

```
detectable diff at 80 % power = (z(0.975) + z(0.80)) × SE = (1.960 + 0.842) × 0.3024 = 0.85
```

and below 0.85 percentage points the test is effectively blind. Laboratory B could be biased low
by 0.8 points — the kind of shift that matters on a 95.0 % lower specification — and the report
would still say "not significant". A non-significant result from a design with 80 % power at
0.85 points says nothing about differences smaller than that.

---

## 4. Equivalence: the limit is declared before the data, and it decides everything

The question a transfer actually asks is not "are the means different" but **"is the difference
smaller than a limit we agreed in advance"**. The standard construction is a pair of one-sided
tests read off the same two-sided 90–95 % interval: declare a limit δ, and require the whole
interval of the difference to fall inside ±δ.

Applying that to the interval above (δ expressed in percentage points):

| declared δ | CI (−0.2937, +1.0537) | verdict |
|---|---|---|
| 0.5 | upper bound 1.054 ≫ 0.5 | not shown |
| 1.0 | upper bound 1.054 > 1.0 | not shown |
| 1.2 | both bounds inside ±1.2 | shown equivalent |
| 1.1 | 1.054 < 1.1 | shown equivalent |

The identical data pass or fail depending on a number that the supplier wrote into the protocol.
That is not a flaw of the arithmetic — it is the reason the limit must be declared before the
experiment, and the reason a review that reads only the verdict cannot tell what was claimed.

Two arithmetic ceilings follow from the same expression, and they are worth memorising:

**Ceiling 1 — the interval width sets a floor on δ.** At n = 6 per laboratory and s_p = 0.5237
the CI half-width is 0.6737 whatever the data are. If the observed difference is zero the
interval is (−0.674, +0.674), so **no δ below 0.674 can ever be shown at that sample size**. For
the observed 0.38 the largest admissible δ is 1.054. Raising n moves the floor: the half-width
falls to 0.5616 at n = 8, 0.5234 at n = 9, 0.4920 at n = 10 and 0.4239 at n = 13 (see
`ci-vs-prediction-interval.csv`). To show δ = 0.5 on a zero difference needs n = 10 per
laboratory; to show it with 80 % power when the true difference is zero needs more.

**Ceiling 2 — required n scales with (σ/δ)².** For equal groups at one-sided α = 0.05 and a
stated power:

```
n per group = 2 (z(1−α) + z(power))² × (σ/δ)²
80 % power, α 0.05:   n = 12.37 × (σ/δ)²
90 % power, α 0.05:   n = 17.13 × (σ/δ)²
```

The `equivalence-sample-size.csv` table (σ = 0.5 fixed, δ from 0.25 to 2.0):

| δ/σ | δ | n per group, 80 % | 90 % | 95 % | total, 80 % |
|---|---|---|---|---|---|
| 0.5 | 0.25 | 50 | 69 | 87 | 100 |
| 1.0 | 0.50 | 13 | 18 | 22 | 26 |
| 1.5 | 0.75 | 6 | 8 | 10 | 12 |
| 2.0 | 1.00 | 4 | 5 | 6 | 8 |
| 2.5 | 1.25 | 2 | 3 | 4 | 4 |
| 3.0 | 1.50 | 2 | 2 | 3 | 4 |
| 4.0 | 2.00 | 1 | 2 | 2 | 2 |

Halving δ costs four times the replicates: this is the single most common reason a transfer
protocol turns out to be underpowered after the fact. With σ = 0.5237 the numbers are 14 per
laboratory for δ = 0.5, 4 for δ = 1.0 and 2 for δ = 1.26.

The power table (`power-vs-n.csv`, σ = 0.5, two-sided α = 0.05) makes the same point from the
other direction: at n = 4 per laboratory, a true difference of 0.5 points is detected 29 % of the
time; at n = 13 it is detected 72 % of the time; a true difference of 1.0 point is detected 81 %
of the time at n = 4 and 99.9 % of the time at n = 13. A study with n = 3 per laboratory and a
0.5-point true difference fails to detect it 77 % of the time.

---

## 5. Where δ comes from: the repeatability and reproducibility limits

A declared limit is only defensible if it is tied to a stated source of variation. The classical
limits from interlaboratory method evaluation are:

```
repeatability limit      r = 2.8 × s_r
reproducibility limit    R = 2.8 × s_R
s_R² = s_r² + s_L²       (repeatability variance + between-laboratory variance)
```

The factor 2.8 is the two-sided 95 % multiplier for the difference of two single measurements
(1.96 × √2). Read plainly: two single results from the same laboratory on the same material
differ by more than r only 5 % of the time.

The variance split is the part most often omitted. `variance-components.csv` (nine pairs of s_r
and s_L):

| s_r | s_L | s_R | % of variance from the laboratory | r | R |
|---|---|---|---|---|---|
| 0.30 | 0.10 | 0.3162 | 10.0 | 0.84 | 0.885 |
| 0.30 | 0.30 | 0.4243 | 50.0 | 0.84 | 1.188 |
| 0.30 | 0.60 | 0.6708 | 80.0 | 0.84 | 1.878 |
| 0.45 | 0.10 | 0.4610 | 4.71 | 1.26 | 1.291 |
| 0.45 | 0.30 | 0.5408 | 30.77 | 1.26 | 1.514 |
| 0.45 | 0.60 | 0.7500 | 64.0 | 1.26 | 2.100 |
| 0.60 | 0.60 | 0.8485 | 50.0 | 1.68 | 2.376 |

Take the middle row: a method with within-laboratory s_r = 0.45 and between-laboratory
s_L = 0.30 has a reproducibility SD of 0.5408 and a limit R of 1.514; 30.77 % of the total
variance is the laboratory, 69.23 % is the method. When the lab share passes 50 % — the s_r 0.45,
s_L 0.60 row at 64 % — the transfer result is mostly a measurement of the receiving laboratory
rather than of the material, and a δ justified from s_r alone (r = 1.26) is smaller than the
spread the laboratories will show on identical material (R = 2.10). A protocol that sets δ from
r while reporting R = 1.7 r cannot be satisfied by the routine method.

This also gives a principled default for δ: **δ = r of the sending laboratory** means "the
receiving laboratory's bias may be as large as the disagreement the method already tolerates
between two of its own single measurements". With s_r = 0.45 that is δ = 1.26, which the n = 6
design above does not reach (largest admissible δ was 1.054) and which needs 3 replicates per
laboratory at 80 % power if the true difference is zero (2.14, rounded up).

---

## 6. A single check sample cannot carry a transfer

The most common token transfer design is: the receiving laboratory analyses one check sample and
reports a value inside the specification. The arithmetic of the interval makes clear why this is
not evidence of equivalence.

For the mean of n replicates the confidence interval half-width is t × s / √n; for a **single
future measurement** it is the prediction interval half-width, t × s × √(1 + 1/n). Both at 95 %,
with s = 0.53:

| n | CI half | PI half | PI / CI | CI around 99.12 | PI around 99.12 |
|---|---|---|---|---|---|
| 3 | 1.3166 | 2.6332 | 2.00 | 97.80–100.44 | 96.49–101.75 |
| 5 | 0.6581 | 1.6120 | 2.45 | 98.46–99.78 | 97.51–100.73 |
| 6 | 0.5562 | 1.4716 | 2.65 | 98.56–99.68 | 97.65–100.59 |
| 10 | 0.3791 | 1.2575 | 3.32 | 98.74–99.50 | 97.86–100.38 |
| 20 | 0.2480 | 1.1367 | 4.58 | 98.87–99.37 | 97.98–100.26 |

At n = 6 the interval that a single check result is supposed to fall into is 2.65 times wider
than the interval that describes the mean; at n = 20 it is 4.58 times wider. A check result of
98.4 sits inside the n = 6 prediction interval (97.648–100.592) and a single result of 97.5 sits
outside it — but a single result outside a 95 % prediction interval happens once in twenty by
chance, and a single result inside it is exactly what one measurement of a similar material looks
like whether or not the method has been transferred. The design has no power to detect a bias: it
is one observation checked against its own spread.

If a check sample is all the receiving laboratory can run, the honest arithmetic statement is the
prediction interval, and the pass rule should be written on it: "the result must lie within
±t·s·√(1 + 1/n) of the sending laboratory's mean". That is a detection rule for gross error, not
a transfer validation.

---

## 7. Reporting and rounding

Three reporting habits move the verdict without changing the data.

**Rounding to the reporting decimal.** A difference of 0.38 reported to one decimal becomes 0.4.
Against a declared δ of 0.4 the rounded number is on the limit while the raw difference is inside
it (MT-13 and MT-14 in the case file). Report the difference and the interval to one more decimal
than the specification, and compare the raw difference.

**Quoting the standard deviation without its degrees of freedom.** s = 0.61 from six replicates
carries five degrees of freedom; its own 95 % interval is wide. A receiving laboratory's SD can
be quoted as "comparable" when the sd itself is uncertain by tens of percent. State n.

**Comparing means but not variances.** A laboratory whose mean matches but whose SD is 2.25× the
sending laboratory's passes every mean test and fails the comparability question. Report both, or
state that only the mean was compared.

---

## 8. Eight transfer failures that arithmetic can see

1. **Gross precision mismatch hidden behind a mean comparison.** s 0.30 vs 0.85, F = 8.03 >
   5.05; the means agree and the report is silent on SD.
2. **A difference of means declared not significant with n = 3–6.** The design can only find a
   difference of about 0.85 points; smaller true biases are invisible.
3. **Equivalence claimed against a δ the interval cannot reach.** CI half-width at n = 6 is
   0.674, so δ = 0.5 cannot pass whatever the data are.
4. **δ chosen after the data.** The same interval passes at δ = 1.2 and fails at 1.0; a
   post-hoc limit has no protective value.
5. **δ taken from repeatability while R is 1.5× larger.** The protocol is then unsatisfiable by
   the routine method.
6. **Laboratory-dominated variance described as a successful transfer.** s_r 0.45, s_L 0.60 →
   64 % laboratory; the two laboratories agree on average and still disagree between runs.
7. **A single check result inside the specification described as a validation.** It is inside a
   prediction interval 2.6× wider than the interval on the mean; one result cannot show
   equivalence.
8. **Verdict reported at a rounded value on the wrong side of the limit.** 0.38 → 0.4 against
   δ = 0.4.

Each of the fourteen cases in `transfer-cases.json` states the inputs, the expected verdict and
the computed one, so a review can be run against them before it is run against a supplier
report.

---

## 9. Eight questions to ask about a transfer report

1. Which of the four approaches was used (comparative testing, co-validation, revalidation,
   waiver), and on which lot?
2. What were n₁, n₂, s₁, s₂ and the df, per laboratory, per test?
3. Was δ declared before the experiment, and what was it tied to — the specification, r, R, or a
   round number?
4. Was the same lot sent to both laboratories, and is the lot number on both reports the same?
5. Were the same column lot, mobile phase and instrument settings used in both, stated
   explicitly?
6. What is the CI of the difference, and does it fit inside ±δ?
7. If the means agreed, was precision also compared, and against which limit?
8. If only a check sample was run, was its acceptance window the prediction interval, and by how
   much does it exceed the interval on the mean?

---

## 10. How to reproduce the numbers

```
python3 scripts/method_transfer_math.py --selftest          # t/F anchors + 7 internal checks
python3 scripts/build_method_transfer_datasets.py           # rebuilds the CSV/JSON here
python3 scripts/method_transfer_math.py                    # module docstring
```

The calculator exposes `pooled_sd`, `variance_ratio`, `f_ppf`, `t_ppf`, `t_two_sided_p`,
`two_lab_compare`, `equivalence_at`, `sample_size_per_group`, `variance_components`,
`repeatability_limit`, `reproducibility_limit`, `ci_half`, `prediction_half` and
`power_two_sided`; `preflight`-style assertions are in the selftest.

Anchor values checked in the selftest: t(0.975, 10) = 2.2281, t(0.95, 5) = 2.0150,
t(0.975, 4) = 2.7764, F(0.95; 5, 5) = 5.0503, F(0.95; 10, 10) = 2.9782, F(0.95; 5, 10) = 3.3258,
z(0.95) = 1.6449, z(0.80) = 0.8416; the worked comparison reproduces p = 0.2374 and CI
(−0.2937, 1.0537); the sample-size anchor is 3.09 per group at σ = 0.5, δ = 1.0, 80 % power; the
variance-split anchor is s_R = 0.5408 with 30.77 % from the laboratory; the PI/CI ratio rises
from 2.6458 at n = 6 to 4.5826 at n = 20; the power anchor is 0.8074 at n = 4 and 0.9992 at
n = 13 for a true difference of 1.0 with σ = 0.5.

---

## 11. Boundaries

These are arithmetic examples on stated inputs, not a method-validation dossier, not a
regulatory determination, and not a claim about any named laboratory or supplier. The two
laboratory results used in the worked example (99.12 % and 98.74 %, s = 0.42 and 0.61, n = 6) are
illustrative numbers chosen so the arithmetic can be followed; they are not measurements of any
material. The t and F quantiles are exact for the stated degrees of freedom but assume normal
distributions and independent replicates; replicate injections from one vial are not fully
independent, which makes the intervals above optimistic rather than conservative. The
sample-size formula is the normal approximation and ignores the degrees of freedom of the
reference distribution, so it reads slightly low at n below about five. Passing every check means
the two sets of numbers are internally consistent against a declared limit; it does not establish
that the procedure is suitable for its intended use, and nothing here is a handling instruction,
a storage instruction, a dose or a statement about any biological effect.

*Reference pages for this note and the documentation workflow it supports:*
**<https://helixgmppeptides.com/coa-guide>** *(certificate of analysis structure and the
documentation a receiving laboratory is expected to return)* and
**<https://helixgmppeptides.com/blog/tirzepatide-hplc-purity-research-cross-lab-data>** *(how
two laboratories' purity numbers on one lot are read side by side)*.
