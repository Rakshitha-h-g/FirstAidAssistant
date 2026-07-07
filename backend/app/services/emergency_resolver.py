from __future__ import annotations

from typing import Optional

# Ordered longest-first so "heart attack" matches before "heart"
TYPE_KEYWORDS: list[tuple[str, str]] = [
    ("low blood pressure", "hypotension"),
    ("low blood sugar", "hypoglycemia"),
    ("blood pressure low", "hypotension"),
    ("heart attack", "heart_attack"),
    ("cardiac arrest", "cpr"),
    ("not breathing", "cpr"),
    ("not responding", "cpr"),
    ("no pulse", "cpr"),
    ("chest pain", "heart_attack"),
    ("heat stroke", "heat_stroke"),
    ("snake bite", "snake_bite"),
    ("allergic reaction", "allergic_reactions"),
    ("asthma attack", "asthma_attack"),
    ("near drowning", "drowning"),
    ("head injury", "head_injury"),
    ("eye injury", "eye_injury"),
    ("electric shock", "electric_shock"),
    ("slurred speech", "stroke"),
    ("face drooping", "stroke"),
    ("twisted ankle", "sprains"),
    ("nose bleed", "nosebleed"),
    ("nosebleed", "nosebleed"),
    ("convulsion", "seizures"),
    ("anaphylaxis", "allergic_reactions"),
    ("hypoglycemia", "hypoglycemia"),
    ("hypotension", "hypotension"),
    ("hyperventilating", "hyperventilation"),
    ("low bp", "hypotension"),
    ("unconscious", "cpr"),
    ("electrocuted", "electric_shock"),
    ("overdose", "poisoning"),
    ("poisoning", "poisoning"),
    ("drowning", "drowning"),
    ("concussion", "head_injury"),
    ("fracture", "fractures"),
    ("bleeding", "cuts_bleeding"),
    ("seizure", "seizures"),
    ("choking", "choking"),
    ("wheezing", "asthma_attack"),
    ("diabetic", "hypoglycemia"),
    ("sprain", "sprains"),
    ("fainted", "fainting"),
    ("fainting", "fainting"),
    ("allergic", "allergic_reactions"),
    ("poison", "poisoning"),
    ("stroke", "stroke"),
    ("burn", "burns"),
    ("broken", "fractures"),
    ("snake", "snake_bite"),
    ("electric", "electric_shock"),
    ("faint", "fainting"),
    ("allerg", "allergic_reactions"),
    ("chok", "choking"),
    ("bleed", "cuts_bleeding"),
    ("cut", "cuts_bleeding"),
    ("cpr", "cpr"),
    ("shock", "shock"),
]

CRITICAL_KEYWORDS = [
    "unconscious",
    "not breathing",
    "no pulse",
    "chest pain",
    "heart attack",
    "anaphylaxis",
    "can't breathe",
    "cannot breathe",
    "severe bleeding",
    "choking",
    "not responding",
    "cardiac arrest",
    "seizure",
    "convulsion",
    "heat stroke",
    "electrocuted",
    "stroke",
    "drowning",
    "overdose",
    "asthma attack",
]

MEDIUM_KEYWORDS = [
    "burn",
    "bleeding",
    "fracture",
    "broken bone",
    "allergic",
    "fainted",
    "snake bite",
    "deep cut",
    "hypoglycemia",
    "low blood sugar",
    "low blood pressure",
    "low bp",
    "hypotension",
    "sprain",
    "nosebleed",
    "head injury",
    "poison",
    "hyperventilating",
    "wheezing",
]

CURATED_TYPES = frozenset(
    {
        "seizures",
        "cpr",
        "heart_attack",
        "burns",
        "cuts_bleeding",
        "fractures",
        "choking",
        "snake_bite",
        "electric_shock",
        "heat_stroke",
        "fainting",
        "allergic_reactions",
        "stroke",
        "shock",
        "hypotension",
        "hypoglycemia",
        "asthma_attack",
        "poisoning",
        "drowning",
        "head_injury",
        "nosebleed",
        "sprains",
        "eye_injury",
        "hyperventilation",
    }
)

SEARCH_LABELS: dict[str, str] = {
    "heart_attack": "heart attack",
    "cuts_bleeding": "severe bleeding cuts",
    "allergic_reactions": "anaphylaxis allergic reaction",
    "electric_shock": "electric shock",
    "heat_stroke": "heat stroke",
    "snake_bite": "snake bite",
    "head_injury": "head injury concussion",
    "eye_injury": "eye injury first aid",
    "hypoglycemia": "diabetic low blood sugar hypoglycemia",
    "hypotension": "low blood pressure hypotension dizziness treatment",
    "asthma_attack": "asthma attack breathing",
    "hyperventilation": "hyperventilation breathing fast",
    "shock": "medical shock injury bleeding",
    "stroke": "stroke FAST signs",
    "drowning": "drowning CPR rescue",
    "poisoning": "poisoning first aid",
}


class EmergencyResolver:
    def resolve(self, message: str) -> Optional[str]:
        text = message.lower().strip()
        for keyword, emergency_type in TYPE_KEYWORDS:
            if keyword in text:
                return emergency_type
        return None

    def search_label(self, emergency_type: Optional[str], user_message: str) -> str:
        if emergency_type and emergency_type in SEARCH_LABELS:
            return SEARCH_LABELS[emergency_type]
        if emergency_type and emergency_type != "general":
            return emergency_type.replace("_", " ")
        cleaned = user_message.strip()
        if len(cleaned) > 80:
            cleaned = cleaned[:80]
        return cleaned or "medical emergency"

    def is_curated(self, emergency_type: Optional[str]) -> bool:
        return bool(emergency_type and emergency_type in CURATED_TYPES)


emergency_resolver = EmergencyResolver()
