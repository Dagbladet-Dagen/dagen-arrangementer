"""Plussreiser: reisekalenderen på plussreiser.no/reiser (Craft CMS).

Hvert reisekort (a.card) har tittel, undertittel, dato som
«2. februar 2027 – 14 dager», turteam og eventuelt status som «FULLTEGNET».
"""
from __future__ import annotations

import re
from datetime import date, datetime

from bs4 import BeautifulSoup

from ..dates import parse_period
from ..model import Event
from .util import absolute

_BG = re.compile(r"url\(([^)]+)\)")


def parse(html: str, page_url: str, organizer_id: str) -> list[Event]:
    soup = BeautifulSoup(html, "html.parser")
    events, seen = [], set()
    for card in soup.select('a.card[href*="/reiser/"]'):
        url = absolute(page_url, card["href"])
        heading = card.select_one(".card__heading")
        when = card.select_one(".card__date")
        if not (heading and when) or url in seen:
            continue
        seen.add(url)
        try:
            start, end = parse_period(when.get_text(" ", strip=True))
        except ValueError:
            continue
        sub = card.select_one(".card__subheading")
        team = card.select_one(".card__team")
        status = [s.get_text(" ", strip=True) for s in card.find_all("span") if not s.get("class")]
        image = None
        for el in [card] + card.find_all(True):
            m = _BG.search(el.get("style") or "")
            if m:
                image = absolute(page_url, m.group(1).strip("'\""))
                break
        if image is None:  # bildet ligger i <noscript> i rå HTML
            ns = card.find("noscript")
            m = _BG.search(ns.decode_contents() if ns else "")
            image = absolute(page_url, m.group(1).strip("'\"")) if m else None
        desc = " · ".join(x for x in [
            sub.get_text(" ", strip=True) if sub else None,
            re.sub(r"\s+", " ", team.get_text(" ", strip=True)) if team else None,
            ", ".join(status) or None,
        ] if x)
        events.append(Event(
            organizer_id=organizer_id,
            title=heading.get_text(" ", strip=True),
            start=datetime.combine(start, datetime.min.time()),
            end=datetime.combine(end, datetime.min.time()),
            all_day=True,
            url=url,
            image=image,
            category="Reise",
            description=desc or None,
        ))
    return events


def fetch(source: dict, http, today: date) -> list[Event]:
    return parse(http.text(source["url"]), source["url"], source["id"])
