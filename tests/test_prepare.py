from datetime import datetime, timedelta, timezone

from newsbrief.prepare import prepare, to_compact
from newsbrief.state import record
from newsbrief.topic import Topic

NOW = datetime(2026, 12, 4, 7, 0, tzinfo=timezone.utc)
T = Topic(slug="bmw", name="BMW", keywords=[], feeds=[], ntfy_topic="x" * 16, exclude=["used car"])
PW = ["ft.com"]


def c(title, url="https://a.com/1", hours=1, **kw):
    d = {"title": title, "url": url, "source": "A", "source_url": "", "snippet": "",
         "published": (NOW - timedelta(hours=hours)).isoformat()}
    d.update(kw)
    return d


def empty():
    return {"last_run": None, "seen": []}


def test_prepare_drops_old_and_seen():
    st = empty()
    record(st, [{"url": "https://a.com/seen", "title": "Old story already sent"}], NOW - timedelta(days=1))
    st["last_run"] = None
    out = prepare([c("Fresh news about batteries", "https://a.com/2"),
                   c("Ancient news about engines", "https://a.com/3", hours=30),
                   c("Old story already sent", "https://b.com/x")], T, st, PW, NOW)
    assert [o["title"] for o in out] == ["Fresh news about batteries"]


def test_prepare_exclude_terms():
    out = prepare([c("Great USED CAR deals on BMW", "https://a.com/u"), c("BMW opens plant", "https://a.com/p")],
                  T, empty(), PW, NOW)
    assert [o["title"] for o in out] == ["BMW opens plant"]


def test_prepare_merges_duplicates_prefers_free():
    out = prepare([c("BMW sales fall sharply", "https://www.ft.com/x", hours=1),
                   c("BMW Sales Fall Sharply!", "https://free.com/y", hours=2)], T, empty(), PW, NOW)
    assert len(out) == 1
    assert out[0]["url"] == "https://free.com/y"
    assert out[0]["paywalled"] is False


def test_prepare_merges_prefers_direct_over_google():
    out = prepare([c("BMW sales fall sharply", "https://news.google.com/rss/articles/X"),
                   c("BMW sales fall sharply", "https://free.com/y")], T, empty(), PW, NOW)
    assert len(out) == 1 and out[0]["url"] == "https://free.com/y" and out[0]["needs_resolve"] is False


def test_prepare_flags_paywalled():
    out = prepare([c("BMW quarterly sales fall", "https://news.google.com/rss/articles/D",
                     source_url="https://www.ft.com")], T, empty(), PW, NOW)
    assert out[0]["paywalled"] is True


def test_prepare_flags_google_redirects():
    out = prepare([c("The BMW iX is dead", "https://news.google.com/rss/articles/ABC")], T, empty(), PW, NOW)
    assert out[0]["needs_resolve"] is True


def test_prepare_bad_date_kept_and_flagged():
    out = prepare([c("Undated BMW story", published="not a date")], T, empty(), PW, NOW)
    assert out[0]["date_unknown"] is True


def test_gather_caps_candidates():
    items = [c(f"Headline k{i:03d} x{i:03d} y{i:03d}", f"https://a.com/{i}", hours=i % 20) for i in range(100)]
    out = prepare(items, T, empty(), PW, NOW)
    assert len(out) == 30
    assert out[0]["published"] >= out[-1]["published"]


def test_compact_line_format():
    out = prepare([c("BMW quarterly | sales", "https://news.google.com/rss/articles/D",
                     source_url="https://www.ft.com", snippet="Line\nbreak")], T, empty(), PW, NOW)
    line = to_compact(out)
    assert line == "1|A|2026-12-04 06:00|BMW quarterly / sales|Line break|PW,GN"
    assert out[0]["id"] == 1


def test_rank_by_coverage_then_recency():
    items = [c("Driver joins racing academy", "https://a.com/r", hours=1)]
    items += [c(f"BMW announces Neue Klasse production start {w}", f"https://o{n}.com/x", hours=5, source=f"S{n}")
              for n, w in enumerate(["Debrecen", "Hungary", "plant", "today"])]
    out = prepare(items, T, empty(), PW, NOW)
    assert out[0]["title"].startswith("BMW announces")
    assert out[0]["coverage"] == 4
    assert "C4" in to_compact(out).splitlines()[0]
    assert out[-1]["coverage"] == 1


def test_exclude_matches_whole_words_only():
    t = Topic(slug="b", name="B", keywords=[], feeds=[], ntfy_topic="x" * 16, exclude=["racing", "GT4"])
    out = prepare([c("BMW embracing software-defined cars", "https://a.com/1"),
                   c("Collins joins BMW M Racing Academy", "https://a.com/2"),
                   c("New GT4 contender from BMW", "https://a.com/3")], t, empty(), PW, NOW)
    assert [o["title"] for o in out] == ["BMW embracing software-defined cars"]
