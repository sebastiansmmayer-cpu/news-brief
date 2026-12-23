from datetime import datetime, timedelta, timezone

from newsbrief.state import (fingerprint, is_seen, load_state, normalize_url, prune, record,
                             save_state, window_start)

NOW = datetime(2026, 12, 4, 7, 0, tzinfo=timezone.utc)


def test_window_first_run():
    assert window_start({"last_run": None, "seen": []}, NOW) == NOW - timedelta(hours=24)


def test_window_uses_last_run():
    st = {"last_run": (NOW - timedelta(hours=24)).isoformat(), "seen": []}
    assert window_start(st, NOW) == NOW - timedelta(hours=30)  # 6h overlap for late-indexed articles


def test_window_capped_at_72h():
    st = {"last_run": (NOW - timedelta(days=10)).isoformat(), "seen": []}
    assert window_start(st, NOW) == NOW - timedelta(hours=72)


def test_seen_by_normalized_url():
    st = {"last_run": None, "seen": []}
    record(st, [{"url": "https://www.x.com/a/?utm_source=t#frag", "title": "Something else entirely"}], NOW)
    assert is_seen(st, {"url": "https://x.com/a", "title": "Unrelated headline here"})
    assert normalize_url("https://WWW.X.com/a/?utm_medium=a&id=5&fbclid=z") == "//x.com/a?id=5"


def test_seen_by_title_fingerprint():
    st = {"last_run": None, "seen": []}
    record(st, [{"url": "https://a.com/1", "title": "BMW unveils Neue Klasse SUV!"}], NOW)
    assert fingerprint("BMW unveils Neue Klasse SUV!") == fingerprint("BMW Unveils Neue-Klasse SUV")
    assert is_seen(st, {"url": "https://b.com/2", "title": "BMW Unveils Neue-Klasse SUV"})
    assert not is_seen(st, {"url": "https://b.com/3", "title": "Audi cuts jobs in Ingolstadt"})


def test_fingerprint_handles_umlauts():
    assert fingerprint("Zulassung für Fahrzeuge") == fingerprint("zulassung fur fahrzeuge")


def test_prune_drops_old():
    st = {"last_run": None, "seen": [
        {"url": "u1", "fp": "a", "at": (NOW - timedelta(days=31)).isoformat()},
        {"url": "u2", "fp": "b", "at": (NOW - timedelta(days=29)).isoformat()},
    ]}
    prune(st, NOW)
    assert [e["url"] for e in st["seen"]] == ["u2"]


def test_record_sets_last_run():
    st = {"last_run": None, "seen": []}
    record(st, [], NOW)
    assert st["last_run"] == NOW.isoformat()


def test_load_missing_and_roundtrip(tmp_path):
    p = tmp_path / "s.json"
    st = load_state(p)
    assert st == {"last_run": None, "seen": []}
    record(st, [{"url": "https://a.com/ü", "title": "Für alle"}], NOW)
    save_state(p, st)
    assert load_state(p) == st


def test_summary_only_items_do_not_match_by_url():
    st = {"last_run": None, "seen": []}
    record(st, [{"url": None, "title": "First paywalled story about tariffs"}], NOW)
    assert not is_seen(st, {"url": None, "title": "Second different story about batteries"})


def test_record_also_remembers_original_feed_title_and_url():
    st = {"last_run": None, "seen": []}
    record(st, [{"url": "https://free.com/x", "title": "Rewritten English headline",
                 "orig_url": "https://news.google.com/rss/articles/ABC", "orig_title": "BMW kündigt Werk an"}], NOW)
    assert is_seen(st, {"url": "https://news.google.com/rss/articles/ABC", "title": "zzz other"})
    assert is_seen(st, {"url": "https://x.com/q", "title": "BMW kündigt Werk an"})


def test_seen_by_near_identical_title():
    st = {"last_run": None, "seen": []}
    record(st, [{"url": "https://a.com/1", "title": "OpenAI releases GPT-6 model"}], NOW)
    assert is_seen(st, {"url": "https://b.com/2", "title": "OpenAI releases its GPT-6 model"})


def test_seen_ignores_scheme():
    st = {"last_run": None, "seen": []}
    record(st, [{"url": "https://x.com/a", "title": "Something"}], NOW)
    assert is_seen(st, {"url": "http://x.com/a", "title": "Totally different words"})


def test_window_days_for_weekly_topics():
    assert window_start({"last_run": None, "seen": []}, NOW, 7) == NOW - timedelta(days=7)
    st = {"last_run": (NOW - timedelta(days=7)).isoformat(), "seen": []}
    assert window_start(st, NOW, 7) == NOW - timedelta(days=7)  # overlap capped at 7 days
    st = {"last_run": (NOW - timedelta(days=30)).isoformat(), "seen": []}
    assert window_start(st, NOW, 7) == NOW - timedelta(days=7)
