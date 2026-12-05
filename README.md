# Bjerkelunden

3D-modell av hytta på Oksrødkilen, bygget som skript i Blender. Modellen er et verktøy for å planlegge og sammenligne varianter av ny platting og veranda.

## Prinsipp

Alle mål står i `params/maal.toml`. Skriptene i `blender/` leser målene og bygger modellen. Endrer du et tall, bygges alt på nytt. Variantene A–D er samme skript med ulike tall.

Hvert mål er merket `maalt` eller `antatt`. Antatte mål byttes ut etter måleturen.

## Mapper

| Mappe | Innhold |
|---|---|
| `params/` | Mål og varianter |
| `blender/` | Skriptene som bygger modellen |
| `tools/` | Små kontroller som kjøres uten Blender |
| `ref/` | Tegninger og skisser |
| `data/` | Terreng, ortofoto, teksturer. Ligger ikke i Git |
| `web/` | Tom nå. Nettvisning senere |

## Kontroller målene

```
python3 tools/sjekk_maal.py
```

Krever Python 3.11 eller nyere. Skriptet sjekker at delmålene summerer seg til totalmålene, og lister alle antatte mål.

## Status

Fase 0: struktur og mål er på plass. Ingenting er modellert ennå.
