from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone

from app.integrations.gemini import gemini_client
from app.integrations.search import ddg_search
from app.settings import settings


def _sector_query(sector: str) -> str:
    # India-focused query to encourage relevant sources.
    return f"India {sector} sector news market outlook trade opportunities 2026"


async def build_report_markdown(*, sector: str) -> str:
    search_error: str | None = None
    try:
        results = await ddg_search(_sector_query(sector), max_results=settings.search_results)
    except Exception as e:
        # External data is best-effort; return a report even if upstream is down/blocked.
        results = []
        search_error = f"{type(e).__name__}: {e}"
    sources_json = json.dumps(
        {
            "sector": sector,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "results": [asdict(r) for r in results],
            "search_error": search_error,
        },
        ensure_ascii=False,
    )
    analysis = await gemini_client.analyze(sector=sector, sources_json=sources_json)
    return analysis.markdown

