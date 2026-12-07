"""Cornerstone-plattformen (mange menigheter): kalendermodulen har en JSON-tjeneste
/_service/<modul>/events_service/start/<fra>/end/<til>/url/…/view_id/… som finnes i kalendersiden.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from ..model import Event
from .util import absolute, text

_TPL = re.compile(r"_service/\d+/events_service/start/:start-time/end/:end-time/url/[^\"' <]+")


def parse(items: list[dict], organizer_id: str, base: str) -> list[Event]:
    events = []
    for i in items:
        start = datetime.fromisoformat(i["start"]).replace(tzinfo=None)
        end = datetime.fromisoformat(i["end"]).replace(tzinfo=None) if i.get("end") else None
        events.append(Event(organizer_id=organizer_id, title=text(i.get("title")), start=start, end=end,
                            all_day=bool(i.get("allDay")), url=absolute(base, i.get("url")) or base,
                            description=text(i.get("description"), 400) or None))
    return events


def fetch(source: dict, http, today: date) -> list[Event]:
    page = http.get(source["url"]).text
    m = _TPL.search(page)
    if not m:
        raise RuntimeError("Fant ikke kalendermodulen på siden")
    path = m.group(0).replace(":start-time", today.isoformat()).replace(":end-time", (today + timedelta(days=270)).isoformat())
    return parse(http.json(absolute(source["url"], "/" + path)), source["id"], source["url"])
