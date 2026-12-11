"""
reports/formatting.py
=====================
WHAT THIS FILE DOES
  Turns the result dictionary into display text with units. The Results tab, the CSV export and the
  PDF report all use these functions, so every number and unit is written in ONE place only.
"""


def fmt(value, digits=3):
    """Format a number, None, bool or text for display."""
    if value is None:
        return "-"
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "YES" if value else "no"
    if abs(value) >= 1e6 or (0 < abs(value) < 1e-3):
        return format(value, "." + str(digits) + "e")
    return format(value, "." + str(digits) + "f")


def dims_text(dims):
    """{'width': 0.03133, 'height': 0.01567} -> '31.33 x 15.67 mm'   |   {'diameter': 0.025} -> 'dia 25.00 mm'"""
    if "diameter" in dims:
        return "dia " + format(dims["diameter"] * 1000, ".2f") + " mm"
    if "side" in dims:
        return format(dims["side"] * 1000, ".2f") + " x " + format(dims["side"] * 1000, ".2f") + " mm"
    return format(dims["width"] * 1000, ".2f") + " x " + format(dims["height"] * 1000, ".2f") + " mm"


def input_rows(result):
    """(label, value, unit) rows: geometry, fluid and operating conditions."""
    geo, fluid, s = result["geometry"], result["fluid"], result["summary"]
    lengths = geo["lengths_m"]
    return [
        ("Cross-section", geo["label"], ""),
        ("Inlet / outlet size", dims_text(geo["inlet_dims_m"]), ""),
        ("Throat size", dims_text(geo["throat_dims_m"]), ""),
        ("Inlet area", fmt(geo["inlet_area_m2"] * 1e6, 2), "mm2"),
        ("Throat area", fmt(geo["throat_area_m2"] * 1e6, 2), "mm2"),
        ("Hydraulic diameter inlet / throat", fmt(s["dh_inlet_m"] * 1000, 2) + " / " + fmt(s["dh_throat_m"] * 1000, 2), "mm"),
        ("Section lengths (in/conv/throat/div/out)", " / ".join(format(lengths[k] * 1000, ".2f") for k in
                                                              ("inlet", "converging", "throat", "diverging", "outlet")), "mm"),
        ("Cone included angles (conv / div)", fmt(geo["angle_converging_deg"], 1) + " / " + fmt(geo["angle_diverging_deg"], 1), "deg"),
        ("Fluid", fluid["name"], ""),
        ("Temperature", fmt(fluid["temperature_c"], 1), "deg C"),
        ("Density", fmt(fluid["density"], 4), "kg/m3"),
        ("Dynamic viscosity", fmt(fluid["viscosity"], 4), "Pa.s"),
        ("Flow rate", fmt(s["flow_lpm"], 3) + "  (" + fmt(s["flow_m3s"], 3) + " m3/s)", "L/min"),
        ("Inlet pressure", fmt(s["inlet_pressure_gauge_pa"] / 1000, 3) + (" (auto)" if result["auto_inlet_pressure"] else " (manual)"), "kPa gauge"),
    ]


def key_rows(result):
    """(quantity, value, unit) rows for the main results."""
    s = result["summary"]
    kpa = lambda pa: fmt(pa / 1000.0, 3)
    rows = [
        ("Volume flow rate Q", fmt(s["flow_lpm"], 3), "L/min"),
        ("Mass flow rate", fmt(s["mass_flow_kg_s"] * 1000, 2), "g/s"),
        ("Theoretical flow rate (from measured dP)", fmt(s["q_theoretical_lpm"], 3), "L/min"),
        ("Coefficient of discharge Cd", fmt(s["cd"], 3), "-"),
        ("Coefficient of velocity Cv", fmt(s["cv"], 3), "-"),
        ("Inlet velocity", fmt(s["inlet_velocity_m_s"], 3), "m/s"),
        ("Throat velocity", fmt(s["throat_velocity_m_s"], 3), "m/s"),
        ("Velocity ratio throat / inlet", fmt(s["velocity_ratio"], 2), "-"),
        ("Pressure drop inlet to throat - ideal", kpa(s["delta_p_inlet_throat_ideal_pa"]), "kPa"),
        ("Pressure drop inlet to throat - actual", kpa(s["delta_p_inlet_throat_actual_pa"]), "kPa"),
        ("Pressure recovery (actual / ideal)", fmt(s["recovery_percent"], 0), "%"),
        ("Loss coefficient K converging cone", fmt(s["k_converging"], 3), "-"),
        ("Loss coefficient K diverging cone", fmt(s["k_diverging"], 3), "-"),
        ("Overall loss coefficient K (throat velocity head)", fmt(s["k_total"], 3), "-"),
        ("Total head loss", fmt(s["total_head_loss_m"] * 1000, 2), "mm of fluid"),
        ("Reynolds number inlet", fmt(s["reynolds_inlet"], 0) + "  (" + s["regime_inlet"] + ")", "-"),
        ("Reynolds number throat", fmt(s["reynolds_throat"], 0) + "  (" + s["regime_throat"] + ")", "-"),
        ("Darcy friction factor f (throat)", fmt(s["darcy_throat"], 4), "-"),
        ("Fanning friction coefficient Cf = f/4 (throat)", fmt(s["fanning_throat"], 4), "-"),
        ("Diameter ratio beta (equivalent)", fmt(s["beta"], 3), "-"),
        ("Cavitation risk", fmt(s["cavitation_risk"]), ""),
    ]
    if "mach_throat" in s:
        rows.append(("Throat Mach number", fmt(s["mach_throat"], 3), "-"))
    return rows


# (header, key, scale, digits): SI value * scale = displayed value; scale None = text
TAP_COLUMNS = [
    ("Tap", "name", None, 0), ("Location", "description", None, 0),
    ("x [mm]", "x_m", 1000.0, 1), ("Area [mm2]", "area_m2", 1e6, 2), ("Dh [mm]", "hydraulic_diameter_m", 1000.0, 2),
    ("V [m/s]", "velocity_m_s", 1.0, 3), ("Re [-]", "reynolds", 1.0, 0), ("Regime", "flow_regime", None, 0),
    ("Darcy f [-]", "darcy_friction", 1.0, 4), ("Fanning Cf [-]", "fanning_friction", 1.0, 4),
    ("P ideal [kPa g]", "pressure_ideal_gauge_pa", 0.001, 3), ("P actual [kPa g]", "pressure_gauge_pa", 0.001, 3),
    ("Head ideal [mm]", "head_ideal_m", 1000.0, 1), ("Head actual [mm]", "head_m", 1000.0, 1),
    ("Bernoulli error [kPa]", "bernoulli_difference_pa", 0.001, 3), ("Piezometer", "piezometer_note", None, 0),
]


def tap_table(result):
    """(headers, rows) with every cell already formatted as text."""
    headers = [c[0] for c in TAP_COLUMNS]
    rows = []
    for tap in result["taps"]:
        row = []
        for _header, key, scale, digits in TAP_COLUMNS:
            value = tap[key]
            row.append(str(value) if scale is None else fmt(value * scale, digits))
        rows.append(row)
    return headers, rows
