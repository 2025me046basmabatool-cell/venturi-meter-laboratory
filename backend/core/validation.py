"""
core/validation.py
==================
WHAT THIS FILE DOES
  Checks inputs BEFORE any calculation and raises ValidationError with a clear message.
  The GUI shows that message to the user instead of crashing.
"""

import math


class ValidationError(Exception):
    """Raised when an input is missing, impossible or inconsistent."""


def _positive(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and value > 0)


# ---- PART 1: geometry checks -------------------------------------------------------
def validate_geometry(geometry, dimension_keys):
    """Every dimension must be positive, the throat must be smaller than the inlet."""
    for key in dimension_keys[geometry.shape]:
        inlet_value = geometry.inlet_dims.get(key)
        throat_value = geometry.throat_dims.get(key)
        if not _positive(inlet_value):
            raise ValidationError("Inlet " + key + " must be a positive number (got " + str(inlet_value) + ").")
        if not _positive(throat_value):
            raise ValidationError("Throat " + key + " must be a positive number (got " + str(throat_value) + ").")
        if throat_value >= inlet_value:
            raise ValidationError("Throat " + key + " must be smaller than the inlet " + key + ".")
    for name in ("inlet_length", "converging_length", "throat_length", "diverging_length", "outlet_length"):
        if not _positive(getattr(geometry, name)):
            raise ValidationError(name.replace("_", " ").capitalize() + " must be a positive number.")
    if not _positive(geometry.tube_length):
        raise ValidationError("Piezometer tube length must be positive.")


# ---- PART 2: operating-condition checks --------------------------------------------
def validate_flow_rate(flow_m3s):
    if not _positive(flow_m3s):
        raise ValidationError("Flow rate must be greater than zero (got " + str(flow_m3s) + " m3/s).")


def validate_temperature(temperature_c):
    if not isinstance(temperature_c, (int, float)) or not math.isfinite(temperature_c) or temperature_c <= -273.15:
        raise ValidationError("Temperature must be a number above absolute zero.")


def validate_fluid_properties(density, viscosity):
    if not _positive(density):
        raise ValidationError("Invalid fluid density: " + str(density))
    if not _positive(viscosity):
        raise ValidationError("Invalid fluid viscosity: " + str(viscosity))


def validate_taps(taps, total_length):
    """Each tapping point needs a unique name and a position inside the Venturi."""
    if not taps:
        raise ValidationError("At least one pressure tapping point is required.")
    names = set()
    for tap in taps:
        if tap["name"] in names:
            raise ValidationError("Duplicate tapping point name: " + tap["name"])
        names.add(tap["name"])
        if not (0.0 <= tap["x_m"] <= total_length):
            raise ValidationError("Tap " + tap["name"] + " is outside the Venturi (0 to "
                                  + format(total_length * 1000, ".2f") + " mm).")


def validate_absolute_pressure(pressure_abs_pa):
    if not math.isfinite(pressure_abs_pa) or pressure_abs_pa <= 0:
        raise ValidationError("Inlet ABSOLUTE pressure must be positive "
                              "(gauge pressure must be above -101.325 kPa).")
