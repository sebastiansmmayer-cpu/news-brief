import urllib.error
from pathlib import Path

from newsbrief import feeds
from newsbrief.feeds import fetch_feeds, parse_feed

FX = Path(__file__).parent / "fixtures"


def test_parse_google_news_rss():
    items = parse_feed((FX / "googlenews.xml").read_bytes())
    assert len(items) == 2
    a = items[0]
    assert a["title"] == "The BMW iX Is Dead"
    assert a["source"] == "Motor1.com"
    assert a["source_url"] == "https://www.motor1.com"
    assert a["url"].startswith("https://news.google.com/")
    assert a["snippet"] == ""  # GN description only repeats title + source
    assert a["published"].startswith("2026-12-04T06:52:28")


def test_parse_bing_unwraps_link_and_cleans():
    (b,) = parse_feed((FX / "bing.xml").read_bytes())
    assert b["url"] == "https://www.example.de/auto/bmw-zulassung"
    assert b["title"] == "Zulassung für Fahrzeuge: BMW neu"
    assert b["source"] == "GIGA via MSN"
    assert b["snippet"].startswith("Lego und BMW")


def test_parse_atom():
    (e,) = parse_feed((FX / "atom.xml").read_bytes())
    assert e["url"] == "https://www.theverge.com/ai/1/openai-model"
    assert e["source"] == "The Verge AI"
    assert e["snippet"] == "OpenAI released a model that does things."
    assert e["published"].startswith("2026-12-04T11:00:00")  # normalized to UTC


def test_snippet_stripped_and_truncated():
    long = "<p>" + "word " * 100 + "</p>"
    s = feeds.clean_snippet(long, title="t")
    assert "<" not in s and len(s) <= 200


def test_gather_skips_broken_feed(monkeypatch, capsys):
    good = (FX / "atom.xml").read_bytes()

    def fake(url, timeout):
        if "bad" in url:
            raise urllib.error.URLError("down")
        if "garbage" in url:
            return b"<html>not xml"
        return good
    monkeypatch.setattr(feeds, "_download", fake)
    out = fetch_feeds(["https://bad.example/rss", "https://garbage.example/rss", "https://ok.example/rss"])
    assert len(out) == 1
    err = capsys.readouterr().err
    assert err.count("warn: feed failed") == 2


def test_gather_timeout(monkeypatch):
    seen = {}

    def fake(url, timeout):
        seen["timeout"] = timeout
        raise TimeoutError()
    monkeypatch.setattr(feeds, "_download", fake)
    assert fetch_feeds(["https://slow.example/rss"]) == []
    assert seen["timeout"] == 10
