#!/usr/bin/env python3
"""Regenerate the independent 70 x 46 mm placement from the project's bus experiment.

Run with KiCad 10 Python and kicad-cli. Use --check to compare all saved outputs.
No edits to the schematic, baseline boards, or mechanical layout inputs.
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
NAME = "TNK-Rev1-longitudinal.kicad_pcb"
LAYOUT = json.loads((HERE / "layout.json").read_text())
LO, HI = LAYOUT["boxes"]["Main"]
WIDTH, HEIGHT = HI[1] - LO[1], HI[2] - LO[2]
ORIGIN = (110, 74)
ANCHORS = {r: (round(y - LO[1], 6), round(HI[2] - z, 6)) for r, (y, z) in LAYOUT["main_yz"].items()}
PHY = {"U4"} | {f"R{i}" for i in range(157, 164)}
KEEP = (
    set(ANCHORS)
    | PHY
    | {f"R{i}" for i in range(101, 138)}
    | {"R406", "R410"}
    | {f"CC{i}" for i in range(1, 11)}
)


def uid(key):
    return f'(uuid "{uuid5(NAMESPACE_URL, "TnK-Rev1-longitudinal/" + key)}")'


def point(x, y):
    return f"{x + ORIGIN[0]:.6f} {y + ORIGIN[1]:.6f}"


def outline():
    # The carriage captures the perimeter. No old corner holes assumed here.
    assert (WIDTH, HEIGHT) == (70, 46) and abs(HI[0] - LO[0] - 1.6) < 1e-6
    corners = [(0, 0), (WIDTH, 0), (WIDTH, HEIGHT), (0, HEIGHT)]
    for i, p in enumerate(corners):
        q = corners[(i + 1) % 4]
        yield (
            f" (gr_line (start {point(*p)}) (end {point(*q)}) (stroke (width 0.05) "
            f'(type solid)) (layer "Edge.Cuts") {uid("edge" + str(i))})'
        )
    for i, (x, y, title, size) in enumerate(
        [
            (35, -10, "TnK   /   REV 1     LONGITUDINAL MAIN     70 x 46 mm", 1.15),
            (35, -7.5, "F.Cu faces Safety    /    B.Cu faces Power    /    top edge toward roof", 0.8),
            (23, -4.2, "J2   USB-C", 0.86),
            (43, -4.2, "J3   microSD", 0.86),
            (-8, 10.8, "REAR", 1.1),
            (-8, 13.3, "J4   Ethernet", 0.84),
            (-8, 34.2, "J10   Safety", 0.84),
            (78, 18, "FRONT", 1.1),
            (78, 20.5, "J5   CSI-2", 0.84),
            (78, 36.3, "J6   LED", 0.84),
            (
                35,
                49.5,
                "J9   5 V on reverse      /      J7 + J8   fixture      /      J6   face entry",
                0.83,
            ),
            (35, 52.5, "INCOMPLETE   /   44 BUS PATHS ONLY   /   UNROUTED   /   DO NOT FABRICATE", 0.94),
            (
                35,
                55,
                "Connector envelopes and trial pads only. No power network or mounting features.",
                0.75,
            ),
        ]
    ):
        yield (
            f' (gr_text "{title}" (at {point(x, y)}) (layer "Cmts.User") {uid("text" + str(i))} '
            f"(effects (font (size {size} {size}) (thickness {size * 0.15:.3f}))))"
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
    delta = -LAYOUT["main_rotation"].get(ref, 0)
    assert delta == (90 if ref in ("J4", "J5", "J6", "J9", "J10") else 0)
    front_swap = ref == "J10"
    if front_swap:
        # The old trial was a flipped, 180-degree SM12B. Restore the front
        # library pattern by undoing the local X reflection before rotating.
        lines = [s.replace('"B.', '"F.').replace(" (justify mirror)", "") for s in lines]
    angle = int(re.search(r" (-?\d+)\)$", lines[0])[1]) + delta
    lines[0] = lines[0].split(" (at ")[0] + f" (at {point(x, y)} {angle})"
    if ref == "J6":
        lines[0] = lines[0].replace("SPACE_gh4", "TRIAL_vertical_gh4")
        lines[-1:-1] = vertical_led()
    # Keep Fab references clear of filled lands in a combined copper/Fab plot.
    offsets = {
        "J7": (6, 0),
        "J8": (6, -0.6),
        "U2": (5, 0),
        "U3": (5, 0),
        "U4": (0, -4.2),
        "J9": (4.8, 0),
        "J10": (-0.6, 0),
        "J6": (-0.3, 0),
    }
    for line in lines:
        if ref in offsets and '(property "Reference"' in line:
            dx, dy = offsets[ref]
            a = math.radians(angle)
            lx, ly = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
            line = line.replace("(at 0 0 0)", f"(at {lx:.3f} {ly:.3f} 0)")
        if ref == "J7" and "(fp_line " in line:
            continue  # old stepped window refers to guide holes outside this study
        if ref == "J7" and line == " )":
            yield (
                "  (fp_rect (start -4.7 -2.85) (end 4.7 5.85) (stroke (width 0.05) "
                f'(type solid)) (fill no) (layer "Dwgs.User") {uid("fixture")})'
            )
        if ref in ("J6", "J10") and '"F.CrtYd"' in line:
            a, b = (4.73, 3.3) if ref == "J6" else (9.73, 3.2)
            line = re.sub(r"\(start [^)]+\) \(end [^)]+\)", f"(start {-a} {-b}) (end {a} {b})", line)
        if front_swap and "(fp_circle " in line:
            line = line.replace("6.875 -1.85", "-6.875 -1.85").replace("7.045 -1.85", "-6.705 -1.85")
        if "(pad " in line and delta and ref != "J6":

            def pad_at(m):
                px = -float(m[1]) if front_swap else float(m[1])
                return f"(at {px:g} {m[2]} {angle})"

            line = re.sub(r"\(at ([^ ]+) ([^ )]+)(?: [^)]*)?\)", pad_at, line)
        yield line


def build():
    text = SOURCE.read_text()
    header = text.split(" (gr_line ", 1)[0].rstrip()
    header = header.replace("STM32N657 - placement study only", "STM32N657 - longitudinal Main study")
    out = [header, *outline(), *re.findall(r"^ \(net .+$", text, re.MULTILINE)]
    blocks = {
        re.search(r'\(property "Reference" "([^"]+)"', block)[1]: block
        for block in re.findall(r"^ \(footprint .+?^ \)$", text, re.MULTILINE | re.DOTALL)
    }
    assert len(blocks) == 456 and KEEP <= set(blocks)
    old = {
        r: tuple(float(v) - o for v, o in zip(re.search(r"\(at ([^ ]+) ([^ ]+) ", b).groups(), ORIGIN))
        for r, b in blocks.items()
        if r in KEEP
    }
    loc = {}
    for ref, (x, y) in old.items():
        anchor = "U4" if ref in PHY else "U1"
        pos = tuple(round(a + b - c, 6) for a, b, c in zip((x, y), ANCHORS[anchor], old[anchor]))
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


def check(tmp, loc):
    src = k.LoadBoard(str(shutil.copy(SOURCE, tmp)))
    pcb = k.LoadBoard(str(tmp / NAME))
    fp = {f.GetReference(): f for f in pcb.GetFootprints()}
    assert set(fp) == KEEP and len(fp) == len(pcb.GetFootprints())
    assert pcb.GetCopperLayerCount() == 6 and not pcb.GetTracks() and not pcb.GetAreaCount()
    edges = [d for d in pcb.GetDrawings() if d.GetLayer() == k.Edge_Cuts]
    assert len(edges) == 4 and {rel(d.GetStart()) for d in edges} == {(0, 0), (70, 0), (70, 46), (0, 46)}
    signals = assigned(pcb)
    assert signals == assigned(src) and len(signals) == 179 and len(set(signals.values())) == 89
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(
        [
            "ref",
            "board_x_mm",
            "board_y_mm",
            "case_Y_mm",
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
    for r in sorted(fp, key=lambda r: (r.rstrip("0123456789"), int(re.search(r"\d+", r)[0]))):
        f = fp[r]
        x, y = rel(f.GetPosition())
        assert (x, y) == loc[r]
        assert f.IsFlipped() == (r.startswith("CC") or r in LAYOUT["plus_x"])
        side = "B" if f.IsFlipped() else "F"
        (rect,) = [i for i in f.GraphicalItems() if i.GetLayer() in (k.F_CrtYd, k.B_CrtYd)]
        a, b = rel(rect.GetStart()), rel(rect.GetEnd())
        width, height = [round(abs(aa - bb), 5) for aa, bb in zip(a, b)]
        boxes[r] = (side, x, y, width, height)
        assert x >= width / 2 and x + width / 2 <= WIDTH and y + height / 2 <= HEIGHT
        assert r == "J2" or y >= height / 2
        w.writerow(
            [
                r,
                x,
                y,
                round(x + LO[1], 6),
                round(HI[2] - y, 6),
                side,
                f.GetOrientationDegrees(),
                width,
                height,
                len(f.Pads()),
                sum(bool(p.GetNetCode()) for p in f.Pads()),
                f.GetValue(),
            ]
        )
        if not r.startswith("J"):
            old = src.FindFootprintByReference(r)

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

            assert pattern(f) == pattern(old), r
    assert [len(fp[f"U{i}"].Pads()) for i in range(1, 5)] == [264, 24, 24, 41]
    for r, first in [("J6", (67.75, 38.175)), ("J10", (5.35, 27.325))]:
        assert rel(fp[r].FindPadByNumber("1").GetPosition()) == first
    # Check trial lands as well as visual bounding boxes on the loaded board.
    assert len(fp["J9"].Pads()) == 8
    for p in fp["J9"].Pads():
        if p.GetNumber().startswith("MP"):
            assert k.ToMM(p.GetDrillSize()) == (1.0, 1.9) and p.GetOrientationDegrees() == 90
    # Rear / front exits use the saved connector envelopes. J3 and J5
    # projected contacts are still drawings on F.Fab, excluded from copper DRC.
    for ref, expected in [("J4", 0), ("J5", WIDTH), ("J10", 0)]:
        (exit_box,) = [s for s in fp[ref].GraphicalItems() if s.GetLayer() == k.Dwgs_User]
        assert expected in [rel(q)[0] for q in (exit_box.GetStart(), exit_box.GetEnd())]
    shell_top = boxes["J2"][2] - boxes["J2"][4] / 2
    assert abs(shell_top + 2.1) < 1e-6
    # J9 hold-downs pierce the board. Check their actual projected copper
    # against the trial J10 courtyard on the opposite face.
    j10_right = boxes["J10"][1] + boxes["J10"][3] / 2
    slot_gap = min(
        k.ToMM(p.GetBoundingBox().GetLeft()) - ORIGIN[0] - j10_right
        for p in fp["J9"].Pads()
        if p.GetNumber().startswith("MP")
    )
    assert abs(slot_gap - 2.2) < 1e-4, slot_gap

    def gaps(face):
        for a, b in itertools.combinations(boxes, 2):
            s, x, y, w, h = boxes[a]
            t, u, v, l, m = boxes[b]
            if s == t == face:
                yield (max(abs(x - u) - (w + l) / 2, abs(y - v) - (h + m) / 2), a, b)

    report = [
        "TnK Rev 1   /   Longitudinal Main   /   INCOMPLETE PLACEMENT ONLY",
        "70 x 46 x 1.6 mm. Six copper layers. No mounting holes, tracks or zones.",
        "Board origin at case Y=24, Z=53. Board x=Y-24, y=53-Z. F.Cu faces Safety.",
        f"{len(fp)} references reloaded. All {len(ANCHORS)} layout.json anchors and both faces checked.",
        "U1-U4, 46 resistors and CC1-CC10 retain all local pad sizes, angles and positions.",
        "44 paths, 89 nets and 179 assigned pads match TNK-Rev1-buses.kicad_pcb.",
        "No power assignment or full schematic parity. CC1-CC10 remain electrically unassigned.",
    ]
    for face in ["F", "B"]:
        gap, a, b = min(gaps(face))
        assert gap > 0.14, (gap, a, b)
        report.append(f"{face} minimum same-face courtyard box gap {gap:.3f} mm ({a}, {b}).")
    report.append(f"J9 plated slot copper to front J10 courtyard {slot_gap:.3f} mm along board X.")
    report.append("J4/J10 exit drawings reach rear edge. J5 reaches front. Allow roof rail relief for J2.")
    drc = tmp / "drc.json"
    subprocess.run(
        ["kicad-cli", "pcb", "drc", "--format", "json", "-o", drc, tmp / NAME],
        check=True,
        capture_output=True,
    )
    data = json.loads(drc.read_text())
    assert not data["violations"], str(data["violations"])[:1000]
    assert len(data["unconnected_items"]) == 90
    report += [
        "KiCad CLI DRC on this subset only: 0 violations, 90 unconnected items expected.",
        "J2 and J3 exit at top. J2 shell projects 2.10 mm. J4 and J10 exit left, J5 right.",
        "J6 mates out of plane. J6 and J10 use trial GH land geometry. J10 pin 1 is uppermost.",
        "J9 faces Power. Slots, latch and housing tolerances need supplier review.",
        "J3, J4 and J5 are envelope footprints without copper pads. J2 and J9 pad IDs are provisional.",
        "J7/J8 have trial fixture pads. No fixture guides or legacy corner holes are assumed.",
        "No manufacturing release. Review remaining circuitry, package lands, rails and cable access.",
    ]
    return out.getvalue(), "\n".join(report) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify generated files without overwriting")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Geometry checks require assertions. Run without -O.")
    pcb, loc = build()
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        (tmp / NAME).write_text(pcb)
        csv_text, report = check(tmp, loc)
    for name, text in [(NAME, pcb), ("board.csv", csv_text), ("board-checks.txt", report)]:
        if args.check:
            assert (HERE / name).read_text() == text, name + " is stale or edited"
        else:
            (HERE / name).write_text(text)
    print(report, end="")


if __name__ == "__main__":
    main()
