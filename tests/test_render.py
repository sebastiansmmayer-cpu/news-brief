from pathlib import Path

from newsbrief.render import render_brief, render_home, render_topic_archive
from newsbrief.topic import Topic

ROOT = Path(__file__).resolve().parent.parent
TPL = (ROOT / ".claude" / "skills" / "news-brief" / "template.html").read_text(encoding="utf-8")
T = Topic(slug="bmw", name="BMW", keywords=[], feeds=[], ntfy_topic="x" * 16)


def item(**kw):
    d = {"title": "BMW opens plant", "url": "https://a.com/1", "source": "Reuters",
         "published": "2026-12-04T06:00:00+00:00", "summary": "It opened."}
    d.update(kw)
    return d


def page(items, tldr=("One",)):
    return render_brief(T, {"tldr": list(tldr), "items": items}, "2026-12-04", TPL)


def test_render_has_noindex():
    assert '<meta name="robots" content="noindex' in page([item()])


def test_render_escapes_html():
    h = page([item(title="<script>x</script>", summary="a & <b>b</b>")], tldr=["<i>t</i>"])
    assert "<script>x" not in h and "&lt;script&gt;x&lt;/script&gt;" in h
    assert "<b>b</b>" not in h and "<i>t</i>" not in h


def test_render_umlauts():
    h = page([item(title="Zulassung für Fahrzeuge")])
    assert "Zulassung für Fahrzeuge" in h
    assert '<meta charset="utf-8">' in h


def test_render_summary_only_has_no_link():
    h = page([item(url=None)])
    section = h.split('class="items"', 1)[1]
    assert "<a " not in section.split("</ol>")[0]
    assert "summary only" in h


def test_render_quiet_day():
    h = page([], tldr=[])
    assert "Quiet day" in h


def test_render_links_open_new_tab_noopener():
    h = page([item()])
    assert 'href="https://a.com/1" target="_blank" rel="noopener noreferrer"' in h


def test_render_rejects_javascript_urls():
    h = page([item(url="javascript:alert(1)")])
    assert "javascript:" not in h


def test_archive_and_home():
    a = render_topic_archive(T, ["2026-12-04", "2026-12-03"])
    assert 'href="2026-12-04.html"' in a and a.index("2026-12-04") < a.index("2026-12-03")
    h = render_home([{"slug": "bmw", "name": "BMW"}, {"slug": "ai", "name": "AI"}])
    assert 'href="bmw/"' in h and 'href="ai/"' in h and 'content="noindex' in h


def test_render_never_links_google_news():
    h = page([item(url="https://news.google.com/rss/articles/CBMiABC?oc=5")])
    assert "news.google.com" not in h and "summary only" in h


def full(items, more=(), tldr=("One",)):
    return render_brief(T, {"tldr": list(tldr), "items": items, "more": list(more)}, "Wednesday, 9 December · Morning", TPL)


def test_render_label_chip_known_and_unknown():
    h = full([item(label="Chips & trade"), item(label="<weird>")])
    assert 'class="chip lbl-4"' in h and "Chips &amp; trade" in h
    assert 'class="chip lbl-other"' in h and "&lt;weird&gt;" in h


def test_render_read_button_and_summary_only():
    h = full([item(source="AP"), item(url=None, source="FT")])
    assert '>Read at AP</a>' in h
    assert "summary only" in h


def test_render_top5_heading_counts_bullets():
    h = full([item()], tldr=["a", "b", "c", "d", "e"])
    assert "Top 5" in h and h.count('<li class="top">') == 5


def test_render_more_news_section():
    h = full([item()], more=[item(title="Extra one", url="https://b.com/2"), item(title="Extra two", url=None)])
    sec = h.split('class="more"', 1)[1]
    assert "More news" in h and "Extra one" in sec and "Extra two" in sec
    assert 'href="https://b.com/2"' in sec


def test_render_no_more_section_when_empty():
    assert 'class="more"' not in full([item()])


def test_render_date_label_shown():
    assert "Wednesday, 9 December · Morning" in full([item()])


AUTO = Topic(slug="automotive", name="Automotive", keywords=[], feeds=[], sections=["Worldwide", "Europe"],
             labels=["EVs & batteries", "Tariffs & trade"])


def test_render_topic_labels_color_by_position():
    h = render_brief(AUTO, {"tldr": [], "items": [item(label="Tariffs & trade", section="Europe")]}, "d", TPL)
    assert 'class="chip lbl-2"' in h


def test_render_sections_in_topic_order():
    items = [item(title="EU story", section="Europe"), item(title="US story", section="Worldwide"),
             item(title="Stray", section="Mars")]
    more = [item(title="Side EU", section="Europe")]
    h = render_brief(AUTO, {"tldr": ["a"], "items": items, "more": more}, "d", TPL)
    assert h.index(">Worldwide</h2>") < h.index("US story") < h.index(">Europe</h2>") < h.index("EU story") < h.index("Stray")
    assert "Europe · " in h.split('class="more"', 1)[1]


def test_render_no_section_headers_without_sections():
    assert 'class="section-h"' not in full([item(section="Europe")])


def test_render_about_box_for_main_and_more():
    about = [{"name": "Mistral", "what": "builds open LLMs <b>for</b> companies (Paris)"}]
    h = render_brief(T, {"tldr": ["t"], "items": [item(about=about)],
                         "more": [item(title="Other", url="https://a.com/2", about=about)]}, "2026-12-04", TPL)
    assert h.count('class="about"') == 2
    assert "<b>Mistral</b>" in h and "&lt;b&gt;for&lt;/b&gt;" in h


def test_render_no_about_box_without_field():
    assert 'class="about"' not in page([item()])
