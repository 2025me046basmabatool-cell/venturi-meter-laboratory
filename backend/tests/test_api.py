"""API tests: parity with the ORIGINAL engine (reference JSON made by the desktop code), validation, exports."""
import json
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.content import RESULT_EXPLANATIONS, TAP_EXPLANATIONS
from app.main import app

client = TestClient(app)
REFERENCE = json.loads((Path(__file__).resolve().parent.parent / "reference" / "original_engine_reference.json").read_text())


def _same(a, b, path=""):
    """Deep compare; numbers must agree to 1e-9 relative."""
    if isinstance(a, dict):
        assert set(a) == set(b), path
        for k in a:
            _same(a[k], b[k], path + "/" + k)
    elif isinstance(a, (list, tuple)):
        assert len(a) == len(b), path
        for i, (x, y) in enumerate(zip(a, b)):
            _same(x, y, path + "[" + str(i) + "]")
    elif isinstance(a, float) or isinstance(b, float):
        assert a == pytest.approx(b, rel=1e-9, abs=1e-12), path
    else:
        assert a == b, path


def _body(case):
    i = case["in"]
    return {"shape": i["shape"], "fluid": i["fluid"], "temperature_c": i["temperature_c"],
            "flow_lpm": i["flow_m3s"] * 60000.0, "auto_inlet_pressure": i["auto"], "inlet_gauge_kpa": i["inlet_gauge_pa"] / 1000.0}


@pytest.mark.parametrize("index", range(len(REFERENCE)))
def test_parity_with_original_engine(index):
    case = REFERENCE[index]
    response = client.post("/api/run", json=_body(case))
    assert response.status_code == 200, response.text
    got = response.json()
    expected = case["out"]
    expected["bernoulli"] = [{"name": n, "status": s, "detail": d} for n, s, d in expected["bernoulli"]]
    for key in ("geometry", "fluid", "summary", "taps", "profile", "loss_sections", "bernoulli", "warnings", "story"):
        _same(got[key], expected[key], key)
    assert len(got["taps"]) == 7                        # all seven piezometer readings present


def test_covers_all_shapes_fluids_and_both_pressure_modes():
    combos = {(c["in"]["shape"], c["in"]["fluid"], c["in"]["auto"]) for c in REFERENCE}
    assert len(combos) == 3 * 3 * 2


def test_every_result_row_has_an_explanation_and_unit():
    r = client.post("/api/run", json={"shape": "circular", "fluid": "Air", "temperature_c": 20, "flow_lpm": 20}).json()
    for row in r["key_results"]:
        assert row["explanation"], row["label"]
    for h in r["tap_headers"]:
        assert h["explanation"], h["label"]
    assert {x["label"] for x in r["key_results"]} <= set(RESULT_EXPLANATIONS)


def test_manual_pressure_sets_inlet_pressure():
    r = client.post("/api/run", json={"shape": "square", "fluid": "Water", "temperature_c": 20, "flow_lpm": 3,
                                      "auto_inlet_pressure": False, "inlet_gauge_kpa": 2.5}).json()
    assert r["summary"]["inlet_pressure_gauge_pa"] == pytest.approx(2500.0)
    assert r["profile"]["pressure_gauge_pa"][0] == pytest.approx(2500.0)      # x = 0 is the inlet face
    assert r["auto_inlet_pressure"] is False


def test_auto_pressure_lowest_column_is_20mm():
    r = client.post("/api/run", json={"shape": "circular", "fluid": "Water", "temperature_c": 20, "flow_lpm": 5}).json()
    assert min(t["head_m"] for t in r["taps"]) == pytest.approx(0.020, rel=1e-6)


@pytest.mark.parametrize("body,fragment", [
    ({"flow_lpm": 0}, "greater than 0"), ({"flow_lpm": -3}, "greater than 0"), ({"flow_lpm": "abc"}, "flow_lpm"),
    ({"flow_lpm": 1, "temperature_c": 500}, "temperature_c"), ({"flow_lpm": 1, "shape": "hexagon"}, "shape"),
    ({"flow_lpm": 1, "temperature_c": 150}, "only tabulated"), ({"flow_lpm": 1, "fluid": "Mercury"}, "Unknown fluid"),
    ({"flow_lpm": 5000}, "recommended maximum"), ({"flow_lpm": 1, "auto_inlet_pressure": False, "inlet_gauge_kpa": -500}, "inlet_gauge_kpa"),
    ({"flow_lpm": 1, "fluid": "Glycerin", "temperature_c": 80}, "only tabulated"),
])
def test_validation_errors_are_clear(body, fragment):
    base = {"shape": "circular", "fluid": "Water", "temperature_c": 20}
    base.update(body)
    r = client.post("/api/run", json=base)
    assert r.status_code == 422 and fragment in r.json()["detail"]


def test_nan_and_missing_fields_rejected():
    assert client.post("/api/run", content='{"flow_lpm": NaN}', headers={"content-type": "application/json"}).status_code == 422
    assert client.post("/api/run", json={}).status_code == 422


def test_range_matches_engine_and_slider_range_per_shape():
    for shape in ("circular", "rectangular", "square"):
        r = client.post("/api/range", json={"shape": shape, "fluid": "Water", "temperature_c": 20}).json()
        assert r["q_max_lpm"] > 0 and r["q_min_lpm"] == pytest.approx(r["q_max_lpm"] / 100)


def test_predict_flow_from_two_heads():
    body = {"shape": "circular", "fluid": "Water", "temperature_c": 20, "flow_lpm": 5, "h1_mm": 150, "h4_mm": 20, "cd": 0.95}
    r = client.post("/api/predict", json=body).json()
    a1, at = math.pi * 0.025 ** 2 / 4, math.pi * 0.010 ** 2 / 4
    expected = 0.95 * at * math.sqrt(2 * 9.80665 * 0.130 / (1 - (at / a1) ** 2))
    assert r["valid"] and r["q_m3s"] == pytest.approx(expected, rel=1e-9)
    assert r["mass_flow_kg_s"] == pytest.approx(expected * 998.2)
    body["h4_mm"] = 200
    assert client.post("/api/predict", json=body).json()["valid"] is False


def test_round_trip_predict_recovers_model_flow_when_cd_from_model():
    run = {"shape": "circular", "fluid": "Water", "temperature_c": 20, "flow_lpm": 6}
    res = client.post("/api/run", json=run).json()
    heads = [t["head_m"] for t in res["taps"]]
    body = dict(run, h1_mm=heads[0] * 1000, h4_mm=min(heads) * 1000, cd=res["summary"]["cd"])
    assert client.post("/api/predict", json=body).json()["q_lpm"] == pytest.approx(6.0, rel=1e-9)


def test_reading_row_and_csv_exports():
    run = {"shape": "rectangular", "fluid": "Water", "temperature_c": 20, "flow_lpm": 0.4}
    rd = client.post("/api/reading", json=run).json()
    assert len(rd["row"]) == len(rd["columns"]) == 12 and rd["calibration_point"]["sqrt_dh"] > 0
    csv1 = client.post("/api/export/csv", json=run)
    assert csv1.status_code == 200 and b"KEY RESULTS" in csv1.content and b"NOT a physical measurement" in csv1.content
    csv2 = client.post("/api/export/readings-csv", json={"rows": [rd["row"]]})
    assert b"Q [L/min]" in csv2.content and b"Rectangular" in csv2.content


@pytest.mark.parametrize("shape", ["circular", "rectangular", "square"])
def test_pdf_export_all_shapes(shape):
    run = {"shape": shape, "fluid": "Water", "temperature_c": 20, "flow_lpm": 0.5}
    rd = client.post("/api/reading", json=run).json()
    r = client.post("/api/export/pdf", json={"run": run, "readings": [rd["row"], rd["row"]]})
    assert r.status_code == 200 and r.content.startswith(b"%PDF") and len(r.content) > 20000
    assert r.headers["content-type"] == "application/pdf"


def test_config_and_theory():
    c = client.get("/api/config").json()
    assert set(c["shapes"]) == {"circular", "rectangular", "square"} and len(c["taps"]) == 7 and set(c["fluids"]) == {"Water", "Glycerin", "Air"}
    t = client.get("/api/theory").json()
    assert len(t["formulas"]) >= 15 and client.get("/api/health").json()["status"] == "ok"
