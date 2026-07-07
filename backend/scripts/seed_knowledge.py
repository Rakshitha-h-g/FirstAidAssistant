"""Seed first-aid knowledge chunks into MongoDB with Ollama embeddings."""

import asyncio
import re
import sys
from pathlib import Path

from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings
from app.services.ollama_client import ollama_client


KNOWLEDGE_DIR = Path(__file__).resolve().parents[2] / "knowledge"


def chunk_markdown(content: str, category: str, source: str) -> list[dict]:
    sections = re.split(r"\n## ", content)
    chunks: list[dict] = []

    for index, section in enumerate(sections):
        section = section.strip()
        if not section:
            continue

        if not section.startswith("#"):
            section = f"## {section}"

        severity_hint = "low"
        lower = section.lower()
        if "critical" in lower or "life-threatening" in lower:
            severity_hint = "critical"
        elif "medium" in lower or "moderate" in lower:
            severity_hint = "medium"

        chunks.append(
            {
                "category": category,
                "content": section[:2000],
                "severity_hint": severity_hint,
                "source": source,
                "chunk_index": index,
            }
        )

    return chunks


async def seed() -> None:
    client = AsyncIOMotorClient(settings.mongodb_uri)
    db = client[settings.mongodb_db]

    await db.knowledge_chunks.delete_many({})

    total = 0
    for md_file in sorted(KNOWLEDGE_DIR.glob("*.md")):
        category = md_file.stem
        content = md_file.read_text(encoding="utf-8")
        chunks = chunk_markdown(content, category, md_file.name)

        for chunk in chunks:
            embedding = await ollama_client.embed(chunk["content"])
            chunk["embedding"] = embedding
            await db.knowledge_chunks.insert_one(chunk)
            total += 1
            print(f"Seeded {category} chunk {chunk['chunk_index']}")

    await db.knowledge_chunks.create_index("category")
    print(f"Done. Seeded {total} knowledge chunks.")
    client.close()


if __name__ == "__main__":
    asyncio.run(seed())
