"""Tolking av norske datoer og datoperioder.

Eksempler som støttes:
    "3.–6. desember 2026"
    "28. desember 2026–1. januar 2027"
    "11. februar–14. februar 2027"
    "2. februar 2027 – 14 dager"
    "13.12.2026 17:00"
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

MONTHS = {
    "januar": 1, "jan": 1,
    "februar": 2, "feb": 2,
    "mars": 3, "mar": 3,
    "april": 4, "apr": 4,
    "mai": 5,
    "juni": 6, "jun": 6,
    "juli": 7, "jul": 7,
    "august": 8, "aug": 8,
    "september": 9, "sep": 9, "sept": 9,
    "oktober": 10, "okt": 10,
    "november": 11, "nov": 11,
    "desember": 12, "des": 12,
}

_DASH = r"\s*[-–—]\s*"
_MONTH = r"([a-zæøå]+)\.?"


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip().lower()


def month_number(name: str) -> int:
    key = name.lower().strip(". ")
    if key not in MONTHS:
        raise ValueError(f"Ukjent måned: {name!r}")
    return MONTHS[key]


def parse_period(text: str) -> tuple[date, date]:
    """Returnerer (startdato, sluttdato) fra en norsk periodetekst."""
    t = _clean(text)

    # 28. desember 2026–1. januar 2027  /  11. februar–14. februar 2027
    m = re.search(rf"(\d{{1,2}})\.\s*{_MONTH}\s*(\d{{4}})?{_DASH}(\d{{1,2}})\.\s*{_MONTH}\s*(\d{{4}})", t)
    if m:
        d1, mon1, y1, d2, mon2, y2 = m.groups()
        end = date(int(y2), month_number(mon2), int(d2))
        start_year = int(y1) if y1 else end.year
        start = date(start_year, month_number(mon1), int(d1))
        if start > end and not y1:
            start = start.replace(year=end.year - 1)
        return start, end

    # 3.–6. desember 2026
    m = re.search(rf"(\d{{1,2}})\.?{_DASH}(\d{{1,2}})\.\s*{_MONTH}\s*(\d{{4}})", t)
    if m:
        d1, d2, mon, y = m.groups()
        mo = month_number(mon)
        return date(int(y), mo, int(d1)), date(int(y), mo, int(d2))

    # 2. februar 2027 – 14 dager
    m = re.search(rf"(\d{{1,2}})\.\s*{_MONTH}\s*(\d{{4}})(?:{_DASH}(\d+)\s*dag)?", t)
    if m:
        d, mon, y, days = m.groups()
        start = date(int(y), month_number(mon), int(d))
        end = start + timedelta(days=int(days) - 1) if days else start
        return start, end

    raise ValueError(f"Fant ingen dato i {text!r}")


def parse_numeric(text: str) -> datetime:
    """'13.12.2026 17:00' -> datetime. Klokkeslett er valgfritt."""
    t = _clean(text)
    m = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})(?:\s+(?:kl\.?\s*)?(\d{1,2})[:.](\d{2}))?", t)
    if not m:
        raise ValueError(f"Fant ingen dato i {text!r}")
    d, mo, y, hh, mm = m.groups()
    return datetime(int(y), int(mo), int(d), int(hh or 0), int(mm or 0))


def infer_year(month: int, day: int, today: date) -> int:
    """For lister uten årstall: datoer mer enn 2 måneder bak i tid gjelder neste år."""
    candidate = date(today.year, month, day)
    if candidate < today - timedelta(days=60):
        return today.year + 1
    return today.year
