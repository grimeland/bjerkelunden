"""Setter bildene av variantene sammen til ett ark per kamera, og lager småbilder til nettvisningen.

    pip install pillow
    python3 tools/lag_sammenligning.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROT = Path(__file__).resolve().parent.parent
import tomllib

with open(Path(__file__).resolve().parent.parent / "params" / "varianter.toml", "rb") as _f:
    VARIANTER = list(tomllib.load(_f))
KAMERAER = ["oye_bak", "oye_glass", "oversikt_bak", "plan"]


def main():
    try:
        skrift = ImageFont.truetype("DejaVuSans-Bold.ttf", 34)
    except OSError:
        skrift = ImageFont.load_default()
    for kam in KAMERAER:
        bilder = [Image.open(ROT / "renders" / f"{v}_{kam}.jpg") for v in VARIANTER]
        b, h = bilder[0].size
        kol = 2 if len(bilder) <= 4 else 3
        rader = -(-len(bilder) // kol)
        ark = Image.new("RGB", (b * kol, h * rader), "white")
        for i, (v, bilde) in enumerate(zip(VARIANTER, bilder)):
            x, y = (i % kol) * b, (i // kol) * h
            ark.paste(bilde, (x, y))
            tegn = ImageDraw.Draw(ark)
            tegn.rounded_rectangle((x + 16, y + 14, x + 232, y + 66), radius=14, fill=(255, 255, 255))
            tegn.text((x + 30, y + 20), f"Variant {v}", fill=(20, 20, 20), font=skrift)
        ark = ark.resize((b * kol * 3 // 4, h * rader * 3 // 4)) if kol == 2 else ark.resize((b * kol // 2, h * rader // 2))
        ark.save(ROT / "rapport" / f"sammenligning_{kam}.jpg", quality=85)
        print(f"rapport/sammenligning_{kam}.jpg")
    (ROT / "web" / "bilder").mkdir(parents=True, exist_ok=True)
    for v in ["dagens"] + VARIANTER:
        bilde = Image.open(ROT / "renders" / f"{v}_oversikt_glass.jpg")
        bilde.thumbnail((640, 360))
        bilde.save(ROT / "web" / "bilder" / f"{v}.jpg", quality=82)
    print("web/bilder/")


if __name__ == "__main__":
    main()
