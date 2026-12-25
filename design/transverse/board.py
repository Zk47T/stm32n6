#!/usr/bin/env python3
"""Generate the three transverse KiCad studies and verify saved geometry.

Use KiCad 10 Python and kicad-cli. --check compares all five artifacts to a
temporary rebuild. The partial Main board retains only the bus study's nets.
The peer boards are mechanical coordination files with no electrical intent.
"""

import argparse
import csv
import io
import itertools
import json
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pcbnew as k

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "schematic/placement/TNK-Rev1-buses.kicad_pcb"
NAMES = {
    "Main": "TNK-Rev1-transverse.kicad_pcb",
    "Safety": "TNK-Rev1-safety-envelope.kicad_pcb",
    "Power": "TNK-Rev1-power-envelope.kicad_pcb",
}
ORIGIN = (110, 74)
WIDTH, HEIGHT, THICKNESS = 70, 46, 1.6
FRONT = {"Main": 85, "Safety": 71.4, "Power": 57.8}
HOLES = {"H1": (4, 4), "H2": (66, 4), "H3": (66, 42), "H4": (4, 42)}
DRILL = 2.4
RADIUS = 3.4
# View through lens. All three boards share the same upper left origin.
# The mated halves share their centre. Contact numbering requires supplier CAD.
MATES = {
    "J10": (15.5, 31.25, 13, 23, "Safety control"),
    "PS1": (47, 14, 23, 13, "Safety supply"),
    "J9": (63, 27, 9, 9, "Main 5 V cable"),
}
RESERVATIONS = {
    "Main": {"J10": ("J10", "B"), "J9": ("J9", "B")},
    "Safety": {"SJ10": ("J10", "F"), "PS1": ("PS1", "B")},
    "Power": {"PP1": ("PS1", "F"), "P9": ("J9", "F")},
}
ANCHORS = {
    "U1": (31.3, 26.2),
    "U2": (51, 23.85),
    "U3": (51.3, 34.9),
    "U4": (13, 14.3),
    "J2": (23, 3.15),
    "J3": (43, 7.55),
    "J4": (4, 14.3),
    "J5": (66.05, 20.5),
    "J6": (58.5, 36.3),
    "J7": (56.8, 6.8),
    "J8": (56.8, 10.7),
}
PHY = {"U4"} | {f"R{i}" for i in range(157, 164)}
KEEP = (
    set(ANCHORS)
    | PHY
    | {f"R{i}" for i in range(101, 138)}
    | {"R406", "R410"}
    | {f"CC{i}" for i in range(1, 11)}
)


def uid(key):
    return f'(uuid "{uuid5(NAMESPACE_URL, "TnK-Rev1-transverse/" + key)}")'


def point(x, y):
    return f"{x + ORIGIN[0]:.6f} {y + ORIGIN[1]:.6f}"


def notes(board):
    yield (
        35,
        -10,
        f"TnK   /   REV 1     TRANSVERSE {board.upper()}     70 x 46 mm",
        1.15,
    )
    yield (
        35,
        -7.5,
        "Lens view    /    F.Cu toward optics    /    B.Cu toward rear panel",
        0.8,
    )
    if board == "Main":
        yield (23, -4.2, "J2   USB-C", 0.86)
        yield (43, -4.2, "J3   microSD", 0.86)
        yield (-8, 11.8, "LEFT", 1.1)
        yield (-8, 14.3, "J4   Ethernet", 0.84)
        yield (78, 18, "RIGHT", 1.1)
        yield (78, 20.5, "J5   CSI-2", 0.84)
        yield (78, 27, "J9   5 V", 0.84)
        yield (
            35,
            49.5,
            "Reverse    /    J10 to Safety    /    J9 to Power via right-side cable",
            0.82,
        )
        yield (
            35,
            52.5,
            "PARTIAL   /   44 BUS PATHS ONLY   /   UNROUTED   /   DO NOT FABRICATE",
            0.94,
        )
    else:
        if board == "Safety":
            yield (35, 49.5, "SJ10 toward Main    /    PS1 toward Power", 0.86)
        else:
            yield (35, 49.5, "PP1 toward Safety    /    P9 cable toward Main", 0.86)
        yield (
            35,
            52.5,
            "MECHANICAL ENVELOPE ONLY   /   NO ELECTRICAL LAYOUT   /   DO NOT FABRICATE",
            0.9,
        )
    yield (
        35,
        55,
        "4 x 2.40 NPTH on 62 x 38 mm    /    R3.40 hardware reserve    /    mates provisional",
        0.75,
    )


def outline(board):
    corners = [(0, 0), (WIDTH, 0), (WIDTH, HEIGHT), (0, HEIGHT)]
    for i, p in enumerate(corners):
        q = corners[(i + 1) % 4]
        yield (
            f" (gr_line (start {point(*p)}) (end {point(*q)}) (stroke (width 0.05) "
            f'(type solid)) (layer "Edge.Cuts") {uid(board + "/edge" + str(i))})'
        )
    for i, (x, y, title, size) in enumerate(notes(board)):
        yield (
            f' (gr_text "{title}" (at {point(x, y)}) (layer "Cmts.User") {uid(board + "/text" + str(i))} '
            f"(effects (font (size {size} {size}) (thickness {size * 0.15:.3f}))))"
        )


def mechanical(board, ref, xy, side, description, width=0, height=0):
    """Body reservations and actual drill features. No guessed connector pads."""
    key = board + "/" + ref
    mount = ref in HOLES
    family = "NPTH_2.40mm" if mount else f"SPACE_{width}x{height}mm"
    mirror = " (justify mirror)" if side == "B" else ""
    yield f' (footprint "{family}" (layer "{side}.Cu") {uid(key)} (at {point(*xy)} 0)'
    yield "  (attr board_only exclude_from_pos_files exclude_from_bom)"
    # Put H1 and H2 diagonally beside the drill. This keeps H1 clear of J4
    # and H2 clear of the fixture, even with F.Fab + Dwgs.User shown together.
    hdx, hdy = {
        "H1": (4.8, 0),
        "H2": (-2.7, 4.2),
        "H3": (0, -4.2),
        "H4": (0, -4.2),
    }.get(ref, (0, 0))
    for name, label, dx, dy in [
        ("Reference", ref, hdx, hdy),
        ("Value", description, 0, 0),
    ]:
        hide = "(hide yes)" if name == "Value" else ""
        yield (
            f'  (property "{name}" "{label}" (at {dx} {dy} 0) (layer "{side}.Fab") {hide} '
            f"{uid(key + name)} (effects (font (size 0.76 0.76) (thickness 0.12)){mirror}))"
        )
    if mount:
        yield (
            f'  (pad "" np_thru_hole circle (at 0 0) (size {DRILL} {DRILL}) (drill {DRILL}) '
            f'(layers "*.Cu" "*.Mask") {uid(key + "hole")})'
        )
        for layer in ["F.CrtYd", "B.CrtYd", "Dwgs.User"]:
            yield (
                f"  (fp_circle (center 0 0) (end {RADIUS} 0) (stroke (width 0.05) (type solid)) "
                f'(fill no) (layer "{layer}") {uid(key + layer)})'
            )
    else:
        a, b = width / 2, height / 2
        for layer in [f"{side}.Fab", f"{side}.CrtYd"]:
            yield (
                f"  (fp_rect (start {-a} {-b}) (end {a} {b}) (stroke (width 0.08) (type solid)) "
                f'(fill no) (layer "{layer}") {uid(key + layer)})'
            )
        if ref in ("J9", "P9"):
            yield (
                f"  (fp_rect (start {a} {-b}) (end {WIDTH - xy[0]} {b}) (stroke (width 0.05) "
                f'(type solid)) (fill no) (layer "Dwgs.User") {uid(key + "exit")})'
            )
    yield " )"
    if mount:
        # A circumscribed polygon covers the nominal tool circle on all copper layers.
        # Pads remain allowed to avoid a violation on the NPTH itself. Both component
        # courtyards and all loaded copper pad bounds are checked independently.
        n = 48
        rad = (RADIUS + 0.00001) / math.cos(math.pi / n)
        pts = []
        for i in range(n):
            a = (2 * i + 1) * math.pi / n
            pts.append(
                f"(xy {point(xy[0] + rad * math.cos(a), xy[1] + rad * math.sin(a))})"
            )
        yield (
            f' (zone (net 0) (net_name "") (layers "*.Cu") {uid(key + "rule")} (name "{ref} hardware") '
            "(hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.1) "
            "(keepout (tracks not_allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) "
            "(footprints allowed)) (fill (thermal_gap 0.3) (thermal_bridge_width 0.3)) "
            f"(polygon (pts {' '.join(pts)})))"
        )


def vertical_led():
    # Trial GH lands per KiCad Connector_JST BM04B-GHS-TBT, see ../NOTICES.md.
    for i, (number, x, y, w, h) in enumerate(
        [
            *((str(i + 1), (i - 1.5) * 1.25, 1.95, 0.6, 1.7) for i in range(4)),
            ("MP", -3.725, -1.4, 1, 2.8),
            ("MP", 3.725, -1.4, 1, 2.8),
        ]
    ):
        yield (
            f'  (pad "{number}" smd rect (at {x} {y} 90) (size {w} {h}) '
            f'(layers "F.Cu" "F.Mask") {uid("J6pad" + str(i))})'
        )
    yield (
        "  (fp_circle (center -1.875 1.95) (end -1.705 1.95) (stroke (width 0.06) "
        f'(type solid)) (fill no) (layer "F.Fab") {uid("J6pin1")})'
    )


def place(ref, block, pos):
    # Input is the deterministic, one-record-per-line export of preview.py.
    # Retain its pad/footprint UUIDs and its sparse net assignments verbatim.
    lines = block.splitlines()
    x, y = pos
    angle = 90 if ref in ("J4", "J5", "J6") else 0
    angle += int(re.search(r" (-?\d+)\)$", lines[0])[1])
    lines[0] = lines[0].split(" (at ")[0] + f" (at {point(x, y)} {angle})"
    if ref == "J6":
        lines[0] = lines[0].replace("SPACE_gh4", "TRIAL_vertical_gh4")
        lines[-1:-1] = vertical_led()
    # Keep Fab references clear of filled lands in a combined copper/Fab plot.
    offsets = {
        "J7": (0, -4.1),
        "J8": (6.5, 0),
        "U2": (5, 0),
        "U3": (0, 5.6),
        "U4": (0, -4.2),
        "J6": (-0.3, 0),
    }
    for line in lines:
        if ref in offsets and '(property "Reference"' in line:
            dx, dy = offsets[ref]
            a = math.radians(angle)
            lx, ly = (
                dx * math.cos(a) - dy * math.sin(a),
                dx * math.sin(a) + dy * math.cos(a),
            )
            line = line.replace("(at 0 0 0)", f"(at {lx:.3f} {ly:.3f} 0)")
        if ref == "J7" and "(fp_line " in line:
            continue  # old stepped window refers to guide holes outside this study
        if ref == "J7" and line == " )":
            yield (
                "  (fp_rect (start -4.7 -2.85) (end 4.7 5.85) (stroke (width 0.05) "
                f'(type solid)) (fill no) (layer "Dwgs.User") {uid("fixture")})'
            )
        if ref == "J6" and '"F.CrtYd"' in line:
            line = re.sub(
                r"\(start [^)]+\) \(end [^)]+\)",
                "(start -4.73 -3.3) (end 4.73 3.3)",
                line,
            )
        yield line


def build(board):
    text = SOURCE.read_text()
    header = text.split(" (gr_line ", 1)[0].rstrip()
    header = header.replace(
        "STM32N657 - placement study only", f"STM32N657 - transverse {board} study"
    )
    out = [header, *outline(board)]
    loc = dict(HOLES)
    for ref, xy in HOLES.items():
        out.extend(mechanical(board, ref, xy, "F", "M2 hardware"))
    for ref, (mate, side) in RESERVATIONS[board].items():
        x, y, w, h, value = MATES[mate]
        loc[ref] = (x, y)
        out.extend(mechanical(board, ref, (x, y), side, value, w, h))
    if board != "Main":
        out[0] = header.replace(
            "44 high-speed paths only. No tracks.", "Mechanical envelope only."
        )
        return "\n".join(out + [")", ""]), loc
    out.extend(re.findall(r"^ \(net .+$", text, re.MULTILINE))
    blocks = {
        re.search(r'\(property "Reference" "([^"]+)"', block)[1]: block
        for block in re.findall(
            r"^ \(footprint .+?^ \)$", text, re.MULTILINE | re.DOTALL
        )
    }
    assert len(blocks) == 456 and KEEP <= set(blocks)
    old = {
        r: tuple(
            float(v) - o
            for v, o in zip(re.search(r"\(at ([^ ]+) ([^ ]+) ", b).groups(), ORIGIN)
        )
        for r, b in blocks.items()
        if r in KEEP
    }
    for ref, (x, y) in old.items():
        anchor = "U4" if ref in PHY else "U1"
        pos = tuple(
            round(a + b - c, 6) for a, b, c in zip((x, y), ANCHORS[anchor], old[anchor])
        )
        if ref.startswith("J"):
            pos = ANCHORS[ref]
        elif ref in ANCHORS:
            assert pos == ANCHORS[ref], (ref, pos)
        loc[ref] = pos
        out.extend(place(ref, blocks[ref], pos))
    return "\n".join(out + [")", ""]), loc


def assigned(b):
    return {
        (f.GetReference(), p.GetNumber()): p.GetNetname()
        for f in b.GetFootprints()
        for p in f.Pads()
        if p.GetNetCode()
    }


def rel(p):
    return tuple(round(v - o, 6) for v, o in zip(k.ToMM(p), ORIGIN))


def pattern(part):
    return sorted(
        (
            p.GetNumber(),
            k.ToMM(p.GetPosition() - part.GetPosition()),
            k.ToMM(p.GetSize()),
            p.GetOrientationDegrees(),
        )
        for p in part.Pads()
    )


def gap(a, b):
    x, y, w, h = a
    u, v, l, m = b
    return max(abs(x - u) - (w + l) / 2, abs(y - v) - (h + m) / 2)


def annulus_margin(box, xy):
    x, y, w, h = box
    return (
        math.hypot(max(abs(x - xy[0]) - w / 2, 0), max(abs(y - xy[1]) - h / 2, 0))
        - RADIUS
    )


def check(tmp, board, loc, src):
    path = tmp / NAMES[board]
    pcb = k.LoadBoard(str(path))
    fp = {f.GetReference(): f for f in pcb.GetFootprints()}
    expected = (
        set(HOLES) | set(RESERVATIONS[board]) | (KEEP if board == "Main" else set())
    )
    assert set(fp) == set(loc) == expected and len(fp) == len(pcb.GetFootprints())
    assert pcb.GetCopperLayerCount() == 6 and not pcb.GetTracks()
    assert abs(k.ToMM(pcb.GetDesignSettings().GetBoardThickness()) - THICKNESS) < 1e-5
    assert pcb.GetAreaCount() == len(HOLES)
    for z in pcb.Zones():
        assert z.GetIsRuleArea() and z.GetDoNotAllowTracks() and z.GetDoNotAllowVias()
        assert z.GetDoNotAllowZoneFills() and len(z.GetLayerSet().CuStack()) >= 6
    edges = [d for d in pcb.GetDrawings() if d.GetLayer() == k.Edge_Cuts]
    assert len(edges) == 4 and {rel(d.GetStart()) for d in edges} == {
        (0, 0),
        (70, 0),
        (70, 46),
        (0, 46),
    }
    signals = assigned(pcb)
    if board == "Main":
        assert (
            signals == assigned(src)
            and len(signals) == 179
            and len(set(signals.values())) == 89
        )
    else:
        assert not signals
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(
        [
            "ref",
            "board_x_mm",
            "board_y_mm",
            "case_X_mm",
            "case_Z_mm",
            "face",
            "kicad_deg",
            "courtyard_w_mm",
            "courtyard_h_mm",
            "pads",
            "assigned_pads",
            "study_value",
        ]
    )
    boxes = {}
    sides = {}
    for r in sorted(
        fp, key=lambda r: (r.rstrip("0123456789"), int(re.search(r"\d+", r)[0]))
    ):
        f = fp[r]
        xy = rel(f.GetPosition())
        x, y = xy
        assert xy == loc[r]
        side = "B" if f.IsFlipped() else "F"
        sides[r] = side
        if r in HOLES:
            (pad,) = list(f.Pads())
            assert pad.GetAttribute() == k.PAD_ATTRIB_NPTH and k.ToMM(
                pad.GetDrillSize()
            ) == (DRILL, DRILL)
            assert rel(pad.GetPosition()) == HOLES[r]
            rings = [
                i for i in f.GraphicalItems() if i.GetLayer() in (k.F_CrtYd, k.B_CrtYd)
            ]
            assert {i.GetLayer() for i in rings} == {k.F_CrtYd, k.B_CrtYd}
            assert all(k.ToMM(i.GetRadius()) == RADIUS for i in rings)
            width = height = RADIUS * 2
            side = "TH"
        else:
            (rect,) = [
                i for i in f.GraphicalItems() if i.GetLayer() in (k.F_CrtYd, k.B_CrtYd)
            ]
            a, b = rel(rect.GetStart()), rel(rect.GetEnd())
            width, height = [round(abs(aa - bb), 5) for aa, bb in zip(a, b)]
            boxes[r] = (x, y, width, height)
            if r in RESERVATIONS[board]:
                pair, face = RESERVATIONS[board][r]
                assert (
                    (x, y, width, height) == MATES[pair][:4]
                    and side == face
                    and not len(f.Pads())
                )
            else:
                assert side == ("B" if r.startswith("CC") else "F")
            if r in KEEP and not r.startswith("J"):
                assert pattern(f) == pattern(src.FindFootprintByReference(r)), r
            for pad in f.Pads():
                b = pad.GetBoundingBox()
                extents = (
                    *rel(b.GetCenter()),
                    k.ToMM(b.GetWidth()),
                    k.ToMM(b.GetHeight()),
                )
                assert min(annulus_margin(extents, h) for h in HOLES.values()) > 0, r
        assert (
            x >= width / 2
            and x + width / 2 <= WIDTH
            and y + height / 2 <= HEIGHT
            and (r == "J2" or y >= height / 2)
        )
        w.writerow(
            [
                r,
                x,
                y,
                round(15 + x, 6),
                round(53 - y, 6),
                side,
                f.GetOrientationDegrees(),
                width,
                height,
                len(f.Pads()),
                sum(bool(p.GetNetCode()) for p in f.Pads()),
                f.GetValue(),
            ]
        )
    report = [f"{board}  /  {len(fp)} references  /  F.Cu at Y={FRONT[board]:.1f} mm"]
    if board == "Main":
        assert [len(fp[f"U{i}"].Pads()) for i in range(1, 5)] == [264, 24, 24, 41]
        assert rel(fp["J6"].FindPadByNumber("1").GetPosition()) == (60.45, 38.175)
        assert abs(boxes["J2"][1] - boxes["J2"][3] / 2 + 2.1) < 1e-6
        report += [
            "U1-U4, 46 resistors and CC1-CC10 retain local pad geometry and cluster locations.",
            "44 paths, 89 nets and 179 assigned pads match TNK-Rev1-buses.kicad_pcb.",
            "No power assignment or full schematic parity. CC1-CC10 remain electrically unassigned.",
        ]
        for face in "FB":
            space, one, two = min(
                (gap(boxes[a], boxes[b]), a, b)
                for a, b in itertools.combinations(boxes, 2)
                if sides[a] == sides[b] == face
            )
            assert space > 0.14, (space, one, two)
            report.append(
                f"{face} minimum same-face courtyard box gap {space:.3f} mm ({one}, {two})."
            )
        space, nearest = min(
            (gap(boxes["J10"], b), r) for r, b in boxes.items() if sides[r] == "F"
        )
        assert space > 0
        report.append(
            f"Projected J10 to nearest front courtyard {space:.3f} mm ({nearest})."
        )
        for ref, edge in [("J4", 0), ("J5", WIDTH), ("J9", WIDTH)]:
            (ex,) = [i for i in fp[ref].GraphicalItems() if i.GetLayer() == k.Dwgs_User]
            assert edge in [rel(v)[0] for v in (ex.GetStart(), ex.GetEnd())]
        assert gap(boxes["J5"], boxes["J9"]) < 0 and sides["J5"] != sides["J9"]
        report += [
            "J2 and J3 exit up. J2 overhang 2.10 mm. J4 exits left, J5 and J9 right.",
            "J9 projects behind J5. Keep both SMT and verify opposite-side clearance on final lands.",
            "J6 uses trial vertical GH pads. J7 and J8 retain the provisional test fixture.",
        ]
    else:
        a, b = boxes.values()
        assert gap(a, b) > 0
        report.append(
            "Mechanical placeholders only. The copper layer count is a template, pending peer design."
        )
    spare, hole, ref = min(
        (annulus_margin(b, xy), n, r)
        for n, xy in HOLES.items()
        for r, b in boxes.items()
    )
    assert spare > 0, (spare, hole, ref)
    report.append(
        f"Minimum courtyard to R{RADIUS:.2f} hardware circle {spare:.3f} mm ({hole}, {ref})."
    )
    drc = tmp / "drc.json"
    subprocess.run(
        ["kicad-cli", "pcb", "drc", "--format", "json", "-o", drc, path],
        check=True,
        capture_output=True,
    )
    data = json.loads(drc.read_text())
    assert not data["violations"], str(data["violations"])[:1200]
    count = len(data["unconnected_items"])
    assert count == (90 if board == "Main" else 0), count
    report.append(
        f"KiCad CLI DRC on this subset only: 0 violations, {count} unconnected items."
    )
    return out.getvalue(), report


def validate_assembly():
    """Catch disagreement between the enclosure and independently generated boards."""
    layout = json.loads((HERE / "layout.json").read_text())
    for board, y in FRONT.items():
        lo, hi = layout["boxes"][board]
        assert lo == [15, round(y - THICKNESS, 6), 53 - HEIGHT] and hi == [
            15 + WIDTH,
            y,
            53,
        ], board
    assert layout["hole_xz"] == [[x + 15, 53 - y] for x, y in HOLES.values()]
    assert layout["mount"]["drill"] == DRILL
    assert layout["mount"]["reserve_radius"] == RADIUS
    for name, pair in layout["mates"].items():
        x, y, w, h, _ = MATES[name]
        assert (pair["xz"], pair["width"], pair["height"]) == ([x + 15, 53 - y], w, h)
        for board, ref, side in zip(pair["boards"], pair["pair"], "BF", strict=True):
            assert RESERVATIONS[board][ref] == (name, side)
        front, rear = pair["boards"]
        assert (
            abs(FRONT[front] - THICKNESS - FRONT[rear] - layout["mount"]["spacer"])
            < 1e-6
        )
    assert set(layout["mates"]) == {"J10", "PS1"}
    for ref in ["J4", "J5", "J9"]:
        x, y = ANCHORS[ref] if ref in ANCHORS else MATES[ref][:2]
        loop = layout["loops"][ref]
        assert abs(loop["start"][2] - (53 - y)) < 1e-6
        if ref == "J9":
            assert loop["end"][2] == loop["start"][2]
        else:
            exit_x = x + 15 + (-3.1 if ref == "J4" else 2.88)
            assert abs(loop["start"][0] - exit_x) < 1e-6


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify generated files without overwriting",
    )
    args = parser.parse_args()
    if not __debug__:
        parser.error("Geometry checks require assertions. Run without -O.")
    validate_assembly()
    files = {}
    report = [
        "TnK Rev 1   /   Transverse stack   /   INCOMPLETE PLACEMENT ONLY",
        "Each card 70 x 46 x 1.6 mm. Local lens view x=X-15, y=53-Z. F.Cu faces optics.",
        "Four aligned 2.40 mm NPTHs per card on a 62 x 38 mm pattern.",
        "Both faces reserve R3.40 at each hole. Tracks, vias and pours excluded on every copper layer.",
        "No tracks or copper pours. Connector body reservations without lands for J3-J5, J9, J10 and peers.",
    ]
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        src = k.LoadBoard(str(shutil.copy(SOURCE, tmp)))
        for board, name in NAMES.items():
            files[name], loc = build(board)
            (tmp / name).write_text(files[name])
            csv_text, block = check(tmp, board, loc, src)
            if board == "Main":
                files["board.csv"] = csv_text
            report += ["", *block]
    report += [
        "",
        "Opposing body centres in common lens view. Verify mating datums and pin maps with supplier drawings.",
    ]
    for a, b, key in [("Main", "Safety", "J10"), ("Safety", "Power", "PS1")]:
        distance = FRONT[a] - THICKNESS - FRONT[b]
        assert abs(distance - 12) < 1e-5
        x, y, w, h, _ = MATES[key]
        report.append(
            f"{a} to {b} via {key} at ({x:g}, {y:g}) mm, {w} x {h} mm envelope, {distance:.2f} mm gap."
        )
    report.append(
        "J9 to P9 uses a separate right-side cable. No direct connection through Safety."
    )
    report.append(
        "No manufacturing release. Verify support circuits, lands, thermal path and wiring in hardware."
    )
    files["board-checks.txt"] = "\n".join(report) + "\n"
    for name, text in files.items():
        if args.check:
            assert (HERE / name).read_text() == text, name + " is stale or edited"
        else:
            (HERE / name).write_text(text)
    print(files["board-checks.txt"], end="")


if __name__ == "__main__":
    main()
