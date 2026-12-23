"""Per-topic memory: what was already sent, and when the last run happened."""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

DEFAULT_WINDOW = timedelta(hours=24)
OVERLAP = timedelta(hours=6)  # feeds list some articles hours after their pubDate; dedup handles repeats
SIMILAR = 0.5  # Jaccard overlap of title words that counts as the same story
MAX_WINDOW = timedelta(hours=72)
TRACKING = ("utm_", "fbclid", "gclid", "mc_cid", "mc_eid", "ocid", "cmpid")


def load_state(path: Path) -> dict:
    path = Path(path)
    if not path.exists():
        return {"last_run": None, "seen": []}
    return json.loads(path.read_text(encoding="utf-8"))


def save_state(path: Path, state: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


def normalize_url(url: str) -> str:
    if not (url or "").strip():
        return ""  # summary-only items have no link; never match them by URL
    parts = urlsplit(url.strip())
    host = parts.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not k.lower().startswith(TRACKING)]
    path = parts.path.rstrip("/")
    return urlunsplit(("", host, path, urlencode(query), ""))  # scheme dropped: http and https match


def fingerprint(title: str) -> str:
    text = unicodedata.normalize("NFKD", title or "").encode("ascii", "ignore").decode().lower()
    words = {w for w in re.split(r"[^a-z0-9]+", text) if len(w) >= 3}
    return " ".join(sorted(words))


def _parse(ts: str) -> datetime:
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def window_start(state: dict, now: datetime, max_days: int = 0) -> datetime:
    """Start of the news window. max_days > 0 (weekly topics): look back that many days at most, and on a first run."""
    default, cap = (timedelta(days=max_days),) * 2 if max_days > 0 else (DEFAULT_WINDOW, MAX_WINDOW)
    last = state.get("last_run")
    if not last:
        return now - default
    return max(_parse(last) - OVERLAP, now - cap)


def is_seen(state: dict, item: dict) -> bool:
    url = normalize_url(item.get("url", ""))
    words = set(fingerprint(item.get("title", "")).split())
    for e in state.get("seen", []):
        if url and e.get("url") == url:
            return True
        seen_words = set(e.get("fp", "").split())
        if words and seen_words and len(words & seen_words) / len(words | seen_words) >= SIMILAR:
            return True
    return False


def record(state: dict, items: list[dict], now: datetime) -> None:
    for it in items:
        # the published (rewritten) version and the original feed version both count as seen
        for url_key, title_key in (("url", "title"), ("orig_url", "orig_title")):
            url, title = it.get(url_key) or "", it.get(title_key) or ""
            if url_key == "orig_url" and not (url or title):
                continue
            state.setdefault("seen", []).append({
                "url": normalize_url(url), "fp": fingerprint(title), "at": now.isoformat()})
    state["last_run"] = now.isoformat()


def prune(state: dict, now: datetime, days: int = 30) -> None:
    cutoff = now - timedelta(days=days)
    state["seen"] = [e for e in state.get("seen", []) if _parse(e["at"]) >= cutoff]
