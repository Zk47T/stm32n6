"""Draw both top views at the same scale, using the screened rigid rotation."""

import math

from compare import (
    CARDS,
    HERE,
    L,
    across,
    across_boxes,
    compare,
    j10_margin,
    rotated_path,
)
from draw import (
    circle,
    g,
    grey,
    ink,
    line,
    main,
    muted,
    palette,
    paper,
    power,
    rect,
    safety,
    text,
)

scale = 5.5
red = "#b5362a"
slate = "#42535d"
ghost = "#f4f7f8"
notes = "#e2ebef"


def draw(top, left, turn):
    def pt(x, y, *_):
        return left + (120 - y) * scale, top + x * scale

    def box(lo, hi, color, stroke="none", width=1, r=0):
        a, b = pt(lo[0], hi[1])
        rect(a, b, (hi[1] - lo[1]) * scale, (hi[0] - lo[0]) * scale, color, stroke, width, r)

    def label(x, y, caption, fill=ink, n=20, angle=0):
        u, v = pt(x, y)
        text(u, v + 6, caption, n, fill, True, "middle", angle)

    def path(points, color, thick=4, dash="none"):
        xy = " ".join(f"{a:.2f},{b:.2f}" for a, b in [pt(*p) for p in points])
        g.append(
            f'<polyline points="{xy}" fill="none" stroke="{color}" stroke-width="{thick}" stroke-linejoin="round" stroke-dasharray="{dash}"/>'
        )

    box((0, 0), (100, 120), muted, slate, 2, 7)
    box((2, 4), (98, 116), ghost, "#97aab3")
    for a, b in ((0, 4), (116, 120)):
        box((0, a), (100, b), ink)
    for i, (a, b) in enumerate(((98.6, 103), (103, 111), (111, 119))):
        box((35 + i, a), (65 - i, b), slate if not i else ink, grey, 1.5, 2)
    for y in range(111, 119):
        line(*pt(38, y), *pt(62, y), grey, 1)
    for k in ("Ethernet", "Optics"):
        box(*L["boxes"][k], palette[k])
    for name, (x, _) in L["rear_xz"].items():
        box((x - 9, 4), (x + 9, 16), notes, "#8299a3", 1.4, 4)
        label(x, 10, name, ink, 14)
    for name in CARDS:
        a, b = (across_boxes() if turn else L["boxes"])[name]
        box(a, b, palette[name])
    # U-turn is below the M12s. Its outer contour includes the trial bundle.
    q = L["j10"]
    near, far = 18.725, 46.275
    r = q["bend"]
    y = q["turn_y"]
    loop = [(near, 24.8)]
    for i in range(31):
        t = i * math.pi / 60
        loop.append((near + r - r * math.cos(t), y - r * math.sin(t)))
    for i in range(31):
        t = i * math.pi / 60
        loop.append((far - r + r * math.sin(t), y - r * math.cos(t)))
    loop.append((far, 24.8))
    if turn:
        loop = [across((x, y, 18.8)) for x, y in loop]
    path(loop, red if turn else safety, q["bundle_yz"][0] * scale)
    for i, j in [(16.6, 20.85), (44.15, 48.4)]:
        if turn:
            box(across((j, 24.8, 18.8)), across((i, 30.2, 18.8)), safety)
        else:
            box((i, 24.8), (j, 30.2), safety)
    for ref in ["J4", "J5"]:
        a, b = rotated_path(ref) if turn else L["paths"][ref]
        path((a, b), red if turn else main, 3 if turn else 5, "9 6" if turn else "none")
        circle(*pt(*a), 5.5, red if turn else main, paper, 3)
        if turn:
            # Mark the exact intersections with the far, intervening peer.
            peer = across_boxes()["Power" if ref == "J4" else "Safety"]
            yc = (peer[0][1] + peer[1][1]) / 2
            xc = a[0] + (yc - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            u, v = pt(xc, yc)
            circle(u, v, 12, red, paper, 2)
            for s in [-1, 1]:
                line(u - 5, v - s * 5, u + 5, v + s * 5, red, 3)
    j9 = [
        (50, 34),
        (60.35, 34),
        (62.8, 34.5),
        (64.84, 35.86),
        (66.2, 37.92),
        (66.7, 40.35),
        (66.7, 57.65),
        (67.2, 60.1),
        (68.56, 62.14),
        (70.62, 63.5),
        (73.05, 64),
        (83.4, 64),
    ]
    path([across((x, y, 17)) for x, y in j9] if turn else j9, power, 4)
    if turn:
        label(19, 44, "J9", power, 17)
        label(32, 87, "SAFETY", safety, 20, -90)
        label(50, 54, "MAIN", main, 20, -90)
        label(70, 30, "POWER", power, 20, -90)
        label(10, 72, "J10", red, 17)
        label(20, 68, "J4", red, 17)
        label(90, 63, "J5", red, 17)
        label(94, 34, "Blocked spans", red, 17)
    else:
        label(10, 59, "SAFETY", safety)
        label(43, 59, "MAIN", main)
        label(91, 59, "POWER", power)
        label(31, 29, "J10", safety, 18)
        label(56, 26, "J4", main, 18)
        label(56, 91, "J5", main, 18)
        label(26, 65, "STOP_REQ  +  SPI5", grey, 16)
        label(71, 48, "J9   /   5 V", power, 17)
    text(left, top + 585, "LENS", 17, grey, True)
    text(left + 330, top + 585, "120 mm optical axis", 18, grey, True, "middle")
    text(left + 660, top + 585, "REAR PLATE", 17, grey, True, "end")


if __name__ == "__main__":
    compare()
    g.clear()
    g.append('<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1080" viewBox="0 0 1600 1080">')
    rect(0, 0, 1600, 1080, paper)
    text(66, 50, "TnK    /    REV 1      •      MOUNTING STUDY", 20, main, True)
    text(1534, 50, "PLAN VIEW     /     SAME SCALE", 18, grey, True, "end")
    text(66, 112, "How the three boards fit inside the camera", 44, ink, True)
    text(
        66,
        158,
        "Both layouts use 70 × 46 mm cards. Lens and Ethernet landings stay fixed. The tube measures 100 × 60 × 120 mm outside.",
        23,
        grey,
    )
    for left, turned, subtitle, color in [
        (89, False, "A    Lengthwise   /   current design", main),
        (851, True, "B    Crosswise   /   centred rotation", ink),
    ]:
        text(left, 225, subtitle, 27, color, True)
        draw(288, left, turned)
    line(66, 898, 1534, 898, muted)
    text(89, 943, "Direct links to both ends", 25, main, True)
    text(89, 981, "J4 and J5 reach the two carriers without crossing a board.", 21, ink)
    text(89, 1015, "Check the short flexes and the central heat path.", 21, grey)
    text(851, 943, f"J10 overlaps the inner wall by {-j10_margin(70, 0):.2f} mm", 25, red, True)
    text(851, 981, "A 7 mm offset clears J10. Both dashed lines still hit boards.", 21, ink)
    text(851, 1015, "Dashed lines show direct distances through solid boards.", 21, grey)
    g.append("</svg>")
    (HERE.parents[1] / "img" / "orientation.svg").write_text("\n".join(g) + "\n")
