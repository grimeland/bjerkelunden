"""Trær og bakke rundt hytta. Forenklede furuer i illustrasjonsstil, plassert etter bilder fra stedet."""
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
    punkter = [Vector((x, y, z - 0.06))]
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


GRAA_BARK = (0.21, 0.18, 0.17)
ORANSJE_BARK = (0.78, 0.40, 0.11)
TORR_FARGE = (0.62, 0.60, 0.56)


def _glatt(sti, deler=4):
    """Runder av stien, så stammen blir én myk kurve i stedet for rette ledd."""
    ut = []
    n = len(sti)
    for i in range(n - 1):
        p0, p1, p2, p3 = sti[max(i - 1, 0)], sti[i], sti[i + 1], sti[min(i + 2, n - 1)]
        for k in range(deler):
            t = k / deler
            ut.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                             + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    ut.append(sti[-1].copy())
    return ut


class Stammer:
    """Samler alle stammer i ett objekt. Hver stamme er ett sammenhengende rør med farge per punkt."""

    def __init__(self):
        self.punkter, self.flater, self.farger = [], [], []

    def legg_til(self, sti, r0, r_topp, skifte=None, kanter=12):
        """skifte = hvor på stammen (0–1) grå bark går over i oransje. None gir tørr, grå ved."""
        start = len(self.punkter)
        n = len(sti)
        for i, p in enumerate(sti):
            t = i / (n - 1)
            r = (r0 + (r_topp - r0) * t) * (1 + 0.35 * math.exp(-t * 22))      # litt bredere ved rota
            if skifte is None:
                farge = TORR_FARGE
            else:
                w = min(1.0, max(0.0, (t - (skifte - 0.16)) / 0.32))
                w = w * w * (3 - 2 * w)                                        # myk overgang
                farge = tuple(a + (b - a) * w for a, b in zip(GRAA_BARK, ORANSJE_BARK))
            for k in range(kanter):
                v = 2 * math.pi * k / kanter
                self.punkter.append((p.x + r * math.cos(v), p.y + r * math.sin(v), p.z))
                self.farger.append((*farge, 1.0))
        for i in range(n - 1):
            for k in range(kanter):
                a, b = start + i * kanter + k, start + i * kanter + (k + 1) % kanter
                self.flater.append((a, b, b + kanter, a + kanter))
        self.flater.append(tuple(start + (n - 1) * kanter + k for k in range(kanter)))

    def ferdig(self, navn, coll):
        me = bpy.data.meshes.new(navn)
        me.from_pydata(self.punkter, [], self.flater)
        farge = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        farge.data.foreach_set("color", [c for f in self.farger for c in f])
        me.color_attributes.active_color = farge
        if hasattr(me, "shade_smooth"):
            me.shade_smooth()
        me.update()
        m = bpy.data.materials.new("stamme_farger")
        m.use_nodes = True
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Roughness"].default_value = 0.9
        attr = nt.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = "Col"
        nt.links.new(next(o for o in attr.outputs if o.type == "RGBA"), bsdf.inputs["Base Color"])
        me.materials.append(m)
        ob = bpy.data.objects.new(navn, me)
        coll.objects.link(ob)
        return ob


BARK, RODBARK, BAR_LYS, BAR_MORK, TORRVED = range(5)


def _furu(bm, stammer, x, y, z, hoyde, rng, kyst=False):
    """Furu (Pinus sylvestris), forenklet etter hvordan treet faktisk er bygget.

    - Stammen er bar de nederste 40 prosentene. Barken er mørk grå og grov nederst,
      og går over i tynn, oransje bark høyere opp og ut på greinene.
    - Kronen er høy og tett, bredest litt under midten og smalere mot toppen.
    - Greinene sitter i kranser. De nederste henger litt, de øverste peker oppover.
    - Barnålene sitter i mørkegrønne dusker langs den ytre halvdelen av hver grein.
    Kystfuru (kyst=True) er lavere og vridd, med lavere og bredere krone.
    """
    krok = rng.uniform(0.05, 0.09) if kyst else rng.uniform(0.008, 0.02)
    sti = _glatt(_sti(x, y, z, hoyde * 0.96, krok, rng, ledd=6))
    r0 = (0.014 if kyst else 0.011) * hoyde + rng.uniform(0.05, 0.08)
    skifte = rng.uniform(0.30, 0.38)                           # her går grå bark over i oransje
    stammer.legg_til(sti, r0, r0 * 0.22, skifte)

    start = rng.uniform(0.34, 0.42) if kyst else rng.uniform(0.40, 0.48)
    bredest = (0.26 if kyst else 0.21) * hoyde                 # lengste grein
    antall = rng.randint(8, 10) if kyst else rng.randint(11, 14)
    v = rng.uniform(0, 2 * math.pi)
    for i in range(antall):
        andel = i / (antall - 1)                                # 0 = nederst i kronen, 1 = øverst
        t = start + (0.97 - start) * andel
        feste = _langs(sti, t)
        v += 2.4 + rng.uniform(-0.5, 0.5)                       # greinene går rundt stammen
        # Kronen er bredest ved 30 % av høyden sin, og smalner mot toppen.
        form = (0.72 + 0.28 * andel / 0.3) if andel < 0.3 else (1.0 - 0.82 * ((andel - 0.3) / 0.7) ** 1.25)
        lengde = bredest * form * rng.uniform(0.82, 1.12)
        # Nederst henger greinene, øverst stiger de.
        stigning = lengde * (-0.22 + 0.85 * andel) * rng.uniform(0.8, 1.2)
        kne = Vector((feste.x + 0.5 * lengde * math.cos(v), feste.y + 0.5 * lengde * math.sin(v),
                      feste.z + 0.5 * stigning + lengde * 0.10))
        w = v + rng.uniform(-0.25, 0.25)
        ende = Vector((feste.x + lengde * math.cos(w), feste.y + lengde * math.sin(w), feste.z + stigning))
        rg = r0 * (0.26 - 0.12 * andel)
        _ror(bm, feste, kne, rg, rg * 0.7, RODBARK, kanter=5)
        _ror(bm, kne, ende, rg * 0.7, rg * 0.25, RODBARK, kanter=5)
        # Bardusker: én ytterst, én ved kneet, og ofte én imellom.
        b = hoyde * rng.uniform(0.074, 0.098) * (1.25 if kyst else 1.0) * (0.75 + 0.25 * form)
        steder = [ende, kne.lerp(ende, 0.1), kne.lerp(ende, 0.55)]
        for j, p in enumerate(steder):
            k = 1.0 if j == 0 else rng.uniform(0.7, 0.9)
            sving = rng.uniform(-0.25, 0.25) * b
            _kule(bm, (p.x + sving * math.sin(v), p.y - sving * math.cos(v), p.z + b * 0.12),
                  (b * k, b * k * rng.uniform(0.75, 1.0), b * k * rng.uniform(0.36, 0.48)),
                  0.22, rng, BAR_MORK if rng.random() < 0.6 else BAR_LYS, deling=3, frekvens=3.2)
    # Toppen: noen dusker rundt ledeskuddet.
    topp = _langs(sti, 1.0)
    b = hoyde * 0.062
    for _ in range(2):
        _kule(bm, (topp.x + rng.uniform(-0.3, 0.3) * b, topp.y + rng.uniform(-0.3, 0.3) * b, topp.z + rng.uniform(-0.2, 0.5) * b),
              (b, b * 0.9, b * 0.6), 0.22, rng, BAR_LYS, deling=3, frekvens=3.2)
    # Tørre greinstumper under kronen.
    for _ in range(rng.randint(1, 3)):
        p = _langs(sti, rng.uniform(skifte, start - 0.03))
        w = rng.uniform(0, 2 * math.pi)
        lg = hoyde * rng.uniform(0.03, 0.06)
        _ror(bm, p, (p.x + lg * math.cos(w), p.y + lg * math.sin(w), p.z + lg * 0.1), r0 * 0.12, r0 * 0.04, TORRVED, kanter=5)


def _bonsaifuru(bm, stammer, x, y, z, hoyde, rng):
    """Gammel, vindslitt furu med form som en stor bonsai.

    Kraftig stamme som svinger i en S, få og lange greiner som går nesten vannrett ut,
    og baret samlet i brede, flate puter i tydelige etasjer.
    """
    v0 = rng.uniform(0, 2 * math.pi)                            # retningen stammen heller
    ux, uy = math.cos(v0), math.sin(v0)
    sving = [0.0, 0.10, 0.20, 0.13, 0.02, 0.06, 0.16]           # S-form, som andel av høyden
    punkter = [Vector((x, y, z - 0.06))]
    for i in range(1, len(sving)):
        s_ = sving[i] * hoyde
        t_ = rng.uniform(-0.03, 0.03) * hoyde
        punkter.append(Vector((x + ux * s_ - uy * t_, y + uy * s_ + ux * t_, z + hoyde * 0.9 * i / (len(sving) - 1))))
    sti = _glatt(punkter)
    r0 = 0.028 * hoyde + 0.07
    skifte = 0.42
    stammer.legg_til(sti, r0, r0 * 0.30, skifte)

    def pute(p, bredde, mat):
        _kule(bm, (p.x, p.y, p.z + bredde * 0.10), (bredde, bredde * rng.uniform(0.8, 1.0), bredde * 0.24),
              0.20, rng, mat, deling=3, frekvens=2.6)
        for _ in range(3):                                      # mindre puter som bryter opp kanten
            w = rng.uniform(0, 2 * math.pi)
            k = bredde * rng.uniform(0.45, 0.6)
            _kule(bm, (p.x + bredde * 0.6 * math.cos(w), p.y + bredde * 0.6 * math.sin(w), p.z + bredde * rng.uniform(0.0, 0.16)),
                  (k, k * 0.9, k * 0.30), 0.22, rng, BAR_MORK if rng.random() < 0.5 else BAR_LYS, deling=3, frekvens=3.0)

    # Etasjer: (hvor på stammen, greinlengde som andel av høyden, hvor mye greina stiger)
    etasjer = [(0.50, 0.48, -0.03), (0.62, 0.40, 0.02), (0.74, 0.44, 0.03), (0.86, 0.30, 0.05)]
    v = v0 + math.pi * 0.85                                     # første grein går ut på motsatt side av hellingen
    for t, andel, stig in etasjer:
        feste = _langs(sti, t)
        lengde = hoyde * andel * rng.uniform(0.9, 1.1)
        kne = Vector((feste.x + 0.45 * lengde * math.cos(v), feste.y + 0.45 * lengde * math.sin(v),
                      feste.z + lengde * (stig + 0.10)))
        w = v + rng.uniform(-0.35, 0.35)
        ende = Vector((feste.x + lengde * math.cos(w), feste.y + lengde * math.sin(w), feste.z + lengde * stig))
        rg = r0 * 0.34
        _ror(bm, feste, kne, rg, rg * 0.7, RODBARK, kanter=6)
        _ror(bm, kne, ende, rg * 0.7, rg * 0.3, RODBARK, kanter=6)
        pute(ende, hoyde * 0.22 * (0.75 + andel), BAR_MORK)
        v += 2.2 + rng.uniform(-0.4, 0.4)
    topp = _langs(sti, 1.0)
    pute(Vector((topp.x, topp.y, topp.z + hoyde * 0.02)), hoyde * 0.27, BAR_LYS)
    # En tørr grein lavt på stammen hører med.
    p = _langs(sti, 0.36)
    lg = hoyde * 0.14
    _ror(bm, p, (p.x - ux * lg, p.y - uy * lg, p.z + lg * 0.25), r0 * 0.16, r0 * 0.04, TORRVED, kanter=5)


def _tre(bm, stammer, type_, x, y, z, hoyde, rng):
    """Bygger ett tre av gitt type."""
    if type_ == "bonsaifuru":
        _bonsaifuru(bm, stammer, x, y, z, hoyde, rng)
        return
    if type_ == "torrfuru":
        sti = _glatt(_sti(x, y, z, hoyde, 0.02, rng, ledd=4))
        r0 = 0.016 * hoyde + 0.04
        stammer.legg_til(sti, r0, r0 * 0.3)
        for t in (0.55, 0.7, 0.85):
            p = _langs(sti, t)
            v = rng.uniform(0, 2 * math.pi)
            lengde = hoyde * rng.uniform(0.07, 0.13)
            _ror(bm, p, (p.x + lengde * math.cos(v), p.y + lengde * math.sin(v), p.z + lengde * 0.3), r0 * 0.3, r0 * 0.08, TORRVED, kanter=6)
        return
    _furu(bm, stammer, x, y, z, hoyde, rng, kyst=(type_ == "krokfuru"))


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


def stier(V):
    """Stiene som (glattet midtlinje i meter, bredde i meter)."""
    ut = []
    for st in V.get("sti", []):
        pkt = _glatt([Vector((x / 100, y / 100, 0)) for x, y in st["punkter"]], deler=6)
        ut.append((np.array([(p.x, p.y) for p in pkt]), st["bredde"] / 100))
    return ut


def avstand_til_sti(x, y, linje):
    """Korteste avstand fra punktene (x, y) til en brutt linje."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    best = np.full(x.shape, np.inf)
    for (ax, ay), (bx, by) in zip(linje[:-1], linje[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - t * dx, y - ay - t * dy))
    return best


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

    # Illustrasjonspalett: lyst, varmt berg og frisk sommergrønn lyng, med myke overganger.
    grov, fin, flekk = ujevn(0.22, 1), ujevn(0.7, 2), ujevn(0.45, 3)
    berg = np.outer(1 - grov, (0.84, 0.81, 0.75)) + np.outer(grov, (0.90, 0.88, 0.83))
    stro = np.array((0.74, 0.80, 0.52))
    andel = np.clip((flekk - 0.60) / 0.25, 0, 1)[:, None] * 0.7
    foran = berg * (1 - andel) + stro * andel
    lyng = np.outer(1 - fin, (0.46, 0.68, 0.32)) + np.outer(fin, (0.60, 0.77, 0.38))
    lyng = lyng * (1 - 0.22 * flekk[:, None]) + np.outer(0.22 * flekk, (0.78, 0.62, 0.72))     # et drag av lyngrosa
    w = np.clip((f - 0.25) / 0.5, 0, 1)[:, None]
    rgb = foran * (1 - w) + lyng * w
    # Stier: et lyst, varmt tråkk med myk og litt ujevn kant.
    traakk = np.array((0.74, 0.63, 0.47))
    for linje, bredde in stier(V):
        d = avstand_til_sti(x, y, linje) + (fin - 0.5) * 0.25
        s_ = np.clip(1 - (d - bredde * 0.35) / (bredde * 0.65), 0, 1)
        s_ = (s_ * s_ * (3 - 2 * s_))[:, None] * 0.85
        rgb = rgb * (1 - s_) + traakk * s_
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


# ---------- plassering ----------

def bygg_vegetasjon(P, V, coll, terreng, fotavtrykk, sperrer, siktlinjer):
    """Bygger trærne: modellerte stammer og kroner.

    fotavtrykk: (x0, y0, x1, y1) for hytta med dagens platting. Avstander måles herfra.
    sperrer: polygoner (hytte, plattinger, bod) der ingenting skal stå.
    siktlinjer: (fra, til) i XY som holdes fri for strødde trær.
    Returnerer antall trær per type.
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
    ror = Stammer()
    stilinjer = stier(V)
    stammer = []
    antall = {"fra_bilde": 0}
    for t in V.get("tre", []):
        x, y = t["x"] / 100, t["y"] / 100
        _tre(bm, ror, t["type"], x, y, float(terreng.z(x, y)), t["hoyde"] / 100, rng)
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
            if any(float(avstand_til_sti(x, y, linje)) < 1.3 for linje, _ in stilinjer):
                continue
            _tre(bm, ror, type_, x, y, float(terreng.z(x, y)), rng.uniform(hoyde_min, hoyde_maks), rng)
            stammer.append((x, y))
            satt += 1
        antall[type_] = satt

    i_lyng = lambda x, y: float(lyngmaske(x, y, V)) > 0.6
    bak_eller_side = lambda x, y: i_lyng(x, y) and (x > B or y > L + 2 or y < -4)
    stro("furu", S["hoye_furuer"], S["hoye_fri_sone"] / 100, 6.0, 9.5, i_lyng)
    stro("krokfuru", S["lave_furuer"], S["lave_fri_sone"] / 100, 3.5, 5.5, bak_eller_side)
    ror.ferdig("Stammer", coll)
    _til_objekt(bm, "Greiner_og_bar", coll, [
        _mat("bark_graa", (0.21, 0.18, 0.17)),
        _mat("bark_rod", (0.78, 0.40, 0.11)),
        _mat("bar_lys", (0.14, 0.27, 0.11)),
        _mat("bar_mork", (0.08, 0.18, 0.09)),
        _mat("torr_ved", (0.62, 0.60, 0.56))])
    return antall
