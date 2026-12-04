"""Render the briefing, update archive/home pages, record state, send the push."""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .notify import build_ntfy, send_ntfy
from .render import render_brief, render_home, render_topic_archive
from .state import load_state, prune, record, save_state
from .topic import load_site, load_topic

TZ = ZoneInfo("Europe/Berlin")


def publish(slug: str, picks_path: Path, now: datetime, root: Path, send: bool = True) -> dict:
    root = Path(root)
    topic = load_topic(root / "topics" / f"{slug}.md")
    picks = json.loads(Path(picks_path).read_text(encoding="utf-8"))
    items = picks.get("items", [])
    date = now.astimezone(TZ).strftime("%Y-%m-%d")
    template = (root / ".claude" / "skills" / "news-brief" / "template.html").read_text(encoding="utf-8")

    docs = root / "docs"
    tdir = docs / slug
    tdir.mkdir(parents=True, exist_ok=True)
    (docs / ".nojekyll").touch()
    page = render_brief(topic, picks, date, template)
    (tdir / f"{date}.html").write_text(page, encoding="utf-8")
    (tdir / "index.html").write_text(page, encoding="utf-8")
    dates = [p.stem for p in tdir.glob("????-??-??.html")]
    (tdir / "archive.html").write_text(render_topic_archive(topic, dates), encoding="utf-8")

    state_path = root / "state" / f"{slug}.json"
    state = load_state(state_path)
    record(state, items, now)
    prune(state, now)
    state["last_date"], state["last_count"] = date, len(items)
    save_state(state_path, state)

    entries = []
    for tf in sorted((root / "topics").glob("*.md")):
        st = load_state(root / "state" / f"{tf.stem}.json")
        if st.get("last_date"):
            entries.append({"slug": tf.stem, "name": load_topic(tf).name,
                            "latest_date": st["last_date"], "count": st.get("last_count", 0)})
    (docs / "index.html").write_text(render_home(entries), encoding="utf-8")

    page_url = load_site(root / "site.toml")["base_url"].rstrip("/") + f"/{slug}/"
    status = None
    if send:
        try:
            status = send_ntfy(build_ntfy(topic, picks, page_url))
        except Exception as e:  # the page is published either way; a failed push must not lose state
            print(f"warn: ntfy failed ({type(e).__name__}: {e})", file=sys.stderr)
            status = -1
    return {"page_url": page_url, "count": len(items), "ntfy_status": status}
