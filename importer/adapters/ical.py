"""iCal-feed (.ics): Google Kalender, WordPress-tillegg (Events Manager, All-in-One Event Calendar,
Nodo m.fl.) og andre kalendere som kan eksporteres. Gjentakende arrangementer utvides til
enkeltdatoer for de neste månedene.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import icalendar
import recurring_ical_events

from ..model import Event
from .util import text

OSLO = ZoneInfo("Europe/Oslo")


def _local(v) -> tuple[datetime, bool]:
    if isinstance(v, datetime):
        if v.tzinfo:
            v = v.astimezone(OSLO)
        return v.replace(tzinfo=None), False
    return datetime(v.year, v.month, v.day), True


def parse(raw: bytes | str, organizer_id: str, today: date, months: int = 9, max_repeats: int = 4) -> list[Event]:
    cal = icalendar.Calendar.from_ical(raw)
    until = today + timedelta(days=31 * months)
    events, seen_rrule = [], {}
    for comp in recurring_ical_events.of(cal, skip_bad_series=True).between(today, until):
        if str(comp.get("STATUS", "")).upper() == "CANCELLED" or str(comp.get("CLASS", "PUBLIC")).upper() == "PRIVATE":
            continue
        title = text(str(comp.get("SUMMARY", "")))
        if not title:
            continue
        # Ukentlige faste møter kan fylle hele kalenderen: ta bare med de første forekomstene.
        if comp.get("RRULE") or comp.get("RECURRENCE-ID"):
            uid = str(comp.get("UID", title))
            seen_rrule[uid] = seen_rrule.get(uid, 0) + 1
            if seen_rrule[uid] > max_repeats:
                continue
        start, all_day = _local(comp.decoded("DTSTART"))
        end = None
        if comp.get("DTEND"):
            end, _ = _local(comp.decoded("DTEND"))
            if all_day:
                end -= timedelta(days=1)
            if end <= start and not all_day:
                end = None
        loc = text(str(comp.get("LOCATION", ""))) or None
        venue, address = (loc.split(",", 1)[0].strip(), loc) if loc else (None, None)
        url = str(comp.get("URL", "")) or None
        cats = comp.get("CATEGORIES")
        cat = None
        if cats:
            try:
                cat = str((cats[0] if isinstance(cats, list) else cats).cats[0])
            except Exception:
                cat = None
        image = None
        for att in comp.get("ATTACH", []) if isinstance(comp.get("ATTACH"), list) else [comp.get("ATTACH")] if comp.get("ATTACH") else []:
            if str(att).lower().split("?")[0].endswith((".jpg", ".jpeg", ".png", ".webp")):
                image = str(att)
                break
        events.append(Event(
            organizer_id=organizer_id, title=title, start=start, end=end, all_day=all_day,
            url=url, image=image, venue=venue, address=address, category=cat,
            description=text(str(comp.get("DESCRIPTION", "")), 400) or None,
        ))
    return events


def fetch(source: dict, http, today: date) -> list[Event]:
    raw = http.get(source["url"]).content
    events = parse(raw, source["id"], today)
    if source.get("location_contains"):  # felles feed for flere steder: behold bare dette stedet
        needle = source["location_contains"].lower()
        events = [e for e in events if needle in f"{e.venue} {e.address} {e.title}".lower()]
    fallback = source.get("event_url") or source.get("website")
    for e in events:  # feeden mangler ofte lenke: bruk kalendersiden
        if not e.url:
            e.url = fallback
    return events
