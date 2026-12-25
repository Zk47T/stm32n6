"""Compare two packaging orientations. Does not write either design PCB.

Run with the KiCad 10 Python bindings and kicad-cli. Distances are millimetres.
The crosswise alternative preserves local connector coordinates and card spacing.
"""

import csv
import itertools
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

from check import HERE, L, verify

CARDS = ("Safety", "Main", "Power")
W, D, H = L["case"]["xyz"]
wall = L["case"]["wall"]
p = L["boxes"]
mx, my, mz = p["Main"][0]
tx, ty, tz = p["Main"][1]
centre_x = W / 2
centre_y = (my + ty) / 2
width, height = ty - my, tz - mz
# After a 90 degree turn, +Y becomes +X and +X becomes -Y. Fix the
# rearmost PCB edge at the original rear Y station to compare like depths.
ybase = my + p["Power"][1][0]


def across(a, offset=0):
    x, y, z = a
    return (centre_x + offset + y - centre_y, ybase - x, z)


def across_boxes(offset=0):
    result = {}
    for name in CARDS:
        a, b = [across(v, offset) for v in p[name]]
        result[name] = tuple(map(min, a, b)), tuple(map(max, a, b))
    return result


def hits(line, box):
    """Line segment against axis-aligned closed box in three dimensions."""
    t0, t1 = 0.0, 1.0
    for a, b, left, right in zip(*line, *box):
        if abs(b - a) < 1e-10:
            if not left <= a <= right:
                return False
        else:
            t, u = sorted(((left - a) / (b - a), (right - a) / (b - a)))
            t0, t1 = max(t, t0), min(u, t1)
            if t1 < t0:
                return False
    return True


def rotated_path(ref, offset=0):
    start, end = L["paths"][ref]
    return across(start, offset), end


def require(test, msg):
    if not test:
        raise ValueError(msg)


def j10_margin(w, shift):
    # Preserve the J10 exit relative to the edge, even in the narrow
    # counterfactual where other parts have to be moved to fit.
    loom = L["j10"]
    overhang = my - loom["turn_y"] + loom["bend"] + loom["bundle_yz"][0] / 2
    return (W - w) / 2 + shift - wall - overhang


def trial():
    import pcbnew as k

    shifts = {"J4": (2, 0), "J5": (-5, 0), "J7": (0, -2), "J8": (0, -2)}
    with (HERE / "board.csv").open() as f:
        rows = {r["ref"]: r for r in csv.DictReader(f)}
    require(len(rows) == 69, "Review moved parts against changed board")
    boxes = {}
    for r, row in rows.items():
        x, y, w, h = [
            float(row[n]) for n in ("board_x_mm", "board_y_mm", "courtyard_w_mm", "courtyard_h_mm")
        ]
        dx, dy = shifts.get(r, (0, 0))
        boxes[r] = (x + dx, y + dy, w, h, row["face"])
        if r in shifts:
            require(
                w / 2 <= x + dx <= width - w / 2 and h / 2 <= y + dy <= height - h / 2,
                r + " trial exceeds board",
            )

    def separation(a, b):
        x, y, w, h, _ = boxes[a]
        u, v, c, d, _ = boxes[b]
        return max(abs(x - u) - (w + c) / 2, abs(y - v) - (h + d) / 2)

    require(
        min(separation(a, b) for a, b in itertools.combinations(rows, 2) if boxes[a][4] == boxes[b][4]) > 0,
        "Trial overlaps a courtyard",
    )
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        source = shutil.copy(HERE / "TNK-Rev1-longitudinal.kicad_pcb", tmp)
        board = k.LoadBoard(str(source))
        origin = board.GetDesignSettings().GetAuxOrigin()
        for ref, (dx, dy) in shifts.items():
            foot = board.FindFootprintByReference(ref)
            old = foot.GetPosition()
            pos = k.ToMM(old - origin)
            require(
                all(abs(v - float(rows[ref][n])) < 1e-5 for v, n in zip(pos, ("board_x_mm", "board_y_mm"))),
                ref + " CSV differs from CAD",
            )
            foot.SetPosition(old + k.VECTOR2I_MM(dx, dy))
        file = tmp / "trial.kicad_pcb"
        k.SaveBoard(str(file), board)
        board = k.LoadBoard(str(file))
        for ref in shifts:
            pos = k.ToMM(board.FindFootprintByReference(ref).GetPosition() - origin)
            require(math.dist(pos, boxes[ref][:2]) < 1e-5, ref + " trial location")
        report = tmp / "trial.json"
        subprocess.run(
            ["kicad-cli", "pcb", "drc", "--format", "json", "-o", report, file],
            check=True,
            capture_output=True,
        )
        data = json.loads(report.read_text())
        require(
            not data["violations"] and len(data["unconnected_items"]) == 90,
            "Trial geometry or expected unrouted count changed",
        )
    report = [
        "TEMPORARY PLACEMENT ALTERNATIVE  /  Existing 70 × 46 Main outline",
        "Disposable KiCad copy. Active CAD unchanged. Connector copper and latch sweeps remain open.",
        "KiCad subset DRC 0 geometric violations, 90 unrouted connections. 69 references checked.",
    ]
    for ref in shifts:
        x, y, _, _, side = boxes[ref]
        gap, nearest = min((separation(ref, k), k) for k in boxes if k != ref and boxes[k][4] == side)
        report.append(
            f"{ref:3s} trial board xy ({x:5.2f}, {y:5.2f})    nearest same-face box {nearest} at {gap:.3f}"
        )
    for ref in ("J4", "J5"):
        a, b = L["paths"][ref]
        old = math.dist(a, b)
        span = math.dist((a[0], a[1] + shifts[ref][0], a[2]), b)
        report.append(f"{ref} exposed span, 1.48 trial socket: {old - 1.48:.2f} -> {span - 1.48:.2f}")
    report += [
        "Body spacing only. Redraw fixture and edge exits before adoption. No FPC length qualification."
    ]
    return report


def compare():
    verify(L)
    report = [
        "REV 1  /  PLACEMENT COMPARISON  /  mm",
        "Test an unchanged turn in plan. Same port faces, card spacing and 46 mm height.",
        "70 × 46 boards. Trial sleeve bore 96 × 56 before rails, hardware and tolerance.",
        "A 60 mm card is a width-only screen. Parts and harnesses would need re-placement.",
        "",
    ]
    for w, shift in [(70, 0), (70, 7), (60, 0)]:
        lo = (W - w) / 2 + shift
        hi = lo + w
        margin = j10_margin(w, shift)
        require(min(lo - wall, W - wall - hi, mz - wall, H - wall - tz) > 0, "Card does not fit bore")
        report.append(
            f"Across {w} × {height}, X {lo:.0f}..{hi:.0f}  |  area {w * height} mm²  |  J10 to left wall {margin:+.2f}  |  right board edge to wall {W - wall - hi:.2f}"
        )
    require(j10_margin(70, 0) < 0 < j10_margin(70, 7), "J10 comparison changed")
    for shift in (0, 7):
        rotated = across_boxes(shift)
        report.append(f"\nTurned cards, X offset {shift:+} mm")
        for name in reversed(CARDS):
            lo, hi = rotated[name]
            report.append(f"{name} Y {lo[1]:.1f}..{hi[1]:.1f}")
        for ref, peer in (("J4", "Power"), ("J5", "Safety")):
            direct = L["paths"][ref]
            turned = rotated_path(ref, shift)
            require(not any(hits(direct, p[n]) for n in ("Safety", "Power")), ref + " lengthwise blocked")
            crossed = [n for n in CARDS if hits(turned, rotated[n])]
            require(peer in crossed, ref + " geometry changed")
            report.append(
                f"{ref} mouth to unchanged partner PCB point  |  lengthwise {math.dist(*direct):.2f}  |  turned {math.dist(*turned):.2f}  |  turned chord intersects {', '.join(crossed)}"
            )
    report += [
        "These distances describe the geometry only. Neither obstructed line can serve as a cable path.",
        "The rotated calculation omits mating bodies, clips, bend radii, outer shields and the new support system.",
        "",
    ]
    return report


if __name__ == "__main__":
    content = "\n".join(compare() + trial()) + "\n"
    (HERE / "orientation-checks.txt").write_text(content)
    print(content, end="")
