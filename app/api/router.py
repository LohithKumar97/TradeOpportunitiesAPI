from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse

from app.api.models import AnalyzeReportResponse, ErrorResponse
from app.auth.jwt import AuthContext, require_auth
from app.services.analyze import build_report_markdown


router = APIRouter()

_SECTOR_RE = re.compile(r"^[a-z][a-z0-9\- ]{2,40}$")

# Optional allowlist (kept small; can be expanded easily)
_ALLOWLIST = {
    "pharmaceuticals",
    "technology",
    "agriculture",
    "it",
    "banking",
    "energy",
    "automobile",
    "fmcg",
    "metals",
    "chemicals",
}


def _normalize_sector(raw: str) -> str:
    sector = (raw or "").strip().lower()
    sector = re.sub(r"\s+", " ", sector)
    return sector


@router.get(
    "/analyze/{sector}",
    response_model=AnalyzeReportResponse,
    responses={
        400: {"model": ErrorResponse},
        401: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
    },
    tags=["analysis"],
)
async def analyze_sector(
    request: Request,
    sector: str,
    auth: AuthContext = Depends(require_auth),
) -> JSONResponse:
    """
    Returns a structured markdown report for the given sector (India-focused),
    wrapped as JSON: { "report": "<markdown>" }.
    """
    # Pass auth into request.state so rate limiter can include user key.
    request.state.user_sub = auth.sub

    sector_norm = _normalize_sector(sector)
    if not _SECTOR_RE.match(sector_norm):
        raise HTTPException(status_code=400, detail="Invalid sector format")

    # Allowlist is a best-practice guardrail. Keep permissive: allow non-listed sectors
    # if they are well-formed, but encourage common sector names.
    # (If you want strict allowlist, flip this to: if sector_norm not in _ALLOWLIST: 400)
    try:
        md = await build_report_markdown(sector=sector_norm)
    except Exception as e:
        md = (
            f"# Trade Opportunities Report — {sector_norm.title()}\n\n"
            f"> Upstream error: {type(e).__name__}: {e}\n\n"
            "## Executive summary\n"
            "- Upstream providers failed (search and/or AI). Returning a minimal report.\n\n"
            "## Trade opportunities (template)\n"
            "- **Idea 1**: Define thesis, catalysts, risks, and expression.\n"
            "- **Idea 2**: Define thesis, catalysts, risks, and expression.\n"
        )

    return JSONResponse(content={"report": md})

