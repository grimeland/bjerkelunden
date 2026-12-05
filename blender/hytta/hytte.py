"""Hytta utvendig: vegger med åpninger, tak, pipe, pilarer og dagens platting."""
import math

from . import geo


def _vegg_boks(navn, vegg, u0, u1, z0, z1, dybde, B, L, t, coll, mat, senter=None):
    """Boks plassert i en vegg. u er avstand langs veggen."""
    if vegg in ("glassvegg", "bakvegg"):
        c = (t / 2 if vegg == "glassvegg" else B - t / 2) if senter is None else senter
        return geo.boks(navn, c - dybde / 2, c + dybde / 2, u0, u1, z0, z1, coll, mat)
    c = (t / 2 if vegg == "pipegavl" else L - t / 2) if senter is None else senter
    return geo.boks(navn, u0, u1, c - dybde / 2, c + dybde / 2, z0, z1, coll, mat)


def _ut(vegg, B, L):
    """Funksjon som gjør (u langs veggen, ut fra veggen, z) om til (x, y, z)."""
    return {"glassvegg": lambda u, o, z: (-o, u, z), "bakvegg": lambda u, o, z: (B + o, u, z),
            "pipegavl": lambda u, o, z: (u, -o, z), "soveromsgavl": lambda u, o, z: (u, L + o, z)}[vegg]


def _bord(s, til, u0, u1, z0, z1, ut_nede, ut_oppe):
    """Ett bord på veggen. Tykkere nede enn oppe gir skyggekanten i liggende kledning."""
    if u1 - u0 < 0.02 or z1 - z0 < 0.01:
        return
    bm = s.bm
    p = [bm.verts.new(til(u, o, z)) for u in (u0, u1) for o, z in ((-0.01, z0), (ut_nede, z0), (ut_oppe, z1), (-0.01, z1))]
    for a, b, c, d in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new((p[a], p[b], p[c], p[d]))
    s.antall += 1


def bygg_kledning(P, aapninger, coll, mats):
    """Liggende, overlappende kledning, hjørnebord, og belistning med vannbrett rundt vinduene.

    Bordbredde og listmål er lest av bilde, ikke målt.
    """
    B, L = P("hytte.bredde"), P("hytte.lengde")
    gt, he = P("hytte.gulvtykkelse"), P("hytte.hoyde_gulv_til_raft")
    tan_a = math.tan(math.radians(P("hytte.takvinkel")))
    hr = he + B / 2 * tan_a
    synlig = P("kledning.synlig_bordbredde")
    list_b, hjorne_b = P("kledning.listbredde"), P("kledning.hjornebord")
    s, bord, skygge = geo.Samler(), geo.Samler(), geo.Samler()

    def liggende(til, u0, u1, z0, z1):
        """Ett kledningsbord, med en mørk stripe øverst der bordet over legger skygge."""
        _bord(bord, til, u0, u1, z0, z1 - 0.022, 0.028, 0.012)
        _bord(skygge, til, u0, u1, z1 - 0.022, z1, 0.008, 0.008)

    for vegg, lengde, gavl in (("glassvegg", L, False), ("bakvegg", L, False), ("pipegavl", B, True), ("soveromsgavl", B, True)):
        til = _ut(vegg, B, L)
        hull = []
        for å in aapninger:
            if å["vegg"] != vegg:
                continue
            u0, b = å["fra"] / 100, å["bredde"] / 100
            z0, h = å["brystning"] / 100, å["hoyde"] / 100
            rund = å["type"] == "rundt"
            m = 0.0 if rund else list_b
            vindu = z0 > 0.05 and not rund
            hull.append((u0 - m, u0 + b + m, z0 - (0.04 if vindu else 0.0), z0 + h + m))
            if rund:
                continue
            # Belistning: to sidebord og ett over. Vinduer får vannbrett under.
            _bord(s, til, u0 - list_b, u0, z0, z0 + h + list_b, 0.04, 0.04)
            _bord(s, til, u0 + b, u0 + b + list_b, z0, z0 + h + list_b, 0.04, 0.04)
            _bord(s, til, u0, u0 + b, z0 + h, z0 + h + list_b, 0.04, 0.04)
            if vindu:
                _bord(s, til, u0 - list_b - 0.03, u0 + b + list_b + 0.03, z0 - 0.04, z0, 0.085, 0.06)
        # Hjørnebord i begge ender av veggen.
        _bord(s, til, -0.035, hjorne_b, -gt, he, 0.035, 0.035)
        _bord(s, til, lengde - hjorne_b, lengde + 0.035, -gt, he, 0.035, 0.035)
        # Liggende bord fra underkant gulv og opp. På gavlene følger de takvinkelen øverst.
        z = -gt
        topp = hr if gavl else he
        while z < topp - 0.02:
            z1 = min(z + synlig, topp)
            a0, a1 = hjorne_b, lengde - hjorne_b
            if gavl and z1 > he:
                halv = max((hr - z1) / tan_a, 0)
                a0, a1 = max(a0, B / 2 - halv), min(a1, B / 2 + halv)
            if z >= he:
                a0, a1 = B / 2 - max((hr - z1) / tan_a, 0), B / 2 + max((hr - z1) / tan_a, 0)
            kutt = sorted((h0, h1) for h0, h1, hz0, hz1 in hull if hz0 < z1 - 1e-6 and hz1 > z + 1e-6)
            u = a0
            for h0, h1 in kutt:
                liggende(til, u, min(h0, a1), z, z1)
                u = max(u, h1)
            liggende(til, u, a1, z, z1)
            z = z1
    s.ferdig("Listverk", coll, mats["kledning_bord"])
    bord.ferdig("Kledning", coll, mats["kledning_bord"])
    skygge.ferdig("Kledning_skygge", coll, mats["kledning_skygge"])


def bygg_hytte(P, aapninger, colls, mats, terreng):
    B, L = P("hytte.bredde"), P("hytte.lengde")
    t, gt = P("hytte.veggtykkelse"), P("hytte.gulvtykkelse")
    he = P("hytte.hoyde_gulv_til_raft")
    a = math.radians(P("hytte.takvinkel"))
    hr = he + B / 2 * math.tan(a)
    ute = colls["20_HYTTE_UTE"]

    # Vegger og gulv som ett legeme, hult innvendig.
    vegger = geo.prisme_xz("Vegger", [(0, -gt), (B, -gt), (B, he), (B / 2, hr), (0, he)],
                           0, L, ute, mats["kledning_svart"])
    kuttere = [geo.boks("kutt_inne", t, B - t, t, L - t, 0, hr + 1, ute)]
    for i, å in enumerate(aapninger):
        u0, b = å["fra"] / 100, å["bredde"] / 100
        z0, h = å["brystning"] / 100, å["hoyde"] / 100
        if å["type"] == "rundt":
            y = t / 2 if å["vegg"] == "pipegavl" else L - t / 2
            kuttere.append(geo.sylinder(f"kutt_{i}", (u0 + b / 2, y, z0 + h / 2), b / 2, "y", t + 0.2, ute))
        else:
            kuttere.append(_vegg_boks(f"kutt_{i}", å["vegg"], u0, u0 + b, z0, z0 + h, t + 0.2, B, L, t, ute, None))
    geo.trekk_fra(vegger, kuttere)

    # Karmer og glass.
    k = 0.06
    for å in aapninger:
        navn, vegg = å["navn"], å["vegg"]
        u0, b = å["fra"] / 100, å["bredde"] / 100
        z0, h = å["brystning"] / 100, å["hoyde"] / 100
        if å["type"] == "rundt":
            y = t / 2 if vegg == "pipegavl" else L - t / 2
            senter = (u0 + b / 2, y, z0 + h / 2)
            geo.sylinder(f"Karm_{navn}", senter, b / 2, "y", 0.10, ute, mats["karm_hvit"])
            geo.sylinder(f"Glass_{navn}", senter, b / 2 - k, "y", 0.12, ute, mats["glass"])
            continue
        v = lambda n, a0, a1, b0, b1, d, m: _vegg_boks(n, vegg, a0, a1, b0, b1, d, B, L, t, ute, m)
        v(f"Glass_{navn}", u0 + k, u0 + b - k, z0 + k, z0 + h - k, 0.02, mats["glass"])
        v(f"Karm_{navn}_bunn", u0, u0 + b, z0, z0 + k, 0.10, mats["karm_hvit"])
        v(f"Karm_{navn}_topp", u0, u0 + b, z0 + h - k, z0 + h, 0.10, mats["karm_hvit"])
        v(f"Karm_{navn}_a", u0, u0 + k, z0, z0 + h, 0.10, mats["karm_hvit"])
        v(f"Karm_{navn}_b", u0 + b - k, u0 + b, z0, z0 + h, 0.10, mats["karm_hvit"])
        if å["type"] in ("dobbel_dor", "tofloyet"):
            v(f"Karm_{navn}_midt", u0 + b / 2 - k / 2, u0 + b / 2 + k / 2, z0, z0 + h, 0.10, mats["karm_hvit"])

    bygg_kledning(P, aapninger, ute, mats)

    # Saltak med møne på langs.
    o, og, tt = P("hytte.takutstikk_langside"), P("hytte.takutstikk_gavl"), P("hytte.taktykkelse")
    e = he - o * math.tan(a)
    geo.prisme_xz("Tak", [(-o, e), (B / 2, hr), (B + o, e), (B + o, e + tt), (B / 2, hr + tt), (-o, e + tt)],
                  -og, L + og, ute, mats["takpapp"])

    # Takrenner langs begge langsider, med nedløp i enden mot soveromsgavlen.
    # Plasseringen av nedløpene er antatt.
    r = geo.Samler()
    for fortegn, x_vegg in ((-1, 0.0), (1, B)):
        xr = x_vegg + fortegn * (o + 0.05)                       # midt i renna
        r.bjelke((xr, -og), (xr, L + og), 0.12, e - 0.10, e)
        yn = L - 0.12
        xn = x_vegg + fortegn * 0.07
        r.bjelke((xr, yn), (xn, yn), 0.07, e - 0.17, e - 0.10)
        r.stolpe((xn, yn), 0.07, float(terreng.z(xn, yn)) + 0.15, e - 0.10)
    r.ferdig("Takrenner", ute, mats["takrenne"])

    # Pipe utvendig på gavlen.
    px0 = P("pipe.fra_hjorne_glassvegg")
    px1 = px0 + P("pipe.bredde")
    pd = P("pipe.dybde")
    bunn = float(terreng.z((px0 + px1) / 2, -pd / 2)) - 0.15
    geo.boks("Pipe", px0, px1, -pd, 0, bunn, hr + tt + P("pipe.over_mone"), ute, mats["pipe_naturstein"])

    # Pilarer under hytta.
    s = geo.Samler()
    for x in (0.2, B / 2, B - 0.2):
        for i in range(4):
            y = 0.2 + i * (L - 0.4) / 3
            s.stolpe((x, y), 0.25, float(terreng.z(x, y)) - 0.15, -gt)
    s.ferdig("Pilarer", ute, mats["pilar"])
    return {"raft": he, "mone": hr, "mone_overkant_tak": hr + tt}


def bygg_dagens(P, aapninger, colls, mats, terreng):
    """Dagens platting langs glassveggen og trappa ved kjøkkendøra."""
    B, L = P("hytte.bredde"), P("hytte.lengde")
    eks = colls["30_EKSISTERENDE"]
    br, lg = P("dagens_platting.bredde"), P("dagens_platting.lengde")
    y0 = P("dagens_platting.start_fra_pipegavl")
    y1 = y0 + lg
    topp = -P("dagens_platting.gulv_til_overkant")
    geo.boks("Dagens_platting", -br, 0, y0, y1, topp - 0.12, topp, eks, mats["terrasse_graanet"])
    hjorner = [(-br, y0), (0, y0), (0, y1), (-br, y1)]
    bunn = min(float(terreng.z(x, y)) for x, y in hjorner) - 0.15
    geo.boks("Dagens_sokkel", -br + 0.05, -0.05, y0 + 0.05, y1 - 0.05, bunn, topp - 0.12, eks, mats["sokkel_mur"])

    dor = next(å for å in aapninger if å["navn"] == "kjokkendor")
    midt = dor["fra"] / 100 + dor["bredde"] / 200
    from .platting import trapp
    s = geo.Samler()
    trapp(s, (B, midt), (1, 0), 1.0, 0.0, terreng)
    s.ferdig("Dagens_trapp_bak", eks, mats["terrasse_graanet"])
    return {"dagens_poly": hjorner, "dagens_topp": topp}


def bygg_bod(P, coll, mats, terreng):
    """Snekkerbua: svart stående kledning, flatt tak, hvitt vindu og røykrør."""
    cx, cy = P("bod.x"), P("bod.y")
    lg, br, h = P("bod.lengde"), P("bod.bredde"), P("bod.hoyde")
    rot = math.radians(P("bod.rotasjon"))
    z0 = float(terreng.z(cx, cy)) + 0.15
    deler = [
        geo.boks("Bod_vegger", -lg / 2, lg / 2, -br / 2, br / 2, -0.3, h, coll, mats["kledning_svart"]),
        geo.boks("Bod_tak", -lg / 2 - 0.25, lg / 2 + 0.25, -br / 2 - 0.25, br / 2 + 0.25, h, h + 0.12, coll, mats["bodtak"]),
        geo.boks("Bod_vindu_karm", -lg / 2 - 0.03, -lg / 2 + 0.03, -0.55, 0.55, 1.05, 1.65, coll, mats["karm_hvit"]),
        geo.boks("Bod_vindu_glass", -lg / 2 - 0.04, -lg / 2 + 0.04, -0.49, 0.49, 1.11, 1.59, coll, mats["glass"]),
        geo.boks("Bod_vindu_post", -lg / 2 - 0.05, -lg / 2 + 0.05, -0.03, 0.03, 1.05, 1.65, coll, mats["karm_hvit"]),
        geo.boks("Bod_roykror", lg / 2 - 0.6, lg / 2 - 0.45, 0.3, 0.45, h, h + 0.7, coll, mats["takpapp"]),
    ]
    for ob in deler:
        ob.location = (cx, cy, z0)
        ob.rotation_euler = (0, 0, rot)
    c, s = math.cos(rot), math.sin(rot)
    hjorner = [(-lg / 2 - 0.3, -br / 2 - 0.3), (lg / 2 + 0.3, -br / 2 - 0.3), (lg / 2 + 0.3, br / 2 + 0.3), (-lg / 2 - 0.3, br / 2 + 0.3)]
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in hjorner]


def bygg_festepunkt(P, coll, mats, terreng):
    """Ring som viser matrikkelens symbol for punktfestet. Symbol, ikke grense."""
    B, L = P("hytte.bredde"), P("hytte.lengde")
    cx, cy = B / 2, L / 2
    r = math.sqrt(P("eiendom.symbol_areal") / math.pi)
    s = geo.Samler()
    n = 120
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p0 = (cx + r * math.cos(a0), cy + r * math.sin(a0))
        p1 = (cx + r * math.cos(a1), cy + r * math.sin(a1))
        z = float(terreng.z((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2))
        s.bjelke(p0, p1, 0.10, z - 0.05, z + 0.06)
    s.ferdig("Festepunkt_symbol", coll, mats["festepunkt"])
    z = float(terreng.z(cx, cy))
    geo.boks("Festepunkt", cx - 0.04, cx + 0.04, cy - 0.04, cy + 0.04, z, P("hytte.hoyde_gulv_til_raft") + 2.0, coll, mats["festepunkt"])
    return r
