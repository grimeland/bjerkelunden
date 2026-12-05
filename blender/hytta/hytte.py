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

    # Saltak med møne på langs.
    o, og, tt = P("hytte.takutstikk_langside"), P("hytte.takutstikk_gavl"), P("hytte.taktykkelse")
    e = he - o * math.tan(a)
    geo.prisme_xz("Tak", [(-o, e), (B / 2, hr), (B + o, e), (B + o, e + tt), (B / 2, hr + tt), (-o, e + tt)],
                  -og, L + og, ute, mats["takpapp"])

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
    y1 = L - P("dagens_platting.fra_soveromsgavl")
    y0 = y1 - lg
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
