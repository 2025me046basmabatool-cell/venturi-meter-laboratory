# Virtual Venturi Meter Laboratory - web application

React + TypeScript frontend, FastAPI backend. **The backend runs your original Python engine unchanged**
(`backend/core/`, `backend/reports/`, `backend/config/` are copied byte-for-byte from the desktop project);
`backend/app/` only adds the web layer (validation, JSON, CSV/PDF endpoints).
All results are mathematical predictions, not physical measurements.

## Run locally
```bash
# backend (terminal 1)
cd backend && pip install -r requirements-dev.txt && python -m uvicorn app.main:app --port 8000
# frontend (terminal 2)
cd frontend && npm install && npm run dev        # http://localhost:5173 (proxies /api to :8000)
# or serve everything from the API:  cd frontend && npm run build   ->  http://localhost:8000
```

## Tests
```bash
cd backend && python -m pytest tests -q     # 28 original engine tests + 95 API/parity/export tests
cd frontend && npm test && npm run build    # unit tests + type-check + production build
```
`backend/tests/test_api.py` compares the API with `backend/reference/original_engine_reference.json`
(72 cases: 3 shapes x 4 fluid/temperature cases x 3 flows x automatic/manual pressure, produced by the
original desktop code) to 1e-9 relative tolerance, including all seven taps.

## Deploy (public URL)
**Option A - one service (recommended):** push this folder to GitHub, then on https://render.com choose
*New > Blueprint*, select the repo (uses `render.yaml` + `Dockerfile`). Your URL is `https://venturi-lab.onrender.com`
(Render's free tier sleeps after inactivity; the first request may take ~30 s). Railway, Fly.io, Google Cloud Run
and Azure Container Apps accept the same `Dockerfile`.

**Option B - split hosting:** deploy `backend/` (Dockerfile or `uvicorn app.main:app`) and set
`CORS_ORIGINS=https://your-site.vercel.app`; deploy `frontend/` to Vercel/Netlify with
`VITE_API_URL=https://your-api-url`.

## API
`GET /api/health | /api/config | /api/theory` - `POST /api/range | /api/run | /api/predict | /api/reading` -
`POST /api/export/csv | /api/export/readings-csv | /api/export/pdf`. Interactive docs at `/docs`.
