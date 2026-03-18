from __future__ import annotations

import json
from dataclasses import dataclass

from app.settings import settings


@dataclass(slots=True)
class GeminiResult:
    markdown: str
    raw_text: str


class GeminiClient:
    def __init__(self) -> None:
        self._enabled = bool(settings.gemini_api_key)
        self._client = None
        if self._enabled:
            import google.generativeai as genai

            genai.configure(api_key=settings.gemini_api_key)
            self._client = genai.GenerativeModel("gemini-1.5-flash")

    async def analyze(self, *, sector: str, sources_json: str) -> GeminiResult:
        """
        Uses Gemini to produce a structured markdown report.
        """
        prompt = _build_prompt(sector=sector, sources_json=sources_json)

        if not self._enabled or self._client is None:
            md = _fallback_markdown(sector=sector, sources_json=sources_json)
            return GeminiResult(markdown=md, raw_text=md)

        # google-generativeai is sync; run it in a thread to avoid blocking the event loop.
        import asyncio

        def _call() -> str:
            resp = self._client.generate_content(prompt)
            return getattr(resp, "text", "") or ""

        try:
            text = await asyncio.to_thread(_call)
            md = text.strip() or _fallback_markdown(sector=sector, sources_json=sources_json)
            return GeminiResult(markdown=md, raw_text=text)
        except Exception:
            md = _fallback_markdown(sector=sector, sources_json=sources_json)
            return GeminiResult(markdown=md, raw_text="")


def _build_prompt(*, sector: str, sources_json: str) -> str:
    return f"""
You are a financial markets analyst focused on India. Produce a structured MARKDOWN report for the sector: "{sector}".

Use ONLY the information in the provided sources JSON (search snippets + URLs). If information is missing, say so explicitly.
Do NOT fabricate numbers, tickers, or claims. Prefer cautious language and cite sources with inline links.

OUTPUT REQUIREMENTS (Markdown):
- Title and timestamp line
- Executive summary (3-5 bullets)
- Market context (India-specific)
- Key recent news / signals (bulleted) with citations
- Trade opportunities (3-6 ideas): each with thesis, catalysts, risks, and "how to express" (e.g., basket, leaders/laggards, hedges)
- Risk checklist
- Source list (all URLs)

SOURCES_JSON:
{sources_json}
""".strip()


def _fallback_markdown(*, sector: str, sources_json: str) -> str:
    try:
        data = json.loads(sources_json)
    except Exception:
        data = {"results": []}

    results = data.get("results") if isinstance(data, dict) else []
    lines: list[str] = []
    lines.append(f"# Trade Opportunities Report — {sector.title()}")
    lines.append("")
    lines.append("> Gemini is not configured; using a local fallback summary.")
    lines.append("")
    lines.append("## Executive summary")
    lines.append("- Current data sources were collected successfully; enable Gemini for deeper synthesis.")
    lines.append("- Focus on near-term catalysts and risk-managed expressions.")
    lines.append("")
    lines.append("## Signals / recent items (from search)")
    if isinstance(results, list) and results:
        for r in results[:8]:
            title = r.get("title", "")
            url = r.get("url", "")
            snippet = r.get("snippet", "")
            if url and title:
                lines.append(f"- [{title}]({url}) — {snippet}")
    else:
        lines.append("- No sources available.")
    lines.append("")
    lines.append("## Trade opportunities (template)")
    lines.append("- **Idea 1**: Define thesis, catalysts, risks, and expression (leaders vs laggards, hedges).")
    lines.append("- **Idea 2**: Define thesis, catalysts, risks, and expression.")
    lines.append("")
    lines.append("## Sources")
    if isinstance(results, list) and results:
        for r in results:
            url = r.get("url", "")
            if url:
                lines.append(f"- {url}")
    return "\n".join(lines).strip() + "\n"


gemini_client = GeminiClient()

