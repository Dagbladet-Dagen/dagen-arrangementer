"""Enkeltarrangementer som kunder bestiller selv via et Google-skjema.

Skjemaet lagrer svarene i et Google-regneark. Dagen fyller ut kolonnen
«Godkjent» med «Ja» når bestillingen er registrert i Naviga. Bare godkjente
rader tas med. Bare fanen «Publisert» (uten kontaktinfo og fakturaopplysninger)
publiseres som CSV (Fil → Del → Publiser på nettet).

Kolonner (overskriftene må hete slik, rekkefølgen spiller ingen rolle):
    Godkjent, Arrangør, Fylke, Tittel, Startdato, Starttid, Sluttdato, Sluttid,
    Sted, Adresse, Lenke, Bilde, Kategori, Beskrivelse, Karusell
"""
from __future__ import annotations

import csv
import io
import re
import unicodedata
from datetime import date, datetime

from ..model import Event

_DATE = re.compile(r"(\d{1,4})[./-](\d{1,2})[./-](\d{1,4})")
_TIME = re.compile(r"(\d{1,2})[:.](\d{2})")
YES = {"ja", "yes", "x", "true", "1", "godkjent"}


def slug(text: str) -> str:
    t = unicodedata.normalize("NFKD", text.lower().replace("æ", "ae").replace("ø", "o").replace("å", "a"))
    t = re.sub(r"[^a-z0-9]+", "-", t.encode("ascii", "ignore").decode()).strip("-")
    return t[:40] or "arrangor"


def parse_date(value: str) -> date | None:
    m = _DATE.search(value or "")
    if not m:
        return None
    a, b, c = m.groups()
    if len(a) == 4:          # 2026-12-04
        return date(int(a), int(b), int(c))
    return date(int(c), int(b), int(a))   # 04.12.2026 / 4/12/2026


def parse_time(value: str) -> tuple[int, int] | None:
    m = _TIME.search(value or "")
    return (int(m.group(1)), int(m.group(2))) if m else None


def _get(row: dict, name: str) -> str:
    for k, v in row.items():
        if k and k.strip().lower() == name.lower():
            return (v or "").strip()
    return ""


def parse(csv_text: str, source_id: str) -> list[Event]:
    events = []
    for row in csv.DictReader(io.StringIO(csv_text)):
        if _get(row, "Godkjent").lower() not in YES:
            continue
        org, title = _get(row, "Arrangør"), _get(row, "Tittel")
        d1 = parse_date(_get(row, "Startdato"))
        if not (org and title and d1):
            continue
        d2 = parse_date(_get(row, "Sluttdato")) or d1
        t1, t2 = parse_time(_get(row, "Starttid")), parse_time(_get(row, "Sluttid"))
        all_day = t1 is None
        start = datetime(d1.year, d1.month, d1.day, *(t1 or (0, 0)))
        end = datetime(d2.year, d2.month, d2.day, *(t2 or (0, 0))) if (t2 or d2 != d1) else None
        link = _get(row, "Lenke")
        events.append(Event(
            organizer_id=f"{source_id}-{slug(org)}",
            organizer_name=org,
            region=_get(row, "Fylke") or None,
            title=title,
            start=start,
            end=end,
            all_day=all_day,
            url=link or "https://events.dagen.no/",
            image=_get(row, "Bilde") or None,
            venue=_get(row, "Sted") or None,
            address=_get(row, "Adresse") or None,
            category=_get(row, "Kategori") or None,
            description=_get(row, "Beskrivelse")[:400] or None,
            # Enkeltarrangement (350 kr) inkluderer plass i karusellen, med mindre «Karusell» er «Nei»
            paid=_get(row, "Karusell").lower() not in {"nei", "no"},
        ))
    return events


def fetch(source: dict, http, today: date) -> list[Event]:
    return parse(http.text(source["url"]), source["id"])
