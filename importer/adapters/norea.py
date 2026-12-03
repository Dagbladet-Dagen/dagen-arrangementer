"""Norea Mediemisjon: norea.no/moteversikt.

Listen viser måned, dag og klokkeslett, men ikke årstall. Detaljsiden har
<time datetime="YYYY-MM-DD"> og «(19:30 — 21:30)», så vi henter den for
eksakt dato og sluttid. Feiler detaljsiden, gjetter vi året.
"""
from __future__ import annotations

import re
from datetime import date, datetime

from bs4 import BeautifulSoup

from ..dates import infer_year, month_number
from ..model import Event
from .util import absolute

_TIMES = re.compile(r"(\d{1,2})[:.](\d{2})\s*[—–-]\s*(\d{1,2})[:.](\d{2})")


def parse_list(html: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for item in soup.select(".event-item"):
        a = item.find("a", href=True)
        title = item.select_one(".title")
        month, num = item.select_one(".month"), item.select_one(".num")
        if not (a and title and month and num):
            continue
        tm = item.select_one(".time")
        img = item.find("img")
        rows.append({
            "url": absolute(page_url, a["href"]),
            "title": title.get_text(" ", strip=True),
            "month": month_number(month.get_text(strip=True)),
            "day": int(num.get_text(strip=True)),
            "time": tm.get_text(strip=True) if tm else "",
            "image": img.get("src") if img else None,
        })
    return rows


def parse_detail(html: str) -> tuple[date | None, tuple[int, int, int, int] | None]:
    soup = BeautifulSoup(html, "html.parser")
    t = soup.find("time", attrs={"datetime": True})
    d = date.fromisoformat(t["datetime"][:10]) if t else None
    m = _TIMES.search(t.get_text(" ") if t else "")
    return d, tuple(int(x) for x in m.groups()) if m else None


def build(row: dict, organizer_id: str, today: date, detail: tuple | None = None) -> Event:
    d, times = detail or (None, None)
    if d is None:
        d = date(infer_year(row["month"], row["day"], today), row["month"], row["day"])
    hh, mm = 0, 0
    tm = re.match(r"(\d{1,2})[:.](\d{2})", row["time"])
    if tm:
        hh, mm = int(tm.group(1)), int(tm.group(2))
    end = None
    if times:
        hh, mm = times[0], times[1]
        end = datetime(d.year, d.month, d.day, times[2], times[3])
    return Event(
        organizer_id=organizer_id,
        title=row["title"],
        start=datetime(d.year, d.month, d.day, hh, mm),
        end=end,
        all_day=not tm and not times,
        url=row["url"],
        image=row["image"],
    )


def fetch(source: dict, http, today: date) -> list[Event]:
    events = []
    for row in parse_list(http.text(source["url"]), source["url"]):
        detail = None
        try:
            detail = parse_detail(http.text(row["url"]))
        except Exception:  # noqa: BLE001 – listen holder som reserve
            pass
        events.append(build(row, source["id"], today, detail))
    return events
