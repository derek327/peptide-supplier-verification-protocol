# Stability protocol design: timepoints, bracketing, and the arithmetic of extrapolation

A supplier states a shelf life — twelve months, twenty-four, thirty-six — and the number
travels into catalogues, quotes and specification sheets. The number itself is the least
informative part of the claim. What supports it is a protocol: which storage conditions were
run, how many timepoints, which attributes were measured at each one, how the design was
reduced to save material, and how far the result was extrapolated beyond the last measured
point. Each of those choices is arithmetic, and each is recoverable from a protocol document
in a few minutes. This note sets out the arithmetic, with a companion dataset that computes
every figure quoted here.

## 1. Five inputs behind a single stability number

A stability claim is a function of five inputs, and a claim missing any one of them cannot
be checked:

1. **Storage condition.** 25 °C/60 % RH, 30 °C/65 % RH, 40 °C/75 % RH, 5 °C, −20 °C — these
   are not interchangeable and a 40 °C result is not a long-term result at any other
   temperature.
2. **Container closure.** The same powder in a 2 mL vial with a coated stopper and in a 20 mL
   vial with a bare one is two studies, because the surface-to-volume ratio and the closure
   interaction differ by a factor, not by a rounding.
3. **Timepoints.** Which months were sampled, and whether time zero was measured on the same
   panel as the later points.
4. **Test panel and method.** Each attribute needs its method named. A purity number without
   a method (HPLC gradient, column, wavelength) is not comparable to another purity number.
5. **Acceptance criterion and statistic.** A specification of "not less than 95.0 % of label"
   plus a decision rule (mean of replicates, one-sided confidence bound) determines the
   answer as much as the data do.

Change any one and the same underlying material yields a different shelf life. That is not
sloppiness; it is what a shelf life is — an intersection of a decline curve with an
acceptance limit, under stated conditions.

## 2. Timepoint structure

A conventional long-term design samples 0, 3, 6, 9, 12, 18, 24 and 36 months, with at least
three timepoints in the first year and annual points afterwards. For research-grade material
with a shorter intended window, 0, 1, 2, 3, 6 and 12 months is common. Two properties of that
structure matter more than the list:

- **Time zero is not optional and is not a release test.** If the initial value is taken
  from the release certificate rather than measured in the study, the slope is anchored to a
  different sample, a different method run and often a different laboratory.
- **The spacing carries the model.** With only 0 and 12 months measured, a straight line is
  an assumption, not a result. First-order and zero-order decline differ most at the ends of
  the curve, and three points in the middle are what separate them. The companion dataset
  shows how much this matters: at the same nominal rate, first-order and zero-order decline
  agree closely at 3 months (97.0 % versus 97.0 % for k = 0.01/month and 1 %/month) and
  diverge by 36 months (69.8 % versus 64.0 %).

## 3. The kinetic basis

For first-order decline, the time to reach 90 % of the initial value is

    t90 = ln(1 / 0.9) / k = 0.10536 / k

so a rate constant of 0.01 per month gives 10.54 months and 0.005 per month gives 21.07
months. For zero-order decline stated in percentage points per month from 100 %,

    t90 = 10 / k

which gives 10.0 months at 1 %/month and 50.0 months at 0.2 %/month. The two families are
not interchangeable: fitting a first-order curve to zero-order data understates long-term
loss, and the error grows with time.

The useful discipline is to state which family is being assumed and why. A hydrolytic
degradation in solution is often modelled as pseudo-first-order in the substance; a loss
driven by a surface process or by a slow ingress can look closer to linear over a short
window. If a protocol reports only "assay at each timepoint" with no fitted model, the shelf
life is a hand-drawn line through the points and cannot be audited.

## 4. Specification first

The same kinetics produce different numbers depending on the acceptance limit:

| limit | time to reach it at k = 0.01/month |
|---|---|
| 95 % of initial (5 % loss) | 5.13 months |
| 90 % of initial (10 % loss) | 10.54 months |

A factor of two in the stated period comes from the specification, not from the material.
This is why a shelf life quoted without its criterion is uninterpretable, and why comparing
two suppliers' numbers requires matching the criterion first.

## 5. Bracketing, and the debt it takes on

Bracketing tests only the extremes of a factor — the smallest and largest fill volume, the
lowest and highest strength — and relies on the middle being intermediate. With `n` levels
of the factor and `t` timepoints, the full design costs `n × t` tests and the bracketed
design costs `2t`:

| levels | full (6 timepoints) | bracketed | tests saved | saving |
|---|---|---|---|---|
| 2 | 12 | 12 | 0 | 0 % |
| 3 | 18 | 12 | 6 | 33.3 % |
| 4 | 24 | 12 | 12 | 50.0 % |
| 5 | 30 | 12 | 18 | 60.0 % |
| 6 | 36 | 12 | 24 | 66.7 % |

The saving is exactly `1 − 2/n`, so it is largest where the factor has most levels — and that
is also where the untested middle is widest. Two levels save nothing, which surprises people
who expect bracketing to be a general discount.

The debt is the monotonicity argument. Bracketing is only defensible if the measured
attribute is monotone in the factor across the bracketed range, and if the composition and
container are identical apart from that factor. That argument has to exist before the study
starts, in writing. "We assumed the middle would be fine" is not an argument; it is the
absence of one, and it is the single most common defect in a reduced stability design.

## 6. Matrixing: a subset at a subset of times

Matrixing reduces the number of conditions tested at each timepoint rather than the number of
conditions overall. With three conditions, six timepoints and three replicates the full
design is 54 tests; scheduling two thirds of the cells gives 36, a 33.3 % saving, and half
gives 27.

Two constraints are structural rather than statistical:

- **Time zero must be complete.** Every condition and every attribute is measured at zero,
  otherwise the later comparisons have no common anchor.
- **The final timepoint must be complete.** A reduced endpoint leaves the end of the curve
  undefined, which is exactly where the shelf life is read.

A matrixed design at 50 % of cells leaves four of the twelve condition-timepoint cells with
no data at all in a 2×6 layout. The interpolated shelf life for an untested condition is then
an inference from its neighbours, and the protocol should say so rather than presenting a
complete-looking table.

## 7. Extrapolation as capped arithmetic

Extrapolation beyond the measured period follows a capped rule in common pharmaceutical
practice, and the cap is worth knowing because it is small:

| long-term data | no change under accelerated | significant change under accelerated |
|---|---|---|
| 3 months | 6 | 6 |
| 6 months | 12 | 9 |
| 12 months | 24 | 15 |
| 18 months | 30 | 21 |
| 24 months | 36 | 27 |
| 36 months | 48 | 39 |

Two forms appear in the table: without a significant change the allowance is the smaller of
twice the data and the data plus twelve months, so the twelve-month cap binds from 12 months
of data onward; with a significant change the allowance collapses to three months beyond the
data. A protocol that asks for thirty-six months on twelve months of clean data is asking for
more than the arithmetic supports — 36 against an allowance of 24.

The same rule explains a common asymmetry in supplier documents: the accelerated condition is
reported as evidence of robustness, while the extrapolation actually claimed is larger than
the accelerated outcome allows.

## 8. The point estimate is optimistic

Shelf life is usually reported as a single number derived from a fitted slope. The uncertainty
on that slope is what decides whether the number is supportable. Taking a one-sided 95 %
lower bound on the shelf life — the steepest decline still consistent with the data — at a
5 % loss criterion gives, for five timepoints (0, 3, 6, 9, 12 months):

| assay SD | replicates | slope (%/month) | point (months) | lower bound (months) | bound as % of point |
|---|---|---|---|---|---|
| 1.0 % | 1 | −0.250 | 19.98 | 11.48 | 57.5 % |
| 1.0 % | 2 | −0.242 | 20.69 | 14.44 | 69.8 % |
| 1.0 % | 3 | −0.215 | 23.24 | 15.54 | 66.9 % |
| 0.2 % | 3 | −0.236 | 21.19 | 19.49 | 92.0 % |

At a 1.0 % assay standard deviation with single determinations, the bound sits at 57.5 % of
the point estimate: a reported 20 months is supported as 11.5. Tripling the replicates at the
same noise buys roughly ten percentage points, and tightening the method from 1.0 % to 0.2 %
buys about twenty-five. That ordering — method precision first, replication second — is the
opposite of the usual instinct to add samples.

Two caveats keep this honest. The slope bound assumes independent errors and a linear model,
neither of which is guaranteed; and an unbounded result (the bound crossing zero slope) means
the data cannot exclude no decline at all, which is a statement about the study's power, not
about the material.

## 9. Moisture and the lyophilised case

For a lyophilised powder, moisture content belongs in the panel, not in a footnote. Residual
water is a reactant and a plasticiser: the same peptide at 1 % and at 5 % water is two
different stability problems, and a specification that fixes assay but not water leaves the
main driver unmeasured.

Accelerated conditions for a lyophilised product are also less transferable than for a
solution. 40 °C/75 % RH probes the closure and the cake together, and a collapse or a
shrinkage observed there may be a formulation property that never occurs at 5 °C. The
arithmetic consequence is that an accelerated result of "significant change" reduces the
extrapolation allowance (section 7) even when the long-term data are clean — a single
accelerated excursion can cost nine months of claimable period.

## 10. Nine failure modes that arithmetic catches

1. **Thirty-six months claimed on twelve months of data** — allowance is 24 (section 7).
2. **Accelerated data quoted as shelf life** — a 40 °C result is not a storage claim.
3. **Bracketing without a monotonicity argument** — the middle is unmeasured and unjustified.
4. **Matrixed design with a missing time-zero or endpoint panel** — the curve has no anchor
   or no end.
5. **Single determination per timepoint, no bound reported** — the point estimate overstates
   the supported period by roughly the factors in section 8.
6. **Mass balance that does not close** — purity plus water plus counterion plus related
   substances should account for close to 100 %. A panel summing to 97.8 % is missing a
   component, and the missing component may be the one changing.
7. **Observed loss already past the specification** — a 5.6 % loss at twelve months against a
   5 % limit is a failure, not a trend to be extrapolated backwards.
8. **Time-zero release data presented as a stability study** — one point defines no slope.
9. **Purity quoted without method** — two 98 % values from different gradients are not the
   same measurement.

Each of these is detectable from the protocol text alone, without any laboratory work, which
is what makes them useful in a procurement review.

## 11. Eight questions for the protocol document

1. Which storage conditions, and is there a long-term condition matching the intended use?
2. Which timepoints, and was time zero measured within the study on the same panel?
3. How many replicates per timepoint, and is a confidence bound reported or only a mean?
4. What is the acceptance criterion for each attribute, stated numerically?
5. Was the design full, bracketed or matrixed — and if reduced, where is the justification?
6. What is the last measured timepoint, and how far does the claimed period go beyond it?
7. Which attributes are in the panel: assay, purity, water, counterion, appearance,
   reconstitution time, particulates?
8. Which method is behind each number, and is the same method used at every timepoint?

A protocol that answers these eight in a page is auditable. One that answers four is a
catalogue entry with a table attached.

## 12. Boundaries

The rate constants, standard deviations and limits used above are illustrative inputs chosen
to make the arithmetic visible. They are not stability data, they describe no substance, and
they must not be quoted as results. The extrapolation rule reproduced in section 7 is the
arithmetic commonly used in pharmaceutical submissions; implementing it here is not a
regulatory determination and no claim of compliance is made. Whether bracketing or matrixing
is acceptable in a particular case depends on a scientific justification that this note does
not supply. Nothing here is a storage condition, a handling instruction, a dose, or a
statement about any biological effect, and passing any comparison above is not an approval of
anything.

The companion dataset `out/stability-protocol/` contains the tables behind every figure
(degradation kinetics, bracketing and matrixing savings, extrapolation allowances, shelf-life
confidence bounds, thirteen decision cases) plus a command-line calculator with a self-test.

Documentation and review workflow for research supply:
<https://helixgmppeptides.com/coa-guide>
Manufacturing and quality documentation overview:
<https://helixgmppeptides.com/>
