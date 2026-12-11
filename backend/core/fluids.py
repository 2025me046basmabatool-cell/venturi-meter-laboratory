"""
core/fluids.py
==============
WHAT THIS FILE DOES
  Gives density, viscosity and vapour pressure of the chosen fluid at the chosen
  temperature by linear interpolation of the tables in config/fluids.json.
  It never extrapolates: outside the table range it raises FluidPropertyError.
  Air density comes from the ideal-gas law  rho = P / (R T).
"""

from dataclasses import dataclass

import numpy as np

from core.validation import validate_fluid_properties


class FluidPropertyError(Exception):
    """Raised when a property is not available at the requested temperature."""


@dataclass
class FluidProperties:
    name: str
    temperature_c: float
    density: float           # kg/m3
    viscosity: float         # Pa.s
    vapor_pressure: float    # Pa (absolute); 0 when negligible / gas
    is_liquid: bool
    gas_constant: float = 0.0
    gamma: float = 0.0       # specific-heat ratio (gases only)
    source: str = ""


def _interpolate(temperatures, values, temperature_c, fluid_name, property_name):
    """Linear interpolation inside the table range; clear error outside it."""
    low, high = min(temperatures), max(temperatures)
    if temperature_c < low or temperature_c > high:
        raise FluidPropertyError(property_name + " of " + fluid_name + " is only tabulated from "
                                 + str(low) + " to " + str(high) + " C (requested " + str(temperature_c)
                                 + " C). The program does not extrapolate.")
    return float(np.interp(temperature_c, temperatures, values))


def get_fluid_properties(fluids_db, fluid_name, temperature_c, inlet_pressure_abs_pa):
    """Return FluidProperties. inlet_pressure_abs_pa is only needed for gases."""
    if fluid_name not in fluids_db:
        raise FluidPropertyError("Unknown fluid: " + str(fluid_name))
    table = fluids_db[fluid_name]
    temps = table["temperature_c"]
    viscosity = _interpolate(temps, table["viscosity_pa_s"], temperature_c, fluid_name, "Viscosity")

    if table["type"] == "liquid":
        density = _interpolate(temps, table["density_kg_m3"], temperature_c, fluid_name, "Density")
        vapor = _interpolate(temps, table["vapor_pressure_pa"], temperature_c, fluid_name, "Vapour pressure")
        validate_fluid_properties(density, viscosity)
        return FluidProperties(fluid_name, temperature_c, density, viscosity, vapor, True,
                               source=table.get("source", ""))

    gas_constant = table["gas_constant_j_kg_k"]
    density = inlet_pressure_abs_pa / (gas_constant * (temperature_c + 273.15))   # ideal gas
    validate_fluid_properties(density, viscosity)
    return FluidProperties(fluid_name, temperature_c, density, viscosity, 0.0, False,
                           gas_constant, table["specific_heat_ratio"], table.get("source", ""))
