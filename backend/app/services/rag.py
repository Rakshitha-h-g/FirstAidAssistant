from __future__ import annotations

import math
from pathlib import Path

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config import settings
from app.services.ollama_client import ollama_client


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


class RAGService:
    def __init__(self) -> None:
        self.client: AsyncIOMotorClient | None = None
        self.db: AsyncIOMotorDatabase | None = None
        self.knowledge_dir = Path(__file__).resolve().parents[3] / "knowledge"

    async def connect(self) -> None:
        try:
            self.client = AsyncIOMotorClient(settings.mongodb_uri, serverSelectionTimeoutMS=2000)
            self.db = self.client[settings.mongodb_db]
            await self.client.admin.command("ping")
        except Exception:
            self.client = None
            self.db = None

    async def close(self) -> None:
        if self.client:
            self.client.close()
            self.client = None
            self.db = None

    async def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        if self.db is None:
            await self.connect()

        if self.db is None:
            return self._fallback_local_chunks(query, top_k)

        try:
            query_embedding = await ollama_client.embed(query)
            cursor = self.db.knowledge_chunks.find({})
            chunks = await cursor.to_list(length=1000)
        except Exception:
            return self._fallback_local_chunks(query, top_k)

        if not chunks:
            return self._fallback_local_chunks(query, top_k)

        scored = []
        for chunk in chunks:
            score = cosine_similarity(query_embedding, chunk.get("embedding", []))
            scored.append((score, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            {
                "category": item[1]["category"],
                "content": item[1]["content"],
                "score": item[0],
            }
            for item in scored[:top_k]
        ]

    def _fallback_local_chunks(self, query: str, top_k: int) -> list[dict]:
        query_terms = set(query.lower().split())
        chunks: list[dict] = []

        for md_file in self.knowledge_dir.glob("*.md"):
            content = md_file.read_text(encoding="utf-8")
            category = md_file.stem
            sections = [section.strip() for section in content.split("\n## ") if section.strip()]
            for section in sections:
                score = sum(1 for term in query_terms if term in section.lower())
                if score > 0:
                    chunks.append({"category": category, "content": section, "score": score})

        chunks.sort(key=lambda item: item["score"], reverse=True)
        return chunks[:top_k] if chunks else [
            {
                "category": "general",
                "content": "If unsure about any medical situation, call emergency services and seek professional help.",
                "score": 0,
            }
        ]


rag_service = RAGService()
