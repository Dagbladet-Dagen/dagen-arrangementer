"""Én adapter per type kalender. Hver adapter har funksjonen
fetch(source, http, today) -> list[Event].
"""
from . import tribe, wp_posts_tid, webflow_list, norea, plussreiser

ADAPTERS = {
    "tribe": tribe.fetch,                # WordPress + The Events Calendar (REST-API)
    "wp_posts_tid": wp_posts_tid.fetch,  # WordPress-innlegg med «Tid: …» i utdraget
    "webflow_list": webflow_list.fetch,  # Webflow CMS-liste (.event-list-item)
    "norea": norea.fetch,                # Norea sin møteoversikt
    "plussreiser": plussreiser.fetch,    # Plussreiser sin reisekalender
}
