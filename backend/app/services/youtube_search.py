from __future__ import annotations

import httpx

from app.config import settings
from app.models.schemas import ImageItem, MediaBundle, VideoItem
from app.services.emergency_resolver import emergency_resolver

TRUSTED_CHANNELS = (
    "red cross",
    "st john",
    "british red cross",
    "nhs",
    "mayo clinic",
    "american heart",
    "first aid",
)


def youtube_thumbnail(video_id: str) -> str:
    return f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"


class YouTubeSearchService:
    async def search_for_emergency(
        self,
        user_message: str,
        emergency_type: str | None,
    ) -> MediaBundle | None:
        if not settings.youtube_api_key:
            return None

        label = emergency_resolver.search_label(emergency_type, user_message)
        queries = [
            f"{label} first aid St John Ambulance",
            f"{label} first aid Red Cross",
            f"{label} first aid home treatment",
            f"{user_message.strip()[:60]} first aid",
        ]

        videos: list[VideoItem] = []
        seen_ids: set[str] = set()
        for query in queries:
            if videos:
                break
            found = await self._search(query, max_results=5)
            for video in found:
                if video.id not in seen_ids:
                    seen_ids.add(video.id)
                    videos.append(video)

        if not videos:
            return None

        ranked = self._rank_by_trust(videos, emergency_type)
        top = ranked[:1]

        images = [
            ImageItem(url=youtube_thumbnail(video.id), alt=f"{video.title} — {video.channel}")
            for video in top
        ]
        return MediaBundle(images=images, videos=top)

    async def _search(self, query: str, max_results: int = 5) -> list[VideoItem]:
        params = {
            "part": "snippet",
            "q": query,
            "type": "video",
            "maxResults": str(max_results),
            "safeSearch": "strict",
            "relevanceLanguage": "en",
            "key": settings.youtube_api_key,
        }

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    "https://www.googleapis.com/youtube/v3/search",
                    params=params,
                )
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPError:
            return []

        if data.get("error"):
            return []

        videos: list[VideoItem] = []
        for item in data.get("items", []):
            video_id = item.get("id", {}).get("videoId")
            snippet = item.get("snippet", {})
            if not video_id:
                continue
            videos.append(
                VideoItem(
                    id=video_id,
                    title=snippet.get("title", "First Aid Video"),
                    channel=snippet.get("channelTitle", "YouTube"),
                )
            )
        return videos

    def _rank_by_trust(self, videos: list[VideoItem], emergency_type: str | None) -> list[VideoItem]:
        def score(video: VideoItem) -> int:
            haystack = f"{video.title} {video.channel}".lower()
            trust = sum(1 for term in TRUSTED_CHANNELS if term in haystack)
            if emergency_type == "hypotension" and "shock" in haystack and "blood pressure" not in haystack:
                trust -= 2
            return trust

        return sorted(videos, key=score, reverse=True)


youtube_search_service = YouTubeSearchService()
