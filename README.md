# Bjerkelunden

3D-modell av hytta på Oksrødkilen, bygget som skript i Blender. Modellen er et verktøy for å planlegge og sammenligne varianter av ny platting og veranda.

![Variantene sett fra baksiden](rapport/sammenligning_oye_bak.jpg)

## Status: første utkast

Bygget: hytta utvendig, snekkerbua, dagens platting, variant A–E med rekkverk, trinn og stolper, en landbit på 40 × 40 m med vegetasjon, faste kameraer og sol, en talltabell per variant, og en nettvisning i `web/`.

**Dette er ikke målt ennå:**

- **Terrenget er antatt.** Det er en enkel flate laget av anslag fra bilder. Alle høyder over terreng, rekkverk og regelvurderinger følger av dette.
- **Alle høyder på hytta er antatt:** vegghøyde, takvinkel, takutstikk, veggtykkelse.
- **Dører og vinduer er plassert etter bilder,** ikke mål.
- **Vegetasjon og bod står omtrentlig,** etter bilder.
- **Himmelretningen er antatt,** så skyggene er ikke riktige.

Ikke med ennå: interiør, bålplass, luftledning, ekte materialer.

Hele listen over antatte mål står nederst i `rapport/varianter.md`.

## Eiendommen

Hytta står på et punktfeste: gnr. 63, bnr. 4, fnr. 125 i Fredrikstad. Matrikkelen har da bare et festepunkt og et kartsymbol rundt det, ingen oppmålt tomtegrense. Modellen viser symbolet som en rød ring. Ringen er ikke en grense. Hva festet omfatter, står i festekontrakten.

## Vegetasjon

Vegetasjonen skal gi en følelse av stedet, ikke være en modell av hver busk:

- Bakken er farget etter bilder: åpent svaberg foran glassveggen, lyng bak og på sidene.
- Skogen rundt vises som kulisser: fotoutklipp av furuskogen langs kanten av landbiten.
- De nære trærne er en modellert stamme med en fotografert krone som alltid vender mot kameraet.

Utklippene lages av `tools/lag_tresprites.py` fra egne foto. Himmelen fjernes automatisk etter farge, så kantene er grove. Vil du ha penere trær, kan du legge egne PNG-filer med gjennomsiktig bakgrunn i `web/modell/veg/` med samme navn. Fotoene selv ligger ikke i repoet.

## Prinsipp

Alle mål står i `params/`. Skriptene leser målene og bygger modellen på nytt hver gang. Endrer du et tall, endres modellen, bildene og tabellen.

| Fil | Innhold |
|---|---|
| `params/maal.toml` | Mål på hytte, platting og terreng. Hvert mål er merket `maalt` eller `antatt` |
| `params/aapninger.toml` | Dører og vinduer |
| `params/varianter.toml` | Variant A–E: nivå på hvert felt, om baksiden er et helt felt eller et repos, og avrunding |
| `params/vegetasjon.toml` | Trær, skogkulisser og hvor svaberget er åpent |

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

Uten `--render` bygges bare modellen og tabellen. Med `--render` lages 32 bilder, og det tar rundt et kvarter på en vanlig maskin. `--tilstand A` og `--kamera oye_bak` begrenser hva som rendres. `--web` skriver en lett utgave til nettvisningen, se `web/README.md`.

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
| `tools/` | Kontroll av mål, omgjøring av terreng, sammenligningsark, treutklipp |
| `rapport/` | Talltabell og sammenligningsark. Lages av skriptene |
| `renders/` | Bilder. Lages av skriptene |
| `ref/` | Tegninger og skisser |
| `data/` | Terreng, ortofoto, teksturer. Ligger ikke i Git |
| `web/` | Nettvisningen. Statisk side, klar for Vercel |

## Collections i Blender-filen

`10_TERRENG`, `15_EIENDOM`, `20_HYTTE_UTE`, `30_EKSISTERENDE`, `32_BOD`, `40_VEGETASJON`, `50_VAR_A` til `54_VAR_E`, `90_KAMERA_SOL`. Én variant vises om gangen. `00_REF` og `21_HYTTE_INNE` er opprettet, men tomme.
