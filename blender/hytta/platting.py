"""Platting og veranda: feltene fra tegningen, varianter, rekkverk og trapper."""
import math

import numpy as np

from . import geo
from . import mobler
from .params import nivaa

OPPTRINN_MAKS = 0.185
INNTRINN = 0.27
REKKVERK_GRENSE = 0.5   # nivåforskjell som krever rekkverk
REKKVERK_HOYDE = 1.0


def felt_polygoner(P):
    """De tre feltene i variant A, i modellens koordinater (meter)."""
    B, L = P("hytte.bredde"), P("hytte.lengde")
    fv, fh = P("platting_a.felt_venstre"), P("platting_a.felt_hoyre")
    fp = P("platting_a.foran_pipegavl")
    rn, ro = P("platting_a.venstre_rett_nede"), P("platting_a.venstre_rett_oppe")
    db = P("dagens_platting.bredde")
    y0, y1 = -fp, L
    return {
        "venstre": [(-fv, y0), (0, y0), (0, y1), (-db, y1), (-db, y1 - ro), (-fv, y0 + rn)],
        "foran": [(0, y0), (B, y0), (B, 0), (0, 0)],
        "bak": [(B, y0), (B + fh, y0), (B + fh, y1), (B, y1)],
    }


def avrund(poly, hjorner, radius, ledd=14):
    """Bytter ut rette hjørner med en bue. hjorner = indekser i polygonet."""
    ut = []
    n = len(poly)
    for i, p in enumerate(poly):
        if i not in hjorner:
            ut.append(p)
            continue
        a, c = poly[i - 1], poly[(i + 1) % n]
        la, lc = math.dist(a, p), math.dist(c, p)
        r = min(radius, la, lc)
        t1 = (p[0] + (a[0] - p[0]) / la * r, p[1] + (a[1] - p[1]) / la * r)
        t2 = (p[0] + (c[0] - p[0]) / lc * r, p[1] + (c[1] - p[1]) / lc * r)
        m = (t1[0] + t2[0] - p[0], t1[1] + t2[1] - p[1])
        v1 = math.atan2(t1[1] - m[1], t1[0] - m[0])
        v2 = math.atan2(t2[1] - m[1], t2[0] - m[0])
        d = (v2 - v1 + math.pi) % (2 * math.pi) - math.pi
        for k in range(ledd + 1):
            v = v1 + d * k / ledd
            ut.append((m[0] + r * math.cos(v), m[1] + r * math.sin(v)))
    return ut


def buet_felt(P, b, ledd=24):
    """Feltet foran glassveggen med S-buet ytterkant, etter skisse.

    Veggen ligger langs Y. Den brede delen ligger ved pipegavlen.
    """
    y0 = -P("platting_a.foran_pipegavl")
    lengde, bred, smal = b["lengde"] / 100, b["dybde_bred"] / 100, b["dybde_smal"] / 100
    u0, u1 = b["rett_bred"] / 100, lengde - b["rett_smal"] / 100     # buen går mellom disse
    h = (u1 - u0) * 0.66                                              # hvor myk buen er
    p0, p1, p2, p3 = (u1, smal), (u1 - h, smal), (u0 + h, bred), (u0, bred)
    poly = [(-bred, y0), (0, y0), (0, y0 + lengde), (-smal, y0 + lengde)]
    for k in range(ledd + 1):
        t = k / ledd
        a, c, d, e = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
        u = a * p0[0] + c * p1[0] + d * p2[0] + e * p3[0]
        v = a * p0[1] + c * p1[1] + d * p2[1] + e * p3[1]
        poly.append((-v, y0 + u))
    if b.get("avrunding_hjorne"):
        poly = avrund(poly, (0,), b["avrunding_hjorne"] / 100)
    return poly, bred


def trapp(s, start, retning, bredde, z_topp, terreng, z_til=None, inntrinn=INNTRINN):
    """Trinn fra z_topp og ned. Ned til terreng hvis z_til ikke er gitt.

    Returnerer (fotavtrykk, antall opptrinn).
    """
    dx, dy = retning
    if z_til is None:
        n = 1
        while True:
            ende = (start[0] + dx * (n - 1) * inntrinn, start[1] + dy * (n - 1) * inntrinn)
            z_bunn = float(terreng.z(*ende))
            if (z_topp - z_bunn) / n <= OPPTRINN_MAKS or n > 40:
                break
            n += 1
        bunn_boks = z_bunn - 0.15
    else:
        z_bunn = z_til
        n = max(1, math.ceil((z_topp - z_bunn) / OPPTRINN_MAKS - 1e-9))
        bunn_boks = z_til
    opptrinn = (z_topp - z_bunn) / n
    for i in range(1, n):
        p0 = (start[0] + dx * (i - 1) * inntrinn, start[1] + dy * (i - 1) * inntrinn)
        p1 = (start[0] + dx * i * inntrinn, start[1] + dy * i * inntrinn)
        s.bjelke(p0, p1, bredde, bunn_boks, z_topp - i * opptrinn)
    lengde = (n - 1) * inntrinn
    nx, ny = -dy * bredde / 2, dx * bredde / 2
    ende = (start[0] + dx * lengde, start[1] + dy * lengde)
    fot = [(start[0] - nx, start[1] - ny), (ende[0] - nx, ende[1] - ny),
           (ende[0] + nx, ende[1] + ny), (start[0] + nx, start[1] + ny)]
    if geo.areal(fot) < 0:
        fot = fot[::-1]
    return (fot if n > 1 else None), n


def amfi_hjorne(s, B, ut, L, bredde, z_topp, terreng, inn):
    """Amfitrapp rundt det ytre hjørnet av feltet bak, mot snekkerbua.

    Trinnene går ut fra ytterkanten (langs Y, 'bredde' lang) og fra enden ved soveromsgavlen
    (langs X, hele feltets dybde), og møtes i et trappehjørne. Alle trinn har samme høyde
    hele veien rundt, regnet fra det laveste terrenget langs foten av trappa.
    Returnerer (fotavtrykk, antall opptrinn).
    """
    x0, x1, y0, y1 = B, B + ut, L - bredde, L
    n = 1
    while True:
        d = (n - 1) * inn
        fot = [(x1 + d, y0 + (y1 - y0) * k / 8) for k in range(9)]
        fot += [(x0 + (x1 - x0) * k / 8, y1 + d) for k in range(9)] + [(x1 + d, y1 + d)]
        z_bunn = min(float(terreng.z(*p)) for p in fot)
        if (z_topp - z_bunn) / n <= OPPTRINN_MAKS or n > 40:
            break
        n += 1
    opptrinn = (z_topp - z_bunn) / n
    bunn = z_bunn - 0.3
    for i in range(1, n):
        z = z_topp - i * opptrinn
        a, b = (i - 1) * inn, i * inn
        s.bjelke((x1 + a, (y0 + y1) / 2), (x1 + b, (y0 + y1) / 2), y1 - y0, bunn, z)     # ut fra ytterkanten
        s.bjelke(((x0 + x1) / 2, y1 + a), ((x0 + x1) / 2, y1 + b), x1 - x0, bunn, z)     # ut fra enden
        s.bjelke((x1, y1 + b / 2), (x1 + b, y1 + b / 2), b, bunn, z)                     # hjørnet
    d = (n - 1) * inn
    fotspor = [] if n == 1 else [
        [(x1, y0), (x1 + d, y0), (x1 + d, y1), (x1, y1)],
        [(x0, y1), (x1, y1), (x1, y1 + d), (x0, y1 + d)],
        [(x1, y1), (x1 + d, y1), (x1 + d, y1 + d), (x1, y1 + d)],
    ]
    return fotspor, n


def _kantanalyse(felt, aapne, B, L, terreng):
    """Går langs alle kanter og finner nivåforskjellen utover."""
    for f in felt:
        if geo.areal(f["poly"]) < 0:
            f["poly"] = f["poly"][::-1]
    for f in felt:
        poly = f["poly"]
        f["lop"] = []          # strekninger som trenger rekkverk
        f["maks_hoyde"] = 0.0
        for i in range(len(poly)):
            p0, p1 = poly[i], poly[(i + 1) % len(poly)]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            lengde = math.hypot(dx, dy)
            nx, ny = dy / lengde, -dx / lengde      # peker ut av feltet
            antall = max(1, math.ceil(lengde / 0.25))
            start = None
            for k in range(antall):
                t = (k + 0.5) / antall
                p = (p0[0] + dx * t, p0[1] + dy * t)
                q = (p[0] + nx * 0.06, p[1] + ny * 0.06)
                f["maks_hoyde"] = max(f["maks_hoyde"], f["topp"] - float(terreng.z(*p)))
                if 0 < q[0] < B and 0 < q[1] < L:
                    fall = 0.0                                   # hytteveggen
                elif any(geo.inni(q, a) for a in aapne):
                    fall = 0.0                                   # trapp
                else:
                    nabo = next((g for g in felt if g is not f and geo.inni(q, g["poly"])), None)
                    fall = f["topp"] - (nabo["topp"] if nabo else float(terreng.z(*q)))
                trenger = fall > REKKVERK_GRENSE
                if trenger and start is None:
                    start = k / antall
                if start is not None and (not trenger or k == antall - 1):
                    slutt = (k + 1) / antall if trenger else k / antall
                    f["lop"].append(((p0[0] + dx * start, p0[1] + dy * start),
                                     (p0[0] + dx * slutt, p0[1] + dy * slutt), (nx, ny)))
                    start = None


def _rekkverk(s, lop, topp):
    lengde_sum = 0.0
    for a, b, (nx, ny) in lop:
        a = (a[0] - nx * 0.05, a[1] - ny * 0.05)
        b = (b[0] - nx * 0.05, b[1] - ny * 0.05)
        lengde = math.hypot(b[0] - a[0], b[1] - a[1])
        if lengde < 0.05:
            continue
        lengde_sum += lengde
        punkt = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        s.bjelke(a, b, 0.07, topp + REKKVERK_HOYDE - 0.045, topp + REKKVERK_HOYDE)
        s.bjelke(a, b, 0.045, topp + 0.08, topp + 0.125)
        stolper = max(1, math.ceil(lengde / 1.2))
        for i in range(1 if lengde < 0.6 else 0, stolper + 1):     # korte ledd i en bue deler stolpe
            s.stolpe(punkt(i / stolper), 0.07, topp, topp + REKKVERK_HOYDE - 0.045)
        spiler = max(1, int(lengde / 0.11))
        for i in range(1, spiler):
            s.stolpe(punkt(i / spiler), 0.025, topp + 0.125, topp + REKKVERK_HOYDE - 0.045)
    return lengde_sum


def _over_grense(f, terreng, grense=0.5, rute=0.25):
    """Areal av feltet som ligger mer enn 'grense' over terreng, og største høyde."""
    xs = [p[0] for p in f["poly"]]
    ys = [p[1] for p in f["poly"]]
    over = totalt = 0
    maks = f["maks_hoyde"]
    for x in np.arange(min(xs) + rute / 2, max(xs), rute):
        for y in np.arange(min(ys) + rute / 2, max(ys), rute):
            if geo.inni((x, y), f["poly"]):
                totalt += 1
                h = f["topp"] - float(terreng.z(x, y))
                maks = max(maks, h)
                over += h > grense
    f["maks_hoyde"] = maks
    return geo.areal(f["poly"]) * over / totalt if totalt else 0.0


def bygg_variant(navn, v, P, aapninger, coll, mats, terreng):
    """Bygger én variant i sin egen collection. Returnerer tall til rapporten."""
    B, L = P("hytte.bredde"), P("hytte.lengde")
    td = P("platting_a.dekketykkelse")
    polys = felt_polygoner(P)
    dor = next(å for å in aapninger if å["navn"] == "kjokkendor")
    dor_midt = dor["fra"] / 100 + dor["bredde"] / 200

    venstre_ut = P("platting_a.felt_venstre")
    if v.get("venstre_bue"):
        polys["venstre"], venstre_ut = buet_felt(P, v["venstre_bue"])
    felt = [
        {"navn": "venstre", "poly": polys["venstre"], "topp": nivaa(v["venstre"], P),
         "utstikk": venstre_ut},
        {"navn": "foran", "poly": polys["foran"], "topp": nivaa(v["foran"], P),
         "utstikk": P("platting_a.foran_pipegavl")},
    ]
    trinn = geo.Samler()
    aapne = []
    bak_topp = nivaa(v["bak_nivaa"], P)
    if v["bak"] == "felt":
        amfi = v.get("bak_amfi")
        bak_ut = P("platting_a.felt_hoyre")
        if amfi:
            # Bred trapp på ytterkanten, i enden nærmest snekkerbua.
            ab, inn = amfi["bredde"] / 100, amfi["inntrinn"] / 100
            if amfi.get("hjorne"):
                fotspor, n = amfi_hjorne(trinn, B, bak_ut, L, ab, bak_topp, terreng, inn)
                aapne.extend(fotspor)
            else:
                fot, n = trapp(trinn, (B + bak_ut, L - ab / 2), (1, 0), ab, bak_topp, terreng, inntrinn=inn)
                if fot:
                    aapne.append(fot)
            bak_ut += (n - 1) * inn
        ende = v.get("bak_trapp_ende")
        if ende:
            # Trapp fra enden ved soveromsgavlen, der stien kommer inn.
            eb = ende["bredde"] / 100
            fot, _ = trapp(trinn, (B + ende["fra_vegg"] / 100 + eb / 2, L), (0, 1), eb, bak_topp, terreng)
            if fot:
                aapne.append(fot)
        if v.get("avrunding_bak"):
            polys["bak"] = avrund(polys["bak"], (1,) if amfi else (1, 2), v["avrunding_bak"] / 100)
        felt.append({"navn": "bak", "poly": polys["bak"], "topp": bak_topp, "utstikk": bak_ut})
        # Trinn fra kjøkkendøra og fra feltet foran, hvis bak ligger lavere.
        trapp(trinn, (B, dor_midt), (1, 0), 1.0, 0.0, terreng, z_til=bak_topp)
        foran_topp = felt[1]["topp"]
        if foran_topp - bak_topp > 0.02:
            fp = P("platting_a.foran_pipegavl")
            trapp(trinn, (B, -fp / 2), (1, 0), fp, foran_topp, terreng, z_til=bak_topp)
    else:
        rb, rd = v["repos_bredde"] / 100, v["repos_dybde"] / 100
        repos = [(B, dor_midt - rb / 2), (B + rd, dor_midt - rb / 2),
                 (B + rd, dor_midt + rb / 2), (B, dor_midt + rb / 2)]
        fot, n = trapp(trinn, (B + rd, dor_midt), (1, 0), 1.0, bak_topp, terreng)
        if fot:
            aapne.append(fot)
        lengde = (n - 1) * INNTRINN
        felt.append({"navn": "repos", "poly": repos, "topp": bak_topp, "utstikk": rd + lengde})

    _kantanalyse(felt, aapne, B, L, terreng)

    rekk = geo.Samler()
    stolper = geo.Samler()
    tall = {"variant": navn, "ide": v["ide"], "felt": [], "areal": 0.0, "rekkverk": 0.0,
            "maks_hoyde": 0.0, "areal_over_05": 0.0}
    for f in felt:
        geo.prisme(f"{navn}_dekke_{f['navn']}", f["poly"], f["topp"] - td, f["topp"], coll, mats["terrasse_ny"])
        rl = _rekkverk(rekk, f["lop"], f["topp"])
        over = _over_grense(f, terreng)
        # Stolper under dekket.
        xs = [p[0] for p in f["poly"]]
        ys = [p[1] for p in f["poly"]]
        for x in np.arange(min(xs) + 0.15, max(xs), 2.0):
            for y in np.arange(min(ys) + 0.15, max(ys), 2.0):
                if geo.inni((x, y), f["poly"]):
                    bunn = float(terreng.z(x, y))
                    if f["topp"] - td - bunn > 0.08:
                        stolper.stolpe((x, y), 0.1, bunn - 0.1, f["topp"] - td)
        a = geo.areal(f["poly"])
        h = f["maks_hoyde"]
        if h <= 0.5:
            regel = "Inntil 0,5 m: normalt ikke søknadspliktig"
        elif h <= 1.0 and f["utstikk"] <= 4.0 + 1e-6:
            regel = "0,5–1,0 m og høyst 4,0 m ut: kan være unntatt søknad"
        else:
            regel = "Søknadspliktig"
        tall["felt"].append({"navn": f["navn"], "areal": a, "topp": f["topp"], "maks_hoyde": h,
                             "utstikk": f["utstikk"], "rekkverk": rl, "areal_over_05": over, "regel": regel})
        tall["areal"] += a
        tall["rekkverk"] += rl
        tall["areal_over_05"] += over
        tall["maks_hoyde"] = max(tall["maks_hoyde"], h)
    rekk.ferdig(f"{navn}_rekkverk", coll, mats["rekkverk"])
    stolper.ferdig(f"{navn}_stolper", coll, mats["pilar"])
    trinn.ferdig(f"{navn}_trinn", coll, mats["terrasse_ny"])
    tall["mobler"] = mobler.bygg(navn, felt, B, coll, mats)
    return tall
