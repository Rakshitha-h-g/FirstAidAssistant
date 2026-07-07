"""Backend tests for severity classification, playbooks, and emergency resolution."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.emergency_resolver import emergency_resolver
from app.services.playbook import playbook_service
from app.services.severity import severity_engine, chat_service
from app.services.youtube_search import youtube_search_service


def test_severity_classification() -> None:
    cases = [
        ("Minor cut on my finger", "low"),
        ("Second degree burn on my arm", "medium"),
        ("My friend is unconscious and not responding", "critical"),
        ("Seizure", "critical"),
        ("Can you prescribe antibiotics for my infection?", "low"),
    ]

    for message, expected in cases:
        result = severity_engine.classify(message)
        assert result["severity"] == expected, f"{message}: expected {expected}, got {result['severity']}"
        print(f"PASS severity: {message[:40]}... -> {result['severity']}")


def test_emergency_type_resolution() -> None:
    cases = [
        ("Seizure", "seizures"),
        ("Heart attack", "heart_attack"),
        ("My dad has chest pain", "heart_attack"),
        ("Low BP and feeling faint", "hypotension"),
        ("Low blood pressure", "hypotension"),
        ("Suspected stroke slurred speech", "stroke"),
        ("Asthma attack can't breathe", "asthma_attack"),
        ("Diabetic low blood sugar", "hypoglycemia"),
        ("Person in shock after injury", "shock"),
    ]

    for message, expected in cases:
        result = emergency_resolver.resolve(message)
        assert result == expected, f"{message}: expected {expected}, got {result}"
        print(f"PASS type: {message[:40]}... -> {result}")


def test_youtube_search_query_labels() -> None:
    hypo_label = emergency_resolver.search_label("hypotension", "low BP")
    shock_label = emergency_resolver.search_label("shock", "injury shock")
    assert "blood pressure" in hypo_label or "hypotension" in hypo_label
    assert "shock" in shock_label
    print("PASS youtube: search labels differ by emergency type")


async def test_youtube_search_builds_query() -> None:
    result = await youtube_search_service.search_for_emergency("low blood pressure", "hypotension")
    if result is None:
        print("PASS youtube: no API key configured (expected in dev)")
    else:
        assert len(result.videos) == 1
        print(f"PASS youtube: returned video {result.videos[0].title}")


async def test_chat_contextual_responses() -> None:
    seizure = await chat_service.generate_response("Seizure")
    assert seizure.severity == "critical"
    assert seizure.emergency_type == "seizures"
    assert seizure.emergency_title == "Seizure First Aid"
    print("PASS chat: seizure scenario")

    hypo = await chat_service.generate_response("Low blood pressure feeling weak")
    assert hypo.emergency_type == "hypotension"
    assert hypo.emergency_title == "Low Blood Pressure First Aid"
    steps_text = " ".join(hypo.steps).lower()
    assert "salt" in steps_text or "ors" in steps_text or "sweet" in steps_text or "fluid" in steps_text
    print("PASS chat: low BP / hypotension with fluid advice")

    snake = await chat_service.generate_response("Snake bite on leg")
    assert snake.emergency_type == "snake_bite"
    assert snake.emergency_title == "Snake Bite First Aid"
    steps_text = " ".join(snake.steps).lower()
    assert "tourniquet" in steps_text or "immobil" in steps_text or "calm" in steps_text
    assert not any("_fully_explicitly" in step for step in snake.steps)
    if snake.media and snake.media.videos:
        assert snake.media.videos[0].id != "I-p_YnvOs-0"
    print("PASS chat: snake bite with clean playbook steps")

    heart = await chat_service.generate_response("Heart attack")
    assert heart.emergency_type == "heart_attack"
    print("PASS chat: heart attack scenario")

    refusal = await chat_service.generate_response("Can you prescribe antibiotics for me?")
    assert refusal.severity == "low"
    assert refusal.call_emergency is False
    print("PASS chat: prescription refusal")


def test_playbook_coverage() -> None:
    for emergency_type in [
        "seizures",
        "cpr",
        "heart_attack",
        "hypotension",
        "stroke",
        "shock",
        "hypoglycemia",
        "burns",
        "choking",
        "general",
    ]:
        playbook = playbook_service.get(emergency_type)
        assert playbook is not None
        assert playbook["steps"]
    print("PASS playbooks: major emergency types covered")


if __name__ == "__main__":
    test_severity_classification()
    test_emergency_type_resolution()
    test_youtube_search_query_labels()
    test_playbook_coverage()
    asyncio.run(test_youtube_search_builds_query())
    asyncio.run(test_chat_contextual_responses())
    print("\nAll tests passed.")
