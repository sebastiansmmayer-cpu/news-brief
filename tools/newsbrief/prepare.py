"""Filter raw candidates down to a short, fresh, deduplicated list and render it compactly for Claude."""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

from .paywall import is_paywalled
from .state import fingerprint, is_seen, window_start
from .topic import Topic


def _when(ts: str) -> datetime | None:
    try:
        dt = datetime.fromisoformat((ts or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _is_google(url: str) -> bool:
    return urlsplit(url or "").netloc.lower().endswith("news.google.com")


def _rank(item: dict) -> int:
    """Lower is better when merging duplicates: free direct link > google redirect > paywalled."""
    return (2 if item["paywalled"] else 0) + (1 if item["needs_resolve"] else 0)


SIMILAR = 0.5  # Jaccard overlap of title words that counts as "same story"


def _words(title: str) -> set[str]:
    return set(fingerprint(title).split())


def _similar(a: set[str], b: set[str]) -> bool:
    return bool(a and b) and len(a & b) / len(a | b) >= SIMILAR


def prepare(candidates: list[dict], topic: Topic, state: dict, paywalls: list[str], now: datetime) -> list[dict]:
    """Filter to fresh, unseen, non-excluded items; cluster same-story items; rank by coverage then recency."""
    start = window_start(state, now, topic.window_days)
    excl = re.compile(r"\b(?:" + "|".join(re.escape(e) for e in topic.exclude) + r")\b", re.I) if topic.exclude else None
    clusters: list[dict] = []  # {"words", "members"}
    for raw in candidates:
        it = dict(raw)
        title = it.get("title", "")
        if not title or (excl and excl.search(title)) or is_seen(state, it):
            continue
        when = _when(it.get("published", ""))
        it["date_unknown"] = when is None
        if when is not None and (when < start or when > now + timedelta(days=1)):
            continue
        it["needs_resolve"] = _is_google(it.get("url", ""))
        it["paywalled"] = is_paywalled(it.get("url"), paywalls) or (
            it["needs_resolve"] and is_paywalled(it.get("source_url"), paywalls))
        words = _words(title)
        home = next((c for c in clusters if _similar(words, c["words"])), None)
        if home is None:
            clusters.append({"words": words, "members": [it]})
        else:
            home["members"].append(it)
    out = []
    for c in clusters:
        members = c["members"]
        best = dict(min(members, key=lambda m: (_rank(m), not m.get("snippet"))))
        if not best.get("snippet"):
            best["snippet"] = next((m["snippet"] for m in members if m.get("snippet")), "")
        best["coverage"] = len({(m.get("source") or m.get("url")) for m in members})
        out.append(best)
    out.sort(key=lambda i: (i["coverage"], "" if i["date_unknown"] else i.get("published", "")), reverse=True)
    out = out[: topic.max_candidates]
    for n, it in enumerate(out, 1):
        it["id"] = n
    return out


def _cell(s: str) -> str:
    return " ".join((s or "").replace("|", "/").split())


def to_compact(items: list[dict]) -> str:
    lines = []
    for it in items:
        when = _when(it.get("published", ""))
        date = when.strftime("%Y-%m-%d %H:%M") if when else "?"
        cov = it.get("coverage", 1)
        flags = ",".join(f for f, on in (("C%d" % cov, cov > 1), ("PW", it.get("paywalled")),
                                          ("GN", it.get("needs_resolve"))) if on)
        lines.append(f"{it['id']}|{_cell(it.get('source'))}|{date}|{_cell(it.get('title'))}|{_cell(it.get('snippet'))}|{flags}")
    return "\n".join(lines)
