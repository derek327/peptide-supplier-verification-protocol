# The freeze-drying cycle as arithmetic: what a peptide buyer can re-derive without the machine

*Research and documentation note — process arithmetic only. No biological, clinical or storage claim is made or implied.*

A lyophilisation cycle reaches a buyer as a picture: four labelled phases on a shelf-temperature trace, a chamber-pressure setpoint, and a claim that the batch is dry in twenty-four hours. Almost none of that is checkable from the outside. What is checkable is the arithmetic underneath it — how much water has to move, how much heat can reach it, how far the vapour has to travel, and how much time exists between the last ice disappearing and the cake going soft.

This note works that arithmetic out in closed form. Every value is a function of fill volume, solids load, nominal vial geometry and shelf or condenser temperature; no measured cycle is reproduced, and the Tg plasticisation coefficient is labelled illustrative. The accompanying pack (`out/freeze-drying-process/`, nine files) regenerates every table and carries a self-testing calculator with 38 assertions.

## 1. Four phases, and which numbers a buyer can audit

A cycle is four physically different operations, and the parameters that matter are different in each:

| phase | what the machine controls | what is actually measured | what a batch record should show |
|---|---|---|---|
| freezing | shelf ramp rate, nucleation temperature, hold | product thermocouple, sometimes resistivity | nucleation temperature or the supercooling actually achieved, not only the ramp |
| annealing | hold temperature and time | product temperature, ice crystal size indirectly via R_p | hold temperature relative to Tg' and Tm, and its duration |
| primary drying | shelf temperature, chamber pressure, endpoint method | Pirani vs capacitance-manometer difference, product temperature | setpoints, the endpoint criterion and when it tripped |
| secondary drying | shelf temperature, hold time, pressure | residual water by Karl Fischer on finished vials | time, temperature, and the water result with its method |

The distinction that matters for review is between what is *set* and what is *achieved*. A shelf at −25 °C is a setpoint. The product temperature during sublimation is an outcome of the heat balance and can sit ten to twenty kelvin colder than the shelf. A cycle sheet that lists only setpoints has not told the buyer where the product actually was.

## 2. The water load sets the energy bill

Take a 3 mL fill at 2 % solids, solution density 1.01 g/mL (illustrative). The vial holds 3.03 g of solution: 60.6 mg of solids and 2.9694 g of water. Sublimating that water at 2834 J/g requires 8.42 kJ, per vial.

Scale to a 1000-vial batch and the numbers stop being small:

- 2.97 kg of water must be moved from solid to vapour;
- 8.42 MJ must pass through the shelf, the vial base and the ice;
- spread evenly over 24 h that is 97.4 W of average heat, or 281 W/m² across the 0.346 m² of shelf area the vials occupy.

That last figure is the first falsifiable claim in any cycle sheet. If the machine cannot deliver roughly 280 W/m² at the shelf, a 24-hour claim for this fill is not a scheduling choice, it is an energy deficit.

The vapour side is more striking. At 0.1 mbar and a product temperature of −30 °C, 2.97 kg of water vapour occupies about 1388 m³ per hour. Through a DN63 duct (31.2 cm²) that is 124 m/s; through DN80, 77 m/s. This is why the condenser sits close to the chamber and why the duct is short and wide: at these pressures the vapour is already moving at a substantial fraction of the speed of sound, which is the physical reason the next section's "more vacuum buys nothing" rule holds.

## 3. Fill volume is not fill height, and fill height is not ice thickness

A 10R vial has a nominal inner diameter of 21 mm, so a base area of 3.4636 cm². Three millilitres fills it to 8.66 mm. Ice, however, is less dense than water (0.917 g/cm³), so the same water occupies 3.238 cm³ and stands 9.35 mm deep. The frozen plug is 8 % taller than the liquid was, before any doming.

Change the vial and the geometry changes with the fill held constant:

| vial | base area, cm² | 3 mL fill height, mm | ice thickness, mm | fill as % of body height |
|---|---|---|---|---|
| 2R | 1.539 | 19.49 | 21.04 | 60.9 (over the 60 % rule) |
| 6R | 3.142 | 9.55 | 10.31 | 23.9 |
| 10R | 3.464 | 8.66 | 9.35 | 19.2 |
| 20R | 5.726 | 5.24 | 5.66 | 9.2 |

Two consequences follow. First, "same fill, same cycle" cannot be true across vial formats: at the same heat flux the ice front has twice as far to travel in a 2R as in a 20R, and the drying time scales with that path. Second, fill as a fraction of body height is a design constraint, not a preference: 3 mL in a 2R sits at 60.9 % and 5 mL at 105 %, which is not a marginal call but a fill that cannot exist. A cycle quoted for "3 mL vials" without the format is under-specified by roughly a factor of two in drying time.

## 4. Heat input sets the schedule, and the schedule is not transferable

Heat reaching the ice is `Q = K_v · A · ΔT`, where K_v is the vial heat-transfer coefficient in W/m²K, A the base area and ΔT the shelf-to-product difference. With K_v between 10 and 40 W/m²K and ΔT between 5 and 15 K, the same 3 mL fill in a 10R vial gives:

| K_v, W/m²K | ΔT, K | power per vial, W | sublimation, g/h | ice front, mm/h | primary drying, h |
|---|---|---|---|---|---|
| 10 | 5 | 0.0173 | 0.022 | 0.069 | 134.98 |
| 10 | 15 | 0.0520 | 0.066 | 0.208 | 44.99 |
| 20 | 10 | 0.0693 | 0.088 | 0.277 | 33.74 |
| 30 | 10 | 0.1039 | 0.132 | 0.416 | 22.50 |
| 40 | 10 | 0.1385 | 0.176 | 0.554 | 16.87 |
| 40 | 15 | 0.2078 | 0.264 | 0.831 | 11.25 |

The span is twelvefold. The important row for procurement is 20 W/m²K at ΔT = 10 K: 33.7 hours, not the 18 hours a typical "standard cycle" claims. To finish 3 mL in 18 hours at K_v = 20 the shelf would have to sit about 18.7 K above the product, which places it at −14.3 °C for a product at −33 °C. That is not impossible — shelves routinely run far above the product during sublimation, because the ice is consuming the heat — but it moves the constraint to the endpoint, where nothing consumes it any more.

This is the arithmetic behind a rule that is usually stated without one. Take Tc = −30 °C, a shelf at −23 °C, and ΔT = 10 K: during primary drying the product sits at −33 °C, three kelvin of margin. When the last ice sublimes, the heat input no longer goes into latent heat and the product warms toward the shelf. With a heat capacity near 20 J/K for a 3 mL vial (water plus glass, illustrative) and K_v·A = 0.0104 W/K, the time constant is about 33 minutes. The product crosses Tc after roughly 12 minutes, and comes within 2 K of the shelf after about 53 minutes.

Twelve minutes is the entire grace period between "endpoint passed" and "collapse began". That is why the endpoint criterion is a specification item and not a convenience: a cycle with a shelf above Tc is safe only as long as the endpoint is detected on time, and a batch record that shows the endpoint method but not the time it tripped has omitted the number that decides whether the batch is acceptable.

## 5. Vapour pressure: driving force, condenser capacity, and the uselessness of extra vacuum

Sublimation is driven by the difference between the vapour pressure over the ice in the product and the vapour pressure over the ice in the condenser. Both are fixed by temperature:

| ice temperature, °C | P over ice, mbar |
|---|---|
| −20 | 1.0324 |
| −25 | 0.6323 |
| −30 | 0.3809 |
| −35 | 0.2237 |
| −40 | 0.1285 |
| −45 | 0.0717 |
| −50 | 0.0394 |

With the product ice at −35 °C (0.2237 mbar) and the condenser at −40 °C (0.1285 mbar), the driving force is 0.095 mbar — only 42.6 % of P_ice. That is a marginal condenser: a large fraction of the available gradient is spent on the condenser's own vapour pressure. At −50 °C the condenser contributes 0.0394 mbar and the same product sees 0.184 mbar, 82.4 % of P_ice. Condenser temperature is therefore a capacity specification, and "−40 °C condenser" quoted without the product temperature is not a number a buyer can assess.

Chamber pressure has a window, not a direction. Practically, the useful band is 30–60 % of P_ice: at −30 °C that is 0.114–0.229 mbar, so a 0.15 mbar setpoint sits comfortably inside, and a 0.05 mbar setpoint sits below the low bound. Below about 30 % of P_ice the vapour flow through the neck and duct is choked, so further pumping returns under 5 % extra flux while increasing radiant heat load on the top layer. The volumetric arithmetic above explains the physics: at 124 m/s in a DN63 duct the flow is already compressible and near its limit, and removing more downstream pressure does not increase the mass throughput.

This gives a clean review rule: a cycle sheet claiming 0.05 mbar at an ice temperature of −30 °C is not "more aggressive", it is a setpoint below the operating window, and the hold time it saves will be paid for at the top of the cake.

## 6. Collapse is arithmetic; an elegant cake is not a specification

Two different failure modes are routinely conflated. *Melt* is the loss of the frozen structure while ice is still present. *Collapse* is the viscous flow of the amorphous phase after ice is gone, at temperatures above Tc. A cake can be visibly intact and still have collapsed microscopically, and a cake can show shrinkage with no collapse at all.

The margin arithmetic is one line: T_product = T_shelf − ΔT, margin = Tc − T_product. With Tc = −30 °C:

| target margin, K | required product, °C | shelf at ΔT = 10 K, °C |
|---|---|---|
| 2 | −32 | −22 |
| 3 | −33 | −23 |
| 5 | −35 | −25 |

Two arithmetic points that a photograph cannot show:

- **Edge vials run warmer.** Radiation from chamber walls and the door gives edge and top-row vials a few kelvin over the centre. With a 3 K edge excess, the 3 K margin at the centre becomes 0 K at the edge: the case table flags this as an edge risk, and the batch passes on centre thermocouples while the edge is at Tc. A cycle validated on centre vials only has not been validated.
- **The margin is protected only while ice remains.** As section 4 shows, the same shelf that gives 3 K during sublimation gives a product at the shelf temperature within an hour after the endpoint. The shelf number is not the protection; the endpoint criterion is.

## 7. Annealing: a window, a hold time, and a trade

Annealing holds the frozen product between Tg' (the glass transition of the maximally freeze-concentrated phase) and Tm (the melting or eutectic temperature) so that ice crystals ripen and the pore structure coarsens. For an illustrative sucrose system with Tg' = −32 °C and Tm = −13 °C the window is 19 K wide and its midpoint is −22.5 °C.

Three reviewable consequences:

- **Below Tg' there is no annealing.** A hold at −40 °C with Tg' = −32 °C is a hold in the glass: no mobility, no crystal ripening, no change in R_p. A cycle claiming annealing at such a temperature has the label but not the mechanism.
- **The window is narrow in absolute terms.** A 19 K window demands control better than ±2 K to stay inside it, which is a machine qualification question, not a recipe question.
- **The benefit is a trade.** Coarser ice leaves larger pores: R_p falls, and at fixed driving force primary drying shortens roughly in proportion. The same coarsening reduces specific surface area, which slows desorption in secondary drying. A cycle that anneals and then claims both a shorter primary phase and an unchanged secondary phase is claiming the benefit of both directions of the same structural change.

## 8. Secondary drying: residual water is a rate, not a promise

After sublimation the cake still holds several per cent of water as a desorption remainder, removed by raising the shelf temperature under vacuum. The fraction falls first-order toward a plateau: `W(t) = W_eq + (W0 − W_eq)·e^(−k·t)`. From 8 % initial and a 1.2 % plateau:

| k, h⁻¹ | 1 h | 2 h | 4 h | 8 h | 12 h |
|---|---|---|---|---|---|
| 0.2 | 6.77 | 5.76 | 4.26 | 2.57 | 1.82 |
| 0.4 | 5.76 | 4.26 | 2.57 | 1.48 | 1.26 |
| 0.6 | 4.93 | 3.25 | 1.82 | 1.26 | 1.21 |
| 0.8 | 4.26 | 2.57 | 1.48 | 1.21 | 1.20 |

A one-hour secondary hold at k = 0.2 h⁻¹ leaves 6.77 %, more than twice a 3 % limit; a five-hour hold at the same k leaves 3.70 %, still outside it. The same five hours at k = 0.6 h⁻¹ reaches 1.54 %. So "residual water ≤ 3 %" is not a specification until it carries the hold time and the temperature that produced it, and a cycle that quotes a water result while claiming a short secondary phase has to show the k that makes both true.

The water figure also has a second meaning that is usually left implicit. Water plasticises the amorphous cake: taking the dry Tg as 62 °C and an illustrative 6.5 K per 1 % water, 4.26 % water leaves Tg at 34.3 °C, a 9 K margin over 25 °C storage, while 6.77 % water leaves Tg at 18.0 °C, below the storage temperature. The specification is really a statement about the glass transition margin, which is why a supplier comparison that carries water percentages but not the storage temperature is comparing two different risks.

## 9. Six failure modes that can be identified arithmetically

1. **Cycle-time claim below the heat budget.** Claimed hours shorter than energy divided by available power at the stated K_v and ΔT.
2. **Chamber setpoint below the choked-flow band.** Setpoint under 30 % of P_ice at the stated ice temperature.
3. **Condenser capacity short.** ΔP below about 75 % of P_ice at the stated product and condenser temperatures.
4. **Fill that does not fit.** Fill height above about 60 % of body height, or above 100 % where the numbers say so.
5. **Endpoint margin without endpoint detection.** Shelf above Tc with no stated criterion or trip time.
6. **Residual water inconsistent with the secondary hold.** A first-order calculation from the stated time and temperature that cannot reach the stated water level.

Each of these is a one-line calculation from numbers the supplier already has. None requires access to the machine, and each is a legitimate question rather than an accusation.

## 10. Eight questions to put to a supplier

1. What is the fill volume, solids load and vial format for the batch you are quoting, and what is the ice thickness that follows?
2. What shelf temperature and chamber pressure were used in primary drying, and what product temperature was measured — by thermocouple or by Pirani/CM difference?
3. What is K_v for your machine at that pressure, or equivalently what sublimation rate in g/h per vial did you observe?
4. How was the primary-drying endpoint detected, and at what elapsed time did it trip?
5. What is Tc for this formulation by DSC or FDM, and what margin did the run hold, including edge vials?
6. Was the cycle annealed, at what temperature and for how long, relative to Tg' and Tm?
7. What secondary drying time and temperature produced the water result, and by which method was the water measured?
8. If the same fill is run in a different vial format, what changes in the cycle, and what stays the same?

A supplier who can answer 1, 2 and 4 has a controlled process. A supplier who can answer all eight has a process that has been characterised. The difference is visible in arithmetic, before any batch is bought.

## 11. Boundaries

All values here are arithmetic examples from stated inputs. They are not a substitute for characterisation of Tc and Tg' by DSC or freeze-drying microscopy, nor for a validated cycle on a specific machine. The vial dimensions are nominal and moulded vials vary; the heat capacity used for the warm-up constant is illustrative; the plasticisation coefficient of 6.5 K per 1 % water is illustrative and labelled as such. Nothing in this note is a regulatory determination, a release specification, or a clinical statement.
