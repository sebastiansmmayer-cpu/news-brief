"""Render the briefing, update archive/home pages and record state. Notify is a separate step (after git push)."""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .notify import build_ntfy, send_ntfy
from .render import render_brief, render_home, render_topic_archive
from .state import load_state, prune, record, save_state
from .topic import load_site, load_topic, ntfy_topic_for

TZ = ZoneInfo("Europe/Berlin")
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December")


def date_label(local: datetime, evening: bool) -> str:
    """'Wednesday, 9 December · Morning' (locale-independent)."""
    return f"{DAYS[local.weekday()]}, {local.day} {MONTHS[local.month - 1]} · {'Evening' if evening else 'Morning'}"


def page_url_for(slug: str, root: Path) -> str:
    return load_site(Path(root) / "site.toml")["base_url"].rstrip("/") + f"/{slug}/"


def publish(slug: str, picks_path: Path, now: datetime, root: Path) -> dict:
    root = Path(root)
    topic = load_topic(root / "topics" / f"{slug}.md")
    picks = json.loads(Path(picks_path).read_text(encoding="utf-8"))
    items = picks.get("items", [])
    local = now.astimezone(TZ)
    date = local.strftime("%Y-%m-%d")
    evening = local.hour >= 14  # the 20:00 run gets its own page so the 08:00 one stays
    stem = f"{date}-evening" if evening else date
    template = (root / ".claude" / "skills" / "news-brief" / "template.html").read_text(encoding="utf-8")

    docs = root / "docs"
    tdir = docs / slug
    tdir.mkdir(parents=True, exist_ok=True)
    (docs / ".nojekyll").touch()
    page = render_brief(topic, picks, date_label(local, evening), template)
    (tdir / f"{stem}.html").write_text(page, encoding="utf-8")
    (tdir / "index.html").write_text(page, encoding="utf-8")
    dates = [p.stem for p in tdir.glob("????-??-??*.html")]
    (tdir / "archive.html").write_text(render_topic_archive(topic, dates), encoding="utf-8")
    entries = [{"slug": tf.stem, "name": load_topic(tf).name} for tf in sorted((root / "topics").glob("*.md"))]
    (docs / "index.html").write_text(render_home(entries), encoding="utf-8")

    state_path = root / "state" / f"{slug}.json"
    state = load_state(state_path)
    record(state, items + (picks.get("more") or []), now)
    prune(state, now)
    save_state(state_path, state)
    return {"page_url": page_url_for(slug, root), "count": len(items)}


def notify(slug: str, picks_path: Path, root: Path) -> int | None:
    """Send the phone push. Returns HTTP status, -1 on failure, None if no topic is configured."""
    root = Path(root)
    topic = load_topic(root / "topics" / f"{slug}.md")
    channel = topic.notify_as or slug
    ntfy = ntfy_topic_for(channel, root / "ntfy.local.toml")
    if not ntfy:
        print(f"warn: no ntfy topic for {channel} (set NEWSBRIEF_NTFY_{channel.upper().replace('-', '_')} "
              "or ntfy.local.toml)", file=sys.stderr)
        return None
    topic.ntfy_topic = ntfy
    picks = json.loads(Path(picks_path).read_text(encoding="utf-8"))
    try:
        return send_ntfy(build_ntfy(topic, picks, page_url_for(slug, root)))
    except Exception as e:
        print(f"warn: ntfy failed ({type(e).__name__}: {e})", file=sys.stderr)
        return -1
