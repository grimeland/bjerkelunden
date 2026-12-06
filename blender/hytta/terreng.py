"""Terreng: antatt flate inntil laserdata er lagt i data/terreng/."""
import json
import math

import bpy
import numpy as np

from .params import ROT


class AntattTerreng:
    """Enkel flate bygget på anslagene i maal.toml. Ikke målt."""

    kilde = "antatt"
    beskrivelse = "Antatt flate. Ikke laserdata."

    def __init__(self, P):
        self.B, self.L = P("hytte.bredde"), P("hytte.lengde")
        self.zg = -P("terreng_antatt.gulv_over_terreng_glassvegg")
        self.zg1 = -P("terreng_antatt.gulv_over_terreng_glassvegg_soveromsende")
        self.zb = -P("terreng_antatt.gulv_over_terreng_bak")
        self.fall = P("terreng_antatt.fall_bak_per_meter")
        self.foran = P("terreng_antatt.stigning_foran_per_meter")

    def z(self, x, y):
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)
        # Berget stiger langs glassveggen, fra pipegavlen mot soveromsgavlen.
        zg = self.zg + (self.zg1 - self.zg) * np.clip(y / self.L, 0.0, 1.3)
        under = zg + (self.zb - zg) * np.clip(x / self.B, 0, 1)
        venstre = -np.minimum(x, 0) * self.foran
        bak = -np.maximum(x - self.B, 0) * self.fall
        ujevn = 0.02 * np.sin(0.9 * x + 1.3) * np.cos(0.7 * y) + 0.015 * np.sin(0.31 * x - 0.5 * y)
        return under + venstre + bak + ujevn


class RasterTerreng:
    """Terrengmodell fra hoydedata.no, gjort om med tools/terreng_til_npy.py."""

    kilde = "laser"

    def __init__(self, P, npy, meta):
        self.h = np.load(npy).astype(float)
        with open(meta) as f:
            m = json.load(f)
        self.ost_min, self.nord_maks, self.rute = m["ost_min"], m["nord_maks"], m["rute"]
        self.beskrivelse = f"Laserdata: {m.get('kilde', npy.name)}, rute {self.rute} m"
        self.e0, self.n0 = P("georef.ost"), P("georef.nord")
        r = math.radians(P("georef.rotasjon"))
        self.c, self.s = math.cos(r), math.sin(r)
        self.gulv = 0.0
        gulv = P("georef.gulv_nn2000")
        if not gulv:
            B, L = P("hytte.bredde"), P("hytte.lengde")
            gulv = float(self.z(B + 0.5, L / 2)) + P("terreng_antatt.gulv_over_terreng_bak")
        self.gulv = gulv

    def z(self, x, y):
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)
        e = self.e0 + x * self.c + y * self.s
        n = self.n0 - x * self.s + y * self.c
        kol = (e - self.ost_min) / self.rute - 0.5
        rad = (self.nord_maks - n) / self.rute - 0.5
        rader, kolonner = self.h.shape
        kol = np.clip(kol, 0, kolonner - 1.001)
        rad = np.clip(rad, 0, rader - 1.001)
        k0, r0 = np.floor(kol).astype(int), np.floor(rad).astype(int)
        fk, fr = kol - k0, rad - r0
        h = self.h
        verdi = (h[r0, k0] * (1 - fk) * (1 - fr) + h[r0, k0 + 1] * fk * (1 - fr)
                 + h[r0 + 1, k0] * (1 - fk) * fr + h[r0 + 1, k0 + 1] * fk * fr)
        return verdi - self.gulv


def velg_terreng(P):
    npy = ROT / "data" / "terreng" / "dtm.npy"
    meta = ROT / "data" / "terreng" / "dtm.json"
    if npy.exists() and meta.exists():
        return RasterTerreng(P, npy, meta)
    return AntattTerreng(P)


def bygg_landbit(terreng, P, coll, mats):
    """Utskåret blokk: terrengflate, loddrette sider og flat bunn."""
    B, L = P("hytte.bredde"), P("hytte.lengde")
    side, rute = P("utsnitt.naerbit_side"), P("utsnitt.rute")
    n = int(round(side / rute)) + 1
    xs = np.linspace(B / 2 - side / 2, B / 2 + side / 2, n)
    ys = np.linspace(L / 2 - side / 2, L / 2 + side / 2, n)
    X, Y = np.meshgrid(xs, ys)
    Z = terreng.z(X, Y)
    bunn = float(Z.min()) - P("utsnitt.sokkel")

    topp = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
    idx = np.arange(n * n).reshape(n, n)
    kant = np.concatenate([idx[0, :-1], idx[:-1, -1], idx[-1, :0:-1], idx[:0:-1, 0]])
    under = topp[kant].copy()
    under[:, 2] = bunn
    verts = np.vstack([topp, under])

    a, b, c, d = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()
    flater = [tuple(int(v) for v in f) for f in zip(a, b, c, d)]
    antall_topp = len(flater)
    m = len(kant)
    for i in range(m):
        j = (i + 1) % m
        flater.append((int(kant[j]), int(kant[i]), n * n + i, n * n + j))
    flater.append(tuple(n * n + i for i in reversed(range(m))))      # bunnen skal vende ned

    me = bpy.data.meshes.new("Landbit")
    me.from_pydata(verts.tolist(), [], flater)
    me.materials.append(mats["svaberg_antatt"])
    me.materials.append(mats["sokkel_landbit"])
    indekser = [0] * antall_topp + [1] * (len(flater) - antall_topp)
    me.polygons.foreach_set("material_index", indekser)
    me.polygons.foreach_set("use_smooth", [True] * antall_topp + [False] * (len(flater) - antall_topp))
    me.update()
    navn = "TERRENG_LASER" if terreng.kilde == "laser" else "TERRENG_ANTATT"
    ob = bpy.data.objects.new(navn, me)
    coll.objects.link(ob)
    return ob
