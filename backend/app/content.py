"""
app/content.py
==============
Plain-language explanations and the formula list. ONE source of truth: used by the website
(Results, Theory pages) and by the PDF report.
"""

# label (exactly as written by reports.formatting.key_rows) -> explanation
RESULT_EXPLANATIONS = {
    "Volume flow rate Q": "Volume of fluid passing through the meter per unit time (the value you set). 1 L/min = 1.667e-5 m3/s.",
    "Mass flow rate": "Mass of fluid passing per unit time: m = rho Q.",
    "Theoretical flow rate (from measured dP)": "Ideal flow rate a Venturi would read from the inlet-to-throat pressure drop: Q_th = At sqrt(2 dP / (rho (1 - (At/A1)^2))).",
    "Coefficient of discharge Cd": "Real flow divided by ideal flow, Cd = Q / Q_th. Below 1 because friction and cone losses make the pressure drop larger than the ideal one.",
    "Coefficient of velocity Cv": "Real throat velocity divided by ideal throat velocity. A Venturi jet fills the throat (contraction coefficient = 1), so Cv = Cd.",
    "Inlet velocity": "Mean velocity at the inlet, V1 = Q / A1 (continuity).",
    "Throat velocity": "Mean velocity at the throat, Vt = Q / At. The smallest area gives the highest velocity.",
    "Velocity ratio throat / inlet": "Equal to the area ratio A1 / At by continuity.",
    "Pressure drop inlet to throat - ideal": "Bernoulli with no losses: 1/2 rho (Vt^2 - V1^2).",
    "Pressure drop inlet to throat - actual": "Pressure difference between the inlet tap and the throat tap after friction and cone losses are included.",
    "Pressure recovery (actual / ideal)": "How much of the pressure lost at the throat comes back in the diverging cone, compared with the ideal case. 100 % would mean no losses.",
    "Loss coefficient K converging cone": "Crane TP-410 gradual contraction: K = 0.8 sin(theta/2)(1 - At/A1), applied to the throat velocity head.",
    "Loss coefficient K diverging cone": "Crane TP-410 gradual enlargement: K = 2.6 sin(theta/2)(1 - At/A1)^2, applied to the throat velocity head.",
    "Overall loss coefficient K (throat velocity head)": "Total head loss of the whole Venturi divided by the throat velocity head Vt^2/2g.",
    "Total head loss": "Energy lost between inlet and outlet, in metres (here millimetres) of the flowing fluid.",
    "Reynolds number inlet": "Re = rho V Dh / mu at the inlet. Below 2300 laminar, 2300-4000 transitional, above 4000 turbulent.",
    "Reynolds number throat": "Re at the throat, using the throat hydraulic diameter.",
    "Darcy friction factor f (throat)": "Darcy-Weisbach friction factor: laminar f = C/Re, turbulent Haaland smooth-wall formula, linear blend in the transitional range.",
    "Fanning friction coefficient Cf = f/4 (throat)": "Skin-friction coefficient (Fanning), one quarter of the Darcy factor.",
    "Diameter ratio beta (equivalent)": "sqrt(At/A1). For the circular module this is exactly d/D; for the other shapes it is the equivalent ratio.",
    "Cavitation risk": "YES when the lowest absolute pressure falls to the vapour pressure of the liquid; bubbles would then form.",
    "Throat Mach number": "Throat velocity divided by the speed of sound (air only). Keep below 0.3 for the incompressible assumption.",
}

TAP_EXPLANATIONS = {
    "Tap": "Piezometer tapping point name (P1 at the inlet to P7 on the outlet straight).",
    "Location": "Where the tap sits along the Venturi.",
    "x [mm]": "Distance of the tap hole centre from the inlet face.",
    "Area [mm2]": "Flow cross-section area at the tap.",
    "Dh [mm]": "Hydraulic diameter 4A/P at the tap.",
    "V [m/s]": "Mean velocity V = Q/A.",
    "Re [-]": "Reynolds number based on the hydraulic diameter.",
    "Regime": "Laminar, transitional or turbulent from the Reynolds number.",
    "Darcy f [-]": "Darcy friction factor at the tap.",
    "Fanning Cf [-]": "Fanning friction coefficient = f/4.",
    "P ideal [kPa g]": "Gauge pressure from Bernoulli without losses.",
    "P actual [kPa g]": "Gauge pressure including friction and cone losses.",
    "Head ideal [mm]": "Ideal pressure expressed as a column of the fluid (P / rho g).",
    "Head actual [mm]": "Actual piezometer column height (P / rho g).",
    "Bernoulli error [kPa]": "Ideal minus actual pressure: the pressure that Bernoulli without a loss term would over-predict.",
    "Piezometer": "Whether the column is visible on the 300 mm tube (sub-atmospheric or overflow cases are flagged).",
}

FORMULAS = [
    ("Area and perimeter", "Circle: A = pi D^2/4, P = pi D.  Rectangle: A = w h, P = 2(w+h).  Square: A = s^2, P = 4s."),
    ("Hydraulic diameter", "Dh = 4A / P"),
    ("Continuity", "V = Q / A"),
    ("Mass flow rate", "m = rho Q"),
    ("Reynolds number", "Re = rho V Dh / mu   (laminar < 2300, transitional 2300-4000, turbulent > 4000)"),
    ("Darcy friction factor", "Laminar: f = C / Re (C = 64 circle, 56.9 square, Shah & London polynomial for rectangles). Turbulent (Haaland, smooth): 1/sqrt(f) = -1.8 log10(6.9 / Re). Transitional: linear blend."),
    ("Fanning friction coefficient", "Cf = f / 4"),
    ("Ideal pressure (Bernoulli)", "P - P1 = 1/2 rho (V1^2 - V^2)"),
    ("Actual pressure", "P - P1 = 1/2 rho (V1^2 - V^2) - rho g h_loss"),
    ("Straight-section loss", "h_f = f (L / Dh) V^2 / 2g"),
    ("Cone loss coefficients (Crane TP-410)", "K_conv = 0.8 sin(theta/2)(1 - At/A1);  K_div = 2.6 sin(theta/2)(1 - At/A1)^2;  loss = K Vt^2 / 2g"),
    ("Overall loss coefficient", "K = total head loss / (Vt^2 / 2g)"),
    ("Theoretical flow rate", "Q_th = At sqrt( 2 dP / (rho (1 - (At/A1)^2)) ),  dP = P1 - P_throat (actual)"),
    ("Coefficient of discharge", "Cd = Q / Q_th"),
    ("Coefficient of velocity", "Cv = V_actual / V_theory; the jet fills the throat (Cc = 1) so Cv = Cd"),
    ("Flow from two piezometer heads", "Q = Cd At sqrt( 2 g (h1 - h4) / (1 - (At/A1)^2) )"),
    ("Piezometer head", "h = P_gauge / (rho g)"),
    ("Gas density", "rho = P_abs / (R T)  (ideal gas), Mach = Vt / sqrt(gamma R T)"),
]

LIMITS = [
    "One-dimensional average-velocity model with smooth walls and a horizontal apparatus.",
    "Crane K values are textbook turbulent-flow correlations; the program warns at low Reynolds number.",
    "Non-circular passages use the hydraulic diameter, so Reynolds limits, friction and K values are approximate.",
    "The rectangular throat is only 0.67 mm high (smaller than the 3 mm tap holes); confirm that dimension.",
    "Fluid properties come from tables in config/fluids.json and are never extrapolated outside the table range.",
    "All results are mathematical predictions, not physical measurements.",
]

NOTICE = "Mathematical model prediction - NOT a physical measurement."
