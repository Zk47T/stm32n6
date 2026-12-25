"""Build or verify the Rev 1 transverse STEP in millimetres.

uv run --python 3.11 --with cadquery==2.6.1 design/transverse/step_assembly.py [--check]

The stationary shell and sliding cartridge are distinct STEP subassemblies.
In a STEP viewer, hide Fixed or translate Cartridge by +100 along STEP Y for
the service position. Keep the mating blocks with the assembled stack.
"""

import argparse
import csv
import itertools
import json
import math
import tempfile
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
STEP = HERE / "TNK-Rev1-transverse.step"
CHECKS = HERE / "step-checks.txt"
L = json.loads((HERE / "layout.json").read_text())
BOX = L["boxes"]
MOUNT = L["mount"]
AXES = L["hole_xz"]
TOF = L["tof"]
CARDS = ["Power", "Safety", "Main", "Optics"]
COLORS = {
    "Main": "#11655b",
    "Power": "#af561a",
    "Safety": "#1b5183",
    "Optics": "#725389",
    "Ethernet": "#287666",
    "tube": "#73897b",
    "alloy": "#85939f",
    "steel": "#c7cdd1",
    "dark": "#242932",
    "gold": "#d5a546",
    "glass": "#719aa8",
    "J4": "#009991",
    "J5": "#dd8a34",
    "J9": "#bc3928",
    "copper": "#bf7245",
    "TIM": "#b1cce0",
}
EPS = 1e-6


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def near(a, b):
    return abs(a - b) < EPS


def color(key):
    s = COLORS[key][1:]
    # STEP colors use linear values.
    return cq.Color(*[(int(s[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)])


def block(lo, hi):
    """Inputs and all design dimensions use study axes X, Y, Z."""
    x, y, z = lo
    h, k, w = hi
    return cq.Solid.makeBox(h - x, k - y, w - z, (x, -k, z))


def barrel(x, z, r, start, end):
    return cq.Solid.makeCylinder(r, end - start, (x, -start, z), (0, -1, 0))


def extrusion(profile, start, end):
    wire = cq.Wire.makePolygon([(x, -start, z) for x, z in profile], close=True)
    return cq.Solid.extrudeLinear(wire, [], (0, start - end, 0))


def profile(inset=0, bevel=4.7):
    w, _, h = L["case"]["xyz"]
    a, b, c = inset, w - inset, h - inset
    return [
        (a + bevel, a),
        (b - bevel, a),
        (b, a + bevel),
        (b, c - bevel),
        (b - bevel, c),
        (a + bevel, c),
        (a, c - bevel),
        (a, a + bevel),
    ]


def runout(spec):
    """Solid ribbon with tangent circular bends in XY and constant width along Z."""
    xa, ya, z = spec["start"]
    xb, yb, zb = spec["end"]
    lane, r, t, w = (spec[k] for k in ("lane", "radius", "thickness", "width"))
    sx, sy = (1 if lane > xa else -1), (1 if yb > ya else -1)
    xk, ya1, yb1 = lane - sx * r, ya + sy * r, yb - sy * r
    check(
        near(z, zb) and min(sx * (xk - xa), sx * (xk - xb), r - t / 2) > 0,
        "Invalid flex exit",
    )
    check(sy * (yb1 - ya1) > -EPS, "Insufficient space for tangent bends")
    # Follow the outside face and return on the inside. Distinct bend centres
    # give a straight middle section. Coincident centres give a semicircle.
    ao, ai = r + t / 2, r - t / 2

    def arc_mid(rad, yc, direction):
        q = rad / math.sqrt(2)
        return (xk + sx * q, -yc - direction * sy * q)

    wire = (
        cq.Workplane("XY", origin=(0, 0, z - w / 2))
        .moveTo(xa, -ya + sy * t / 2)
        .lineTo(xk, -ya + sy * t / 2)
    )
    wire = wire.threePointArc(arc_mid(ao, ya1, -1), (xk + sx * ao, -ya1))
    if not near(ya1, yb1):
        wire = wire.lineTo(xk + sx * ao, -yb1)
    wire = wire.threePointArc(arc_mid(ao, yb1, 1), (xk, -yb - sy * t / 2))
    wire = (
        wire.lineTo(xb, -yb - sy * t / 2)
        .lineTo(xb, -yb + sy * t / 2)
        .lineTo(xk, -yb + sy * t / 2)
    )
    wire = wire.threePointArc(arc_mid(ai, yb1, 1), (xk + sx * ai, -yb1))
    if not near(ya1, yb1):
        wire = wire.lineTo(xk + sx * ai, -ya1)
    wire = wire.threePointArc(arc_mid(ai, ya1, -1), (xk, -ya - sy * t / 2))
    shape = wire.lineTo(xa, -ya - sy * t / 2).close().extrude(w).val()
    length = abs(xk - xa) + math.pi * r + abs(yb1 - ya1) + abs(xk - xb)
    check(near(shape.Volume(), length * t * w), "Flex sweep changed volume")
    return shape


def housing(fixed, moving):
    _, depth, _ = L["case"]["xyz"]
    wall, cap = L["case"]["wall"], L["case"]["end_depth"]
    inner = profile(wall, 3.5)
    shell = extrusion(profile(), cap, depth - cap).cut(
        extrusion(inner, cap - 1, depth - cap + 1)
    )
    fixed("Sleeve", shell, "tube")
    x0, z0 = L["case"]["lens_xz"]
    aperture = [
        (
            x0 + 19.5 * math.cos((i - 2.5) * math.pi / 4),
            z0 + 19.5 * math.sin((i - 2.5) * math.pi / 4),
        )
        for i in range(8)
    ]
    frame = extrusion(profile(), depth - cap, depth).cut(
        extrusion(aperture, depth - cap - 1, depth + 1)
    )
    tx, tz = TOF["xz"]
    frame = frame.cut(barrel(tx, tz, TOF["bore"] / 2, depth - cap - 1, depth + 1))
    fixed("ToF window", barrel(tx, tz, 6.1, *TOF["window_y"]), "glass")
    fixed("Lens window", barrel(x0, z0, 17.90, 118.83, 119.73), "glass")
    for i, (x, z) in enumerate(itertools.product((27.6, 71.8), (23.2, 30, 36.8)), 1):
        frame = frame.cut(barrel(x, z, 1.86, depth - cap - 1, depth + 1))
        fixed(f"Light pipe {i}", barrel(x, z, 1.65, 101, 119.89), "glass")
        moving(f"LED {i}", barrel(x, z, 1.23, 98.6, 100.385), "gold")
    fixed("Front frame", frame, "dark")
    plate = extrusion(profile(), 0, cap)
    for key, (x, z) in L["rear_xz"].items():
        # Trial panel cutouts. Keep the mating plug and the actual keying open.
        plate = plate.cut(barrel(x, z, 7.1, -1, cap + 1))
        port = barrel(x, z, 7.0, 0, cap)
        for r, a, b in [
            (6.25, -10.53, -2.1),
            (7.84, -2.1, -1.25),
            (10.40, -1.25, 0),
            (11.10, cap, 6.4),
            (8.92, 6.4, 11.5),
            (8.05, 11.5, 15.9),
        ]:
            port = port.fuse(barrel(x, z, r, a, b))
        if key == "ETH":
            port = port.fuse(
                block((x - 8.8, 12.6, z - 8.375), (x + 8.8, 17, z + 8.375))
            )
        moving("M12 " + key, port.clean(), "steel")
    moving("Rear plate", plate, "dark")
    moving("Ethernet adapter", block(*BOX["Ethernet"]), "Ethernet")


def structure(moving):
    m = MOUNT
    for letter, x in zip("LR", sorted({pt[0] for pt in AXES})):
        a, b = m["bar_y"]
        bar = block((x - 3, a, 3), (x + 3, b, 53))
        for xx, z in AXES:
            if x == xx:
                bar = bar.cut(barrel(x, z, m["screw"] / 2, a - 1, b + 1))
        moving(f"Anchor {letter} nominal thread", bar, "alloy")
        moving(f"Foot {letter}", block((x - 3, 4, 3), (x + 3, a, 6)), "alloy")
    for name in CARDS:
        shape = block(*BOX[name])
        a, b = [pt[1] for pt in BOX[name]]
        if name == "Optics":
            for z in (7, 45):
                shape = shape.fuse(block((15, a, z), (85, b, z + 8)))
            shape = shape.fuse(block((74, a, 25), (86, b, 35))).clean()
        for x, z in AXES:
            shape = shape.cut(barrel(x, z, m["drill"] / 2, a - 1, b + 1))
        moving(name + " PCB", shape, name)
    front = BOX["Optics"][1][1]
    for i, (x, z) in enumerate(AXES, 1):
        shaft = barrel(x, z, m["screw"] / 2, front - m["length"], front)
        head = barrel(x, z, 1.9, front, front + 2)
        socket = [
            (
                x + math.cos(j * math.pi / 3) * math.sqrt(0.75),
                z + math.sin(j * math.pi / 3) * math.sqrt(0.75),
            )
            for j in range(6)
        ]
        head = head.cut(extrusion(socket, front + 1, front + 2.1))
        moving(f"H{i} M2 x 45", shaft.fuse(head), "steel")
        for lower, upper in itertools.pairwise(CARDS):
            a, b = BOX[lower][1][1], BOX[upper][0][1]
            check(near(b - a, m["spacer"]), f"Gap at {upper}")
            spacer = barrel(x, z, m["od"] / 2, a, b).cut(
                barrel(x, z, m["id"] / 2, a - 1, b + 1)
            )
            moving(f"H{i} {lower} to {upper} spacer", spacer, "gold")


def optical_parts(moving):
    x, z = L["case"]["lens_xz"]
    lens = block((x - 14, 98.6, z - 14), (x + 14, 101, z + 14))
    a = 101
    for r, b in [
        (13.25, 103.3),
        (12.7, 105.8),
        (12.1, 106.4),
        (12.8, 110.9),
        (12.2, 111.4),
        (12.8, 115.2),
        (12.6, 116.52),
        (11.6, 116.9),
        (11.3, 117.1),
        (10.5, 117.28),
        (9.6, 117.41),
        (9.3, 117.53),
    ]:
        lens = lens.fuse(barrel(x, z, r, a, b))
        a = b
    moving("Lens barrel", lens.clean(), "dark")
    moving("Front element", barrel(x, z, 8.8, a, 117.97), "glass")
    x, z = TOF["xz"]
    a, b = TOF["package_y"]
    base_y, shim = TOF["seat_base"], TOF["shim"]
    check(
        near(base_y, BOX["Optics"][1][1])
        and near(TOF["window_y"][0] - b, TOF["target_gap"]),
        "Optical stack registration",
    )
    moving("ToF selective shim", barrel(x, z, 4.6, base_y, base_y + shim), "gold")
    moving("ToF seat", barrel(x, z, 4.6, base_y + shim, 115.3), "alloy")
    moving("ToF flex end", barrel(x, z, 4.8, 115.3, a), "Optics")
    moving("ToF package", block((x - 3.2, a, z - 1.5), (x + 3.2, b, z + 1.5)), "dark")


def components(moving):
    with (HERE / "board.csv").open() as f:
        rows = {row["ref"]: row for row in csv.DictReader(f)}

    def dims(k):
        return [
            float(rows[k][n + "_mm"])
            for n in ("case_X", "case_Z", "courtyard_w", "courtyard_h")
        ]

    for i, pt in enumerate(AXES, 1):
        check(pt == dims(f"H{i}")[:2], f"Mount H{i} disagrees with board.csv")
    with (HERE.parent / "placement.csv").open() as f:
        heights = {row["ref"]: float(row["height_mm"]) for row in csv.DictReader(f)}
    y = BOX["Main"][1][1]
    for ref in ("U1", "U2", "U3", "U4", "J2", "J3", "J4", "J5", "J6"):
        x, z, w, h = dims(ref)
        moving(
            ref,
            block((x - w / 2, y, z - h / 2), (x + w / 2, y + heights[ref], z + h / 2)),
            "dark" if ref.startswith("U") else "steel",
        )
    # Reserve the entire short LED run to the face of the optical adapter.
    x, z, _, _ = dims("J6")
    y0 = y + heights["J6"]
    plug = block((x - 1.91, y0, z - 3.22), (x + 1.91, 91, z + 3.22))
    lead = block((49.75, 91, z - 3.6), (x + 1.91, 97, z + 3.6))
    moving("J6 LED run space", plug.fuse(lead).clean(), "Optics")
    for name, spec in L["mates"].items():
        x, z = spec["xz"]
        board_a, board_b = spec["boards"]
        y0, y1 = BOX[board_b][1][1], BOX[board_a][0][1]
        w, h = spec["width"] / 2, spec["height"] / 2
        if name in rows:
            check(
                dims(name) == [x, z, w * 2, h * 2], "B2B reservation differs from Main"
            )
        moving(
            name + " mated space", block((x - w, y0, z - h), (x + w, y1, z + h)), "dark"
        )
    for ref, spec in L["loops"].items():
        moving(ref + " link", runout(spec), ref)
    x, z, w, h = dims("J9")
    for key, n, y in [
        ("J9", "start", BOX["Main"][0][1]),
        ("P9", "end", BOX["Power"][1][1]),
    ]:
        ex, ey, ez = L["loops"]["J9"][n]
        check(near(z, ez), "Cable exit height")
        a, b = sorted((y, 2 * ey - y + math.copysign(0.24, ey - y)))
        moving(
            key + " side exit",
            block((x - w / 2, a, z - h / 2), (ex, b, z + h / 2)),
            "steel",
        )
    for ref, board, way in [("J4", "Ethernet", 1), ("J5", "Optics", -1)]:
        x, y, z = L["loops"][ref]["end"]
        a, b = sorted((x, x + way * 4.8))
        surface = BOX[board][int(way == 1)][1]
        c, d = sorted((surface, surface + way * (2.5 if ref == "J4" else 2.2)))
        check(c < y < d, ref + " far socket height")
        half = dims(ref)[3] / 2
        moving(ref + " far socket", block((a, c, z - half), (b, d, z + half)), "steel")


def cooling(moving):
    # One machined piece. Fuse the tie into the foot before volume accounting.
    sections = L["cooling"]
    moving("Insulating pad", block(*sections["pad"]), "TIM")
    copper = block(*sections["foot"])
    for piece in ("upright", "flange", "tie"):
        copper = copper.fuse(block(*sections[piece]))
    moving("Copper spreader", copper.clean(), "copper")


def cooling_checks(bodies):
    """Measure physical contact on the reopened model. Tangent solids have zero common volume."""

    def contact(key, other, expected):
        total = 0.0
        for f in bodies[key].Faces():
            if f.geomType() != "PLANE":
                continue
            for g in bodies[other].Faces():
                if (
                    g.geomType() != "PLANE"
                    or (f.normalAt() + g.normalAt()).Length > EPS
                ):
                    continue
                if f.distance(g) < EPS:
                    total += f.intersect(g).Area()
        check(near(total, expected), f"{key} / {other} contact {total:.5f} mm2")
        return total

    pad, plate = "Insulating pad", "Copper spreader"
    anchors = ["Anchor " + s + " nominal thread" for s in "LR"]
    die = contact(pad, "U1", 12 * 12)
    contact(pad, plate, die)
    rear = contact(plate, "Rear plate", 16 * (16 - 3.2))
    for key in anchors:
        contact(plate, key, 5 * 2.5)
    gap = bodies[plate].distance(bodies["U1"])
    check(
        near(gap, 1.0) and near(bodies[pad].Volume(), die * gap),
        "Pad thickness or area",
    )
    # Both rail ends meet the bar/tie seam along an edge only. A fillet or
    # other real corner feature would need relief in the mating part.
    feet = ["Foot L", "Foot R"]
    for key in feet:
        check(bodies[plate].distance(bodies[key]) < EPS, "Unexpected rail corner gap")
        contact(plate, key, 0)
    ignore = {pad, plate, "U1", "Rear plate", *anchors, *feet}
    gaps = {k: bodies[plate].distance(v) for k, v in bodies.items() if k not in ignore}
    minimum, nearest = min((dist, key) for key, dist in gaps.items())
    check(minimum > EPS and gaps["J6 LED run space"] >= 2 - EPS, "Spreader clearance")
    pcb = min(gaps[n + " PCB"] for n in CARDS)
    # Nominal C11000 at 20 C, material values from https://alloys.copper.org/alloy/C11000
    # 0.322 lb/in3 and 0.092 Btu/(lb F). Volume is before cutting fastening holes.
    volume = bodies[plate].Volume()
    grams = volume * 0.322 * 453.59237 / 25.4**3
    capacity = grams * 0.092 * 4.1868
    return [
        f"U1 to insulation to copper, {die:.1f} mm2 on each face, {gap:.2f} installed pad thickness.",
        f"Spreader contact with rear plate {rear:.1f} mm2 and with each anchor 12.5 mm2.",
        "Tie ends touch the two foot edges at the anchor seams. Allow for real corner relief.",
        f"Nearest unrelated part to copper {nearest} at {minimum:.2f}. PCB clearance {pcb:.2f}, J6 run {gaps['J6 LED run space']:.2f}.",
        f"Before fastener holes, copper volume {volume:.1f} mm3, mass {grams:.1f} g, heat capacity {capacity:.1f} J/K.",
        "Assumed C11000 at 20 C. Source https://alloys.copper.org/alloy/C11000",
        "Spreader fasteners, preload, rear thermal joint, bow and tilt remain open. No thermal test or prediction.",
    ]


def build():
    root = cq.Assembly(name="TNK Rev1 transverse")
    parts = {}

    def node(label):
        assembly = cq.Assembly(name=label)

        def add(name, shape, tint):
            solids = shape.Solids()
            check(len(solids) == 1 and shape.isValid(), "Invalid body " + name)
            check(name not in parts, "Duplicate part " + name)
            parts[name] = solids[0]
            assembly.add(solids[0], name=name, color=color(tint))

        return assembly, add

    fixed, stat = node("Fixed")
    moving, move = node("Cartridge")
    housing(stat, move)
    structure(move)
    optical_parts(move)
    components(move)
    cooling(move)
    root.add(fixed)
    root.add(moving)
    return root, parts


def opened(path, parts):
    # Reopen the exported STEP via XCAF, preserving named children and transforms.
    bodies = {}
    moving = set()
    for shape, name, location, _ in cq.Assembly.importStep(str(path)):
        _, group, part = name.split("/")
        check(
            group in ("Fixed", "Cartridge") and part not in bodies, "Assembly structure"
        )
        body = shape.moved(location)
        check(body.isValid() and len(body.Solids()) == 1, "Invalid STEP solid " + part)
        bodies[part] = body
        if group == "Cartridge":
            moving.add(part)
        expected = parts[part]
        check(near(body.Volume(), expected.Volume()), "STEP volume mismatch " + part)
        check(
            (body.Center() - expected.Center()).Length < EPS,
            "STEP position mismatch " + part,
        )
    check(bodies.keys() == parts.keys(), "STEP part list mismatch")
    return bodies, moving


def verify(path, parts):
    bodies, moving = opened(path, parts)
    bounds = {k: p.BoundingBox() for k, p in bodies.items()}
    pairs = exact = 0
    for i, j in itertools.combinations(bodies, 2):
        pairs += 1
        a, b = bounds[i], bounds[j]
        if any(
            getattr(a, d + "min") >= getattr(b, d + "max") - EPS
            or getattr(b, d + "min") >= getattr(a, d + "max") - EPS
            for d in "xyz"
        ):
            continue
        exact += 1
        common = bodies[i].intersect(bodies[j]).Volume()
        check(common < EPS, f"Interference between {i} and {j} ({common:.5f} mm3)")

    # All fixed front parts are constant-section extrusions with front ends
    # ahead of the entire moving stack. Withdrawal can only reduce overlap.
    # Extend the sleeve's inner profile up to the lens and check a conservative
    # rectangular bound for every object that passes through the extrusion.
    case = L["case"]
    width, depth, height = case["xyz"]
    cap, wall = case["end_depth"], case["wall"]
    tip = max(-bounds[k].ymin for k in moving)
    for key in bodies.keys() - moving - {"Sleeve"}:
        check(-bounds[key].ymin > tip, "Check axial sweep against " + key)
    gaps = {}
    for key in sorted(moving):
        b = bounds[key]
        if -b.ymin <= cap + EPS:
            continue
        dx = min(b.xmin, width - b.xmax) - wall
        dz = min(b.zmin, height - b.zmax) - wall
        gaps[key] = min(dx, dz, (dx + dz - 3.5) / math.sqrt(2))
    limit = min(gaps, key=gaps.get)
    check(gaps[limit] > 0 and tip - depth < cap, "Sleeve or withdrawal conflict")
    tool = L["j2_tool"]
    x, y, z = tool["xyz"]
    half_x, half_y = tool["width"] / 2, tool["depth"] / 2
    sweep = block(
        (x - half_x, y - half_y, z),
        (x + half_x, y + half_y, z + tool["height"] + tool["stroke"]),
    )
    lip = cap + L["service_travel"] - y - half_y
    check(lip > 0 and near(z, bounds["J2"].zmax), "USB access at lip")
    for key in sorted(moving):
        check(
            sweep.intersect(bodies[key]).Volume() < EPS,
            "USB service collision with " + key,
        )
    seat = bodies["ToF package"].distance(bodies["ToF window"])
    optical = bodies["Front element"].distance(bodies["Lens window"])
    pipe = min(
        bodies[f"LED {i}"].distance(bodies[f"Light pipe {i}"]) for i in range(1, 7)
    )
    radial = min(
        bodies["H1 M2 x 45"].distance(bodies[label + " PCB"]) for label in CARDS[:-1]
    )
    check(
        near(radial, (MOUNT["drill"] - MOUNT["screw"]) / 2), "M2 screw radial clearance"
    )
    links = {key: bodies[key + " link"] for key in L["loops"]}
    sleeve = bodies["Sleeve"]
    edges = {name: link.distance(sleeve) for name, link in links.items()}
    bypass = min(links["J4"].distance(bodies[k + " PCB"]) for k in ("Safety", "Power"))
    supply = links["J9"].distance(bodies["Safety PCB"])
    check(
        near(seat, 0.30) and near(optical, 0.86) and near(pipe, 0.615),
        "Front gap changed",
    )
    grip = BOX["Optics"][1][1] - MOUNT["bar_y"][1]
    engagement = MOUNT["length"] - grip
    check(0 < engagement < MOUNT["bar_y"][1] - MOUNT["bar_y"][0], "Fastener length")
    return (
        "\n".join(
            [
                "TNK REV 1  /  TRANSVERSE  /  STEP REIMPORT CHECK  /  mm",
                "Right-handed STEP axes (X,-Y,Z). Move Cartridge +Y for removal. Keep Fixed stationary.",
                f"{len(bodies)} valid named solids, {len(moving)} sliding and {len(bodies) - len(moving)} fixed.",
                f"Checked {pairs} solid pairs. {exact} required volume intersections after bounding-box screening.",
                "No interpenetration over 0.000001 mm3. Face contact is allowed.",
                "Four drilled layers. Four M2 x 45 screws, twelve 12.0 spacers, two rear anchor bars.",
                f"Grip {grip:.2f}, nominal thread engagement {engagement:.2f} without washers or lead-in losses.",
                f"H1 screw shank clearance to PCB bores {radial:.2f} radial.",
                f"Flexible link to sleeve, J4 {edges['J4']:.2f}, J5 {edges['J5']:.2f}, J9 {edges['J9']:.2f}.",
                f"J4 clears the Power and Safety PCBs by {bypass:.2f} minimum. J9 clears Safety by {supply:.2f}.",
                f"Straight withdrawal over {depth} clears sleeve. Conservative inboard margin {gaps[limit]:.3f} at {limit}.",
                f"Nominal ToF shim {TOF['shim']:.3f}. Select against measured pane and seat datums before assembly.",
                f"Window gaps at rest, lens {optical:.3f}, ToF {seat:.3f}, light pipes minimum {pipe:.3f}.",
                f"J2 trial overmold and insertion travel clear at {L['service_travel']} withdrawal. Rear lip margin {lip:.2f}.",
                *cooling_checks(bodies),
                "J4, J5 and J9 are swept envelope solids. J6 and mated bodies are reservations.",
                "Thread forms, seals, fixation details, field wiring and many components are omitted.",
                "Panel openings are placeholders. No assembly tolerances, optical, electrical or safety validation.",
            ]
        )
        + "\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Reimport the published STEP without changing it.",
    )
    args = parser.parse_args()
    model, parts = build()
    if args.check:
        report = verify(STEP, parts)
        check(report == CHECKS.read_text(), "Stale STEP report")
    else:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / STEP.name
            model.export(str(path))
            data = (
                "\n".join(line.rstrip() for line in path.read_text().splitlines())
                + "\n"
            )
            path.write_text(data)
            report = verify(path, parts)
            STEP.write_text(data)
            CHECKS.write_text(report)
    print(report, end="")


if __name__ == "__main__":
    main()
