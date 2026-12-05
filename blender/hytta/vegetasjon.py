"""Furuer, bjørk, lyng og bakke rundt hytta. Stilisert, lagt etter bilder fra stedet."""
import math
import random
import tomllib

import bmesh
import bpy
import numpy as np
from mathutils import Vector, noise

from . import geo
from .params import ROT

# Lett = færre flater og rene farger. Brukes når modellen eksporteres til nettvisningen.
LETT = False

# Materialindekser i treobjektet.
BARK_NEDE, BARK_OPPE, FURUBAR, BJORKESTAMME, BJORKELAUV, TORR, GRANBAR = range(7)


def les_vegetasjon():
    with open(ROT / "params" / "vegetasjon.toml", "rb") as f:
        return tomllib.load(f)


def lyngmaske(x, y, V):
    """0 = åpent svaberg, 1 = lyngteppe. Glatt overgang med ujevn kant."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    m = 0.5 + 0.5 * (0.6 * np.sin(0.21 * x + 0.7) * np.cos(0.17 * y - 0.4) + 0.4 * np.sin(0.11 * x - 0.23 * y + 2.0))
    flekker = np.clip((m - 0.12) / 0.2, 0, 1)        # noen bergflekker også i lyngen
    s = V["svaberg"]
    dx = np.maximum(np.maximum(s["x_min"] / 100 - x, x - s["x_max"] / 100), 0)
    dy = np.maximum(np.maximum(s["y_min"] / 100 - y, y - s["y_max"] / 100), 0)
    kant = 0.6 * np.sin(0.8 * x + 0.3 * y) + 0.4 * np.sin(1.7 * y - 0.5 * x)
    ute = np.clip((np.hypot(dx, dy) + 0.8 * kant) / (s["overgang"] / 100), 0, 1)
    f = flekker * ute
    return f * f * (3 - 2 * f)


# ---------- byggeklosser ----------

def _kule(bm, senter, skala, ujevn, rng, mat, deling=2, frekvens=2.3):
    """Klumpete kule. Støyen henger sammen, så formen blir humpete og ikke piggete."""
    r = bmesh.ops.create_icosphere(bm, subdivisions=max(1, deling - 1) if LETT else deling, radius=1.0)
    flater = set()
    forskyv = Vector((rng.uniform(0, 100), rng.uniform(0, 100), rng.uniform(0, 100)))
    for v in r["verts"]:
        k = 1 + ujevn * 2.2 * noise.noise(v.co * frekvens + forskyv)
        if v.co.z < 0:
            k *= 1 + 0.35 * v.co.z      # flatere underside
        v.co.x = senter[0] + v.co.x * skala[0] * k
        v.co.y = senter[1] + v.co.y * skala[1] * k
        v.co.z = senter[2] + v.co.z * skala[2] * k
        flater.update(v.link_faces)
    for f in flater:
        f.material_index = mat


def _ror(bm, a, b, r0, r1, mat, kanter=8):
    """Avsmalnende rør fra a til b, i hvilken som helst retning."""
    a, b = Vector(a), Vector(b)
    akse = b - a
    lengde = akse.length
    if lengde < 1e-4:
        return
    r = bmesh.ops.create_cone(bm, cap_ends=True, segments=kanter, radius1=r0, radius2=max(r1, 0.002), depth=lengde)
    q = Vector((0, 0, 1)).rotation_difference(akse.normalized())
    midt = (a + b) / 2
    flater = set()
    for v in r["verts"]:
        v.co = q @ v.co + midt
        flater.update(v.link_faces)
    for f in flater:
        f.material_index = mat


def _sti(x, y, z, hoyde, krok, rng, ledd=6):
    """Stammens midtlinje. krok = hvor mye den svinger, som andel av høyden."""
    punkter = [Vector((x, y, z - 0.3))]
    dx = dy = 0.0
    for i in range(1, ledd + 1):
        dx += rng.uniform(-1, 1) * krok * hoyde / ledd * 2.2
        dy += rng.uniform(-1, 1) * krok * hoyde / ledd * 2.2
        punkter.append(Vector((x + dx, y + dy, z + hoyde * i / ledd)))
    return punkter


def _langs(sti, t):
    """Punkt på stien, t fra 0 (rot) til 1 (topp)."""
    t = max(0.0, min(1.0, t)) * (len(sti) - 1)
    i = min(int(t), len(sti) - 2)
    return sti[i].lerp(sti[i + 1], t - i)


def _stamme(bm, sti, r0, r_topp, skifte, mat_nede, mat_oppe):
    n = len(sti) - 1
    for i in range(n):
        ra = r0 + (r_topp - r0) * i / n
        rb = r0 + (r_topp - r0) * (i + 1) / n
        _ror(bm, sti[i], sti[i + 1], ra, rb, mat_nede if (i + 0.5) / n < skifte else mat_oppe, kanter=9)


# Utklippene i web/modell/veg/. forhold = bredde/høyde, anker = hvor stammen går inn (0–1),
# krone = hvor stor del av treets høyde bildet dekker.
SPRITES = {
    "furu": {"bilde": "storfuru", "forhold": 1.38, "anker": 0.36, "krone": 0.58, "krok": 0.012, "ved": BARK_NEDE},
    "krokfuru": {"bilde": "krokfuru", "forhold": 1.52, "anker": 0.60, "krone": 0.42, "krok": 0.07, "ved": BARK_NEDE},
    "torrfuru": {"bilde": "torrfuru", "forhold": 0.74, "anker": 0.36, "krone": 0.55, "krok": 0.02, "ved": TORR},
}
SKOGKANT_FORHOLD = 1.44


def _tre(bm, type_, x, y, z, hoyde, rng):
    """Modellert stamme opp til kronen. Returnerer hvor fotokronen skal stå."""
    sp = SPRITES[type_]
    stamme_h = hoyde * (1 - sp["krone"]) + hoyde * sp["krone"] * 0.25
    sti = _sti(x, y, z, stamme_h, sp["krok"], rng, ledd=4)
    r0 = 0.011 * hoyde + rng.uniform(0.04, 0.07)
    _stamme(bm, sti, r0, r0 * 0.6, 0.55 if sp["ved"] == BARK_NEDE else 1.0, sp["ved"],
            BARK_OPPE if sp["ved"] == BARK_NEDE else TORR)
    feste = _langs(sti, (hoyde * (1 - sp["krone"]) + 0.3) / (stamme_h + 0.3))
    h = hoyde * sp["krone"]
    return {"bilde": sp["bilde"], "x": round(feste.x, 3), "y": round(feste.y, 3), "z": round(feste.z, 3),
            "hoyde": round(h, 3), "bredde": round(h * sp["forhold"], 3), "anker": sp["anker"],
            "speil": rng.random() < 0.5}


# ---------- materialer ----------

def _til_objekt(bm, navn, coll, materialer):
    me = bpy.data.meshes.new(navn)
    bm.to_mesh(me)
    bm.free()
    if hasattr(me, "shade_smooth"):
        me.shade_smooth()
    else:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    for m in materialer:
        me.materials.append(m)
    ob = bpy.data.objects.new(navn, me)
    coll.objects.link(ob)
    return ob


def _mat(navn, farge, ruhet=0.9):
    m = bpy.data.materials.new(navn)
    m.use_nodes = True
    m.diffuse_color = (*farge, 1)
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*farge, 1)
    b.inputs["Roughness"].default_value = ruhet
    return m


def _farge_ut(node):
    return next(o for o in node.outputs if o.type == "RGBA")


def _miks(nt, faktor, a, b):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    inn_a = next(i for i in n.inputs if i.name == "A" and i.type == "RGBA")
    inn_b = next(i for i in n.inputs if i.name == "B" and i.type == "RGBA")
    for inn, kilde in ((inn_a, a), (inn_b, b)):
        if isinstance(kilde, tuple):
            inn.default_value = (*kilde, 1)
        else:
            nt.links.new(kilde, inn)
    nt.links.new(faktor, n.inputs[0])
    return _farge_ut(n)


def _stoy(nt, koord, skala, detalj=4.0):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = skala
    n.inputs["Detail"].default_value = detalj
    nt.links.new(koord, n.inputs["Vector"])
    return n.outputs[0]


def _rampe(nt, inn, lav, hoy):
    n = nt.nodes.new("ShaderNodeValToRGB")
    n.color_ramp.elements[0].position = lav
    n.color_ramp.elements[1].position = hoy
    nt.links.new(inn, n.inputs[0])
    return n.outputs[0]


def _flekket(navn, farge_a, farge_b, skala, ruhet=0.9):
    """Materiale som veksler mellom to farger, så flatene ikke blir ensfargede."""
    if LETT:
        return _mat(navn, tuple((a + b) / 2 for a, b in zip(farge_a, farge_b)), ruhet)
    m = _mat(navn, farge_a, ruhet)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    koord = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    nt.links.new(_miks(nt, _rampe(nt, _stoy(nt, koord, skala, 5.0), 0.35, 0.65), farge_a, farge_b),
                 bsdf.inputs["Base Color"])
    return m


def bakkemateriale():
    """Svaberg med mose og barnåler foran, lyngteppe der lyngmasken sier lyng."""
    m = bpy.data.materials.new("bakke_antatt")
    m.use_nodes = True
    m.diffuse_color = (0.33, 0.31, 0.26, 1)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    koord = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    grov = _rampe(nt, _stoy(nt, koord, 0.18, 3.0), 0.30, 0.70)
    fin = _rampe(nt, _stoy(nt, koord, 1.6, 8.0), 0.48, 0.68)
    # Svaberg: rødlig grå granitt med lav.
    berg = _miks(nt, grov, (0.36, 0.33, 0.32), (0.44, 0.40, 0.38))
    berg = _miks(nt, fin, berg, (0.30, 0.30, 0.27))
    # Flekker av mose, gress og barnåler i søkkene på berget.
    stro = _miks(nt, fin, (0.25, 0.21, 0.15), (0.22, 0.23, 0.14))
    foran = _miks(nt, _rampe(nt, _stoy(nt, koord, 0.6, 7.0), 0.52, 0.64), berg, stro)
    # Lyngteppe: blåbærlyng, røsslyng og mose om hverandre.
    lyng = _miks(nt, _rampe(nt, _stoy(nt, koord, 0.9, 6.0), 0.35, 0.65), (0.085, 0.10, 0.05), (0.15, 0.12, 0.08))
    lyng = _miks(nt, _rampe(nt, _stoy(nt, koord, 2.4, 4.0), 0.55, 0.72), lyng, (0.15, 0.10, 0.11))
    maske = nt.nodes.new("ShaderNodeAttribute")
    maske.attribute_name = "lyng"
    skarp = _rampe(nt, _farge_ut(maske), 0.35, 0.65)
    nt.links.new(_miks(nt, skarp, foran, lyng), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.93
    relieff = nt.nodes.new("ShaderNodeBump")
    relieff.inputs["Strength"].default_value = 0.35
    relieff.inputs["Distance"].default_value = 0.06
    nt.links.new(_stoy(nt, koord, 2.5, 10.0), relieff.inputs["Height"])
    nt.links.new(relieff.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def farg_terreng(landbit, V):
    """Legger lyngmasken på terrenget som fargeattributt og bytter materiale."""
    me = landbit.data
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(n, 3)
    f = lyngmaske(co[:, 0], co[:, 1], V)
    attr = me.color_attributes.new("lyng", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", np.column_stack([f, f, f, np.ones(n)]).ravel())
    if not LETT:
        me.materials[0] = bakkemateriale()
        return
    # Nettvisning: samme inndeling, men som ferdige farger per punkt.
    x, y = co[:, 0], co[:, 1]

    def ujevn(skala, fro):
        """Glatt, uregelmessig mønster mellom 0 og 1: mange bølger i tilfeldige retninger."""
        r = np.random.default_rng(fro)
        sum_ = np.zeros(n)
        for _ in range(9):
            v, fase, k = r.uniform(0, np.pi), r.uniform(0, 6.28), r.uniform(0.6, 1.6) * skala
            sum_ += np.sin(k * (x * np.cos(v) + y * np.sin(v)) + fase)
        return np.clip(0.5 + sum_ / 6.0, 0, 1)

    # Illustrasjonspalett: lyst, varmt berg og dempet salviegrønn lyng, med myke overganger.
    grov, fin, flekk = ujevn(0.22, 1), ujevn(0.7, 2), ujevn(0.45, 3)
    berg = np.outer(1 - grov, (0.80, 0.78, 0.74)) + np.outer(grov, (0.86, 0.84, 0.80))
    stro = np.array((0.74, 0.74, 0.62))
    andel = np.clip((flekk - 0.60) / 0.25, 0, 1)[:, None] * 0.7
    foran = berg * (1 - andel) + stro * andel
    lyng = np.outer(1 - fin, (0.60, 0.68, 0.50)) + np.outer(fin, (0.68, 0.73, 0.56))
    lyng = lyng * (1 - 0.25 * flekk[:, None]) + np.outer(0.25 * flekk, (0.70, 0.66, 0.60))
    w = np.clip((f - 0.25) / 0.5, 0, 1)[:, None]
    rgb = foran * (1 - w) + lyng * w
    sider = co[:, 2] < co[:, 2].min() + 1e-6
    farge = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    farge.data.foreach_set("color", np.column_stack([rgb, np.ones(n)]).ravel())
    me.color_attributes.active_color = farge
    try:
        me.color_attributes.render_color_index = list(me.color_attributes).index(farge)
    except Exception:
        pass
    hvit = _mat("bakke_nett", (1, 1, 1))
    me.materials[0] = hvit
    me.materials[1] = _mat("sokkel_nett", (0.66, 0.66, 0.63))


# ---------- bildeplater ----------

def _bildemateriale(navn):
    """Foto med gjennomsiktighet. Lyser med egne farger, så det ser likt ut fra alle kanter."""
    m = bpy.data.materials.new(f"foto_{navn}")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(ROT / "web" / "modell" / "veg" / f"{navn}.png"), check_existing=True)
    tex.extension = "CLIP"
    bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    bsdf.inputs["Roughness"].default_value = 1.0
    for n in ("Emission Color", "Emission"):
        if n in bsdf.inputs:
            nt.links.new(tex.outputs["Color"], bsdf.inputs[n])
            break
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 1.0
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    if hasattr(m, "blend_method"):
        m.blend_method = "CLIP"
    return m


def _plate(navn, coll, mat, bredde, hoyde, anker, speil):
    """Stående plate i XZ som vender mot +Y. Origo er der stammen går inn, nederst."""
    if speil:
        anker = 1 - anker       # bildet speilvendes, så stammen går inn på motsatt side
    x0, x1 = -anker * bredde, (1 - anker) * bredde
    me = bpy.data.meshes.new(navn)
    me.from_pydata([(x0, 0, 0), (x1, 0, 0), (x1, 0, hoyde), (x0, 0, hoyde)], [], [(0, 1, 2, 3)])
    u0, u1 = (1, 0) if speil else (0, 1)
    uv = me.uv_layers.new(name="UVMap")
    for i, (u, v) in enumerate([(u0, 0), (u1, 0), (u1, 1), (u0, 1)]):
        uv.data[i].uv = (u, v)
    me.materials.append(mat)
    ob = bpy.data.objects.new(navn, me)
    coll.objects.link(ob)
    return ob


def vend_mot(kamera, plater, kulisser):
    """Snur kronene mot kameraet, og skjuler kulisser som ellers ville stått i veien."""
    cx, cy = kamera.location.x, kamera.location.y
    for ob in plater:
        ob.rotation_euler = (0, 0, math.atan2(-(cx - ob.location.x), cy - ob.location.y))
    for ob, (nx, ny) in kulisser:
        ob.hide_render = (cx - ob.location.x) * nx + (cy - ob.location.y) * ny < 0


# ---------- plassering ----------

def bygg_vegetasjon(P, V, coll, terreng, fotavtrykk, sperrer, siktlinjer):
    """Bygger stammer, fotokroner og skogkulisser.

    fotavtrykk: (x0, y0, x1, y1) for hytta med dagens platting. Avstander måles herfra.
    sperrer: polygoner (hytte, plattinger, bod) der ingenting skal stå.
    siktlinjer: (fra, til) i XY som holdes fri for strødde trær.
    Returnerer (antall, plater, kulisser, beskrivelse til nettvisningen).
    """
    S = V["strodd"]
    rng = random.Random(S["fro"])
    B, L = P("hytte.bredde"), P("hytte.lengde")
    side = P("utsnitt.naerbit_side")
    x0, x1 = B / 2 - side / 2, B / 2 + side / 2
    y0, y1 = L / 2 - side / 2, L / 2 + side / 2
    fx0, fy0, fx1, fy1 = fotavtrykk

    def avstand(x, y):
        return math.hypot(max(fx0 - x, x - fx1, 0), max(fy0 - y, y - fy1, 0))

    def sperret(x, y, margin):
        for poly in sperrer:
            xs = [p[0] for p in poly]
            ys = [p[1] for p in poly]
            if min(xs) - margin < x < max(xs) + margin and min(ys) - margin < y < max(ys) + margin:
                return True
        return False

    def i_sikt(x, y, radius=4.5):
        for (ax, ay), (bx, by) in siktlinjer:
            dx, dy = bx - ax, by - ay
            t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            if math.hypot(x - ax - t * dx, y - ay - t * dy) < radius:
                return True
        return False

    bm = bmesh.new()
    kroner, stammer = [], []
    antall = {"fra_bilde": 0}
    for t in V.get("tre", []):
        x, y = t["x"] / 100, t["y"] / 100
        kroner.append(_tre(bm, t["type"], x, y, float(terreng.z(x, y)), t["hoyde"] / 100, rng))
        stammer.append((x, y))
        antall["fra_bilde"] += 1

    def stro(type_, onsket, fri, hoyde_min, hoyde_maks, vilkar):
        satt = forsok = 0
        while satt < onsket and forsok < 30000:
            forsok += 1
            x, y = rng.uniform(x0 + 3, x1 - 3), rng.uniform(y0 + 3, y1 - 3)
            if avstand(x, y) < fri or sperret(x, y, 1.5) or i_sikt(x, y) or not vilkar(x, y):
                continue
            if any(math.hypot(x - a, y - b) < S["min_avstand"] / 100 for a, b in stammer):
                continue
            kroner.append(_tre(bm, type_, x, y, float(terreng.z(x, y)), rng.uniform(hoyde_min, hoyde_maks), rng))
            stammer.append((x, y))
            satt += 1
        antall[type_] = satt

    i_lyng = lambda x, y: float(lyngmaske(x, y, V)) > 0.6
    bak_eller_side = lambda x, y: i_lyng(x, y) and (x > B or y > L + 2 or y < -4)
    # Nettvisningen er en illustrasjon uten kulisser. Der står skogen som enkelttrær rundt kanten.
    hoye = S.get("nett_hoye_furuer", S["hoye_furuer"]) if LETT else S["hoye_furuer"]
    lave = S.get("nett_lave_furuer", S["lave_furuer"]) if LETT else S["lave_furuer"]
    stro("furu", hoye, S["hoye_fri_sone"] / 100, 6.0, 9.5, i_lyng)
    stro("krokfuru", lave, S["lave_fri_sone"] / 100, 3.5, 5.5, bak_eller_side)
    _til_objekt(bm, "Stammer", coll, [
        _flekket("bark_nede", (0.15, 0.12, 0.11), (0.22, 0.18, 0.15), 6.0),
        _flekket("bark_oppe", (0.36, 0.18, 0.09), (0.44, 0.25, 0.13), 6.0),
        _mat("ubrukt_a", (0.1, 0.1, 0.1)), _mat("ubrukt_b", (0.1, 0.1, 0.1)), _mat("ubrukt_c", (0.1, 0.1, 0.1)),
        _flekket("torr_ved", (0.30, 0.30, 0.29), (0.22, 0.22, 0.21), 5.0)])

    # Skogkulisser langs kanten, vendt innover.
    K = V["kulisser"]
    kh, inn = K["hoyde"] / 100, K["innrykk"] / 100
    kb = kh * SKOGKANT_FORHOLD
    antall_per_side = max(2, math.ceil(side / (kb * 0.85)))
    kulisser = []
    for nx, ny in ((1, 0), (-1, 0), (0, 1), (0, -1)):      # normal innover
        for i in range(antall_per_side):
            t = (i + 0.5) / antall_per_side
            if nx:
                px = x0 + inn if nx > 0 else x1 - inn
                py = y0 + side * t
            else:
                px = x0 + side * t
                py = y0 + inn if ny > 0 else y1 - inn
            kulisser.append({"bilde": "skogkant", "x": round(px, 3), "y": round(py, 3),
                             "z": round(float(terreng.z(px, py)) - 0.4, 3), "hoyde": kh,
                             "bredde": round(kb * rng.uniform(0.95, 1.1), 3), "anker": 0.5,
                             "speil": (i % 2 == 1), "nx": nx, "ny": ny})
    if LETT:
        kulisser = []
    antall["kulisser"] = len(kulisser)

    plater, kulisseobjekter = [], []
    if not LETT:
        mats = {}
        for k in kroner + kulisser:
            mat = mats.setdefault(k["bilde"], _bildemateriale(k["bilde"]))
            ob = _plate(f"Foto_{k['bilde']}", coll, mat, k["bredde"], k["hoyde"], k["anker"], k["speil"])
            ob.location = (k["x"], k["y"], k["z"])
            if "nx" in k:
                ob.rotation_euler = (0, 0, math.atan2(-k["nx"], k["ny"]))
                kulisseobjekter.append((ob, (k["nx"], k["ny"])))
            else:
                plater.append(ob)
    return antall, plater, kulisseobjekter, {"kroner": kroner, "kulisser": kulisser}
