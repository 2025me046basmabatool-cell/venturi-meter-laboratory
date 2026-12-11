"""app/schemas.py - request models. Pydantic checks types and ranges; the original engine's own
validation (core/validation.py) runs afterwards and its messages are returned to the user."""
from typing import List, Literal
from pydantic import BaseModel, Field

Shape = Literal["circular", "rectangular", "square"]


class RunRequest(BaseModel):
    shape: Shape = "circular"
    fluid: str = Field("Water", min_length=1, max_length=40)
    temperature_c: float = Field(20.0, ge=-50.0, le=300.0, allow_inf_nan=False)
    flow_lpm: float = Field(..., gt=0.0, le=100000.0, allow_inf_nan=False, description="Volume flow rate, litres/min")
    auto_inlet_pressure: bool = True
    inlet_gauge_kpa: float = Field(0.0, ge=-101.325, le=1000.0, allow_inf_nan=False)


class RangeRequest(BaseModel):
    shape: Shape = "circular"
    fluid: str = Field("Water", min_length=1, max_length=40)
    temperature_c: float = Field(20.0, ge=-50.0, le=300.0, allow_inf_nan=False)


class PredictRequest(RunRequest):
    h1_mm: float = Field(..., ge=0.0, le=5000.0, allow_inf_nan=False)
    h4_mm: float = Field(..., ge=0.0, le=5000.0, allow_inf_nan=False)
    cd: float = Field(0.95, gt=0.05, le=1.5, allow_inf_nan=False)


class ReadingsCsvRequest(BaseModel):
    rows: List[List[str]] = Field(..., max_length=2000)


class PdfRequest(BaseModel):
    run: RunRequest
    readings: List[List[str]] = Field(default_factory=list, max_length=2000)
