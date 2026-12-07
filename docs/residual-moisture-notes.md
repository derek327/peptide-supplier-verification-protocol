# Residual moisture in lyophilised research peptides: what the percentage is, what it hides, and the arithmetic a procurement reviewer can run

*Research and documentation note — analytical arithmetic only. No biological, clinical or storage claim is made or implied.*

A certificate of analysis states one water figure: "water content 3.2 % (Karl Fischer)". That single number is asked to answer six different questions — how much of the vial is not peptide, whether the material will sit still on a shelf, whether two suppliers can be compared, whether the shipment met its specification, whether the method was appropriate for the level measured, and whether the closure will hold the level it was released at. The number cannot answer all six, and most of the disagreements about moisture in research-peptide procurement come from readers assuming it can.

This note works through the arithmetic behind the figure. Every value below is a closed-form function of stated inputs; no measured moisture result is included, and every illustrative constant is labelled as such. The accompanying pack (`out/residual-moisture/`, nine files) reproduces every table and carries a self-testing calculator.

## 1. Five methods, five different quantities

"Moisture" is not a method. What each technique returns differs in kind, not only in precision:

- **Volumetric Karl Fischer** measures water specifically, through iodine stoichiometry, and returns an absolute water mass from the titrant volume consumed. Range roughly 0.1–100 %, samples 20–600 mg. Blind to nothing except water it cannot release from the matrix, and confounded by aldehydes and ketones that consume iodine.
- **Coulometric Karl Fischer** also measures water specifically, but by Faraday charge, so the result is an absolute water mass in micrograms with no titrant standard to drift. Best between 100 and 1000 µg of water, which forces tiny samples at high moisture.
- **Loss on drying (LOD)** measures everything volatile at the drying temperature — water, residual solvents, and any bound solvent released by heat. It is not a water method, and its number is an upper bound on water, never a measurement of it.
- **Thermogravimetry** measures mass loss against temperature and can separate loosely bound from tightly bound fractions, at the cost of an interpretive step in assigning which step is which.
- **Near-infrared** returns water through a calibration model, non-destructively, which makes it attractive for whole-vial screening but means the number is only as good as the model's coverage of that product and that vial geometry.

The practical consequence: a water specification can only be assessed against a water-specific method. Take a sample reading 6.2 % by LOD at 105 °C and 4.8 % by Karl Fischer, with 0.9 % ethanol and 0.2 % acetonitrile declared on the same certificate. Against "water not more than 5.0 %" the Karl Fischer result passes and the LOD result fails. The 1.4 percentage point gap is the declared solvent load, not water. Two suppliers quoting "4.0 % moisture" — one by Karl Fischer, one by LOD with 1.3 % of declared volatiles — are 1.3 points apart in water-equivalent terms before any analytical error is considered. A comparison table that does not carry the method name is comparing two different quantities.

## 2. Sizing a Karl Fischer sample: the titrant, not the balance, sets the precision

A volumetric determination has four independent error terms, and writing them out shows immediately which one deserves attention. Take a titrant standardised at 2.000 mg/mL, a target of 3.000 mg of titrated water (so the burette reads 1.500 mL at every level), a balance with 0.1 mg resolution, a burette resolution of 0.010 mL, a titrant certificate good to 1.0 %, and an instrument drift of 10 µg/min over a 2-minute determination.

| water % | sample mg | combined u, % rel | u, percentage points |
|---|---|---|---|
| 0.5 | 600.0 | 1.374 | 0.0069 |
| 1.0 | 300.0 | 1.375 | 0.0137 |
| 2.0 | 150.0 | 1.376 | 0.0275 |
| 3.0 | 100.0 | 1.378 | 0.0413 |
| 5.0 | 60.0 | 1.384 | 0.0692 |
| 8.0 | 37.5 | 1.400 | 0.112 |

The decomposition is the point. At 0.5 % water the balance contributes 0.017 % relative and the burette, drift and titrant contribute 0.667 %, 0.667 % and 1.000 % respectively; at 8.0 % water the balance contribution rises to 0.267 % and the rest are unchanged. The titrant certificate is the largest single term at every level, and certifying the titer to 0.3 % instead of 1.0 % drops the combined figure to 1.02 % relative. A lab that wants a tighter moisture number should re-standardise the titrant before it buys a better balance or doubles the sample: at 0.5 % water, going from a 600 mg sample to 1200 mg removes 0.017 points of a 1.37 point budget.

The second point is what the relative figure is worth in absolute terms. At 0.5 % water, 1.37 % relative is 0.0069 percentage points — the method resolves far finer than any specification is written. At 8.0 % water the same relative uncertainty is 0.112 points. Specifications are written in percentage points, so the same method statement means sixteen times more decision risk at the wet end of the range than at the dry end.

## 3. Coulometric sizing: the balance bites exactly where the method is strongest

A coulometric cell wants 100–1000 µg of absolute water. Invert that requirement and the sample mass is forced:

| water % | mg for 100 µg | mg for 500 µg | mg for 1000 µg | balance error, points |
|---|---|---|---|---|
| 0.5 | 20.0 | 100.0 | 200.0 | 0.5 |
| 1.0 | 10.0 | 50.0 | 100.0 | 1.0 |
| 2.0 | 5.0 | 25.0 | 50.0 | 2.0 |
| 3.0 | 3.33 | 16.67 | 33.33 | 3.0 |
| 5.0 | 2.0 | 10.0 | 20.0 | 5.0 |
| 8.0 | 1.25 | 6.25 | 12.5 | 8.0 |

At 8 % water, hitting the 100 µg band needs a 1.25 mg sample, and a 0.1 mg balance then contributes 8.0 percentage points — larger than the whole specification range of most products. At 0.5 % water the same method needs a 20 mg sample and the balance contributes 0.5 points, which is acceptable. So the two Karl Fischer variants are not interchangeable at both ends: high-moisture powders belong on the volumetric method where the sample can be large, low-moisture powders on the coulometric method where the absolute water is small enough to weigh. The same instrument cannot serve both ends, and a lab reporting 8 % water from a 1.25 mg coulometric sample has reported a weighing, not a moisture content.

## 4. Handling moves the number more than the instrument

Half a milligram of water picked up during an open weighing on a 37.5 mg sample moves an 8.0 % reading by 1.33 percentage points. That is twelve times the entire instrument budget of 0.112 points computed above. For a 100 mg sample the same 0.5 mg of uptake is 0.5 points, still four times the instrument budget.

This inverts the usual quality conversation. A moisture result is a statement about a sample that was transferred, and the transfer is the dominant term in the uncertainty for any hygroscopic powder weighed in room air. The practical requirements follow directly: transfer in a closed vessel, weigh by difference into a dried and stoppered container, keep the balance enclosure at a stated humidity, and record the time between opening the container and starting the titration. None of these are instrument upgrades; all of them are larger than the instrument.

## 5. Percentage of what: as-is and dried basis are not convertible by a constant

Hold purity at 98.0 % by area, counterion at 15.0 % and other residuals at 0.5 %, and let water run from 0 % to 10 %:

| water % | net peptide, as-is % | mg peptide per 10 mg label | net peptide, dried basis % | counterion, dried basis % |
|---|---|---|---|---|
| 0.0 | 82.81 | 8.281 | 82.81 | 15.00 |
| 1.0 | 81.83 | 8.183 | 82.66 | 15.15 |
| 2.0 | 80.85 | 8.085 | 82.50 | 15.31 |
| 3.5 | 79.38 | 7.938 | 82.26 | 15.54 |
| 5.0 | 77.91 | 7.791 | 82.01 | 15.79 |
| 8.0 | 74.97 | 7.497 | 81.49 | 16.30 |
| 10.0 | 73.01 | 7.301 | 81.12 | 16.67 |

Two things happen at once. Water displaces peptide mass directly: a 10 mg label carries 8.281 mg of peptide when dry and 7.301 mg at 10 % water. And expressing the result on a dried basis does not return the dry-sample value, because removing water rescales every other fraction: the counterion share rises from 15.00 % to 16.67 %, so the dried-basis content falls from 82.81 % to 81.12 %. The dried basis damps the shift by a factor of roughly six, it does not erase it. Neither basis is the true one — a buyer comparing vials wants peptide per vial, a specification comparing material wants a basis stated next to the method, and a comparison across suppliers that mixes bases is comparing different products.

A worked comparison makes the stakes visible. Supplier A reports 98.0 % purity and 6.0 % water; supplier B reports 94.0 % purity and 1.0 % water; both are 10 mg vials with the same counterion. Peptide per vial: A = 9.8 mg × (1 − 0.06 − 0.15 − 0.005) = 7.693 mg; B = 9.4 mg × (1 − 0.01 − 0.15 − 0.005) = 7.849 mg. The vial with the lower purity number carries more peptide, because the purity figure compares peak areas while the water and counterion figures decide the mass.

## 6. Water is not scarce in molar terms above about 1 %

Percentage of mass is a poor guide to how much water is actually present. Water at 1 % of a powder is 0.555 mol/L; 3 % is 1.665 mol/L; 8 % is 4.441 mol/L. At a peptide molecular weight of 1200 and 85 % peptide by mass, the same series is 0.78, 2.35 and 6.27 water molecules per peptide molecule.

So a solid that pours and looks dry is, above roughly 1 % water, a concentrated aqueous system in molar terms with several water molecules available per peptide. Below about 1 % the stoichiometry itself becomes a limit: at 0.5 % there are 0.39 water molecules per peptide molecule, fewer than one. Statements of the form "the water content is only 3 %, so water cannot matter" are arithmetically backwards at that level — the molecule is not short of water, it is short of nothing. This note draws no kinetic conclusion from the stoichiometry: the rate dependence on water in the solid state is not first order in water concentration, and the molecules-per-peptide figures are bookkeeping, not a rate law.

## 7. Water activity is a different scale, joined by the isotherm

A moisture percentage and a water activity answer different questions: how much water is present, and how available it is. They are joined by the sorption isotherm, which is product-specific and must be measured. The pack includes a GAB isotherm with illustrative parameters (monolayer 5.0 g per 100 g dry solids, C = 10, K = 0.8) purely to show the shape and the size of the mapping:

| water activity | moisture, dry basis % | equivalent as-is % |
|---|---|---|
| 0.10 | 2.53 | 2.47 |
| 0.30 | 5.00 | 4.76 |
| 0.50 | 7.25 | 6.76 |
| 0.60 | 8.68 | 7.98 |
| 0.80 | 13.15 | 11.62 |

Under those illustrative parameters, 3 % water corresponds to a water activity of about 0.14, and a water activity of 0.60 corresponds to about 8.0 % water. The numbers are illustrative and must not be used to set a specification; the mapping's smallness is the general lesson. A change of a few percentage points of moisture is a large change in water activity at the dry end and a small one at the wet end, so a specification written in per cent and a specification written in water activity are not interchangeable, and neither predicts the other without the isotherm for that product.

## 8. The closure is the water reservoir; the headspace is not

A sealed vial is often imagined as a small dry box. The arithmetic says otherwise. Saturated water vapour at 25 °C is 23.0 g/m³, so a 2 mL headspace holds at most 46 µg of water. Against 0.5 mg of water in a 10 mg fill at 5 % moisture that is 9.2 %; against 0.1 mg of water in a 1 % fill it is 46 %. The gas phase is never large in absolute terms, and never negligible in share at low moisture.

The stopper is the reservoir. A 1.2 g butyl stopper at 0.8 % water carries 9.6 mg of water — 19.2 times the water in a 5 % fill of 10 mg, and equivalent to 96 percentage points if it were expressed against that fill. A stopper that starts at 0.8 % and dries to 0.4 % during storage releases 4.8 mg, which is nearly ten times the powder's own water. This is why closure conditioning belongs in the specification and why a stability protocol that tracks only the powder and not the closure is watching the smaller reservoir. It is also why the same powder filled at two sites with different stopper lots can release at two different moisture levels, with no change in the fill process.

The practical sequence follows: condition the stopper to a stated moisture, measure it on receipt, include stopper moisture in the release panel for the first three lots, and read a moisture drift in stability as a closure question before a drying question.

## 9. Six failure modes an arithmetic reviewer can catch

1. **A water specification assessed by LOD.** The number is volatile-inclusive; the gap to Karl Fischer equals the declared solvent load. Ask for the method, then compare like with like.
2. **A specification limit inside the method's uncertainty.** A 5.35 % reading against a 5.0 % maximum, from a 60 mg sample with a titrant certified to 1.0 %, has an expanded uncertainty of 0.148 points and a lower bound of 5.202 — the verdict survives. The same reading with a titrant known only to 5 % spans 4.81 to 5.90, so the result is indeterminate and the answer is to standardise the titrant, not to retest until a passing number appears.
3. **A high-moisture result from a tiny coulometric sample.** At 8 % water a 1.25 mg sample carries 8 points of weighing error. The correct method at that level is volumetric.
4. **A comparison across bases.** As-is and dried-basis figures differ by up to 8.1 points in the table above; mixing them across suppliers reverses a ranking.
5. **A purity ranking read as a quantity ranking.** In the worked example the 94 % material delivers more peptide per vial than the 98 % material.
6. **A moisture claim with no closure statement.** Without stopper moisture, conditioning and lot, the shelf-life claim has an unquantified reservoir attached to it.

## 10. What a moisture specification should state

Eight items make a water specification auditable, and each maps to a number above: the method and variant (volumetric or coulometric Karl Fischer, or another technique named explicitly); the sample mass and the target water mass or band; the titrant certificate and its re-standardisation interval; the sample handling route (closed transfer, time to titration, balance enclosure humidity); the basis on which the result is expressed (as-is or dried, with the drying conditions if dried); the acceptance limit and the rounding convention; the closure moisture and its conditioning state; and the number of determinations with the decision rule for an out-of-limit result. A specification missing the method and the basis is not comparable with any other supplier's, and a limit stated without a sample size cannot be checked against the method's own uncertainty.

## 11. Procurement questions

Eight questions separate a documented moisture figure from a number on a page: Which Karl Fischer variant, and what sample mass? When was the titrant last standardised, and to what tolerance? Was the sample transferred closed, and how long before titration? Is the result as-is or dried, and by what drying conditions? What is the acceptance limit and how is a borderline result decided? What is the stopper moisture and how was the stopper conditioned? Which lots were tested, and how many determinations per lot? Does the stability protocol panel include water content and closure moisture at every timepoint?

## 12. Limits of this note

- All rate-relevant statements are absent by design. The molarity and molecules-per-peptide figures are stoichiometry, not kinetics, and imply no rate law.
- The GAB parameters are illustrative. No specification should be set from an isotherm that was not measured on the product in question.
- The 15.0 % counterion, 0.5 % residual and MW 1200 values are worked examples chosen to make the arithmetic concrete; they are not typical values for any named material.
- Saturated vapour concentration is taken at 25 °C; other temperatures shift the headspace figure with the vapour pressure curve, which is roughly 7 % per °C near ambient.
- Nothing here is a regulatory determination, a storage instruction, a handling instruction, or a statement about any biological effect. The 5.0 % limit used in examples is an arbitrary worked value.

Documentation and manufacturing context for these figures: [helixpeptideoem.com/services](https://helixpeptideoem.com/services), and the OEM documentation checklist for a launch SKU: [documentation-checklist](https://helixpeptideoem.com/blog/documentation-checklist-launch-research-peptide-brand-oem-metabolic-skus).
