"""Enkel HTTP-klient med høflig User-Agent, tidsavbrudd og nye forsøk."""
from __future__ import annotations

import time

import requests

USER_AGENT = "DagenArrangementer/0.1 (+https://www.dagen.no; annonse@dagen.no)"


class Http:
    def __init__(self, timeout: int = 30, retries: int = 2, pause: float = 0.5) -> None:
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "nb-NO,nb;q=0.9"})
        self.timeout = timeout
        self.retries = retries
        self.pause = pause

    def get(self, url: str, **params) -> requests.Response:
        last: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                r = self.session.get(url, params=params or None, timeout=self.timeout)
                r.raise_for_status()
                time.sleep(self.pause)
                return r
            except requests.RequestException as e:  # nettverk eller 4xx/5xx
                last = e
                time.sleep(2 * (attempt + 1))
        raise RuntimeError(f"Klarte ikke å hente {url}: {last}")

    def json(self, url: str, **params):
        return self.get(url, **params).json()

    def text(self, url: str, **params) -> str:
        r = self.get(url, **params)
        r.encoding = r.encoding or "utf-8"
        return r.text
