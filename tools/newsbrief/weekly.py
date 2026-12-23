"""Read the last N days of published briefing pages back into compact story lines (for the weekly review)."""
from __future__ import annotations

from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path


class _PageParser(HTMLParser):
    """Pulls main cards and "more" items out of a page written by render.render_brief."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stories: list[dict] = []
        self.section = ""
        self.cur: dict | None = None
        self.field: str | None = None  # which text we are reading: title, summary, label, section, more-title
        self.in_more = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class") or ""
        if tag == "h2" and "section-h" in cls:
            self.field, self.section = "section", ""
        elif tag == "section" and cls == "more":
            self.in_more = True
        elif tag == "li" and "card" in cls.split():
            self.cur = {"kind": "main", "section": self.section, "label": "", "title": "", "summary": "", "url": "", "meta": ""}
        elif tag == "li" and self.in_more:
            self.cur = {"kind": "more", "section": "", "label": "", "title": "", "summary": "", "url": "", "meta": ""}
        elif self.cur is not None:
            if tag == "span" and "chip" in cls:
                self.field = "label"
            elif tag in ("span", "div") and cls == "meta":
                self.field = "meta"
            elif tag == "h3":
                self.field = "title"
            elif tag == "p":
                self.field = "summary"
            elif tag == "a" and a.get("href", "").startswith("http") and not self.cur["url"]:
                self.cur["url"] = a["href"]

    def handle_endtag(self, tag):
        if tag in ("h2", "span", "h3", "p", "div"):
            self.field = None
        elif tag == "li" and self.cur is not None:
            if self.cur["title"].strip():
                self.stories.append({k: v.strip() if isinstance(v, str) else v for k, v in self.cur.items()})
            self.cur = None

    def handle_data(self, data):
        if self.field == "section":
            self.section += data
        elif self.field and self.cur is not None:
            self.cur[self.field] += data


def parse_page(html: str) -> list[dict]:
    p = _PageParser()
    p.feed(html)
    return p.stories


def collect(docs_dir: Path, today: date, days: int = 7) -> list[dict]:
    """Stories from the pages of the last `days` days (today included), oldest first, duplicates dropped."""
    first = today - timedelta(days=days - 1)
    out, seen = [], set()
    for page in sorted(Path(docs_dir).glob("????-??-??*.html")):
        try:
            d = date.fromisoformat(page.stem[:10])
        except ValueError:
            continue
        if not first <= d <= today:
            continue
        for s in parse_page(page.read_text(encoding="utf-8")):
            key = s["title"].lower()
            if key in seen:
                continue
            seen.add(key)
            out.append({"day": d.isoformat(), **s})
    return out


def to_compact(stories: list[dict]) -> str:
    """One line per story: day|kind|section|label|title|summary|url|meta (meta = "source · date")"""
    clean = lambda x: " ".join(str(x).split()).replace("|", "/")  # noqa: E731
    return "\n".join("|".join(clean(s[k]) for k in ("day", "kind", "section", "label", "title", "summary", "url", "meta"))
                     for s in stories)
