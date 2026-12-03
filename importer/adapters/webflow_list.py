"""Webflow CMS-liste med elementer av typen .event-list-item.

Brukes av Bergens Indremisjon Betlehem (betlehem.no/hva-skjer/kalender).
Hvert element: lenke, <h3>-tittel, dato «13.12.2026 17:00», målgruppe og
eventuelt merket «Har påmelding».
"""
from __future__ import annotations

from datetime import date

from bs4 import BeautifulSoup

from ..dates import parse_numeric
from ..model import Event
from .util import absolute, visible


def parse(html: str, page_url: str, organizer_id: str) -> list[Event]:
    soup = BeautifulSoup(html, "html.parser")
    events = []
    for item in soup.select(".event-list-item"):
        link = item.find("a", href=True)
        title = item.find(["h3", "h2"])
        metas = [m for m in item.select(".news-meta-item") if visible(m) and m.get_text(strip=True)]
        if not (link and title and metas):
            continue
        try:
            start = parse_numeric(metas[0].get_text(" ", strip=True))
        except ValueError:
            continue
        category = metas[1].get_text(" ", strip=True) if len(metas) > 1 else None
        tags = [t.get_text(" ", strip=True) for t in item.select(".tag") if visible(t)]
        img = next((i for i in item.find_all("img") if visible(i) and i.get("src")), None)
        events.append(Event(
            organizer_id=organizer_id,
            title=title.get_text(" ", strip=True),
            start=start,
            url=absolute(page_url, link["href"]),
            image=img["src"] if img else None,
            category=category,
            registration=any("påmelding" in t.lower() for t in tags),
        ))
    return events


def fetch(source: dict, http, today: date) -> list[Event]:
    return parse(http.text(source["url"]), source["url"], source["id"])
