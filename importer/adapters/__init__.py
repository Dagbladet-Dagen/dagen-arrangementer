"""Én adapter per type kalender. Hver adapter har funksjonen
fetch(source, http, today) -> list[Event].
"""
from . import google_sheet, ical, norea, plussreiser, squarespace, tribe, webflow_list, wp_posts_tid

ADAPTERS = {
    "tribe": tribe.fetch,                # WordPress + The Events Calendar (REST-API)
    "wp_posts_tid": wp_posts_tid.fetch,  # WordPress-innlegg med «Tid: …» i utdraget
    "webflow_list": webflow_list.fetch,  # Webflow CMS-liste (.event-list-item)
    "norea": norea.fetch,                # Norea sin møteoversikt
    "plussreiser": plussreiser.fetch,    # Plussreiser sin reisekalender
    "google_sheet": google_sheet.fetch,  # enkeltarrangementer bestilt via skjema
    "ical": ical.fetch,                  # iCal-feed (.ics), f.eks. Google Kalender
    "squarespace": squarespace.fetch,    # Squarespace-arrangementer (?format=json)
}
