import json
import re
from pathlib import Path
from typing import Any, Optional

from app.services.emergency_resolver import CURATED_TYPES, emergency_resolver

_GARBAGE_ITEM = re.compile(
    r"(call_emergency|seek_help_when|emergency_type|_fully_explicitly|_recommended|: true|: false|\btrue\b|\bfalse\b)",
    re.IGNORECASE,
)
_GARBAGE_REPLY = re.compile(r"[\"']?(steps|dos|donts|call_emergency|seek_help_when)[\"']?\s*:", re.IGNORECASE)


def _clean_text(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip()


def _is_valid_list_item(text: str) -> bool:
    cleaned = _clean_text(text)
    if len(cleaned) < 8:
        return False
    if _GARBAGE_ITEM.search(cleaned):
        return False
    if cleaned.lower() in {"true", "false", "null"}:
        return False
    return True


def _sanitize_string_list(items: Any) -> list[str]:
    if not isinstance(items, list):
        return []

    cleaned: list[str] = []
    for item in items:
        text = _clean_text(item)
        if _is_valid_list_item(text):
            cleaned.append(text)
    return cleaned


def _is_valid_reply(text: Any) -> bool:
    cleaned = _clean_text(text)
    if len(cleaned) < 20:
        return False
    if _GARBAGE_REPLY.search(cleaned):
        return False
    return True


class PlaybookService:
    def __init__(self) -> None:
        playbook_path = Path(__file__).resolve().parents[3] / "data" / "emergency_playbooks.json"
        with playbook_path.open("r", encoding="utf-8") as handle:
            self.playbooks: dict[str, dict[str, Any]] = json.load(handle)

    def get(self, emergency_type: Optional[str]) -> Optional[dict[str, Any]]:
        if not emergency_type:
            return None
        return self.playbooks.get(emergency_type) or self.playbooks.get("general")

    def resolve_type(self, message: str, classification: dict[str, Any]) -> str:
        resolved = emergency_resolver.resolve(message)
        if resolved:
            return resolved

        emergency_type = classification.get("emergency_type")
        if emergency_type:
            return emergency_type

        return "general"

    def build_response(
        self,
        message: str,
        classification: dict[str, Any],
        override_type: Optional[str] = None,
    ) -> dict[str, Any]:
        emergency_type = override_type or self.resolve_type(message, classification)
        playbook = self.get(emergency_type) or self.playbooks["general"]
        severity = classification.get("severity", "medium")
        call_emergency = bool(classification.get("call_emergency"))

        if severity == "critical":
            call_emergency = True

        return {
            "reply": playbook["reply"],
            "severity": severity,
            "emergency_type": emergency_type,
            "emergency_title": playbook["title"],
            "steps": playbook["steps"],
            "dos": playbook["dos"],
            "donts": playbook["donts"],
            "seek_help_when": playbook["seek_help_when"],
            "call_emergency": call_emergency,
        }

    def merge_with_model(
        self,
        parsed: dict[str, Any],
        classification: dict[str, Any],
        message: str,
        prefer_model: bool = True,
    ) -> dict[str, Any]:
        emergency_type = self.resolve_type(
            message,
            {
                "emergency_type": parsed.get("emergency_type") or classification.get("emergency_type"),
                **classification,
            },
        )
        playbook = self.get(emergency_type)

        merged = dict(parsed)
        merged["emergency_type"] = emergency_type

        if not playbook:
            merged["steps"] = _sanitize_string_list(merged.get("steps"))
            merged["dos"] = _sanitize_string_list(merged.get("dos"))
            merged["donts"] = _sanitize_string_list(merged.get("donts"))
            return merged

        merged["emergency_title"] = playbook["title"]

        if emergency_type in CURATED_TYPES:
            merged["steps"] = playbook["steps"]
            merged["dos"] = playbook["dos"]
            merged["donts"] = playbook["donts"]
            merged["seek_help_when"] = playbook["seek_help_when"]
            if not _is_valid_reply(merged.get("reply")):
                merged["reply"] = playbook["reply"]
            return merged

        steps = _sanitize_string_list(merged.get("steps"))
        dos = _sanitize_string_list(merged.get("dos"))
        donts = _sanitize_string_list(merged.get("donts"))
        seek_help_when = _clean_text(merged.get("seek_help_when"))

        if prefer_model:
            merged["reply"] = merged.get("reply") if _is_valid_reply(merged.get("reply")) else playbook["reply"]
            merged["steps"] = steps or playbook["steps"]
            merged["dos"] = dos or playbook["dos"]
            merged["donts"] = donts or playbook["donts"]
            merged["seek_help_when"] = seek_help_when or playbook["seek_help_when"]
            return merged

        merged["reply"] = playbook["reply"]
        merged["steps"] = playbook["steps"]
        merged["dos"] = playbook["dos"]
        merged["donts"] = playbook["donts"]
        merged["seek_help_when"] = playbook["seek_help_when"]
        return merged


playbook_service = PlaybookService()
