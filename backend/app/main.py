"""
app/main.py - FastAPI application.
  API  : /api/...     (all physics comes from the original core/ engine)
  Site : if ../frontend/dist (or ./static) exists it is served at / so ONE service can host everything.
Environment: CORS_ORIGINS="https://my-site.vercel.app,https://other" (comma separated) for a separately hosted frontend.
"""
import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from app import exports, service
from app.content import FORMULAS, LIMITS, NOTICE
from app.schemas import PdfRequest, PredictRequest, RangeRequest, ReadingsCsvRequest, RunRequest

app = FastAPI(title="Virtual Venturi Meter Laboratory API", version="1.0.0",
              description="Web API around the original Python engine. Results are mathematical predictions, not measurements.")

origins = [o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()]
if origins:
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"], allow_headers=["*"],
                       expose_headers=["Content-Disposition"])


@app.exception_handler(service.EngineError)
async def engine_error(_request: Request, error: service.EngineError):
    return JSONResponse(status_code=422, content={"detail": str(error)})


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, error: RequestValidationError):
    parts = []
    for item in error.errors():
        where = ".".join(str(p) for p in item["loc"] if p != "body")
        parts.append((where + ": " if where else "") + item["msg"])
    return JSONResponse(status_code=422, content={"detail": "Invalid input - " + "; ".join(parts)})


@app.exception_handler(Exception)
async def unexpected(_request: Request, error: Exception):
    return JSONResponse(status_code=500, content={"detail": "Unexpected server error (" + type(error).__name__ + "). "
                                                  "Please change the inputs and try again."})


@app.middleware("http")
async def headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/health")
def health():
    return {"status": "ok", "notice": NOTICE}


@app.get("/api/config")
def config():
    return service.app_config()


@app.get("/api/theory")
def theory():
    return {"formulas": [{"name": a, "formula": b} for a, b in FORMULAS], "limits": LIMITS, "notice": NOTICE}


@app.post("/api/range")
def flow_range(req: RangeRequest):
    return service.flow_range(req.shape, req.fluid, req.temperature_c)


@app.post("/api/run")
def run(req: RunRequest):
    result, rng = service.run(req)
    return service.package(result, rng, req)


@app.post("/api/predict")
def predict(req: PredictRequest):
    return service.predict(req)


@app.post("/api/reading")
def reading(req: RunRequest):
    result, _ = service.run(req)
    return service.reading_row(result)


def _file(content: bytes, name: str, media: str):
    return Response(content=content, media_type=media, headers={"Content-Disposition": 'attachment; filename="' + name + '"'})


@app.post("/api/export/csv")
def export_csv(req: RunRequest):
    result, _ = service.run(req)
    return _file(exports.result_csv_bytes(result), "venturi_experiment.csv", "text/csv; charset=utf-8")


@app.post("/api/export/readings-csv")
def export_readings(req: ReadingsCsvRequest):
    return _file(exports.readings_csv_bytes(req.rows), "venturi_readings.csv", "text/csv; charset=utf-8")


@app.post("/api/export/pdf")
def export_pdf(req: PdfRequest):
    result, _ = service.run(req.run)
    return _file(exports.pdf_bytes(result, req.readings), "venturi_report.pdf", "application/pdf")


# ---- static site (single-service deployment) -------------------------------------------------
_here = Path(__file__).resolve().parent.parent
_static = next((p for p in (_here / "static", _here.parent / "frontend" / "dist") if (p / "index.html").exists()), None)
if _static:
    app.mount("/assets", StaticFiles(directory=_static / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        candidate = (_static / path).resolve()
        if path and candidate.is_file() and _static in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(_static / "index.html")
