"""Arrangementstyper til filteret i kalenderen.

Hvert arrangement får én eller flere typer ut fra tittel, kategori og beskrivelse.
Ny type: legg til en linje i TYPER (navn, ord som skal gi typen). Rekkefølgen er rekkefølgen i filteret.
En kilde kan også ha «types: [Reise]» i sources.yaml for å gi alle arrangementene sine en fast type.
"""
from __future__ import annotations

import re

TYPER: list[tuple[str, list[str]]] = [
    ("Møte", ["møte", "møter", "møtehelg", "misjonsmøte", "bønnemøte", "kveldsmøte", "samling", "bibeltime",
              "bibelhelg", "basar", "treff", "lovsang", "sangkveld", "bønn", "fest", "misjonsfest", "julefest"]),
    ("Gudstjeneste", ["gudstjeneste", "gudsteneste", "høymesse", "messe", "nattverd", "julaftengudstjeneste"]),
    ("Stevne", ["stevne", "sommerstevne", "vinterstevne", "festival", "sommerfest", "sommarfest"]),
    ("Retreat", ["retreat", "retreater", "stilledag", "stillhet", "stillhetsretreat", "taus"]),
    ("Leir", ["leir", "leirer", "camp", "sommerleir", "nyttårsleir", "vinterleir"]),
    ("Konferanse", ["konferanse", "konferansen", "seminar", "forum", "fagdag", "temadag", "temadager",
                    "symposium", "kongress", "landsmøte", "generalforsamling"]),
    ("Konsert", ["konsert", "konserter", "julekonsert", "korkonsert", "musikal", "musikkfest", "kor"]),
    ("Kurs", ["kurs", "kurset", "januarkurset", "webinar", "foredrag", "studiekveld", "disputas", "opplæring", "bibelskole"]),
    ("Reise", ["reise", "reiser", "tur til", "gruppereise", "pilegrim", "pilegrimsreise", "rundreise", "cruise", "teamtur"]),
    ("Barn og unge", ["barn", "barne", "ungdom", "tenåring", "ung", "unge voksne", "konfirmant", "familie", "familiehelg"]),
]
ANNET = "Annet"
NAMES = [n for n, _ in TYPER] + [ANNET]

# Korte ord må stå først i et ord («kor», ikke «dekor»); lengre ord kan stå hvor som helst («Adventsmøte», «Sommerleir»).
_SHORT = 3


def _pattern(words: list[str]) -> re.Pattern:
    parts = [(r"(?<![a-zæøå])" if len(w) <= _SHORT else "") + re.escape(w) for w in sorted(words, key=len, reverse=True)]
    return re.compile("|".join(parts), re.I)


_PATTERNS = [(name, _pattern(words)) for name, words in TYPER]


def classify(title: str, category: str | None = None, description: str | None = None, fixed: list[str] | None = None) -> list[str]:
    """Gir typene i filterrekkefølge (maks tre). Beskrivelsen brukes bare når tittel og kategori ikke sier noe."""
    found = set(fixed or [])
    if category and category in NAMES:
        found.add(category)
    for text in (f"{title} | {category or ''}", (description or "")[:200]):
        hits = {name for name, pat in _PATTERNS if pat.search(text)}
        found |= hits
        if found:
            break
    return [n for n in NAMES if n in found][:3] or [ANNET]
