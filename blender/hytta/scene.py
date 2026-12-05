"""Tom scene, enheter, collections og materialer."""
import bpy

COLLECTIONS = [
    "00_REF", "10_TERRENG", "15_EIENDOM", "20_HYTTE_UTE", "21_HYTTE_INNE",
    "30_EKSISTERENDE", "32_BOD", "40_VEGETASJON", "90_KAMERA_SOL",
]

# navn: (farge RGB, ruhet, ekstra)
MATERIALER = {
    "kledning_bord":    ((0.050, 0.050, 0.055), 0.6, {}),
    "kledning_skygge":  ((0.006, 0.006, 0.007), 0.9, {}),
    "takrenne":         ((0.045, 0.045, 0.050), 0.5, {}),
    "mobel_tre":        ((0.36, 0.25, 0.16), 0.7, {}),
    "mobel_pute":       ((0.90, 0.88, 0.82), 0.9, {}),
    "kledning_svart":   ((0.025, 0.025, 0.028), 0.75, {}),
    "karm_hvit":        ((0.85, 0.85, 0.83), 0.5, {}),
    "takpapp":          ((0.44, 0.45, 0.46), 0.9, {}),   # lys grå takflate, etter foto 05.12.2026
    "vindski":          ((0.040, 0.040, 0.045), 0.7, {}), # mørke trebord langs takkanten
    "stein":            ((0.52, 0.50, 0.46), 0.9, {}),    # trinnsteinen, lysere enn berget
    "bodtak":           ((0.30, 0.26, 0.18), 0.95, {}),
    "pipe_naturstein":  ((0.30, 0.28, 0.26), 0.95, {}),
    "glass":            ((0.70, 0.80, 0.85), 0.05, {"metallisk": 0.2, "alpha": 0.35}),
    # Innvendig (fase 9). Flate farger etter bildene; fototeksturer kommer i fase 10.
    "furugulv":         ((0.72, 0.60, 0.42), 0.6, {}),
    "finer_hvit":       ((0.86, 0.83, 0.76), 0.7, {}),
    "panel_hvit":       ((0.90, 0.90, 0.88), 0.6, {}),
    "himling_hvit":     ((0.92, 0.92, 0.90), 0.7, {}),
    "gjenbruk_mork":    ((0.22, 0.17, 0.13), 0.8, {}),
    "bjelke_tre":       ((0.48, 0.38, 0.26), 0.7, {}),
    "peis_hvit":        ((0.93, 0.93, 0.92), 0.5, {}),
    "pipevegg_graa":    ((0.42, 0.42, 0.41), 0.9, {}),
    "kjokken_front":    ((0.20, 0.26, 0.31), 0.5, {}),
    "benkeplate_tre":   ((0.60, 0.48, 0.32), 0.5, {}),
    "madrass_hvit":     ((0.95, 0.95, 0.93), 0.9, {}),
    "sanitaer_hvit":    ((0.96, 0.96, 0.96), 0.2, {}),
    "dor_hvit":         ((0.88, 0.88, 0.86), 0.5, {}),
    "papir_lampe":      ((0.98, 0.95, 0.88), 0.9, {"lys": 1.4}),   # Akari: papiret lyser selv
    "terrasse_graanet": ((0.42, 0.41, 0.39), 0.8, {}),
    "terrasse_ny":      ((0.78, 0.58, 0.34), 0.7, {}),
    "rekkverk":         ((0.72, 0.53, 0.31), 0.7, {}),
    "sokkel_mur":       ((0.55, 0.54, 0.52), 0.9, {}),
    "spiler_graa":      ((0.50, 0.50, 0.49), 0.8, {}),   # grå spilepaneler under hytta
    "pilar":            ((0.50, 0.50, 0.50), 0.9, {}),
    "svaberg_antatt":   ((0.36, 0.34, 0.33), 0.85, {}),
    "festepunkt":       ((0.85, 0.12, 0.10), 0.6, {}),
    "sokkel_landbit":   ((0.16, 0.14, 0.13), 0.9, {}),
}


def ny_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    sc.unit_settings.length_unit = "METERS"
    return sc


def collection(navn, forelder=None):
    c = bpy.data.collections.get(navn)
    if c is None:
        c = bpy.data.collections.new(navn)
        (forelder or bpy.context.scene.collection).children.link(c)
    return c


def lag_collections():
    return {n: collection(n) for n in COLLECTIONS}


def _sett(bsdf, navn_liste, verdi):
    for n in navn_liste:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = verdi
            return


def lag_materialer():
    ut = {}
    for navn, (farge, ruhet, ekstra) in MATERIALER.items():
        m = bpy.data.materials.new(navn)
        m.use_nodes = True
        m.diffuse_color = (*farge, 1.0)
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            _sett(bsdf, ["Base Color"], (*farge, 1.0))
            _sett(bsdf, ["Roughness"], ruhet)
            if "metallisk" in ekstra:
                _sett(bsdf, ["Metallic"], ekstra["metallisk"])
            if "lys" in ekstra:
                _sett(bsdf, ["Emission Color"], (*farge, 1.0))
                _sett(bsdf, ["Emission Strength"], ekstra["lys"])
            if "alpha" in ekstra:
                _sett(bsdf, ["Alpha"], ekstra["alpha"])
                m.diffuse_color = (*farge, ekstra["alpha"])
                for attr, verdi in (("blend_method", "BLEND"), ("surface_render_method", "BLENDED")):
                    try:
                        setattr(m, attr, verdi)
                    except Exception:
                        pass
        ut[navn] = m
    return ut
