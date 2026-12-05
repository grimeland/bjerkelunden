# Bjerkelunden

3D-modell av hytta på Oksrødkilen, bygget som skript i Blender. Modellen er et verktøy for å planlegge og sammenligne varianter av ny platting og veranda.

![Variantene sett fra baksiden](rapport/sammenligning_oye_bak.jpg)

## Status: første utkast

Bygget: hytta utvendig, dagens platting, variant A–D med rekkverk, trinn og stolper, en landbit på 40 × 40 m, faste kameraer og sol, og en talltabell per variant.

**Dette er ikke målt ennå:**

- **Terrenget er antatt.** Det er en enkel flate laget av to anslag (50 cm fra gulv til terreng ved glassveggen, 100 cm bak). Alle høyder over terreng, rekkverk og regelvurderinger følger av dette.
- **Alle høyder på hytta er antatt:** vegghøyde, takvinkel, takutstikk, veggtykkelse.
- **Dører og vinduer er plassert etter bilder,** ikke mål.
- **Himmelretningen er antatt,** så skyggene er ikke riktige.

Ikke med ennå: interiør, furuer, stein, bod, bålplass, luftledning, ekte materialer.

Hele listen over antatte mål står nederst i `rapport/varianter.md`.

## Prinsipp

Alle mål står i `params/`. Skriptene leser målene og bygger modellen på nytt hver gang. Endrer du et tall, endres modellen, bildene og tabellen.

| Fil | Innhold |
|---|---|
| `params/maal.toml` | Mål på hytte, platting og terreng. Hvert mål er merket `maalt` eller `antatt` |
| `params/aapninger.toml` | Dører og vinduer |
| `params/varianter.toml` | Variant A–D: nivå på hvert felt, og om baksiden er et helt felt eller et repos |

Koordinater: origo er utvendig hjørne der glassveggen møter pipegavlen. X går langs pipegavlen, Y langs glassveggen. Høyde 0 er overkant gulv i stua.

## Bygg modellen

Med Blender installert:

```
blender --background --python blender/bygg.py -- --render
```

Med Blender som Python-modul:

```
pip install bpy
python blender/bygg.py --render
```

Uten `--render` bygges bare modellen og tabellen, og det tar noen sekunder. Med `--render` lages 27 bilder, og det tar rundt et kvarter på en vanlig maskin. `--tilstand A` og `--kamera oye_bak` begrenser hva som rendres.

Resultat:

| Sted | Innhold |
|---|---|
| `ut/hytta.blend` | Modellen, til å åpne i Blender. Ligger ikke i Git |
| `renders/` | Bilder av dagens situasjon og hver variant fra de samme kameraene |
| `rapport/varianter.md` | Areal, høyde over terreng, rekkverk og regelvurdering per variant |
| `rapport/sammenligning_*.jpg` | Variantene side om side (`python3 tools/lag_sammenligning.py`) |

Utviklet og kjørt med Blender 5.3. Skriptene krever Python 3.11 eller nyere. Eldre Blender-versjoner er ikke prøvd.

## Legg inn ekte terreng

1. Last ned terrengmodell (DTM, GeoTIFF, UTM32) for området fra hoydedata.no.
2. Kjør `python3 tools/terreng_til_npy.py sti/til/dtm.tif`.
3. Bygg på nytt. Skriptet bruker da laserdataene i stedet for det antatte terrenget.

Før dette gir riktig resultat, må `georef` i `maal.toml` rettes: koordinaten for hjørnet glassvegg/pipegavl, og hyttas rotasjon. Omgjøringen er bare prøvd med en kunstig testfil, ikke med en ekte fil fra hoydedata.no.

## Mapper

| Mappe | Innhold |
|---|---|
| `params/` | Mål og varianter |
| `blender/` | Skriptene som bygger modellen |
| `tools/` | Kontroll av mål, omgjøring av terreng, sammenligningsark |
| `rapport/` | Talltabell og sammenligningsark. Lages av skriptene |
| `renders/` | Bilder. Lages av skriptene |
| `ref/` | Tegninger og skisser |
| `data/` | Terreng, ortofoto, teksturer. Ligger ikke i Git |
| `web/` | Tom nå. Nettvisning senere |

## Collections i Blender-filen

`10_TERRENG`, `20_HYTTE_UTE`, `30_EKSISTERENDE`, `50_VAR_A` til `53_VAR_D`, `90_KAMERA_SOL`. Én variant vises om gangen. `00_REF`, `21_HYTTE_INNE` og `40_VEGETASJON` er opprettet, men tomme.
