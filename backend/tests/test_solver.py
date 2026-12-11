"""Tests for the physics: continuity, Reynolds, friction, Bernoulli, Cd, losses."""
import math

import pytest

from core.config_loader import load_fluids, load_geometry_config
from core.experiment import ExperimentInputs, recommended_flow_range, run_experiment
from core.geometry import SHAPES, geometry_from_config
from core.hydraulics import (classify_flow, darcy_friction_factor, fanning_friction_factor, laminar_constant,
                             predict_flow_from_heads, reynolds_number, theoretical_flow_rate)

CONFIG = load_geometry_config()
FLUIDS = load_fluids()
TAPS = [{"name": t["name"], "description": t["description"], "x_m": t["x_mm"] / 1000} for t in CONFIG["taps"]]


def _run(shape="circular", fluid="Water", flow_lpm=6.0, **changes):
    values = dict(geometry=geometry_from_config(CONFIG, shape), fluid_name=fluid, temperature_c=20.0,
                  flow_m3s=flow_lpm / 60000.0, taps=TAPS)
    values.update(changes)
    return run_experiment(ExperimentInputs(**values), FLUIDS)


def test_continuity_and_mass_flow():
    result = _run()
    for tap in result["taps"]:
        assert tap["area_m2"] * tap["velocity_m_s"] == pytest.approx(6.0 / 60000.0)
    assert result["summary"]["mass_flow_kg_s"] == pytest.approx(998.2 * 6.0 / 60000.0)


def test_velocity_is_maximum_at_throat():
    for shape in SHAPES:
        result = _run(shape, flow_lpm=1.0)
        velocities = result["profile"]["velocity_m_s"]
        assert max(velocities) == pytest.approx(result["summary"]["throat_velocity_m_s"], rel=1e-6)


def test_reynolds_and_regime():
    assert reynolds_number(998.2, 1.0, 0.025, 0.001002) == pytest.approx(998.2 * 0.025 / 0.001002)
    assert classify_flow(1000) == "Laminar" and classify_flow(3000) == "Transitional" and classify_flow(9000) == "Turbulent"


def test_friction_factors():
    assert darcy_friction_factor(1000.0, 64.0) == pytest.approx(0.064)
    assert fanning_friction_factor(0.064) == pytest.approx(0.016)
    assert darcy_friction_factor(1e5, 64.0) == pytest.approx(0.018, abs=0.001)       # smooth pipe
    assert laminar_constant("square", {"side": 0.02}) == pytest.approx(56.9, abs=0.1)
    assert abs(darcy_friction_factor(2301, 64.0) - darcy_friction_factor(2299, 64.0)) < 0.002   # no jump


def test_ideal_bernoulli_matches_hand_calculation():
    result = _run()
    rho, q = result["fluid"]["density"], 6.0 / 60000.0
    a1, at = result["taps"][0]["area_m2"], result["geometry"]["throat_area_m2"]
    expected = 0.5 * rho * ((q / at) ** 2 - (q / a1) ** 2)
    assert result["summary"]["delta_p_inlet_throat_ideal_pa"] == pytest.approx(expected, rel=1e-6)


def test_pressure_lowest_at_throat_and_recovers_less_than_ideal():
    for shape in SHAPES:
        s = _run(shape, flow_lpm=1.0)["summary"]
        assert s["pressure_recovery_actual_pa"] < s["pressure_recovery_ideal_pa"]
        assert s["delta_p_inlet_throat_actual_pa"] > s["delta_p_inlet_throat_ideal_pa"]


def test_cd_below_one_and_cv_equals_cd():
    s = _run()["summary"]
    assert 0.9 < s["cd"] < 1.0
    assert s["cv"] == s["cd"]


def test_cd_reproduces_the_flow_rate():
    s = _run()["summary"]
    assert s["cd"] * s["q_theoretical_m3s"] == pytest.approx(s["flow_m3s"])


def test_predict_flow_from_heads_roundtrip():
    result = _run()
    s, geo = result["summary"], result["geometry"]
    h1 = result["taps"][0]["head_m"]
    h_throat = min(t["head_m"] for t in result["taps"])
    q = predict_flow_from_heads(result["taps"][0]["area_m2"], geo["throat_area_m2"], h1, h_throat, s["cd"])
    assert q == pytest.approx(s["flow_m3s"], rel=1e-6)


def test_pressure_head_is_gauge_over_rho_g():
    result = _run()
    for tap in result["taps"]:
        assert tap["head_m"] == pytest.approx(tap["pressure_gauge_pa"] / (result["fluid"]["density"] * 9.80665))


def test_auto_inlet_pressure_keeps_lowest_column_near_20mm():
    result = _run()
    assert min(t["head_m"] for t in result["taps"]) == pytest.approx(0.020, abs=1e-6)


def test_manual_negative_pressure_gives_subatmospheric_warning():
    result = _run(auto_inlet_pressure=False, inlet_gauge_pa=0.0, flow_lpm=8.0)
    throat = [t for t in result["taps"] if t["name"] == "P4"][0]
    assert throat["pressure_gauge_pa"] < 0 and throat["piezometer_column_m"] is None
    assert any("sub-atmospheric" in w.lower() for w in result["warnings"])


def test_cavitation_flag():
    result = _run(auto_inlet_pressure=False, inlet_gauge_pa=-98500.0, flow_lpm=8.0)
    assert result["summary"]["cavitation_risk"] is True


def test_flow_range_keeps_columns_on_the_tube():
    for shape in SHAPES:
        q_min, q_max = recommended_flow_range(geometry_from_config(CONFIG, shape), "Water", 20.0, FLUIDS, TAPS)
        result = _run(shape, flow_lpm=q_max * 60000.0)
        assert max(t["head_m"] for t in result["taps"]) <= 0.300 + 1e-6


def test_bernoulli_checks_present_and_air_mach_check():
    water = _run()
    assert len(water["bernoulli"]) == 5
    assert water["bernoulli"][1][1] in ("OK", "CAUTION")          # inlet -> throat: Bernoulli acceptable
    assert water["bernoulli"][2][1] == "NOT VALID"                 # whole Venturi: losses too large
    q_min, q_max = recommended_flow_range(geometry_from_config(CONFIG, "circular"), "Air", 20.0, FLUIDS, TAPS)
    air = _run(fluid="Air", flow_lpm=q_max * 60000.0)
    assert air["summary"]["mach_throat"] == pytest.approx(0.3, rel=0.01)
