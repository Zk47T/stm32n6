"""Regenerate the three A3 assembly sheets from the transverse placement.

Run with Python 3, PyGObject, librsvg, pycairo and the Lato fonts installed.
Board coordinates run right and down as seen looking into the lens.
"""

import csv
import json
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
L = json.loads((HERE / "layout.json").read_text())
with (HERE / "board.csv").open() as stream:
    parts = {
        row["ref"]: tuple(
            float(row[k])
            for k in ("board_x_mm", "board_y_mm", "courtyard_w_mm", "courtyard_h_mm")
        )
        for row in csv.DictReader(stream)
    }

ink, grey, dim, hair = "#122c39", "#44606b", "#6a828d", "#cad8df"
main, safety, power, opt = "#007568", "#165583", "#a84c15", "#69418a"
soft, paper, muted = "#eef3f4", "#ffffff", "#dde6e9"
palette = {
    "Main": main,
    "Safety": safety,
    "Power": power,
    "Optics": opt,
    "Ethernet": main,
}
boxes = L["boxes"]
cards = ("Power", "Safety", "Main", "Optics")
pale = {"Power": "#faecdf", "Safety": "#e4eef5", "Main": "#dcf3ee", "Optics": "#ede9f9"}
gold = "#bb862f"
spacer = "#f9e2ae"
axes = [(x - 15, 53 - z) for x, z in L["hole_xz"]]
mount = L["mount"]
half_od = mount["od"] / 2
mates = L["mates"]


def seat(ref):
    raw = mates[ref]
    x, z = raw["xz"]
    return x - 15, 53 - z, raw["width"], raw["height"]


def verify():
    # The leaders, labels, hardware and panel details are specific to this revision.
    # Require review if the shared layout moves their datums.
    assert L["case"]["xyz"] == [100, 120, 60] and L["case"]["wall"] == 2
    assert axes == [(4, 4), (66, 4), (66, 42), (4, 42)]
    assert all(parts[f"H{i}"][:2] == axis for i, axis in enumerate(axes, 1))
    assert seat("J10") == parts["J10"] == (15.5, 31.25, 13, 23)
    assert seat("PS1") == (47, 14, 23, 13)
    assert parts["J9"] == (63, 27, 9, 9)
    assert [boxes[name][1][1] for name in cards] == [57.8, 71.4, 85, 98.6]
    assert [round(boxes[name][1][1] - boxes[name][0][1], 4) for name in cards] == [
        1.6
    ] * 4
    assert (
        mount["bar_y"] == [51.2, 56.2]
        and mount["length"] == 45
        and mount["spacer"] == 12
    )
    assert (
        mount["reserve_radius"] == 3.4 and mount["drill"] == 2.4 and mount["screw"] == 2
    )
    assert [L["loops"][r]["lane"] for r in ("J4", "J5", "J9")] == [8.5, 91, 94]
    for key in ("J4", "J5", "J9"):
        assert abs(53 - parts[key][1] - L["loops"][key]["start"][2]) < 0.001


g = []


def rect(x, y, w, h, fill=paper, c="none", sw=1, r=0):
    g.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{c}" stroke-width="{sw}"/>'
    )


def line(x, y, X, Y, c=hair, w=2, dash="none"):
    g.append(
        f'<path d="M{x} {y} L{X} {Y}" fill="none" stroke="{c}" stroke-width="{w}" stroke-dasharray="{dash}"/>'
    )


def text(x, y, t, n=21, c=ink, b=False, a="start", angle=0):
    g.append(
        f'<text x="{x}" y="{y}" fill="{c}" font-family="Lato, sans-serif" font-weight="{700 if b else 400}" font-size="{n}" text-anchor="{a}" transform="rotate({angle} {x} {y})">{escape(t)}</text>'
    )


def circle(x, y, r, c, fill=paper, w=2):
    g.append(
        f'<circle cx="{x}" cy="{y}" r="{r}" stroke="{c}" stroke-width="{w}" fill="{fill}"/>'
    )


def section(x, y, title):
    text(x, y, title, 24, ink, True)


def dimension(a, b, y, t, vertical=False):
    def pt(u, v):
        return (v, u) if vertical else (u, v)

    line(*pt(a, y), *pt(b, y), dim, 1.6)
    for v in (a, b):
        line(*pt(v - 5, y + 6), *pt(v + 5, y - 6), dim, 2)
    text(*pt((a + b) / 2, y - 10), t, 19, grey, True, "middle", -90 if vertical else 0)


def title(page, name, sub):
    g.clear()
    g.append(
        '<svg xmlns="http://www.w3.org/2000/svg" width="1680" height="1188" viewBox="0 0 1680 1188">'
    )
    rect(0, 0, 1680, 1188)
    text(60, 55, "TnK      /      INDUSTRIAL CAMERA      •      REV 1", 20, main, True)
    text(
        1620,
        55,
        f"TRANSVERSE STACK       /       0{page}     OF     03",
        19,
        grey,
        True,
        "end",
    )
    text(60, 119, name, 47, ink, True)
    text(60, 162, sub, 23, grey)
    line(60, 190, 1620, 190)


def save(stem, foot):
    line(60, 1108, 1620, 1108)
    text(60, 1153, foot, 19, grey, True)
    text(1620, 1153, "STUDY ONLY    /    mm", 19, power, True, "end")
    (HERE / (stem + ".svg")).write_text("\n".join(g + ["</svg>"]))


def side_note(y, title, lines, c=ink, x=1100):
    text(x, y, title, 24, c, True)
    for i, t in enumerate(lines):
        text(x, y + 34 + i * 27, t, 20, grey)


def tag(x, y, value, c=ink, size=18):
    text(x, y + size * 0.32, value, size, c, True, "middle")


def dashed(x, y, w, h, c, fill="none", dash="6 4"):
    g.append(
        f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="3" fill="{fill}" stroke="{c}" stroke-width="2.2" stroke-dasharray="{dash}"/>'
    )


def bore(x, y, s, number=None):
    circle(x, y, 3.4 * s, gold, "#fff7e7", 1.35)
    circle(x, y, 1.2 * s, ink, paper, 1.8)
    line(x - 2.2 * s, y, x + 2.2 * s, y, dim, 1.1)
    line(x, y - 2.2 * s, x, y + 2.2 * s, dim, 1.1)
    if number:
        tag(x + (-55 if number in (1, 4) else 55), y, f"H{number}", grey, 16)


def side():
    section(62, 237, "A    /    Side elevation")
    s = 6.6

    def X(y):
        return 82 + s * y

    def Y(z):
        return 325 + s * (60 - z)

    def box(y, z, end, top, c, edge="none", w=1, r=0):
        rect(X(y), Y(top), (end - y) * s, (top - z) * s, c, edge, w, r)

    dimension(X(0), X(120), 286, "120    •    housing depth")
    for y in [0, 120]:
        line(X(y), 293, X(y), 319, dim, 1.1)
    box(0, 0, 120, 60, muted, dim, 1.5, 8)
    box(4, 2, 116, 58, paper, dim, 1.3)
    for y in (0, 116):
        box(y, 0, y + 4, 60, ink)
    box(4, 31, 7, 53, dim)
    box(7, 34, 16, 50, soft, dim, 1.5, 4)
    box(17, 29, 18.6, 55, main)
    tag(X(28), Y(48), "M12", grey, 17)
    tag(X(28), Y(43), "adapter", grey, 17)
    line(X(19.5), Y(45), X(22), Y(45), dim, 1.25)
    box(98.6, 16, 101, 44, grey)
    for n, (a, b) in enumerate([(101, 106), (106, 115), (115, 118)]):
        box(a, 17 + n, b, 43 - n, ink, dim, 1.2, 2)
    for i in range(8):
        line(X(110 + i * 0.62), Y(19), X(110 + i * 0.62), Y(41), dim, 1.5)
    box(118.83, 12.1, 119.73, 47.9, "#b6d4e9")
    line(X(20), Y(30), X(123), Y(30), dim, 1.15, "11 6 2 6")
    # Two actual, staggered mezzanines overlap here only in the X projection.
    for y, z, w, k, name in [
        (57.8, 39, 13, "PS1", "Power"),
        (71.4, 21.75, 23, "J10", "Safety"),
    ]:
        box(y, z - w / 2, y + 12, z + w / 2, pale[name], palette[name], 1.5, 2)
        tag(X(y + 6), Y(z), k, palette[name], 18)
    for card in cards:
        a, b = boxes[card]
        box(a[1], a[2], b[1], b[2], palette[card])
    box(4, 3, 51.2, 6, grey)
    box(51.2, 3, 56.2, 53, grey)
    box(97, 7, 98.6, 53, opt)
    for z in (11, 49):
        for card in cards[:-1]:
            y = boxes[card][1][1]
            box(y, z - half_od, y + 12, z + half_od, spacer, gold, 1.65, 1.9)
        for z0 in [z - 0.9, z + 0.9]:
            line(X(53.6), Y(z0), X(99.6), Y(z0), grey, 1.2)
        box(53.6, z - 0.86, 56.2, z + 0.86, hair)
        box(98.6, z - 2, 100.6, z + 2, grey)
    for name in cards:
        a, b = boxes[name]
        x = X((a[1] + b[1]) / 2)
        line(x, Y(6.7), x, Y(-2.8), palette[name], 1.6)
        tag(x, Y(-5.9), name, palette[name], 19)
    tag(X(5), Y(-5.9), "REAR", grey, 17)
    tag(X(116), Y(-5.9), "LENS", grey, 17)
    text(X(10), Y(20), "Rear support", 20, ink, True)
    text(X(10), Y(15), "and wiring bay", 19, grey)
    dimension(X(4), X(51.2), Y(8.4), "47.2 to support bars")


def front():
    s = 6.6
    section(950, 237, "B    /    Main from the lens end")

    def X(x):
        return 1040 + x * s

    def Y(y):
        return 371.2 + y * s

    def box(x, y, w, h, c, edge="none", sw=1, r=0):
        rect(X(x), Y(y), w * s, h * s, c, edge, sw, r)

    box(-15, -7, 100, 60, muted, dim, 1.3, 24)
    box(-13, -5, 96, 56, paper, dim, 1.5, 14)
    box(0, 0, 70, 46, "#f3fbfa", main, 2.5, 4)
    tag(X(35), Y(48.6), "96 × 56 clear sleeve before guides", grey, 17)
    for x in (0, 70):
        line(X(x), 292, X(x), Y(0) - 4, dim, 1.1)
    dimension(X(0), X(70), 286, "70    •    board width")
    for y in (0, 46):
        line(X(70) + 6, Y(y), X(90.4), Y(y), dim, 1.1)
    dimension(Y(0), Y(46), X(91.4), "46", True)
    for i, (x, y) in enumerate(axes, 1):
        bore(X(x), Y(y), s, i)
    for ref in ("U1", "U2", "U3", "U4", "J2", "J3", "J4", "J5", "J6", "J7", "J8"):
        x, y, w, h = parts[ref]
        fill = ink if ref.startswith("U") else main
        if ref in ("J7", "J8"):
            fill = gold
        box(x - w / 2, y - h / 2, w, h, fill, r=3)
        tag(X(x), Y(y), ref, paper, 12 if ref == "J8" else 16)
    x, y, w, h = parts["J10"]
    dashed(X(x - w / 2), Y(y - h / 2), s * w, s * h, safety, pale["Safety"])
    tag(X(x), Y(y - 1.5), "J10", safety, 18)
    tag(X(x), Y(y + 1.6), "rear", safety, 16)
    x, y, w, h = parts["J9"]
    dashed(X(x - w / 2), Y(y - h / 2), s * w, s * h, power)
    # J9 is on the far face. Keep the text clear of J5 in projection.
    line(X(x + 4.5), Y(y + 2.7), X(72.5), Y(y + 2.7), power, 1.3)
    tag(X(75), Y(y + 2.7), "J9", power, 16)

    tag(X(32.4), Y(41.2), "MAIN   /   F.Cu", main, 17)
    tag(X(35), Y(58.9), "Dashed outlines show the rear connectors.", grey, 18)


def detail():
    section(62, 837, "C    /    One of four M2 columns")
    s = 14

    def X(y):
        return 160 + (y - 56.2) * s

    cy = 971
    for name in cards:
        a, b = boxes[name]
        x = X(a[1])
        rect(x, cy - 52, 1.6 * s, 104, palette[name])
        if name != "Optics":
            start = X(b[1])
            rect(start, cy - 31, s * 12, 62, spacer, gold, 1.8, 4)
            for v in (cy - 22, cy + 22):
                line(start + 1, v, start + 12 * s - 1, v, gold, 1.2)
            dimension(start, start + 12 * s, cy - 58, "12")
    rect(X(51.2), cy - 52, 5 * s, 104, grey, ink, 2, 3)
    rect(X(56.2), cy - 1.2 * s, 42.4 * s, 2.4 * s, paper)
    rect(X(53.6), cy - s, 45 * s, s * 2, "#abbcc4", ink, 1.5, 4)
    rect(X(98.6), cy - 28, 2 * s, 56, grey, ink, 2, 6)
    line(X(52), cy, X(101), cy, paper, 1.55, "10 7")
    for y in (56.2, 98.6):
        line(X(y), cy + 57, X(y), 1081, dim, 1.3)
    dimension(X(56.2), X(98.6), 1074, "42.4   •   4 × 1.6 laminate + 3 × 12 spacer")
    text(938, 837, "62 × 38 hole pattern", 24, ink, True)
    text(
        938,
        876,
        "Ø2.4 non-plated holes on all three boards and the optical ears.",
        21,
        grey,
    )
    text(
        938,
        908,
        "Centres sit 4 from the PCB edges. Keep Ø6.8 clear at each hole.",
        21,
        grey,
    )
    text(
        938,
        959,
        "Four M2 × 45 screws enter from the lens side. Each axis has",
        21,
        grey,
    )
    text(
        938,
        991,
        "three 12 mm spacers. Use the chassis bars as tapped anchors.",
        21,
        grey,
    )
    text(
        938,
        1042,
        "Nominal penetration is 2.6 mm into a 5 mm bar without washers.",
        21,
        grey,
    )
    text(
        938,
        1074,
        "Check usable thread, torque, board bow and shock retention.",
        21,
        grey,
    )


def assembly():
    title(
        1,
        "Three boards clamped across the tube",
        "Power, Safety and Main share four mounting axes with the optics. All three boards measure 70 × 46 × 1.6 mm.",
    )
    side()
    front()
    line(60, 795, 1620, 795)
    detail()
    save(
        "assembly",
        "A and B at the same scale   /   C enlarged   /   Nominal envelopes only. Do not scale for manufacture.",
    )


def routing():
    section(62, 238, "A    /    Top view")
    s = 7.35

    def X(y):
        return 80 + s * y

    def Y(x):
        return 290 + s * x

    def box(x, y, u, v, c, edge="none", w=1, r=0):
        rect(X(y), Y(x), s * (v - y), s * (u - x), c, edge, w, r)

    def label(x, y, msg, c=ink, n=18):
        tag(X(y), Y(x), msg, c, n)

    def path(points, r, c):
        # Two tangent quarter turns on the side channel under review.
        a, b, d, e = points
        if b[0] != d[0] or a[1] != b[1] or d[1] != e[1]:
            raise ValueError("Use a constant-X side channel")
        sx = 1 if b[0] > a[0] else -1
        sy = 1 if d[1] > b[1] else -1
        assert (
            abs(a[0] - b[0]) >= r
            and abs(e[0] - d[0]) >= r
            and abs(b[1] - d[1]) >= 2 * r - 1e-6
        )
        forward = 0 if sx * sy > 0 else 1
        arc = f"A {r * s} {r * s} 0 0 {forward} "
        segs = [
            ("M", *a),
            ("L", b[0] - sx * r, b[1]),
            (arc, b[0], b[1] + sy * r),
            ("L", d[0], d[1] - sy * r),
            (arc, d[0] - sx * r, d[1]),
            ("L", *e),
        ]
        cmds = " ".join(f"{op}{X(y):.2f} {Y(x):.2f}" for op, x, y in segs)
        for color, thick in ((paper, 8), (c, 5)):
            g.append(
                f'<path d="{cmds}" fill="none" stroke="{color}" stroke-width="{thick}"/>'
            )
        for x, y in (a, e):
            circle(X(y), Y(x), 5, c, paper, 2.6)

    box(0, 0, 100, 120, muted, grey, 1.6, 8)
    box(2, 4, 98, 116, paper, dim, 1.25)
    box(0, 0, 100, 4, ink)
    box(0, 116, 100, 120, ink)
    box(36, 98.6, 64, 101, grey)
    for n, (a, b) in enumerate([(101, 106), (106, 115), (115, 118)]):
        box(37 + n, a, 63 - n, b, ink, dim, 1.2, 2)
    for i in range(8):
        line(X(110 + i * 0.62), Y(39), X(110 + i * 0.62), Y(61), dim, 1.5)
    t = L["tof"]
    centre = t["xz"][0]
    half = t["bore"] / 2
    box(centre - half, 116, centre + half, 120, soft, dim, 1)
    box(centre - half, t["window_y"][0], centre + half, t["window_y"][1], "#b6d4e9")
    box(centre - 3.2, t["package_y"][0], centre + 3.2, t["package_y"][1], opt)
    box(centre - 4.6, 98.6, centre + 4.6, 115.3, pale["Optics"], opt, 1.1)
    box(centre - 4.8, 115.3, centre + 4.8, t["package_y"][0], opt)
    label(centre, 107.3, "ToF", opt, 17)
    for label_id, (x, _) in L["rear_xz"].items():
        box(x - 10.6, 4, x + 10.6, 6.4, dim)
        box(x - 8, 6.4, x + 8, 16, soft, dim, 1.4, 5)
        label(x, 11.2, label_id, ink, 16)
    for x in (19, 81):
        box(x - 3, 51.2, x + 3, 56.2, grey)
        for card in cards[:-1]:
            y = boxes[card][1][1]
            box(x - half_od, y, x + half_od, y + 12, spacer, gold, 1.4, 2)
        box(x - 2, 98.6, x + 2, 100.6, grey)
    box(15, 97, 86, 98.6, opt)
    for name in [*cards, "Ethernet"]:
        a, b = boxes[name]
        box(a[0], a[1], b[0], b[1], palette[name])
    for x, y, w, k, name in [
        (62, 57.8, 23, "PS1", "Power"),
        (30.5, 71.4, 13, "J10", "Safety"),
    ]:
        box(x - w / 2, y, x + w / 2, y + 12, pale[name], palette[name], 1.5, 2)
        label(x, y + 6, k, palette[name], 18)
    # Projected connector bodies and the three independent side channels.
    for ref in ("J4", "J5"):
        u, _, w, _ = parts[ref]
        box(15 + u - w / 2, 85, 15 + u + w / 2, 86.7, ink)
    box(38.5, 18.6, 44.3, 20.6, ink)
    box(73.4, 95.35, 78, 97, ink)
    for y, sign in ((57.8, 1), (83.4, -1)):
        box(73.5, min(y, y + 7.8 * sign), 82.5, max(y, y + 7.8 * sign), ink)
        box(82.5, min(y, y + 7.8 * sign) + 1, 86, max(y, y + 7.8 * sign) - 1, grey)
    for key, color in (("J4", main), ("J5", opt), ("J9", power)):
        info = L["loops"][key]
        a, b = info["start"][:2], info["end"][:2]
        path([a, (info["lane"], a[1]), (info["lane"], b[1]), b], info["radius"], color)
    label(14.8, 35.5, "J4   /   Ethernet", main, 20)
    label(28, 34, "Left lane", main, 19)
    label(32.4, 34, "X 8.5   ·   Z 38.7", grey, 17)
    label(59.5, 35.3, "Rear I/O bay", ink, 19)
    label(64, 35.3, "Field loom omitted", grey, 17)
    label(89.4, 39, "J9   /   5 V", power, 19)
    line(X(47), Y(89.4), X(57), Y(89.4), power, 1.7)
    line(X(57), Y(89.4), X(62.2), Y(93.4), power, 1.7)
    label(88, 106, "J5   /   CSI-2", opt, 17)
    for name in cards:
        a, b = boxes[name]
        x = X((a[1] + b[1]) / 2)
        tag(x, 1065, name, palette[name], 18)
        line(x, 1031, x, 1046, palette[name], 1.7)
    tag(X(5), 1065, "REAR", grey, 17)
    tag(X(116), 1065, "LENS", grey, 17)
    tag(X(60), 267, "LEFT EDGE WHEN VIEWED FROM THE LENS", grey, 15)
    text(X(91), Y(51), "12 mm   /   optical gap", 17, opt, True, "middle", -90)
    text(X(77.5), Y(55), "12 mm   /   Main to Safety", 17, safety, True, "middle", -90)
    text(X(64), Y(35.9), "12 mm   /   Safety to Power", 16, power, True, "middle", -90)


def contact_view():
    section(1028, 238, "B    /    Mating centres from the lens end")
    scale = 6.15

    def X(u):
        return 1096 + u * scale

    def Y(v):
        return 290 + v * scale

    rect(X(0), Y(0), 70 * scale, 46 * scale, soft, grey, 2, 5)
    for x, y in axes:
        bore(X(x), Y(y), scale)
    for key, (x, y, w, h), c, fill in (
        ("J10", parts["J10"], safety, pale["Safety"]),
        ("PS1", seat("PS1"), power, pale["Power"]),
        ("J9", parts["J9"], ink, paper),
    ):
        rect(X(x - w / 2), Y(y - h / 2), w * scale, h * scale, fill, c, 2, 3)
        tag(X(x), Y(y), key, c, 18)
    tag(X(17), Y(9), "LENS VIEW", grey, 16)
    tag(X(17), Y(13.5), "Origin at upper left", grey, 16)
    line(X(0) - 9, Y(0), X(0) + 9, Y(0), ink, 2)
    line(X(0), Y(0) - 9, X(0), Y(0) + 9, ink, 2)
    text(X(0) - 12, Y(0) + 5, "0, 0", 18, grey, True, "end")
    for y, (name, coords, function, c) in enumerate(
        [
            ("J10", "15.5, 31.25", "Main rear to Safety front", safety),
            ("PS1", "47, 14", "Power front to Safety rear", power),
            ("J9", "63, 27", "Main rear to Power front via P9", ink),
        ]
    ):
        y = 619 + 36 * y
        text(1030, y, name, 20, c, True)
        text(1111, y, coords, 19, grey, True)
        text(1257, y, function, 20, ink)
    line(1028, 719, 1620, 719)
    side_note(
        759,
        "Two floating pairs",
        [
            "Hirose FX23L-20, 12 mm mated height. Both sockets",
            "sit on Safety. J10 carries STOP_REQ and SPI5. PS1",
            "reserves the independent Safety supply. Verify contact",
            "mapping, current, insulation and hole patterns.",
        ],
        safety,
        1028,
    )
    side_note(
        931,
        "Three paths around the boards",
        [
            "J4 runs to the rear magnetics. J5 loops around the",
            "optics edge at X 91. J9 passes Safety at X 94. Validate",
            "the flex construction, bend limits, controlled impedance",
            "and cable access using physical samples.",
        ],
        main,
        1028,
    )


def interfaces():
    title(
        2,
        "Mating faces and cable paths",
        "One board-to-board pair spans each electrical gap. A separate 5 V cable runs directly from Power to Main.",
    )
    routing()
    contact_view()
    save(
        "interfaces",
        "Cable centrelines at different heights overlap in projection. Confirm connector bodies, contact maps and mating direction.",
    )


def cooling():
    """Cooling projection and an intentionally incomplete one-column tolerance screen."""
    path = L["cooling"]
    pad, up, foot, flange, tie = [
        path[key] for key in ("pad", "upright", "foot", "flange", "tie")
    ]
    x, y, w, h = parts["U1"]
    assert (x, y, w, h) == (31.3, 26.2, 14, 14)
    x, z = x + 15, 53 - y
    y = boxes["Main"][1][1]
    with (HERE.parent / "placement.csv").open() as stream:
        package_height = next(
            float(p["height_mm"]) for p in csv.DictReader(stream) if p["ref"] == "U1"
        )
    assert (x, z, y + package_height) == (46.3, 26.8, 86)
    assert pad == [[40.3, 86, 20.8], [52.3, 87, 32.8]]
    assert up == [[38.3, 87, 5.7], [54.3, 89, 34]]
    assert foot == [[38.3, 4, 3.2], [54.3, 89, 5.7]]
    assert flange == [[38.3, 4, 5.7], [54.3, 7, 16]]
    assert tie == [[22, 51.2, 3.2], [78, 56.2, 5.7]]
    sensor = L["tof"]
    nominal = round(sensor["window_y"][0] - sensor["package_y"][1], 4)
    assert nominal == 0.300
    uncertainty = 3 * 0.127
    copper, pad_color, risk = "#ae522a", "#2fafa9", "#aa3221"
    title(
        3,
        "Heat path and front window clearance",
        "The proposed copper strap reaches the rear plate. Spacer variation alone could close the nominal 0.300 mm ToF gap.",
    )
    section(62, 237, "A    /    Section through U1 at X 46.3")
    s = 7.35

    def X(v):
        return 76 + v * s

    def Y(v):
        return 272 + (60 - v) * s

    def side_box(y0, z0, y1, z1, color):
        rect(X(y0), Y(z1), (y1 - y0) * s, (z1 - z0) * s, color)

    def section_box(pair, color):
        (a, b, c), (d, e, f) = pair
        assert a <= x <= d
        side_box(b, c, e, f, color)

    # Only selected elements cut by this plane are shown.
    side_box(0, 0, 4, 60, ink)
    side_box(4, 0, 92, 2, muted)
    side_box(4, 58, 92, 60, muted)
    text(X(2), Y(30), "REAR PLATE", 16, paper, True, "middle", -90)
    for card in cards[:-1]:
        a, b = boxes[card]
        section_box((a, b), palette[card])
        tag(X((a[1] + b[1]) / 2), Y(55.7), card, palette[card], 17)
    side_box(y, z - h / 2, y + package_height, z + h / 2, ink)
    for pair in (flange, up, foot):
        section_box(pair, copper)
    section_box(pad, pad_color)
    for yy in (51.2, 56.2):
        line(X(yy), Y(3.2), X(yy), Y(5.7), paper, 1.5, "3 2")
    for yy in [15, 34, 64, 78]:
        for dz in (-0.65, 0.65):
            line(X(yy + 1.3), Y(4.45 + dz), X(yy), Y(4.45), paper, 1.9)
    # Heat path callouts. The enlarged section below shows contact thicknesses.
    for source_y, source_z, leader_z, msg, col in [
        (85.45, 33.5, 39.5, "U1 package", ink),
        (86.5, 29.6, 31.4, "Insulating pad", main),
        (88, 14, 14, "Copper upright", copper),
    ]:
        line(X(source_y), Y(source_z), X(93), Y(leader_z), col, 1.5)
        line(X(93), Y(leader_z), X(95.5), Y(leader_z), col, 1.5)
        text(X(97), Y(leader_z) + 6, msg, 18, col, True)
    tag(X(28), Y(10.4), "85 × 16 × 2.5 copper foot", copper, 18)
    text(X(95), Y(6.5), "1.3 below PCBs", 17, grey, True)
    text(X(95), Y(2.8), "1.2 to sleeve", 17, grey, True)
    line(X(28), Y(8.5), X(28), Y(5.7), copper, 1.5)
    text(X(10), Y(19), "Rear flange", 18, copper, True)
    line(X(8.8), Y(18.5), X(5.5), Y(13), copper, 1.6)
    # Inset shows actual layer ratios through the U1 package.
    rect(141, 329, 310, 206, soft, hair, 1.2, 6)
    text(162, 359, "CONTACT DETAIL", 16, ink, True)
    left = 163
    for thick, col, legend in (
        (1.6, main, "Main"),
        (1, ink, "U1"),
        (1, pad_color, "Pad"),
        (2, copper, "Copper"),
    ):
        size = thick * 45
        rect(left, 380, size, 79, col)
        tag(left + size / 2, 420, legend, paper, 16)
        tag(left + size / 2, 487, f"{thick:g}", ink, 19)
        left += size
    tag(296, 518, "12 × 12 pad, 1 mm installed", grey, 17)
    line(60, 746, 955, 746)

    section(62, 792, "B    /    Support plan below the boards")
    # Keep the drawing's top edge on the left-hand side of the camera.
    q = 3.85

    def top_box(x0, y0, x1, y1, color):
        rect(76 + y0 * q, 808 + (x0 - 15) * q, (y1 - y0) * q, (x1 - x0) * q, color)

    for cx in (19, 81):
        top_box(cx - 3, 4, cx + 3, 51.2, muted)
        top_box(cx - 3, 51.2, cx + 3, 56.2, grey)
    top_box(15, 0, 85, 4, ink)
    for pair in (tie, foot):
        a, b = pair
        top_box(a[0], a[1], b[0], b[1], copper)
    tag(181, 929, "To rear", paper, 16)
    tag(181, 950, "plate", paper, 16)
    text(306, 868, "Cross tie", 18, copper, True)
    line(301, 863, 282, 863, copper, 1.5)
    text(306, 1047, "Tapped bars", 18, grey, True)
    line(301, 1041, 282, 1059, grey, 1.5)
    text(475, 845, "Support and thermal checks", 22, ink, True)
    for i, t in enumerate(
        [
            "Define the cross tie joints and flange fasteners.",
            "Control pad compression with a hard stop.",
            "Check board backing and BGA strain before",
            "applying preload. Insulate nearby copper.",
            "Measure U1 and enclosure temperatures at",
            "full load in the sealed camera.",
        ]
    ):
        text(475, 881 + i * 29 + (13 if i >= 4 else 0), t, 20, grey)

    line(980, 220, 980, 1084)
    section(1013, 237, "C    /    ToF gap at the fixed window")
    text(1013, 278, "Hold the rear datum fixed. Increase spacer length to", 20, grey)
    text(1013, 306, "move the sensor toward the glass. Gap values are in mm.", 20, grey)
    # The sensor's front surface moves left and right, with a constant glass datum.
    # Crop both solids far from the interface to magnify clearance only.
    glass_x, scale = 1418, 218
    for i, (case, offset) in enumerate(
        [("Short", -uncertainty), ("Nominal", 0), ("Long", uncertainty)]
    ):
        yp = 380 + i * 112
        gap = nominal - offset
        edge = glass_x - gap * scale
        c = risk if gap < 0 else main if offset == 0 else grey
        text(1013, yp, case, 20, c, True)
        text(1013, yp + 25, f"{offset:+.3f}" if offset else "0.000", 18, grey)
        rect(1143, yp - 18, edge - 1143, 54, pale["Optics"], opt, 1.6, 1.5)
        tag(1198, yp + 9, "ToF", opt, 18)
        rect(glass_x, yp - 24, 85, 66, "#dfedf5", safety, 1.6, 1.5)
        tag(glass_x + 48, yp + 9, "Glass", safety, 18)
        if gap < 0:
            rect(glass_x, yp - 17, edge - glass_x, 52, risk)
        else:
            line(edge + 1, yp + 9, glass_x - 1, yp + 9, dim, 1.35, "4 3")
        text(1616, yp + 16, f"{gap:.3f}".replace("-", "−"), 23, c, True, "end")
    text(1013, 690, "The long case gives 0.081 mm of interference.", 22, risk, True)
    line(1013, 720, 1620, 720)
    text(1013, 763, "One column, three spacers", 23, ink, True)
    for i, t in enumerate(
        [
            "Hirose recommends 12 ±0.127 for the FX23L spacers.",
            "This example assumes the same for the optics spacer.",
            "The combined error can reach ±0.381 mm. This omits",
            "PCB thickness, window position, tilt and thermal growth.",
        ]
    ):
        text(1013, 801 + 28 * i, t, 20, grey)
    text(1013, 956, "Locate the sensor from the front frame", 22, ink, True)
    for i, t in enumerate(
        [
            "Use an independent locating feature or measure and",
            "shim each sensor seat. Check gap, crosstalk and",
            "repeatability after service and environmental tests.",
        ]
    ):
        text(1013, 995 + 29 * i, t, 20, grey)
    save(
        "cooling",
        "Preliminary geometry   /   Enlarged interfaces in A and C   /   Thermal performance and full tolerance limits remain unverified.",
    )


def pdf():
    import cairo
    import gi

    gi.require_version("Rsvg", "2.0")
    from gi.repository import Rsvg

    w, h = 420 * 72 / 25.4, 297 * 72 / 25.4
    surface = cairo.PDFSurface(str(HERE / "TNK-Rev1-transverse.pdf"), w, h)
    surface.set_metadata(
        cairo.PDF_METADATA_TITLE, "TnK Rev 1 | Transverse camera assembly"
    )
    surface.set_metadata(cairo.PDF_METADATA_CREATE_DATE, "2026-12-25T00:00:00Z")
    viewport = Rsvg.Rectangle()
    viewport.x = viewport.y = 0
    viewport.width, viewport.height = w, h
    ctx = cairo.Context(surface)
    for stem in ("assembly", "interfaces", "cooling"):
        handle = Rsvg.Handle.new_from_file(str(HERE / (stem + ".svg")))
        handle.render_document(ctx, viewport)
        ctx.show_page()
    surface.finish()


if __name__ == "__main__":
    verify()
    assembly()
    interfaces()
    cooling()
    pdf()
