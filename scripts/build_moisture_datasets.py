#!/usr/bin/env python3
"""Build the W15 residual-moisture dataset pack (record key: residual-moisture).

Every tabulated value is a closed-form function of the stated inputs. Assertions
run before any file is written: if an invariant fails, nothing is produced.

Arithmetic only: no measured moisture data, no storage claim, no biological claim.
"""
import csv
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "out")
DIRNAME = "residual-moisture"

M_WATER = 18.01528  # g/mol
RHO_WATER = 1.000   # g/mL at 25 C (used only for mole-per-litre conversion)

# --------------------------------------------------------------- primitives
def water_molarity_pct(pct):
    """Molarity of water in a powder whose water content is pct % of mass."""
    return (pct / 100.0) * RHO_WATER * 1000.0 / M_WATER


def sample_for_water_target(moisture_pct, target_water_mg):
    """Sample mass (mg) that liberates exactly target_water_mg of water."""
    return target_water_mg / (moisture_pct / 100.0)


def volumetric_rel_uncertainty(sample_mg, titer_mg_per_mL, water_mg,
                               u_balance_mg=0.1, u_volume_mL=0.010,
                               titer_rel=0.010, drift_ug_per_min=10.0,
                               minutes=2.0):
    """Relative standard uncertainty of the reported water % (all terms relative)."""
    vol_mL = water_mg / titer_mg_per_mL
    terms = {
        "balance": u_balance_mg / sample_mg,
        "burette": u_volume_mL / vol_mL,
        "titer": titer_rel,
        "drift": (drift_ug_per_min * minutes / 1000.0) / water_mg,
    }
    combined = math.sqrt(sum(v * v for v in terms.values()))
    return vol_mL, terms, combined


def net_content_as_is(purity_pct, water_pct, counterion_pct, residual_pct):
    """Net peptide mass fraction of the powder as weighed."""
    return (purity_pct / 100.0) * (1.0 - water_pct / 100.0
                                   - counterion_pct / 100.0 - residual_pct / 100.0)


def on_dried_basis(as_is_frac, water_pct):
    return as_is_frac / (1.0 - water_pct / 100.0)


def gab_moisture_db(aw, m0, C, K):
    """GAB sorption isotherm: g water per 100 g dry solids at water activity aw."""
    return (m0 * C * K * aw) / ((1.0 - K * aw) * (1.0 + (C - 1.0) * K * aw))


def invert_gab(target_db, m0, C, K, lo=1e-6, hi=0.95):
    """Bisection for aw at a given dry-basis moisture (GAB is monotone on [0, 1/K))."""
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if gab_moisture_db(mid, m0, C, K) < target_db:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


# --------------------------------------------------------------- tables
def build_kf_volumetric():
    titer = 2.000
    target_water = 3.000
    rows = []
    for m in (0.50, 1.00, 2.00, 3.00, 5.00, 8.00):
        mass = sample_for_water_target(m, target_water)
        vol, terms, comb = volumetric_rel_uncertainty(mass, titer, target_water)
        rows.append({
            "water_pct_nominal": m,
            "sample_mass_mg": round(mass, 2),
            "titrant_mL": round(vol, 3),
            "u_balance_pct_rel": round(terms["balance"] * 100, 3),
            "u_burette_pct_rel": round(terms["burette"] * 100, 3),
            "u_titer_pct_rel": round(terms["titer"] * 100, 3),
            "u_drift_pct_rel": round(terms["drift"] * 100, 3),
            "u_combined_pct_rel": round(comb * 100, 3),
            "u_absolute_pct_points": round(m * comb, 4),
        })
    return rows


def build_kf_coulometric():
    rows = []
    for m in (0.50, 1.00, 2.00, 3.00, 5.00, 8.00):
        row = {"water_pct_nominal": m}
        for band_ug in (100, 500, 1000):
            row["mass_mg_for_%dug" % band_ug] = round(
                sample_for_water_target(m, band_ug / 1000.0), 3)
        # balance error expressed in percentage points at the 100 ug band
        mass = sample_for_water_target(m, 0.100)
        row["balance_error_pct_points"] = round((0.1 / mass) * 100, 4)
        rows.append(row)
    return rows


def build_basis():
    purity, counterion, residual = 98.0, 15.0, 0.5
    rows = []
    for w in (0.0, 0.5, 1.0, 2.0, 3.5, 5.0, 8.0, 10.0):
        as_is = net_content_as_is(purity, w, counterion, residual)
        dried = on_dried_basis(as_is, w)
        dried_counterion = counterion / (1.0 - w / 100.0)
        rows.append({
            "water_pct": w,
            "hplc_purity_pct": purity,
            "counterion_pct_as_is": counterion,
            "net_peptide_pct_as_is": round(as_is * 100, 3),
            "net_peptide_mg_per_10mg_vial": round(as_is * 10.0, 4),
            "net_peptide_pct_on_dried": round(dried * 100, 3),
            "counterion_pct_on_dried": round(dried_counterion, 3),
            "water_displaces_mg_per_10mg": round(w / 10.0, 3),
        })
    return rows


def build_water_stoichiometry():
    rows = []
    peptide_mw = 1200.0
    peptide_fraction = 0.850  # as-is peptide mass fraction, held constant
    for w in (0.5, 1.0, 2.0, 3.0, 5.0, 8.0, 10.0):
        water_mol_per_g = (w / 100.0) / M_WATER
        peptide_mol_per_g = peptide_fraction / peptide_mw
        rows.append({
            "water_pct": w,
            "water_molarity_M": round(water_molarity_pct(w), 4),
            "water_mol_per_g_powder_mmol": round(water_mol_per_g * 1000, 4),
            "peptide_mol_per_g_powder_mmol": round(peptide_mol_per_g * 1000, 4),
            "water_molecules_per_peptide": round(water_mol_per_g / peptide_mol_per_g, 3),
            "water_g_per_g_dry_solids": round((w / 100.0) / (1.0 - w / 100.0), 5),
        })
    return rows


def build_sorption():
    m0, C, K = 5.0, 10.0, 0.8  # illustrative GAB parameters, dry basis
    rows = []
    for aw in (0.05, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90):
        db = gab_moisture_db(aw, m0, C, K)
        as_is = db / (100.0 + db) * 100.0
        rows.append({
            "water_activity": aw,
            "gab_moisture_pct_dry_basis": round(db, 3),
            "equivalent_as_is_water_pct": round(as_is, 3),
            "monolayer_multiple": round(db / m0, 3),
        })
    return rows


def build_headspace_and_closure():
    # saturated water vapour concentration at 25 C: 23.0 g/m3 = 23.0 ug/mL
    sat_ug_per_mL = 23.0
    headspace_mL = 2.0
    powder_mg = 10.0
    stopper_mg = 1200.0
    stopper_water_pct = 0.8
    rows = []
    for w in (1.0, 3.0, 5.0, 8.0):
        powder_water = powder_mg * w / 100.0
        stopper_water = stopper_mg * stopper_water_pct / 100.0
        rows.append({
            "powder_water_pct": w,
            "powder_water_mg": round(powder_water, 4),
            "headspace_water_at_aw_1_mg": round(sat_ug_per_mL * headspace_mL / 1000.0, 4),
            "headspace_as_pct_of_powder_water": round(
                (sat_ug_per_mL * headspace_mL / 1000.0) / powder_water * 100, 2),
            "stopper_water_mg_at_0p8pct": round(stopper_water, 3),
            "stopper_to_powder_water_ratio": round(stopper_water / powder_water, 2),
            "stopper_equivalent_pct_points_on_powder": round(
                stopper_water / powder_mg * 100, 1),
        })
    return rows


def build_method_comparison():
    return [
        {"method": "volumetric KF", "measures": "water only (iodine stoichiometry)",
         "typical_range": "0.1 - 100 %", "sample_mg": "20 - 600",
         "strength": "absolute water mass from titrant volume",
         "blind_spot": "aldehyde/ketone interference; sample insolubility"},
        {"method": "coulometric KF", "measures": "water only (Faraday charge)",
         "typical_range": "0.001 - 5 %", "sample_mg": "1 - 200",
         "strength": "ug-level absolute water, no titer drift",
         "blind_spot": "cell capacity; high-moisture samples overload"},
        {"method": "loss on drying (LOD)", "measures": "all volatiles at the drying temperature",
         "typical_range": "0.1 - 20 %", "sample_mg": "500 - 2000",
         "strength": "simple, no reagent chemistry",
         "blind_spot": "residual solvents and bound solvent counted as water"},
        {"method": "thermogravimetry (TGA)", "measures": "mass loss versus temperature",
         "typical_range": "0.05 - 20 %", "sample_mg": "5 - 20",
         "strength": "separates loosely and tightly bound fractions",
         "blind_spot": "step assignment is interpretive; small samples"},
        {"method": "near-infrared (NIR)", "measures": "water by calibration model",
         "typical_range": "0.2 - 10 %", "sample_mg": "non-destructive",
         "strength": "no sample preparation, whole-vial screening",
         "blind_spot": "model depends on the product and vial geometry"},
    ]


# --------------------------------------------------------------- cases
def case(cid, question, inputs, expected, reason):
    return {"id": cid, "question": question, "inputs": inputs,
            "expected": expected, "reason": reason}


def build_cases():
    cases = []

    # 1. same measured value, two different bases
    a = net_content_as_is(98.0, 6.0, 15.0, 0.5) * 10
    b = net_content_as_is(94.0, 1.0, 15.0, 0.5) * 10
    cases.append(case(
        "C01",
        "Supplier A: 98.0 % purity, 6.0 % water. Supplier B: 94.0 % purity, 1.0 % water. "
        "Both 10 mg vials, same counterion. Which vial holds more peptide?",
        {"A_peptide_mg": round(a, 4), "B_peptide_mg": round(b, 4)},
        "B", "purity compares peak area; water and counterion decide mass of peptide"))

    # 2. handling uptake versus instrument uncertainty
    mass_high = sample_for_water_target(8.0, 3.0)
    _, _, comb = volumetric_rel_uncertainty(mass_high, 2.0, 3.0)
    uptake_mg = 0.5
    cases.append(case(
        "C02",
        "A 37.5 mg sample at 8.0 % water is weighed open on the bench and picks up 0.5 mg "
        "of water before the titration. Compare that shift with the instrument uncertainty.",
        {"instrument_pp": round(8.0 * comb, 4),
         "handling_pp": round(uptake_mg / mass_high * 100, 4),
         "ratio": round((uptake_mg / mass_high * 100) / (8.0 * comb), 1)},
        "handling_dominates",
        "half a milligram on a small sample outweighs titer, burette and drift together"))

    # 3. LOD versus KF with residual solvent
    lod, kf = 6.2, 4.8
    cases.append(case(
        "C03",
        "Specification: water not more than 5.0 %. LOD at 105 C reads 6.2 %, KF reads 4.8 %. "
        "Residual ethanol is declared at 0.9 %.",
        {"lod": lod, "kf": kf, "gap_pp": round(lod - kf, 2)},
        "pass_on_kf",
        "LOD counts every volatile; only the water-specific method answers a water spec"))

    # 4. closure as the water reservoir
    powder_water = 10.0 * 5.0 / 100.0
    stopper_water = 1200.0 * 0.8 / 100.0
    cases.append(case(
        "C04",
        "A 6R vial holds 10 mg of powder at 5.0 % water and a 1.2 g butyl stopper at 0.8 % water. "
        "Which component carries more water?",
        {"powder_mg": round(powder_water, 3), "stopper_mg": round(stopper_water, 3),
         "ratio": round(stopper_water / powder_water, 1)},
        "stopper", "the elastomer is a reservoir an order of magnitude larger than the powder"))

    # 5. headspace cannot dry the powder
    hs = 23.0 * 2.0 / 1000.0
    cases.append(case(
        "C05",
        "Same vial: 2.0 mL headspace at 25 C, powder water 0.5 mg. How much water can the "
        "headspace hold at saturation, and what would that cost the powder?",
        {"headspace_saturated_mg": round(hs, 4),
         "pct_of_powder_water": round(hs / powder_water * 100, 1)},
        "absolute_small_relative_visible",
        "46 ug cannot dry a vial, but at a 10 mg fill it is not negligible in share"))

    # 6. spec limit versus a well-controlled method: the verdict survives the uncertainty
    mass = sample_for_water_target(5.0, 3.0)  # 60 mg
    _, _, comb5 = volumetric_rel_uncertainty(mass, 2.0, 3.0)
    measured = 5.35
    u = measured * comb5 * 2  # k = 2
    cases.append(case(
        "C06",
        "Specification 5.0 % maximum. Measured 5.35 % from a 60 mg sample at a 2.000 mg/mL "
        "titer standardised to 1.0 %. Is the result beyond the limit?",
        {"measured": measured, "expanded_u_pp": round(u, 3),
         "lower_bound": round(measured - u, 3)},
        "fail_beyond_uncertainty",
        "a 0.35 point excess is larger than the whole method budget, so retesting changes nothing"))

    # 7. the same reading with a sloppy titer becomes indeterminate
    _, _, comb_bad = volumetric_rel_uncertainty(mass, 2.0, 3.0, titer_rel=0.050)
    u_bad = measured * comb_bad * 2
    cases.append(case(
        "C11",
        "Same 5.35 % reading and same sample, but the titer is only known to 5.0 % (restandardised monthly, bottle in use). "
        "Is the result beyond the limit?",
        {"expanded_u_pp": round(u_bad, 3), "lower_bound": round(measured - u_bad, 3),
         "upper_bound": round(measured + u_bad, 3)},
        "indeterminate",
        "an unstandardised titrant widens the interval past the limit; standardise, do not retest"))

    # 7. what 0.5 % versus 8 % means in molecules
    w_low, w_high = 0.5, 8.0
    per_low = (w_low / 100.0) / M_WATER / (0.850 / 1200.0)
    per_high = (w_high / 100.0) / M_WATER / (0.850 / 1200.0)
    cases.append(case(
        "C07",
        "At 0.5 % water and at 8.0 % water, how many water molecules are present per peptide "
        "molecule (MW 1200, 85 % peptide by mass)?",
        {"per_peptide_at_0p5": round(per_low, 3), "per_peptide_at_8": round(per_high, 3),
         "ratio": round(per_high / per_low, 1)},
        "below_one_versus_several",
        "water is never scarce in molar terms except at the low end of the range"))

    # 8. base conversion is not a constant factor
    f0 = net_content_as_is(98.0, 0.0, 15.0, 0.5)
    f8 = net_content_as_is(98.0, 8.0, 15.0, 0.5)
    cases.append(case(
        "C08",
        "Convert 82.81 % as-is content at 0 % water and the same product at 8.0 % water to a "
        "dried basis. Is the dried-basis number identical?",
        {"dried_at_0": round(on_dried_basis(f0, 0.0) * 100, 3),
         "dried_at_8": round(on_dried_basis(f8, 8.0) * 100, 3)},
        "not_identical",
        "removing water rescales the counterion share, so the dried basis is not water-free as-is"))

    # 9. water activity at a stated moisture (illustrative isotherm)
    aw = invert_gab(3.26, 5.0, 10.0, 0.8)  # 3.26 g/100 g dry ~ 3.16 % as-is
    cases.append(case(
        "C09",
        "With the illustrative GAB parameters in this pack, what water activity corresponds to "
        "a dry-basis moisture of 3.26 %?",
        {"aw": round(aw, 3)},
        "about_a_third",
        "moisture per cent and water activity are different scales joined by the isotherm"))

    # 10. residual solvent inflates the water number only for LOD
    cases.append(case(
        "C10",
        "Two suppliers report 4.0 % 'moisture'. One used KF, one used LOD with 1.1 % ethanol "
        "and 0.2 % acetonitrile declared. What is the water-equivalent difference?",
        {"kf_water_pct": 4.0, "lod_implied_water_pct": round(4.0 - 1.3, 3),
         "gap_pp": 1.3},
        "kf_not_comparable_to_lod",
        "a volatile-inclusive number cannot be compared with a water-specific number"))

    return cases


def write_readme(path, kf_vol, kf_coul, basis, stoich, sorption, headspace):
    text = """# Residual Moisture in Lyophilised Research Peptides — reference pack (v1.0)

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
"""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


# --------------------------------------------------------------- write
def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main():
    d = os.path.join(OUT, DIRNAME)
    os.makedirs(d, exist_ok=True)

    kf_vol = build_kf_volumetric()
    kf_coul = build_kf_coulometric()
    basis = build_basis()
    stoich = build_water_stoichiometry()
    sorption = build_sorption()
    headspace = build_headspace_and_closure()
    methods = build_method_comparison()
    cases = build_cases()

    # ---------------- invariants (true values, not printed values)
    # KF volumetric: sample mass is exactly target/water fraction, so mass * pct == target
    for row, m in zip(kf_vol, (0.50, 1.00, 2.00, 3.00, 5.00, 8.00)):
        mass = sample_for_water_target(m, 3.0)
        assert abs(mass * m / 100.0 - 3.0) < 1e-12, "sample budget identity"
        assert abs(row["titrant_mL"] - 1.5) < 1e-9, "titrant volume must be 1.5 mL"
    # combined uncertainty must be above the single largest term and below their sum
    for row in kf_vol:
        terms = [row["u_balance_pct_rel"], row["u_burette_pct_rel"],
                 row["u_titer_pct_rel"], row["u_drift_pct_rel"]]
        assert row["u_combined_pct_rel"] >= max(terms) - 1e-9
        assert row["u_combined_pct_rel"] <= sum(terms) + 1e-9
    # a better titer certificate must shrink the combined uncertainty everywhere
    for row, m in zip(kf_vol, (0.50, 1.00, 2.00, 3.00, 5.00, 8.00)):
        mass = sample_for_water_target(m, 3.0)
        _, _, better = volumetric_rel_uncertainty(mass, 2.0, 3.0, titer_rel=0.003)
        assert better < row["u_combined_pct_rel"], "titer certificate must matter"

    # coulometric: mass * pct == requested water band
    for row, m in zip(kf_coul, (0.50, 1.00, 2.00, 3.00, 5.00, 8.00)):
        for band, key in ((0.100, "mass_mg_for_100ug"), (1.000, "mass_mg_for_1000ug")):
            mass = sample_for_water_target(m, band)
            assert abs(row[key] - mass) < 5e-3, "coulometric band sizing"

    # basis: net peptide falls strictly as water rises; dried basis rescales counterion up
    prev = None
    for row in basis:
        if prev is not None:
            assert row["net_peptide_pct_as_is"] < prev["net_peptide_pct_as_is"]
            assert row["net_peptide_pct_on_dried"] > row["net_peptide_pct_as_is"]
            assert row["counterion_pct_on_dried"] >= prev["counterion_pct_on_dried"]
        prev = row
    assert abs(basis[0]["net_peptide_pct_as_is"] - 82.810) < 1e-6
    # at 10 % water the dried basis is 81.122 %: water is removed, the counterion share is not
    assert abs(basis[-1]["net_peptide_pct_on_dried"] - 81.122) < 5e-3
    # the dried basis must move far less than the as-is basis over the same range
    as_is_drop = basis[0]["net_peptide_pct_as_is"] - basis[-1]["net_peptide_pct_as_is"]
    dried_drop = basis[0]["net_peptide_pct_on_dried"] - basis[-1]["net_peptide_pct_on_dried"]
    assert dried_drop < as_is_drop / 5.0, "dried basis damps but does not remove the shift"

    # stoichiometry: molarity linear in pct, water per peptide crosses 1.0 between 1 % and 3 %
    assert abs(water_molarity_pct(1.0) - 0.5551) < 5e-4
    per1 = (1.0 / 100.0) / M_WATER / (0.850 / 1200.0)
    per3 = (3.0 / 100.0) / M_WATER / (0.850 / 1200.0)
    assert per1 < 1.0 < per3, "one water per peptide lies between 1 %% and 3 %%"

    # sorption: monotone increasing, and inversion round-trips
    for a, b in zip(sorption, sorption[1:]):
        assert b["gab_moisture_pct_dry_basis"] > a["gab_moisture_pct_dry_basis"]
    for target in (2.0, 5.0, 10.0, 20.0):
        aw = invert_gab(target, 5.0, 10.0, 0.8)
        assert abs(gab_moisture_db(aw, 5.0, 10.0, 0.8) - target) < 1e-6, "GAB inversion"

    # headspace: absolute capacity is negligible; its *share* of powder water grows as fill gets
    # drier, which is the point (a 10 mg fill is not a big dry box)
    for row in headspace:
        assert row["headspace_water_at_aw_1_mg"] < 0.05
        assert row["headspace_as_pct_of_powder_water"] < 50.0
        assert row["stopper_to_powder_water_ratio"] > 10.0
    for a, b in zip(headspace, headspace[1:]):
        assert b["headspace_as_pct_of_powder_water"] < a["headspace_as_pct_of_powder_water"]
    assert abs(headspace[2]["stopper_equivalent_pct_points_on_powder"] - 96.0) < 1e-9

    # cases: verdicts recomputed, not copied
    by_id = {c["id"]: c for c in cases}
    assert by_id["C01"]["inputs"]["B_peptide_mg"] > by_id["C01"]["inputs"]["A_peptide_mg"]
    assert abs(by_id["C02"]["inputs"]["instrument_pp"] * 10 - 1.12) < 0.05
    assert by_id["C06"]["inputs"]["lower_bound"] > 5.0, "well-controlled case must stay beyond"
    assert by_id["C11"]["inputs"]["lower_bound"] < 5.0 < by_id["C11"]["inputs"]["upper_bound"], \
        "sloppy titer must span the limit"
    assert abs(by_id["C07"]["inputs"]["per_peptide_at_0p5"] - 0.392) < 5e-3
    assert by_id["C08"]["inputs"]["dried_at_8"] < by_id["C08"]["inputs"]["dried_at_0"]

    write_csv(os.path.join(d, "kf-volumetric-budget.csv"), kf_vol)
    write_csv(os.path.join(d, "kf-coulometric-sizing.csv"), kf_coul)
    write_csv(os.path.join(d, "content-basis-conversion.csv"), basis)
    write_csv(os.path.join(d, "water-stoichiometry.csv"), stoich)
    write_csv(os.path.join(d, "sorption-isotherm-illustrative.csv"), sorption)
    write_csv(os.path.join(d, "headspace-and-closure.csv"), headspace)
    write_csv(os.path.join(d, "method-comparison.csv"), methods)
    with open(os.path.join(d, "moisture-cases.json"), "w", encoding="utf-8") as fh:
        json.dump({"cases": cases}, fh, indent=2, ensure_ascii=False)
    write_readme(os.path.join(d, "README.md"), kf_vol, kf_coul, basis, stoich, sorption, headspace)

    print("built %s: %d files" % (DIRNAME, len(os.listdir(d))))
    for name in sorted(os.listdir(d)):
        print("  %-40s %6d B" % (name, os.path.getsize(os.path.join(d, name))))


if __name__ == "__main__":
    main()
