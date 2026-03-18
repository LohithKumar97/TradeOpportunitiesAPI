# Trade Opportunities API (FastAPI)

Single-endpoint FastAPI service that collects current market info for an Indian sector, asks Gemini to analyze it, and returns a structured **markdown** trade opportunities report.

## Features

- **Endpoint**: `GET /analyze/{sector}` returns JSON `{ "report": "<markdown>" }`
- **Auth**: JWT Bearer (`Authorization: Bearer <token>`)
- **Sessions**: signed `session_id` cookie, tracked in-memory
- **Rate limiting**: per session (and user if token includes `sub`)
- **Input validation**: sector constraints + allowlist option
- **Search**: DuckDuckGo HTML search (no key) with source links
- **AI**: Google Gemini API (via `GEMINI_API_KEY`)

## Architecture diagram

![Architecture diagram](docs/architecture-diagram.svg)

## Quickstart (Windows PowerShell)

1) Create venv and install deps:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2) Configure env:

```powershell
Copy-Item .env.example .env
notepad .env
```

3) Run:

```powershell
uvicorn app.main:app --reload
```

Open docs at `http://127.0.0.1:8000/docs`.

## Authentication

Generate a dev token (no DB required):

```powershell
python -m app.scripts.issue_token --sub demo-user
```

Use it:

```powershell
$TOKEN = "<paste token>"
Invoke-WebRequest -Uri "http://127.0.0.1:8000/analyze/pharmaceuticals" `
  -Headers @{ Authorization = "Bearer $TOKEN" } `
  -Method GET | Select-Object -ExpandProperty Content
```

## Response

The endpoint returns JSON containing a **markdown** report in the `report` field. You can save it as a `.md` file.

## Notes

- Storage is **in-memory only**; restarting the server resets sessions/rate-limit counters.
- If `GEMINI_API_KEY` is missing, the API still returns a report using a lightweight fallback (so you can test wiring).

