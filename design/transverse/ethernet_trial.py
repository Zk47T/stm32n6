"""Build the side magnetics study with the same CadQuery 2.6.1 environment as step_assembly.

Run ethernet_trial.py [--check]. All dimensions in mm. The source assembly,
including its copper spreader, is reused except for the four replaced parts.
"""

import argparse
import itertools
import math
import tempfile
from pathlib import Path

import cadquery as cq
import step_assembly as base
from step_assembly import EPS, HERE, L, barrel, block, check, color, near

STEP = HERE / "TNK-Rev1-short-MDI.step"
REPORT = HERE / "ethernet-checks.txt"
SVG = HERE / "ethernet.svg"
REMOVE = {"M12 ETH", "Ethernet adapter", "J4 link", "J4 far socket"}
FLEX = L["loops"]["J4"]
R, LANE, FINISH = 4.5, 8.35, 78.5
PAIR_TUBE = 1.0  # radial envelope around each twisted pair
PAIR_END = 20.5
LAN = ["Line pair " + str(i) for i in range(1, 5)]


def flex():
    """One tangent 90° bend from Main's front face to the left face of the adapter."""
    x, y, z = FLEX["start"]
    w, t = FLEX["width"], FLEX["thickness"]
    cx, cy = LANE + R, y - R
    a, b = x - cx, cy - FINISH
    check(min(a, b, R - t / 2) > 0, "No room for tangent runs")
    # The trial is in (X,-Y,Z) STEP coordinates.
    start = (x, -y, z)
    spine = (
        cq.Workplane("XY", origin=(0, 0, z))
        .moveTo(x, -y)
        .lineTo(cx, -y)
        .threePointArc((cx - R / math.sqrt(2), -cy - R / math.sqrt(2)), (LANE, -cy))
        .lineTo(LANE, -FINISH)
    )
    shape = cq.Workplane("YZ", origin=start).rect(t, w).sweep(spine).val()
    check(near(shape.Volume(), (a + b + math.pi * R / 2) * w * t), "J4 sweep mismatch")
    return shape


def pair(offset, elevation):
    """Swept pair reservation. Start normal to the landing. End parallel to the M12 axis."""
    cx, cy, z = 32.0, 25.0, 42.0 + elevation
    radius = 18.0 + offset
    # Each pair has its own tangent circular arc. Preserve the same 2x2
    # transverse grouping to the launch cylinder without crossing pair centrelines.
    start = (18.0, -cy - radius, z)
    spine = (
        cq.Workplane("XY", origin=(0, 0, z))
        .moveTo(*start[:2])
        .lineTo(cx, -cy - radius)
        .threePointArc(
            (cx + radius / math.sqrt(2), -cy - radius / math.sqrt(2)),
            (cx + radius, -cy),
        )
        .lineTo(cx + radius, -PAIR_END)
    )
    shape = cq.Workplane("YZ", origin=start).circle(PAIR_TUBE).sweep(spine).val()
    length = cx - start[0] + math.pi * radius / 2 + cy - PAIR_END
    check(
        near(shape.Volume(), length * math.pi * PAIR_TUBE**2),
        "Line pair sweep mismatch",
    )
    return shape


def variant():
    source, originals = base.build()
    check(
        REMOVE <= originals.keys() and "Copper spreader" in originals,
        "Review base model",
    )
    root = cq.Assembly(name="TNK Rev1 side magnetics")
    groups = {g: cq.Assembly(name=g) for g in ("Fixed", "Cartridge")}
    parts = {}

    def put(name, shape, tint, group="Cartridge"):
        check(name not in parts and shape.isValid() and len(shape.Solids()) == 1, name)
        parts[name] = shape.Solids()[0]
        groups[group].add(
            parts[name], name=name, color=color(tint) if isinstance(tint, str) else tint
        )

    for shape, path, loc, tint in source:
        _, group, name = path.split("/")
        if name not in REMOVE:
            put(name, shape.moved(loc), tint, group)
    check(set(parts) == originals.keys() - REMOVE, "Unexpected source part difference")

    # Preserve the trial panel interface and outer nose. Remove the original
    # rectangular magnetic block entirely and terminate in a passive round tail.
    x, z = L["rear_xz"]["ETH"]
    check((x, z) == (50, 42), "M12 moved")
    port = originals["M12 ETH"].intersect(block((30, -12, 20), (70, 12.5, 56)))
    port = port.fuse(barrel(x, z, 8.05, 12.5, 15.9)).clean()
    put("Passive M12 ETH", port, "steel")
    put("M12 tail allowance", barrel(x, z, 5.0, 15.9, PAIR_END), "dark")
    put("Side adapter", block((9.6, 39, 24), (11.2, 80, 53)), "Ethernet")
    # Body and suggested land span, Pulse HC500 drawing. No routing, creepage
    # or tolerance claim. See the dimensions and source URLs in the report.
    put(
        "T1 magnetics allowance",
        block((3.88, 55.33, 30.45), (9.6, 73.03, 46.96)),
        "dark",
    )
    put("J4 adapter socket", block((7.1, 73.7, 32.95), (9.6, FINISH, 44.45)), "steel")
    put("J4 link", flex(), "J4")
    put("Bracket allowance", block((11.2, 51.2, 26), (16, 55.0, 49)), "alloy")
    put("Line landing", block((11.2, 39, 34.4), (18, 47, 49.6)), "dark")
    for name, (a, b), tint in zip(
        LAN,
        itertools.product((-1.2, 1.2), repeat=2),
        ("#207bcc", "#d45d26", "#149664", "#ae7b40"),
        strict=True,
    ):
        put(
            name,
            pair(a, b),
            cq.Color(*[(int(tint[i : i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]),
        )
    for group in groups.values():
        root.add(group)
    return root, parts, originals


def verify(path, parts, originals):
    # Reuse the complete collision, sleeve travel, optical stack, cooling
    # contact and USB tool tests on the alternate STEP after reimport.
    checks = base.verify(path, parts).splitlines()
    bodies, moving = base.opened(path, parts)
    added = set(parts) - (originals.keys() - REMOVE)
    check(
        added <= moving and not (REMOVE - {"J4 link"}) & bodies.keys(),
        "Unexpected adapter BOM",
    )

    def distance(a, b):
        return bodies[a].distance(bodies[b])

    def touch(a, b):
        check(distance(a, b) < EPS, "Disconnected reservation " + a + " to " + b)

    for a, b in [
        ("J4 link", "J4"),
        ("J4 link", "J4 adapter socket"),
        ("J4 adapter socket", "Side adapter"),
        ("T1 magnetics allowance", "Side adapter"),
        ("Line landing", "Side adapter"),
        ("Bracket allowance", "Side adapter"),
        ("Bracket allowance", "Anchor L nominal thread"),
        ("M12 tail allowance", "Passive M12 ETH"),
    ]:
        touch(a, b)
    for name in LAN:
        touch(name, "Line landing")
        touch(name, "M12 tail allowance")
    area = FLEX["width"] * FLEX["thickness"]
    baseline = originals["J4 link"].Volume() / area
    short = bodies["J4 link"].Volume() / area
    straight_a = FLEX["start"][0] - LANE - R
    straight_b = FLEX["start"][1] - R - FINISH
    check(
        near(short, straight_a + math.pi * R / 2 + straight_b) and short < baseline,
        "J4 route mismatch",
    )
    cable_lengths = [bodies[k].Volume() / (math.pi * PAIR_TUBE**2) for k in LAN]
    clearance = min(distance(a, b) for a, b in itertools.combinations(LAN, 2))
    check(near(clearance, 0.4), "Pair spacing")
    # All four tubes must fit on the end faces, and remain away from other bodies.
    other = bodies.keys() - set(LAN) - {"Line landing", "M12 tail allowance"}
    cable_gap, neighbour = min((distance(a, b), b) for a in LAN for b in other)
    check(cable_gap > EPS, "Cable-side tubes touch unrelated parts")
    outer = distance("T1 magnetics allowance", "Sleeve")
    shoulder = distance("T1 magnetics allowance", "J4 adapter socket")
    check(near(outer, 1.88) and near(shoulder, 0.67), "T1 reservation changed")
    pcbgap = min(distance("Side adapter", n + " PCB") for n in ("Power", "Safety"))
    check(near(pcbgap, 3.8), "Side adapter gap")
    rows = [
        "TNK REV 1  /  SIDE MAGNETICS ALTERNATIVE  /  PROVISIONAL  /  mm",
        "Assembly unchanged outside J4 flex, remote socket, Ethernet adapter and M12 ETH.",
        "U4 and J4 stay on Main. T1 occupies the outside face of a new 1.6 mm side PCB.",
        "Coordinates below use design axes with positive Y toward the lens.",
        "Side adapter X 9.60..11.20, Y 39.00..80.00, Z 24.00..53.00. Bracket to left anchor.",
        f"Adapter to Safety and Power PCB edges {pcbgap:.2f} minimum. Their components are omitted.",
        "",
        "PHY SIDE  /  J4",
        f"Exposed flex centreline from STEP volume divided by section {area:.3f} mm2.",
        f"Baseline {baseline:.2f}. Side option {short:.2f}. Reduction {baseline - short:.2f} ({100 * (1 - short / baseline):.1f}%).",
        f"From {FLEX['start']} to [{LANE}, {FINISH}, {FLEX['start'][2]}]. Width {FLEX['width']}, thickness {FLEX['thickness']}.",
        f"First straight {straight_a:.2f}, R{R:.2f} quarter bend {math.pi * R / 2:.2f}, final straight {straight_b:.2f}.",
        "These lengths exclude stiffeners, insertion and PCB traces from U4 to J4 and socket to T1.",
        "Qualify pad access, contact orientation, bend life, strain relief and four 100 ohm pairs.",
        "",
        "MAGNETICS  /  T1",
        "Pulse HX5004NL proxy, 17.70 along Y, 16.51 suggested land span along Z, 5.72 high toward -X.",
        f"T1 to sleeve {outer:.2f}. T1 to adapter socket {shoulder:.2f}. Nominal dimensions only.",
        "HC500 drawing uses 17.53 length. The product index lists 17.653. Obtain a controlled drawing.",
        "https://productfinder.pulseeng.com/doc_type/WEB301/doc_num/HC500/doc_part/HC500.pdf#page=1",
        "https://productfinder.pulseeng.com/product/HX5004NL",
        "Review actual pin rows and routing around the isolation boundary. No magnetic part selected.",
        "",
        "CABLE SIDE  /  FOUR TWISTED-PAIR ENVELOPES AFTER T1",
        "Centre route from (18,43,42) to (50,20.5,42) in the rear bay. Four independent 2.00 diameter tubes.",
        "Each tube represents an entire pair. No jacket, common shield, drain, fanout or strain relief modeled.",
        "Pair centreline lengths "
        + ", ".join(f"{n:.2f}" for n in cable_lengths)
        + ". Bend radii 16.80 and 19.20.",
        f"Spacing between tubes {clearance:.2f}. Closest other solid {neighbour} at {cable_gap:.2f} excluding end blocks.",
        f"To M12 OUT and IN {min(distance(n, p) for n in LAN for p in ('M12 OUT', 'M12 IN')):.2f} minimum.",
        "Passive panel nose and 10 mm diameter tail are placeholders. M12 launch and actual cable fit are open.",
        "Keep the line side isolated. Check shield bond, ESD, surge, common mode, return loss and Gigabit errors.",
        "Bracket, screw access, dielectric spacing, tie-downs and field cable coexistence still need design.",
        "No procurement lengths, EMC, thermal, safety, isolation or manufacturing approval.",
        "",
        *checks,
    ]
    return "\n".join(rows) + "\n"


def drawing(parts, originals):
    """Plan and elevation derived from the same solid bodies as the STEP."""
    from draw import (
        circle,
        dashed,
        dim,
        g,
        grey,
        hair,
        ink,
        line,
        main,
        pale,
        paper,
        power,
        rect,
        safety,
        section,
        tag,
        text,
    )

    g.clear()
    g.append(
        '<svg xmlns="http://www.w3.org/2000/svg" width="1680" height="1188" viewBox="0 0 1680 1188">'
    )
    rect(0, 0, 1680, 1188)
    text(60, 55, "TnK      /      INDUSTRIAL CAMERA      •      REV 1", 20, main, True)
    text(
        1620,
        55,
        "TRANSVERSE STACK       /       ETHERNET OPTION",
        19,
        grey,
        True,
        "end",
    )
    text(60, 119, "Moving Ethernet isolation closer to the PHY", 47, ink, True)
    text(
        60,
        162,
        "A short J4 flex reaches a side board. Four twisted pairs then run to the passive rear port. All dimensions are nominal.",
        23,
        grey,
    )
    line(60, 190, 1620, 190)
    section(60, 234, "A    /    Rear bay and Main viewed from above")
    x0, y0, scale = 65, 984, 7.55

    def X(v):
        return x0 + v * scale

    def Y(v):
        return y0 - v * scale

    def plan(x, y, w, h, fill, stroke="none", sw=1):
        rect(X(x), Y(y + h), w * scale, h * scale, fill, stroke, sw)

    def solid(name, c, stroke="none"):
        b = parts[name].BoundingBox()
        plan(b.xmin, -b.ymax, b.xlen, b.ylen, c, stroke)

    plan(0, 0, 100, 94, "#f5f8f8")
    for x in (0, 98):
        plan(x, 0, 2, 94, grey)
    plan(0, 0, 100, 4, ink)
    for key, (x, z) in L["rear_xz"].items():
        for r, a, b in [
            (6.25, -10.53, -2.1),
            (7.84, -2.1, -1.25),
            (10.4, -1.25, 0),
            (11.10, 4, 6.4),
            (8.92, 6.4, 11.5),
            (8.05, 11.5, 15.9),
        ]:
            plan(x - r, a, 2 * r, b - a, "#c2cfd3", grey, 0.8)
        tag(X(x), Y(-5.5), key, ink, 17)
    solid("M12 tail allowance", ink)
    for letter in "LR":
        solid("Anchor " + letter + " nominal thread", "#91a9b7")
    for k, c in [("Main", main), ("Safety", safety), ("Power", power)]:
        solid(k + " PCB", c)
        tag(X(79), Y(L["boxes"][k][1][1] + 3.05), k.upper(), c, 19)
    for k, c in [("J10", "Safety"), ("PS1", "Power")]:
        solid(k + " mated space", pale[c], hair)
        b = parts[k + " mated space"].BoundingBox()
        tag(X(b.center.x), Y(-b.center.y), k, ink, 15)
    for label, c in [
        ("J4", ink),
        ("U4", grey),
        ("J4 adapter socket", ink),
        ("Side adapter", main),
        ("T1 magnetics allowance", ink),
        ("Bracket allowance", "#91a9b7"),
        ("Line landing", grey),
    ]:
        solid(label, c)
    tag(X(19), Y(90.4), "J4", ink, 17)
    tag(X(28), Y(90.4), "U4", ink, 17)
    tag(X(6.74), Y(64.1), "T1", paper, 17)
    tag(X(56), Y(90.4), "TOWARD LENS", dim, 15)
    # The flex stroke is highlighted wider than the 0.24 mm material.
    xa, ya, _ = FLEX["start"]
    r = R * scale
    g.append(
        f'<path d="M{X(xa)} {Y(ya)} H{X(LANE + R)} A{r} {r} 0 0 0 {X(LANE)} {Y(ya - R)} V{Y(FINISH)}" stroke="#00a991" stroke-width="5" fill="none"/>'
    )
    for off, col in [(-1.2, "#d45d26"), (1.2, "#ae7b40")]:
        r = scale * (18 + off)
        g.append(
            f'<path d="M{X(18)} {Y(43 + off)} H{X(32)} A{r} {r} 0 0 1 {X(50 + off)} {Y(25)} V{Y(PAIR_END)}" stroke="{col}" stroke-width="{2 * scale}" fill="none"/>'
        )
    tag(X(28), Y(37.9), "Cable side", grey, 17)
    # Pair cross-section magnified to explain coincident projection.
    for a, b, c in [
        (-1, 1, "#207bcc"),
        (-1, -1, "#d45d26"),
        (1, 1, "#149664"),
        (1, -1, "#ae7b40"),
    ]:
        circle(X(61) + a * 14, Y(39) + b * 14, 11.7, c, c, 0.1)
    text(X(66.5), Y(40), "4 pairs in two layers", 18, ink, True)
    text(X(66.5), Y(36.7), "Ø2 per pair, 0.40 gap", 17, grey)
    text(X(66.5), Y(33.5), "Section enlarged", 16, dim)
    tag(X(50), Y(-13), "PASSIVE M12", grey, 16)
    line(863, 220, 863, 1078)
    section(911, 234, "B    /    Exposed flex before the transformer")
    area = FLEX["width"] * FLEX["thickness"]
    old = originals["J4 link"].Volume() / area
    new = parts["J4 link"].Volume() / area
    for y, name, n, c in [
        (293, "Rear adapter", old, grey),
        (364, "Side adapter", new, main),
    ]:
        text(911, y, name, 21, c, True)
        text(1618, y, f"{n:.2f} mm", 21, c, True, "end")
        rect(911, y + 13, 700, 13, "#e4ecee")
        rect(911, y + 13, n * 7, 13, c)
    text(
        911,
        429,
        f"R{R:.1f} bend with 3.05 and 3.40 mm straight ends. PCB traces,",
        20,
        grey,
    )
    text(
        911, 457, "contact insertion and stiffeners add to the complete path.", 20, grey
    )
    line(911, 490, 1620, 490)
    section(911, 535, "C    /    Side adapter seen from the left wall")

    def elevation(name, c, dash=False):
        b = parts[name].BoundingBox()
        x = 933 + (-b.ymax - 39) * 14.25
        y = 586 + (53 - b.zmax) * 14.25
        w, h = b.ylen * 14.25, b.zlen * 14.25
        if dash:
            dashed(x, y, w, h, c)
        else:
            rect(x, y, w, h, c, main if name == "Side adapter" else c, 2)
        return x + w / 2, y + h / 2

    elevation("Side adapter", pale["Main"])
    x, y = elevation("T1 magnetics allowance", ink)
    tag(x, y - 14, "T1  /  17.70 × 16.51", paper, 19)
    tag(x, y + 16, "5.72 high", paper, 18)
    x, y = elevation("J4 adapter socket", grey)
    text(x + 6, y, "J4 socket", 18, paper, True, "middle", -90)
    x, y = elevation("Line landing", grey, True)
    text(x + 6, y, "Pair landing", 18, ink, True, "middle", -90)
    x, y = elevation("Bracket allowance", grey, True)
    text(x + 6, y, "Bracket", 18, ink, True, "middle", -90)
    text(933, 573, "REAR", 16, grey, True)
    text(1518, 573, "LENS", 16, grey, True, "end")
    text(1225, 573, "41 × 29 mm", 17, grey, True, "middle")
    # Show nominal longitudinal body clearance without obscuring the socket.
    x = 933 + (73.03 - 39) * 14.25
    line(x, 670, x, 623, dim, 1.6)
    line(x + 0.67 * 14.25, 715, x + 0.67 * 14.25, 623, dim, 1.6)
    line(x, 625, x + 0.67 * 14.25, 625, dim, 2)
    line(x + 0.67 * 14.25, 625, 1534, 625, dim, 1.6)
    text(1542, 620, "0.67", 18, power, True)
    text(1542, 642, "gap", 17, grey)
    text(
        911,
        1037,
        "Dashed shapes are on the inner face. T1 has 1.88 mm to the sleeve.",
        20,
        grey,
    )
    text(
        911,
        1067,
        "Check isolation, socket access, cable retention and M12 termination.",
        20,
        grey,
    )
    line(60, 1108, 1620, 1108)
    text(
        60,
        1153,
        "Selected parts shown   /   Flex highlighted   /   Validate the complete channel on routed hardware.",
        19,
        grey,
        True,
    )
    text(1620, 1153, "STUDY ONLY    /    mm", 19, power, True, "end")
    return "\n".join(g + ["</svg>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify saved model and report without rewriting",
    )
    args = parser.parse_args()
    model, parts, originals = variant()
    sheet = drawing(parts, originals)
    if args.check:
        report = verify(STEP, parts, originals)
        check(report == REPORT.read_text(), "Stale Ethernet report")
        check(sheet == SVG.read_text(), "Stale Ethernet drawing")
    else:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / STEP.name
            model.export(str(out))
            data = (
                "\n".join(line.rstrip() for line in out.read_text().splitlines()) + "\n"
            )
            out.write_text(data)
            report = verify(out, parts, originals)
            STEP.write_text(data)
            REPORT.write_text(report)
            SVG.write_text(sheet)
    print(report, end="")


if __name__ == "__main__":
    main()
