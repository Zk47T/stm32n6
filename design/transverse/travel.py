"""Verify the saved Blender cartridge against the nominal constant-section sleeve.

Run in Blender 4.3 with --background --factory-startup --python-exit-code 1
--python design/transverse/travel.py or use the bpy Python package.
"""

import json
import math
import os
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
config = json.loads((HERE / "layout.json").read_text())
model = Path(os.getenv("TNK_MODEL", HERE / "transverse.blend")).resolve()
bpy.ops.wm.open_mainfile(filepath=str(model))
scene = {int(s.name[:2]): s for s in bpy.data.scenes}
travel = config["service_travel"]
if json.loads(scene[1]["Packaging input"]) != config:
    raise ValueError("Blender model is stale")
if [scene[n]["Housing offset Y"] for n in (3, 2, 4)] != [0, travel, travel]:
    raise ValueError("Unexpected housing motion")


def geometry(index):
    sc = scene[index]
    bpy.context.window.scene = sc
    graph = bpy.context.evaluated_depsgraph_get()
    for obj in sc.objects:
        co = obj.users_collection[0].name
        if co.startswith("14 ") or obj.type not in ("MESH", "CURVE", "FONT"):
            continue
        ob = obj.evaluated_get(graph)
        mesh = ob.to_mesh()
        if not mesh or not mesh.vertices:
            ob.to_mesh_clear()
            continue
        a = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
        mesh.vertices.foreach_get("co", a)
        mat = np.array(ob.matrix_world)
        xyz = (a.reshape(-1, 3) @ mat[:3, :3].T + mat[:3, 3]) * (1, -1, 1)
        ob.to_mesh_clear()
        yield obj, xyz


def bounds(xyz):
    return (xyz.min(0), xyz.max(0))


def bore(xyz):
    # Inner corners of the sleeve are chamfered 3.5 mm. Check all eight
    # half-spaces of the convex bore on evaluated vertices, including cables.
    x, _, z = np.abs(xyz - (50, 0, 30)).T
    return min(
        (48 - x).min(), (28 - z).min(), ((48 + 28 - 3.5 - x - z) / math.sqrt(2)).min()
    )


def confirm(value, message):
    if not value:
        raise ValueError(message)


clearance = {}
lens = []
tof = []
parts = {}
fixed = {}
sleeve_found = False
frame_found = False
moving = bpy.data.collections["Traveling cartridge"].all_objects
for obj, pts in geometry(3):
    if obj.users_collection[0].name.startswith("Housing"):
        if obj.name.startswith(("Light pipe ", "Optical cover ", "ToF window ")):
            fixed[obj.name] = bounds(pts)
        if obj.name.startswith("Optical frame"):
            # The front opening contains a circle equal to the inradius.
            radial = np.linalg.norm(pts[:, [0, 2]] - (50, 30), axis=1)
            confirm(
                radial.min() >= 19.5 * math.cos(math.pi / 8) - 1e-4,
                "Optical frame aperture changed",
            )
            frame_found = True
        if obj.name.startswith("Tubular centre"):
            sleeve_found = True
            # Check the generating profile in the unmodified mesh as well.
            ring = np.array([v.co for v in obj.data.vertices][16:24])
            confirm(
                np.allclose(np.max(abs(ring[:, [0, 2]] - (50, 30)), axis=0), (48, 28)),
                "Bore dimensions changed",
            )
            confirm(
                np.allclose(abs(ring[:, [0, 2]] - (50, 30)).sum(axis=1), 72.5),
                "Corner cuts changed",
            )
        continue
    confirm(obj.name in moving, f"{obj.name} missing in moving collection")
    confirm(
        all(
            obj.name in scene[n].objects and scene[n].objects[obj.name] == obj
            for n in (1, 2, 4)
        ),
        f"{obj.name} moves separately from the cartridge",
    )
    lo, hi = bounds(pts)
    parts[obj.name] = lo, hi
    # Rear plate, its seating face and external connector noses stay behind
    # the tube mouth during the whole stroke. Include all parts entering it.
    if hi[1] <= 4.0001:
        continue
    clearance[obj.name] = bore(pts)
    if hi[1] >= 116 and obj.name.startswith(
        ("ToF flex seat", "VL53L5CX", "ToF optical")
    ):
        radial = np.linalg.norm(pts[:, [0, 2]] - config["tof"]["xz"], axis=1)
        tof.append((config["tof"]["bore"] / 2 - radial.max(), obj.name))
    elif hi[1] >= 116:
        # A circle inscribed in the opening gives a conservative radial limit.
        radial = np.linalg.norm(pts[:, [0, 2]] - (50, 30), axis=1)
        lens.append((19.5 * math.cos(math.pi / 8) - radial.max(), obj.name))

confirm(sleeve_found and frame_found and len(fixed) == 8, "Missing housing parts")
# Fixed light pipes and the window begin ahead of their moving counterparts.
# Axial distance increases during withdrawal. Compare overlapping XZ bounds.
front_gaps = {}
for name, (a, b) in fixed.items():
    pairs = [
        (a[1] - hi[1], key)
        for key, (lo, hi) in parts.items()
        if np.maximum(a - hi, lo - b)[[0, 2]].max() <= 0
    ]
    confirm(len(pairs) > 0, "No parts behind " + name)
    distance, key = min(pairs)
    confirm(distance > 0, f"{name} intersects {key}")
    front_gaps.setdefault(name.split()[0], []).append(distance)
limiter = min(clearance, key=clearance.get)
confirm(clearance[limiter] > 0, f"Sleeve collision at {limiter}")
confirm(lens and min(lens)[0] > 0, f"Front aperture interference {min(lens)}")
# A straight withdrawal keeps X and Z constant. Once a mesh has cleared the
# front aperture, the same bore constraint holds until it exits at the rear.
confirm(max(b[1] for _, b in parts.values()) - 120 < 4, "Insufficient removal distance")
confirm(
    all(
        any(key in n for n in clearance)
        for key in [
            "J2 ",
            "J4 ",
            "J5 ",
            "J9 ",
            "J10 ",
            "PS1 ",
            "Guide",
            "Tapped bar",
            "Main  /",
            "Safety  /",
            "Power  /",
            "Optics  /",
        ]
    ),
    "Missing part group",
)
checks = []
for obj, pts in geometry(4):
    if not obj.users_collection[0].name.startswith("Service tool"):
        continue
    lo, hi = bounds(pts)
    # The full axial service sweep of each tool box must be behind the tube
    # and clear the other solids. J2 face details stand in for engagement.
    if obj.type != "FONT":  # Exclude the raised presentation lettering from the tool envelope.
        checks.append(travel + 4 - hi[1])
    hi[2] += config["j2_tool"]["stroke"]
    for name, (a, b) in parts.items():
        if name.startswith(("J2 ", "Type-C contact", "USB tongue")):
            continue
        confirm(
            np.maximum(lo - b, a - hi).max() > 0,
            f"{obj.name} in service path vs {name}",
        )
confirm(checks and min(checks) > 0, "Tool not clear of rear lip")
confirm(abs(min(checks) - 13.87) < 0.01, "Service lead shape differs from study")
confirm(tof and min(tof)[0] > 0, "ToF opening conflict")
confirm(abs(min(front_gaps["ToF"]) - 0.3) < 0.001, "ToF gap changed")
for name, count, length in [("12 mm spacer", 12, 12), ("M2 shank", 4, 45)]:
    selected = [(a, b) for n, (a, b) in parts.items() if n.startswith(name)]
    confirm(
        len(selected) == count
        and all(abs(b[1] - a[1] - length) < 0.001 for a, b in selected),
        name,
    )
    for x, z in config["hole_xz"]:
        confirm(
            sum(np.allclose(((a + b) * 0.5)[[0, 2]], [x, z]) for a, b in selected)
            == count // 4,
            "Mount axis",
        )
for name in ["Main", "Safety", "Power", "Optics"]:
    lo, hi = parts[name + "  /  PCB"]
    dims = config["boxes"][name]
    confirm(np.allclose([lo[1], hi[1]], [dims[0][1], dims[1][1]]), name + " station")
print(
    "Checked four M2 through axes, twelve 12 mm spacers, four laminate stations and two front apertures."
)
print(
    f"Checked {len(clearance)} inboard solids through 0–120 mm of straight withdrawal."
)
print(f"Smallest nominal sleeve margin {clearance[limiter]:.3f} mm at {limiter}.")
print(f"Minimum radial margin to inscribed front opening {min(lens)[0]:.3f} mm.")
print(f"Fixed light pipes to moving parts {min(front_gaps['Light']):.3f} mm minimum.")
print(f"Optical cover to moving lens {min(front_gaps['Optical']):.3f} mm minimum.")
print(
    f"At {travel} mm withdrawal, {len(checks)} service tool objects clear the lip by at least {min(checks):.3f} mm."
)
print(
    f"ToF to fixed cover {min(front_gaps['ToF']):.3f} mm. Radial clearance at ToF opening {min(tof)[0]:.3f} mm."
)
print(
    "Envelope check only. No tolerance stack, fastener removal, seal, latch or mating verification."
)
