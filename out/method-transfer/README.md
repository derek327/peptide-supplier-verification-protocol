# Method transfer arithmetic (two laboratories, one procedure)

Everything in this directory is a deterministic function of stated inputs: two
laboratory means, two standard deviations, two replicate counts, a declared
equivalence limit, a specification and a stated power.  No measured or fitted
data is used, so every number can be re-derived with `method_transfer_math.py`.

## Files

- `pooled-sd-and-f-ratio.csv` — nine pairs of laboratory SDs at n = 6 each:
  pooled SD, F ratio, the critical value F(0.95; 5, 5) = 5.0503 and whether the
  pair trips it (only 0.30 vs 0.85 does, F = 8.03).
- `two-lab-mean-comparison.csv` — mean differences 0.00-0.90 at s_p = 0.5237,
  n = 6 each: SE, t, df, two-sided p, 95 % CI and the equivalence verdict at
  declared delta 0.5 and 1.0 (the same CI fails at 0.5 and 1.0, passes at 1.2).
- `equivalence-sample-size.csv` — delta/sigma ratios 0.5-4.0 at sigma 0.5:
  n per group for 80 / 90 / 95 % power and the 80 % total.  Halving delta
  multiplies n by four.
- `variance-components.csv` — s_r x s_L grid: s_R = sqrt(s_r^2 + s_L^2), the
  percentage of variance attributable to the laboratory, the repeatability
  limit r = 2.8 s_r and the reproducibility limit R = 2.8 s_R.
- `ci-vs-prediction-interval.csv` — n = 3-20 at s = 0.53: confidence interval
  half-width, prediction interval half-width for one future result, their ratio
  (2.6458 at n = 6 rising to 4.5826 at n = 20) and both intervals around 99.12.
- `power-vs-n.csv` — n = 3-20 at sigma 0.5: SE of the difference, power for a
  true difference of 0.5 and of 1.0 (normal approximation), and the CI
  half-width.
- `transfer-cases.json` — fourteen fixed transfer review cases with inputs,
  expected verdict and computed verdict plus reason code.
- `method_transfer_math.py` — the pooled SD, F/t quantiles (regularised
  incomplete beta + bisection), two-lab comparison, equivalence verdict,
  sample size, variance components, CI and prediction interval, power; `--selftest`
  runs 15 checks against published anchor values.

## Six findings a reviewer can check

1. **The F test only catches a gross precision mismatch.** At n = 6 per
   laboratory the critical ratio is sqrt(5.0503) = 2.247, so a receiving
   laboratory can be twice as noisy as the sending laboratory and still pass.
   Precision comparability has to be an explicit limit on s2/s1, not a
   significance test.
2. **"Not significant" is not an answer.** 99.12 vs 98.74 with s 0.42/0.61 and
   n = 6 gives p = 0.2374 and a 95 % CI of (-0.2937, +1.0537): a true one-point
   difference fits the data.  The design can only find a difference of about
   0.85 points at 80 % power.
3. **The declared limit decides the verdict.** The same interval passes at
   delta = 1.2 and fails at 1.0; and at n = 6 the CI half-width is 0.6737, so no
   delta below 0.674 can ever be shown, whatever the data are.  n = 10 brings
   the zero-difference floor to 0.4920.
4. **Sample size scales with (sigma/delta)^2.** With sigma 0.5, delta 0.5 needs
   13 per group for 80 % power and delta 1.0 needs 4; for sigma 0.5237 the
   numbers are 14 and 4.
5. **Where delta comes from matters.** If 64 % of the variance is the
   laboratory (s_r 0.45, s_L 0.60), the reproducibility limit R = 2.100 is
   1.7x the repeatability limit r = 1.26 — a delta taken from r cannot be met
   by the routine method.
6. **One check sample cannot show equivalence.** At n = 6 the prediction
   interval for a single future result is 2.65x wider than the interval on the
   mean (97.65-100.59 around 99.12 with s = 0.53); the ratio reaches 4.58 at
   n = 20.  A single result inside the specification is inside that window
   whether or not the transfer happened.

## Boundaries

Values are arithmetic examples on illustrative laboratory results (99.12 % and
98.74 %, s 0.42 and 0.61, n = 6), not measurements of any material or any named
laboratory.  The t and F quantiles assume normal distributions and independent
replicates; replicate injections from one vial are not fully independent, so
the intervals are optimistic.  The sample-size formula is the normal
approximation and reads slightly low below about five per group.  Nothing here
is a handling instruction, a storage instruction, a dose or a statement about
any biological effect.
