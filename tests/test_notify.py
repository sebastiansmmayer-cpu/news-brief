import json

from newsbrief.notify import build_ntfy
from newsbrief.topic import Topic

T = Topic(slug="bmw", name="BMW", keywords=[], feeds=[], ntfy_topic="newsbrief-bmw-abcdef123456")


def picks(n):
    return {"tldr": [], "items": [{"title": f"Story {i}", "url": None} for i in range(n)]}


def test_notify_payload_utf8():
    p = build_ntfy(T, {"tldr": [], "items": [{"title": "Zulassung für Fahrzeuge"}]}, "https://u.github.io/n/bmw/")
    body = json.dumps(p, ensure_ascii=False).encode("utf-8")
    assert "für".encode("utf-8") in body
    assert p["topic"] == "newsbrief-bmw-abcdef123456"
    assert p["click"] == "https://u.github.io/n/bmw/"
    assert p["title"] == "BMW brief · 1 items"


def test_notify_quiet_day():
    p = build_ntfy(T, picks(0), "https://x/")
    assert p["title"] == "BMW · quiet day"
    assert p["message"]


def test_notify_top3_only():
    p = build_ntfy(T, picks(7), "https://x/")
    assert p["message"].splitlines() == ["• Story 0", "• Story 1", "• Story 2", "+4 more"]
