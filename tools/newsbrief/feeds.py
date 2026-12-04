"""Fetch and parse RSS 2.0 / Atom feeds into compact candidate dicts (no Claude tokens spent)."""
from __future__ import annotations

import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import parse_qs, urlsplit

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
ATOM = "{http://www.w3.org/2005/Atom}"
SNIPPET_MAX = 200


def _download(url: str, timeout: float) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def clean_snippet(raw: str | None, title: str = "") -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw or ""))
    text = re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()
    if not text or text.startswith(title.strip()[:40]) and len(text) < len(title) + 60:
        return ""  # e.g. Google News: description only repeats title + source
    if len(text) > SNIPPET_MAX:
        text = text[: SNIPPET_MAX - 1].rsplit(" ", 1)[0] + "…"
    return text


def _clean_title(raw: str | None) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", raw or ""))).strip()


def _iso(raw: str | None) -> str:
    if not raw:
        return ""
    raw = raw.strip()
    try:
        dt = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return raw  # left as-is; prepare() flags it date_unknown
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def _unwrap(url: str) -> str:
    """Bing News wraps the publisher URL in apiclick.aspx?url=..."""
    parts = urlsplit(url)
    if parts.netloc.endswith("bing.com") and "apiclick" in parts.path:
        target = parse_qs(parts.query).get("url")
        if target:
            return target[0]
    return url


def _child(el, *names):
    for n in names:
        found = el.find(n)
        if found is not None:
            return found
    for child in el:  # namespaced tags like News:Source
        if child.tag.split("}")[-1].lower() in {n.lower() for n in names}:
            return child
    return None


def parse_feed(data: bytes) -> list[dict]:
    root = ET.fromstring(data)
    out = []
    if root.tag == f"{ATOM}feed":
        feed_title = _clean_title(root.findtext(f"{ATOM}title"))
        for e in root.findall(f"{ATOM}entry"):
            link = next((l.get("href") for l in e.findall(f"{ATOM}link") if l.get("rel", "alternate") == "alternate"), "")
            title = _clean_title(e.findtext(f"{ATOM}title"))
            out.append({
                "title": title, "url": link or "", "source": feed_title, "source_url": "",
                "published": _iso(e.findtext(f"{ATOM}published") or e.findtext(f"{ATOM}updated")),
                "snippet": clean_snippet(e.findtext(f"{ATOM}summary") or e.findtext(f"{ATOM}content"), title),
            })
        return out
    channel = root.find("channel")
    feed_title = _clean_title(channel.findtext("title")) if channel is not None else ""
    for it in root.iter("item"):
        title = _clean_title(it.findtext("title"))
        src_el = _child(it, "source")
        source, source_url = (src_el.text or "").strip() if src_el is not None else "", ""
        if src_el is not None:
            source_url = src_el.get("url", "")
        if source and title.endswith(" - " + source):
            title = title[: -len(source) - 3].rstrip()
        out.append({
            "title": title, "url": _unwrap((it.findtext("link") or "").strip()),
            "source": source or feed_title.split(" - ")[0], "source_url": source_url,
            "published": _iso(it.findtext("pubDate")),
            "snippet": clean_snippet(it.findtext("description"), title),
        })
    return out


def fetch_feeds(urls: list[str], timeout: float = 10) -> list[dict]:
    items = []
    for url in urls:
        try:
            items.extend(parse_feed(_download(url, timeout)))
        except Exception as e:  # one bad feed must never stop the run
            print(f"warn: feed failed {url} ({type(e).__name__})", file=sys.stderr)
    return items
