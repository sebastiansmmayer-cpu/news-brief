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
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@700&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>body{{margin:0;font:16px/1.5 Inter,system-ui,-apple-system,"Segoe UI",sans-serif;background:#f1f3f6;color:#111827}}
main{{max-width:640px;margin:0 auto;padding:22px 14px 48px}}h1{{font:700 1.8rem/1.15 "Space Grotesk",system-ui,sans-serif;margin:4px 6px 16px}}
ul{{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:10px}}
li a{{display:flex;align-items:center;min-height:48px;padding:0 18px;border-radius:12px;background:#fff;color:inherit;font-weight:600;text-decoration:none}}
p a{{color:#2563eb;font-weight:600}}p{{margin:18px 6px}}
@media (prefers-color-scheme:dark){{body{{background:#0f1115;color:#eef0f3}}li a{{background:#1a1d23}}p a{{color:#6b9bff}}}}</style>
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


DEFAULT_LABELS = ["Models", "Policy", "Safety & law", "Chips & trade", "Money & deals", "Industry",
                  "Research", "Automotive"]  # used when a topic lists no labels of its own


def _label_class(topic: Topic, label: str) -> str:
    """Colour by the label's position in the topic's label list (lbl-1..lbl-9); unknown -> neutral."""
    names = [x.lower() for x in (topic.labels or DEFAULT_LABELS)]
    i = names.index(label.lower()) if label.lower() in names else -1
    return f"lbl-{i + 1}" if 0 <= i < 9 else "lbl-other"


MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _short_date(ts: str) -> str:
    try:
        d = datetime.fromisoformat((ts or "").replace("Z", "+00:00"))
    except ValueError:
        return ""
    return f"{d.day} {MON[d.month - 1]}"


def _meta(it: dict) -> str:
    return " · ".join(x for x in (escape(it.get("source", "")), _short_date(it.get("published", ""))) if x)


def _about(it: dict) -> str:
    """Optional "who is this" box: [{"name", "what"}], one line per company named for the first time."""
    rows = [a for a in (it.get("about") or []) if isinstance(a, dict) and a.get("name") and a.get("what")]
    if not rows:
        return ""
    lines = "".join(f'<div><b>{escape(a["name"])}</b> · {escape(a["what"])}</div>' for a in rows)
    return f'<div class="about">{lines}</div>'


def _item(topic: Topic, it: dict) -> str:
    title = escape(it.get("title", ""))
    url = _safe_url(it.get("url"))
    label = (it.get("label") or "").strip()
    chip = (f'<span class="chip {_label_class(topic, label)}">{escape(label)}</span>' if label else "<span></span>")
    if url:
        foot = (f'<a class="read" href="{escape(url)}" target="_blank" rel="noopener noreferrer">'
                f'Read at {escape(it.get("source", "") or "source")}</a>')
    else:
        foot = '<div class="nolink">No free link, summary only</div>'
    return (f'<li class="card"><div class="top-row">{chip}<span class="meta">{_meta(it)}</span></div>'
            f'<h3>{title}</h3>{_about(it)}<p>{escape(it.get("summary", ""))}</p>{foot}</li>')


def _more(it: dict, show_section: bool = False) -> str:
    title = escape(it.get("title", ""))
    url = _safe_url(it.get("url"))
    head = f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{title}</a>' if url else title
    return (f'<li><h3>{head}</h3>{_about(it)}<p>{escape(it.get("summary", ""))}</p>'
            f'<div class="meta">{escape(it.get("section", "")) + " · " if show_section and it.get("section") else ""}'
            f'{_meta(it)}{"" if url else " · summary only"}</div></li>')


def render_brief(topic: Topic, picks: dict, date: str, template: str) -> str:
    items = picks.get("items", [])
    more = picks.get("more", []) or []
    tldr = [t for t in picks.get("tldr", []) if t]
    tldr_html = ('<section class="tldr"><h2>Top ' + str(len(tldr)) + '</h2><ol>'
                 + "".join(f'<li class="top"><span class="n">{n}</span><span>{escape(t)}</span></li>'
                           for n, t in enumerate(tldr, 1)) + "</ol></section>") if tldr else ""
    if not items:
        items_html = '<ol class="items"></ol><p class="quiet">Quiet day: nothing new and relevant since the last briefing.</p>'
    elif topic.sections:
        known = {x.lower(): x for x in topic.sections}
        groups: dict[str, list] = {x: [] for x in topic.sections}
        stray = []
        for i in items:
            name = known.get((i.get("section") or "").strip().lower())
            (groups[name] if name else stray).append(i)
        if stray:
            groups["Other"] = stray
        items_html = "".join(f'<h2 class="section-h">{escape(name)}</h2><ol class="items">'
                             + "".join(_item(topic, i) for i in its) + "</ol>"
                             for name, its in groups.items() if its)
    else:
        items_html = '<ol class="items">' + "".join(_item(topic, i) for i in items) + "</ol>"
    if more:
        items_html += ('<section class="more"><h2>More news</h2><ul>'
                       + "".join(_more(i, bool(topic.sections)) for i in more) + "</ul></section>")
    return (template
            .replace("{{TITLE}}", escape(f"{topic.name} brief"))
            .replace("{{DATE}}", escape(date))
            .replace("{{TLDR}}", tldr_html)
            .replace("{{ITEMS}}", items_html)
            .replace("{{ARCHIVE_LINK}}", '<a href="archive.html">Earlier briefings</a><a href="../">All topics</a>'))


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
