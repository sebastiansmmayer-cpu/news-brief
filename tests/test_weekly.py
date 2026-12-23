from datetime import date

from newsbrief.render import render_brief
from newsbrief.topic import Topic
from newsbrief.weekly import collect, parse_page, to_compact

TEMPLATE = "<html>{{TITLE}}{{DATE}}{{TLDR}}{{ITEMS}}{{ARCHIVE_LINK}}</html>"


def _page(items, more=()):
    topic = Topic(slug="ai", name="AI", keywords=[], feeds=[], sections=["Try it", "Know it"])
    return render_brief(topic, {"tldr": ["x"], "items": list(items), "more": list(more)}, "d", TEMPLATE)


def test_parse_page_reads_cards_sections_and_more():
    html = _page([{"title": "Tool A", "summary": "Why | it matters.", "url": "https://a.com/1", "source": "A",
                   "label": "Models", "section": "Try it"},
                  {"title": "Law B", "summary": "Rules.", "url": None, "source": "B", "label": "Policy",
                   "section": "Know it"}],
                 [{"title": "Side C", "summary": "Small.", "url": "https://c.com", "source": "C"}])
    s = parse_page(html)
    assert [(x["kind"], x["section"], x["title"]) for x in s] == [
        ("main", "Try it", "Tool A"), ("main", "Know it", "Law B"), ("more", "", "Side C")]
    assert s[0]["label"] == "Models" and s[0]["url"] == "https://a.com/1"
    assert s[1]["url"] == "" and s[2]["meta"].startswith("C")
    line = to_compact([{"day": "2026-12-20", **s[0]}]).split("\n")[0]
    assert line.split("|") == ["2026-12-20", "main", "Try it", "Models", "Tool A", "Why / it matters.",
                               "https://a.com/1", "A"]


def test_collect_keeps_only_last_days_and_drops_duplicates(tmp_path):
    item = {"title": "Same story", "summary": "s", "url": "https://x.com", "source": "X", "section": "Try it"}
    for d in ("2026-12-10", "2026-12-18", "2026-12-20"):
        (tmp_path / f"{d}.html").write_text(_page([item]), encoding="utf-8")
    (tmp_path / "archive.html").write_text("<html></html>", encoding="utf-8")
    out = collect(tmp_path, date(2026, 12, 20), days=7)
    assert [x["day"] for x in out] == ["2026-12-18"]
