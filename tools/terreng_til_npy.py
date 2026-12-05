"""Gjør en terrengmodell (GeoTIFF fra hoydedata.no) om til noe Blender kan lese.

    pip install tifffile numpy
    python3 tools/terreng_til_npy.py data/terreng/dtm.tif

Skriver data/terreng/dtm.npy og data/terreng/dtm.json. Neste gang
blender/bygg.py kjøres, brukes laserdataene i stedet for det antatte terrenget.
Filen må være i samme koordinatsystem som georef i params/maal.toml (UTM32).
"""
import json
import sys
import tomllib
from pathlib import Path

import numpy as np
import tifffile

ROT = Path(__file__).resolve().parent.parent
RADIUS = 60  # meter rundt hytta som tas med


def main(sti):
    with tifffile.TiffFile(sti) as tif:
        side = tif.pages[0]
        h = side.asarray().astype("float32")
        skala = side.tags["ModelPixelScaleTag"].value
        feste = side.tags["ModelTiepointTag"].value
        nodata = side.tags["GDAL_NODATA"].value if "GDAL_NODATA" in side.tags else None
    if h.ndim != 2:
        sys.exit("Forventet ett bånd med høyder.")
    rute = float(skala[0])
    ost_min = float(feste[3]) - float(feste[0]) * rute
    nord_maks = float(feste[4]) + float(feste[1]) * float(skala[1])
    if nodata is not None:
        h[h == float(nodata)] = np.nan

    with open(ROT / "params" / "maal.toml", "rb") as f:
        g = tomllib.load(f)["georef"]
    e, n = g["ost"]["verdi"], g["nord"]["verdi"]
    k0 = max(0, int((e - RADIUS - ost_min) / rute))
    k1 = min(h.shape[1], int((e + RADIUS - ost_min) / rute) + 1)
    r0 = max(0, int((nord_maks - (n + RADIUS)) / rute))
    r1 = min(h.shape[0], int((nord_maks - (n - RADIUS)) / rute) + 1)
    if k1 - k0 < 10 or r1 - r0 < 10:
        sys.exit("Filen dekker ikke hytta. Sjekk utsnitt og koordinatsystem.")
    h = h[r0:r1, k0:k1]
    hull = int(np.isnan(h).sum())
    if hull:
        h = np.where(np.isnan(h), np.nanmin(h), h)

    ut = ROT / "data" / "terreng"
    ut.mkdir(parents=True, exist_ok=True)
    np.save(ut / "dtm.npy", h)
    meta = {"ost_min": ost_min + k0 * rute, "nord_maks": nord_maks - r0 * rute,
            "rute": rute, "kilde": Path(sti).name}
    (ut / "dtm.json").write_text(json.dumps(meta, indent=2))
    print(f"{h.shape[1]} x {h.shape[0]} ruter à {rute} m, høyde {h.min():.2f}–{h.max():.2f} m.")
    if hull:
        print(f"Advarsel: {hull} ruter uten data er fylt med laveste høyde.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
