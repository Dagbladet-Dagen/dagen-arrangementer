from datetime import date

from importer.adapters import ical

ICS = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:a1
DTSTART;TZID=Europe/Oslo:20270115T190000
DTEND;TZID=Europe/Oslo:20270115T210000
SUMMARY:Julekonsert
LOCATION:Betlehem, Bergen
URL:https://example.no/konsert
END:VEVENT
BEGIN:VEVENT
UID:w1
DTSTART;TZID=Europe/Oslo:20270104T110000
RRULE:FREQ=WEEKLY
SUMMARY:Bønnemøte
END:VEVENT
BEGIN:VEVENT
UID:d1
DTSTART;VALUE=DATE:20270201
DTEND;VALUE=DATE:20270204
SUMMARY:Leir
END:VEVENT
END:VCALENDAR
"""


def test_ical_parse():
    ev = ical.parse(ICS.encode(), "x", date(2027, 1, 1))
    titles = [e.title for e in ev]
    assert titles.count("Bønnemøte") == 4  # gjentakelser begrenses
    k = next(e for e in ev if e.title == "Julekonsert")
    assert k.start.hour == 19 and k.venue == "Betlehem" and k.url == "https://example.no/konsert"
    leir = next(e for e in ev if e.title == "Leir")
    assert leir.all_day and leir.end.day == 3
