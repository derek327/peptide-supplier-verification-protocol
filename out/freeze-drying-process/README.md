# Freeze-drying cycle arithmetic for procurement review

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
   9.35 mm of ice, because ice is 0.917 g/cm3. The same 3 mL in a 20R vial is
   5.66 mm, 40 % thinner — so "same fill, same cycle" cannot be true across
   vial formats.
3. **K_v and dT decide the schedule.** The same 3 mL fill takes 33.7 h at
   20 W/m2K and 10 K, 22.5 h at 30 W/m2K and 10 K, 11.25 h at 40 W/m2K and 15 K,
   and 135 h at 10 W/m2K and 5 K. A cycle transferred between two machines with
   a different K_v is a different cycle, not the same cycle run faster.
4. **Below ~30 % of P_ice, more vacuum buys nothing.** At an ice temperature of
   -30 C, P_ice is 0.3809 mbar; a 0.05 mbar setpoint is below the choked-flow
   threshold and only adds radiant overheating of the top layer.
5. **Collapse margin is arithmetic, not appearance.** With dT = 10 K and Tc =
   -30 C, a -20 C shelf puts the product at exactly Tc (margin 0) and a -23 C
   shelf buys only 3 K; edges that run 3 K warmer are back at Tc while the centre
   still looks acceptable.
6. **Residual water after secondary drying is a rate, not a promise.** From 8 %
   with k = 0.2/h, one hour leaves 6.77 % (still three times a 3 % limit) and
   12 h leaves 1.82 %; at k = 0.6/h a 5 h hold reaches 1.54 %, but the same 5 h
   at k = 0.2/h only reaches 3.70 %.

## Boundaries

Values are arithmetic examples, not a substitute for DSC/FDM characterisation of
Tc and Tg', nor for a validated cycle. The Tg plasticisation coefficient (6.5 K
per 1 % water) is illustrative and is labelled as such. Nothing here is a
regulatory determination, a release specification or a clinical statement.
