"""news-brief CLI.

  python tools/brief.py gather <slug> [--extra extra.json]   -> compact candidate lines on stdout
  python tools/brief.py show <id> [<id> ...]                -> original fields for picked ids
  python tools/brief.py publish <slug> <picks.json>         -> writes docs/ + state/
  python tools/brief.py notify <slug> <picks.json>          -> phone push (run after git push)
  python tools/brief.py week <slug> [--days 7]              -> stories from the last N days' pages (weekly review)
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8")

from newsbrief.feeds import fetch_feeds  # noqa: E402
from newsbrief.paywall import load_paywalls  # noqa: E402
from newsbrief.prepare import prepare, to_compact  # noqa: E402
from newsbrief.state import load_state  # noqa: E402
from newsbrief.publish import notify, publish  # noqa: E402
from newsbrief.topic import load_topic  # noqa: E402
from newsbrief.weekly import collect, to_compact as week_compact  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PAYWALLS = ROOT / ".claude" / "skills" / "news-brief" / "paywalls.txt"
GATHER_OUT = ROOT / "gather.tmp.json"


def cmd_gather(args) -> int:
    topic = load_topic(ROOT / "topics" / f"{args.slug}.md")
    raw = fetch_feeds(topic.feeds)
    if args.extra:
        raw.extend(json.loads(Path(args.extra).read_text(encoding="utf-8")))
    state = load_state(ROOT / "state" / f"{args.slug}.json")
    items = prepare(raw, topic, state, load_paywalls(PAYWALLS), datetime.now(timezone.utc))
    GATHER_OUT.write_text(json.dumps({str(i["id"]): i for i in items}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(to_compact(items))
    print(f"kept {len(items)} of {len(raw)} from {len(topic.feeds)} feeds", file=sys.stderr)
    return 0


def cmd_show(args) -> int:
    data = json.loads(GATHER_OUT.read_text(encoding="utf-8"))
    for i in args.ids:
        it = data[str(i)]
        print(json.dumps({"id": it["id"], "orig_title": it["title"], "orig_url": it["url"],
                          "source": it["source"], "published": it["published"]}, ensure_ascii=False))
    return 0


def cmd_publish(args) -> int:
    print(json.dumps(publish(args.slug, Path(args.picks), datetime.now(timezone.utc), ROOT)))
    return 0


def cmd_notify(args) -> int:
    print(json.dumps({"ntfy_status": notify(args.slug, Path(args.picks), ROOT)}))
    return 0


def cmd_week(args) -> int:
    from newsbrief.publish import TZ
    stories = collect(ROOT / "docs" / args.slug, datetime.now(timezone.utc).astimezone(TZ).date(), args.days)
    print(week_compact(stories))
    print(f"{len(stories)} stories from the last {args.days} days of {args.slug}", file=sys.stderr)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="brief")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gather")
    g.add_argument("slug")
    g.add_argument("--extra")
    g.set_defaults(func=cmd_gather)
    sh = sub.add_parser("show")
    sh.add_argument("ids", nargs="+")
    sh.set_defaults(func=cmd_show)
    p = sub.add_parser("publish")
    p.add_argument("slug")
    p.add_argument("picks")
    p.set_defaults(func=cmd_publish)
    n = sub.add_parser("notify")
    n.add_argument("slug")
    n.add_argument("picks")
    n.set_defaults(func=cmd_notify)
    w = sub.add_parser("week")
    w.add_argument("slug")
    w.add_argument("--days", type=int, default=7)
    w.set_defaults(func=cmd_week)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
