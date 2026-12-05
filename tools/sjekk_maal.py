"""Kontrollerer at målene i params/maal.toml henger sammen.

Kjøres uten Blender: python3 tools/sjekk_maal.py
"""
import math
import sys
import tomllib
from pathlib import Path

ROT = Path(__file__).resolve().parent.parent


def les():
    with open(ROT / "params" / "maal.toml", "rb") as f:
        return tomllib.load(f)


def main():
    m = les()
    v = lambda gruppe, navn: m[gruppe][navn]["verdi"]
    feil = []

    def sjekk(tekst, faktisk, forventet, toleranse=0.5):
        ok = abs(faktisk - forventet) <= toleranse
        print(f"{'OK  ' if ok else 'FEIL'} {tekst}: {faktisk:g} (forventet {forventet:g})")
        if not ok:
            feil.append(tekst)

    p = "platting_a"
    sjekk("Feltene langs forkant summerer til total lengde",
          v(p, "felt_venstre") + v(p, "felt_midt") + v(p, "felt_hoyre"),
          v(p, "total_lengde"))
    sjekk("Midtfeltet er like bredt som hytta",
          v(p, "felt_midt"), v("hytte", "bredde"))
    sjekk("Hyttelengde pluss platting foran pipegavl gir total bredde",
          v("hytte", "lengde") + v(p, "foran_pipegavl"), v(p, "total_bredde"))
    sjekk("Pipa og avstandene på gavlen summerer til hyttebredden",
          v("pipe", "fra_hjorne_glassvegg") + v("pipe", "bredde")
          + v("pipe", "rest_til_hjorne"), v("hytte", "bredde"))

    stigning = v(p, "total_bredde") - v(p, "venstre_rett_nede") - v(p, "venstre_rett_oppe")
    lop = v(p, "felt_venstre") - v("dagens_platting", "bredde")
    sjekk("Skråkanten på venstre felt",
          math.hypot(stigning, lop), v(p, "venstre_skraakant"))

    antatt = [f"{g}.{n}" for g, felt in m.items() for n, x in felt.items()
              if isinstance(x, dict) and x.get("status") == "antatt"]
    print(f"\nAntatte mål som må bekreftes ({len(antatt)}):")
    for a in antatt:
        print(f"  - {a}")

    sys.exit(1 if feil else 0)


if __name__ == "__main__":
    main()
