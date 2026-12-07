"""Generell henter for arrangementslister i HTML, styrt av CSS-velgere i sources.yaml.

    adapter: html_list
    url: https://…/kalender          # listesiden
    item: div.event                  # ett element per arrangement
    title: h3                        # (valgfritt) ellers første overskrift eller lenketekst
    link: a                          # (valgfritt) ellers elementet selv eller første lenke
    date: .dato                      # (valgfritt) ellers hele teksten i elementet
    date_attr: datetime              # (valgfritt) les datoen fra et attributt
    image: img                       # (valgfritt) ellers første bilde
    place: .sted                     # (valgfritt)
    detail_date: .event-date         # (valgfritt) hent datoen fra arrangementssiden
    pages: 3                         # (valgfritt) følg «neste side»-lenker (rel=next)
"""
from __future__ import annotations

import re
from datetime import date, datetime

from bs4 import BeautifulSoup

from ..dates import parse_any
from ..model import OSLO, Event
from .util import absolute, text

_BG = re.compile(r"url\(['\"]?([^'\")]+)")


def _image(el, sel, base):
    img = el.select_one(sel) if sel else el.find("img")
    if img is not None:
        for attr in ("data-img", "data-src", "data-lazy-src", "src", "data-srcset", "srcset"):
            v = img.get(attr)
            if v and not v.startswith("data:"):
                return absolute(base, v.split(",")[0].split(" ")[0])
    for x in [el, *el.select("[style*=background]")]:
        m = _BG.search(x.get("style") or "")
        if m:
            return absolute(base, m.group(1))
    return None


def parse(html: str, source: dict, today: date, http=None) -> list[Event]:
    base = source["url"]
    soup = BeautifulSoup(html, "html.parser")
    events, seen = [], set()
    for el in soup.select(source["item"]):
        t_el = el.select_one(source["title"]) if source.get("title") else el.find(["h1", "h2", "h3", "h4", "h5"])
        a = el if el.name == "a" and el.get("href") else (el.select_one(source["link"]) if source.get("link") else el.find("a", href=True))
        title = text(t_el.get_text(" ") if t_el else (a.get_text(" ") if a else ""))
        url = absolute(base, a.get("href")) if a else base
        if not title or (title, url) in seen:
            continue
        d_el = el.select_one(source["date"]) if source.get("date") else el
        raw = (d_el.get(source["date_attr"]) if source.get("date_attr") and d_el else None) or (d_el.get_text(" ") if d_el else "")
        try:
            if source.get("detail_date") and http is not None and url != base:
                det = BeautifulSoup(http.get(url).text, "html.parser").select_one(source["detail_date"])
                raw = (det.get(source.get("detail_attr")) if source.get("detail_attr") and det else None) or (det.get_text(" ") if det else raw)
            if re.match(r"^\d{10}", raw.strip()):  # Unix-tid, f.eks. EventON: data-time="start-slutt"
                a_, _, b_ = raw.strip().partition("-")
                start = datetime.fromtimestamp(int(a_), OSLO).replace(tzinfo=None)
                end = datetime.fromtimestamp(int(b_), OSLO).replace(tzinfo=None) if b_.strip().isdigit() else None
                all_day = False
            else:
                start, end, all_day = parse_any(raw, today)
        except (ValueError, AttributeError):
            continue
        seen.add((title, url))
        place = text(el.select_one(source["place"]).get_text(" ")) if source.get("place") and el.select_one(source["place"]) else None
        events.append(Event(organizer_id=source["id"], title=title, start=start, end=end, all_day=all_day,
                            url=url, image=_image(el, source.get("image"), base), venue=place))
    return events


def fetch(source: dict, http, today: date) -> list[Event]:
    url, events = source["url"], []
    for _ in range(int(source.get("pages", 1))):
        html = http.get(url).text
        events += parse(html, {**source, "url": url}, today, http)
        nxt = BeautifulSoup(html, "html.parser").select_one("a[rel=next], link[rel=next]")
        if not nxt or not nxt.get("href"):
            break
        url = absolute(url, nxt["href"])
    return events
