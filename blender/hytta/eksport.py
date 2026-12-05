"""Eksporterer modellen til nettvisningen i web/modell/ som glTF."""
import json

import bpy

from .params import ROT


def _eksporter(objekter, fil):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objekter:
        ob.hide_set(False)
        ob.select_set(True)
    if not objekter:
        return
    bpy.context.view_layer.objects.active = objekter[0]
    felles = dict(filepath=str(fil), export_format="GLB", use_selection=True, export_apply=True,
                  export_yup=True, export_cameras=False, export_lights=False)
    try:
        bpy.ops.export_scene.gltf(**felles, export_vertex_color="ACTIVE", export_all_vertex_colors=False)
    except TypeError:
        bpy.ops.export_scene.gltf(**felles)


def eksporter_web(colls, var_colls, tall, terreng, P, lampe=None):
    ut = ROT / "web" / "modell"
    ut.mkdir(parents=True, exist_ok=True)
    alle = [colls[n] for n in colls] + list(var_colls.values())
    for c in alle:
        c.hide_viewport = c.hide_render = False
    grupper = {
        "terreng": list(colls["10_TERRENG"].objects),
        "hytte": list(colls["20_HYTTE_UTE"].objects) + list(colls["32_BOD"].objects),
        "inne": [o for o in colls["21_HYTTE_INNE"].objects if o.type == "MESH"],
        "vegetasjon": list(colls["40_VEGETASJON"].objects),
        "dagens": list(colls["30_EKSISTERENDE"].objects),
        "eiendom": list(colls["15_EIENDOM"].objects),
    }
    for navn, c in var_colls.items():
        grupper[navn] = list(c.objects)
    storrelse = {}
    for navn, objekter in grupper.items():
        fil = ut / f"{navn}.glb"
        _eksporter(objekter, fil)
        storrelse[navn] = round(fil.stat().st_size / 1e6, 2)
    B, L = P("hytte.bredde"), P("hytte.lengde")
    meta = {
        "terreng": terreng.kilde,
        "hytte": {"bredde": B, "lengde": L},
        "varianter": tall,
        "antatte_maal": len(P.alle_antatte()),
        "eiendom": {"gnr": P("eiendom.gnr"), "bnr": P("eiendom.bnr"), "fnr": P("eiendom.fnr"), "type": "punktfeste"},
        "lampe": list(lampe) if lampe else None,
    }
    (ut / "modell.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    return storrelse
