"""Lager småbildene til kortene i nettvisningen ved å fotografere selve nettvisningen.

    pip install playwright && playwright install chromium
    cd web && python3 -m http.server 8765 &
    python3 tools/lag_web_bilder.py
"""
import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROT = Path(__file__).resolve().parent.parent
ADRESSE = "http://localhost:8765/index.html?ren"


def main():
    navn = ["dagens"] + [v["variant"] for v in json.loads((ROT / "web" / "modell" / "modell.json").read_text())["varianter"]]
    with sync_playwright() as p:
        nettleser = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        side = nettleser.new_page(viewport={"width": 800, "height": 450})
        side.goto(ADRESSE)
        side.wait_for_function("window.__klar === true", timeout=120000)
        side.evaluate("window.hytta.zoom(2.1)")
        for n in navn:
            side.evaluate(f"window.hytta.velg('{n}')")
            time.sleep(2.5)
            side.screenshot(path=str(ROT / "web" / "bilder" / f"{n}.jpg"), type="jpeg", quality=84)
            print(f"web/bilder/{n}.jpg")
        nettleser.close()


if __name__ == "__main__":
    main()
