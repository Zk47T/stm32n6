"""Check the proposal using the camera datum, before any electrical PCB release."""

import csv
import itertools
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
L = json.loads((HERE / "layout.json").read_text())
with (HERE.parent / "placement.csv").open(newline="") as stream:
    catalog = {p["ref"]: p for p in csv.DictReader(stream)}


def bodies(layout):
    """Unscaled nominal part reservations, including the J2 mouth overhang."""
    main = layout["boxes"]["Main"]
    parts = {}
    for ref, (y, z) in layout["main_yz"].items():
        row = catalog[ref]
        w, d, h = (float(row[k + "_mm"]) for k in ("width", "depth", "height"))
        if layout["main_rotation"].get(ref, 0) % 180:
            d, w = w, d
        x = main[1][0] if ref in layout["plus_x"] else main[0][0] - h
        parts[ref] = ((x, y - w / 2, z - d / 2), (x + h, y + w / 2, z + d / 2))
    return parts


def gap(a, b):
    """Positive if any separating axis exists. Zero means touching."""
    return max(max(c - b1, a1 - d) for a1, b1, c, d in zip(*a, *b))


def verify(layout):
    case, pcb = layout["case"], layout["boxes"]
    main, safety, power = (pcb[n] for n in ("Main", "Safety", "Power"))
    W, D, H = case["xyz"]
    wall = case["wall"]
    items = bodies(layout)
    out = []

    def check(test, title):
        if not test:
            raise ValueError(title)

    def distance(title, n):
        check(n > 1e-6, f"Insufficient space for {title} ({n:.3f})")
        out.append(f"{title:<65} {n:7.3f} mm")

    def match(a, b, title):
        check(math.isclose(a, b, abs_tol=1e-6), f"{title} has changed ({a} vs {b})")

    match(layout["main_yz"]["J2"][0], 47, "J2 centre for tool")
    match(layout["main_yz"]["J2"][1], 49.85, "J2 shell height")
    match(layout["j2_tool"]["axis_x"], main[0][0] - 1.57, "J2 mating axis")
    check(layout["plus_x"] == ["J9"], "Power side placement")
    check((W, H, D) == (100, 60, 120), "Slide 1 outer dimensions")
    for name in ("Main", "Safety", "Power"):
        lo, hi = pcb[name]
        for i, expected in enumerate((1.6, 70, 46)):
            match(hi[i] - lo[i], expected, f"{name} axis {i}")
    # Extruding the constant XZ opening along the whole slide checks axial
    # passage continuously, except for end plates, external plugs and fittings.
    for name, (lo, hi) in {**pcb, **items}.items():
        check(all(a < b for a, b in zip(lo, hi)), name + " invalid box")
        check(min(lo[0], lo[2], W - hi[0], H - hi[2]) > wall, name + " outside tube")
        check(min(lo[1], D - hi[1]) > case["end_depth"], name + " enters end plate")
    for name, other in itertools.combinations({**pcb, **items}, 2):
        if "Main" in (name, other) and (name in items or other in items):
            continue  # contacts intended on its faces
        boxes = {**pcb, **items}
        check(gap(boxes[name], boxes[other]) > 1e-6, f"Overlap {name} / {other}")
    for ref, (lo, hi) in items.items():
        check(
            lo[1] >= main[0][1]
            and hi[1] <= main[1][1]
            and lo[2] >= main[0][2]
            and (ref == "J2" or hi[2] <= main[1][2]),
            ref + " consumes an edge",
        )
    out.append(
        f"{len(pcb)} PCB envelopes and {len(items)} Main part envelopes checked in the straight tube."
    )
    out.append("Main edge-on package 70 x 46 mm. Component dimensions taken from ../placement.csv.")
    distance("Gap between Safety and Main faces", main[0][0] - safety[1][0])
    distance("Gap between Main and Power faces", power[0][0] - main[1][0])
    distance("Card top to inner wall, excluding hardware", H - wall - main[1][2])
    distance("J2 fitted receptacle to inner wall", H - wall - items["J2"][1][2])
    distance("Main front edge to optics PCB", pcb["Optics"][0][1] - main[1][1])
    ports, r = layout["rear_xz"], layout["rear_diameter"] / 2
    for name, (x, z) in ports.items():
        distance(name + " rear reservation to tube bore", min(x, W - x, z, H - z) - r - wall)
    for a, b in itertools.combinations(ports, 2):
        distance(a + " to " + b + " rear reservation", math.dist(ports[a], ports[b]) - 2 * r)
    # Endpoints of the two FPC spans. The start is the opening on Main.
    for name, other, edge in (("J4", "Ethernet", 0), ("J5", "Optics", 1)):
        a, b = layout["paths"][name]
        match(a[1], items[name][edge][1], name + " exit")
        match(b[1], pcb[other][1 - edge][1], name + " destination")
        match(a[2], layout["main_yz"][name][1], name + " height")
        check(items[name][0][0] <= a[0] <= items[name][1][0], name + " X")
        check(a[::2] == b[::2], name + " alignment")
        check(
            pcb[other][0][0] < b[0] < pcb[other][1][0]
            and pcb[other][0][2] < items[name][0][2] < items[name][1][2] < pcb[other][1][2],
            name + " socket landing",
        )
        distance(name + " mouth to partner PCB, before socket or stiffener", abs(a[1] - b[1]))
    p = layout["j9"]
    y, z = layout["main_yz"]["J9"]
    match(p["mate_yz"][1], z, "J9 mate Z")
    usable = power[0][0] - main[1][0] - 2 * p["paired_height"]
    distance("J9 between two mated profiles", usable)
    distance("J9 straight allowance at each exit for two trial bends", usable / 2 - p["bend"])
    distance("J9 span between bend tangencies", p["mate_yz"][0] - y - 2 * p["bend"])
    q = layout["j10"]
    match(q["mate_yz"][1], layout["main_yz"]["J10"][1], "J10 mate Z")
    left, right = safety[1][0] + 2.125, main[0][0] - 2.125
    distance("J10 transverse straight between two R9 turns", right - left - 2 * q["bend"])
    distance(
        "J10 straight run from each header to turn",
        min(items["J10"][0][1], q["mate_yz"][0] - 2.7) - q["turn_y"],
    )
    distance(
        "J10 bundle to inner rear plate",
        q["turn_y"] - q["bend"] - q["bundle_yz"][0] / 2 - case["end_depth"],
    )
    j10_top = q["mate_yz"][1] + q["bundle_yz"][1] / 2
    distance("J10 bundle below Ethernet carrier", pcb["Ethernet"][0][2] - j10_top)
    distance("J10 bundle below rear M12 reservations", min(z for _, z in ports.values()) - r - j10_top)
    # No cable or tool is allowed through the continuous roof. The *complete*
    # swept volume has to be clear of the rear lip, not just the J2 centre.
    tool = layout["j2_tool"]
    x, y, z = tool["axis_x"], layout["main_yz"]["J2"][0], items["J2"][1][2]
    hx, hy = tool["depth_x"] / 2, tool["width_y"] / 2
    sweep = ((x - hx, y - hy, z), (x + hx, y + hy, z + tool["height_z"] + tool["stroke"]))
    for name, box in {**pcb, **items}.items():
        if name != "J2":
            check(gap(sweep, box) > 0, "J2 tool vs " + name)
    distance("J2 plug edge to microSD body in Y", items["J3"][0][1] - sweep[1][1])
    rear_lip = case["end_depth"]
    distance("J2 plug envelope reaches lip at this withdrawal", sweep[1][1] - rear_lip)
    distance("J3 socket width reaches lip at this withdrawal", items["J3"][1][1] - rear_lip)
    advance = layout["service_travel"]
    distance("J2 plug to tube lip at trial withdrawal", advance + rear_lip - sweep[1][1])
    distance("J3 edge to tube lip at trial withdrawal", advance + rear_lip - items["J3"][1][1])
    check(sweep[1][2] > H - wall, "Enclosed service assumption changed")
    check(advance == 80, "Review service drawing for new travel")
    out += [
        "Seated closed housing blocks USB access as intended.",
        "Nominal checks exclude engagement, strain relief, latch reach, tolerances,",
        "rail hardware, protruding fasteners, thermal interfaces and cable qualification.",
        "The J4 and J5 spans need real mating hardware. No electrical or sealing claim.",
    ]
    return out


if __name__ == "__main__":
    from copy import deepcopy

    report = verify(L)
    for name, path, value, error in [
        ("closed sleeve", ["service_travel"], 0, "J2 plug to tube lip"),
        ("partial stroke", ["service_travel"], 60, "J3 edge to tube lip"),
        ("old board height", ["boxes", "Main", 1, 2], 69, "Main axis"),
        ("J10 / Ethernet", ["boxes", "Ethernet", 0, 2], 27, "J10 bundle below Ethernet"),
        ("two M12s collide", ["rear_xz", "IN", 0], 71, "ETH to IN"),
        ("oversize J9", ["j9", "paired_height"], 10.5, "J9 straight"),
        ("J3 / J2", ["main_yz", "J3", 0], 53, "Overlap J2 / J3"),
    ]:
        trial = deepcopy(L)
        dst = trial
        for k in path[:-1]:
            dst = dst[k]
        dst[path[-1]] = value
        try:
            verify(trial)
        except ValueError as failure:
            if error not in str(failure):
                raise
            report.append("Rejected test case  /  " + name)
        else:
            raise RuntimeError(name + " passed unexpectedly")
    (HERE / "checks.txt").write_text("\n".join(report) + "\n")
    print("\n".join(report))
