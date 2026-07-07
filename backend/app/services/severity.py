from __future__ import annotations

import json
import re
from typing import Any, Optional

from app.config import settings
from app.models.schemas import ChatResponse, MEDICAL_DISCLAIMER
from app.prompts.system import REFUSAL_PROMPT, SEVERITY_HINTS, build_system_prompt
from app.services.emergency_resolver import (
    CRITICAL_KEYWORDS,
    MEDIUM_KEYWORDS,
    emergency_resolver,
)
from app.services.ollama_client import ollama_client
from app.services.playbook import playbook_service
from app.services.rag import rag_service
from app.services.web_search import web_search_service
from app.services.youtube_search import youtube_search_service

REFUSAL_KEYWORDS = [
    "prescribe",
    "prescription",
    "diagnose",
    "diagnosis",
    "what disease",
    "what medication should i take",
    "antibiotics for",
]


class SeverityEngine:
    def classify(self, message: str) -> dict[str, Any]:
        text = message.lower()
        emergency_type = emergency_resolver.resolve(message)

        if any(keyword in text for keyword in CRITICAL_KEYWORDS):
            return {
                "severity": "critical",
                "emergency_type": emergency_type,
                "call_emergency": True,
            }

        if any(keyword in text for keyword in MEDIUM_KEYWORDS):
            return {
                "severity": "medium",
                "emergency_type": emergency_type,
                "call_emergency": False,
            }

        return {
            "severity": "low",
            "emergency_type": emergency_type,
            "call_emergency": False,
        }


severity_engine = SeverityEngine()


class ChatService:
    async def generate_response(
        self,
        message: str,
        history: Optional[list[dict[str, str]]] = None,
        language: str = "en",
    ) -> ChatResponse:
        history = history or []
        text = message.strip()
        if not text:
            return self._fallback_response(
                "Please describe the injury or emergency so I can help.",
                severity="low",
            )

        if any(keyword in text.lower() for keyword in REFUSAL_KEYWORDS):
            return await self._handle_refusal(text, language)

        classification = severity_engine.classify(text)
        resolved_type = emergency_resolver.resolve(text) or classification.get("emergency_type")

        web_snippets = await web_search_service.fetch_snippets(text, emergency_type=resolved_type)
        has_web_context = len(web_snippets) > 0

        context_chunks = await rag_service.retrieve(text, top_k=3)
        context_parts = [
            f"[{chunk['category']}] {chunk['content']}" for chunk in context_chunks
        ]
        if web_snippets:
            context_parts.append("WEB REFERENCE:\n" + "\n".join(web_snippets))

        context_text = "\n\n---\n\n".join(context_parts) or (
            "Use safe general first-aid guidance and recommend professional help when unsure."
        )

        history_text = "\n".join(
            f"{item['role'].upper()}: {item['content']}" for item in history[-6:]
        )

        prompt = f"""{SEVERITY_HINTS}

REFERENCE CONTEXT:
{context_text}

CONVERSATION HISTORY:
{history_text or 'None'}

USER MESSAGE:
{text}

Detected severity hint: {classification['severity']}
Detected emergency type hint: {resolved_type or 'unknown'}
Respond in language: {language}
"""

        system = build_system_prompt(settings.emergency_number)
        used_ollama = False
        parsed: dict[str, Any]

        try:
            raw = await ollama_client.generate(prompt=prompt, system=system)
            parsed = self._parse_json(raw)
            used_ollama = True
            parsed = playbook_service.merge_with_model(
                parsed,
                classification,
                text,
                prefer_model=has_web_context or used_ollama,
            )
        except Exception:
            parsed = self._build_fallback_from_classification(text, classification)

        severity = parsed.get("severity", classification["severity"])
        if severity not in {"low", "medium", "critical"}:
            severity = classification["severity"]

        emergency_type = playbook_service.resolve_type(text, classification)
        call_emergency = bool(parsed.get("call_emergency", classification["call_emergency"]))
        if classification["severity"] == "critical":
            call_emergency = True
            severity = "critical"

        media = await youtube_search_service.search_for_emergency(text, emergency_type)
        if media is None:
            from app.services.media_recommender import media_recommender

            media = media_recommender.recommend(emergency_type)
        playbook = playbook_service.get(emergency_type)

        return ChatResponse(
            reply=parsed.get("reply", "Stay calm. Follow the steps below and seek help if needed."),
            severity=severity,
            emergency_type=emergency_type,
            emergency_title=parsed.get("emergency_title") or (playbook["title"] if playbook else None),
            steps=parsed.get("steps", []),
            dos=parsed.get("dos", []),
            donts=parsed.get("donts", []),
            seek_help_when=parsed.get(
                "seek_help_when",
                "Seek professional medical help if symptoms worsen or you are unsure.",
            ),
            call_emergency=call_emergency,
            media=media,
            disclaimer=MEDICAL_DISCLAIMER,
        )

    async def _handle_refusal(self, message: str, language: str) -> ChatResponse:
        prompt = f"{REFUSAL_PROMPT}\n\nUser message: {message}\nLanguage: {language}"
        try:
            raw = await ollama_client.generate(prompt=prompt)
            parsed = self._parse_json(raw)
        except Exception:
            parsed = playbook_service.build_response(message, {"severity": "low", "call_emergency": False}, "general")

        media = await youtube_search_service.search_for_emergency(message, "general")
        if media is None:
            from app.services.media_recommender import media_recommender

            media = media_recommender.recommend("general")

        return ChatResponse(
            reply=parsed.get(
                "reply",
                "I can only provide general first-aid guidance. Please consult a healthcare professional.",
            ),
            severity="low",
            emergency_type="general",
            emergency_title=parsed.get("emergency_title", "First Aid Guidance"),
            steps=parsed.get("steps", []),
            dos=parsed.get("dos", []),
            donts=parsed.get("donts", []),
            seek_help_when=parsed.get("seek_help_when", ""),
            call_emergency=False,
            media=media,
            disclaimer=MEDICAL_DISCLAIMER,
        )

    def _parse_json(self, raw: str) -> dict[str, Any]:
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\n?", "", cleaned)
            cleaned = re.sub(r"\n?```$", "", cleaned)
        return json.loads(cleaned)

    def _build_fallback_from_classification(self, message: str, classification: dict[str, Any]) -> dict[str, Any]:
        return playbook_service.build_response(message, classification)

    def _fallback_response(self, reply: str, severity: str = "low") -> ChatResponse:
        return ChatResponse(
            reply=reply,
            severity=severity,  # type: ignore[arg-type]
            emergency_type="general",
            emergency_title="First Aid Guidance",
            disclaimer=MEDICAL_DISCLAIMER,
        )


chat_service = ChatService()
