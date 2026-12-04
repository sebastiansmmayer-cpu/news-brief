"""Phone push via ntfy.sh. JSON publishing keeps UTF-8 intact (HTTP headers would be latin-1 only)."""
from __future__ import annotations

import json
import urllib.request

from .topic import Topic

NTFY_URL = "https://ntfy.sh/"


def build_ntfy(topic: Topic, picks: dict, page_url: str) -> dict:
    items = picks.get("items", [])
    n = len(items)
    if n:
        title = f"{topic.name} brief · {n} items"
        lines = [f"• {i.get('title', '')}" for i in items[:3]]
        if n > 3:
            lines.append(f"+{n - 3} more")
    else:
        title = f"{topic.name} · quiet day"
        lines = ["Nothing new and relevant since the last briefing."]
    return {"topic": topic.ntfy_topic, "title": title, "message": "\n".join(lines),
            "click": page_url, "tags": ["newspaper"]}


def send_ntfy(payload: dict, timeout: float = 15) -> int:
    req = urllib.request.Request(NTFY_URL, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status
