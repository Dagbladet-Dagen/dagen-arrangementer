# Dagen Arrangementer – automatisk henting

Henter arrangementer hver natt fra arrangørenes egne kalendere og publiserer dem som:

- `docs/events.json` – alle kommende arrangementer, til visning på a.dagen.no og dagen.no
- `docs/events.ics` – samme liste som kalenderabonnement
- `docs/index.html` – en enkel kalenderside med filter på arrangør, sted og søk

Første versjon dekker de fem kundene som har henteavtale i dag.

| Arrangør | Kilde | Metode |
|---|---|---|
| Den Norske Israelsmisjon | israelsmisjonen.no | WordPress + The Events Calendar (API) |
| Bergens Indremisjon Betlehem | betlehem.no/hva-skjer/kalender | Webflow-liste |
| Hemsedal Høyfjellsenter | fjells.no, kategori «arrangement» | WordPress-innlegg, dato fra «Tid:» |
| Norea Mediemisjon | norea.no/moteversikt | Møteoversikt + detaljside |
| Plussreiser | plussreiser.no/reiser | Reisekalender |

## Slik virker det

1. GitHub Actions kjører `python -m importer.run` hver natt (`.github/workflows/hent-arrangementer.yml`). Den kan også startes for hånd under **Actions → Hent arrangementer → Run workflow**.
2. Hver kilde har sin egen adapter i `importer/adapters/`. Alle gir samme format (`importer/model.py`).
3. Feiler en kilde, beholdes forrige henting for den kilden, og kjøringen markeres som feilet. Da får eieren av repoen e-post fra GitHub.
4. Resultatet lagres i `docs/` og publiseres med GitHub Pages.

## Legge til en ny arrangør

Legg til en blokk i `sources.yaml`. Bruker arrangøren en kalendertype vi allerede støtter (for eksempel WordPress med The Events Calendar), holder det med `adapter: tribe` og nettadressen. Andre kalendertyper trenger en ny adapter.

## Kjøre lokalt

```bash
pip install -r requirements.txt
python -m pytest -q
python -m importer.run            # alle kilder
python -m importer.run --only dni # bare én kilde
```

## Vise kalenderen

- Hele siden: `https://<github-bruker>.github.io/dagen-arrangementer/`
- Innebygd uten overskrift: legg til `?embed=1`. `&org=dni` viser én arrangør, `&limit=6` viser de seks neste.
- I Labrador: et HTML-element med `<iframe src="…/?embed=1&limit=6">`, eller et skript som leser `events.json`.

## Ikke med i denne versjonen

- Facebook-arrangementer. Meta gir ikke lenger tredjeparter tilgang til arrangementer fra sider.
- Moderering, egen innlogging for arrangører og karusellen på forsiden av dagen.no.
