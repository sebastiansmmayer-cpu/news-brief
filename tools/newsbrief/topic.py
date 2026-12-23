"""Load topic files: TOML frontmatter between +++ lines, then free-text guidance."""
from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

REQUIRED = ("name", "keywords", "feeds")


@dataclass
class Topic:
    slug: str
    name: str
    keywords: list[str]
    feeds: list[str]
    ntfy_topic: str = ""  # never stored in topic files (public repo); see ntfy_topic_for
    guidance: str = ""
    exclude: list[str] = field(default_factory=list)
    languages: list[str] = field(default_factory=lambda: ["en"])
    max_items: int = 10
    min_items: int = 5
    more_items: int = 10
    max_candidates: int = 30
    deep_items: int = 3
    sections: list[str] = field(default_factory=list)  # e.g. ["Worldwide", "Europe"]; empty = one list
    labels: list[str] = field(default_factory=list)  # story labels; colour = position in this list
    window_days: int = 0  # look back this many days (weekly topics); 0 = daily window (24 h, at most 72 h)
    notify_as: str = ""  # push to another topic's ntfy channel (e.g. the weekly review uses "ai"); empty = own slug


def load_topic(path: Path) -> Topic:
    path = Path(path)
    text = path.read_text(encoding="utf-8").lstrip("﻿")
    parts = text.split("+++")
    if len(parts) < 3 or parts[0].strip():
        raise ValueError(f"{path.name}: expected TOML frontmatter between +++ lines")
    meta = tomllib.loads(parts[1])
    missing = [k for k in REQUIRED if k not in meta]
    if missing:
        raise ValueError(f"{path.name}: missing required key(s): {', '.join(missing)}")
    known = {k: meta[k] for k in Topic.__dataclass_fields__ if k in meta and k not in ("slug", "guidance")}
    return Topic(slug=path.stem, guidance="+++".join(parts[2:]).strip(), **known)


def load_site(path: Path) -> dict:
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))


def ntfy_topic_for(slug: str, local_file: Path) -> str | None:
    """Secret ntfy topic: env NEWSBRIEF_NTFY_<SLUG> (cloud), else git-ignored ntfy.local.toml (local)."""
    env = os.environ.get(f"NEWSBRIEF_NTFY_{slug.upper().replace('-', '_')}")
    if env:
        return env.strip()
    local_file = Path(local_file)
    if local_file.exists():
        return tomllib.loads(local_file.read_text(encoding="utf-8")).get(slug)
    return None
