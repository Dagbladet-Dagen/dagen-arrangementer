"""WordPress med The Events Calendar: /wp-json/tribe/events/v1/events.

Brukes av Den Norske Israelsmisjon. Samme adapter fungerer for alle nettsteder
som bruker denne utvidelsen (svært vanlig blant menigheter og organisasjoner).
"""
from __future__ import annotations

from datetime import date, datetime

from ..model import Event
from .util import text


def _dt(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")


def parse(data: dict, organizer_id: str) -> list[Event]:
    events = []
    for e in data.get("events", []):
        if e.get("hide_from_listings") or e.get("status") not in (None, "publish"):
            continue
        venue = e.get("venue") or {}
        if isinstance(venue, list):  # tom venue kommer som []
            venue = {}
        address = ", ".join(x for x in [venue.get("address"), venue.get("zip"), venue.get("city")] if x) or None
        cats = [c.get("name") for c in e.get("categories") or [] if c.get("name")]
        image = (e.get("image") or {}).get("url") if isinstance(e.get("image"), dict) else None
        events.append(Event(
            organizer_id=organizer_id,
            title=text(e.get("title")),
            start=_dt(e["start_date"]),
            end=_dt(e["end_date"]) if e.get("end_date") else None,
            all_day=bool(e.get("all_day")),
            url=e.get("url"),
            image=image,
            venue=text(venue.get("venue")) or None,
            address=address,
            category=cats[0] if cats else None,
            price=text(e.get("cost")) or None,
            description=text(e.get("description"), 400) or None,
        ))
    return events


def fetch(source: dict, http, today: date) -> list[Event]:
    base = source["url"].rstrip("/")
    endpoint = f"{base}/wp-json/tribe/events/v1/events"
    events, page = [], 1
    while True:
        data = http.json(endpoint, per_page=50, page=page, start_date=today.isoformat())
        events += parse(data, source["id"])
        if page >= int(data.get("total_pages") or 1) or page >= 20:
            break
        page += 1
    return events
