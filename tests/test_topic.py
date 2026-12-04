from pathlib import Path

import pytest

from newsbrief.topic import load_topic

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
    p = write(tmp_path, "x", '+++\nname = "X"\nkeywords = []\nfeeds = []\n+++\n')
    with pytest.raises(ValueError, match="ntfy_topic"):
        load_topic(p)


def test_starter_topics_load():
    files = sorted((ROOT / "topics").glob("*.md"))
    assert len(files) >= 3
    for f in files:
        t = load_topic(f)
        assert 1 <= t.max_items <= 10
        assert len(t.ntfy_topic) >= 16
        assert t.feeds
