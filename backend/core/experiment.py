"""
core/experiment.py
==================
WHAT THIS FILE DOES
  Runs ONE virtual experiment and returns a plain dictionary (easy to show, export, plot).

  PART 1  ExperimentInputs (what the user chooses)
  PART 2  solve_state(): velocity, Re, friction and pressure at every tap
  PART 3  run_experiment(): adds Cd, Cv, mass flow, loss coefficients, piezometer columns
  PART 4  Bernoulli validity checks
  PART 5  plain-language explanation ("story") and warnings
  PART 6  recommended flow range for the slider
"""

import math
from dataclasses import dataclass, field
from datetime import datetime
from typing import List

import numpy as np

from core import validation
from core.fluids import get_fluid_properties
from core.geometry import (DIMENSION_KEYS, VenturiGeometry, cone_included_angles_deg, extent_at,
                           hydraulic_diameter, inlet_area, sections, throat_area, total_length, dims_at, passage_at)
from core.hydraulics import (GRAVITY, build_loss_sections, classify_flow, cumulative_head_loss,
                             darcy_friction_factor, fanning_friction_factor, laminar_constant,
                             pressure_relative_to_inlet, reynolds_number, theoretical_flow_rate, velocity_head)

ATMOSPHERIC_PRESSURE_PA = 101325.0
PROFILE_POINTS = 150
AUTO_MIN_HEAD_M = 0.020          # auto inlet pressure: lowest piezometer column = 20 mm of liquid
AUTO_MIN_GAUGE_GAS_PA = 100.0    # ... or 100 Pa for gases
DESIGN_HEAD_DIFFERENCE_M = 0.280  # largest inlet-to-lowest column difference that fits the 300 mm tube
MACH_LIMIT = 0.3


# ---- PART 1: inputs -----------------------------------------------------------------
@dataclass
class ExperimentInputs:
    geometry: VenturiGeometry
    fluid_name: str
    temperature_c: float
    flow_m3s: float
    taps: List[dict] = field(default_factory=list)     # [{"name", "description", "x_m"}, ...]
    auto_inlet_pressure: bool = True                    # True: choose P_in so the lowest column is ~20 mm
    inlet_gauge_pa: float = 0.0                         # used when auto_inlet_pressure is False
    atmospheric_pa: float = ATMOSPHERIC_PRESSURE_PA


# ---- PART 2: state at the taps ------------------------------------------------------
def solve_state(geometry, fluid, flow_m3s, positions):
    """
    For every position x in 'positions' return a dictionary with area, Dh, velocity, Re, friction
    factors, cumulative head loss and the pressure RELATIVE to the inlet pressure (ideal and actual).
    """
    loss_sections = build_loss_sections(geometry, flow_m3s, fluid)
    rows = []
    for x in positions:
        area, _perimeter, dh = passage_at(geometry, x)
        velocity = flow_m3s / area
        reynolds = reynolds_number(fluid.density, velocity, dh, fluid.viscosity)
        darcy = darcy_friction_factor(reynolds, laminar_constant(geometry.shape, dims_at(geometry, x)))
        loss = cumulative_head_loss(x, loss_sections)
        rows.append({
            "x_m": x, "area_m2": area, "hydraulic_diameter_m": dh, "velocity_m_s": velocity,
            "reynolds": reynolds, "flow_regime": classify_flow(reynolds),
            "darcy_friction": darcy, "fanning_friction": fanning_friction_factor(darcy),
            "head_loss_m": loss,
            "p_ideal_rel_pa": pressure_relative_to_inlet(x, geometry, flow_m3s, fluid.density, 0.0),
            "p_actual_rel_pa": pressure_relative_to_inlet(x, geometry, flow_m3s, fluid.density, loss),
        })
    return rows, loss_sections


def _inlet_gauge_pressure(inputs, fluid, tap_rows):
    """Auto mode: choose the inlet gauge pressure so that the LOWEST tap sits at a small positive pressure."""
    if not inputs.auto_inlet_pressure:
        return inputs.inlet_gauge_pa
    target = AUTO_MIN_HEAD_M * fluid.density * GRAVITY if fluid.is_liquid else AUTO_MIN_GAUGE_GAS_PA
    return target - min(row["p_actual_rel_pa"] for row in tap_rows)


# ---- PART 3: run one experiment ------------------------------------------------------
def run_experiment(inputs, fluids_db):
    """Validate, solve, and package everything the GUI / report needs."""
    g = inputs.geometry
    validation.validate_geometry(g, DIMENSION_KEYS)
    validation.validate_flow_rate(inputs.flow_m3s)
    validation.validate_temperature(inputs.temperature_c)
    validation.validate_taps(inputs.taps, total_length(g))
    q = inputs.flow_m3s
    atm = inputs.atmospheric_pa

    # two passes: gas density depends on the inlet absolute pressure (liquids need only one pass)
    inlet_abs_guess = atm
    for _ in range(2):
        fluid = get_fluid_properties(fluids_db, inputs.fluid_name, inputs.temperature_c, inlet_abs_guess)
        tap_rows, loss_sections = solve_state(g, fluid, q, [tap["x_m"] for tap in inputs.taps])
        inlet_gauge = _inlet_gauge_pressure(inputs, fluid, tap_rows)
        inlet_abs_guess = inlet_gauge + atm
        validation.validate_absolute_pressure(inlet_abs_guess)
    rho = fluid.density
    rho_g = rho * GRAVITY

    # ---- profile along the whole Venturi (for colours, streamlines and graphs) ----
    xs = [float(x) for x in np.linspace(0.0, total_length(g), PROFILE_POINTS)]
    profile_rows, _ = solve_state(g, fluid, q, xs)
    profile = {
        "x_m": xs,
        "area_m2": [r["area_m2"] for r in profile_rows],
        "velocity_m_s": [r["velocity_m_s"] for r in profile_rows],
        "reynolds": [r["reynolds"] for r in profile_rows],
        "pressure_ideal_gauge_pa": [inlet_gauge + r["p_ideal_rel_pa"] for r in profile_rows],
        "pressure_gauge_pa": [inlet_gauge + r["p_actual_rel_pa"] for r in profile_rows],
        "extent_side_m": [extent_at(g, x, "side") for x in xs],
        "extent_top_m": [extent_at(g, x, "top") for x in xs],
    }

    # ---- taps ----
    taps_out = []
    for tap, row in zip(inputs.taps, tap_rows):
        gauge = inlet_gauge + row["p_actual_rel_pa"]
        gauge_ideal = inlet_gauge + row["p_ideal_rel_pa"]
        head, head_ideal = gauge / rho_g, gauge_ideal / rho_g
        column, note = None, "OK"
        if not fluid.is_liquid:
            note = "Gas: no liquid column (use a manometer)"
        elif gauge <= 0:
            column, note = None, "Sub-atmospheric: no positive column"
        elif head > g.tube_length:
            column, note = g.tube_length, "Column exceeds the tube"
        else:
            column = head
        taps_out.append({
            "name": tap["name"], "description": tap.get("description", ""), "x_m": tap["x_m"],
            "area_m2": row["area_m2"], "hydraulic_diameter_m": row["hydraulic_diameter_m"],
            "velocity_m_s": row["velocity_m_s"], "reynolds": row["reynolds"], "flow_regime": row["flow_regime"],
            "darcy_friction": row["darcy_friction"], "fanning_friction": row["fanning_friction"],
            "pressure_ideal_gauge_pa": gauge_ideal, "pressure_gauge_pa": gauge, "pressure_abs_pa": gauge + atm,
            "head_ideal_m": head_ideal, "head_m": head, "piezometer_column_m": column, "piezometer_note": note,
            "head_loss_m": row["head_loss_m"], "bernoulli_difference_pa": gauge_ideal - gauge,
        })

    # ---- key quantities ----
    first = taps_out[0]
    throat_tap = min(taps_out, key=lambda t: t["area_m2"])
    last = taps_out[-1]
    a1, at = inlet_area(g), throat_area(g)
    beta = math.sqrt(at / a1)      # = throat diameter / inlet diameter for a circle (equivalent ratio otherwise)
    v_in, v_throat = q / a1, q / at
    angle_conv, angle_div = cone_included_angles_deg(g)

    delta_p_actual = first["pressure_gauge_pa"] - throat_tap["pressure_gauge_pa"]
    delta_p_ideal = first["pressure_ideal_gauge_pa"] - throat_tap["pressure_ideal_gauge_pa"]
    q_theory = theoretical_flow_rate(first["area_m2"], throat_tap["area_m2"], rho, delta_p_actual)
    cd = q / q_theory if q_theory else None
    # For a Venturi the jet fills the throat (contraction coefficient Cc = 1) so Cv = Cd.
    cv = cd

    k_sections = {s["name"]: s["K"] for s in loss_sections if s["K"] is not None}
    total_loss_m = cumulative_head_loss(total_length(g), loss_sections)
    k_total = total_loss_m / velocity_head(v_throat)
    loss_to_throat_m = throat_tap["head_loss_m"] - first["head_loss_m"]
    recovery_actual = last["pressure_gauge_pa"] - throat_tap["pressure_gauge_pa"]
    recovery_ideal = last["pressure_ideal_gauge_pa"] - throat_tap["pressure_ideal_gauge_pa"]
    min_abs = min(inlet_gauge + atm + r["p_actual_rel_pa"] for r in profile_rows)

    summary = {
        "flow_m3s": q, "flow_lpm": q * 60000.0, "mass_flow_kg_s": rho * q,
        "inlet_velocity_m_s": v_in, "throat_velocity_m_s": v_throat, "outlet_velocity_m_s": v_in,
        "velocity_ratio": v_throat / v_in, "beta": beta, "area_ratio": at / a1,
        "inlet_pressure_gauge_pa": inlet_gauge, "throat_pressure_gauge_pa": throat_tap["pressure_gauge_pa"],
        "outlet_pressure_gauge_pa": last["pressure_gauge_pa"],
        "delta_p_inlet_throat_actual_pa": delta_p_actual, "delta_p_inlet_throat_ideal_pa": delta_p_ideal,
        "head_difference_actual_m": delta_p_actual / rho_g,
        "q_theoretical_m3s": q_theory, "q_theoretical_lpm": None if q_theory is None else q_theory * 60000.0,
        "cd": cd, "cv": cv,
        "k_converging": k_sections.get("Converging"), "k_diverging": k_sections.get("Diverging"),
        "k_total": k_total, "total_head_loss_m": total_loss_m, "loss_to_throat_m": loss_to_throat_m,
        "pressure_recovery_actual_pa": recovery_actual, "pressure_recovery_ideal_pa": recovery_ideal,
        "recovery_percent": 100.0 * recovery_actual / recovery_ideal if recovery_ideal > 0 else None,
        "reynolds_inlet": first["reynolds"], "reynolds_throat": throat_tap["reynolds"],
        "regime_inlet": first["flow_regime"], "regime_throat": throat_tap["flow_regime"],
        "darcy_throat": throat_tap["darcy_friction"], "fanning_throat": throat_tap["fanning_friction"],
        "dh_inlet_m": hydraulic_diameter(g.shape, g.inlet_dims), "dh_throat_m": hydraulic_diameter(g.shape, g.throat_dims),
        "min_absolute_pressure_pa": min_abs,
        "cavitation_risk": bool(fluid.vapor_pressure > 0 and min_abs <= fluid.vapor_pressure),
    }
    if not fluid.is_liquid:
        summary["mach_throat"] = v_throat / math.sqrt(fluid.gamma * fluid.gas_constant * (inputs.temperature_c + 273.15))

    geometry_info = {
        "shape": g.shape, "label": g.label, "wall_m": g.wall_thickness, "tube_length_m": g.tube_length,
        "inlet_dims_m": g.inlet_dims, "throat_dims_m": g.throat_dims, "total_length_m": total_length(g),
        "inlet_area_m2": a1, "throat_area_m2": at,
        "angle_converging_deg": angle_conv, "angle_diverging_deg": angle_div,
        "sections": [{"name": n, "kind": k, "x_start_m": a, "x_end_m": b} for n, k, a, b in sections(g)],
        "lengths_m": {"inlet": g.inlet_length, "converging": g.converging_length, "throat": g.throat_length,
                      "diverging": g.diverging_length, "outlet": g.outlet_length},
    }
    fluid_info = {"name": fluid.name, "temperature_c": fluid.temperature_c, "density": rho,
                  "viscosity": fluid.viscosity, "vapor_pressure_pa": fluid.vapor_pressure,
                  "is_liquid": fluid.is_liquid, "source": fluid.source}

    result = {"run_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "geometry": geometry_info,
              "fluid": fluid_info, "summary": summary, "taps": taps_out, "profile": profile,
              "loss_sections": [{"name": s["name"], "head_loss_m": s["head_loss_m"], "K": s["K"]} for s in loss_sections],
              "auto_inlet_pressure": inputs.auto_inlet_pressure}
    result["bernoulli"] = bernoulli_validity(result)
    result["warnings"] = build_warnings(result)
    result["story"] = build_story(result)
    return result


# ---- PART 4: validity of Bernoulli's equation ---------------------------------------
def bernoulli_validity(result):
    """
    Simple checks for 'is Bernoulli's equation valid here?'. Each check gives
    (name, status, detail) where status is 'OK', 'CAUTION' or 'NOT VALID'.
    """
    s, fluid, taps = result["summary"], result["fluid"], result["taps"]
    checks = []

    # 1. incompressible
    if fluid["is_liquid"]:
        checks.append(("Incompressible fluid", "OK", "A liquid: density is constant."))
    else:
        profile = result["profile"]
        p_abs_in = s["inlet_pressure_gauge_pa"] + ATMOSPHERIC_PRESSURE_PA
        change = (max(profile["pressure_gauge_pa"]) - min(profile["pressure_gauge_pa"])) / p_abs_in
        mach = s["mach_throat"]
        status = "OK" if (change < 0.05 and mach < 0.2) else ("CAUTION" if (change < 0.10 and mach < MACH_LIMIT) else "NOT VALID")
        checks.append(("Incompressible fluid", status, "Pressure change " + format(change * 100, ".1f")
                       + " % of inlet, throat Mach " + format(mach, ".2f") + " (limits ~10 % and 0.3)."))

    # 2. friction small from inlet tap to throat tap
    ideal_head_change = (s["throat_velocity_m_s"] ** 2 - s["inlet_velocity_m_s"] ** 2) / (2 * GRAVITY)
    share = s["loss_to_throat_m"] / ideal_head_change if ideal_head_change > 0 else 0.0
    status = "OK" if share < 0.05 else ("CAUTION" if share < 0.15 else "NOT VALID")
    checks.append(("Negligible losses, inlet to throat", status,
                   "Losses are " + format(share * 100, ".1f") + " % of the velocity-head change (OK below 5 %)."))

    # 3. whole Venturi including the diverging cone
    share_all = s["total_head_loss_m"] / velocity_head(s["throat_velocity_m_s"])
    status = "OK" if share_all < 0.05 else ("CAUTION" if share_all < 0.15 else "NOT VALID")
    checks.append(("Negligible losses, whole Venturi", status,
                   "Total loss = " + format(share_all * 100, ".0f") + " % of the throat velocity head. "
                   "Use Bernoulli WITH a head-loss term after the throat."))

    # 4. Reynolds number
    re_t = s["reynolds_throat"]
    status = "OK" if re_t > 10000 else ("CAUTION" if re_t > 4000 else "NOT VALID")
    checks.append(("High Reynolds number at the throat", status,
                   "Re = " + format(re_t, ".0f") + " (" + s["regime_throat"] + "). Viscous effects matter at low Re."))

    # 5. no cavitation / positive absolute pressure
    if s["cavitation_risk"] or s["min_absolute_pressure_pa"] <= 0:
        checks.append(("No cavitation", "NOT VALID", "Absolute pressure falls to the vapour pressure."))
    else:
        checks.append(("No cavitation", "OK", "Lowest absolute pressure "
                       + format(s["min_absolute_pressure_pa"] / 1000, ".1f") + " kPa."))
    return checks


# ---- PART 5: warnings and the plain-language story ----------------------------------
def build_warnings(result):
    s, fluid, geo = result["summary"], result["fluid"], result["geometry"]
    warnings = []
    if "Transitional" in (s["regime_inlet"], s["regime_throat"]):
        warnings.append("Transitional Reynolds number: the friction factor is an uncertain blend of laminar and turbulent values.")
    if s["regime_throat"] == "Laminar" or s["reynolds_throat"] < 4000:
        warnings.append("Low Reynolds number at the throat: the cone loss coefficients K are turbulent-flow "
                        "correlations, so the real losses are probably larger than predicted.")
    if geo["shape"] == "rectangular":
        warnings.append("Rectangular throat height is only "
                        + format(geo["throat_dims_m"]["height"] * 1000, ".2f")
                        + " mm (smaller than the 3 mm tap holes): please confirm this dimension in SolidWorks.")
    if geo["shape"] != "circular":
        warnings.append("Non-circular passage: Re limits, friction and K values are approximate (hydraulic diameter used).")
    if s["cavitation_risk"]:
        warnings.append("CAVITATION RISK: lowest absolute pressure is at or below the vapour pressure.")
    if fluid["is_liquid"]:
        if any(t["pressure_gauge_pa"] <= 0 for t in result["taps"]):
            warnings.append("Some taps are sub-atmospheric: an open piezometer would draw air in.")
        if any(t["head_m"] > geo["tube_length_m"] for t in result["taps"]):
            warnings.append("Some columns exceed the " + format(geo["tube_length_m"] * 1000, ".0f")
                            + " mm tube: reduce the inlet pressure or the flow rate.")
    else:
        warnings.append("Gas: liquid piezometer columns do not apply; pressures are given in kPa.")
    if geo["angle_diverging_deg"] > 15:
        warnings.append("Diverging cone included angle is " + format(geo["angle_diverging_deg"], ".0f")
                        + " deg (> about 15 deg): flow separation is likely, so real pressure recovery will be poorer.")
    return warnings


def build_story(result):
    """Short plain-language sentences that explain what is happening (shown in the GUI)."""
    s, fluid, geo = result["summary"], result["fluid"], result["geometry"]
    name = fluid["name"].lower()
    story = [
        "1. Continuity: " + name + " flows at " + format(s["flow_lpm"], ".2f") + " L/min (" + format(s["mass_flow_kg_s"] * 1000, ".1f")
        + " g/s). It enters the " + geo["label"].lower() + " inlet at " + format(s["inlet_velocity_m_s"], ".3f") + " m/s ("
        + s["regime_inlet"].lower() + ", Re " + format(s["reynolds_inlet"], ".0f") + ").",
        "2. The passage narrows to the throat (area ratio " + format(s["area_ratio"], ".3f") + "), so the same flow must speed up to "
        + format(s["throat_velocity_m_s"], ".2f") + " m/s - " + format(s["velocity_ratio"], ".1f") + " times faster (V = Q/A).",
        "3. Bernoulli: faster flow means lower pressure. Pressure falls by " + format(s["delta_p_inlet_throat_actual_pa"] / 1000, ".3f")
        + " kPa from P1 to the throat tap, i.e. the piezometer columns differ by "
        + format(s["head_difference_actual_m"] * 1000, ".0f") + " mm.",
        "4. In the diverging cone the flow slows down again and pressure rises, but friction and eddies waste energy: only "
        + ("-" if s["recovery_percent"] is None else format(s["recovery_percent"], ".0f")) + " % of the ideal pressure is recovered "
        "(total loss coefficient K = " + format(s["k_total"], ".2f") + " based on the throat velocity head).",
    ]
    if s["cd"] is not None:
        story.append("5. Comparing the real flow with the ideal flow predicted from the pressure drop gives Cd = " + format(s["cd"], ".3f")
                     + " (Cv is the same for a Venturi).")
    return story


# ---- PART 6: slider range -------------------------------------------------------------
def recommended_flow_range(geometry, fluid_name, temperature_c, fluids_db, taps):
    """
    Largest useful flow rate for the slider.
      liquids: the flow at which the inlet column is 280 mm above the lowest column (fits a 300 mm tube)
      air:     the flow at which the throat Mach number is 0.3
    Returns (q_min, q_max) in m3/s (q_min = q_max / 100).
    """
    positions = [tap["x_m"] for tap in taps]
    fluid = get_fluid_properties(fluids_db, fluid_name, temperature_c, ATMOSPHERIC_PRESSURE_PA)
    if not fluid.is_liquid:
        speed_of_sound = math.sqrt(fluid.gamma * fluid.gas_constant * (temperature_c + 273.15))
        q_max = MACH_LIMIT * speed_of_sound * throat_area(geometry)
        return q_max / 100.0, q_max

    def head_spread(q):
        rows, _ = solve_state(geometry, fluid, q, positions)
        pressures = [row["p_actual_rel_pa"] for row in rows]
        return (max(pressures) - min(pressures)) / (fluid.density * GRAVITY)

    low, high = 1e-9, 1e-2
    for _ in range(60):                       # bisection: head spread grows with Q
        middle = math.sqrt(low * high)
        if head_spread(middle) < DESIGN_HEAD_DIFFERENCE_M:
            low = middle
        else:
            high = middle
    return low / 100.0, low
