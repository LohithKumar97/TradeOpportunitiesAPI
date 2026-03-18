from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

import httpx
from bs4 import BeautifulSoup

from app.settings import settings


@dataclass(slots=True)
class SearchResult:
    title: str
    url: str
    snippet: str
    retrieved_at: str


_WS_RE = re.compile(r"\s+")


def _clean(text: str) -> str:
    text = _WS_RE.sub(" ", (text or "").strip())
    return text


def _dedupe(results: Iterable[SearchResult]) -> list[SearchResult]:
    seen: set[str] = set()
    out: list[SearchResult] = []
    for r in results:
        k = r.url.strip().lower()
        if not k or k in seen:
            continue
        seen.add(k)
        out.append(r)
    return out


async def ddg_search(query: str, *, max_results: int | None = None) -> list[SearchResult]:
    """
    DuckDuckGo search (no key).

    Strategy:
    - Try /html/ (richer snippets)
    - Fallback to /lite/ (more stable markup)
    """
    max_results = max_results or settings.search_results
    now = datetime.utcnow().isoformat() + "Z"

    async with httpx.AsyncClient(timeout=settings.http_timeout_seconds, follow_redirects=True) as client:
        r = await client.get("https://duckduckgo.com/html/", params={"q": query})
        r.raise_for_status()

    soup = BeautifulSoup(r.text, "html.parser")
    items: list[SearchResult] = []

    for res in soup.select(".results .result"):
        a = res.select_one("a.result__a")
        if not a:
            continue
        title = _clean(a.get_text(" ", strip=True))
        url = a.get("href") or ""
        snippet_el = res.select_one(".result__snippet")
        snippet = _clean(snippet_el.get_text(" ", strip=True) if snippet_el else "")
        if title and url:
            items.append(SearchResult(title=title, url=url, snippet=snippet, retrieved_at=now))
        if len(items) >= max_results:
            break

    items = _dedupe(items)
    if items:
        return items

    # Fallback: lite endpoint tends to be less brittle.
    async with httpx.AsyncClient(timeout=settings.http_timeout_seconds, follow_redirects=True) as client:
        r2 = await client.get("https://lite.duckduckgo.com/lite/", params={"q": query})
        r2.raise_for_status()

    soup2 = BeautifulSoup(r2.text, "html.parser")
    lite_items: list[SearchResult] = []

    # lite results are in tables, links in <a class="result-link">
    for a in soup2.select("a.result-link"):
        title = _clean(a.get_text(" ", strip=True))
        url = a.get("href") or ""
        if title and url:
            lite_items.append(SearchResult(title=title, url=url, snippet="", retrieved_at=now))
        if len(lite_items) >= max_results:
            break

    return _dedupe(lite_items)

