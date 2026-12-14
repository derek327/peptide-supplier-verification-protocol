#!/usr/bin/env python3
"""Freeze-drying (lyophilisation) cycle arithmetic for procurement review.

Every function is deterministic: inputs are fill volume, solids load, vial
geometry and shelf/condenser temperatures.  No fitted or observed data is used
anywhere; the vapour-pressure table is the standard ice sublimation curve.

Units
-----
volume      mL            mass      g
area        cm^2          energy    J
power       W             time      h
pressure    mbar          flux      g h^-1 cm^-2
product resistance        mbar h cm^2 g^-1
"""

DH_SUB_J_PER_G = 2834.0      # latent heat of sublimation of ice at 0 C
RHO_ICE = 0.917              # g/cm^3
DEFAULT_DENSITY = 1.01       # g/mL, 2 % solids aqueous fill (illustrative)

# Vapour pressure over ice, mbar (standard sublimation curve, 5 K grid)
ICE_VP = {
    -60: 0.0108, -55: 0.0212, -50: 0.0394, -45: 0.0717,
    -40: 0.1285, -35: 0.2237, -30: 0.3809, -25: 0.6323,
    -20: 1.0324, -15: 1.6524, -10: 2.5975,
}

# Nominal moulded vial dimensions (inner diameter mm, body height mm)
VIALS = {
    "2R":  {"id_mm": 14.0, "height_mm": 32.0},
    "6R":  {"id_mm": 20.0, "height_mm": 40.0},
    "10R": {"id_mm": 21.0, "height_mm": 45.0},
    "20R": {"id_mm": 27.0, "height_mm": 57.0},
}
BODY_FILL_LIMIT_PCT = 60.0   # engineering rule of thumb for a lyo fill


def base_area_cm2(vial):
    r_cm = VIALS[vial]["id_mm"] / 20.0
    return 3.141592653589793 * r_cm * r_cm


def water_load(fill_mL, solids_pct, density=DEFAULT_DENSITY):
    """Return dict with total mass, solids, water and sublimation energy."""
    total = fill_mL * density
    solids = total * solids_pct / 100.0
    water = total - solids
    return {
        "fill_mL": fill_mL,
        "total_g": round(total, 4),
        "solids_g": round(solids, 4),
        "solids_mg": round(solids * 1000.0, 1),
        "water_g": round(water, 4),
        "energy_J": round(water * DH_SUB_J_PER_G, 1),
    }


def ice_geometry(fill_mL, solids_pct, vial, density=DEFAULT_DENSITY):
    """Ice thickness and fill height from fill volume and vial base area."""
    area = base_area_cm2(vial)
    load = water_load(fill_mL, solids_pct, density)
    ice_vol = load["water_g"] / RHO_ICE
    fill_h_mm = fill_mL / area * 10.0
    ice_h_mm = ice_vol / area * 10.0
    return {
        "vial": vial,
        "base_area_cm2": round(area, 4),
        "fill_mL": fill_mL,
        "fill_height_mm": round(fill_h_mm, 2),
        "fill_pct_of_body": round(fill_h_mm / VIALS[vial]["height_mm"] * 100.0, 1),
        "ice_volume_cm3": round(ice_vol, 4),
        "ice_thickness_mm": round(ice_h_mm, 2),
        "water_g": load["water_g"],
        "energy_J": load["energy_J"],
    }


def heat_input_w(kv_w_m2k, area_cm2, delta_t_k):
    """Heat flow into one vial: Q = K_v * A * dT."""
    return kv_w_m2k * (area_cm2 / 10000.0) * delta_t_k


def drying_hours(energy_J, power_W):
    if power_W <= 0:
        raise ValueError("power must be > 0")
    return energy_J / power_W / 3600.0


def flux_g_h_cm2(water_g, hours, area_cm2):
    return water_g / hours / area_cm2


def product_resistance(dp_mbar, flux):
    """R_p = dP / flux  [mbar h cm^2 g^-1]."""
    if flux <= 0:
        raise ValueError("flux must be > 0")
    return dp_mbar / flux


def ice_vapor_pressure(t_c):
    """Log-linear interpolation of the ice sublimation curve (mbar)."""
    if t_c in ICE_VP:
        return ICE_VP[t_c]
    lo = max(k for k in ICE_VP if k < t_c)
    hi = min(k for k in ICE_VP if k > t_c)
    import math
    f = (t_c - lo) / (hi - lo)
    return math.exp(math.log(ICE_VP[lo]) + f * (math.log(ICE_VP[hi]) - math.log(ICE_VP[lo])))


def chamber_pressure_band(t_ice_c):
    """Useful chamber-pressure window: 30 % to 60 % of P_ice.

    Below ~30 % of P_ice the vapour flow through the neck/collar is choked, so
    further pumping buys < 5 % extra flux while raising radiant overheating.
    """
    p = ice_vapor_pressure(t_ice_c)
    return round(0.30 * p, 4), round(0.60 * p, 4)


def driving_force(t_ice_c, t_cond_c):
    p_ice = ice_vapor_pressure(t_ice_c)
    p_cond = ice_vapor_pressure(t_cond_c)
    dp = p_ice - p_cond
    return {
        "p_ice_mbar": round(p_ice, 4),
        "p_cond_mbar": round(p_cond, 4),
        "dp_mbar": round(dp, 4),
        "dp_fraction_of_p_ice": round(dp / p_ice, 4),
        "condenser_capacity": "adequate" if dp / p_ice >= 0.75 else "marginal",
    }


def collapse_margin(tc_c, t_shelf_c, delta_t_k):
    t_product = t_shelf_c - delta_t_k
    return {
        "t_shelf_c": t_shelf_c,
        "t_product_c": round(t_product, 2),
        "tc_c": tc_c,
        "margin_k": round(tc_c - t_product, 2),
        "verdict": "pass" if (tc_c - t_product) >= 2.0 else "risk",
    }


def required_shelf_temp(tc_c, margin_k, delta_t_k):
    """Shelf setpoint that holds a given margin below Tc."""
    return round(tc_c - margin_k + delta_t_k, 2)


def secondary_water(w0_pct, w_eq_pct, k_per_h, hours):
    """First-order desorption: W(t) = Weq + (W0 - Weq) exp(-k t)."""
    import math
    return w_eq_pct + (w0_pct - w_eq_pct) * math.exp(-k_per_h * hours)


def secondary_curve(w0_pct, w_eq_pct, k_per_h, times):
    return [{"hours": t, "water_pct": round(secondary_water(w0_pct, w_eq_pct, k_per_h, t), 3)} for t in times]


def tg_estimate(tg_dry_c, water_pct, plasticisation_k=6.5):
    """Illustrative linear plasticisation: 6.5 K per 1 % water, floored at 0 C."""
    return max(0.0, tg_dry_c - plasticisation_k * water_pct)


def anneal_window(tg_prime_c, tm_c):
    width = tm_c - tg_prime_c
    return {
        "tg_prime_c": tg_prime_c,
        "tm_c": tm_c,
        "window_k": round(width, 1),
        "setpoint_c": round(tg_prime_c + width / 2.0, 1),
        "verdict": "usable" if width >= 8.0 else "too_narrow",
    }


def batch_energy(n_vials, water_g):
    total_w = n_vials * water_g
    return {"water_kg": round(total_w / 1000.0, 4), "energy_MJ": round(total_w * DH_SUB_J_PER_G / 1e6, 3)}


def average_power_w(n_vials, water_g, hours):
    return n_vials * water_g * DH_SUB_J_PER_G / (hours * 3600.0)


# ---------------------------------------------------------------- case engine
def evaluate(case):
    kind = case["kind"]
    if kind == "cycle_time":
        g = ice_geometry(case["fill_mL"], case["solids_pct"], case["vial"])
        p = heat_input_w(case["kv"], g["base_area_cm2"], case["delta_t"])
        t = drying_hours(g["energy_J"], p)
        return {"hours": round(t, 2), "power_w": round(p, 5),
                "verdict": "consistent" if t <= case["claimed_hours"] else "heat_budget_inconsistent"}
    if kind == "chamber_pressure":
        lo, hi = chamber_pressure_band(case["t_ice_c"])
        ok = lo <= case["set_mbar"] <= hi
        return {"band_low": lo, "band_high": hi,
                "verdict": "in_band" if ok else ("choked_no_gain" if case["set_mbar"] < lo else "mass_transfer_limited")}
    if kind == "collapse":
        m = collapse_margin(case["tc_c"], case["t_shelf_c"], case["delta_t"])
        if case.get("edge_delta_t"):
            m["edge_margin_k"] = round(m["margin_k"] - case["edge_delta_t"], 2)
            if m["edge_margin_k"] < 2.0:
                m["verdict"] = "edge_risk"
        return m
    if kind == "fill":
        g = ice_geometry(case["fill_mL"], 2.0, case["vial"])
        ok = g["fill_pct_of_body"] <= BODY_FILL_LIMIT_PCT
        g["verdict"] = "within_body" if ok else "overfill"
        return g
    if kind == "residual_water":
        return {"water_pct": case["water_pct"], "spec_pct": case["spec_pct"],
                "verdict": "pass" if case["water_pct"] <= case["spec_pct"] else "fail"}
    if kind == "secondary_time":
        w = secondary_water(case["w0"], case["weq"], case["k"], case["hours"])
        return {"water_pct": round(w, 3), "spec_pct": case["spec_pct"],
                "verdict": "pass" if w <= case["spec_pct"] else "fail"}
    if kind == "anneal":
        w = anneal_window(case["tg_prime_c"], case["tm_c"])
        in_window = w["tg_prime_c"] < case["hold_c"] < w["tm_c"]
        w["hold_c"] = case["hold_c"]
        w["verdict"] = w["verdict"] if in_window else "outside_window"
        return w
    if kind == "condenser":
        d = driving_force(case["t_ice_c"], case["t_cond_c"])
        d["verdict"] = d["condenser_capacity"]
        return d
    if kind == "batch":
        e = batch_energy(case["n_vials"], case["water_g"])
        e["avg_power_w"] = round(average_power_w(case["n_vials"], case["water_g"], case["hours"]), 1)
        e["verdict"] = "plausible" if e["avg_power_w"] <= case["shelf_power_w"] else "shelf_power_short"
        return e
    raise ValueError(f"unknown case kind: {kind}")


CASES = [
    {"id": "FD-01", "kind": "cycle_time", "fill_mL": 3.0, "solids_pct": 2.0, "vial": "10R",
     "kv": 20, "delta_t": 10, "claimed_hours": 18.0},
    {"id": "FD-02", "kind": "chamber_pressure", "t_ice_c": -35, "set_mbar": 0.05},
    {"id": "FD-03", "kind": "collapse", "tc_c": -30, "t_shelf_c": -23, "delta_t": 10},
    {"id": "FD-04", "kind": "collapse", "tc_c": -30, "t_shelf_c": -23, "delta_t": 10, "edge_delta_t": 3},
    {"id": "FD-05", "kind": "fill", "fill_mL": 5.0, "vial": "2R"},
    {"id": "FD-06", "kind": "residual_water", "water_pct": 4.5, "spec_pct": 3.0},
    {"id": "FD-07", "kind": "secondary_time", "w0": 8.0, "weq": 1.2, "k": 0.2, "hours": 1.0, "spec_pct": 3.0},
    {"id": "FD-08", "kind": "anneal", "tg_prime_c": -32, "tm_c": -13, "hold_c": -40},
    {"id": "FD-09", "kind": "condenser", "t_ice_c": -35, "t_cond_c": -40},
    {"id": "FD-10", "kind": "chamber_pressure", "t_ice_c": -30, "set_mbar": 0.15},
    {"id": "FD-11", "kind": "batch", "n_vials": 1000, "water_g": 2.9694, "hours": 24.0, "shelf_power_w": 3000},
    {"id": "FD-12", "kind": "secondary_time", "w0": 8.0, "weq": 1.2, "k": 0.6, "hours": 5.0, "spec_pct": 3.0},
]

EXPECTED = {
    "FD-01": "heat_budget_inconsistent",
    "FD-02": "choked_no_gain",
    "FD-03": "pass",
    "FD-04": "edge_risk",
    "FD-05": "overfill",
    "FD-06": "fail",
    "FD-07": "fail",
    "FD-08": "outside_window",
    "FD-09": "marginal",
    "FD-10": "in_band",
    "FD-11": "plausible",
    "FD-12": "pass",
}


def selftest():
    checks = []

    def ok(name, cond, detail=""):
        checks.append((name, bool(cond), detail))

    w = water_load(3.0, 2.0)
    ok("water 3 mL/2 % = 2.9694 g", abs(w["water_g"] - 2.9694) < 1e-9, str(w))
    ok("solids 60.6 mg", abs(w["solids_mg"] - 60.6) < 1e-6, str(w["solids_mg"]))
    ok("energy = water x 2834", abs(w["energy_J"] - round(2.9694 * 2834.0, 1)) < 1e-9, str(w["energy_J"]))

    g = ice_geometry(3.0, 2.0, "10R")
    ok("10R base area 3.4636 cm2", abs(g["base_area_cm2"] - 3.4636) < 1e-3, str(g["base_area_cm2"]))
    ok("fill height 8.66 mm", abs(g["fill_height_mm"] - 8.66) < 0.01, str(g["fill_height_mm"]))
    ok("ice thickness > fill height (rho<1)", g["ice_thickness_mm"] > g["fill_height_mm"], str(g))

    p = heat_input_w(30, g["base_area_cm2"], 10)
    ok("Q=Kv*A*dT = 0.1039 W", abs(p - 0.103908) < 1e-5, str(p))
    t = drying_hours(g["energy_J"], p)
    ok("drying 22.5 h at 30/10", abs(t - 22.51) < 0.05, str(t))

    ok("VP(-30)=0.3809", ice_vapor_pressure(-30) == 0.3809)
    ok("VP monotone", all(ice_vapor_pressure(a) < ice_vapor_pressure(b) for a, b in
                          [(-35, -30), (-30, -25), (-25, -20)]))
    ok("VP(-32.5) between neighbours",
       ice_vapor_pressure(-35) < ice_vapor_pressure(-32.5) < ice_vapor_pressure(-30),
       str(ice_vapor_pressure(-32.5)))

    lo, hi = chamber_pressure_band(-30)
    ok("band 0.3/0.6 of P_ice", abs(lo - 0.11427) < 1e-4 and abs(hi - 0.22854) < 1e-4, f"{lo},{hi}")

    d = driving_force(-35, -40)
    ok("dp(-35/-40)=0.0952", abs(d["dp_mbar"] - 0.0952) < 1e-4, str(d))
    ok("condenser marginal at 42.6 %", d["condenser_capacity"] == "marginal", d["condenser_capacity"])

    m = collapse_margin(-30, -23, 10)
    ok("margin = Tc - (T_shelf-dT) = 3", abs(m["margin_k"] - 3.0) < 1e-9, str(m))
    ok("required shelf for margin 2 = -22", abs(required_shelf_temp(-30, 2, 10) - (-22.0)) < 1e-9)

    sw = secondary_water(8.0, 1.2, 0.6, 5.0)
    ok("secondary 8->? at 5 h k=0.6", abs(sw - 1.5386) < 0.001, str(sw))
    ok("secondary t=0 equals w0", abs(secondary_water(8.0, 1.2, 0.5, 0.0) - 8.0) < 1e-12)
    ok("secondary monotone", secondary_water(8.0, 1.2, 0.5, 2) > secondary_water(8.0, 1.2, 0.5, 6))

    ok("Tg falls with water", tg_estimate(62, 1) > tg_estimate(62, 6))
    ok("Tg 6 % water < 25 C storage", tg_estimate(62, 6) < 25.0, str(tg_estimate(62, 6)))

    aw = anneal_window(-32, -13)
    ok("anneal window 19 K", abs(aw["window_k"] - 19.0) < 1e-9, str(aw))

    e = batch_energy(1000, 2.9694)
    ok("batch 2.9694 kg water", abs(e["water_kg"] - 2.9694) < 1e-9, str(e))
    ok("batch 8.416 MJ", abs(e["energy_MJ"] - 8.415) < 0.002, str(e["energy_MJ"]))
    pw = average_power_w(1000, 2.9694, 24.0)
    ok("avg 97.4 W over 24 h", abs(pw - 97.4) < 0.2, str(pw))

    g2 = ice_geometry(3.0, 2.0, "2R")
    g20 = ice_geometry(3.0, 2.0, "20R")
    ok("same fill thicker in 2R", g2["ice_thickness_mm"] > g20["ice_thickness_mm"], f"{g2['ice_thickness_mm']} vs {g20['ice_thickness_mm']}")

    for c in CASES:
        r = evaluate(c)
        ok(f"{c['id']} -> {EXPECTED[c['id']]}", r["verdict"] == EXPECTED[c["id"]], str(r.get("verdict")))

    bad = 0
    for name, passed, detail in checks:
        print(("  ok   " if passed else "  FAIL ") + name + ("" if passed else f"  [{detail}]"))
        bad += 0 if passed else 1
    print(f"\n{len(checks) - bad}/{len(checks)} checks passed")
    return 1 if bad else 0


if __name__ == "__main__":
    import sys
    sys.exit(selftest())
