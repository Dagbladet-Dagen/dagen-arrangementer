"""Tester mot utdrag av ekte HTML/JSON fra kildene (hentet 3. desember 2026)."""
from datetime import date, datetime

import pytest

from importer.adapters import norea, plussreiser, tribe, webflow_list, wp_posts_tid
from importer.dates import infer_year, parse_numeric, parse_period

TODAY = date(2026, 12, 3)


@pytest.mark.parametrize("text,start,end", [
    (" 3.–6. desember 2026 ", date(2026, 12, 3), date(2026, 12, 6)),
    (" 28. desember 2026–1. januar 2027 ", date(2026, 12, 28), date(2027, 1, 1)),
    (" 11. februar–14. februar 2027 ", date(2027, 2, 11), date(2027, 2, 14)),
    ("  19. mars–24. mars 2027   ", date(2027, 3, 19), date(2027, 3, 24)),
    (" 25. juni–6. juli 2027", date(2027, 6, 25), date(2027, 7, 6)),
    ("2. februar 2027 – 14 dager", date(2027, 2, 2), date(2027, 2, 15)),
    ("26. februar 2027 – 3 dager", date(2027, 2, 26), date(2027, 2, 28)),
])
def test_parse_period(text, start, end):
    assert parse_period(text) == (start, end)


def test_parse_numeric_and_year():
    assert parse_numeric("13.12.2026 17:00") == datetime(2026, 12, 13, 17, 0)
    assert parse_numeric("8.1.2027 19:30") == datetime(2027, 1, 8, 19, 30)
    assert infer_year(1, 10, TODAY) == 2027
    assert infer_year(12, 4, TODAY) == 2026


def test_tribe():
    data = {"total_pages": 1, "events": [{
        "status": "publish", "title": "Felles Bibeltime Nærbø Bedehus",
        "start_date": "2026-12-03 19:00:00", "end_date": "2026-12-03 21:00:00", "all_day": False,
        "url": "https://www.israelsmisjonen.no/arrangement/felles-bibeltime-naerbo-bedehus/",
        "image": {"url": "https://www.israelsmisjonen.no/x.jpg"},
        "venue": {"venue": "Nærbø bedehus", "address": "Vålandsvegen 2,4365 Nærbø"},
        "categories": [], "cost": "", "description": "<p>Velkommen til Felles Bibeltime</p>",
    }, {"status": "publish", "title": "Uten sted", "start_date": "2026-12-05 12:00:00",
        "end_date": "2026-12-05 16:30:00", "all_day": False, "url": "https://x/2", "venue": [], "image": False}]}
    ev = tribe.parse(data, "dni")
    assert len(ev) == 2
    assert ev[0].venue == "Nærbø bedehus" and ev[0].start.hour == 19 and ev[0].end.hour == 21
    assert ev[0].image.endswith("x.jpg") and ev[0].description == "Velkommen til Felles Bibeltime"
    assert ev[1].venue is None and ev[1].image is None


def test_wp_posts_tid():
    posts = [{
        "title": {"rendered": "Nyttårstreff 2026/27"}, "link": "https://fjells.no/nyttarstreff-26-27/",
        "excerpt": {"rendered": "<p><strong>Tid:</strong> 28. desember 2026–1. januar 2027 <br />\n"
                                 "<strong>Alder:</strong> 20+ <br />\n<strong>Pris:</strong> 3650,- <br />"},
        "content": {"rendered": "<p>Nyttår med gamle og nye venner!</p>"},
        "_embedded": {"wp:featuredmedia": [{"source_url": "https://fjells.no/bilde.jpg"}]},
    }, {"title": {"rendered": "Påsketreff 2027"}, "link": "https://fjells.no/pasketreff-2027/",
        "excerpt": {"rendered": "<p> Tid:  19. mars–24. mars 2027   Alder:  20-40   Pris:  4650,-  Unik klassiker </p>"}},
        {"title": {"rendered": "Nyhet uten dato"}, "link": "x", "excerpt": {"rendered": "<p>Hei</p>"}}]
    ev = wp_posts_tid.parse(posts, "hemsedal")
    assert [e.title for e in ev] == ["Nyttårstreff 2026/27", "Påsketreff 2027"]
    assert ev[0].start.date() == date(2026, 12, 28) and ev[0].end.date() == date(2027, 1, 1)
    assert ev[0].all_day and ev[0].price == "3650 kr" and ev[0].image == "https://fjells.no/bilde.jpg"
    assert ev[1].start.date() == date(2027, 3, 19)


BETLEHEM = """<div class="w-dyn-items">
<div role="listitem" class="event-list-item w-dyn-item"><a href="/arrangementer/formiddagstreff-d3485" class="grid w-inline-block">
<div class="mediacontainer"><img src="https://cdn.example/Formiddagstreff.png" class="mediaelement"></div>
<div class="event-list-metawrapper"><h3 class="t3-medium">Formiddagstreff</h3><div class="news-meta">
<p class="news-meta-item">3.12.2026 11:00</p><p class="news-meta-item news-meta-item--icon w-condition-invisible"></p>
<p class="news-meta-item">Godt voksne</p></div><div class="tag w-condition-invisible">Har påmelding</div></div></a></div>
<div role="listitem" class="event-list-item w-dyn-item"><a href="/arrangementer/julekonsert---stralande-jul" class="grid w-inline-block">
<div class="mediacontainer"><img src="https://cdn.example/IMG_8097.JPG" class="mediaelement"><img src="https://cdn.example/UVYA.png" class="mediaelement w-condition-invisible"></div>
<div class="event-list-metawrapper"><h3 class="t3-medium">Julekonsert - Strålande jul</h3><div class="news-meta">
<p class="news-meta-item">13.12.2026 17:00</p><p class="news-meta-item news-meta-item--icon w-condition-invisible"></p>
<p class="news-meta-item w-dyn-bind-empty"></p></div><div class="tag">Har påmelding</div></div></a></div>
</div>"""


def test_webflow_list():
    ev = webflow_list.parse(BETLEHEM, "https://www.betlehem.no/hva-skjer/kalender", "betlehem")
    assert len(ev) == 2
    assert ev[0].url == "https://www.betlehem.no/arrangementer/formiddagstreff-d3485"
    assert ev[0].category == "Godt voksne" and not ev[0].registration
    assert ev[1].start == datetime(2026, 12, 13, 17, 0, tzinfo=ev[1].start.tzinfo)
    assert ev[1].registration and ev[1].category is None and ev[1].image.endswith("IMG_8097.JPG")


NOREA_LIST = """<div class="list"><div class="event-item"><a href="https://norea.no/kalenderhendelse/calendar_event/8770791">
<div class="image-info"><table class="info-table"><tbody><tr><td class="time-info"><div class="month">des.</div>
<div class="num"> 4</div><div class="day">fr.</div><div class="time">19:30</div></td>
<td><img class="image-element" src="https://cdn.example/n.png.webp"></td></tr></tbody></table></div>
<div class="text-block"><div class="wrapper"><div class="title">Byremo Ung Voksen - Priscila Assis og Elisabeth Wollenschläger</div></div></div></a></div>
<div class="event-item"><a href="/kalenderhendelse/calendar_event/1"><div class="month">jan.</div><div class="num">10</div>
<div class="time">11:00</div><div class="title">Noreamøte</div></a></div></div>"""
NOREA_DETAIL = """<div class="event"><h2>Byremo Ung Voksen</h2><time datetime="2026-12-04">Fredag, desember 4
 (19:30 — 21:30)</time></div>"""


def test_norea():
    rows = norea.parse_list(NOREA_LIST, "https://norea.no/moteversikt")
    assert len(rows) == 2 and rows[1]["url"] == "https://norea.no/kalenderhendelse/calendar_event/1"
    e = norea.build(rows[0], "norea", TODAY, norea.parse_detail(NOREA_DETAIL))
    assert e.start == datetime(2026, 12, 4, 19, 30, tzinfo=e.start.tzinfo) and e.end.hour == 21
    e2 = norea.build(rows[1], "norea", TODAY)  # uten detaljside: året gjettes
    assert e2.start.date() == date(2027, 1, 10) and e2.start.hour == 11


PLUSS = """<a class="border-0 h-100 card" href="/reiser/srilanka27"><noscript><div class="card__image h-100"
style="background-image: url(/imager/abc/Bentota.jpg);" role="img"></div></noscript>
<span>På forespørsel</span><span class="card__subheading">Kun 1 ledig rom!</span><h2 class="card__heading">Sri Lanka</h2>
<span class="card__date">2. februar 2027 – 14 dager</span><span class="card__team">Turteam:
     Arve Mork</span></a>
<a class="border-0 h-100 card" href="/reiser/srilanka27"><h2 class="card__heading">Duplikat</h2><span class="card__date">2. februar 2027 – 14 dager</span></a>"""


def test_plussreiser():
    ev = plussreiser.parse(PLUSS, "https://plussreiser.no/reiser", "plussreiser")
    assert len(ev) == 1
    e = ev[0]
    assert e.title == "Sri Lanka" and e.start.date() == date(2027, 2, 2) and e.end.date() == date(2027, 2, 15)
    assert e.image == "https://plussreiser.no/imager/abc/Bentota.jpg"
    assert "Turteam: Arve Mork" in e.description and "På forespørsel" in e.description


SHEET = """Tidsmerke,Godkjent,Arrangør,Fylke,Tittel,Startdato,Starttid,Sluttdato,Sluttid,Sted,Adresse,Lenke,Bilde,Kategori,Beskrivelse,Karusell
04.12.2026 10:00:00,Ja,Salem Menighet,Vestland,Julekonsert,12.12.2026,19:00,,21:00,Salem,Storgata 1,https://salem.no/jul,,Konsert,Velkommen!,Ja
04.12.2026 10:05:00,,Ikke Godkjent,Oslo,Venter,13.12.2026,18:00,,,,,,,,,
04.12.2026 10:06:00,ja,Leir AS,Agder,Vinterleir,2027-02-19,,2027-02-21,,,,,,Leir,,Nei
"""


def test_google_sheet():
    from importer.adapters import google_sheet
    ev = google_sheet.parse(SHEET, "enkelt")
    assert [e.title for e in ev] == ["Julekonsert", "Vinterleir"]
    a, b = ev
    assert a.organizer_id == "enkelt-salem-menighet" and a.organizer_name == "Salem Menighet" and a.region == "Vestland"
    assert a.start == datetime(2026, 12, 12, 19, 0, tzinfo=a.start.tzinfo) and a.end.hour == 21 and a.paid
    assert b.all_day and b.end.date() == date(2027, 2, 21) and not b.paid
