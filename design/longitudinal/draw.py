"""Scale projections of the cartridge, its interfaces and the service stroke."""

from xml.sax.saxutils import escape

from check import HERE, L, bodies, verify

ink, grey, dim, hair = "#122c39", "#44606b", "#6a828d", "#cad8df"
main, safety, power, opt = "#007568", "#165583", "#a84c15", "#69418a"
soft, paper, muted = "#eef3f4", "#ffffff", "#dde6e9"
palette = {"Main": main, "Safety": safety, "Power": power, "Optics": opt, "Ethernet": main}
boxes, parts = L["boxes"], bodies(L)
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
    g.append(f'<circle cx="{x}" cy="{y}" r="{r}" stroke="{c}" stroke-width="{w}" fill="{fill}"/>')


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
    g.append('<svg xmlns="http://www.w3.org/2000/svg" width="1680" height="1188" viewBox="0 0 1680 1188">')
    rect(0, 0, 1680, 1188)
    text(60, 55, "TnK      /      INDUSTRIAL CAMERA      •      REV 1", 20, main, True)
    text(1620, 55, f"PACKAGING STUDY       /       0{page}     OF     02", 19, grey, True, "end")
    text(60, 119, name, 47, ink, True)
    text(60, 162, sub, 23, grey)
    line(60, 190, 1620, 190)


def save(stem, foot):
    line(60, 1108, 1620, 1108)
    text(60, 1153, foot, 19, grey, True)
    text(1620, 1153, "PROVISIONAL    /    mm", 19, power, True, "end")
    (HERE / (stem + ".svg")).write_text("\n".join(g + ["</svg>"]))


def side_note(y, title, lines, c=ink, x=1100):
    text(x, y, title, 24, c, True)
    for i, t in enumerate(lines):
        text(x, y + 34 + i * 27, t, 20, grey)


def plan():
    title(
        1,
        "Three upright boards along the optical axis",
        "The lens faces left. The rear plate, cables, cards and optics travel together when the cartridge slides out to the right.",
    )
    s = 7.6

    def X(y):
        return 107 + (120 - y) * s

    def Y(x):
        return 292 + x * s

    def box(x, y, u, v, f, edge="none", w=1, r=0):
        rect(X(v), Y(x), (v - y) * s, (u - x) * s, f, edge, w, r)

    def label(x, y, t, sz=19, c=ink):
        text(X(y), Y(x) + sz * 0.33, t, sz, c, True, "middle")

    dimension(X(120), X(0), 260, "120   •   front frame to rear plate")
    dimension(Y(0), Y(100), 76, "100   •   width", True)
    box(0, 0, 100, 120, muted, grey, 2, 9)
    box(2, 4, 98, 116, paper, dim, 1)
    box(0, 0, 100, 4, ink)
    box(0, 116, 100, 120, ink)
    box(34, 98.6, 66, 102, grey)
    for n, (a, b) in enumerate([(102, 106), (106, 113), (113, 119)]):
        box(37 + n * 0.7, a, 63 - n * 0.7, b, ink, dim, 2, 3)
    for i in range(9):
        line(X(112 + i * 0.55), Y(38), X(112 + i * 0.55), Y(62), dim, 1.8)
    for name, (x, _) in L["rear_xz"].items():
        box(x - 10.5, 4, x + 10.5, 6.5, dim)
        box(x - 8.2, 6.5, x + 8.2, 16, muted, dim, 1.2, 5)
        label(x, 11, name, 17, ink)
    for name, (a, b) in boxes.items():
        box(a[0], a[1], b[0], b[1], palette[name])
    for k in ["J2", "J3", "J4", "J5", "J6", "J9", "J10", "U1", "U2", "U3", "U4"]:
        a, b = parts[k]
        box(a[0], a[1], b[0], b[1], ink)
    for k, w, col in [("J4", 5, main), ("J5", 5, opt), ("J6", 4, opt)]:
        a, b = L["paths"][k]
        line(X(a[1]), Y(a[0]), X(b[1]), Y(b[0]), col, w)

    # Same wire centrelines as the assembly. Circular arcs in plan.
    def cable(cmds, c):
        d = ""
        for op, x, y in cmds:
            d += op + f"{X(y)} {Y(x)} "
        g.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="6" stroke-linecap="round"/>')

    box(16.6, 24.8, 20.85, 30.2, ink)
    arc = f"A {9 * s} {9 * s} 0 0 1 "
    cable(
        [
            ("M", 18.725, 24.8),
            ("L", 18.725, 16.5),
            (arc, 27.725, 7.5),
            ("L", 37.275, 7.5),
            (arc, 46.275, 16.5),
            ("L", 46.275, 24.8),
        ],
        safety,
    )
    for x, y, u, v in [(50, 30.9, 58.05, 37.1), (75.35, 60.9, 83.4, 67.1)]:
        box(x, y, u, v, ink)
    arc = f"A {6.35 * s} {6.35 * s} 0 0 "
    cable(
        [
            ("M", 58.05, 34),
            ("L", 60.35, 34),
            (arc + "1 ", 66.7, 40.35),
            ("L", 66.7, 57.65),
            (arc + "0 ", 73.05, 64),
            ("L", 75.35, 64),
        ],
        power,
    )
    label(10.0, 59, "SAFETY   /   TMS570", 23, safety)
    label(23.2, 59, "OSSD 1–4   ·   EDM   ·   inputs", 19, grey)
    label(32.25, 42, "J10   STOP_REQ + SPI5", 20, safety)
    label(40.1, 59, "MAIN   /   STM32N657", 23, main)
    label(56.9, 70, "J3   microSD      ·      J2   USB-C", 19, grey)
    label(75, 42, "J9   regulated 5 V", 20, power)
    label(91, 59, "POWER   /   24 V INPUT", 23, power)
    text(X(101.5), Y(27), "OPTICS", 17, opt, True, "middle", -90)
    text(X(18), Y(63) + 24, "J4", 17, main, True, "middle")
    text(X(92.5), Y(39), "J6 / J5", 16, opt, True, "middle")
    section(1100, 247, "Rear plate   /   XZ coordinates")
    u = 5.05
    rect(1100, 276, 100 * u, 60 * u, soft, dim, 2, 16)
    for name, (x, z) in L["rear_xz"].items():
        color = {"OUT": safety, "IN": power, "ETH": main}[name]
        px, py = 1100 + x * u, 276 + (60 - z) * u
        circle(px, py, 12 * u, color, paper, 2)
        circle(px, py, 7 * u, color, soft, 2)
        line(px - 11, py, px + 11, py, color, 2)
        line(px, py - 11, px, py + 11, color, 2)
        text(
            px,
            479,
            {"OUT": "I/O OUT", "IN": "24 V + IN", "ETH": "Ethernet"}[name],
            21,
            color,
            True,
            "middle",
        )
        text(px, 513, f"X {x}   Z {z}", 18, grey, False, "middle")
    text(1352, 558, "100 × 60     •     Ø24 allowance per port", 19, grey, True, "middle")
    side_note(
        652,
        "What the deck establishes",
        [
            "Slide 1 shows the front frame, tube and rear plate.",
            "Slide 2 specifies three electrical boards and three",
            "M12 ports. Slide 1 pictures two ports. Confirm the",
            "panel count and field wiring before machining.",
        ],
    )
    side_note(
        838,
        "What the study adds",
        [
            "Each upright card is 70 long × 46 high × 1.6 thick.",
            "Main sits between Safety and Power. Short J4 and",
            "J5 flex connections stay on the removable assembly.",
            "The optics and Ethernet carriers are separate parts.",
            "Safety gets its own feed from Power. Field wiring",
            "and its terminations remain to be designed.",
        ],
        main,
    )
    save(
        "plan",
        "Plan view through housing   /   Harnesses at different heights overlap in projection. Rear plug protrusions excluded.",
    )


def elevation():
    title(
        2,
        "Service the cartridge outside the tube",
        "Remove external power and cables. Release the rear plate, support the cartridge and pull it back before connecting USB-C.",
    )
    s = 8

    def X(y):
        return 80 + y * s

    def Y(z):
        return 280 + (60 - z) * s

    def box(y, z, end, top, c, edge="none", w=1, r=0):
        rect(X(y), Y(top), (end - y) * s, (top - z) * s, c, edge, w, r)

    dimension(X(24), X(94), 250, "70    •    Main length")
    box(0, 0, 120, 60, muted, dim, 1.5, 8)
    box(4, 2, 116, 58, paper, dim, 1.3)
    box(0, 0, 4, 60, ink)
    box(116, 0, 120, 60, ink)
    box(4, 34, 17, 50, muted, dim, 1.5, 3)
    box(98.6, 16, 103, 44, grey)
    box(103, 17.5, 116, 42.5, ink)
    box(116, 19, 119.5, 41, dim)
    for name in ["Main", "Optics", "Ethernet"]:
        a, b = boxes[name]
        box(a[1], a[2], b[1], b[2], "#e0f1ec" if name == "Main" else palette[name], palette[name], 2, 3)
    for name, (a, b) in parts.items():
        body = power if name == "J9" else safety if name == "J10" else main if name in ("J2", "J3") else ink
        box(a[1], a[2], b[1], b[2], body, body, 1.4, 3)
        cx, cy = X((a[1] + b[1]) / 2), Y((a[2] + b[2]) / 2)
        text(cx, cy + 5, name, 14 if name in ("J7", "J8") else 17, paper, True, "middle")
    for name in ["J4", "J5", "J6"]:
        a, b = L["paths"][name]
        start = parts[name][1][1] if name == "J6" else a[1]
        line(X(start), Y(a[2]), X(b[1]), Y(b[2]), opt if name != "J4" else main, 5)
    line(X(4), Y(18.8), X(24.8), Y(18.8), safety, 2, "6 5")
    box(20, 3, 96, 7, grey)
    text(X(58), Y(10.6), "MAIN    /    COMPONENT SIDE", 17, main, True, "middle")
    text(X(10), Y(26), "REAR", 17, grey, True, "middle")
    text(X(109), Y(11), "LENS", 17, grey, True, "middle")
    dimension(Y(53), Y(7), X(22.9), "46", True)
    text(
        80,
        811,
        "Proposed board outline and selected body envelopes shown at nominal size. J9 sits on the far face.",
        20,
        grey,
    )
    side_note(
        898,
        "Rear interfaces",
        [
            "J4 runs from the PHY to rear magnetics.",
            "J10 faces the rear on the Safety side.",
            "J9 receives 5 V on the Power side.",
        ],
        safety,
        80,
    )
    side_note(
        898,
        "Front and service interfaces",
        [
            "J5 and J6 face the optics assembly.",
            "J2 and J3 open along the upper edge.",
            "The tube has no USB cutout.",
        ],
        main,
        575,
    )
    section(1100, 248, "Withdrawal   /   side view")
    scale = 3.95
    origin = 1115
    for n, (withdrawal, y, label) in enumerate(
        [(0, 320, "Closed"), (L["service_travel"], 537, "Pulled back 80 mm")]
    ):
        text(1100, y - 23, label, 19, grey, True)
        # Show only the near portion of the sleeve after separating the parts.
        x = origin + (4 + withdrawal) * scale
        rect(origin, y, 4 * scale, 60 * scale * 0.64, ink)
        h = scale * 0.64
        rect(origin + 24 * scale, y + 7 * h, 70 * scale, 46 * h, "#d8ede6", main, 1.7)
        for ref in ["J2", "J3"]:
            a, b = parts[ref]
            rect(origin + a[1] * scale, y + (60 - b[2]) * h, (b[1] - a[1]) * scale, (b[2] - a[2]) * h, main)
            text(origin + L["main_yz"][ref][0] * scale, y + 35 * h, ref, 17, main, True, "middle")
        if n:
            rect(origin + 40 * scale, y - 33, 14 * scale, 33 + 4.9 * h, ink, "none", 0, 4)
            line(origin + 47 * scale, y - 55, origin + 47 * scale, y - 32, grey, 6)
        for y0 in (y, y + 58 * h):
            rect(x, y0, origin + 116 * scale - x, 2 * h, grey)
        line(x, y, x, y + 60 * h, dim, 1.3, "6 5")
        if n:
            line(origin + 6 * scale, y + 30 * h, origin + 20 * scale, y + 30 * h, power, 3)
            for dy in [-6, 6]:
                line(origin + 6 * scale, y + 30 * h, origin + 9 * scale, y + 30 * h + dy, power, 3)
    text(1100, 733, "Schematic view. Sleeve continues to the right.", 19, grey)
    side_note(
        798,
        "Check with real parts",
        [
            "At 80 mm travel the J2 tool clears the tube lip",
            "by 30 mm. The J3 body clears it by 9.6 mm.",
            "Allow for fingers, cable strain relief and seals.",
        ],
        main,
    )
    side_note(
        960,
        "Flex fit remains open",
        [
            "J4 has 6.30 mm and J5 has 4.07 mm from the",
            "connector mouth to the facing board. Allow for",
            "sockets, stiffeners, insertion and latch access.",
        ],
        power,
    )
    save(
        "service",
        "Main face from the Safety side   /   Sleeve and peer boards hidden in the main projection. No production approval.",
    )


def pdf():
    import cairo
    import gi

    gi.require_version("Rsvg", "2.0")
    from gi.repository import Rsvg

    w, h = 420 * 72 / 25.4, 297 * 72 / 25.4
    surface = cairo.PDFSurface(str(HERE / "TNK-Rev1-cartridge.pdf"), w, h)
    surface.set_metadata(cairo.PDF_METADATA_TITLE, "TnK Rev 1 | Longitudinal cartridge study")
    surface.set_metadata(cairo.PDF_METADATA_CREATE_DATE, "2026-12-25T00:00:00Z")
    viewport = Rsvg.Rectangle()
    viewport.x = viewport.y = 0
    viewport.width, viewport.height = w, h
    ctx = cairo.Context(surface)
    for stem in ("plan", "service"):
        handle = Rsvg.Handle.new_from_file(str(HERE / (stem + ".svg")))
        handle.render_document(ctx, viewport)
        ctx.show_page()
    surface.finish()


if __name__ == "__main__":
    verify(L)
    plan()
    elevation()
    pdf()
