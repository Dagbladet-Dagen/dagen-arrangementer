from __future__ import annotations

import html
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup


def text(html_str: str | None, limit: int | None = None) -> str:
    """HTML -> ren tekst."""
    if not html_str:
        return ""
    t = BeautifulSoup(html_str, "html.parser").get_text(" ")
    t = re.sub(r"\s+", " ", html.unescape(t)).strip()
    if limit and len(t) > limit:
        t = t[: limit - 1].rsplit(" ", 1)[0] + "…"
    return t


def absolute(base: str, href: str | None) -> str | None:
    return urljoin(base, href) if href else None


def visible(el) -> bool:
    """Webflow skjuler tomme felt med klassen w-condition-invisible."""
    return "w-condition-invisible" not in (el.get("class") or [])
