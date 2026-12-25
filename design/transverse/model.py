"""Render the transverse stack from the repository root with Blender 4.3.
Use a Python environment with bpy or blender -b -t 8 --python model.py.
The instrument is in millimetres. The complete cartridge withdraws with the back plate.
Pass DRAFT=1 for a low resolution preview and TNK_OUT to override the output directory.
"""

import csv
import json
import os
import sys
from math import cos, pi, sin
from pathlib import Path

import bpy

# Blender registers bmesh and mathutils only after importing bpy.
# isort: split
import bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from paths import loop as return_bend

OUT = Path(os.getenv("TNK_OUT", ROOT))
IMAGES = Path(os.getenv("TNK_OUT", ROOT.parents[1] / "img"))
IMAGES.mkdir(parents=True, exist_ok=True)
DRAFT = bool(os.getenv("DRAFT"))
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
B = bpy.data
S = bpy.context.scene
C = B.collections
S.name = "01   Screw stack"
S["Datum"] = "mm. (X,Y,Z) in the study maps to Blender (X,-Y,Z). Lens at +Y."
S["Purpose"] = (
    "Transverse PCB and interface envelopes only. No validated mechanical or electrical release."
)
S.unit_settings.system = "METRIC"
S.unit_settings.scale_length = 0.001
S.unit_settings.length_unit = "MILLIMETERS"


def world(v):
    return Vector((v[0], -v[1], v[2]))


def coll(n, parent=None):
    c = C.new(n)
    (parent or S.collection).children.link(c)
    return c


main = coll("01   Main   •   component reservations")
safe = coll("02   Safety   •   front")
pwr = coll("03   Power   •   front")
eth = coll("04   ETHERNET   •   port adapter and M12")
opt = coll("05   OPTICS   •   carrier and lens reservation")
port = coll("06   FIELD PORTS   •   M12 envelope study")
j9 = coll("07   J9   •   5 V input harness")
j10 = coll("08   J10   •   Safety mezzanine")
j4 = coll("09   J4   •   Ethernet flex")
j5 = coll("10   J5 + J6   •   imaging and LED")
field = coll("11   FIELD CABLES   •   path study only")
case = coll("12   Housing   •   tube and front frame")
mount = coll("13   SUPPORTS   •   section assumptions")
studio = coll("14   STUDIO   •   cameras, lights and ground")
M = B.materials


def mat(name, hexval, metal=0, rough=0.40, clearcoat=0):
    m = M.new(name)
    m.use_nodes = True
    col = tuple((int(hexval[i : i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4)) + (1,)
    m.diffuse_color = col
    p = m.node_tree.nodes["Principled BSDF"]
    for k, v in [
        ("Base Color", col),
        ("Metallic", metal),
        ("Roughness", rough),
        ("Coat Weight", clearcoat),
        ("Coat Roughness", 0.12),
    ]:
        if k in p.inputs:
            p.inputs[k].default_value = v
    return m


for n, args in {
    "Al": ("b5bfcb", 0.80, 0.31),
    "Aluminum": ("899ba4", 0.72, 0.36),
    "Edge alloy": ("d3dadf", 0.83, 0.25),
    "Steel": ("788284", 0.91, 0.235),
    "Nickel dark": ("4c555d", 0.8, 0.33),
    "Basalt": ("27313c", 0.55, 0.27),
    "Camera": ("202833", 0.34, 0.32),
    "Grip": ("182028", 0, 0.52),
    "Cavity": ("091520", 0, 0.52),
    "Glass": ("102439", 0.56, 0.145, 0.86),
    "Iris": ("327a89", 0.61, 0.16, 0.9),
    "Dark lens": ("080e1b", 0.58, 0.092, 0.92),
    "Violet lens": ("3f3969", 0.55, 0.13, 0.8),
    "Vermilion": ("f65232", 0.01, 0.34),
    "Charcoal": ("2a3944", 0.04, 0.43),
    "Moss": ("008276", 0.09, 0.43),
    "Teal wire": ("00b8ad", 0.09, 0.35),
    "Ocean": ("196590", 0.04, 0.45),
    "Signal": ("5fa8dd", 0.02, 0.35),
    "Cobalt": ("344b66", 0.14, 0.425),
    "Apricot": ("d09857", 0, 0.41),
    "LED": ("ffbf5b", 0.19, 0.42),
    "White plug": ("ede9db", 0.015, 0.40),
    "Thermoset": ("292e35", 0.14, 0.57),
    "Harwin": ("43ae83", 0.02, 0.49),
    "FR4 edge": ("a6845a", 0.11, 0.45),
    "Power pcb": ("914c25", 0.16, 0.4),
    "Safety pcb": ("195069", 0.12, 0.47),
    "Optics pcb": ("203941", 0.12, 0.47),
    "Ethernet pcb": ("006c6d", 0.13, 0.44),
    "Silk": ("edefe3", 0, 0.47),
    "Silk muted": ("9ac4c7", 0.05, 0.50),
    "Gilded": ("ddb262", 0.78, 0.29),
    "Ribbon": ("da8d28", 0.32, 0.30),
    "Teal flex": ("149b96", 0.19, 0.32),
    "Blue trace": ("69d9cc", 0.25, 0.36),
    "Flex copper": ("f6b34b", 0.36, 0.37),
    "Port face": ("313e4b", 0.28, 0.49),
    "Studio": ("e2e8e9", 0.015, 0.89),
    "Floor": ("8896a2", 0.42, 0.46),
    "Frame": ("91a2a9", 0.57, 0.35),
    "Datum": ("556b79", 0.40, 0.38),
    "Champagne": ("a07244", 0.56, 0.39),
    "Light pipe": ("d3dfe4", 0.05, 0.27, 0.4),
    "LED R": ("c74d36", 0, 0.25, 0.5),
    "LED G": ("00977c", 0, 0.21, 0.5),
    "LED Y": ("f4b83c", 0, 0.27, 0.5),
}.items():
    mat(n, *args)
fonts = {}
for kind in ("Heavy", "Bold"):
    path = Path("/usr/share/fonts/truetype/lato/Lato-" + kind + ".ttf")
    if path.is_file():
        f = B.fonts.load(str(path))
        f.pack()
        f.filepath = "//" + path.name
        fonts[kind] = f
    else:
        fonts[kind] = B.fonts[0] if B.fonts else None
cache = {}


def makeobj(name, data, p, rot=(0, 0, 0), co=None):
    ob = B.objects.new(name, data)
    (co or grp).objects.link(ob)
    ob.location = world(p)
    ob.rotation_euler = rot
    return ob


def solid(name, p, size, m="Al", rad=0.08, rot=(0, 0, 0)):
    key = (tuple(size), m, rad)
    if key not in cache:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            for i in range(3):
                v.co[i] *= size[i]
        if rad:
            bmesh.ops.bevel(
                bm,
                geom=list(bm.edges),
                offset=min(rad, min(size) * 0.48),
                segments=3,
                affect="EDGES",
            )
        me = B.meshes.new(m)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(M[m])
        cache[key] = me
    return makeobj(name, cache[key], p, rot)


def cyl(name, p, r, h, m="Al", axis="z", n=56, b=0.04):
    key = ("cylinder", r, h, m, n, b)
    if key not in cache:
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=n, radius1=r, radius2=r, depth=h
        )
        if b:
            bmesh.ops.bevel(
                bm,
                geom=[
                    e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 0.01
                ],
                offset=min(r * 0.33, h * 0.4, b),
                segments=3,
                affect="EDGES",
            )
        for f in bm.faces:
            if abs(f.normal.z) < 0.98 and n > 16:
                f.smooth = True
        me = B.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(M[m])
        cache[key] = me
    return makeobj(
        name,
        cache[key],
        p,
        ((pi / 2 if axis == "y" else 0), (pi / 2 if axis == "x" else 0), 0),
    )


def wire(name, pts, r, m="Al", smooth=False):
    cv = B.curves.new(name, "CURVE")
    cv.dimensions = "3D"
    cv.fill_mode = "FULL"
    cv.bevel_depth = r
    cv.bevel_resolution = 3
    cv.resolution_u = 16
    cv.use_fill_caps = True
    if smooth:
        sp = cv.splines.new("BEZIER")
        sp.bezier_points.add(len(pts) - 1)
        for pt, q in zip(sp.bezier_points, pts):
            pt.co = world(q)
            pt.handle_left_type = pt.handle_right_type = "AUTO"
    else:
        sp = cv.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for pt, q in zip(sp.points, pts):
            pt.co = (*world(q), 1)
    cv.materials.append(M[m])
    return makeobj(name, cv, (0, 0, 0))


def text(t, p, size, mat="Silk", rot=0, face="z", font="Heavy"):
    f = B.curves.new(t, "FONT")
    f.body = t
    f.size = size
    f.extrude = 0.004
    f.resolution_u = 5
    f.align_x = "CENTER"
    f.align_y = "CENTER"
    if fonts[font]:
        f.font = fonts[font]
    f.materials.append(M[mat])
    R = (0, 0, rot)
    if face == "front":
        R = (pi / 2, 0, 0)
    if face == "back":
        R = (pi / 2, 0, pi)
    if face == "right":
        R = (pi / 2, 0, pi / 2)
    if face == "left":
        R = (pi / 2, 0, -pi / 2)
    return makeobj(t, f, p, R)


def plank(name, p, width, height, m):
    x, y, z = p
    solid(name, (x, y, z), (width, 1.54, height), "FR4 edge", 0.18)
    for sign in (-1, 1):
        solid(name + " mask", (x, y + sign * 0.77, z), (width, 0.06, height), m, 0.02)


def screw(x, y, z, r=1.9):
    cyl("Shoulder", (x, y, z + 0.11), r + 0.25, 0.22, "Steel")
    cyl("Socket cap", (x, y, z + 0.58), r, 0.94, "Al", b=0.22)
    cyl("hex", (x, y, z + 1.051), r * 0.52, 0.01, "Basalt", n=6, b=0)


def hole_vert(x, y, z):
    cyl("Boss", (x, y, z), 1.92, 1.68, "Gilded", "y", b=0.016)
    cyl("Pilot", (x, y, z), 1.21, 1.7, "Cavity", "y", b=0.005)


mat("Sage", "686e50", 0.55, 0.395)
mat("Rib", "52593f", 0.63, 0.38)
mat("Rear", "303840", 0.72, 0.31)
mat("Main pcb", "087663", 0.18, 0.45)
mat("Copper", "c8733e", 0.37, 0.32)
mat("Dark chip", "22272b", 0.14, 0.54)
mat("White", "faf8ef", 0.03, 0.36)
s = json.loads((ROOT / "layout.json").read_text())
S["Packaging input"] = json.dumps(s, indent=1)
with (ROOT.parent / "placement.csv").open() as f:
    parts = {row["ref"]: row for row in csv.DictReader(f)}
axes = {("ethernet" if n == "ETH" else n): xz for n, xz in s["rear_xz"].items()}
assert s["case"]["xyz"] == [100, 120, 60] and s["case"]["end_depth"] == 4


# A continuous sleeve is shown in the withdrawn and closed configurations.
def rim(name, a, b, fill, margin=0, corner=4.7, aperture=0):
    def form(p, q):
        return [
            (50 - p + q, 30 - (p - 20)),
            (50 + p - q, 30 - (p - 20)),
            (50 + p, 30 - (p - 20) + q),
            (50 + p, 30 + (p - 20) - q),
            (50 + p - q, 30 + (p - 20)),
            (50 - p + q, 30 + (p - 20)),
            (50 - p, 30 + (p - 20) - q),
            (50 - p, 30 - (p - 20) + q),
        ]

    outer = form(50 - margin, corner)
    if aperture < 0:
        inner = form(48, 3.5)
    else:
        inner = [
            (
                50 + aperture * cos((i - 2.5) * pi / 4),
                30 + aperture * sin((i - 2.5) * pi / 4),
            )
            for i in range(8)
        ]
    vs = []
    fs = []
    for loop, y in [(outer, a), (outer, b), (inner, b), (inner, a)]:
        vs.extend([(x, -y, z) for x, z in loop])
    for t in range(4):
        for i in range(8):
            j = (i + 1) % 8
            u = t * 8
            v = ((t + 1) % 4) * 8
            fs.append((u + i, u + j, v + j, v + i))
    me = B.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.materials.append(M[fill])
    me.update()
    ob = makeobj(name, me, (0, 0, 0))
    bv = ob.modifiers.new("Edge break", "BEVEL")
    bv.width = 0.31
    bv.segments = 3
    bv.limit_method = "ANGLE"
    return ob


grp = case
rim("Tubular centre section     100 × 60 × 112", 4, 116, "Sage", aperture=-1)
frame = rim("Optical frame", 116, 120, "Rear", aperture=19.5)
bpy.context.view_layer.objects.active = frame
bpy.ops.object.modifier_apply(modifier=frame.modifiers[0].name)
# Lens cover and six light pipes are fixed to the end frame. These are study
# dimensions only. Optical material, diffusion, seals and ToF packaging remain open.
for x in (27.6, 71.8):
    for i in range(3):
        z = 23.2 + i * 6.8
        cutter = cyl("Status bore", (x, 118, z), 1.86, 6, "Cavity", "y", 48, 0)
        op = frame.modifiers.new("Status window", "BOOLEAN")
        op.operation = "DIFFERENCE"
        op.solver = "EXACT"
        op.object = cutter
        bpy.context.view_layer.objects.active = frame
        bpy.ops.object.modifier_apply(modifier=op.name)
        B.objects.remove(cutter, do_unlink=True)
        cyl(
            "Light pipe   /   provisional",
            (x, 110.0, z),
            1.65,
            18.0,
            "Light pipe",
            "y",
            48,
            0.09,
        )
        cyl(
            "Indicator window   /   provisional",
            (x, 119.45, z),
            1.72,
            0.88,
            ["LED R", "LED Y", "LED G"][i],
            "y",
            48,
            0.27,
        )
window = mat("Cover glass", "557493", 0.26, 0.082, 0.55)
shader = window.node_tree.nodes["Principled BSDF"]
shader.inputs["Transmission Weight"].default_value = 0.87
shader.inputs["IOR"].default_value = 1.3
cyl(
    "Optical cover   /   provisional",
    (50, 119.28, 30),
    17.90,
    0.90,
    "Cover glass",
    "y",
    96,
    0.13,
)
for x in (7, 93):
    for z in (7, 53):
        cyl("Front fixing", (x, 120.001, z), 2.3, 0.002, "Steel", "y", 48)
        cyl("Hex socket", (x, 120.006, z), 1.14, 0.004, "Cavity", "y", 6)
for x, sgn in [(0, -1), (100, 1)]:
    for z in (8, 52):
        solid(
            "Longitudinal reveal",
            (x + sgn * 0.0025, 60, z),
            (0.005, 99, 1.26),
            "Rib",
            0.02,
        )
    for y in (11, 109):
        for z in (13, 47):
            cyl("Fastener recess", (x + sgn * 0.003, y, z), 1.75, 0.006, "Basalt", "x")
            cyl("Fastener", (x + sgn * 0.01, y, z), 1.24, 0.008, "Steel", "x")
            cyl("Socket", (x + sgn * 0.02, y, z), 0.64, 0.008, "Grip", "x", 6)
    face = "right" if x else "left"
    text("TnK", (x + sgn * 0.009, 83 if x else 37, 32), 10, "White", face=face)
    text(
        "EDGE  VISION",
        (x + sgn * 0.009, 83 if x else 37, 24.6),
        2.92,
        "White",
        face=face,
    )
    for idx in range(5):
        y = 28 + idx * 6.7 if x else 92 - idx * 6.7
        solid(
            "Surface accent   /   no through slot",
            (x + sgn * 0.008, y, 30),
            (0.016, 3.3, 15),
            "Rib",
            0.037,
            (0.38 * sgn, 0, 0),
        )
for x in (7, 93):
    solid("Top seam", (x, 60, 60.0025), (1.42, 101, 0.005), "Rib", 0.02)
# Present the rear panel as an opaque proxy. Projecting M12 shells remain with the cartridge.
grp = port
solid("Rear panel", (50, 2, 30), (100, 4, 60), "Rear", 1.72)
for x in (5, 95):
    for z in (6, 54):
        cyl("Panel fixing", (x, -0.07, z), 2.07, 0.24, "Steel", "y", 48)
        cyl("Hex socket", (x, -0.196, z), 1.1, 0.03, "Grip", "y", 6)
for x, lab in [(17, "I/O OUT"), (50, "GbE"), (83, "24 V  +  IN")]:
    text(lab, (x, -0.08, 25.95), 3.15, "Silk", face="back")
text("TnK    /    N6", (50, -0.09, 10), 4.4, "Silk muted", face="back")
for x in (23, 77):
    solid("Panel rule", (x, -0.09, 10), (24, 0.09, 0.26), "Nickel dark")


# This assembly uses the preceding study's tube, optical barrel and port dimensions.
# Bore the trial ToF port separately from the imaging lens.
def cut(ob, tool):
    ob.data = ob.data.copy()
    mod = ob.modifiers.new("Bore", "BOOLEAN")
    mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", tool
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=mod.name)
    B.objects.remove(tool, do_unlink=True)


grp = case
cut(frame, cyl("Bore", (81, 118, 30), 6.2, 7, "Cavity", "y", 64, 0))
cyl(
    "ToF window   /   optical trial",
    (81, 118.9, 30),
    6.1,
    0.8,
    "Cover glass",
    "y",
    72,
    0.05,
)
grp = opt
# Small separate window seat projects from the camera adapter.
base_y, shim = s["tof"]["seat_base"], s["tof"]["shim"]
cyl("ToF trim shim", (81, base_y + shim / 2, 30), 4.6, shim, "Gilded", "y")
cyl(
    "ToF support",
    (81, (115.3 + base_y + shim) / 2, 30),
    4.6,
    115.3 - base_y - shim,
    "Basalt",
    "y",
)
cyl("ToF flex seat", (81, 116, 30), 4.8, 1.4, "Optics pcb", "y")
solid("VL53L5CX envelope", (81, 117.45, 30), (6.4, 1.5, 3), "Dark chip", 0.13)
for x, w in [(79.4, 2.6), (82.7, 1.65)]:
    solid("ToF optical surface", (x, 118.195, 30), (w, 0.01, 1.9), "Iris", 0.004)


# One connected optical carrier with four ears and a right-hand tab.
# Build real through holes, including the spacers. Projected cosmetics are presentation only.
def drilled(name, shape, y1, y2, color):
    vs = [(u, -y, v) for y in (y1, y2) for u, v in shape]
    n = len(shape)
    faces = [list(reversed(range(n))), list(range(n, 2 * n))]
    faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
    me = B.meshes.new(name)
    me.from_pydata(vs, [], faces)
    me.materials.append(M[color])
    me.materials.append(M["FR4 edge"])
    me.update()
    ob = makeobj(name, me, (0, 0, 0))
    for poly in me.polygons:
        if poly.index >= 2:
            poly.material_index = 1
    for x, z in s["hole_xz"]:
        cut(ob, cyl("Drill", (x, (y1 + y2) / 2, z), 1.2, 3.5, "Cavity", "y", 40, 0))
    bevel = ob.modifiers.new("Router edge", "BEVEL")
    bevel.width = 0.065
    bevel.segments = 2
    return ob


outline = [(15, 7), (85, 7), (85, 53), (15, 53)]
ears = [
    (15, 7),
    (85, 7),
    (85, 15),
    (79, 15),
    (79, 25),
    (86, 25),
    (86, 35),
    (79, 35),
    (79, 45),
    (85, 45),
    (85, 53),
    (15, 53),
    (15, 45),
    (21, 45),
    (21, 15),
    (15, 15),
]
for name, group in [("Main", main), ("Power", pwr), ("Safety", safe), ("Optics", opt)]:
    grp = group
    lo, hi = s["boxes"][name]
    drilled(
        name + "  /  PCB",
        ears if group == opt else outline,
        lo[1],
        hi[1],
        name + " pcb",
    )
    for x, z in s["hole_xz"]:
        for face in [hi[1] + 0.016, lo[1] - 0.016]:
            wire(
                "Clamp reserve",
                [
                    (x + 3.4 * cos(a * pi / 36), face, z + 3.4 * sin(a * pi / 36))
                    for a in range(73)
                ],
                0.055,
                "Silk muted",
            )
    if group in (pwr, safe):

        def lab(t, x, z, scale, ink="White", hi=hi):
            text(t, (x, hi[1] + 0.025, z), scale, ink, face="front")

        for x, z, w, h in [(50, 8.9, 48, 0.13), (50, 51.1, 48, 0.13)]:
            solid(
                "Silkscreen", (x, hi[1] + 0.012, z), (w, 0.015, h), "Silk muted", 0.005
            )
        lab(name.upper(), 43 if group == pwr else 57, 34 if group == safe else 26, 5.3)
        lab(
            "24 V    /    DUAL OUTPUT" if group == pwr else "TMS570   /   OSSD + EDM",
            43 if group == pwr else 57,
            20 if group == pwr else 28,
            1.74,
        )
        lab("MECHANICAL   •   REV 1", 50, 12, 1.55, "Silk")
        lab(
            "P9" if group == pwr else "SJ10",
            71 if group == pwr else 30,
            27 if group == pwr else 35,
            1.7,
        )
        if group == pwr:
            lab("PP1", 62, 47, 1.7)
            text("POWER", (50, 56.17, 32), 5.5, "Silk", face="back")
            text("24 V    /    INPUT", (50, 56.17, 26.8), 2.15, "Apricot", face="back")
            text("MECHANICAL    •    REV 1", (50, 56.17, 13), 1.48, "Silk", face="back")
            for z0 in [17, 45]:
                solid("Mark", (50, 56.18, z0), (42, 0.012, 0.15), "Apricot", 0.006)
        else:
            text(
                "PS1    /    SAFETY SUPPLY", (62, 69.77, 28), 1.66, "Silk", face="back"
            )
    # Printed edge fiducials.
    for x in [24.5, 75.5]:
        cyl("Fiducial", (x, hi[1] + 0.015, 49), 0.47, 0.03, "Gilded", "y", 24, 0.01)

grp = mount
for x in [19, 81]:
    solid("Guide   /   panel return", (x, 27.6, 4.5), (6, 47.2, 3), "Steel", 0.45)
    bar = solid("Tapped bar", (x, 53.7, 28), (6, 5, 50), "Aluminum", 0.45)
    for z in [11, 49]:
        cut(bar, cyl("Tapped bore proxy", (x, 53.7, z), 1.0, 8, "Steel", "y", 40, 0))
    for y in (9, 44):
        screw(x, y, 6, 1.4)
spacers = []
for i, (name, start) in enumerate([("Rear", 57.8), ("Middle", 71.4), ("Front", 85)]):
    batch = coll("15   " + name + "   /   precision spacers")
    spacers.append(batch)
    grp = batch
    for x, z in s["hole_xz"]:
        # Calibrated spacers establish the gap independently of connector seating force.
        post = cyl("12 mm spacer", (x, start + 6, z), 2.25, 12, "Gilded", "y", 56, 0.1)
        cut(post, cyl("ID", (x, start + 6, z), 1.2, 14, "Steel", "y", 40, 0))
        for y in [start + 0.68, start + 11.32]:
            wire(
                "Turned groove",
                [
                    (x + 2.242 * cos(t * pi / 32), y, z + 2.242 * sin(t * pi / 32))
                    for t in range(65)
                ],
                0.052,
                "Champagne",
            )
fast = coll("16   Four through screws   /   M2 × 45 trial")
grp = fast
for x, z in s["hole_xz"]:
    cyl("M2 shank", (x, 76.1, z), 1, 45, "Steel", "y", 48, 0.04)
    cyl("M2 head", (x, 99.6, z), 1.9, 2, "Al", "y", 48, 0.17)
    cyl("Socket", (x, 100.59, z), 0.88, 0.04, "Cavity", "y", 6, 0.01)
    for t in range(8):
        cyl(
            "Thread relief",
            (x, 53.85 + 0.27 * t, z),
            1.0,
            0.075,
            "Nickel dark",
            "y",
            32,
            0.018,
        )

grp = opt
solid("Lens mounting plate", (50, 99.81, 30), (28, 2.4, 28), "Camera", 0.91)
for x in (38.9, 61.1):
    for z in (18.9, 41.1):
        cyl("Lens mounting screw", (x, 101.44, z), 1.46, 0.88, "Steel", "y", b=0.12)
        cyl("Socket", (x, 101.9, z), 0.74, 0.028, "Grip", "y", 6, 0.005)
for radius, y0, y1, mat0 in [
    (13.25, 101, 103.3, "Basalt"),
    (12.7, 103.3, 105.8, "Camera"),
    (12.1, 105.8, 106.4, "Gilded"),
    (12.8, 106.4, 110.9, "Camera"),
    (12.2, 110.9, 111.4, "Basalt"),
    (12.8, 111.4, 115.2, "Grip"),
    (12.6, 115.2, 116.52, "Camera"),
    (11.6, 116.52, 116.9, "Nickel dark"),
    (11.3, 116.9, 117.1, "Basalt"),
    (10.5, 117.1, 117.28, "Grip"),
    (9.6, 117.28, 117.41, "Iris"),
    (9.3, 117.41, 117.53, "Glass"),
    (8.8, 117.53, 117.65, "Dark lens"),
    (6.9, 117.65, 117.75, "Violet lens"),
    (6.66, 117.75, 117.81, "Dark lens"),
]:
    cyl(
        "Lens • envelope", (50, (y0 + y1) / 2, 30), radius, y1 - y0, mat0, "y", 96, 0.12
    )
for i in range(84):
    ang = i * 2 * pi / 84
    solid(
        "Focus grip",
        (50 + 12.82 * sin(ang), 113.3, 30 + 12.82 * cos(ang)),
        (0.48, 3.55, 0.56),
        "Basalt",
        0.105,
        (0, ang, 0),
    )
# Front element and a narrow coating ring.
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=128, v_segments=64, radius=1)
for v in bm.verts:
    v.co.x *= 7.7
    v.co.y *= 1.63
    v.co.z *= 7.7
for face in bm.faces:
    face.smooth = True
me = B.meshes.new("Optics / front element")
bm.to_mesh(me)
bm.free()
me.materials.append(mat("Glossy optical element", "0a2038", 0.92, 0.065, 0.84))
makeobj("Lens element", me, (50, 116.34, 30))
# Approximate a coated optical element. The material conveys the window envelope.
lens_mat = M["Glossy optical element"]
nd = lens_mat.node_tree.nodes
links = lens_mat.node_tree.links
shader = nd["Principled BSDF"]
shader.inputs["Coat Weight"].default_value = 0.025
shader.inputs["Metallic"].default_value = 0.72
shader.inputs["Specular IOR Level"].default_value = 0.04
tex = nd.new("ShaderNodeTexCoord")
vec = nd.new("ShaderNodeVectorMath")
vec.operation = "MULTIPLY"
vec.inputs[1].default_value = (0.13, 0, 0.13)
links.new(tex.outputs["Object"], vec.inputs[0])
dist = nd.new("ShaderNodeVectorMath")
dist.operation = "LENGTH"
links.new(vec.outputs[0], dist.inputs[0])
ramp = nd.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (0.003, 0.006, 0.012, 1)
ramp.color_ramp.elements[1].color = (0.003, 0.008, 0.016, 1)
for position, color in [
    (0.29, (0.004, 0.007, 0.012, 1)),
    (0.33, (0.035, 0.056, 0.11, 1)),
    (0.54, (0.016, 0.012, 0.034, 1)),
    (0.78, (0.07, 0.14, 0.19, 1)),
    (0.86, (0.048, 0.055, 0.12, 1)),
    (0.94, (0.003, 0.01, 0.02, 1)),
]:
    ramp.color_ramp.elements.new(position).color = color
links.new(dist.outputs["Value"], ramp.inputs["Fac"])
links.new(ramp.outputs[0], shader.inputs["Base Color"])
for rad in [8.22, 7.94]:
    pts = [
        (50 + rad * cos(a / 80), 117.88, 30 + rad * sin(a / 80))
        for a in range(101, 166)
    ]
    wire("Coating highlight", pts, 0.054, "Iris")
text("IMX335   /   OPTICS", (50, 98.641, 47), 2.51, "Silk", face="front")
text("TnK    •    REV 1", (50, 98.641, 13), 1.48, "Silk muted", face="front")
for x in [27.6, 71.8]:
    for i in range(3):
        z = 23.2 + i * 6.8
        solid("Indicator island", (x, 99.28, z), (3.4, 1.29, 3.4), "White plug", 0.27)
        cyl(
            "Indicator",
            (x, 100.12, z),
            1.23,
            0.53,
            ["LED R", "LED Y", "LED G"][i],
            "y",
            40,
            0.23,
        )
# Ethernet adapter and three rear panel reservations
grp = eth
plank("Adapter   /   envelope", (50, 17.8, 42), 25, 26, "Ethernet pcb")
for x in (40.4, 59.6):
    for z in (31.8, 52.2):
        hole_vert(x, 17.8, z)
text("M12   /   GbE", (53.6, 18.64, 49.7), 1.9, face="front")
text("MDI", (53.6, 18.64, 34.93), 1.55, face="front")
for title, (x, z) in axes.items():
    grp = eth if title == "ethernet" else port
    solid(
        "Panel flange   /   " + title, (x, 4.3, z), (21.8, 0.6, 21.8), "Aluminum", 0.95
    )
    for y0, y1, r, m, n in [
        (4.6, 5, 10.6, "Grip", 72),
        (5, 6.4, 11.1, "Edge alloy", 6),
        (6.4, 7.4, 9.5, "Nickel dark", 72),
        (7.4, 11.5, 8.8, "Aluminum", 72),
        (11.5, 15.9, 8.05, "Basalt", 64),
        (-1.25, 0, 10.4, "Edge alloy", 64),
        (-2.1, -1.25, 7.84, "Grip", 64),
        (-9.6, -2.1, 5.98, "Steel", 64),
        (-10, -9.6, 5.7, "Edge alloy", 64),
        (-10.10, -10, 5.16, "Thermoset", 64),
    ]:
        cyl("M12   /   " + title, (x, (y0 + y1) / 2, z), r, y1 - y0, m, "y", n, 0.14)
    for i in range(8):
        cyl(
            "Thread crest",
            (x, -2.63 - 0.91 * i, z),
            6.25,
            0.54,
            "Edge alloy",
            "y",
            64,
            0.19,
        )
    for i in range(3):
        cyl(
            "Retention groove",
            (x, 7.82 + i * 1.5, z),
            8.92,
            0.58,
            "Steel",
            "y",
            64,
            0.17,
        )
    if title == "ethernet":
        solid(
            "Integrated magnetics • provisional",
            (x, 14.8, z),
            (17.6, 4.4, 16.75),
            "Thermoset",
            0.9,
        )
        for rot in [0, pi / 2]:
            solid(
                "X-key divider",
                (x, -10.34, z),
                (0.43, 0.47, 8.48),
                "Steel",
                0.09,
                (0, rot + pi / 4, 0),
            )
        for i in range(8):
            a = (2 * i + 1) * pi / 8 - pi / 4
            cyl(
                "M12 eight-contact envelope",
                (x + 3.48 * sin(a), -10.23, z + 3.48 * cos(a)),
                0.48,
                0.22,
                "Gilded",
                "y",
                20,
                0.05,
            )
    else:
        cyl("Unassigned end cap", (x, -10.33, z), 4.65, 0.40, "Port face", "y", 56, 0.1)
        text("IN" if x > 50 else "OUT", (x, -10.57, z), 2.55, "Silk", face="back")


# Read the actual submitted placement. No synthetic support circuits on peer boards.
with (ROOT / "board.csv").open() as handle:
    board = {r["ref"]: r for r in csv.DictReader(handle)}


def xz(ref):
    return tuple(float(board[ref][f"case_{d}_mm"]) for d in "XZ")


def dims(ref):
    return tuple(float(board[ref]["courtyard_" + d + "_mm"]) for d in "wh")


grp = main
for ref, row in board.items():
    if not ref.startswith(("CC", "R")):
        continue
    x, z = xz(ref)
    w, d = dims(ref)
    sign = 1 if row["face"] == "F" else -1
    y = 85 if sign == 1 else 83.4
    if w > d:
        w = min(w, 0.97)
        d = min(d, 0.43)
    else:
        d = min(d, 0.97)
        w = min(w, 0.43)
    h = min(w, d)
    for i in [0, 1, -1]:
        k = 0.56 if not i else 0.22
        color = "Steel" if i else "Apricot" if ref.startswith("CC") else "Thermoset"
        pos = (
            x + 0.39 * i * w if w > d else x,
            y + sign * h / 2,
            z + 0.39 * i * d if d > w else z,
        )
        solid(ref, pos, (w * k if w > d else w, h, d * k if d > w else d), color, 0.027)
for ref, label in [("U1", "STM32N657"), ("U2", "PSRAM"), ("U3", "NOR"), ("U4", "PHY")]:
    w, d = dims(ref)
    h = float(parts[ref]["height_mm"])
    x, z = xz(ref)
    if ref == "U4":
        w = d = 5
        for i in range(10):
            u = (i - 4.5) * 0.4
            for k in [-1, 1]:
                solid(
                    "QFN lead",
                    (x + u, 85.06, z + 2.58 * k),
                    (0.21, 0.12, 0.57),
                    "Al",
                    0.027,
                )
                solid(
                    "QFN lead",
                    (x + 2.58 * k, 85.06, z + u),
                    (0.57, 0.12, 0.21),
                    "Al",
                    0.027,
                )
    solid(ref + "  /  " + label, (x, 85 + h / 2, z), (w, h, d), "Dark chip", 0.13)
    text(
        label,
        (x, 85 + h + 0.019, z),
        1.69 if ref == "U1" else 1.1,
        "Silk muted",
        face="front",
    )
    if ref == "U1":
        text(
            "STMICROELECTRONICS",
            (x, 85 + h + 0.02, z - 2.5),
            0.72,
            "Silk muted",
            face="front",
        )
        text("N6", (x, 85 + h + 0.02, z + 2.5), 1.5, "Silk muted", face="front")
    sign = 1 if ref == "U2" else -1
    cyl(
        "A1",
        (x + sign * (w / 2 - 0.66), 85 + h + 0.02, z - sign * (d / 2 - 0.66)),
        0.24,
        0.04,
        "Silk muted",
        "y",
        24,
        0.01,
    )
for n in ["J7", "J8"]:
    x, z = xz(n)
    for i in range(5 if n == "J7" else 4):
        for off in (-0.635, 0.635) if n == "J7" else (0,):
            cyl(
                n + "   /   service pad",
                (
                    x + (i - 2) * 1.27 if n == "J7" else x + (i - 1.5) * 1.64,
                    85.03,
                    z + off,
                ),
                0.48,
                0.06,
                "Gilded",
                "y",
                28,
                0.01,
            )


def silk(t, x, z, sz=1.4):
    text(t, (x, 85.031, z), sz, "Silk", face="front")


for t, x, z in [
    ("SWD    •    UART", 70.45, 49.4),
    ("USB-C   /   HS", 38, 42.65),
    ("SD", 58, 35.96),
    ("J4   /   MDI", 21.2, 31.1),
    ("J5", 76.5, 39.5),
    ("J6", 73.5, 23.2),
    ("U1", 46.3, 17.9),
]:
    silk(t, x, z)
silk("TnK   /   MAIN", 31.7, 15.3, 2.65)
silk("STM32N6     •     REV 1", 31.7, 12.6, 1.31)
for x in [34.5, 49.5]:
    solid("Print", (x, 85.022, 9.35), (14.2, 0.025, 0.15), "Silk muted", 0.01)
for x in [46, 48, 50]:
    cyl("Test datum", (x, 85.012, 48.6), 0.53, 0.024, "Gilded", "y", 28, 0.01)
x, z = xz("J2")
w, d = dims("J2")
solid("J2   /   USB-C", (x, 86.63, z), (w, 3.26, d), "Steel", 0.89)
solid(
    "J2   /   shell opening",
    (x, 86.63, z + d / 2 + 0.004),
    (8.45, 2.63, 0.008),
    "Cavity",
    0.003,
)
solid("USB tongue", (x, 86.63, z + d / 2 + 0.012), (6.6, 0.62, 0.008), "Grip", 0.003)
for i in range(12):
    solid(
        "Type-C contact",
        (x + (i - 5.5) * 0.5, 86.63, z + d / 2 + 0.02),
        (0.19, 0.39, 0.008),
        "Gilded",
        0.003,
    )
x, z = xz("J3")
w, d = dims("J3")
solid("J3   /   socket", (x, 85.88, z), (w, 1.76, d), "Cavity", 0.23)
solid("Steel lid", (x, 86.88, z), (w, 0.24, d), "Al", 0.11)
for sign in [-1, 1]:
    solid("Retainer", (x + sign * 7.22, 86, z), (0.36, 2, d), "Steel", 0.09)
    solid(
        "Card spring",
        (x + sign * 3.71, 87.016, z + 3),
        (0.72, 0.032, 4.71),
        "Steel",
        0.02,
    )
for i in range(4):
    solid(
        "Louver",
        (x + (i - 1.5) * 2.36, 87.013, z - 3.66),
        (0.73, 0.026, 1.9),
        "Cavity",
        0.01,
    )


# Contacts are schematic visual cues. The board models reserve the full swept area.
def mezzanine(name, group, x, y, z, side, vertical, header):
    global grp
    grp = group

    def piece(title, u, h, v, l, d, w, col, r=0.09):
        xx, zz = (x + v, z + u) if vertical else (x + u, z + v)
        solid(
            name + "  /  " + title,
            (xx, y + side * h, zz),
            (w, d, l) if vertical else (l, d, w),
            col,
            r,
        )

    if header:
        piece("Header base", 0, 1.9, 0, 18.7, 3.8, 6.6, "Thermoset", 0.22)
        piece("Shroud", 0, 5, 0, 15.4, 2.4, 6.35, "Grip", 0.15)
        piece("Tongue", 0, 8.525, 0, 12.9, 4.65, 2.2, "Charcoal", 0.22)
        for k in [-1, 1]:
            for i in range(10):
                piece(
                    "Signal",
                    0.5 * (i - 4.5),
                    8.49,
                    1.11 * k,
                    0.25,
                    4.24,
                    0.085,
                    "Gilded",
                    0.025,
                )
            for p in [-1, 1]:
                piece("Tab", k * 7.85, 1.84, p * 3.3, 1.19, 3.42, 0.75, "Al", 0.04)
    else:
        piece("Floating socket", 0, 1.17, 0, 21, 2.34, 10.5, "Thermoset", 0.34)
        for k in [-1, 1]:
            piece("Receptacle rim", 0, 4.07, 2.74 * k, 16.66, 3.46, 2.44, "Grip", 0.2)
            piece("End guide", k * 7.64, 4.07, 0, 1.37, 3.46, 3.1, "Grip", 0.18)
            for i in range(10):
                piece(
                    "Contact",
                    0.5 * (i - 4.5),
                    4.03,
                    1.47 * k,
                    0.25,
                    3.22,
                    0.09,
                    "Gilded",
                    0.025,
                )
            for p in [-1, 1]:
                piece(
                    "Terminal",
                    k * 9.28,
                    1.23,
                    p * 3.47,
                    0.86,
                    2.44,
                    1.32,
                    "Steel",
                    0.07,
                )
    for k in [-1, 1]:
        for i in range(10):
            piece(
                "SMT",
                0.5 * (i - 4.5),
                0.25,
                k * (3.54 if header else 5.04),
                0.27,
                0.5,
                0.52,
                "Al",
                0.03,
            )


for n, entry in s["mates"].items():
    x, z = entry["xz"]
    upper, lower = entry["boards"]
    for card, side in [(upper, -1), (lower, 1)]:
        y = s["boxes"][card][int(side == 1)][1]
        mezzanine(
            n,
            {"Main": main, "Safety": safe, "Power": pwr}[card],
            x,
            y,
            z,
            side,
            n == "J10",
            card != "Safety",
        )


# Flexes follow actual circular return paths between the two socket mouths.
def ribbon(ref, route, col):
    w = route["width"]
    ht = route["thickness"]
    vs = []
    faces = []
    for i, (p, q) in enumerate(
        zip(return_bend(route, -ht / 2), return_bend(route, ht / 2))
    ):
        for (x, y, z), sign in [(p, -1), (p, 1), (q, 1), (q, -1)]:
            vs.append((x, -y, z + sign * w / 2))
        if i > 0:
            for j in range(4):
                a = (i - 1) * 4 + j
                b = (i - 1) * 4 + (j + 1) % 4
                faces.append((a, b, b + 4, a + 4))
    faces.extend([(3, 2, 1, 0), tuple(range(len(vs) - 4, len(vs)))])
    me = B.meshes.new(ref + " flexible circuit")
    me.from_pydata(vs, [], faces)
    me.update()
    me.materials.append(M[col])
    makeobj(ref + "  /  flex", me, (0, 0, 0))
    for scale in [-1, 1]:
        wire(
            "Coverlay edge",
            [
                (x, y, z + scale * (w / 2 - 0.39))
                for x, y, z in return_bend(route, ht / 2)
            ],
            0.083,
            "Flex copper",
        )


for ref, material in [("J4", "Teal flex"), ("J5", "Ribbon")]:
    path = s["loops"][ref]
    x, z = xz(ref)
    sx = 1 if ref == "J5" else -1
    w, h = dims(ref)
    yhigh = 2.5 if ref == "J4" else 2.05
    grp = main
    solid(
        ref + "   /   socket", (x, 85 + yhigh / 2, z), (w, yhigh, h), "White plug", 0.21
    )
    solid(
        "Latch",
        (x + sx * (w / 2 - 0.61), 85 + yhigh - 0.12, z),
        (1.13, 0.36, h - 0.8),
        "Grip",
        0.08,
    )
    count = 15 if ref == "J4" else 22
    for i in range(count):
        solid(
            "ZIF termination",
            (
                x - sx * (w / 2 - 0.5),
                85 + yhigh + 0.031,
                z + (i - (count - 1) / 2) * 0.5,
            ),
            (0.69, 0.062, 0.26),
            "Al",
            0.012,
        )
    for k in [-1, 1]:
        solid(
            "Latch hold",
            (x, 85.29, z + k * (h / 2 - 0.37)),
            (w - 0.34, 0.58, 0.74),
            "Al",
            0.08,
        )
    grp = opt if ref == "J5" else eth
    u, v, _ = path["end"]
    solid(
        ref + "  /  carrier socket",
        (u - sx * 2.4, 95.9 if ref == "J5" else 19.85, z),
        (4.8, 2.2 if ref == "J5" else 2.5, h),
        "White plug",
        0.14,
    )
    grp = j5 if ref == "J5" else j4
    ribbon(ref, path, material)
grp = main
x, z = xz("J6")
solid("J6  /  LED socket", (x, 87.1, z), (4.95, 4.2, 8.25), "White plug", 0.18)
solid("Socket well", (x, 89.2, z), (3.33, 0.055, 6.14), "Thermoset", 0.027)
for i in range(4):
    solid(
        "LED terminal",
        (x, 89.26, z + (i - 1.5) * 1.25),
        (1.26, 0.11, 0.32),
        "Gilded",
        0.04,
    )
grp = opt
solid("LED carrier inlet", (52, 95.75, z), (4.5, 2.5, 7.2), "White plug", 0.23)
grp = j5
solid("J6  /  plug", (x, 90.1, z), (3.82, 1.8, 6.44), "White plug", 0.24)
for i, m in enumerate(["Charcoal", "Vermilion", "LED", "Moss"]):
    zi = z + (i - 1.5) * 1.25
    wire(
        "J6   /   wire",
        [
            (x, 91, zi),
            (x - 1.5, 92.76, zi),
            (65, 93.52, zi),
            (56, 92.6, zi),
            (52, 94.5, zi),
        ],
        0.41,
        m,
        True,
    )
for group, y, factor in [(main, 83.4, -1), (pwr, 57.8, 1)]:
    grp = group
    solid(
        "J9   /   side entry",
        (78, y + 3.9 * factor, 26),
        (8.8, 7.8, 8.2),
        "Harwin",
        0.4,
    )
    solid("Latch", (78, y + 7.92 * factor, 26), (6, 0.24, 3.6), "Basalt", 0.08)
    grp = j9
    solid(
        "J9   /   cable plug",
        (84.2, y + 3.9 * factor, 26),
        (3.6, 5.5, 7),
        "Thermoset",
        0.34,
    )
for k in [-1, 1]:
    for i in [-1, 0, 1]:
        wire(
            "J9   /   5 V and return",
            [
                (x, y, z + i * 1.25)
                for x, y, z in return_bend(s["loops"]["J9"], k * 0.66)
            ],
            0.51,
            "Vermilion" if k > 0 else "Charcoal",
        )
grp = field
for x in (17, 83):
    for sign in [-1, 1]:
        cyl(
            "Field termination   /   open",
            (x + sign * 2.15, 16.25, 42),
            1.22,
            0.76,
            "Grip",
            "y",
        )
# Separate, chassis-supported thermal path. Only the soft pad contacts U1.
cooling = coll("17   Heat spreader   /   rear contact")
grp = cooling
for name, (lo, hi) in s["cooling"].items():
    pt = tuple((a + b) * 0.5 for a, b in zip(lo, hi))
    size = tuple(b - a for a, b in zip(lo, hi))
    solid(
        "Thermal " + name, pt, size, "Light pipe" if name == "pad" else "Copper", 0.11
    )
# Studio
grp = studio
solid("Backdrop", (50, 60, -1.12), (2100, 2100, 2), "Studio", 0.3)


def aim(ob, where):
    ob.rotation_euler = (world(where) - ob.location).to_track_quat("-Z", "Y").to_euler()
    return ob


def panel(name, center, power, size, target, col):
    a = B.lights.new(name, "AREA")
    a.energy = power
    a.shape = "DISK"
    a.size = size
    a.color = col
    return aim(makeobj(name, a, center), target)


panel("Key   /  diffuser", (-85, 22, 200), 350000, 130, (50, 54, 21), (1, 0.96, 0.90))
panel("Fill   /   optics", (190, 220, 120), 295000, 113, (50, 66, 35), (0.86, 0.94, 1))
panel("Rear   /   rim", (160, -21, 94), 166000, 91, (60, 40, 21), (0.89, 0.94, 1))
panel("Fill   /   left", (-76, 172, 77), 74500, 91, (43, 80, 29), (1, 0.96, 0.95))
S.world = B.worlds.new("Neutral")
S.world.use_nodes = True
bg = S.world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.77, 0.85, 1, 1)
bg.inputs[1].default_value = 0.365
S.render.engine = "CYCLES"
S.cycles.use_denoising = True
S.cycles.max_bounces = 8
S.cycles.diffuse_bounces = 3
S.render.image_settings.file_format = "PNG"
S.render.image_settings.color_mode = "RGB"
S.render.image_settings.color_depth = "8"
S.render.resolution_percentage = 100
S.view_settings.view_transform = "AgX"
S.view_settings.look = "AgX - Medium High Contrast"
S.view_settings.exposure = 0.1
S.view_settings.gamma = 1
S.render.film_transparent = False
S.render.use_compositing = False
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    S.cycles.device = "GPU" if any(d.use for d in prefs.devices) else "CPU"
except TypeError:
    S.cycles.device = "CPU"
S.cycles.samples = 5 if DRAFT else int(os.getenv("TNK_SAMPLES", "32"))
S.cycles.preview_samples = 8


# Use linked objects for the cartridge. Move the outer sleeve toward the lens
# in scene 02 and retain an assembled scene at the native datum.
def scene(name, camera, target, width, ratio, housing_offset):
    if housing_offset is None:
        sc = S
    else:
        sc = B.scenes.new(name)
        for co in list(S.collection.children):
            if co != case:
                sc.collection.children.link(co)
        tube = coll("Housing   /   " + name, sc.collection)
        for ob in list(case.objects):
            copy = ob.copy()
            copy.location.y -= housing_offset
            tube.objects.link(copy)
        sc.world = S.world
        sc.unit_settings.system = "METRIC"
        sc.unit_settings.scale_length = 0.001
        sc.unit_settings.length_unit = "MILLIMETERS"
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = S.view_settings.look
        sc.view_settings.exposure = 0.1
        sc.render.engine = "CYCLES"
        for key in [
            "device",
            "samples",
            "use_denoising",
            "max_bounces",
            "diffuse_bounces",
        ]:
            setattr(sc.cycles, key, getattr(S.cycles, key))
    data = B.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = width
    data.clip_start = 0.1
    data.clip_end = 2000
    camera_ob = aim(
        makeobj(name, data, Vector(target) + Vector(camera), co=studio), target
    )
    sc.camera = camera_ob
    sc.render.resolution_x = 980 if DRAFT else 2180
    sc.render.resolution_y = round(sc.render.resolution_x / ratio)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.use_compositing = False
    sc["Housing offset Y"] = housing_offset if housing_offset is not None else "Hidden"
    return sc


def isolate(sc, keep):
    for group in list(sc.collection.children):
        if group not in keep + [studio]:
            sc.collection.children.unlink(group)
    sc["Housing offset Y"] = "Hidden"


def displace(sc, group, offset, label):
    layer = coll(label, sc.collection)
    for ob in group.objects:
        new = ob.copy()
        new.location.y -= offset
        layer.objects.link(new)
    return layer


cam1 = scene(S.name, (-243, 132, 159), (50, 51, 32), 190, 1.42, None)
cam2 = scene(
    "02   Sleeve and frame",
    (295, -168, 161),
    (50, 104, 28),
    290,
    1.76,
    s["service_travel"],
)
cam3 = scene("03   Closed camera", (240, 175, 118), (50, 59, 26), 192, 1.5, 0)
cam4 = scene(
    "04   Internal service",
    (-162, 75, 188),
    (50, 78, 38),
    158,
    1.39,
    s["service_travel"],
)
grp = coll("Service tool   /   nominal overmould", cam4.collection)
tool = s["j2_tool"]
x, y, z = tool["xyz"]
w, d, h = (tool[t] for t in ["width", "depth", "height"])
solid("Service tool", (x, y, z + h / 2 - 1.15), (w, d, h - 2.3), "Vermilion", 1.23)
solid("Tool collar", (x, y, z + h - 1.15), (w, d, 2.3), "Grip", 0.72)
cyl("Strain relief", (x, y, z + h + 2.5), 2.85, 5, "Basalt", "z")
wire(
    "USB cable end",
    [(x, y, z + h + 5), (x, y, z + h + 14), (x - 3, y, z + h + 22)],
    2.22,
    "Grip",
    True,
)
text("USB", (x, y + d / 2 + 0.04, z + 8.5), 3.42, "White", face="front")
cam5 = scene("05   Main component side", (0, 255, 46), (50, 85, 30), 88, 1.46, 0)
isolate(cam5, [main])
cam6 = scene("06   Exploded modules", (285, 155, 173), (50, 78, 28), 211, 1.74, 0)
isolate(cam6, [])
for i, (label, group, offset) in enumerate(
    [
        ("Power", pwr, -40.5),
        ("A", spacers[0], -27),
        ("Safety", safe, -13.5),
        ("B", spacers[1], 0),
        ("Main", main, 13.5),
        ("C", spacers[2], 27),
        ("Optics", opt, 40.5),
    ]
):
    displace(cam6, group, offset, "Exploded   /   " + label)
cam7 = scene("07   Board to board", (-254, -123, 119), (50, 71, 28), 177, 1.82, 0)
isolate(cam7, [])
for group, off, label in [
    (main, 40, "Main back"),
    (safe, 0, "Safety back"),
    (pwr, -40, "Power back"),
]:
    displace(cam7, group, off, "Mates   /   " + label)
cam8 = scene("08   Assembled module", (258, 171, 165), (50, 86, 32), 126, 1.31, 0)
isolate(cam8, [main, safe, pwr, opt, *spacers, fast, j5, j9, mount])
# Extract just the tapped receiving bars, without rear rails, for the module detail.
cam8.collection.children.unlink(mount)
bar_detail = coll("Tapped bars   /   detail", cam8.collection)
for ob in mount.objects:
    if ob.name.startswith("Tapped bar"):
        bar_detail.objects.link(ob)
# A second bench view rotates the complete subassembly as one rigid body so
# the optical axis is vertical. The production assembly remains in scenes 1–4.
cam9 = scene("09   Bench • lens up", (154, 228, 197), (50, 61, 24), 119, 1.18, 0)
isolate(cam9, [])
bench = coll("Module viewed on bench", cam9.collection)
bpy.context.view_layer.update()
spin = (
    Matrix.Translation(world((50, 61, 0)))
    @ Matrix.Rotation(-pi / 2, 4, "X")
    @ Matrix.Translation(-world((50, 51.2, 30)))
)
for group in [main, safe, pwr, opt, *spacers, fast, j5, j9, bar_detail]:
    for ob in group.objects:
        cp = ob.copy()
        bench.objects.link(cp)
        cp.matrix_world = spin @ ob.matrix_world
cam10 = scene(
    "10   Heat path to rear panel", (245, 106, 130), (50, 48, 29), 180, 1.52, 0
)
isolate(cam10, [main, port, cooling, mount])
# Only scenes 01–04 are assembly views. Detached views hide cables and mounting hardware selectively.
moving = C.new("Traveling cartridge")
for co in [
    main,
    safe,
    pwr,
    opt,
    eth,
    port,
    j4,
    j5,
    j9,
    j10,
    field,
    cooling,
    mount,
    *spacers,
    fast,
]:
    moving.children.link(co)
for sc in (cam1, cam2, cam3, cam4):
    sc.collection.children.link(moving)
    for co in moving.children:
        sc.collection.children.unlink(co)
    sc["Motion"] = "All boards and the rear panel withdraw as one unit."
S.collection.children.unlink(case)
B.collections.remove(case)
jobs = [
    (cam1, "frame"),
    (cam2, "withdrawn"),
    (cam3, "housing"),
    (cam4, "service"),
    (cam5, "controller"),
    (cam6, "exploded"),
    (cam7, "mates"),
    (cam8, "stack"),
    (cam9, "bench"),
    (cam10, "cooling"),
]
for sc, key in jobs:
    if os.getenv("VIEW") and key not in os.environ["VIEW"].split(","):
        continue
    sc.render.filepath = str(IMAGES / (key + ".png"))
    bpy.ops.render.render(write_still=True, scene=sc.name)
for sc, key in jobs:
    sc.cycles.device = "CPU"
    sc.render.filepath = "//" + key + "-"
    for layer in sc.view_layers:
        layer.layer_collection.children[studio.name].hide_viewport = True
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        v = area.spaces.active
        v.shading.type = "SOLID"
        v.shading.color_type = "MATERIAL"
        v.shading.light = "STUDIO"
        v.shading.show_cavity = True
        v.shading.cavity_type = "WORLD"
        v.overlay.show_overlays = False
        v.region_3d.view_location = world((50, 51, 28))
        v.region_3d.view_rotation = S.camera.rotation_euler.to_quaternion()
        v.region_3d.view_distance = 173
        v.region_3d.view_perspective = "ORTHO"
        v.clip_end = 2000
B.orphans_purge(do_recursive=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "transverse.blend"), compress=True)
