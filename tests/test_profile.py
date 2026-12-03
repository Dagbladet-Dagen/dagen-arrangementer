from importer import profile


def test_profile_parse():
    html = """<html><head><meta property="og:description" content="Vi har m&oslash;ter i hele landet.">
    <meta property="og:image" content="/bilder/forside.jpg"><link rel="apple-touch-icon" href="/ikon.png"></head></html>"""
    p = profile.parse(html, "https://eksempel.no/")
    assert p == {"description": "Vi har møter i hele landet.", "image": "https://eksempel.no/bilder/forside.jpg",
                 "logo": "https://eksempel.no/ikon.png"}
