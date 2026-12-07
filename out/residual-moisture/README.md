# Residual Moisture in Lyophilised Research Peptides — reference pack (v1.0)

Every number in this pack is a closed-form function of the inputs stated here. No measured
moisture value, no storage result and no statement about any biological effect is included.

## Files

| File | What it holds |
|---|---|
| `kf-volumetric-budget.csv` | sample mass, titrant volume, per-term and combined uncertainty for six moisture levels at a 3.000 mg water target |
| `kf-coulometric-sizing.csv` | sample mass needed to deliver 100 / 500 / 1000 ug of water, plus the balance error in percentage points |
| `content-basis-conversion.csv` | net peptide on an as-is and on a dried basis, and mg of peptide per 10 mg label |
| `water-stoichiometry.csv` | water molarity, water molecules per peptide molecule, dry-basis conversion |
| `sorption-isotherm-illustrative.csv` | GAB isotherm with the illustrative parameters below, water activity against moisture |
| `headspace-and-closure.csv` | water carried by the headspace and by a butyl stopper, against the powder |
| `method-comparison.csv` | what five moisture methods actually measure and where each is blind |
| `moisture-cases.json` | eleven decision cases with computed inputs and verdicts |

## Formulas

Water in percentage of mass, to molarity (rho = 1.000 g/mL):

    c_water [mol/L] = (w / 100) * 1000 / 18.01528

Sample mass for a target mass of titrated water (Karl Fischer, volumetric):

    m_sample [mg] = m_water_target [mg] / (w / 100)

Water from a volumetric titration:

    m_water [mg] = V_titrant [mL] * titer [mg/mL]

Relative standard uncertainty of the reported water content, four terms:

    u_rel = sqrt( (u_balance/m_sample)^2 + (u_burette/V)^2 + (u_titer/titer)^2
                + (drift*t/m_water)^2 )

Net peptide in the powder as weighed, from purity, water, counterion and residual fractions:

    f_as_is = purity * (1 - water - counterion - residual)

The same content expressed on a dried basis:

    f_dried = f_as_is / (1 - water)

GAB sorption isotherm (illustrative parameters m0 = 5.0 g/100 g dry solids, C = 10, K = 0.8):

    m_db(aw) = m0*C*K*aw / ( (1 - K*aw) * (1 + (C-1)*K*aw) )

Equivalent as-is percentage from a dry-basis value:

    w_as_is [%] = m_db / (100 + m_db) * 100

## Numbers this pack establishes

**A volumetric Karl Fischer result carries about 1.4 % relative uncertainty, and the titrant
standard is the largest single term.** At a 2.000 mg/mL titer and a 3.000 mg water target the
burette reads 1.500 mL for every level; the sample falls from 600 mg at 0.5 % water to 37.5 mg
at 8.0 %. Decomposing the budget: titer 1.000 %, burette 0.667 %, drift 0.667 % and balance
0.017 % (0.5 % level) to 0.267 % (8.0 % level). The combined relative uncertainty stays at
1.37-1.40 % across the whole range, which is 0.0069 percentage points at 0.5 % water and
0.112 points at 8.0 %. Certifying the titer to 0.3 % instead of 1.0 % lowers the combined
figure at every level — the cheapest way to tighten a moisture number is the titrant, not a
bigger sample.

**Coulometric sizing inverts the trade-off.** A coulometric cell works best between 100 and
1000 ug of absolute water, so the required sample is 1.25-12.5 mg at 8.0 % water but
20-200 mg at 0.5 %. With a 0.1 mg balance the weighing error alone is 8.0 percentage points
on the 1.25 mg sample and 0.5 points on the 20 mg sample. High-moisture powders therefore
belong on the volumetric method, low-moisture powders on the coulometric one — the same
instrument cannot serve both ends well.

**A fractional milligram of handling uptake outweighs the instrument.** Half a milligram of
water picked up on a 37.5 mg sample moves an 8.0 % reading by 1.33 percentage points, roughly
twelve times the entire 0.112 point instrument budget. The sample must be transferred in a
closed vessel; no amount of titration care compensates for an open weighing.

**Per cent moisture and peptide-per-vial are different quantities.** Holding purity at 98.0 %,
counterion at 15.0 % and residuals at 0.5 %, water from 0 % to 10 % takes net peptide from
82.81 % to 73.01 % of the powder, and a 10 mg label from 8.281 mg to 7.301 mg of peptide. On a
dried basis the same series runs 82.81 % to 81.12 %: removing water rescales the counterion
share from 15.0 % to 16.667 %, so the dried basis damps the shift by a factor of six but does
not erase it. Neither basis is "the true one" — a buyer comparing vials wants peptide per
vial, a specification comparing material wants a basis stated next to the method.

**Water is not scarce in molar terms until the low end of the range.** 1 % water is 0.555 mol/L
and 0.78 water molecules per peptide molecule at MW 1200 and 85 % peptide; 3 % is 1.665 mol/L
and 2.35 molecules; 8 % is 4.441 mol/L and 6.27 molecules. Reporting "0.5 % is low, so water is
the limiting reagent" is defensible only below about 1 % — above that the powder is a
concentrated aqueous system by molar standards even though it looks and pours as a solid.

**The closure, not the headspace, is the water reservoir.** A 2 mL headspace at 25 C holds at
most 46 ug of water at saturation (23.0 g/m3). Against 0.5 mg of water in a 10 mg fill that is
9.2 %, and against 0.1 mg in a 1 % fill it is 46 % — the gas phase is never large in absolute
terms but is never irrelevant in share. A 1.2 g butyl stopper at 0.8 % water carries 9.6 mg,
which is 19 times the water in a 5 % fill and equivalent to 96 percentage points on a 10 mg
powder. Stopper conditioning, not vial headspace, decides whether a moisture specification
holds through shelf life, and a stability protocol that ignores the closure is measuring the
wrong reservoir.

**Method identity changes the verdict.** A sample reading 6.2 % by loss on drying at 105 C and
4.8 % by Karl Fischer, with 0.9 % ethanol and 0.2 % acetonitrile declared, passes a "water not
more than 5.0 %" specification on the water-specific method and fails it on the
volatile-inclusive one. The 1.4 point gap is the declared solvent load, not water.

## Stated limits

- Rate-relevant behaviour in the solid state is not modelled here. The molarity and
  molecules-per-peptide figures are stoichiometry, not kinetics, and imply no rate law.
- The GAB parameters are illustrative. They reproduce a plausible isotherm shape; they are not
  a measured sorption isotherm for any product, and no specification should be set from them.
- Saturated water vapour concentration is taken as 23.0 g/m3 at 25 C; other temperatures change
  the headspace figure roughly with the vapour pressure curve.
- Counterion at 15.0 %, residual at 0.5 % and peptide MW 1200 are worked examples that make the
  arithmetic concrete, not typical values for any named material.
- Nothing here is a regulatory determination, a storage instruction, a handling instruction or
  a statement about any biological effect.

## Related documentation

Manufacturing, OEM and documentation services: <https://helixpeptideoem.com/services>.
OEM documentation checklist for a launch SKU:
<https://helixpeptideoem.com/blog/documentation-checklist-launch-research-peptide-brand-oem-metabolic-skus>.
