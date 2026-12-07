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


_TIME = re.compile(r"(?<![\d.])([01]?\d|2[0-3])[:.]([0-5]\d)(?![\d])(?:\s*[-–—]\s*([01]?\d|2[0-3])[:.]([0-5]\d))?")


def parse_any(text: str, today: date) -> tuple[datetime, datetime | None, bool]:
    """Tolker de fleste norske datoformater på nettsider.

    Returnerer (start, slutt eller None, heldags). Støtter ISO-datoer, 13.12.2026, 13/12/2026,
    «8. des.», «8 desember 2026», «21.–22. nov.» og klokkeslett som «kl. 19:00» eller «19.00–21.00».
    År som mangler, gjettes (datoer langt tilbake i tid gjelder neste år).
    """
    t = _clean(text)
    m = re.search(r"(20\d\d)-(\d\d)-(\d\d)(?:[t ](\d\d):(\d\d))?", t)
    if m:
        y, mo, d, hh, mm = m.groups()
        start = datetime(int(y), int(mo), int(d), int(hh or 0), int(mm or 0))
        return start, None, hh is None
    end_date = None
    m = re.search(r"(\d{1,2})[./](\d{1,2})[./](\d{2,4})", t)
    if m:
        d, mo, y = (int(x) for x in m.groups())
        y = y + 2000 if y < 100 else y
        day = date(y, mo, d)
        rest = t[m.end():]
        m2 = re.match(r"\s*[-–—]\s*(\d{1,2})[./](\d{1,2})[./](\d{2,4})", rest)
        if m2:
            d2, mo2, y2 = (int(x) for x in m2.groups())
            end_date = date(y2 + 2000 if y2 < 100 else y2, mo2, d2)
            rest = rest[m2.end():]
        tail = rest
    else:
        pat = rf"(\d{{1,2}})\.?(?:\s*{_MONTH}\s*(\d{{4}})?)?\s*[-–—]\s*(\d{{1,2}})\.?\s*{_MONTH}\s*(\d{{4}})?"
        m = re.search(pat, t)
        if m and m.group(5) in MONTHS and (not m.group(2) or m.group(2) in MONTHS):
            d1, mon1, y1, d2, mon2, y2 = m.groups()
            mo2 = month_number(mon2)
            mo1 = month_number(mon1) if mon1 and mon1 in MONTHS else mo2
            yy2 = int(y2) if y2 else infer_year(mo2, int(d2), today)
            yy1 = int(y1) if y1 else (yy2 if mo1 <= mo2 else yy2 - 1)
            day, end_date = date(yy1, mo1, int(d1)), date(yy2, mo2, int(d2))
            tail = t[m.end():]
        else:
            m = None
            for cand in re.finditer(rf"(\d{{1,2}})\.?\s*{_MONTH}\s*(\d{{4}})?", t):
                if cand.group(2) in MONTHS:
                    m = cand
                    break
            if not m:
                raise ValueError(f"Fant ingen dato i {text!r}")
            d, mon, y = m.groups()
            mo = month_number(mon)
            day = date(int(y) if y else infer_year(mo, int(d), today), mo, int(d))
            tail = t[m.end():]
    tm = _TIME.search(tail) or _TIME.search(t[: m.start()] if m else "")
    if tm:
        h1, m1, h2, m2_ = tm.groups()
        start = datetime.combine(day, datetime.min.time()).replace(hour=int(h1), minute=int(m1))
        end = None
        if h2:
            end = datetime.combine(end_date or day, datetime.min.time()).replace(hour=int(h2), minute=int(m2_))
        elif end_date and end_date != day:
            end = datetime.combine(end_date, datetime.min.time())
        return start, end, False
    start = datetime.combine(day, datetime.min.time())
    end = datetime.combine(end_date, datetime.min.time()) if end_date and end_date != day else None
    return start, end, True
