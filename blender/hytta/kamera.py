"""Faste kameraer, sol og renderoppsett. Likt for alle varianter."""
import math
from datetime import datetime, timezone

import bpy
from mathutils import Vector


def solposisjon(tid_utc, bredde, lengde):
    """Solas høyde og retning (grader, retning fra nord med klokka)."""
    dag = tid_utc.timetuple().tm_yday
    time = tid_utc.hour + tid_utc.minute / 60
    g = 2 * math.pi / 365 * (dag - 1 + (time - 12) / 24)
    tidsjevning = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                            - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dekl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    sann_soltid = time * 60 + tidsjevning + 4 * lengde
    timevinkel = math.radians(sann_soltid / 4 - 180)
    b = math.radians(bredde)
    cos_zen = math.sin(b) * math.sin(dekl) + math.cos(b) * math.cos(dekl) * math.cos(timevinkel)
    zen = math.acos(max(-1, min(1, cos_zen)))
    x = (math.sin(b) * math.cos(zen) - math.sin(dekl)) / (math.cos(b) * math.sin(zen))
    theta = math.degrees(math.acos(max(-1, min(1, x))))
    retning = (theta + 180) % 360 if timevinkel > 0 else (540 - theta) % 360
    return 90 - math.degrees(zen), retning


def _se_mot(ob, maal):
    ob.rotation_euler = (Vector(maal) - ob.location).to_track_quat("-Z", "Y").to_euler()


def lag_kameraer(P, coll):
    B, L = P("hytte.bredde"), P("hytte.lengde")
    midt = (B / 2 - 1.0, L / 2 - 0.75, 0.3)
    oppsett = {
        "landbit": {"sted": (-44, -40, 36), "maal": (B / 2, L / 2, -2.0), "linse": 50,
                    "bare": ("dagens", "A")},
        "oversikt_glass": {"sted": (-23, -17, 15), "maal": midt, "linse": 35},
        "oversikt_bak": {"sted": (27, -15, 13), "maal": midt, "linse": 35},
        "oye_glass": {"sted": (-13.5, -6.5, 1.1), "maal": (0, L / 2 - 0.5, 0.6), "linse": 28},
        "oye_bak": {"sted": (15.0, -7.0, 0.4), "maal": (B, L / 2, 0.3), "linse": 28},
        "kikk_inn": {"sted": (-4.5, L * 0.45, 1.6), "maal": (B / 2, L * 0.5, 1.1), "linse": 24},
        "inne_stue": {"sted": (B - 0.6, 4.2, 1.5), "maal": (B / 2 - 0.5, 0.3, 1.0), "linse": 18},
        "plan": {"sted": (midt[0], midt[1], 40), "orto": 24},
    }
    kameraer = {}
    for navn, o in oppsett.items():
        data = bpy.data.cameras.new(navn)
        ob = bpy.data.objects.new(f"KAM_{navn}", data)
        coll.objects.link(ob)
        ob.location = o["sted"]
        if "orto" in o:
            data.type = "ORTHO"
            data.ortho_scale = o["orto"]
            ob.rotation_euler = (0, 0, 0)
        else:
            data.lens = o["linse"]
            _se_mot(ob, o["maal"])
        data.clip_end = 500
        ob["bare"] = ",".join(o.get("bare", ()))
        kameraer[navn] = ob
    return kameraer


def lag_sol(P, coll, tid_utc=None):
    """Sol for gitt tidspunkt. Standard: 21. juni kl. 15 norsk sommertid."""
    tid_utc = tid_utc or datetime(2027, 6, 21, 13, 0, tzinfo=timezone.utc)
    hoyde, retning = solposisjon(tid_utc, P("georef.breddegrad"), P("georef.lengdegrad"))
    rot = P("georef.rotasjon")
    h, a = math.radians(hoyde), math.radians(retning - rot)
    # Vektor mot sola i modellens akser. Y-aksen peker 'rot' grader fra nord.
    mot_sol = Vector((math.sin(a) * math.cos(h), math.cos(a) * math.cos(h), math.sin(h)))
    data = bpy.data.lights.new("Sol", "SUN")
    data.energy = 3.0
    data.angle = math.radians(1.0)
    ob = bpy.data.objects.new("SOL", data)
    coll.objects.link(ob)
    ob.location = (0, 0, 30)
    ob.rotation_euler = mot_sol.to_track_quat("Z", "Y").to_euler()
    return {"tid_utc": tid_utc.isoformat(), "solhoyde": hoyde, "solretning": retning}


def render_oppsett(sc, bredde=1600, hoyde=900, prover=48):
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = prover
    sc.cycles.max_bounces = 4            # holder tiden nede med de gjennomsiktige fotoplatene
    sc.cycles.transparent_max_bounces = 6
    try:
        sc.cycles.use_denoising = True
    except Exception:
        pass
    sc.render.resolution_x, sc.render.resolution_y = bredde, hoyde
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 88
    try:
        sc.view_settings.view_transform = "Standard"
    except Exception:
        pass
    # Himmel: klar sommerhimmel som følger sola. Faller tilbake til flat hvit bakgrunn
    # hvis Sky Texture ikke finnes i denne Blender-versjonen.
    verden = bpy.data.worlds.new("Himmel")
    verden.use_nodes = True
    nt = verden.node_tree
    bak = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    sol = bpy.data.objects.get("SOL")
    try:
        himmel = nt.nodes.new("ShaderNodeTexSky")
        typer = [e.identifier for e in himmel.bl_rna.properties["sky_type"].enum_items]
        himmel.sky_type = "MULTIPLE_SCATTERING" if "MULTIPLE_SCATTERING" in typer else "NISHITA"
        himmel.sun_disc = False
        if sol is not None:
            mot = sol.matrix_world.to_quaternion() @ Vector((0, 0, 1))
            himmel.sun_elevation = math.asin(max(-1.0, min(1.0, mot.z)))
            himmel.sun_rotation = math.atan2(mot.y, mot.x)
        else:
            himmel.sun_elevation = math.radians(45)
        himmel.altitude = 10
        himmel.air_density = 1.0
        if hasattr(himmel, "aerosol_density"):
            himmel.aerosol_density = 0.6
        else:
            himmel.dust_density = 0.6
        if hasattr(himmel, "ground_albedo"):
            himmel.ground_albedo = 0.35
        # Under horisonten er himmelen svart. Der legges en lys, disig farge i stedet.
        koord = nt.nodes.new("ShaderNodeTexCoord")
        xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
        over = nt.nodes.new("ShaderNodeMath")
        over.operation = "GREATER_THAN"
        over.inputs[1].default_value = -0.02
        bland = nt.nodes.new("ShaderNodeMix")
        bland.data_type = "RGBA"
        bland.inputs["A"].default_value = (18.0, 20.0, 23.0, 1.0)   # dis under horisonten, i samme styrke som himmelen
        nt.links.new(koord.outputs["Generated"], xyz.inputs[0])
        nt.links.new(xyz.outputs["Z"], over.inputs[0])
        nt.links.new(over.outputs[0], bland.inputs["Factor"])
        nt.links.new(himmel.outputs[0], bland.inputs["B"])
        nt.links.new(bland.outputs["Result"], bak.inputs[0])
        bak.inputs[1].default_value = 0.04
    except Exception:
        if bak:
            bak.inputs[0].default_value = (1, 1, 1, 1)
            bak.inputs[1].default_value = 0.55
    sc.world = verden
