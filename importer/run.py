"""Henter arrangementer fra alle kilder i sources.yaml og skriver
docs/events.json og docs/events.ics.

Kjør:  python -m importer.run
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import yaml

from .adapters import ADAPTERS
from .http import Http
from .model import OSLO, Event
from . import profile as profile_mod
from .typer import classify
from .geo import Geocoder, locate

ROOT = Path(__file__).resolve().parent.parent
DAYS_AHEAD = 400


def load_sources(path: Path) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def keep(e: Event, today: date) -> bool:
    last = (e.end or e.start).date()
    return last >= today and e.start.date() <= today + timedelta(days=DAYS_AHEAD)


def ics(events: list[dict], organizers: dict) -> str:
    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

    def stamp(iso: str, all_day: bool, plus_day: bool = False) -> str:
        dt = datetime.fromisoformat(iso)
        if all_day:
            d = dt.date() + (timedelta(days=1) if plus_day else timedelta())
            return f";VALUE=DATE:{d:%Y%m%d}"
        return f";TZID=Europe/Oslo:{dt:%Y%m%dT%H%M%S}"

    now = datetime.now(OSLO).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Dagen//Arrangementer//NO", "X-WR-CALNAME:Dagen Arrangementer"]
    for e in events:
        lines += ["BEGIN:VEVENT", f"UID:{e['id']}@arrangementer.dagen.no", f"DTSTAMP:{now}",
                  f"DTSTART{stamp(e['start'], e['all_day'])}"]
        if e["end"]:
            lines.append(f"DTEND{stamp(e['end'], e['all_day'], plus_day=True)}")
        lines += [f"SUMMARY:{esc(e['title'])}", f"URL:{e['url']}",
                  f"DESCRIPTION:{esc(organizers[e['organizer_id']]['name'])}"]
        if e.get("venue") or e.get("address"):
            lines.append(f"LOCATION:{esc(', '.join(x for x in [e.get('venue'), e.get('address')] if x))}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", default=str(ROOT / "sources.yaml"))
    ap.add_argument("--out", default=str(ROOT / "docs"))
    ap.add_argument("--only", help="kjør bare denne kilden (id)")
    args = ap.parse_args(argv)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    today = datetime.now(OSLO).date()
    sources = [x for x in load_sources(Path(args.sources)) if x.get("enabled") is not False]
    public = [x for x in sources if not x.get("preview")]
    preview = [x for x in sources if x.get("preview")]
    http = Http()
    code = build(public, out, "events.json", today, http, args.only, write_ics=True)
    if preview and not (args.only and args.only not in {x["id"] for x in preview}):
        # Forhåndsvisninger for prospekter: egen fil, hentes én gang i døgnet, påvirker ikke feilkoden.
        pv = out / "forhandsvisning.json"
        fresh = pv.exists() and json.loads(pv.read_text(encoding="utf-8")).get("generated_at", "")[:10] == today.isoformat()
        if args.only or not fresh:
            build(preview, out, "forhandsvisning.json", today, http, args.only, write_ics=False)
    return code


def build(sources: list[dict], out: Path, filename: str, today: date, http, only: str | None, write_ics: bool) -> int:
    previous, old_orgs = {}, {}
    if (out / filename).exists():
        old = json.loads((out / filename).read_text(encoding="utf-8"))
        for e in old.get("events", []):
            previous.setdefault(e["organizer_id"], []).append(e)
        old_orgs = {o["id"]: o for o in old.get("organizers", [])}

    all_events, status = [], []
    for src in sources:
        if src.get("enabled") is False:
            continue
        if only and src["id"] != only:
            all_events += previous.get(src["id"], [])
            continue
        try:
            found = ADAPTERS[src["adapter"]](src, http, today)
            for e in found:
                e.types = classify(e.title, e.category, e.description, src.get("types"))
            kept = [e.to_dict() for e in found if keep(e, today)]
            all_events += kept
            st = {"id": src["id"], "ok": True, "found": len(found), "upcoming": len(kept)}
            if not kept and previous.get(src["id"]):
                st["warning"] = "Fant ingen kommende arrangementer, men hadde det sist. Sjekk kilden."
        except Exception as ex:  # noqa: BLE001
            # Behold forrige henting, så kalenderen ikke tømmes når en side er nede.
            kept_old = [e for e in previous.get(src["id"], []) if datetime.fromisoformat(e["end"] or e["start"]).date() >= today]
            all_events += kept_old
            st = {"id": src["id"], "ok": False, "error": str(ex)[:300], "kept_from_last_run": len(kept_old)}
        status.append(st)
        print(json.dumps(st, ensure_ascii=False))

    seen, unique = set(), []
    for e in sorted(all_events, key=lambda e: e["start"]):
        if e["id"] not in seen:
            seen.add(e["id"])
            unique.append(e)

    # Plassering på kartet
    geo = Geocoder(out / "geo-cache.json")
    by_id = {s["id"]: s for s in sources}
    for e in unique:
        hit = locate(e, by_id.get(e["organizer_id"], {}), geo)
        e["geo"] = hit
    geo.save()

    organizers = {}
    for s in sources:
        if s.get("adapter") == "google_sheet" or s.get("enabled") is False:
            continue
        o = {"id": s["id"], "name": s.get("name"), "region": s.get("region"),
             "website": s.get("website"), "featured": bool(s.get("featured"))}
        if s.get("preview"):
            o["preview"] = True
        # Profil fra nettsiden (beskrivelse, bilde, ikon) hentes på nytt hver 7. dag
        prev = old_orgs.get(s["id"], {})
        fresh = prev.get("profile_date") and (today - date.fromisoformat(prev["profile_date"])).days < 7
        if fresh and prev.get("profile") is not None:
            prof, pdate = prev["profile"], prev["profile_date"]
        else:
            prof, pdate = profile_mod.fetch(s, http), today.isoformat()
        o["profile"] = {k: s.get(k) or (prof or {}).get(k) for k in ("description", "image", "logo")}
        if s.get("headline") or s.get("gallery"):  # til salgsforslaget og annonsen i papiravisen
            o["pitch"] = {"headline": s.get("headline"), "gallery": s.get("gallery") or []}
        o["profile_date"] = pdate
        organizers[s["id"]] = o
    for e in unique:  # arrangører som bare har enkeltarrangementer
        if e["organizer_id"] not in organizers:
            organizers[e["organizer_id"]] = {"id": e["organizer_id"], "name": e.get("organizer_name") or e["organizer_id"],
                                             "region": e.get("region"), "website": None, "featured": False,
                                             "profile": {"description": None, "image": e.get("image"), "logo": None}}
    payload = {
        "generated_at": datetime.now(OSLO).isoformat(timespec="seconds"),
        "organizers": list(organizers.values()),
        "sources": status,
        "events": unique,
    }
    old_path = out / filename
    if old_path.exists():
        old = json.loads(old_path.read_text(encoding="utf-8"))
        same = {k: old.get(k) for k in ("organizers", "sources", "events")} == {k: payload[k] for k in ("organizers", "sources", "events")}
        if same and (not write_ics or all((out / "ics" / f"{oid}.ics").exists() for oid in organizers)):
            print("Ingen endringer siden forrige kjøring.")
            return 0 if all(s["ok"] for s in status) else 1
    old_path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    if not write_ics:
        print(f"{len(unique)} arrangementer skrevet til {old_path}")
        return 0 if all(s["ok"] for s in status) else 1
    (out / "events.ics").write_text(ics(unique, organizers), encoding="utf-8")
    (out / "ics").mkdir(exist_ok=True)
    for oid in organizers:
        (out / "ics" / f"{oid}.ics").write_text(ics([e for e in unique if e["organizer_id"] == oid], organizers), encoding="utf-8")
    print(f"{len(unique)} arrangementer skrevet til {out}")
    return 0 if all(s["ok"] for s in status) else 1


if __name__ == "__main__":
    sys.exit(main())
