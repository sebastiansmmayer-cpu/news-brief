"""Render briefing pages, the per-topic archive and the home page. Every interpolated value is escaped."""
from __future__ import annotations

from datetime import datetime
from html import escape

from .topic import Topic

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>{title}</title>
<style>body{{margin:0;font:17px/1.55 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;background:#fbfaf7;color:#1d1d1b}}
main{{max-width:680px;margin:0 auto;padding:28px 20px 60px}}a{{color:#1f5fbf}}li{{padding:6px 0}}.m{{color:#6b6a64}}
@media (prefers-color-scheme:dark){{body{{background:#151514;color:#ecebe6}}a{{color:#7fb0ff}}.m{{color:#9a988f}}}}</style>
</head><body><main><h1>{title}</h1>{body}</main></body></html>
"""


def _safe_url(url: str | None) -> str | None:
    url = (url or "").strip()
    if not url.lower().startswith(("http://", "https://")):
        return None
    if "news.google.com" in url.lower().split("/")[2]:
        return None  # redirect link, never a real article URL
    return url


def _date(ts: str) -> str:
    try:
        return datetime.fromisoformat((ts or "").replace("Z", "+00:00")).strftime("%d %b %Y")
    except ValueError:
        return ""


def _item(it: dict) -> str:
    title = escape(it.get("title", ""))
    url = _safe_url(it.get("url"))
    if url:
        head = f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{title}</a>'
        tag = ""
    else:
        head, tag = title, '<span class="tag">summary only</span>'
    meta = " · ".join(x for x in (escape(it.get("source", "")), _date(it.get("published", ""))) if x)
    return (f'<li><h3>{head}</h3><div class="meta">{meta}{tag}</div>'
            f'<p>{escape(it.get("summary", ""))}</p></li>')


def render_brief(topic: Topic, picks: dict, date: str, template: str) -> str:
    items = picks.get("items", [])
    tldr = [t for t in picks.get("tldr", []) if t]
    tldr_html = ('<section class="tldr"><h2>In short</h2><ul>'
                 + "".join(f"<li>{escape(t)}</li>" for t in tldr) + "</ul></section>") if tldr else ""
    if items:
        items_html = '<ol class="items">' + "".join(_item(i) for i in items) + "</ol>"
    else:
        items_html = '<ol class="items"></ol><p class="quiet">Quiet day: nothing new and relevant since the last briefing.</p>'
    return (template
            .replace("{{TITLE}}", escape(f"{topic.name} brief"))
            .replace("{{DATE}}", escape(date))
            .replace("{{TLDR}}", tldr_html)
            .replace("{{ITEMS}}", items_html)
            .replace("{{ARCHIVE_LINK}}", '<a href="archive.html">Earlier briefings</a> · <a href="../">All topics</a>'))


def render_topic_archive(topic: Topic, dates: list[str]) -> str:
    rows = "".join(f'<li><a href="{escape(d)}.html">{escape(d.replace("-evening", " · evening"))}</a></li>'
                   for d in sorted(dates, reverse=True))
    return PAGE.format(title=escape(f"{topic.name} · archive"),
                       body=f'<ul>{rows}</ul><p><a href="../">All topics</a></p>')


def render_home(entries: list[dict]) -> str:
    # static (topic list only) so concurrent topic runs never conflict on this file
    rows = "".join(f'<li><a href="{escape(e["slug"])}/">{escape(e["name"])}</a></li>'
                   for e in sorted(entries, key=lambda e: e["name"].lower()))
    return PAGE.format(title="News briefs", body=f"<ul>{rows}</ul>")
