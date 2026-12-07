"""Squarespace-arrangementer: samlingens JSON (?format=json) har «upcoming» med alle kommende."""
from __future__ import annotations

from datetime import date, datetime
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

from ..model import Event
from .util import text

OSLO = ZoneInfo("Europe/Oslo")


def _dt(ms: int) -> datetime:
    return datetime.fromtimestamp(ms / 1000, OSLO).replace(tzinfo=None, second=0, microsecond=0)


def parse(data: dict, organizer_id: str, base: str) -> list[Event]:
    events = []
    for i in data.get("upcoming") or []:
        loc = i.get("location") or {}
        addr = ", ".join(x for x in [loc.get("addressLine1"), loc.get("addressLine2")] if x) or None
        cats = i.get("categories") or []
        events.append(Event(
            organizer_id=organizer_id, title=text(i.get("title")), start=_dt(i["startDate"]),
            end=_dt(i["endDate"]) if i.get("endDate") else None,
            url=urljoin(base, i.get("fullUrl") or ""), image=i.get("assetUrl") or None,
            venue=text(loc.get("addressTitle")) or None, address=addr,
            category=cats[0] if cats else None, description=text(i.get("excerpt") or i.get("body"), 400) or None,
        ))
    return events


def fetch(source: dict, http, today: date) -> list[Event]:
    url = source["url"].split("?")[0]
    return parse(http.json(url, format="json"), source["id"], url)
