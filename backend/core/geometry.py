"""
core/geometry.py
================
WHAT THIS FILE DOES
  All geometry maths (no fluids, no GUI). Units: metres and square metres.

  PART 1  area, wetted perimeter and hydraulic diameter of the 3 cross-sections
  PART 2  the VenturiGeometry container (what the solver needs to know)
  PART 3  where each section starts and ends along the flow axis
  PART 4  passage size at any position x (cones change linearly with x)
  PART 5  cone angles (14 deg converging, 21 deg diverging are CHECKED, not assumed)
"""

import math
from dataclasses import dataclass

SHAPES = ("circular", "rectangular", "square")
DIMENSION_KEYS = {"circular": ["diameter"], "rectangular": ["width", "height"], "square": ["side"]}


# ---- PART 1: cross-section formulas ------------------------------------------------
def cross_section_area(shape, dims):
    """Flow area A [m2].  circular: pi D^2/4   rectangular: w*h   square: s^2"""
    if shape == "circular":
        return math.pi * dims["diameter"] ** 2 / 4.0
    if shape == "rectangular":
        return dims["width"] * dims["height"]
    if shape == "square":
        return dims["side"] ** 2
    raise ValueError("Unknown shape: " + str(shape))


def wetted_perimeter(shape, dims):
    """Wetted perimeter P [m].  circular: pi D   rectangular: 2(w+h)   square: 4s"""
    if shape == "circular":
        return math.pi * dims["diameter"]
    if shape == "rectangular":
        return 2.0 * (dims["width"] + dims["height"])
    if shape == "square":
        return 4.0 * dims["side"]
    raise ValueError("Unknown shape: " + str(shape))


def hydraulic_diameter(shape, dims):
    """Hydraulic diameter Dh = 4A/P [m]  (for a circle Dh = D, for a square Dh = side)."""
    return 4.0 * cross_section_area(shape, dims) / wetted_perimeter(shape, dims)


# ---- PART 2: container --------------------------------------------------------------
@dataclass
class VenturiGeometry:
    shape: str
    inlet_dims: dict          # inner flow dimensions at the inlet/outlet [m]
    throat_dims: dict         # inner flow dimensions at the throat [m]
    inlet_length: float
    converging_length: float
    throat_length: float
    diverging_length: float
    outlet_length: float
    wall_thickness: float     # only used for drawing
    tube_length: float        # piezometer tube length (display limit)
    label: str = ""


def geometry_from_config(config, shape):
    """Build the geometry of one shape from geometry_config.json (mm -> m)."""
    entry = config["shapes"][shape]
    lengths = config["lengths_mm"]
    to_m = 0.001
    return VenturiGeometry(
        shape=shape,
        inlet_dims={k: v * to_m for k, v in entry["inlet_mm"].items()},
        throat_dims={k: v * to_m for k, v in entry["throat_mm"].items()},
        inlet_length=lengths["inlet"] * to_m, converging_length=lengths["converging"] * to_m,
        throat_length=lengths["throat"] * to_m, diverging_length=lengths["diverging"] * to_m,
        outlet_length=lengths["outlet"] * to_m, wall_thickness=entry["wall_mm"] * to_m,
        tube_length=config["tube_length_mm"] * to_m, label=entry["label"])


# ---- PART 3: sections along the axis ------------------------------------------------
def sections(geometry):
    """[(name, kind, x_start, x_end), ...] measured from the inlet face (x = 0)."""
    g = geometry
    result, x = [], 0.0
    for name, kind, length in [("Inlet", "straight", g.inlet_length), ("Converging", "converging", g.converging_length),
                               ("Throat", "straight", g.throat_length), ("Diverging", "diverging", g.diverging_length),
                               ("Outlet", "straight", g.outlet_length)]:
        result.append((name, kind, x, x + length))
        x += length
    return result


def total_length(geometry):
    g = geometry
    return g.inlet_length + g.converging_length + g.throat_length + g.diverging_length + g.outlet_length


# ---- PART 4: passage size at position x ---------------------------------------------
def dims_at(geometry, x):
    """Inner dimensions at x. Inlet/outlet = inlet size, throat = throat size, cones = straight taper."""
    g = geometry
    x = min(max(x, 0.0), total_length(g))
    for name, kind, x_start, x_end in sections(g):
        if x <= x_end:
            if kind == "straight":
                return dict(g.throat_dims) if name == "Throat" else dict(g.inlet_dims)
            share = (x - x_start) / (x_end - x_start)
            first, second = (g.inlet_dims, g.throat_dims) if kind == "converging" else (g.throat_dims, g.inlet_dims)
            return {key: first[key] + (second[key] - first[key]) * share for key in first}
    return dict(g.inlet_dims)


def passage_at(geometry, x):
    """(area, perimeter, hydraulic_diameter) at position x."""
    dims = dims_at(geometry, x)
    return (cross_section_area(geometry.shape, dims), wetted_perimeter(geometry.shape, dims),
            hydraulic_diameter(geometry.shape, dims))


def extent_at(geometry, x, view="side"):
    """Visible size of the passage at x for drawing: 'side' = height, 'top' = width (m)."""
    dims = dims_at(geometry, x)
    if geometry.shape == "circular":
        return dims["diameter"]
    if geometry.shape == "square":
        return dims["side"]
    return dims["height"] if view == "side" else dims["width"]


def inlet_area(geometry):
    return cross_section_area(geometry.shape, geometry.inlet_dims)


def throat_area(geometry):
    return cross_section_area(geometry.shape, geometry.throat_dims)


# ---- PART 5: cone angles ------------------------------------------------------------
def cone_included_angles_deg(geometry):
    """
    (converging, diverging) INCLUDED angles in degrees, from the dimension change over the cone length:
    included angle = 2 * atan( (change on one side) / length ).
    The first dimension (diameter / width / side) is used; the other dimension of a rectangle
    contracts by the same amount.
    """
    g = geometry
    key = DIMENSION_KEYS[g.shape][0]
    one_side = (g.inlet_dims[key] - g.throat_dims[key]) / 2.0
    return (2.0 * math.degrees(math.atan(one_side / g.converging_length)),
            2.0 * math.degrees(math.atan(one_side / g.diverging_length)))
