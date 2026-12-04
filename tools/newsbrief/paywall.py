"""Known-paywall check by domain or domain/path-prefix."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urlsplit


def load_paywalls(path: Path) -> list[str]:
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip().lower()
        if line:
            out.append(line.rstrip("/"))
    return out


def is_paywalled(url: str | None, entries: list[str]) -> bool:
    if not url:
        return False
    parts = urlsplit(url.strip())
    host = parts.netloc.lower().split(":")[0]
    path = parts.path.rstrip("/").lower()
    for e in entries:
        domain, _, prefix = e.partition("/")
        if host != domain and not host.endswith("." + domain):
            continue
        if not prefix:
            return True
        p = "/" + prefix
        if path == p or path.startswith(p + "/"):
            return True
    return False
