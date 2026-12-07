"""Felles datamodell for arrangementer."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field, asdict
from datetime import datetime
from zoneinfo import ZoneInfo

OSLO = ZoneInfo("Europe/Oslo")


@dataclass
class Event:
    organizer_id: str
    title: str
    start: datetime
    url: str
    end: datetime | None = None
    all_day: bool = False
    image: str | None = None
    venue: str | None = None
    address: str | None = None
    category: str | None = None
    registration: bool = False
    price: str | None = None
    description: str | None = None
    organizer_name: str | None = None   # for enkeltarrangementer fra skjema
    region: str | None = None           # for enkeltarrangementer fra skjema
    paid: bool = False                  # betalt plass i karusellen
    types: list[str] = field(default_factory=list)  # arrangementstyper til filteret (se typer.py)
    id: str = field(default="")

    def __post_init__(self) -> None:
        if self.start.tzinfo is None:
            self.start = self.start.replace(tzinfo=OSLO)
        if self.end is not None and self.end.tzinfo is None:
            self.end = self.end.replace(tzinfo=OSLO)
        if not self.id:
            key = f"{self.organizer_id}|{self.url}|{self.start.isoformat()}"
            self.id = f"{self.organizer_id}-{hashlib.sha1(key.encode()).hexdigest()[:10]}"

    def to_dict(self) -> dict:
        d = asdict(self)
        d["start"] = self.start.isoformat()
        d["end"] = self.end.isoformat() if self.end else None
        return d
