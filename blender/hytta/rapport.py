"""Skriver talltabell og liste over antatte mål."""
import json


def _t(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def skriv(ut, tall, kontroll, P, terreng, sol, bilder):
    ut.mkdir(parents=True, exist_ok=True)
    antatt_terreng = terreng.kilde != "laser"
    l = ["# Varianter: tall fra modellen", ""]
    l.append("Laget automatisk av `blender/bygg.py`. Ikke rediger for hånd.")
    l.append("")
    if antatt_terreng:
        l += ["> **Terrenget er antatt.** Alle høyder over terreng, rekkverkslengder og regelvurderinger",
              "> under bygger på anslag, ikke på målinger. De viser hvordan sammenligningen virker,",
              "> ikke hva som blir riktig svar. Legg inn laserdata (se `data/README.md`) og mål",
              "> høydene i plattingens hjørner før tallene brukes.", ""]
    else:
        l += [f"Terreng: {terreng.beskrivelse}", ""]

    l += ["## Sammenligning", "",
          "| Variant | Dekke (m²) | Største høyde over terreng (m) | Rekkverk (m) | Areal over 0,5 m (m²) |",
          "|---|---|---|---|---|"]
    for t in tall:
        l.append(f"| {t['variant']} | {_t(t['areal'])} | {_t(t['maks_hoyde'], 2)} | "
                 f"{_t(t['rekkverk'])} | {_t(t['areal_over_05'])} |")
    l += ["", "Areal over 0,5 m er den delen som regnes med i bebygd areal (BYA).", ""]

    l += ["## Per felt", ""]
    for t in tall:
        l += [f"### Variant {t['variant']}", "", t["ide"], "",
              "| Felt | Areal (m²) | Overkant (m fra gulv) | Største høyde (m) | Ut fra vegg (m) | Rekkverk (m) | Regel |",
              "|---|---|---|---|---|---|---|"]
        for f in t["felt"]:
            l.append(f"| {f['navn']} | {_t(f['areal'])} | {_t(f['topp'], 2)} | {_t(f['maks_hoyde'], 2)} | "
                     f"{_t(f['utstikk'], 2)} | {_t(f['rekkverk'])} | {f['regel']} |")
        l.append("")
    l += ["Regelkolonnen følger de generelle reglene i plandokumentet. Lokal plan og strandsonen",
          "i Fredrikstad kan være strengere, og må avklares før bygging.", ""]

    l += ["## Kontroll av låste mål", "", "| Kontroll | I modellen | Skal være | |", "|---|---|---|---|"]
    for navn, faktisk, skal, ok in kontroll:
        l.append(f"| {navn} | {_t(faktisk, 2)} | {_t(skal, 2)} | {'OK' if ok else 'FEIL'} |")
    l.append("")

    l += ["## Sol i bildene", "",
          f"Tidspunkt (UTC): {sol['tid_utc']}. Solhøyde {_t(sol['solhoyde'])}°, retning {_t(sol['solretning'])}°.",
          "Hyttas himmelretning er antatt (`georef.rotasjon`), så skyggene er ikke riktige ennå.", ""]

    if bilder:
        l += ["## Bilder", ""]
        for b in bilder:
            l.append(f"- `{b}`")
        l.append("")

    l += ["## Antatte mål", "", "Disse må bekreftes. Listen skal være tom før variantene vurderes.", "",
          "| Mål | Verdi | Kilde |", "|---|---|---|"]
    for nokkel, x in P.alle_antatte():
        l.append(f"| `{nokkel}` | {x['verdi']} {x.get('enhet', 'cm')} | {x.get('kilde', '')} |")
    l += ["", "I tillegg er alle dører og vinduer i `params/aapninger.toml` plassert etter bilder.", ""]

    (ut / "varianter.md").write_text("\n".join(l), encoding="utf-8")
    (ut / "varianter.json").write_text(
        json.dumps({"terreng": terreng.kilde, "varianter": tall, "sol": sol}, indent=2, ensure_ascii=False),
        encoding="utf-8")
