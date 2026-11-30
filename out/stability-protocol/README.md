# Stability Protocol Design: timepoints, bracketing and extrapolation arithmetic

Companion dataset for the note *Stability protocol design* in the same repository.
Every number in the CSV and JSON files is computed from the inputs stated below, so
the pack regenerates exactly. No measured stability result is included.

## Files

| file | rows | what it is |
|---|---|---|
| `degradation-kinetics.csv` | 10 | first- and zero-order decline: t90, t95 and percent remaining at 3, 6, 12, 24, 36 months |
| `bracketing-savings.csv` | 15 | tests in a full design versus a bracketed design, for 2-6 levels and 4-8 timepoints |
| `matrixing-savings.csv` | 27 | tests in a full versus a matrixed design at three scheduled fractions |
| `extrapolation-table.csv` | 14 | long-term months x accelerated outcome -> allowed shelf life |
| `shelf-life-confidence.csv` | 9 | slope, standard error, point estimate and one-sided 95 % lower bound on shelf life |
| `stability-cases.json` | 13 | 13 decision cases with computed verdicts and reason codes |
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
   the number for the same kinetics (5.1 versus 10.5 months at k = 0.01/month).
2. Bracketing removes the middle of a factor range, not the middle of time. The saving is
   `1 - 2/n`: 33.3 % at three levels, 50.0 % at four, 60.0 % at five. The untested middle
   is only covered if the factor is monotone in the measured attribute, and that argument
   has to be written down before the study starts.
3. Extrapolation is capped arithmetic, not modelling: twelve months of data allows
   twenty-four, six months allows twelve, and a significant change under accelerated
   conditions reduces the allowance to three months beyond the data.
4. The point estimate of shelf life is optimistic. With three replicates per timepoint and
   a 1.0 % assay standard deviation, the one-sided lower bound sits at 54 % of the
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
