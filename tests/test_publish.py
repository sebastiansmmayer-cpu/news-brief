import json
from datetime import datetime, timezone
from pathlib import Path

from newsbrief.publish import publish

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
    r = publish("bmw", p, NOW, tmp_path, send=False)
    d = tmp_path / "docs"
    assert (d / "bmw" / "2026-12-05.html").exists()
    assert (d / "bmw" / "index.html").read_text(encoding="utf-8") == (d / "bmw" / "2026-12-05.html").read_text(encoding="utf-8")
    assert (d / "bmw" / "archive.html").exists() and (d / ".nojekyll").exists()
    st = json.loads((tmp_path / "state" / "bmw.json").read_text(encoding="utf-8"))
    assert len(st["seen"]) == 2 and st["last_run"]
    assert r == {"page_url": "https://u.github.io/news-brief/bmw/", "count": 2, "ntfy_status": None}


def test_publish_home_lists_all_topics(tmp_path):
    p = setup_root(tmp_path)
    publish("bmw", p, NOW, tmp_path, send=False)
    publish("ai", p, NOW, tmp_path, send=False)
    home = (tmp_path / "docs" / "index.html").read_text(encoding="utf-8")
    assert 'href="bmw/"' in home and 'href="ai/"' in home
