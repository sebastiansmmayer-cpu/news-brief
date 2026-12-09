import json
from datetime import datetime, timezone
from pathlib import Path

from newsbrief import publish as pub
from newsbrief.publish import notify, publish

REAL = Path(__file__).resolve().parent.parent
NOW = datetime(2026, 12, 4, 23, 30, tzinfo=timezone.utc)  # already 5 Dec in Berlin


def setup_root(tmp_path):
    (tmp_path / "topics").mkdir()
    for slug, name in (("bmw", "BMW"), ("ai", "AI")):
        (tmp_path / "topics" / f"{slug}.md").write_text(
            f'+++\nname = "{name}"\nkeywords = []\nfeeds = ["x"]\nntfy_topic = "newsbrief-{slug}-0123456789ab"\n+++\n', encoding="utf-8")
    sk = tmp_path / ".claude" / "skills" / "news-brief"
    sk.mkdir(parents=True)
    (sk / "template.html").write_text((REAL / ".claude/skills/news-brief/template.html").read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "site.toml").write_text('base_url = "https://u.github.io/news-brief"\n', encoding="utf-8")
    p = tmp_path / "picks.json"
    p.write_text(json.dumps({"tldr": ["t"], "items": [
        {"title": "BMW opens plant", "url": "https://a.com/1", "source": "A", "published": "2026-12-04T06:00:00+00:00", "summary": "s"},
        {"title": "Paywalled story", "url": None, "source": "FT", "published": "2026-12-04T05:00:00+00:00", "summary": "s"}]}),
        encoding="utf-8")
    return p


def test_publish_writes_files_and_state(tmp_path):
    p = setup_root(tmp_path)
    r = publish("bmw", p, NOW, tmp_path)
    d = tmp_path / "docs"
    assert (d / "bmw" / "2026-12-05.html").exists()
    assert (d / "bmw" / "index.html").read_text(encoding="utf-8") == (d / "bmw" / "2026-12-05.html").read_text(encoding="utf-8")
    assert (d / "bmw" / "archive.html").exists() and (d / ".nojekyll").exists()
    st = json.loads((tmp_path / "state" / "bmw.json").read_text(encoding="utf-8"))
    assert len(st["seen"]) == 2 and st["last_run"]
    assert r == {"page_url": "https://u.github.io/news-brief/bmw/", "count": 2}


def test_publish_home_lists_all_topics(tmp_path):
    p = setup_root(tmp_path)
    publish("bmw", p, NOW, tmp_path)
    home = (tmp_path / "docs" / "index.html").read_text(encoding="utf-8")
    assert 'href="bmw/"' in home and 'href="ai/"' in home


def test_home_is_stable_across_runs(tmp_path):
    p = setup_root(tmp_path)
    publish("bmw", p, NOW, tmp_path)
    first = (tmp_path / "docs" / "index.html").read_text(encoding="utf-8")
    publish("ai", p, NOW, tmp_path)
    assert (tmp_path / "docs" / "index.html").read_text(encoding="utf-8") == first  # no push conflicts between topics


def test_notify_uses_local_topic_and_page_url(tmp_path, monkeypatch):
    p = setup_root(tmp_path)
    (tmp_path / "ntfy.local.toml").write_text('bmw = "newsbrief-bmw-0123456789ab"\n', encoding="utf-8")
    monkeypatch.delenv("NEWSBRIEF_NTFY_BMW", raising=False)
    sent = {}
    monkeypatch.setattr(pub, "send_ntfy", lambda payload: sent.update(payload) or 200)
    assert notify("bmw", p, tmp_path) == 200
    assert sent["topic"] == "newsbrief-bmw-0123456789ab"
    assert sent["click"] == "https://u.github.io/news-brief/bmw/"


def test_notify_without_topic_skips(tmp_path, monkeypatch, capsys):
    p = setup_root(tmp_path)
    monkeypatch.delenv("NEWSBRIEF_NTFY_BMW", raising=False)
    monkeypatch.setattr(pub, "send_ntfy", lambda payload: 1 / 0)
    assert notify("bmw", p, tmp_path) is None
    assert "no ntfy topic" in capsys.readouterr().err


EVENING = datetime(2026, 12, 5, 19, 0, tzinfo=timezone.utc)  # 20:00 in Berlin


def test_evening_run_keeps_morning_page(tmp_path):
    p = setup_root(tmp_path)
    publish("bmw", p, datetime(2026, 12, 5, 7, 0, tzinfo=timezone.utc), tmp_path)
    morning = (tmp_path / "docs" / "bmw" / "2026-12-05.html").read_text(encoding="utf-8")
    publish("bmw", p, EVENING, tmp_path)
    d = tmp_path / "docs" / "bmw"
    assert (d / "2026-12-05.html").read_text(encoding="utf-8") == morning
    evening = (d / "2026-12-05-evening.html").read_text(encoding="utf-8")
    assert (d / "index.html").read_text(encoding="utf-8") == evening
    assert "Saturday, 5 December · Evening" in evening
    archive = (d / "archive.html").read_text(encoding="utf-8")
    assert archive.index("2026-12-05-evening.html") < archive.index('"2026-12-05.html"')


def test_publish_records_more_items_and_date_label(tmp_path):
    p = setup_root(tmp_path)
    data = json.loads(p.read_text(encoding="utf-8"))
    data["more"] = [{"title": "Side story", "url": "https://c.com/3", "source": "C", "published": "2026-12-05T06:00:00+00:00", "summary": "s"}]
    p.write_text(json.dumps(data), encoding="utf-8")
    r = publish("bmw", p, datetime(2026, 12, 9, 7, 0, tzinfo=timezone.utc), tmp_path)
    st = json.loads((tmp_path / "state" / "bmw.json").read_text(encoding="utf-8"))
    assert len(st["seen"]) == 3 and r["count"] == 2
    page = (tmp_path / "docs" / "bmw" / "2026-12-09.html").read_text(encoding="utf-8")
    assert "Wednesday, 9 December · Morning" in page
