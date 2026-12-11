"""
core/hydraulics.py
==================
WHAT THIS FILE DOES
  The simple fluid-mechanics formulas (no GUI, no file reading).

  PART 1  Reynolds number, flow regime
  PART 2  Darcy friction factor (and Fanning = Darcy / 4)
  PART 3  head-loss formulas: straight-pipe friction and cone loss coefficient K
  PART 4  loss along the Venturi, and pressure from the (extended) Bernoulli equation
  PART 5  discharge coefficient Cd and velocity coefficient Cv

  Smooth walls are assumed (acrylic / plastic). Everything is in SI units.
"""

import math

from core.geometry import (DIMENSION_KEYS, cone_included_angles_deg, inlet_area, passage_at, sections,
                           throat_area, total_length, dims_at)

GRAVITY = 9.80665          # m/s2
RE_LAMINAR_LIMIT = 2300.0
RE_TURBULENT_LIMIT = 4000.0


# ---- PART 1: Reynolds number and regime ---------------------------------------------
def reynolds_number(density, velocity, hydraulic_diameter, viscosity):
    """Re = rho V Dh / mu   (uses the HYDRAULIC diameter, so it works for all 3 shapes)."""
    return density * velocity * hydraulic_diameter / viscosity


def classify_flow(reynolds):
    """Laminar < 2300, transitional 2300-4000, turbulent > 4000 (approximate limits)."""
    if reynolds < RE_LAMINAR_LIMIT:
        return "Laminar"
    if reynolds <= RE_TURBULENT_LIMIT:
        return "Transitional"
    return "Turbulent"


# ---- PART 2: friction factor --------------------------------------------------------
def laminar_constant(shape, dims):
    """
    C in  f = C / Re  for laminar flow:  circle 64, square 56.9,
    rectangle from the Shah & London polynomial in the aspect ratio (min/max).
    """
    if shape == "circular":
        return 64.0
    if shape == "square":
        width = height = dims["side"]
    else:
        width, height = dims["width"], dims["height"]
    ratio = min(width, height) / max(width, height)
    return 96.0 * (1.0 - 1.3553 * ratio + 1.9467 * ratio ** 2 - 1.7012 * ratio ** 3
                   + 0.9564 * ratio ** 4 - 0.2537 * ratio ** 5)


def turbulent_friction_factor(reynolds):
    """Haaland formula for SMOOTH walls:  1/sqrt(f) = -1.8 log10(6.9/Re)."""
    return (-1.8 * math.log10(6.9 / reynolds)) ** -2


def darcy_friction_factor(reynolds, laminar_c):
    """
    Darcy friction factor f.
      Re < 2300 : f = C/Re
      Re > 4000 : Haaland smooth-wall formula
      between   : straight-line blend (uncertain, flagged to the user)
    """
    if reynolds <= 0:
        raise ValueError("Reynolds number must be positive.")
    if reynolds < RE_LAMINAR_LIMIT:
        return laminar_c / reynolds
    f_laminar_edge = laminar_c / RE_LAMINAR_LIMIT
    f_turbulent_edge = turbulent_friction_factor(RE_TURBULENT_LIMIT)
    if reynolds <= RE_TURBULENT_LIMIT:
        share = (reynolds - RE_LAMINAR_LIMIT) / (RE_TURBULENT_LIMIT - RE_LAMINAR_LIMIT)
        return f_laminar_edge + share * (f_turbulent_edge - f_laminar_edge)
    return turbulent_friction_factor(reynolds)


def fanning_friction_factor(darcy_factor):
    """Fanning friction factor (the skin-friction coefficient Cf) = Darcy / 4."""
    return darcy_factor / 4.0


# ---- PART 3: head-loss formulas -----------------------------------------------------
def velocity_head(velocity):
    """V^2 / (2 g) in metres of fluid."""
    return velocity ** 2 / (2.0 * GRAVITY)


def friction_head_loss(friction_factor, length, hydraulic_diameter, velocity):
    """Darcy-Weisbach:  h_f = f (L/Dh) V^2/(2g)   [straight sections only]."""
    return friction_factor * (length / hydraulic_diameter) * velocity_head(velocity)


def converging_loss_coefficient(included_angle_deg, area_ratio):
    """Crane TP-410 gradual contraction:  K = 0.8 sin(theta/2) (1 - A_small/A_large)   [on throat velocity head]."""
    half = math.radians(included_angle_deg) / 2.0
    return 0.8 * math.sin(half) * (1.0 - area_ratio)


def diverging_loss_coefficient(included_angle_deg, area_ratio):
    """Crane TP-410 gradual enlargement:  K = 2.6 sin(theta/2) (1 - A_small/A_large)^2   [on throat velocity head]."""
    half = math.radians(included_angle_deg) / 2.0
    return 2.6 * math.sin(half) * (1.0 - area_ratio) ** 2


# ---- PART 4: losses and pressure along the Venturi ----------------------------------
def build_loss_sections(geometry, flow_m3s, fluid):
    """
    One dictionary per section with its TOTAL head loss [m of fluid].
      straight sections (inlet, throat, outlet): Darcy friction  f L/Dh V^2/2g
      cones: K x (throat velocity head)   (K already contains the wall friction of the cone)
    """
    angle_conv, angle_div = cone_included_angles_deg(geometry)
    area_ratio = throat_area(geometry) / inlet_area(geometry)
    velocity_throat = flow_m3s / throat_area(geometry)
    result = []
    for name, kind, x_start, x_end in sections(geometry):
        length = x_end - x_start
        k_value, friction = None, None
        if kind == "straight":
            middle = 0.5 * (x_start + x_end)
            area, _perimeter, dh = passage_at(geometry, middle)
            velocity = flow_m3s / area
            reynolds = reynolds_number(fluid.density, velocity, dh, fluid.viscosity)
            friction = darcy_friction_factor(reynolds, laminar_constant(geometry.shape, dims_at(geometry, middle)))
            head_loss = friction_head_loss(friction, length, dh, velocity)
        elif kind == "converging":
            k_value = converging_loss_coefficient(angle_conv, area_ratio)
            head_loss = k_value * velocity_head(velocity_throat)
        else:
            k_value = diverging_loss_coefficient(angle_div, area_ratio)
            head_loss = k_value * velocity_head(velocity_throat)
        result.append({"name": name, "kind": kind, "x_start": x_start, "x_end": x_end,
                       "head_loss_m": head_loss, "K": k_value, "friction_factor": friction})
    return result


def cumulative_head_loss(x, loss_sections):
    """Head loss [m] accumulated from the inlet face up to position x (linear inside each section)."""
    total = 0.0
    for section in loss_sections:
        if x >= section["x_end"]:
            total += section["head_loss_m"]
        elif x > section["x_start"]:
            total += section["head_loss_m"] * (x - section["x_start"]) / (section["x_end"] - section["x_start"])
    return total


def pressure_relative_to_inlet(x, geometry, flow_m3s, density, head_loss):
    """
    Pressure at x MINUS the pressure at the inlet face [Pa] for a horizontal Venturi:
        P(x) - P_in = 1/2 rho (V_in^2 - V(x)^2) - rho g h_loss(x)
    With head_loss = 0 this is the IDEAL Bernoulli result.
    """
    velocity_in = flow_m3s / inlet_area(geometry)
    velocity_x = flow_m3s / passage_at(geometry, x)[0]
    return 0.5 * density * (velocity_in ** 2 - velocity_x ** 2) - density * GRAVITY * head_loss


# ---- PART 5: Cd, Cv, flow from heads ------------------------------------------------
def theoretical_flow_rate(area_inlet, area_throat, density, pressure_difference_pa):
    """
    Ideal Venturi flow rate from the measured pressure difference (inlet - throat):
        Q_theory = A_t * sqrt( 2 dP / (rho (1 - (A_t/A_1)^2)) )
    """
    if pressure_difference_pa <= 0:
        return None
    beta4 = (area_throat / area_inlet) ** 2          # = (d/D)^4 for a circle
    return area_throat * math.sqrt(2.0 * pressure_difference_pa / (density * (1.0 - beta4)))


def predict_flow_from_heads(area_inlet, area_throat, head_inlet_m, head_throat_m, discharge_coefficient):
    """
    The real-lab use of a Venturi: read two piezometer heads, get the flow rate
        Q = Cd * A_t * sqrt( 2 g (h1 - h_t) / (1 - (A_t/A_1)^2) )
    """
    delta_head = head_inlet_m - head_throat_m
    if delta_head <= 0:
        return None
    beta4 = (area_throat / area_inlet) ** 2
    return discharge_coefficient * area_throat * math.sqrt(2.0 * GRAVITY * delta_head / (1.0 - beta4))
