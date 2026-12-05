"""Hagemøbler i vanlig størrelse, som målestokk på plattingen.

Målene er typiske for det som selges i Norge, ikke en bestemt modell:
  loungegruppe: sofa for tre 210 x 85 cm, to stoler 80 x 85 cm, bord 120 x 60 cm, sittehøyde 42 cm
  spisegruppe:  bord 200 x 100 cm, 74 cm høyt, seks stoler 55 x 58 cm, sittehøyde 45 cm
Alt står langs aksene. Koordinater i meter.
"""
from . import geo


def _b(s, x0, x1, y0, y1, z0, z1):
    s.bjelke(((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1), x1 - x0, z0, z1)


def _snu(x0, x1, y0, y1, retning, dybde, tykk):
    """Rektangelet for ryggen på et sete som vender mot 'retning' (+y, -y, +x, -x)."""
    return {"+y": (x0, x1, y0, y0 + tykk), "-y": (x0, x1, y1 - tykk, y1),
            "+x": (x0, x0 + tykk, y0, y1), "-x": (x1 - tykk, x1, y0, y1)}[retning]


def _sete(tre, pute, x0, x1, y0, y1, z, vender, sitte, rygg, arm=None):
    """Sofa eller stol: ramme, pute, rygg og eventuelt armlener."""
    _b(tre, x0, x1, y0, y1, z + 0.12, z + sitte - 0.12)
    r = _snu(x0, x1, y0, y1, vender, 0, 0.12)
    _b(tre, *r, z + 0.12, z + rygg)
    langs_x = vender in ("+y", "-y")
    if arm:
        if langs_x:
            _b(tre, x0, x0 + 0.10, y0, y1, z + 0.12, z + arm)
            _b(tre, x1 - 0.10, x1, y0, y1, z + 0.12, z + arm)
        else:
            _b(tre, x0, x1, y0, y0 + 0.10, z + 0.12, z + arm)
            _b(tre, x0, x1, y1 - 0.10, y1, z + 0.12, z + arm)
    m = 0.11 if arm else 0.02
    px0, px1, py0, py1 = x0 + (m if langs_x else 0.02), x1 - (m if langs_x else 0.02), \
        y0 + (0.02 if langs_x else m), y1 - (0.02 if langs_x else m)
    if vender == "+y": py0 = y0 + 0.13
    if vender == "-y": py1 = y1 - 0.13
    if vender == "+x": px0 = x0 + 0.13
    if vender == "-x": px1 = x1 - 0.13
    _b(pute, px0, px1, py0, py1, z + sitte - 0.12, z + sitte)
    for bx in (x0 + 0.04, x1 - 0.10):                        # bein
        for by in (y0 + 0.04, y1 - 0.10):
            _b(tre, bx, bx + 0.06, by, by + 0.06, z, z + 0.12)


def _bord(tre, x0, x1, y0, y1, z, hoyde):
    _b(tre, x0, x1, y0, y1, z + hoyde - 0.04, z + hoyde)
    for bx in (x0 + 0.05, x1 - 0.11):
        for by in (y0 + 0.05, y1 - 0.11):
            _b(tre, bx, bx + 0.06, by, by + 0.06, z, z + hoyde - 0.04)


def _lounge(tre, pute, z):
    _sete(tre, pute, -5.20, -3.10, -1.00, -0.15, z, "+y", 0.42, 0.72, arm=0.58)      # sofa for tre
    _bord(tre, -4.75, -3.55, 0.45, 1.05, z, 0.40)
    _sete(tre, pute, -5.05, -4.25, 1.50, 2.35, z, "-y", 0.42, 0.72, arm=0.58)
    _sete(tre, pute, -4.05, -3.25, 1.50, 2.35, z, "-y", 0.42, 0.72, arm=0.58)


def _spise(tre, pute, B, z):
    x0 = B + 1.50
    _bord(tre, x0, x0 + 1.00, 0.30, 2.30, z, 0.74)
    for yc in (0.65, 1.30, 1.95):
        _sete(tre, pute, x0 - 0.50, x0 + 0.08, yc - 0.275, yc + 0.275, z, "+x", 0.45, 0.88)
        _sete(tre, pute, x0 + 0.92, x0 + 1.50, yc - 0.275, yc + 0.275, z, "-x", 0.45, 0.88)


def bygg(navn, felt, B, coll, mats):
    """Setter ut gruppene som får plass på et felt i varianten. Returnerer navnene på dem som ble satt ut."""
    tre, pute = geo.Samler(), geo.Samler()
    grupper = {
        "loungegruppe": ((-5.20, -3.10, -1.00, 2.35), lambda z: _lounge(tre, pute, z)),
        "spisegruppe": ((B + 1.00, B + 3.00, 0.30, 2.30), lambda z: _spise(tre, pute, B, z)),
    }
    satt = []
    for gnavn, ((x0, x1, y0, y1), lag) in grupper.items():
        hjorner = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for f in felt:
            if all(geo.inni(p, f["poly"]) for p in hjorner):
                lag(f["topp"])
                satt.append(gnavn)
                break
    tre.ferdig(f"{navn}_mobler_tre", coll, mats["mobel_tre"])
    pute.ferdig(f"{navn}_mobler_puter", coll, mats["mobel_pute"])
    return satt
