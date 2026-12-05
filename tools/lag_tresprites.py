"""Klipper trær ut av egne foto, til bruk som bildeplater i modellen.

    pip install pillow numpy
    python3 tools/lag_tresprites.py MAPPE_MED_FOTO

Himmelen fjernes etter farge. Under kronen beholdes bare en stripe rundt stammen.
Fotoene selv legges ikke i repoet, bare utklippene i web/modell/veg/.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROT = Path(__file__).resolve().parent.parent
UT = ROT / "web" / "modell" / "veg"

# fil, utsnitt (x0, y0, x1, y1) som andel av bildet, og stamme: liste med (y, x, halv bredde)
# som andel av utsnittet. Over første stammepunkt beholdes alt som ikke er himmel.
# navn: (fil, utsnitt som andel av bildet, himmeltype, form)
# Enkelttrær: bare kronen klippes ut, der den står mot himmelen. Stammen modelleres.
# form = (x der stammen går inn i kronen, halv bredde nederst), som andel av utsnittet.
# Tallene i SPRITES i blender/hytta/vegetasjon.py må stemme med utsnittene her.
KLIPP = {
    "storfuru": ("84ce9605", (0.585, 0.0, 1.0, 0.396), "blaa", (0.36, 0.30)),
    "krokfuru": ("2cdf222a", (0.05, 0.08, 0.40, 0.25), "blaa", (0.60, 0.22)),
    "torrfuru": ("2cdf222a", (0.62, 0.0, 0.88, 0.26), "blaa", (0.36, 0.20)),
    "skogkant": ("082aeacb", (0.40, 0.0, 1.0, 0.315), "graa", None),
}


def himmel(rgb, type_):
    """1 der pikselen er himmel, 0 ellers. 'blaa' for klarvær, 'graa' for overskyet."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    lys = rgb.max(-1)
    metning = (lys - rgb.min(-1)) / np.maximum(lys, 1e-3)
    if type_ == "blaa":
        blaa = np.clip((b - np.maximum(r, g) + 0.02) / 0.10, 0, 1) * np.clip((lys - 0.35) / 0.2, 0, 1)
        hvit = np.clip((lys - 0.78) / 0.12, 0, 1) * np.clip((0.16 - metning) / 0.10, 0, 1)
        return np.maximum(blaa, hvit)
    return np.clip((lys - 0.47) / 0.10, 0, 1) * np.clip((0.32 - metning) / 0.10, 0, 1)


def klipp(navn, sti, boks, himmeltype, stamme):
    bilde = Image.open(sti).convert("RGB")
    b, h = bilde.size
    bilde = bilde.crop((int(boks[0] * b), int(boks[1] * h), int(boks[2] * b), int(boks[3] * h)))
    bilde.thumbnail((1024, 1024))
    rgb = np.asarray(bilde, dtype=np.float32) / 255
    alfa = 1 - himmel(rgb, himmeltype)
    hh, bb = alfa.shape
    ys = np.arange(hh)[:, None] / hh
    xs = np.arange(bb)[None, :] / bb
    if stamme:
        # Smalner kronen inn mot stammen nederst, så nabotrær ikke blir med.
        midt, halv_nede = stamme
        halv = np.interp(ys, [0.0, 0.55, 1.0], [1.0, 1.0, halv_nede])
        alfa = alfa * np.clip((halv - np.abs(xs - midt)) / 0.06, 0, 1)
        alfa = alfa * np.clip((1.0 - ys) / 0.04, 0, 1)
    else:
        # Skogkant: ton ut i alle kanter, så platene glir over i hverandre.
        alfa = alfa * np.clip((1.0 - ys) / 0.10, 0, 1) * np.clip(ys / 0.10, 0, 1)
        alfa = alfa * np.clip(xs / 0.07, 0, 1) * np.clip((1.0 - xs) / 0.07, 0, 1)
    # Skarp kant litt innenfor omrisset, så lys himmel ikke henger igjen som en glorie.
    a = Image.fromarray((alfa * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.6))
    alfa = np.clip((np.asarray(a, dtype=np.float32) / 255 - 0.58) / 0.12, 0, 1)
    # Lyse, fargeløse rester inne i kronen er himmel sett gjennom greinene: gjør dem mørkere.
    lys = rgb.max(-1, keepdims=True)
    metning = (lys - rgb.min(-1, keepdims=True)) / np.maximum(lys, 1e-3)
    rest = np.clip((lys - 0.55) / 0.15, 0, 1) * np.clip((0.25 - metning) / 0.1, 0, 1)
    rgb = rgb * (1 - 0.6 * rest)
    if navn == "krokfuru":
        # Motlysbildet er blekt: mørkere og litt mer farge, så det passer med de andre.
        graa = rgb.mean(-1, keepdims=True)
        rgb = np.clip((graa + (rgb - graa) * 1.5) * 0.62, 0, 1)
    ut = np.dstack([rgb, alfa])
    Image.fromarray((ut * 255).astype("uint8"), "RGBA").save(UT / f"{navn}.png", optimize=True)
    print(f"{navn}.png  {bb} x {hh}")


def illustrasjon():
    """Lysere og mer dempede utgaver av utklippene, til illustrasjonsstilen i nettvisningen."""
    for sti in sorted(UT.glob("*.png")):
        if sti.name.startswith("ill_"):
            continue
        a = np.asarray(Image.open(sti).convert("RGBA"), dtype=np.float32) / 255
        rgb, alfa = a[..., :3], a[..., 3:]
        graa = rgb.mean(-1, keepdims=True)
        rgb = graa + (rgb - graa) * 0.75                      # mindre farge
        rgb = 1 - (1 - rgb) ** 1.0 * 0.62                     # løfter skyggene
        rgb = rgb * np.array([0.96, 1.0, 0.90])               # litt mot salviegrønn
        ut = np.dstack([np.clip(rgb, 0, 1), alfa])
        Image.fromarray((ut * 255).astype("uint8"), "RGBA").save(UT / f"ill_{sti.name}", optimize=True)
        print(f"ill_{sti.name}")


def main(mappe):
    UT.mkdir(parents=True, exist_ok=True)
    for navn, (fil, boks, himmeltype, stamme) in KLIPP.items():
        treff = sorted(Path(mappe).glob(f"{fil}*"))
        if not treff:
            print(f"Mangler foto for {navn}: {fil}")
            continue
        klipp(navn, treff[0], boks, himmeltype, stamme)
    illustrasjon()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
