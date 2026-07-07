import json
from pathlib import Path
from typing import Optional

from app.models.schemas import ImageItem, MediaBundle, VideoItem


def youtube_thumbnail(video_id: str) -> str:
    return f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"


class MediaRecommender:
    def __init__(self) -> None:
        catalog_path = Path(__file__).resolve().parents[3] / "data" / "media_catalog.json"
        with catalog_path.open("r", encoding="utf-8") as handle:
            self.catalog = json.load(handle)

    def recommend(self, emergency_type: Optional[str]) -> Optional[MediaBundle]:
        key = emergency_type if emergency_type in self.catalog else "general"
        entry = self.catalog.get(key) or self.catalog.get("general")
        if not entry:
            return None

        videos = [VideoItem(**item) for item in entry.get("videos", [])[:1]]
        images = [
            ImageItem(
                url=youtube_thumbnail(video.id),
                alt=f"{video.title} — {video.channel}",
            )
            for video in videos
        ]

        if entry.get("images"):
            images = [ImageItem(**item) for item in entry["images"]] + images

        if not images and not videos:
            return None

        return MediaBundle(images=images, videos=videos)


media_recommender = MediaRecommender()
