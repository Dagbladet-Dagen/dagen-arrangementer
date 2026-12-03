"""WordPress-innlegg i en egen kategori, der datoen står som «Tid: …» i utdraget.

Brukes av Hemsedal Høyfjellsenter (fjells.no, kategori 13 «arrangement»).
"""
from __future__ import annotations

import re
from datetime import date, datetime

from ..dates import parse_period
from ..model import Event
from .util import text

_TID = re.compile(r"Tid:\s*(.+?)(?=\s*(?:Alder:|Pris|Student|$))", re.I | re.S)
_PRIS = re.compile(r"Pris:\s*([\d .,\-]+)", re.I)


def parse(posts: list[dict], organizer_id: str) -> list[Event]:
    events = []
    for p in posts:
        excerpt = text((p.get("excerpt") or {}).get("rendered"))
        m = _TID.search(excerpt)
        if not m:
            continue
        try:
            start, end = parse_period(m.group(1))
        except ValueError:
            continue
        price = _PRIS.search(excerpt)
        image = None
        media = (p.get("_embedded") or {}).get("wp:featuredmedia") or []
        if media and isinstance(media[0], dict):
            image = media[0].get("source_url")
        events.append(Event(
            organizer_id=organizer_id,
            title=text((p.get("title") or {}).get("rendered")),
            start=datetime.combine(start, datetime.min.time()),
            end=datetime.combine(end, datetime.min.time()),
            all_day=True,
            url=p.get("link"),
            image=image,
            price=(re.sub(r"[,\-\s]+$", "", price.group(1)) + " kr") if price else None,
            description=text((p.get("content") or {}).get("rendered"), 400) or None,
        ))
    return events


def fetch(source: dict, http, today: date) -> list[Event]:
    base = source["url"].rstrip("/")
    posts = http.json(f"{base}/wp-json/wp/v2/posts", categories=source["category"], per_page=100, _embed="wp:featuredmedia")
    return parse(posts, source["id"])
