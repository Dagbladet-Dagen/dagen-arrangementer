"""Plassering av arrangementer på kartet (OpenStreetMap Nominatim).

Rekkefølge: adresse → stedsnavn → sted i tittelen (geo_title: true) («Flekkerøy bedehus – …», «… på Nærbø bedehus»)
→ arrangørens faste sted (location: i sources.yaml). map: false i sources.yaml holder en kilde utenfor kartet.
Svarene lagres i docs/geo-cache.json, så hvert sted bare slås opp én gang (Nominatim tillater 1 oppslag i sekundet).
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

import requests

URL = "https://nominatim.openstreetmap.org/search"
UA = "DagenArrangementer/0.1 (+https://dagbladet-dagen.github.io/dagen-arrangementer/)"
MAX_NEW = 80  # nye oppslag per kjøring; resten tas neste gang


class Geocoder:
    def __init__(self, cache_path: Path):
        self.path = cache_path
        self.cache: dict[str, list | None] = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
        self.new = 0
        self._last = 0.0

    def lookup(self, query: str) -> list | None:
        q = re.sub(r"\s+", " ", query).strip(" ,-–")
        if len(q) < 3:
            return None
        key = q.lower()
        if key in self.cache:
            return self.cache[key]
        if self.new >= MAX_NEW:
            return None
        self.new += 1
        time.sleep(max(0.0, 1.1 - (time.time() - self._last)))
        self._last = time.time()
        try:
            r = requests.get(URL, params={"q": q, "countrycodes": "no", "format": "jsonv2", "addressdetails": 1, "limit": 1},
                             headers={"User-Agent": UA, "Accept-Language": "nb"}, timeout=20)
            r.raise_for_status()
            hits = r.json()
        except Exception:  # noqa: BLE001 – prøv igjen neste kjøring
            self.new -= 1
            return None
        val = None
        if hits:
            h = hits[0]
            a = h.get("address", {})
            fylke = a.get("county") or a.get("state") or a.get("city")
            val = [round(float(h["lat"]), 5), round(float(h["lon"]), 5), fylke]
        self.cache[key] = val
        return val

    def save(self) -> None:
        self.path.write_text(json.dumps(self.cache, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")


def _from_title(title: str) -> list[str]:
    """Stedsnavn i titler som «Flekkerøy bedehus - Brit Kari Urdal» eller «Misjonssalen, Grimstad - Per Birkeli»."""
    out = []
    first = re.split(r"\s+[-–—|:]\s+", title)[0].strip()
    m = re.search(r"\b(?:på|i)\s+([A-ZÆØÅ][\wæøåÆØÅ\- ]+)", first)
    if m:
        out.append(m.group(1))
    out.append(first)
    if "," in first:
        out.append(first.split(",")[-1])  # tettstedet som reserve
    return out


def locate(e: dict, src: dict, geo: Geocoder) -> list | None:
    if src.get("map") is False:
        return None
    tries = []
    if e.get("address"):
        tries.append(e["address"])
    if e.get("venue"):
        city = (e.get("address") or "").split(",")[-1]
        tries.append(f"{e['venue']}, {re.sub(r'^\\s*\\d{4}\\s*', '', city)}" if city else e["venue"])
    if src.get("geo_title"):  # bare for kilder der titlene er stedsnavn (Norea, Israelsmisjonen)
        tries += _from_title(e["title"])
    if src.get("location"):
        tries.append(src["location"])
    for q in tries:
        hit = geo.lookup(q)
        if hit:
            return hit
    return None
