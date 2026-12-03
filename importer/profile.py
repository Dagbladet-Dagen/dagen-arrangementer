"""Henter en enkel profil for arrangøren fra forsiden av nettstedet deres:
beskrivelse (og:description / meta description), bilde (og:image) og ikon.

Tekst og bilder i sources.yaml (description, image, logo) går foran det som hentes.
"""
from __future__ import annotations

from bs4 import BeautifulSoup

from .adapters.util import absolute, text


def _meta(soup, *names):
    for n in names:
        tag = soup.find("meta", attrs={"property": n}) or soup.find("meta", attrs={"name": n})
        if tag and tag.get("content"):
            return tag["content"].strip()
    return None


def parse(html: str, url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    desc = _meta(soup, "og:description", "description", "twitter:description")
    image = _meta(soup, "og:image", "twitter:image")
    icon = None
    for rel in ("apple-touch-icon", "icon", "shortcut icon"):
        link = soup.find("link", rel=lambda v: v and rel in (" ".join(v) if isinstance(v, list) else v).lower())
        if link and link.get("href"):
            icon = absolute(url, link["href"])
            break
    return {
        "description": text(desc, 300) or None,
        "image": absolute(url, image) if image else None,
        "logo": icon,
    }


def fetch(source: dict, http) -> dict:
    if not source.get("website"):
        return {}
    try:
        return parse(http.text(source["website"]), source["website"])
    except Exception:  # noqa: BLE001 – profilen er pynt, ikke kritisk
        return {}
