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


def _stykke(s, til, nede, oppe, z0, z1, ut_nede, ut_oppe):
    """Ett stykke bord. 'nede' og 'oppe' er (fra, til) langs veggen i under- og overkant,
    så endene kan følge takvinkelen på gavlene."""
    if max(nede[1] - nede[0], oppe[1] - oppe[0]) < 0.01 or z1 - z0 < 0.002:
        return
    bm = s.bm
    p = [bm.verts.new(til(u, o, z)) for u_n, u_o in ((nede[0], oppe[0]), (nede[1], oppe[1]))
         for u, o, z in ((u_n, -0.01, z0), (u_n, ut_nede, z0), (u_o, ut_oppe, z1), (u_o, -0.01, z1))]
    for a, b, c, d in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new((p[a], p[b], p[c], p[d]))
    s.antall += 1


def _bord(s, til, u0, u1, z0, z1, ut_nede, ut_oppe):
    """Ett rett bord på veggen."""
    if u1 - u0 >= 0.02 and z1 - z0 >= 0.01:
        _stykke(s, til, (u0, u1), (u0, u1), z0, z1, ut_nede, ut_oppe)


def _ring(s, til, uc, zc, r_inn, r_ut, ut, n=40):
    """Rund list rundt et rundt vindu."""
    bm = s.bm
    lag = []
    for i in range(n):
        v = 2 * math.pi * i / n
        c, d = math.cos(v), math.sin(v)
        lag.append([bm.verts.new(til(uc + r * c, o, zc + r * d))
                    for r, o in ((r_inn, -0.01), (r_inn, ut), (r_ut, ut), (r_ut, -0.01))])
    for i in range(n):
        p, q = lag[i], lag[(i + 1) % n]
        for k in range(4):
            bm.faces.new((p[k], p[(k + 1) % 4], q[(k + 1) % 4], q[k]))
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
    rund_list = P("kledning.rund_list")
    s, bord, skygge = geo.Samler(), geo.Samler(), geo.Samler()
    kant = 0.022                                    # mørk stripe øverst på hvert bord

    for vegg, lengde, gavl in (("glassvegg", L, False), ("bakvegg", L, False), ("pipegavl", B, True), ("soveromsgavl", B, True)):
        til = _ut(vegg, B, L)
        hull, runde = [], []
        for å in aapninger:
            if å["vegg"] != vegg:
                continue
            u0, b = å["fra"] / 100, å["bredde"] / 100
            z0, h = å["brystning"] / 100, å["hoyde"] / 100
            if å["type"] == "rundt":
                uc, zc, r = u0 + b / 2, z0 + h / 2, b / 2
                runde.append((uc, zc, r + rund_list - 0.01))
                _ring(s, til, uc, zc, r - 0.005, r + rund_list, 0.04)
                continue
            vindu = z0 > 0.05
            hull.append((u0 - list_b, u0 + b + list_b, z0 - (0.04 if vindu else 0.0), z0 + h + list_b))
            # Belistning: to sidebord og ett over. Vinduer får vannbrett under.
            _bord(s, til, u0 - list_b, u0, z0, z0 + h + list_b, 0.04, 0.04)
            _bord(s, til, u0 + b, u0 + b + list_b, z0, z0 + h + list_b, 0.04, 0.04)
            _bord(s, til, u0, u0 + b, z0 + h, z0 + h + list_b, 0.04, 0.04)
            if vindu:
                _bord(s, til, u0 - list_b - 0.03, u0 + b + list_b + 0.03, z0 - 0.04, z0, 0.085, 0.06)
        # Hjørnebord i begge ender av veggen.
        _bord(s, til, -0.035, hjorne_b, -gt, he, 0.035, 0.035)
        _bord(s, til, lengde - hjorne_b, lengde + 0.035, -gt, he, 0.035, 0.035)

        def grenser(zz):
            """Hvor langt bordene rekker i hver ende i høyden zz. Over raftet følger de taket."""
            if gavl and zz > he + 1e-9:
                halv = max((hr - zz) / tan_a, 0.0)
                return B / 2 - halv, B / 2 + halv
            return hjorne_b, lengde - hjorne_b

        # Liggende bord fra underkant gulv og opp. Hvert bord deles i skiver der det trengs:
        # ved raftet, og tett i tett forbi runde vinduer, så kanten mot vinduet blir rund.
        z = -gt
        topp = hr if gavl else he
        while z < topp - 0.02:
            z1 = min(z + synlig, topp)
            snitt = {z, z1, max(z, z1 - kant)}
            if z < he < z1:
                snitt.add(he)
            for uc, zc, r in runde:
                if zc - r < z1 and zc + r > z:
                    k = z
                    while k < z1:
                        snitt.add(k)
                        k += 0.012
            snitt = sorted(snitt)
            faste = sorted((h0, h1) for h0, h1, hz0, hz1 in hull if hz0 < z1 - 1e-6 and hz1 > z + 1e-6)
            for za, zb in zip(snitt[:-1], snitt[1:]):
                if zb - za < 0.002:
                    continue
                zm = (za + zb) / 2
                (n0, n1), (o0, o1) = grenser(za + 1e-6), grenser(zb)
                kutt = list(faste)
                for uc, zc, r in runde:
                    if abs(zm - zc) < r:
                        halv = math.sqrt(r * r - (zm - zc) ** 2)
                        kutt.append((uc - halv, uc + halv))
                deler, u = [], min(n0, o0)
                for h0, h1 in sorted(kutt):
                    deler.append((u, h0))
                    u = max(u, h1)
                deler.append((u, max(n1, o1)))
                i_kant = zm > z1 - kant and z1 - kant > z
                f = lambda zz: 0.028 - 0.016 * (zz - z) / max(z1 - kant - z, 1e-6)
                for d0, d1 in deler:
                    nede = (max(d0, n0), min(d1, n1))
                    oppe = (max(d0, o0), min(d1, o1))
                    if nede[1] <= nede[0] and oppe[1] <= oppe[0]:
                        continue
                    nede = nede if nede[1] > nede[0] else (oppe[0], oppe[0]) if d0 >= o0 else (oppe[1], oppe[1])
                    oppe = oppe if oppe[1] > oppe[0] else ((nede[0] + nede[1]) / 2,) * 2
                    if i_kant:
                        _stykke(skygge, til, nede, oppe, za, zb, 0.008, 0.008)
                    else:
                        _stykke(bord, til, nede, oppe, za, zb, f(za), f(zb))
            z = z1
    s.ferdig("Listverk", coll, mats["kledning_svart"])   # svart listverk og hjørnebord, bare karmen er hvit (Erlend 06.12.2026)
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
        # Delene møtes kant i kant, ikke oppå hverandre: flater i samme plan gir svarte flekker.
        v(f"Karm_{navn}_bunn", u0 + k, u0 + b - k, z0, z0 + k, 0.10, mats["karm_hvit"])
        v(f"Karm_{navn}_topp", u0 + k, u0 + b - k, z0 + h - k, z0 + h, 0.10, mats["karm_hvit"])
        v(f"Karm_{navn}_a", u0, u0 + k, z0, z0 + h, 0.10, mats["karm_hvit"])
        v(f"Karm_{navn}_b", u0 + b - k, u0 + b, z0, z0 + h, 0.10, mats["karm_hvit"])
        if å["type"] in ("dobbel_dor", "tofloyet"):
            v(f"Karm_{navn}_midt", u0 + b / 2 - k / 2, u0 + b / 2 + k / 2, z0 + k, z0 + h - k, 0.10, mats["karm_hvit"])

    bygg_kledning(P, aapninger, ute, mats)

    # Saltak med møne på langs.
    o, og, tt = P("hytte.takutstikk_langside"), P("hytte.takutstikk_gavl"), P("hytte.taktykkelse")
    e = he - o * math.tan(a)
    geo.prisme_xz("Tak", [(-o, e), (B / 2, hr), (B + o, e), (B + o, e + tt), (B / 2, hr + tt), (-o, e + tt)],
                  -og, L + og, ute, mats["takpapp"])

    # Mørke trebord langs takkanten: vindskier på gavlene og dekkbord langs raftet.
    # Erlend 05.12.2026: grå takflate, mørke bord rundt kanten. Bordene er anslått 2,5 x 20 cm.
    bt, bh = 0.025, 0.20
    vindski = [(-o, e + tt - bh), (B / 2, hr + tt - bh), (B + o, e + tt - bh),
               (B + o, e + tt + 0.01), (B / 2, hr + tt + 0.01), (-o, e + tt + 0.01)]
    geo.prisme_xz("Vindski_pipegavl", vindski, -og - bt, -og, ute, mats["vindski"])
    geo.prisme_xz("Vindski_soveromsgavl", vindski, L + og, L + og + bt, ute, mats["vindski"])
    geo.boks("Takkant_glassvegg", -o - bt, -o, -og - bt, L + og + bt, e + tt - bh, e + tt + 0.01, ute, mats["vindski"])
    geo.boks("Takkant_bakvegg", B + o, B + o + bt, -og - bt, L + og + bt, e + tt - bh, e + tt + 0.01, ute, mats["vindski"])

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

    # Under hytta: murt sokkel (lecablokker) med grå spilepaneler foran, etter foto 05.12.2026.
    # Sokkelen er trukket 8 cm inn fra veggliv; panelene står i veggliv og dekker mellomrommet.
    bunn = min(float(terreng.z(x, y)) for x, y in ((0, 0), (B, 0), (0, L), (B, L))) - 0.15
    geo.boks("Sokkel", 0.08, B - 0.08, 0.08, L - 0.08, bunn, -gt, ute, mats["sokkel_mur"])
    s = geo.Samler()
    for x in (0.2, B / 2, B - 0.2):
        for i in range(4):
            y = 0.2 + i * (L - 0.4) / 3
            s.stolpe((x, y), 0.25, float(terreng.z(x, y)) - 0.15, -gt)
    s.ferdig("Pilarer", ute, mats["pilar"])
    # Spilepaneler: tynne plater i veggliv, bare der terrenget ligger lavt nok til at de synes.
    sp = geo.Samler()
    for navn, x0, x1, y0, y1 in (("glassvegg", -0.03, 0.0, 0, L), ("bakvegg", B, B + 0.03, 0, L),
                                 ("pipegavl", 0, B, -0.03, 0.0), ("soveromsgavl", 0, B, L, L + 0.03)):
        z_terreng = max(float(terreng.z(x, y)) for x, y in ((x0, y0), (x1, y1), ((x0 + x1) / 2, (y0 + y1) / 2)))
        if -gt - z_terreng > 0.25:
            sp.bjelke(((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1), x1 - x0, z_terreng + 0.03, -gt) if y1 - y0 > x1 - x0 else sp.bjelke((x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2), y1 - y0, z_terreng + 0.03, -gt)
    sp.ferdig("Spilepaneler", ute, mats["spiler_graa"])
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

    # Trinnsteinen: oval stein på berget ved ytterhjørnet, brukt som trinn ned fra plattingen.
    # Den ligger delvis nedsenket, så bare 'hoyde' er synlig over berget.
    sx, sy = P("trinnstein.x"), P("trinnstein.y")
    sl, sb, sh = P("trinnstein.lengde"), P("trinnstein.bredde"), P("trinnstein.hoyde")
    z_berg = float(terreng.z(sx, sy))
    c = sh * 0.75                                   # halvakse i høyden; en firedel ligger under berget
    geo.ellipsoide("Trinnstein", (sx, sy, z_berg + sh - c), (sl / 2, sb / 2, c),
                   math.radians(P("trinnstein.rotasjon")), eks, mats["stein"])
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
