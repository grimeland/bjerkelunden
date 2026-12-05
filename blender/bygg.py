"""Bygger hele modellen fra params/ og lagrer .blend, bilder og talltabell.

Med Blender installert:
    blender --background --python blender/bygg.py -- --render

Med Blender som Python-modul (pip install bpy):
    python blender/bygg.py --render
"""
import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy  # noqa: E402

from hytta import eksport, geo, hytte, inne, kamera, platting, rapport, scene, terreng as terrengmod, vegetasjon  # noqa: E402
from hytta.params import ROT, Maal, les_aapninger, les_varianter  # noqa: E402


def argumenter():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--render", action="store_true", help="lag bilder av alle varianter")
    p.add_argument("--prover", type=int, default=16, help="antall prøver per piksel")
    p.add_argument("--bredde", type=int, default=1280)
    p.add_argument("--kamera", default="alle", help="kameranavn, eller 'alle'")
    p.add_argument("--web", action="store_true", help="eksporter en lett utgave til web/modell/ og avslutt")
    p.add_argument("--uten-vegetasjon", action="store_true", help="skjul trær og lyng i bildene")
    p.add_argument("--tilstand", default="alle", help="dagens, A, B, C, D eller 'alle'. Flere skilles med komma")
    return p.parse_args(argv)


def kontroller(P, tall_a):
    """Måler i den ferdige modellen og sammenligner med de låste målene."""
    B, L = P("hytte.bredde"), P("hytte.lengde")
    v = bpy.data.objects["Vegger"]
    ut = []
    sjekk = lambda navn, f, s, tol=0.005: ut.append((navn, f, s, abs(f - s) <= tol))
    sjekk("Hyttas bredde (m)", v.dimensions.x, B)
    sjekk("Hyttas lengde (m)", v.dimensions.y, L)
    dekker = [o for o in bpy.data.objects if o.name.startswith("A_dekke_")]
    xs = [(o.matrix_world @ p.co).x for o in dekker for p in o.data.vertices] + [0, B]
    ys = [(o.matrix_world @ p.co).y for o in dekker for p in o.data.vertices] + [0, L]
    sjekk("Platting A, total lengde (m)", max(xs) - min(xs), P("platting_a.total_lengde"))
    sjekk("Platting A, total bredde (m)", max(ys) - min(ys), P("platting_a.total_bredde"))
    poly = platting.felt_polygoner(P)["venstre"]
    sjekk("Skråkant venstre felt (m)", math.dist(poly[4], poly[5]), P("platting_a.venstre_skraakant"))
    sjekk("Dekkeareal A (m²), plan sier ca. 82", tall_a["areal"], 82.15, 0.2)
    return ut


def main():
    arg = argumenter()
    vegetasjon.LETT = arg.web
    P = Maal()
    aapninger = les_aapninger()
    varianter = les_varianter()

    sc = scene.ny_scene()
    colls = scene.lag_collections()
    mats = scene.lag_materialer()
    terr = terrengmod.velg_terreng(P)
    print(f"Terreng: {terr.beskrivelse}")

    landbit = terrengmod.bygg_landbit(terr, P, colls["10_TERRENG"], mats)
    hytte.bygg_hytte(P, aapninger, colls, mats, terr)
    dagens = hytte.bygg_dagens(P, aapninger, colls, mats, terr)
    innsiden = inne.bygg_inne(P, aapninger, colls, mats)
    lampelys = bpy.data.lights.new("Akari_lys", "POINT")
    lampelys.energy = 120.0
    lampelys.color = (1.0, 0.92, 0.78)
    lampelys.shadow_soft_size = 0.3
    lys_ob = bpy.data.objects.new("AKARI_LYS", lampelys)
    colls["21_HYTTE_INNE"].objects.link(lys_ob)
    lys_ob.location = innsiden["lampe"]

    tall, var_colls = [], {}
    for i, (navn, v) in enumerate(varianter.items()):
        c = scene.collection(f"{50 + i}_VAR_{navn}")
        var_colls[navn] = c
        tall.append(platting.bygg_variant(navn, v, P, aapninger, c, mats, terr))

    kameraer = kamera.lag_kameraer(P, colls["90_KAMERA_SOL"])

    # Bod, og vegetasjon lagt etter bilder. Holdes unna hytta, plattingene og siktlinjene.
    bod_poly = hytte.bygg_bod(P, colls["32_BOD"], mats, terr)
    hytte.bygg_festepunkt(P, colls["15_EIENDOM"], mats, terr)
    V = vegetasjon.les_vegetasjon()
    vegetasjon.farg_terreng(landbit, V)
    B, L = P("hytte.bredde"), P("hytte.lengde")
    dp = dagens["dagens_poly"]
    fot = (min(p[0] for p in dp), min(0, min(p[1] for p in dp)), B, max(L, max(p[1] for p in dp)))
    sperrer = [[(0, 0), (B, 0), (B, L), (0, L)], dp, bod_poly] + list(platting.felt_polygoner(P).values())
    sikt = [((k.location.x, k.location.y), (B / 2, L / 2)) for k in kameraer.values() if k.data.type == "PERSP"]
    veg = vegetasjon.bygg_vegetasjon(P, V, colls["40_VEGETASJON"], terr, fot, sperrer, sikt)
    print("Vegetasjon:", ", ".join(f"{k} {v}" for k, v in veg.items()))

    if arg.web:
        mb = eksport.eksporter_web(colls, var_colls, tall, terr, P, innsiden["lampe"])
        print("Eksportert til web/modell/:", ", ".join(f"{k} {v} MB" for k, v in mb.items()))
        return

    sol = kamera.lag_sol(P, colls["90_KAMERA_SOL"])
    kamera.render_oppsett(sc, arg.bredde, arg.bredde * 9 // 16, arg.prover)

    kontroll = kontroller(P, tall[0])
    for navn, f, s, ok in kontroll:
        print(f"{'OK  ' if ok else 'FEIL'} {navn}: {f:.3f} (skal være {s:.3f})")

    def vis(tilstand):
        colls["30_EKSISTERENDE"].hide_render = colls["30_EKSISTERENDE"].hide_viewport = tilstand != "dagens"
        for navn, c in var_colls.items():
            c.hide_render = c.hide_viewport = navn != tilstand

    colls["40_VEGETASJON"].hide_render = arg.uten_vegetasjon
    colls["15_EIENDOM"].hide_render = True       # vises bare i planbildet
    bilder = []
    if arg.render:
        mappe = ROT / "renders"
        mappe.mkdir(exist_ok=True)
        valgt = None if arg.tilstand == "alle" else arg.tilstand.split(",")
        for tilstand in ["dagens"] + list(var_colls):
            if valgt and tilstand not in valgt:
                continue
            vis(tilstand)
            for knavn, kam in kameraer.items():
                if arg.kamera not in ("alle", knavn):
                    continue
                if kam["bare"] and tilstand not in kam["bare"].split(","):
                    continue
                sc.camera = kam
                # Planbildet skal vise plattingen, så trærne skjules der.
                colls["40_VEGETASJON"].hide_render = arg.uten_vegetasjon or kam.data.type == "ORTHO"
                colls["15_EIENDOM"].hide_render = kam.data.type != "ORTHO"
                fil = mappe / f"{tilstand}_{knavn}.jpg"
                sc.render.filepath = str(fil)
                bpy.ops.render.render(write_still=True)
                bilder.append(f"renders/{fil.name}")
                print(f"Bilde: {fil.name}")

    vis("A")
    sc.camera = kameraer["oversikt_glass"]
    ut = ROT / "ut"
    ut.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(ut / "hytta.blend"))
    if True:
        bilder = sorted(f"renders/{p.name}" for p in (ROT / "renders").glob("*.jpg"))
    rapport.skriv(ROT / "rapport", tall, kontroll, P, terr, sol, bilder)
    print(f"Lagret ut/hytta.blend og rapport/varianter.md. Antatte mål: {len(P.alle_antatte())}")
    if not all(ok for *_, ok in kontroll):
        sys.exit(1)


if __name__ == "__main__":
    main()
