"""Leser målene og holder oversikt over hvilke som er antatt."""
import re
import tomllib
from pathlib import Path

ROT = Path(__file__).resolve().parents[2]


class Maal:
    """Oppslag i maal.toml. Lengder returneres i meter."""

    def __init__(self, sti=None):
        sti = Path(sti) if sti else ROT / "params" / "maal.toml"
        with open(sti, "rb") as f:
            self.data = tomllib.load(f)
        # rom.toml (innvendig) leses inn i samme oppslag, så antatte mål samles ett sted.
        rom = sti.parent / "rom.toml"
        if rom.exists():
            with open(rom, "rb") as f:
                for gruppe, felt in tomllib.load(f).items():
                    self.data.setdefault(gruppe, {}).update(felt)
        self.brukt_antatt = {}

    def _felt(self, nokkel):
        gruppe, navn = nokkel.split(".")
        return self.data[gruppe][navn]

    def __call__(self, nokkel):
        """Verdi i meter for lengder, ellers i oppgitt enhet."""
        x = self._felt(nokkel)
        if not isinstance(x, dict):
            return x
        if x.get("status") == "antatt":
            self.brukt_antatt[nokkel] = x
        if x.get("enhet", "cm") == "cm":
            return x["verdi"] / 100.0
        return x["verdi"]

    def alle_antatte(self):
        ut = []
        for g, felt in self.data.items():
            for n, x in felt.items():
                if isinstance(x, dict) and x.get("status") == "antatt":
                    ut.append((f"{g}.{n}", x))
        return ut


def les_aapninger(sti=None):
    sti = Path(sti) if sti else ROT / "params" / "aapninger.toml"
    with open(sti, "rb") as f:
        return tomllib.load(f)["aapning"]


def les_varianter(sti=None):
    sti = Path(sti) if sti else ROT / "params" / "varianter.toml"
    with open(sti, "rb") as f:
        return tomllib.load(f)


def nivaa(tekst, P):
    """Gjør 'dagens', 'gulv' eller 'dagens-48' om til høyde i meter (gulv = 0)."""
    if isinstance(tekst, (int, float)):
        return tekst / 100.0
    m = re.fullmatch(r"\s*(dagens|gulv)\s*([+-]\s*\d+(?:\.\d+)?)?\s*", tekst)
    if not m:
        raise ValueError(f"Ukjent nivå: {tekst!r}")
    basis = -P("dagens_platting.gulv_til_overkant") if m.group(1) == "dagens" else -0.02
    tillegg = float(m.group(2).replace(" ", "")) / 100.0 if m.group(2) else 0.0
    return basis + tillegg
