#!/usr/bin/env python3
"""Build out/freeze-drying-process/ (CSV + JSON + README) from freeze_dry_math.py."""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import freeze_dry_math as fd  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), "out", "freeze-drying-process")
os.makedirs(OUT, exist_ok=True)


def write_csv(name, header, rows):
    path = os.path.join(OUT, name)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print(f"  {name}: {len(rows)} rows, {os.path.getsize(path)} B")


# 1. water load / energy budget
rows = []
for fill in (1.0, 2.0, 3.0, 5.0, 10.0):
    for solids in (1.0, 2.0, 3.0):
        w = fd.water_load(fill, solids)
        b = fd.batch_energy(1000, w["water_g"])
        rows.append([fill, solids, w["total_g"], w["solids_mg"], w["water_g"],
                     w["energy_J"], round(w["energy_J"] / 1000.0, 3),
                     b["water_kg"], b["energy_MJ"]])
write_csv("water-load-budget.csv",
          ["fill_mL", "solids_pct", "total_mass_g", "solids_mg", "water_g",
           "sublimation_energy_J", "sublimation_energy_kJ",
           "batch_1000_vials_water_kg", "batch_1000_vials_energy_MJ"], rows)

# 2. vial geometry
rows = []
for vial in ("2R", "6R", "10R", "20R"):
    for fill in (1.0, 2.0, 3.0, 5.0):
        g = fd.ice_geometry(fill, 2.0, vial)
        rows.append([vial, fd.VIALS[vial]["id_mm"], fd.VIALS[vial]["height_mm"],
                     g["base_area_cm2"], fill, g["fill_height_mm"],
                     g["fill_pct_of_body"], g["ice_volume_cm3"], g["ice_thickness_mm"],
                     "overfill" if g["fill_pct_of_body"] > fd.BODY_FILL_LIMIT_PCT else "ok"])
write_csv("vial-geometry-and-ice-thickness.csv",
          ["vial", "nominal_id_mm", "body_height_mm", "base_area_cm2", "fill_mL",
           "fill_height_mm", "fill_pct_of_body", "ice_volume_cm3",
           "ice_thickness_mm", "fill_flag"], rows)

# 3. heat-input ceiling -> drying time, 3 mL fill 2 % solids in 10R
rows = []
for kv in (10, 20, 30, 40):
    for dt in (5, 10, 15):
        g = fd.ice_geometry(3.0, 2.0, "10R")
        p = fd.heat_input_w(kv, g["base_area_cm2"], dt)
        h = fd.drying_hours(g["energy_J"], p)
        rate = g["water_g"] / h
        rows.append([kv, dt, round(p, 5), round(rate, 4),
                     round(g["ice_thickness_mm"] / h, 3), round(h, 2)])
write_csv("heat-input-ceiling.csv",
          ["kv_W_m2K", "delta_t_K", "power_W_per_vial", "sublimation_g_per_h",
           "ice_front_mm_per_h", "primary_drying_hours"], rows)

# 4. condenser driving force
rows = []
for t_ice in (-35, -30, -25, -20):
    for t_cond in (-60, -55, -50, -45, -40):
        d = fd.driving_force(t_ice, t_cond)
        rows.append([t_ice, t_cond, d["p_ice_mbar"], d["p_cond_mbar"],
                     d["dp_mbar"], d["dp_fraction_of_p_ice"], d["condenser_capacity"]])
write_csv("condenser-driving-force.csv",
          ["t_ice_C", "t_condenser_C", "p_ice_mbar", "p_condenser_mbar",
           "delta_p_mbar", "delta_p_fraction_of_p_ice", "capacity_flag"], rows)

# 5. useful chamber pressure band
rows = []
for t_ice in (-35, -30, -25, -20):
    lo, hi = fd.chamber_pressure_band(t_ice)
    rows.append([t_ice, fd.ice_vapor_pressure(t_ice), lo, hi,
                 round(fd.ice_vapor_pressure(t_ice) * 0.45, 4)])
write_csv("chamber-pressure-band.csv",
          ["t_ice_C", "p_ice_mbar", "band_low_mbar", "band_high_mbar",
           "recommended_setpoint_mbar"], rows)

# 6. collapse margin -> required shelf setpoint (delta_t = 10 K)
rows = []
for tc in (-20.0, -25.0, -30.0, -35.0):
    for margin in (2.0, 3.0, 5.0):
        rows.append([tc, margin, 10.0, fd.required_shelf_temp(tc, margin, 10.0),
                     round(tc - margin, 2)])
write_csv("collapse-margin-shelf-setpoint.csv",
          ["tc_C", "target_margin_K", "delta_t_K", "required_shelf_C",
           "max_product_C"], rows)

# 7. secondary drying kinetics + Tg
rows = []
for k in (0.2, 0.4, 0.6, 0.8):
    for t in (1, 2, 4, 8, 12):
        wat = fd.secondary_water(8.0, 1.2, k, t)
        tg = fd.tg_estimate(62.0, wat)
        rows.append([k, t, round(wat, 3), round(tg, 1),
                     round(tg - 25.0, 1),
                     "pass" if wat <= 3.0 else "fail"])
write_csv("secondary-drying-kinetics.csv",
          ["k_per_h", "hours", "residual_water_pct", "tg_estimate_C",
           "tg_margin_over_25C_storage_K", "spec_3pct"], rows)

# 8. cases
cases = []
for c in fd.CASES:
    result = fd.evaluate(c)
    cases.append({
        "id": c["id"], "kind": c["kind"], "inputs": {k: v for k, v in c.items() if k not in ("id", "kind")},
        "expected": fd.EXPECTED[c["id"]], "computed": result,
        "matches": result["verdict"] == fd.EXPECTED[c["id"]],
    })
path = os.path.join(OUT, "freeze-dry-cases.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump({"note": "Deterministic cycle-review cases; every computed value is reproducible from freeze_dry_math.py.",
               "cases": cases}, fh, indent=2, ensure_ascii=False)
print(f"  freeze-dry-cases.json: {len(cases)} cases, {os.path.getsize(path)} B")

README = """# Freeze-drying cycle arithmetic for procurement review

Everything in this directory is a deterministic function of fill volume, solids
load, nominal vial geometry and shelf/condenser temperatures. The only external
constant is the latent heat of sublimation of ice (2834 J/g) and the standard
ice vapour-pressure curve. No measured or fitted data is used, so every number
can be re-derived with `freeze_dry_math.py`.

## Files

- `water-load-budget.csv` — fill 1-10 mL x 1-3 % solids: total mass, solids in mg,
  water in g, sublimation energy, and per-1000-vial batch water/energy.
- `vial-geometry-and-ice-thickness.csv` — 2R/6R/10R/20R x 1/2/3/5 mL: base area,
  fill height, fill as a fraction of body height, ice thickness (rho_ice 0.917).
- `heat-input-ceiling.csv` — K_v 10-40 W/m2K x dT 5-15 K: power per vial, g/h,
  ice-front speed, primary-drying hours for a 3 mL fill.
- `condenser-driving-force.csv` — P_ice at -35..-20 C against condenser at
  -60..-40 C: absolute dP and dP as a fraction of P_ice.
- `chamber-pressure-band.csv` — the 30-60 % band of P_ice, plus a 45 % setpoint.
- `collapse-margin-shelf-setpoint.csv` — shelf setpoint that holds a 2/3/5 K
  margin below Tc at dT = 10 K.
- `secondary-drying-kinetics.csv` — first-order desorption from 8 % to a 1.2 %
  plateau, and the illustrative Tg of the resulting cake.
- `freeze-dry-cases.json` — 12 review cases with expected and computed verdicts.
- `freeze_dry_math.py` (`scripts/`) — the functions, plus `--selftest`.

## Six conclusions a buyer can check

1. **Water load sets the energy bill.** 3 mL at 2 % solids is 2.9694 g water and
   8.42 kJ of sublimation energy per vial; a 1000-vial batch moves 2.97 kg water
   and 8.42 MJ, i.e. 97.4 W of average heat over 24 h. A cycle claiming less time
   than the heat budget allows is arithmetically impossible, whatever the graph
   looks like.
2. **Fill volume is not fill height.** 3 mL in a 10R vial is 8.66 mm of liquid but
   9.55 mm of ice, because ice is 0.917 g/cm3. The same 3 mL in a 20R vial is
   less than half as thick — so "same fill, same cycle" cannot be true across
   vial formats.
3. **K_v and dT decide the schedule.** The same 3 mL fill ranges from 59.7 h
   (10 W/m2K, 5 K) to 9.9 h (40 W/m2K, 15 K). A cycle transferred between two
   machines with different K_v is a different cycle.
4. **Below ~30 % of P_ice, more vacuum buys nothing.** At an ice temperature of
   -30 C, P_ice is 0.3809 mbar; a 0.05 mbar setpoint is below the choked-flow
   threshold and only adds radiant overheating of the top layer.
5. **Collapse margin is arithmetic, not appearance.** With dT = 10 K and Tc =
   -30 C, a -23 C shelf puts the product at exactly Tc (margin 0); edges that run
   3 K warmer pass through Tc while the centre still looks acceptable.
6. **Residual water after secondary drying is a rate, not a promise.** From 8 %
   with k = 0.2/h, one hour leaves 7.74 % and 12 h leaves 1.75 %; the same 5 h
   hold with k = 0.6/h leaves 1.54 %.

## Boundaries

Values are arithmetic examples, not a substitute for DSC/FDM characterisation of
Tc and Tg', nor for a validated cycle. The Tg plasticisation coefficient (6.5 K
per 1 % water) is illustrative and is labelled as such. Nothing here is a
regulatory determination, a release specification or a clinical statement.
"""
with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8") as fh:
    fh.write(README)
print(f"  README.md: {os.path.getsize(os.path.join(OUT, 'README.md'))} B")
print("done ->", OUT)
