from pathlib import Path

import pytest

from newsbrief.topic import load_topic, ntfy_topic_for

ROOT = Path(__file__).resolve().parent.parent


def write(tmp_path, name, text):
    p = tmp_path / f"{name}.md"
    p.write_text(text, encoding="utf-8")
    return p


def test_load_topic_parses_frontmatter(tmp_path):
    p = write(tmp_path, "bmw", '+++\nname = "BMW"\nkeywords = ["BMW"]\nfeeds = []\nntfy_topic = "x"\n+++\nCare about EVs.\n')
    t = load_topic(p)
    assert t.slug == "bmw"
    assert t.name == "BMW"
    assert t.guidance == "Care about EVs."
    assert t.max_items == 10
    assert t.max_candidates == 30
    assert t.deep_items == 3
    assert t.languages == ["en"]
    assert t.exclude == []


def test_load_topic_missing_required_raises(tmp_path):
    p = write(tmp_path, "x", '+++\nname = "X"\nkeywords = []\n+++\n')
    with pytest.raises(ValueError, match="feeds"):
        load_topic(p)


def test_starter_topics_contain_no_ntfy_secret():
    for f in (ROOT / "topics").glob("*.md"):
        assert "ntfy_topic" not in f.read_text(encoding="utf-8")


def test_ntfy_topic_from_env_then_local_file(tmp_path, monkeypatch):
    local = tmp_path / "ntfy.local.toml"
    local.write_text('bmw = "from-file-0123456789"\n', encoding="utf-8")
    monkeypatch.delenv("NEWSBRIEF_NTFY_BMW", raising=False)
    assert ntfy_topic_for("bmw", local) == "from-file-0123456789"
    monkeypatch.setenv("NEWSBRIEF_NTFY_BMW", "from-env-0123456789")
    assert ntfy_topic_for("bmw", local) == "from-env-0123456789"
    assert ntfy_topic_for("ai", tmp_path / "missing.toml") is None


def test_starter_topics_load():
    files = sorted((ROOT / "topics").glob("*.md"))
    assert len(files) >= 3
    for f in files:
        t = load_topic(f)
        assert 1 <= t.max_items <= 10
        assert t.feeds or t.slug.endswith("-weekly")  # weekly reviews read pages, not feeds


def test_automotive_topic_has_sections_and_labels():
    t = load_topic(ROOT / "topics" / "automotive.md")
    assert t.sections == ["Worldwide", "Europe"]
    assert 4 <= len(t.labels) <= 9
