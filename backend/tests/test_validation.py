"""Tests for input validation and fluid properties."""
import pytest

from core.config_loader import load_fluids, load_geometry_config
from core.experiment import ExperimentInputs, run_experiment
from core.fluids import FluidPropertyError, get_fluid_properties
from core.geometry import DIMENSION_KEYS, geometry_from_config
from core.validation import ValidationError, validate_fluid_properties, validate_geometry

CONFIG = load_geometry_config()
FLUIDS = load_fluids()
TAPS = [{"name": t["name"], "description": t["description"], "x_m": t["x_mm"] / 1000} for t in CONFIG["taps"]]


def _inputs(**changes):
    values = dict(geometry=geometry_from_config(CONFIG, "circular"), fluid_name="Water", temperature_c=20.0,
                  flow_m3s=1e-4, taps=TAPS)
    values.update(changes)
    return ExperimentInputs(**values)


def test_zero_and_negative_flow_rejected():
    for flow in (0.0, -1e-4):
        with pytest.raises(ValidationError):
            run_experiment(_inputs(flow_m3s=flow), FLUIDS)


def test_invalid_geometry_rejected():
    geometry = geometry_from_config(CONFIG, "circular")
    geometry.throat_dims["diameter"] = 0.030            # throat larger than inlet
    with pytest.raises(ValidationError):
        validate_geometry(geometry, DIMENSION_KEYS)
    geometry.throat_dims["diameter"] = -0.01            # negative
    with pytest.raises(ValidationError):
        validate_geometry(geometry, DIMENSION_KEYS)


def test_invalid_fluid_properties_rejected():
    with pytest.raises(ValidationError):
        validate_fluid_properties(-1.0, 0.001)
    with pytest.raises(ValidationError):
        validate_fluid_properties(998.0, 0.0)


def test_temperature_outside_table_gives_error():
    with pytest.raises(FluidPropertyError):
        get_fluid_properties(FLUIDS, "Water", 150.0, 101325.0)


def test_tap_outside_venturi_rejected():
    with pytest.raises(ValidationError):
        run_experiment(_inputs(taps=[{"name": "P1", "description": "", "x_m": 5.0}]), FLUIDS)


def test_water_and_air_properties():
    water = get_fluid_properties(FLUIDS, "Water", 20.0, 101325.0)
    assert water.density == pytest.approx(998.2) and water.viscosity == pytest.approx(0.001002)
    air = get_fluid_properties(FLUIDS, "Air", 20.0, 101325.0)
    assert air.density == pytest.approx(1.204, rel=0.005)
