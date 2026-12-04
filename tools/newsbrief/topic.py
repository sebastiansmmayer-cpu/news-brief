"""Load topic files: TOML frontmatter between +++ lines, then free-text guidance."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

REQUIRED = ("name", "keywords", "feeds", "ntfy_topic")


@dataclass
class Topic:
    slug: str
    name: str
    keywords: list[str]
    feeds: list[str]
    ntfy_topic: str
    guidance: str = ""
    exclude: list[str] = field(default_factory=list)
    languages: list[str] = field(default_factory=lambda: ["en"])
    max_items: int = 10
    max_candidates: int = 30
    deep_items: int = 3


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
