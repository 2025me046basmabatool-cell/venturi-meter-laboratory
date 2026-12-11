"""
app/service.py
==============
Thin layer between the web API and the ORIGINAL engine (core/, reports/). It contains NO physics:
it only builds the engine's ExperimentInputs, calls run_experiment(), and packages the output.
"""
import functools
import math
from typing import Dict, Tuple

from core.config_loader import load_fluids, load_geometry_config
from core.experiment import ExperimentInputs, recommended_flow_range, run_experiment
from core.fluids import FluidPropertyError
from core.geometry import SHAPES, geometry_from_config
from core.hydraulics import predict_flow_from_heads
from core.validation import ValidationError
from reports.csv_export import READING_COLUMNS
from reports.formatting import input_rows, key_rows, tap_table

from app.content import NOTICE, RESULT_EXPLANATIONS, TAP_EXPLANATIONS

CONFIG = load_geometry_config()
FLUIDS = load_fluids()
TAPS = [{"name": t["name"], "description": t["description"], "x_m": t["x_mm"] / 1000.0} for t in CONFIG["taps"]]
GEOMETRIES = {shape: geometry_from_config(CONFIG, shape) for shape in SHAPES}
MAX_FLOW_FACTOR = 10.0          # numeric input may exceed the slider range up to 10x (flagged to the user)


class EngineError(Exception):
    """A user-facing problem (bad input or unsupported condition). Message is shown as-is."""


@functools.lru_cache(maxsize=512)
def _flow_range(shape: str, fluid: str, temperature_c: float) -> Tuple[float, float]:
    if fluid not in FLUIDS:
        raise EngineError("Unknown fluid '" + fluid + "'. Available: " + ", ".join(FLUIDS))
    try:
        return recommended_flow_range(GEOMETRIES[shape], fluid, temperature_c, FLUIDS, TAPS)
    except (FluidPropertyError, ValidationError) as error:
        raise EngineError(str(error))


def flow_range(shape, fluid, temperature_c) -> Dict:
    q_min, q_max = _flow_range(shape, fluid, round(float(temperature_c), 6))
    return {"q_min_m3s": q_min, "q_max_m3s": q_max, "q_min_lpm": q_min * 60000.0, "q_max_lpm": q_max * 60000.0}


def run(req) -> Dict:
    """Run one experiment with the original engine. Returns the engine dictionary plus display rows."""
    rng = flow_range(req.shape, req.fluid, req.temperature_c)
    q = req.flow_lpm / 60000.0
    if q > rng["q_max_m3s"] * MAX_FLOW_FACTOR:
        raise EngineError("Flow rate " + format(req.flow_lpm, ".3f") + " L/min is more than "
                          + format(MAX_FLOW_FACTOR, ".0f") + " times the recommended maximum ("
                          + format(rng["q_max_lpm"], ".2f") + " L/min) for this shape and fluid.")
    inputs = ExperimentInputs(GEOMETRIES[req.shape], req.fluid, req.temperature_c, q, TAPS,
                              req.auto_inlet_pressure, req.inlet_gauge_kpa * 1000.0)
    try:
        result = run_experiment(inputs, FLUIDS)
    except (ValidationError, FluidPropertyError) as error:
        raise EngineError(str(error))
    except (ValueError, ZeroDivisionError, OverflowError) as error:
        raise EngineError("The calculation is not possible for these inputs: " + str(error))
    return result, rng


def package(result, rng, req) -> Dict:
    """JSON-friendly answer: raw engine numbers + the exact formatted rows used by the desktop app."""
    headers, rows = tap_table(result)
    out = {k: v for k, v in result.items() if k != "bernoulli"}
    out["bernoulli"] = [{"name": n, "status": s, "detail": d} for n, s, d in result["bernoulli"]]
    out["key_results"] = [{"label": l, "value": v, "unit": u, "explanation": RESULT_EXPLANATIONS.get(l, "")}
                          for l, v, u in key_rows(result)]
    out["input_rows"] = [{"label": l, "value": v, "unit": u} for l, v, u in input_rows(result)]
    out["tap_headers"] = [{"label": h, "explanation": TAP_EXPLANATIONS.get(h, "")} for h in headers]
    out["tap_rows"] = rows
    out["flow_range"] = rng
    out["within_recommended_range"] = result["summary"]["flow_m3s"] <= rng["q_max_m3s"] * (1 + 1e-9)
    out["notice"] = NOTICE
    return out


def predict(req) -> Dict:
    result, _ = run(req)
    geo = result["geometry"]
    q = predict_flow_from_heads(geo["inlet_area_m2"], geo["throat_area_m2"], req.h1_mm / 1000.0,
                                req.h4_mm / 1000.0, req.cd)
    if q is None:
        return {"valid": False, "message": "h1 must be larger than h4 to get a flow rate."}
    rho = result["fluid"]["density"]
    return {"valid": True, "q_m3s": q, "q_lpm": q * 60000.0, "mass_flow_kg_s": q * rho,
            "mass_flow_g_s": q * rho * 1000.0, "density_kg_m3": rho,
            "formula": "Q = Cd At sqrt(2 g (h1 - h4) / (1 - (At/A1)^2))"}


def reading_row(result) -> Dict:
    """Same row the desktop app records (lab_panel.add_reading) + the calibration point."""
    s, taps = result["summary"], result["taps"]
    h1 = taps[0]["head_m"] * 1000
    h4 = min(t["head_m"] for t in taps) * 1000
    row = [result["run_time"], result["geometry"]["label"], result["fluid"]["name"],
           format(result["fluid"]["temperature_c"], ".1f"), format(s["flow_lpm"], ".3f"), format(h1, ".1f"),
           format(h4, ".1f"), format(h1 - h4, ".1f"),
           "-" if s["q_theoretical_lpm"] is None else format(s["q_theoretical_lpm"], ".3f"),
           "-" if s["cd"] is None else format(s["cd"], ".3f"), format(s["mass_flow_kg_s"] * 1000, ".2f"),
           format(s["reynolds_throat"], ".0f")]
    point = None
    if h1 - h4 > 0:
        point = {"sqrt_dh": math.sqrt(h1 - h4), "q_lpm": s["flow_lpm"], "label": result["geometry"]["label"]}
    return {"columns": READING_COLUMNS, "row": row, "calibration_point": point}


def app_config() -> Dict:
    shapes = {}
    for shape in SHAPES:
        g = GEOMETRIES[shape]
        entry = CONFIG["shapes"][shape]
        shapes[shape] = {"label": entry["label"], "inlet_mm": entry["inlet_mm"], "throat_mm": entry["throat_mm"],
                         "wall_mm": entry["wall_mm"]}
    fluids = {}
    for name, table in FLUIDS.items():
        fluids[name] = {"type": table["type"], "t_min": min(table["temperature_c"]), "t_max": max(table["temperature_c"]),
                        "source": table.get("source", "")}
    return {"shapes": shapes, "lengths_mm": CONFIG["lengths_mm"], "tube_length_mm": CONFIG["tube_length_mm"],
            "taps": CONFIG["taps"], "fluids": fluids, "notice": NOTICE}
