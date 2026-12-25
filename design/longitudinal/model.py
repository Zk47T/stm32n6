"""Render the vertical-card concept from the repository root with Blender 4.3.
Use a Python environment with bpy or blender -b -t 8 --python model.py.
The instrument is in millimetres. The complete cartridge withdraws with the back plate.
Pass DRAFT=1 for a low resolution preview and TNK_OUT to override the output directory.
"""

import csv
import json
import os
from math import cos, pi, sin
from pathlib import Path

import bpy

# Blender registers bmesh and mathutils only after importing bpy.
# isort: split
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
OUT = Path(os.getenv("TNK_OUT", ROOT))
IMAGES = Path(os.getenv("TNK_OUT", ROOT.parents[1] / "img"))
IMAGES.mkdir(parents=True, exist_ok=True)
DRAFT = bool(os.getenv("DRAFT"))
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
B = bpy.data
S = bpy.context.scene
C = B.collections
S.name = "01   Open cartridge"
S["Datum"] = "mm. (X,Y,Z) in the study maps to Blender (X,-Y,Z). Lens at +Y."
S["Purpose"] = "Upright PCB and interface envelopes only. No validated mechanical or electrical release."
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
safe = coll("02   Safety   •   outline only")
pwr = coll("03   Power   •   outline only")
eth = coll("04   ETHERNET   •   port adapter and M12")
opt = coll("05   OPTICS   •   carrier and lens reservation")
port = coll("06   FIELD PORTS   •   M12 envelope study")
j9 = coll("07   J9   •   5 V input harness")
j10 = coll("08   J10   •   Safety signal harness")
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
                bm, geom=list(bm.edges), offset=min(rad, min(size) * 0.48), segments=3, affect="EDGES"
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
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n, radius1=r, radius2=r, depth=h)
        if b:
            bmesh.ops.bevel(
                bm,
                geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 0.01],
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
    return makeobj(name, cache[key], p, ((pi / 2 if axis == "y" else 0), (pi / 2 if axis == "x" else 0), 0))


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
assert s["boxes"]["Optics"] == [[21, 97, 10], [79, 98.6, 50]]
assert s["boxes"]["Ethernet"] == [[37.5, 17, 29], [62.5, 18.6, 55]]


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
            (50 + aperture * cos((i - 2.5) * pi / 4), 30 + aperture * sin((i - 2.5) * pi / 4))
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
        cyl("Light pipe   /   provisional", (x, 110.0, z), 1.65, 18.0, "Light pipe", "y", 48, 0.09)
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
window = mat("Cover glass", "dceef6", 0.01, 0.038)
shader = window.node_tree.nodes["Principled BSDF"]
shader.inputs["Transmission Weight"].default_value = 0.94
shader.inputs["IOR"].default_value = 1.3
cyl("Optical cover   /   provisional", (50, 119.28, 30), 17.90, 0.90, "Cover glass", "y", 96, 0.13)
for x in (7, 93):
    for z in (7, 53):
        cyl("Front fixing", (x, 120.001, z), 2.3, 0.002, "Steel", "y", 48)
        cyl("Hex socket", (x, 120.006, z), 1.14, 0.004, "Cavity", "y", 6)
for x, sgn in [(0, -1), (100, 1)]:
    for z in (8, 52):
        solid("Longitudinal reveal", (x + sgn * 0.0025, 60, z), (0.005, 99, 1.26), "Rib", 0.02)
    for y in (11, 109):
        for z in (13, 47):
            cyl("Fastener recess", (x + sgn * 0.003, y, z), 1.75, 0.006, "Basalt", "x")
            cyl("Fastener", (x + sgn * 0.01, y, z), 1.24, 0.008, "Steel", "x")
            cyl("Socket", (x + sgn * 0.02, y, z), 0.64, 0.008, "Grip", "x", 6)
    face = "right" if x else "left"
    text("TnK", (x + sgn * 0.009, 83 if x else 37, 32), 10, "White", face=face)
    text("EDGE  VISION", (x + sgn * 0.009, 83 if x else 37, 24.6), 2.92, "White", face=face)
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
# Guide rails and two end cross-members are reserved for the carrier.
grp = mount
for y, v in [(21, 6), (97.7, 6.5)]:
    solid("Transverse shoe", (50, y, (v + 3) / 2), (85, 5, v - 3), "Nickel dark", 0.36)
    for x in (10, 90):
        screw(x, y, v, 1.19)
for x in (11, 89):
    solid("Plate attachment", (x, 11.5, 4.5), (4.25, 15, 3), "Nickel dark", 0.27)
for name, co, detail, sub, accent in [
    ("Safety", safe, "TMS570", "OSSD   /   EDM", "Signal"),
    ("Main", main, "STM32N657", "VISION   /   GbE", "Teal wire"),
    ("Power", pwr, "24 V   IN", "5 V   /   SAFETY", "Apricot"),
]:
    (x0, y0, z0), (x1, y1, z1) = s["boxes"][name]
    assert (y0, y1, z0, z1) == (24, 94, 7, 53)
    x = (x1 + x0) / 2
    y = (y1 + y0) / 2
    z = (z1 + z0) / 2
    grp = mount
    solid("Guide   /   " + name, (x, 58, 5), (6, 76, 4), "Aluminum", 0.36)
    for sign in (-1, 1):
        solid("Rail trim", (x + sign * 2.32, 58, 7.07), (0.77, 75, 0.14), "Steel", 0.052)
        for yy in (36, 86):
            solid("End grip", (x + sign * 1.76, yy, 8.2), (1.76, 6.9, 2.4), "Basalt", 0.28)
    grp = co
    solid(name + "  /  FR4", (x, y, z), (x1 - x0 - 0.06, y1 - y0, z1 - z0), "FR4 edge", 0.22)
    for sign in (-1, 1):
        xf = x1 if sign == 1 else x0
        solid(
            name + "  /  solder mask",
            (xf - sign * 0.025, y, z),
            (0.05, y1 - y0 - 0.08, z1 - z0 - 0.08),
            name + " pcb",
            0.023,
        )
        if sign == -1 and name == "Main":
            continue
        face = "right" if sign == 1 else "left"
        xf += sign * 0.024

        def legend(t, yy, zz, sz, col="White", xf=xf, face=face):
            text(t, (xf, yy, zz), sz, col, face=face)

        def rule(yy, zz, w, h, color="Silk muted", xf=xf):
            solid("Printed keyline", (xf, yy, zz), (0.017, w, h), color, 0.006)

        legend(name.upper(), 59, 42.3, 5.55)
        legend(detail, 59, 35.9, 2.69)
        legend(sub, 59, 31.9, 2.05, accent)
        rule(59, 38.7, 24, 0.21, accent)
        for zz in (11.4, 49.95):
            rule(59, zz, 55, 0.16, accent)
        if name != "Main":
            for idx in range(3):
                rule(59 + 3.6 * (idx - 1), 22, 2.15, 4.1, accent)
        legend("ENVELOPE    /    70 × 46", 59, 15, 1.85, "Silk")
        for yy in (26.86, 91.14):
            for zz in (12, 48):
                cyl("Alignment target", (xf, yy, zz), 0.92, 0.032, "Gilded", "x", 40, 0.012)
                cyl(
                    "Alignment ring",
                    (xf + sign * 0.018, yy, zz),
                    0.51,
                    0.012,
                    name + " pcb",
                    "x",
                    40,
                    0.004,
                )
# Optical carrier and lens
grp = opt
plank("Optics carrier", (50, 97.8, 30), 58, 40, "Optics pcb")
for x in (24.4, 75.6):
    for z in (13.4, 46.6):
        hole_vert(x, 97.8, z)
# Folded optical supports bear on the end shoe and capture the low bosses.
for x in (24.4, 75.6):
    solid("Camera support", (x, 97.68, 8.25), (6.44, 4.18, 3.5), "Aluminum", 0.29)
    solid("Camera support flange", (x, 96.29, 12.5), (5.92, 1.32, 6.73), "Aluminum", 0.25)
    solid("Front clip", (x, 99.23, 12.5), (5.92, 1.15, 6.73), "Nickel dark", 0.27)
    cyl("Clamp screw", (x, 100.02, 13.4), 1.71, 0.48, "Steel", "y", 48, 0.1)
    cyl("Hex socket", (x, 100.28, 13.4), 0.84, 0.06, "Basalt", "y", 6, 0.015)
for x in (31.5, 68.5):
    solid("Optics foot", (x, 97.8, 8.25), (4, 3, 3.5), "Aluminum", 0.3)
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
    cyl("Lens • envelope", (50, (y0 + y1) / 2, 30), radius, y1 - y0, mat0, "y", 96, 0.12)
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
    pts = [(50 + rad * cos(a / 80), 117.88, 30 + rad * sin(a / 80)) for a in range(101, 166)]
    wire("Coating highlight", pts, 0.054, "Iris")
text("OPTICS", (50, 98.641, 47), 2.94, "Silk", face="front")
text("CARRIER    /    CONCEPT", (50, 98.641, 13), 1.48, "Silk muted", face="front")
for x in [27.6, 71.8]:
    for i in range(3):
        z = 23.2 + i * 6.8
        solid("Indicator island", (x, 99.28, z), (3.4, 1.29, 3.4), "White plug", 0.27)
        cyl("Indicator", (x, 100.12, z), 1.23, 0.53, ["LED R", "LED Y", "LED G"][i], "y", 40, 0.23)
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
    solid("Panel flange   /   " + title, (x, 4.3, z), (21.8, 0.6, 21.8), "Aluminum", 0.95)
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
        cyl("Thread crest", (x, -2.63 - 0.91 * i, z), 6.25, 0.54, "Edge alloy", "y", 64, 0.19)
    for i in range(3):
        cyl("Retention groove", (x, 7.82 + i * 1.5, z), 8.92, 0.58, "Steel", "y", 64, 0.17)
    if title == "ethernet":
        solid("Integrated magnetics • provisional", (x, 14.8, z), (17.6, 4.4, 16.75), "Thermoset", 0.9)
        for rot in [0, pi / 2]:
            solid("X-key divider", (x, -10.34, z), (0.43, 0.47, 8.48), "Steel", 0.09, (0, rot + pi / 4, 0))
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


def dims(ref):
    row = parts[ref]
    w, d, h = (float(row[k + "_mm"]) for k in ("width", "depth", "height"))
    if s["main_rotation"].get(ref, 0) in (-90, 90):
        w, d = d, w
    return h, w, d


yz = s["main_yz"]
mx = s["boxes"]["Main"][0][0]
assert s["plus_x"] == ["J9"]
# Selected package bodies and contact groups only. Leave the remaining PCB area blank.
grp = main
with (ROOT / "board.csv").open() as f:
    for row in csv.DictReader(f):
        ref = row["ref"]
        y, z = float(row["case_Y_mm"]), float(row["case_Z_mm"])
        if ref in yz:
            assert (y, z) == tuple(yz[ref])
            continue
        # Passive bodies are a schematic display of the bus trial and local bypasses.
        assert ref.startswith(("CC", "R"))
        sign = 1 if row["face"] == "B" else -1
        smd_x = 50 if sign == 1 else mx
        capacitor = ref.startswith("CC")
        vertical = int(float(row["kicad_deg"])) % 180 == 90
        largo = 0.61 if float(row["courtyard_w_mm"]) <= 1 and float(row["courtyard_h_mm"]) <= 1 else 1.0
        side = largo / 2

        def chip_part(
            offset, length, mat, smd_x=smd_x, sign=sign, side=side, y=y, z=z, vertical=vertical, ref=ref
        ):
            pos = (smd_x + sign * side / 2, y if vertical else y + offset, z + offset if vertical else z)
            extent = (side, side if vertical else length, length if vertical else side)
            solid(ref, pos, extent, mat, 0.034)

        chip_part(0, 0.56 * largo, "Apricot" if capacitor else "Dark chip")
        for i in [-1, 1]:
            chip_part(i * 0.39 * largo, 0.22 * largo, "Steel")
for n, label in [("U1", "STM32N657"), ("U2", "PSRAM"), ("U3", "NOR"), ("U4", "PHY")]:
    h, w, d = dims(n)
    y, z = yz[n]
    solid(n + "   /   " + label, (mx - h / 2, y, z), (h, w, d), "Dark chip", 0.13)
    text(label, (mx - h - 0.013, y, z), 1.65 if n == "U1" else 0.98, "Silk muted", face="left")
    dy, dz = {"U1": (-1, 1), "U2": (1, -1), "U3": (-1, 1), "U4": (1, 1)}[n]
    cyl(
        "Orientation dot",
        (mx - h - 0.019, y + dy * (w / 2 - 0.73), z + dz * (d / 2 - 0.73)),
        0.27,
        0.02,
        "Silk muted",
        "x",
        26,
    )
    if n != "U4":
        text(n, (mx - 0.033, y, z - d / 2 - 1.04), 1.43, "Silk", face="left")
for n in ["J7", "J8"]:
    y, z = yz[n]
    for i in range(5 if n == "J7" else 4):
        for row in (-0.635, 0.635) if n == "J7" else (0,):
            cyl(
                n + "   /   factory pads",
                (mx - 0.03, y + (i * 1.27 - 2.54 if n == "J7" else i * 1.64 - 2.46), z + row),
                0.48,
                0.06,
                "Gilded",
                "x",
                32,
                0.01,
            )
# J2 and J3 face the open service edge once the carrier has been pulled free.
h, w, d = dims("J2")
y, z = yz["J2"]
x = s["j2_tool"]["axis_x"]
end = z + d / 2
solid("J2   /   Type-C shield", (mx - h / 2, y, z), (h, w, d), "Steel", 0.82)
solid("J2   /   cavity", (x, y, end + 0.002), (2.48, 8.41, 0.004), "Cavity", 0.016)
solid("USB tongue", (x, y, end + 0.006), (0.57, 6.49, 0.004), "Basalt", 0.02)
for i in range(12):
    solid("Type-C contact", (x, y + (i - 5.5) * 0.5, end + 0.01), (0.37, 0.19, 0.004), "Gilded", 0.006)
text("J2   /   HS", (mx - 0.032, y, z - d / 2 - 1.67), 1.55, "Silk", face="left")
h, w, d = dims("J3")
y, z = yz["J3"]
end = z + d / 2
solid("J3   /   microSD chamber", (mx - h / 2, y, z), (h, w, d), "Cavity", 0.27)
solid("J3   /   spring steel", (mx - h + 0.15, y, z), (0.30, w, d), "Al", 0.09)
for sign in (-1, 1):
    solid("Retainer", (mx - h / 2, y + sign * (w - 0.33) / 2, z), (h, 0.33, d), "Steel", 0.11)
    solid("Card grip", (mx - h - 0.01, y + sign * 3.94, z + 3), (0.035, 0.84, 4.6), "Steel", 0.015)
for i in range(4):
    solid("Louver", (mx - h - 0.022, y + (i - 1.5) * 2.6, z - 4.2), (0.04, 0.71, 1.45), "Cavity", 0.015)
text("J3", (mx - 0.04, y, z - d / 2 - 1.5), 1.7, "Silk", face="left")
text("MAIN    /    STUDY", (mx - 0.03, 56, 12), 2.23, "Silk", face="left")
for n, wflex, m, co in [("J4", 8.2, "Teal flex", j4), ("J5", 11.65, "Ribbon", j5)]:
    grp = co
    y, z = yz[n]
    h, w, d = dims(n)
    p, q = s["paths"][n]
    x = p[0]
    sign = 1 if q[1] > p[1] else -1
    solid(n + "   /   flex socket", (mx - h / 2, y, z), (h, w, d), "White plug", 0.21)
    solid("ZIF bar", (mx - h + 0.26, y + sign * (w / 2 - 0.57), z), (0.53, 1.01, d - 0.73), "Grip", 0.12)
    for i in (-1, 1):
        solid("Retention", (mx - 0.23, y, z + i * (d / 2 - 0.36)), (0.46, w - 0.32, 0.71), "Steel", 0.08)
    solid("Counterpart   /   allowance", (x, q[1] - sign * 0.74, z), (2.25, 1.48, d), "White plug", 0.14)
    span = abs(q[1] - p[1]) - 1.48
    mid = p[1] + sign * span / 2
    solid(n + "   /   nominal span", (x, mid, z), (0.24, span, wflex), m, 0.055)
    for i in (-1, 1):
        solid(
            "Stiffener stripe",
            (x - 0.125, mid, z + i * (wflex / 2 - 0.44)),
            (0.022, span, 0.16),
            "Gilded",
            0.005,
        )
grp = j5
n = "J6"
y, z = yz[n]
h, w, d = dims(n)
solid("J6    /    LED", (mx - h / 2, y, z), (h, w, d), "White plug", 0.25)
solid("LED plug", (43.21, y, z), (2.18, 3.2, 6.8), "White plug", 0.22)
solid("LED carrier end", (42.8, 95.85, z), (3.4, 2.3, 6.8), "White plug", 0.24)
for i in range(4):
    zi = z + (i - 1.5) * 1.25
    wire(
        "LED wire",
        [(42.5, y, zi), (41.83, y + 0.84, zi), (42.8, 94.88, zi)],
        0.43,
        ["Charcoal", "LED", "Moss", "Vermilion"][i],
        True,
    )
# J9: two opposed plugs and six conductors, side-facing across the Main–Power bay.
grp = j9
a = s["boxes"]["Main"][1][0]
b = s["boxes"]["Power"][0][0]
ya, za = yz["J9"]
yb, zb = s["j9"]["mate_yz"]
height = s["j9"]["paired_height"]
r = s["j9"]["bend"]
h, w, d = dims("J9")
for x, y, sign in ((a, ya, 1), (b, yb, -1)):
    solid("J9   /   board connector", (x + sign * h / 2, y, za), (h, w, d), "Harwin", 0.32)
    solid("J9   /   six-way plug", (x + sign * (height - 1.9), y, za), (3.8, 4.45, 6.1), "Thermoset", 0.3)
    for i in (-1, 1):
        solid("Retainer", (x + sign * 4.11, y, za + i * 3.48), (5.3, 2.01, 0.55), "Al", 0.17)
xa = a + height
xb = b - height
xx = (xa + xb) / 2
for j in (-1, 1):
    for i in (-1, 0, 1):
        z = za + i * 1.25
        off = j * 0.65
        path = [(xa, ya + off, z)]
        for k in range(33):
            t = k * pi / 64
            path.append((xx - r + (r - off) * sin(t), ya + r - (r - off) * cos(t), z))
        for k in range(33):
            t = k * pi / 64
            path.append((xx + r - (r + off) * cos(t), yb - r + (r + off) * sin(t), z))
        path.append((xb, yb + off, z))
        wire("J9   /   regulator output and return", path, 0.51, "Vermilion" if j > 0 else "Charcoal")
for y in [ya + 10, yb - 10]:
    solid("Loom band", (xx, y, za), (2.82, 1.5, 4.22), "Grip", 0.29)
# J10: the side-entry pair loops forward of the rear plate below the M12 zones.
grp = j10
ya, z = yz["J10"]
yb, zb = s["j10"]["mate_yz"]
h, w, d = dims("J10")
assert z == zb
x1 = mx - h / 2
x2 = s["boxes"]["Safety"][1][0] + h / 2
r = s["j10"]["bend"]
yy = s["j10"]["turn_y"]
for x, y in [(x1, ya), (x2, yb)]:
    solid("J10   /   header", (x, y, z), (h, w, d), "White plug", 0.26)
    solid("J10   /   plug", (x, y - w / 2 - 1.53, z), (3.25, 3.2, 16.9), "White plug", 0.19)
    for i in range(12):
        solid(
            "Crimp window",
            (x - 1.61, y - w / 2 - 1.93, z + (i - 5.5) * 1.25),
            (0.05, 0.8, 0.61),
            "Steel",
            0.018,
        )
for i in range(12):
    zi = z + (i - 5.5) * 1.25
    path = [(x1, ya - w / 2, zi)]
    for k in range(33):
        t = k * pi / 64
        path.append((x1 - r + r * cos(t), yy - r * sin(t), zi))
    for k in range(33):
        t = k * pi / 64
        path.append((x2 + r - r * sin(t), yy - r * cos(t), zi))
    path.append((x2, yb - w / 2, zi))
    wire("J10   /   STOP and SPI", path, 0.475, ["Teal wire", "Moss", "Signal", "Charcoal"][i % 4])
for x in [x1, x2]:
    solid("Safety loom band", (x, 18.89, z), (1.44, 1.62, 15.64), "Ocean", 0.25)
grp = field
# Space reservation only. The field I/O and internal supply peer pinouts remain open.
for x in (17, 83):
    for i in (-1, 1):
        cyl("Open terminal end", (x + 2.2 * i, 16.22, 42), 1.37, 0.72, "Nickel dark", "y")
        cyl("Open lead allowance", (x + 2.2 * i, 16.61, 42), 0.86, 0.11, "Grip", "y")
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
        for key in ["device", "samples", "use_denoising", "max_bounces", "diffuse_bounces"]:
            setattr(sc.cycles, key, getattr(S.cycles, key))
    data = B.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = width
    data.clip_start = 0.1
    data.clip_end = 2000
    camera_ob = aim(makeobj(name, data, Vector(target) + Vector(camera), co=studio), target)
    sc.camera = camera_ob
    sc.render.resolution_x = 980 if DRAFT else 2180
    sc.render.resolution_y = round(sc.render.resolution_x / ratio)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.use_compositing = False
    sc["Housing offset Y"] = housing_offset if housing_offset is not None else "Hidden"
    return sc


cam1 = scene(S.name, (218, 154, 251), (50, 56, 29.5), 192, 1.26, None)
cam2 = scene("02   Slide out", (310, -172, 176), (50, 97, 29), 278, 1.76, s["service_travel"])
cam3 = scene("03   Closed", (240, 175, 118), (50, 59, 26), 192, 1.5, 0)
cam4 = scene("04   USB service", (-202, 55, 151), (49, 53, 48), 150, 1.27, s["service_travel"])
grp = coll("Service tool   /   nominal overmould", cam4.collection)
tool = s["j2_tool"]
x = tool["axis_x"]
y, z = yz["J2"]
z += dims("J2")[2] / 2
h = tool["height_z"]
solid(
    "Service tool", (x, y, z + h / 2 - 1.15), (tool["depth_x"], tool["width_y"], h - 2.3), "Vermilion", 1.24
)
solid("Tool collar", (x, y, z + h - 1.15), (tool["depth_x"], tool["width_y"], 2.3), "Grip", 0.71)
cyl("Strain relief", (x, y, z + h + 2.5), 2.85, 5, "Basalt", "z")
wire("USB cable end", [(x, y, z + h + 5), (x, y, z + h + 14), (x - 3, y, z + h + 26)], 2.22, "Grip", True)
text("USB", (x - tool["depth_x"] / 2 - 0.03, y, z + 8.52), 3.78, "White", face="left")
cam5 = scene("05   Main component side", (-252, 19, 32), (49, 55, 32), 154, 1.77, 0)
cam5["Housing offset Y"] = "Hidden along with Power and Safety PCBs"
for co in list(cam5.collection.children):
    if co not in [main, j4, j5, j9, j10, studio, opt, eth, mount, port]:
        cam5.collection.children.unlink(co)
# Linked scene collections keep all three cards, the optics, M12s, and panel together.
moving = C.new("Traveling cartridge")
for co in [main, safe, pwr, eth, opt, port, j9, j10, j4, j5, field, mount]:
    moving.children.link(co)
for sc in (cam1, cam2, cam3, cam4):
    sc.collection.children.link(moving)
    for co in moving.children:
        sc.collection.children.unlink(co)
    sc["Motion"] = (
        "Rear plate, modules and supports move together. The shell offset shows relative extraction."
    )
S.collection.children.unlink(case)
B.collections.remove(case)
jobs = [(cam1, "cassette"), (cam2, "tube"), (cam3, "closed"), (cam4, "usb"), (cam5, "main")]
for sc, key in jobs:
    if os.getenv("VIEW") and os.getenv("VIEW") != key:
        continue
    sc.render.filepath = str(IMAGES / (key + ".png"))
    bpy.ops.render.render(write_still=True, scene=sc.name)
for sc in (cam1, cam2, cam3, cam4, cam5):
    sc.cycles.device = "CPU"
    sc.render.filepath = "//" + sc.name.split()[0] + "-"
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
        v.region_3d.view_location = world((50, 59, 26))
        v.region_3d.view_rotation = S.camera.rotation_euler.to_quaternion()
        v.region_3d.view_distance = 173
        v.region_3d.view_perspective = "ORTHO"
        v.clip_end = 2000
B.orphans_purge(do_recursive=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "cassette.blend"), compress=True)
