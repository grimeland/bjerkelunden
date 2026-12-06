"""Små hjelpere for å lage geometri uten å bruke bpy.ops."""
import math

import bmesh
import bpy


def _ferdig(navn, bm, coll, mat):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(navn)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(navn, me)
    coll.objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    return ob


def prisme(navn, poly, z0, z1, coll, mat=None):
    """Loddrett ekstrudering av et polygon i XY (liste med (x, y))."""
    bm = bmesh.new()
    nede = [bm.verts.new((x, y, z0)) for x, y in poly]
    oppe = [bm.verts.new((x, y, z1)) for x, y in poly]
    n = len(poly)
    bm.faces.new(nede[::-1])
    bm.faces.new(oppe)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((nede[i], nede[j], oppe[j], oppe[i]))
    return _ferdig(navn, bm, coll, mat)


def prisme_xz(navn, poly, y0, y1, coll, mat=None):
    """Ekstrudering langs Y av et polygon i XZ (liste med (x, z))."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in poly]
    b = [bm.verts.new((x, y1, z)) for x, z in poly]
    n = len(poly)
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    return _ferdig(navn, bm, coll, mat)


def boks(navn, x0, x1, y0, y1, z0, z1, coll, mat=None):
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    return prisme(navn, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, coll, mat)


def bjelke(navn, p0, p1, bredde, z0, z1, coll, mat=None):
    """Boks langs linjen p0-p1 i XY, sentrert på linjen."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    lengde = math.hypot(dx, dy)
    if lengde < 1e-9:
        return None
    nx, ny = -dy / lengde * bredde / 2, dx / lengde * bredde / 2
    poly = [(p0[0] - nx, p0[1] - ny), (p1[0] - nx, p1[1] - ny),
            (p1[0] + nx, p1[1] + ny), (p0[0] + nx, p0[1] + ny)]
    return prisme(navn, poly, z0, z1, coll, mat)


def sylinder(navn, senter, radius, akse, lengde, coll, mat=None, segmenter=48):
    """Sylinder sentrert i 'senter' med akse 'x' eller 'y'."""
    bm = bmesh.new()
    cx, cy, cz = senter
    ring_a, ring_b = [], []
    for i in range(segmenter):
        v = 2 * math.pi * i / segmenter
        u, w = radius * math.cos(v), radius * math.sin(v)
        if akse == "x":
            ring_a.append(bm.verts.new((cx - lengde / 2, cy + u, cz + w)))
            ring_b.append(bm.verts.new((cx + lengde / 2, cy + u, cz + w)))
        else:
            ring_a.append(bm.verts.new((cx + u, cy - lengde / 2, cz + w)))
            ring_b.append(bm.verts.new((cx + u, cy + lengde / 2, cz + w)))
    bm.faces.new(ring_a)
    bm.faces.new(ring_b[::-1])
    for i in range(segmenter):
        j = (i + 1) % segmenter
        bm.faces.new((ring_a[i], ring_a[j], ring_b[j], ring_b[i]))
    return _ferdig(navn, bm, coll, mat)


def ellipsoide(navn, senter, halvakser, rotasjon_z, coll, mat=None, segmenter=24, ringer=12):
    """Ellipsoide (f.eks. en stein) med halvakser (a, b, c), dreid 'rotasjon_z' radianer om Z."""
    bm = bmesh.new()
    cx, cy, cz = senter
    a, b, c = halvakser
    cr, sr = math.cos(rotasjon_z), math.sin(rotasjon_z)
    ringer_v = []
    for i in range(1, ringer):
        phi = math.pi * i / ringer
        ring = []
        for j in range(segmenter):
            th = 2 * math.pi * j / segmenter
            x, y, z = a * math.sin(phi) * math.cos(th), b * math.sin(phi) * math.sin(th), c * math.cos(phi)
            ring.append(bm.verts.new((cx + x * cr - y * sr, cy + x * sr + y * cr, cz + z)))
        ringer_v.append(ring)
    topp = bm.verts.new((cx, cy, cz + c))
    bunn = bm.verts.new((cx, cy, cz - c))
    for j in range(segmenter):
        k = (j + 1) % segmenter
        bm.faces.new((topp, ringer_v[0][j], ringer_v[0][k]))
        bm.faces.new((bunn, ringer_v[-1][k], ringer_v[-1][j]))
        for r0, r1 in zip(ringer_v, ringer_v[1:]):
            bm.faces.new((r0[j], r1[j], r1[k], r0[k]))
    ob = _ferdig(navn, bm, coll, mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def trekk_fra(ob, kuttere):
    """Boolsk differanse. Kutterne slettes etterpå."""
    for k in kuttere:
        m = ob.modifiers.new("kutt", "BOOLEAN")
        m.operation = "DIFFERENCE"
        m.object = k
        m.solver = "EXACT"
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ny = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    gammel = ob.data
    ob.modifiers.clear()
    ob.data = ny
    ny.name = gammel.name
    bpy.data.meshes.remove(gammel)
    for k in kuttere:
        me = k.data
        bpy.data.objects.remove(k, do_unlink=True)
        bpy.data.meshes.remove(me)
    return ob


def areal(poly):
    """Areal av polygon i XY (positivt mot klokka)."""
    s = 0.0
    for i in range(len(poly)):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % len(poly)]
        s += x0 * y1 - x1 * y0
    return s / 2


def inni(p, poly, eps=1e-9):
    """Er punktet p inni polygonet? Punkter på kanten regnes som utenfor."""
    x, y = p
    inne = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (y0 > y) != (y1 > y):
            xs = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
            if xs > x + eps:
                inne = not inne
    return inne


class Samler:
    """Samler mange bokser i ett objekt (rekkverk, stolper, trinn)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.antall = 0

    def bjelke(self, p0, p1, bredde, z0, z1):
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        lengde = math.hypot(dx, dy)
        if lengde < 1e-9 or z1 - z0 < 1e-6:
            return
        nx, ny = -dy / lengde * bredde / 2, dx / lengde * bredde / 2
        poly = [(p0[0] - nx, p0[1] - ny), (p1[0] - nx, p1[1] - ny),
                (p1[0] + nx, p1[1] + ny), (p0[0] + nx, p0[1] + ny)]
        bm = self.bm
        nede = [bm.verts.new((x, y, z0)) for x, y in poly]
        oppe = [bm.verts.new((x, y, z1)) for x, y in poly]
        bm.faces.new(nede[::-1])
        bm.faces.new(oppe)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((nede[i], nede[j], oppe[j], oppe[i]))
        self.antall += 1

    def stav(self, p0, p1, bredde, tykkelse):
        """Rett stav mellom to punkter i rommet, også på skrå. bredde er vannrett på tvers."""
        from mathutils import Vector
        a, b = Vector(p0), Vector(p1)
        retning = b - a
        if retning.length < 1e-9:
            return
        retning.normalize()
        u = Vector((-retning.y, retning.x, 0))
        u = Vector((1, 0, 0)) if u.length < 1e-6 else u.normalized()
        v = retning.cross(u).normalized()
        u, v = u * bredde / 2, v * tykkelse / 2
        bm = self.bm
        ender = [[bm.verts.new(e + k) for k in (-u - v, u - v, u + v, -u + v)] for e in (a, b)]
        bm.faces.new(ender[0][::-1])
        bm.faces.new(ender[1])
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((ender[0][i], ender[0][j], ender[1][j], ender[1][i]))
        self.antall += 1

    def stolpe(self, p, side, z0, z1):
        self.bjelke((p[0] - side / 2, p[1]), (p[0] + side / 2, p[1]), side, z0, z1)

    def ferdig(self, navn, coll, mat=None):
        if self.antall == 0:
            self.bm.free()
            return None
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(navn)
        self.bm.to_mesh(me)
        self.bm.free()
        ob = bpy.data.objects.new(navn, me)
        coll.objects.link(ob)
        if mat is not None:
            me.materials.append(mat)
        return ob
