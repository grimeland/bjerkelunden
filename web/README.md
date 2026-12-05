# Nettvisning

Statisk side som viser modellen i nettleseren. Ingen byggesteg.

- `index.html`, `stil.css`, `app.js`: siden
- `modell/`: modellen som glTF, og tall per variant (`modell.json`)
- `bilder/`: småbilder til kortene
- `vendor/`: three.js 0.170 (MIT-lisens)

## Stil

Nettvisningen er en illustrasjon, ikke et fotorealistisk bilde: aksonometri uten perspektiv, varmt papir som bakgrunn, lys pastell i terrenget, friske sommerfarger, klart ettermiddagslys, høydekurver hver 25 cm og en målestokk på 5 m. Landbiten har en tykk sokkel, og trærne er enkle, modellerte furuer.

## Mobil

På smale skjermer ligger verktøyene i en meny øverst til høyre, og alternativene som en rad nederst. Bildet viser da et utsnitt rundt hytta, ikke hele landbiten.

## Oppdater modellen

```
python blender/bygg.py --web          # skriver web/modell/
python blender/bygg.py --render       # bilder til rapport og kort
python3 tools/lag_sammenligning.py    # sammenligningsark til rapporten
python3 tools/lag_web_bilder.py       # småbilder til kortene, fotografert fra nettvisningen
```

## Se den lokalt

```
cd web
python3 -m http.server 8000
```

Åpne http://localhost:8000.

## Vercel

Importer repoet, og sett **Root Directory** til `web`. Framework Preset: Other. Ingen build-kommando.

## Hva verktøyene gjør

- **Snitt:** kutter modellen på tvers eller langs. «Se rett på snittet» gir et flatt snittbilde uten perspektiv.
- **Sol:** dato og klokkeslett. Himmelretningen til hytta er ikke lagt inn, så skyggene er ikke riktige ennå.
- **Vis:** skru av og på vegetasjon, terreng, høydekurver, festepunkt og skygger.
- **Kamera:** aksonometri, perspektiv og faste utsyn.

Mål og nivåer kan ikke endres i nettleseren. De endres i `params/` og bygges på nytt med Blender.
