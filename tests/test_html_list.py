from datetime import date

from importer.adapters import html_list
from importer.dates import parse_any

HTML = """<div class="event"><a class="link" href="/kalender/1"><img src="/a.jpg">
<div class="title">Bønn og lovsang</div><time>mandag 7. desember 2026</time><div>19:00</div></a></div>"""


def test_html_list_parse():
    src = {"id": "x", "url": "https://ex.no/kalender", "item": "div.event a.link", "title": ".title"}
    ev = html_list.parse(HTML, src, date(2026, 12, 1))
    assert len(ev) == 1 and ev[0].title == "Bønn og lovsang" and ev[0].start.hour == 19
    assert ev[0].url == "https://ex.no/kalender/1" and ev[0].image == "https://ex.no/a.jpg"


def test_parse_any_ranges():
    s, e, all_day = parse_any("30. des - 2. jan", date(2026, 12, 7))
    assert (s.year, s.month, s.day, e.year, e.month, e.day, all_day) == (2026, 12, 30, 2027, 1, 2, True)
    s, e, _ = parse_any("Fredag 15.01.2027 kl. 18.00 - 21.00", date(2026, 12, 7))
    assert s.hour == 18 and e.hour == 21
