"""Innsiden av hytta (fase 9): gulv, veggplater, himling, skillevegger, hems, bjelker og faste elementer.

Alle mål leses fra params/rom.toml og maal.toml. Alt har ekte godstykkelse.
Koordinater som ellers: x fra utvendig glassvegg, y fra utvendig pipegavl, z fra overkant stuegulv.
"""
import math

from . import geo


def _kutt_aapninger(vegg, aapninger, B, L, t, coll):
    """Kuttere for alle vinduer og dører i én yttervegg, brukt til å hulle veggplatene."""
    from .hytte import _vegg_boks
    ut = []
    for i, å in enumerate(aapninger):
        if å["vegg"] != vegg:
            continue
        u0, b = å["fra"] / 100, å["bredde"] / 100
        z0, h = å["brystning"] / 100, å["hoyde"] / 100
        if å["type"] == "rundt":
            y = t / 2 if vegg == "pipegavl" else L - t / 2
            ut.append(geo.sylinder(f"kutt_inne_{i}", (u0 + b / 2, y, z0 + h / 2), b / 2, "y", t + 0.3, coll))
        else:
            ut.append(_vegg_boks(f"kutt_inne_{i}", vegg, u0, u0 + b, z0, z0 + h, t + 0.3, B, L, t, coll, None))
    return ut


def bygg_inne(P, aapninger, colls, mats):
    B, L, t = P("hytte.bredde"), P("hytte.lengde"), P("hytte.veggtykkelse")
    he = P("hytte.hoyde_gulv_til_raft")
    a = math.radians(P("hytte.takvinkel"))
    hr = he + B / 2 * math.tan(a)
    inne = colls["21_HYTTE_INNE"]
    pt = P("plan.veggplate_tykkelse")
    tak_z = lambda x: he + (B / 2 - abs(x - B / 2)) * math.tan(a)   # underkant tak over punkt x

    # Innvendige mål.
    x0, x1 = t + 0.003, B - t - 0.003      # innvendig, med 3 mm luft mot veggkroppen (mot z-fighting i snitt)
    e = 0.003
    ys = P("plan.skillevegg_fra_pipegavl")  # stuesiden av skilleveggen
    st = P("plan.skillevegg_tykkelse")
    y_bak = ys + st                         # soverom/bad starter her
    y1 = L - t
    xb = x1 - P("plan.bad_bredde")         # vegg mellom soverom og bad (soveromssiden)
    db, dh = P("plan.dor_bredde"), P("plan.dor_hoyde")

    # Gulv og veggplater.
    gb = P("plan.gulvbord_tykkelse")
    geo.boks("Gulv", x0, x1, t + e, y1, e, gb, inne, mats["furugulv"])
    plater = [
        ("Veggplate_glassvegg", "glassvegg", (x0, x0 + pt, t, y1), "gjenbruk_mork"),
        ("Veggplate_bakvegg", "bakvegg", (x1 - pt, x1, t, y1), "finer_hvit"),
        ("Veggplate_pipegavl", "pipegavl", (x0, x1, t + e, t + e + pt), "finer_hvit"),
        ("Veggplate_soveromsgavl", "soveromsgavl", (x0, x1, y1 - e - pt, y1 - e), "panel_hvit"),
    ]
    for navn, vegg, (ax0, ax1, ay0, ay1), mat in plater:
        if vegg in ("glassvegg", "bakvegg"):
            ob = geo.prisme_xz(navn, [(ax0, gb), (ax1, gb), (ax1, tak_z(ax1) - 0.03), (ax0, tak_z(ax0) - 0.03)], ay0, ay1, inne, mats[mat])
        else:
            ob = geo.prisme_xz(navn, [(ax0, gb), (ax1, gb), (ax1, tak_z(ax1) - 0.03), (B / 2, hr - 0.03), (ax0, tak_z(ax0) - 0.03)],
                               ay0, ay1, inne, mats[mat])
        geo.trekk_fra(ob, _kutt_aapninger(vegg, aapninger, B, L, t, inne))

    # Himling: hvitt paneltak som følger takflaten, 2 cm tykt.
    geo.prisme_xz("Himling", [(x0, tak_z(x0) - 0.025), (B / 2, hr - 0.025), (x1, tak_z(x1) - 0.025),
                              (x1, tak_z(x1) - e), (B / 2, hr - e), (x0, tak_z(x0) - e)], t + e, y1 - e, inne, mats["himling_hvit"])

    # Hems over soverom og bad, med utstikk inn i stua.
    hz = P("hems.gulv_over_stuegulv")
    ht = P("hems.gulvtykkelse")
    # Hemskanten står i flukt med stuesiden av skilleveggen: 90 grader fra hems og rett ned veggen.
    # Ingen front eller rekkverk foran hemsen (Erlend 06.12.2026).
    y_hems = ys
    geo.boks("Hemsgulv", x0, x1, y_hems + 0.02, y1 - e, hz - ht, hz, inne, mats["furugulv"])
    geo.boks("Hemskant", x0, x1, y_hems, y_hems + 0.02, hz - ht, hz, inne, mats["bjelke_tre"])

    # Skillevegg stue / soverom+bad, opp til hemsgulvet. Dør til soverommet mot glassveggen,
    # dør til badet mot bakveggen.
    # Stuesiden er finer, soveromssiden hvitmalt stående panel (foto 06.12.2026).
    skille = geo.boks("Skillevegg", x0, x1, ys, y_bak - 0.015, gb, hz - ht, inne, mats["finer_hvit"])
    panel = geo.boks("Skillevegg_panel", x0, xb, y_bak - 0.015, y_bak, gb, hz - ht, inne, mats["panel_hvit"])
    skille_bad = geo.boks("Skillevegg_badside", xb, x1, y_bak - 0.015, y_bak, gb, hz - ht, inne, mats["finer_hvit"])
    kutt_sov = geo.boks("kutt_dor_soverom", x0 + 0.25, x0 + 0.25 + db + 0.1, ys - 0.1, y_bak + 0.1, gb, dh, inne)
    kutt_bad = geo.boks("kutt_dor_bad", x1 - 0.25 - db, x1 - 0.25, ys - 0.1, y_bak + 0.1, gb, dh, inne)
    geo.trekk_fra(skille, [kutt_sov, kutt_bad])
    geo.trekk_fra(panel, [geo.boks("kutt_dor_soverom2", x0 + 0.25, x0 + 0.25 + db + 0.1, ys - 0.1, y_bak + 0.1, gb, dh, inne)])
    geo.trekk_fra(skille_bad, [geo.boks("kutt_dor_bad2", x1 - 0.25 - db, x1 - 0.25, ys - 0.1, y_bak + 0.1, gb, dh, inne)])
    # Soveromsdøra er en åpning uten dørblad. Badet har dør, vist åpen inn i rommet.
    geo.boks("Dor_bad", x1 - 0.25 - 0.04, x1 - 0.25, y_bak, y_bak + db, gb, dh, inne, mats["dor_hvit"])
    # Vegg mellom soverom og bad.
    geo.boks("Vegg_soverom_bad", xb, xb + st, y_bak, y1, gb, hz - ht, inne, mats["finer_hvit"])

    # Tre enkle bjelker på tvers i stua, høykant (foto fra soverommet 06.12.2026).
    n = int(P("bjelker.antall"))
    bb, bh = P("bjelker.bredde"), P("bjelker.hoyde")
    bz = P("bjelker.underkant_over_gulv")
    s = geo.Samler()
    for i in range(n):
        yc = t + (y_hems - t) * (i + 1) / (n + 1)
        s.bjelke((x0, yc), (x1, yc), bb, bz, bz + bh)
    s.ferdig("Bjelker", inne, mats["bjelke_tre"])

    # Stige til hemsen: midt mellom soveromsåpningen og baddøra, lent mot hemskanten (Erlend 06.12.2026).
    sx = ((x0 + 0.35 + db) + (x1 - 0.25 - db)) / 2 - 0.20     # venstre vange; stigen er 40 cm bred
    topp = min(hz + 0.5, tak_z(sx) - 0.10)
    fot_y, topp_y = y_hems - 0.50, y_hems - 0.03
    s = geo.Samler()
    seg = 10
    for dx in (0, 0.40):
        for k in range(seg):
            za, zb = gb + (topp - gb) * k / seg, gb + (topp - gb) * (k + 1) / seg
            ya = fot_y + (topp_y - fot_y) * (k + 0.5) / seg
            s.bjelke((sx + dx, ya - 0.025), (sx + dx, ya + 0.025), 0.04, za, zb)
    for k in range(1, 8):
        z = gb + k * (hz - gb) / 8
        yk = fot_y + (topp_y - fot_y) * (z - gb) / (topp - gb)
        s.bjelke((sx + 0.02, yk), (sx + 0.38, yk), 0.035, z, z + 0.03)
    s.ferdig("Hemsstige", inne, mats["bjelke_tre"])

    # Peis mot pipegavlen, med grå pipevegg bak. Pipa står utvendig; peisen står rett innenfor.
    pc = P("pipe.fra_hjorne_glassvegg") + P("pipe.bredde") / 2
    pb, pd, ph = P("peis.bredde"), P("peis.dybde"), P("peis.hoyde")
    pv = P("peis.pipevegg_bredde")
    geo.boks("Pipevegg", pc - pv / 2, pc + pv / 2, t + pt, t + pt + 0.03, gb, tak_z(pc) - 0.02, inne, mats["pipevegg_graa"])
    peis = geo.boks("Peis", pc - pb / 2, pc + pb / 2, t + pt + 0.03, t + pt + 0.03 + pd, gb, ph, inne, mats["peis_hvit"])
    geo.trekk_fra(peis, [geo.boks("kutt_peisrom", pc - pb / 2 + 0.12, pc + pb / 2 - 0.12, t + pt + 0.2, t + pt + 0.03 + pd + 0.05, 0.25, ph - 0.25, inne)])

    # Sittebenk under det høye vinduet på pipegavlen (glassveggsiden).
    bl, bd, bhh = P("benk.lengde"), P("benk.dybde"), P("benk.hoyde")
    geo.boks("Sittebenk", x0 + pt + 0.05, x0 + pt + 0.05 + bl, t + pt, t + pt + bd, gb, bhh, inne, mats["mobel_tre"])
    geo.boks("Sittebenk_pute", x0 + pt + 0.07, x0 + pt + 0.03 + bl, t + pt + 0.02, t + pt + bd - 0.02, bhh, bhh + 0.08, inne, mats["mobel_pute"])

    # L-kjøkken: langs bakveggen fram til kjøkkendøra, og langs pipegavlen fra bakveggen.
    kd, kh = P("kjokken.benk_dybde"), P("kjokken.benk_hoyde")
    od, ou, oh = P("kjokken.overskap_dybde"), P("kjokken.overskap_underkant"), P("kjokken.overskap_hoyde")
    dor = next(å for å in aapninger if å["navn"] == "kjokkendor")
    y_dor = dor["fra"] / 100 - 0.05
    ky0 = P("kjokken.langs_bakvegg_fra")
    kx_til = P("kjokken.langs_pipegavl_til")
    bp = 0.04   # benkeplate
    # Benk langs bakveggen.
    geo.boks("Kjokken_bakvegg", x1 - pt - kd, x1 - pt - 0.02, ky0, y_dor, gb, kh - bp, inne, mats["kjokken_front"])
    geo.boks("Benkeplate_bakvegg", x1 - pt - kd - 0.02, x1 - pt, ky0 - 0.02, y_dor, kh - bp, kh, inne, mats["benkeplate_tre"])
    # Overskap bare utenom kjøkkenvinduet.
    kv = next(å for å in aapninger if å["navn"] == "kjokkenvindu")
    kv0, kv1 = kv["fra"] / 100 - 0.05, (kv["fra"] + kv["bredde"]) / 100 + 0.05
    # I hjørnet mot pipegavlen: to korte, små hyller på veggen, ikke overskap (Erlend 06.12.2026).
    hl, hd = P("kjokken.hylle_lengde"), P("kjokken.hylle_dybde")
    for hz_ in (P("kjokken.hylle_nedre"), P("kjokken.hylle_ovre")):
        geo.boks(f"Hylle_{int(hz_ * 100)}", x1 - pt - hd, x1 - pt, t + pt, t + pt + hl, hz_, hz_ + 0.03, inne, mats["benkeplate_tre"])
    if y_dor - 0.6 > kv1 + 0.3:
        geo.boks("Overskap_bakvegg_b", x1 - pt - od, x1 - pt, kv1, y_dor - 0.6, ou, ou + oh, inne, mats["kjokken_front"])
    # Benk langs pipegavlen, fra hjørnet mot bakveggen.
    geo.boks("Kjokken_pipegavl", kx_til, x1 - pt - kd, t + pt + 0.02, t + pt + kd, gb, kh - bp, inne, mats["kjokken_front"])
    geo.boks("Benkeplate_pipegavl", kx_til, x1 - pt - kd - 0.02, t + pt, t + pt + kd + 0.02, kh - bp, kh, inne, mats["benkeplate_tre"])
    # Komfyr/vask markeres ikke. Overskap langs gavlen bare under det runde vinduet hvis plass.
    # Ikke noe høyskap ved kjøkkendøra (Erlend 06.12.2026).

    # Spisebord: hvit finerplate på to bukker, med lengderetning på tvers av hytta (Erlend 05.12.2026).
    sl, sb, sh = P("spisebord.lengde"), P("spisebord.bredde"), P("spisebord.hoyde")
    cx, cy = (x0 + x1) / 2 - 0.1, (t + y_hems) / 2 + 0.3
    geo.boks("Spisebord", cx - sl / 2, cx + sl / 2, cy - sb / 2, cy + sb / 2, sh - 0.02, sh, inne, mats["finer_hvit"])
    # Spinkle hvite A-bukker: 2 cm bein som spriker, toppstokk og tverrsprosse (foto 06.12.2026).
    s = geo.Samler()
    for bx in (cx - sl / 2 + 0.3, cx + sl / 2 - 0.3):
        s.bjelke((bx - 0.015, cy), (bx + 0.015, cy), 0.05, sh - 0.05, sh - 0.02)       # toppstokk
        for dy in (-1, 1):
            # Skrått bein som stolpe i trinn: fra toppen ut til 30 cm ved gulvet.
            trinn = 6
            for k in range(trinn):
                z0_ = gb + (sh - 0.05 - gb) * k / trinn
                z1_ = gb + (sh - 0.05 - gb) * (k + 1) / trinn
                yk = cy + dy * (0.30 - 0.28 * (k + 0.5) / trinn)
                s.bjelke((bx - 0.01, yk), (bx + 0.01, yk), 0.02, z0_, z1_)
        s.bjelke((bx - 0.01, cy - 0.17), (bx - 0.01, cy + 0.17), 0.02, 0.35, 0.37)     # tverrsprosse
    s.ferdig("Bordbukker", inne, mats["dor_hvit"])
    s = geo.Samler()
    for k in range(3):                                      # tre stoler på hver langside
        xx = cx - sl / 2 + sl * (k + 0.5) / 3
        for side in (-1, 1):
            yy = cy + side * (sb / 2 + 0.30)
            s.bjelke((xx, yy - 0.2), (xx, yy + 0.2), 0.40, 0.42, 0.46)                           # sete
            s.bjelke((xx, yy + side * 0.18), (xx, yy + side * 0.21), 0.40, 0.46, 0.90)             # rygg
    s.ferdig("Stoler", inne, mats["mobel_tre"])

    # Stor Akari-lampe (papirlampe) over bordet. Lyset settes i bygg.py og i nettvisningen.
    ld = P("lampe.diameter")
    lz = P("lampe.underkant_over_gulv")
    lampe_senter = (cx, cy, lz + ld / 2)
    geo.ellipsoide("Akari", lampe_senter, (ld / 2, ld / 2, ld * 0.42), 0.0, inne, mats["papir_lampe"])
    geo.boks("Lampesnor", cx - 0.005, cx + 0.005, cy - 0.005, cy + 0.005, lz + ld * 0.84, tak_z(cx) - 0.02, inne, mats["takrenne"])

    # Soverom: plassbygd seng mot soveromsgavlen, inntil glassveggen.
    sbr, sle, shh = P("seng.bredde"), P("seng.lengde"), P("seng.hoyde")
    # Senga står inntil veggen mot badet, så glassdøra mot plattingen er fri.
    sx0 = xb - sbr
    geo.boks("Seng", sx0, xb, y1 - pt - sle, y1 - pt, gb, shh, inne, mats["mobel_tre"])
    geo.boks("Madrass", sx0 + 0.05, xb - 0.05, y1 - pt - sle + 0.05, y1 - pt - 0.05, shh, shh + 0.18, inne, mats["madrass_hvit"])
    geo.boks("Dyne", sx0 + 0.08, xb - 0.08, y1 - pt - sle + 0.6, y1 - pt - 0.1, shh + 0.18, shh + 0.30, inne, mats["mobel_pute"])

    # Bad: dusj i hjørnet mot gavlen, servant ved skilleveggen, toalett mellom. Bare volumer.
    bx0, bx1 = xb + st, x1 - pt
    geo.boks("Dusj", bx1 - 0.85, bx1, y1 - pt - 0.85, y1 - pt, gb, gb + 0.04, inne, mats["sanitaer_hvit"])
    geo.boks("Dusjvegg", bx1 - 0.85, bx1 - 0.85 + 0.01, y1 - pt - 0.85, y1 - pt, gb, 1.95, inne, mats["glass"])
    geo.boks("Servant", bx0 + 0.02, bx0 + 0.42, y_bak + 0.05, y_bak + 0.45, 0.80, 0.86, inne, mats["sanitaer_hvit"])
    geo.boks("Servantskap", bx0 + 0.05, bx0 + 0.39, y_bak + 0.08, y_bak + 0.43, gb, 0.80, inne, mats["kjokken_front"])
    geo.boks("Toalett", bx1 - 0.40, bx1 - 0.02, y_bak + 0.9, y_bak + 1.55, gb, 0.42, inne, mats["sanitaer_hvit"])

    # Hemsmadrass.
    geo.boks("Hemsmadrass", x0 + 0.2, x0 + 1.6, y1 - pt - 2.0, y1 - pt, hz, hz + 0.15, inne, mats["madrass_hvit"])
    return {"skillevegg_y": ys, "hems_y": y_hems, "bad_x": xb, "lampe": lampe_senter}
