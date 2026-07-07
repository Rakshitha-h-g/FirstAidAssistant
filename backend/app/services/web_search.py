from __future__ import annotations

import httpx

from app.config import settings

TRUSTED_SITES = "site:nhs.uk OR site:mayoclinic.org OR site:redcross.org OR site:stjohn.org.au"


class WebSearchService:
    async def fetch_snippets(
        self,
        query: str,
        emergency_type: str | None = None,
        max_results: int = 5,
    ) -> list[str]:
        if not settings.enable_web_fallback:
            return []
        if not settings.google_cse_api_key or not settings.google_cse_cx:
            return []

        type_hint = emergency_type.replace("_", " ") if emergency_type else ""
        search_query = f"{query} {type_hint} first aid {TRUSTED_SITES}".strip()

        params = {
            "key": settings.google_cse_api_key,
            "cx": settings.google_cse_cx,
            "q": search_query,
            "num": str(max_results),
        }

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    "https://www.googleapis.com/customsearch/v1",
                    params=params,
                )
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPError:
            return []

        snippets: list[str] = []
        for item in data.get("items", []):
            snippet = item.get("snippet", "").strip()
            title = item.get("title", "").strip()
            if snippet:
                snippets.append(f"{title}: {snippet}")
        return snippets


web_search_service = WebSearchService()
