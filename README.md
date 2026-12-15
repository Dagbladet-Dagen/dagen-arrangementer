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

## Karusellen på forsiden av dagen.no

`docs/karusell.html` erstatter Innocode-widgeten. Den viser arrangører med `featured: true` i `sources.yaml`
(Always on-kunder) og betalte enkeltarrangementer, maks tre per arrangør, og hvert gjentatte arrangement bare én gang.
Lenkene får `utm_source=dagen.no&utm_medium=arrangementskarusell`, så kundene kan se trafikken i sin egen statistikk.

```html
<iframe src="https://dagbladet-dagen.github.io/dagen-arrangementer/karusell.html?all=https%3A%2F%2Fdagbladet-dagen.github.io%2Fdagen-arrangementer%2F"
        width="100%" height="480" scrolling="no" frameborder="0" title="Arrangementer"></iframe>
```

## Enkeltarrangementer kunden bestiller selv

Bestillingsside for kunder: `docs/bestill.html` (https://dagbladet-dagen.github.io/dagen-arrangementer/bestill.html), 199 kr eks. mva., inkluderer plass i karusellen.
Siden har Dagens design og sender svarene rett til Google-skjemaet (https://docs.google.com/forms/d/e/1FAIpQLSeGnHYHrBXi-fRw1FU-LJKrSoCoKPMp8qCSq3-JAIHTG9UDjQ/viewform),
så de havner i det samme svararket. Feltene er koblet til skjemaet med `entry`-numrene øverst i skriptet på siden: endres et spørsmål i
Google-skjemaet, må numrene oppdateres der.

Skjemaet og svararket ligger i andreas@dagen.no. Dagen skriver «Ja» i kolonnen «Godkjent» når bestillingen er lagt inn i
Naviga, og «Nei» i «Karusell» hvis arrangementet ikke skal i karusellen. Fanen «Publisert» i svararket henter bare godkjente
rader og bare kolonnene som skal vises (ingen kontakt- eller fakturainfo).

Svararket publiseres **ikke**. Et eget regneark, «Dagen Arrangementer – offentlig liste (kun godkjente)», henter fanen
«Publisert» med `IMPORTRANGE` og er det eneste som er publisert på nettet (CSV). Adressen står i `sources.yaml` under
`enkelt`. Se `importer/adapters/google_sheet.py` for kolonnenavnene.

## Arrangørsider

Hver arrangør har en egen side: `arrangor.html?id=<id>` (f.eks. `arrangor.html?id=hemsedal`). Siden viser bilde, logo og
omtale, neste arrangement, alle arrangementene per måned og en kalenderlenke (`ics/<id>.ics`) leserne kan abonnere på.
Bilde, logo og omtale hentes fra arrangørens nettside hver 7. dag; `description`, `image` og `logo` i `sources.yaml`
overstyrer.

## Ikke med i denne versjonen

- Facebook-arrangementer. Meta gir ikke lenger tredjeparter tilgang til arrangementer fra sider.
- Egen innlogging for arrangører. Moderering skjer i regnearket for enkeltarrangementer.

## Arrangementstyper og kart

- **Typer** (`importer/typer.py`): hvert arrangement får én eller flere typer (Møte, Gudstjeneste, Stevne, Retreat, Leir,
  Konferanse, Konsert, Kurs, Reise, Barn og unge, Annet) ut fra tittel, kategori og beskrivelse. Ny type eller nye ord:
  legg dem til i `TYPER`. `types: [Møte]` i `sources.yaml` gir en kilde en fast type. Kalendersiden har filter der man kan
  velge flere typer (lenkbart: `?type=Stevne,Retreat`).
- **Kart** (`importer/geo.py`): stedet slås opp i OpenStreetMap (Nominatim) fra adresse, stedsnavn, sted i tittelen
  (`geo_title: true`) eller arrangørens faste sted (`location:`). `map: false` holder en kilde utenfor kartet (Plussreiser).
  Oppslagene lagres i `docs/geo-cache.json`. Kartet bruker OpenStreetMap sine kartfliser; ved mye trafikk fra forsiden
  av dagen.no bør vi bytte til en kommersiell kartleverandør, fordi OpenStreetMap bare tillater lett bruk.

## Salgsforslag til prospekter

`docs/forslag.html?id=<arrangør>` er et ferdig salgsforslag for hver arrangør (også forhåndsvisningene), bygget som Dagen
Utdanning og Herberge: «Hva får dere?» (egen side + egen annonse i helgens oppslag i papiravisen), «Hvordan lager vi
trafikk», pris (450 kr/mnd) og kontaktpersoner. Annonsen i papiravisen lages automatisk av logo, bilder, omtale og de neste
arrangementene. `headline`, `image` og `gallery` i `sources.yaml` gir bedre overskrift og bilder (se Norea).
`karusell.html?med=<arrangør>` viser forsidekarusellen med arrangøren i miksen.
