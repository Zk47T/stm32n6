"""Reproduce first-order checks. No chamber data or certification is inferred.

Sources, limits, measurement points and deliberate assumptions are in industrial.md.
"""

import csv
import itertools
import json
import math
from pathlib import Path

from paths import loop

ROOT = Path(__file__).resolve().parent
cfg = json.loads((ROOT / "layout.json").read_text())
cold, hot = -20, 80
out = [
    "REV 1   /   ENGINEERING SCREENS ONLY   /   NO QUALIFICATION DATA",
    f"External brief {cold:+} to {hot:+} degC. See industrial.md for sources and assumptions.",
    "",
    "Thermal headroom before self-heating, uncertainty, drift, adjacent loads or design margin.",
    "Compare each point to its own limit. Positive headroom alone does not establish a pass.",
    "Device                         Cold K   Hot K   Limit location",
]
for label, lo, hi, location in [
    ("B0568 if supplied", -10, 60, "module operating range"),
    ("RTL8211F-CG", 0, 70, "ambient"),
    ("RTL8211FI-CG trial", -40, 85, "ambient"),
    ("APS256XXN-OBR-BG", -40, 85, "case"),
    ("VL53L5CX", -30, 85, "local ambient"),
    ("ISM330DLC", -40, 85, "operating temperature"),
]:
    out.append(f"{label:30s}{cold - lo:+6d}{hi - hot:+8d}   {location}")
out += [
    "",
    "U1 thermal sensitivity. Tj ceiling 125 degC. Effective path to exterior, all losses included.",
]
for watts in [1.318, 2.082]:
    out.append(
        f"At {watts:.3f} W, allowable effective rise / U1 power < {(125 - hot) / watts:.2f} K/W at {hot} degC."
    )
out += [
    "Power points from AN5036 tables 20 and 21. These are examples from ST's uncased DK.",
    "U8 sensitivity at 3.3 to 1.8 V. Ignore ground current. Use 80 K/W only as a reference.",
]
for amps in [0.2, 0.3, 0.4, 0.5]:
    loss = (3.3 - 1.8) * amps
    out.append(
        f"{amps:.2f} A   {loss:.3f} W   reference Tj at local {hot} degC = {hot + loss * 80:.1f} degC   allowable < {(125 - hot) / loss:.1f} K/W"
    )
out += [
    "",
    "Single copper path trial. Assume k=390 W/(m K), TIM k=3 W/(m K), uniform cross section.",
]
total = 0
for key, axis, k in [("pad", 1, 3), ("upright", 2, 390), ("foot", 1, 390)]:
    lo, hi = cfg["cooling"][key]
    edges = [b - a for a, b in zip(lo, hi)]
    length = edges.pop(axis)
    if key == "upright":
        length = (cfg["cooling"]["pad"][1][2] + cfg["cooling"]["pad"][0][2]) / 2 - lo[2]
    area = math.prod(edges)
    r = 1000 * length / (k * area)
    total += r
    out.append(
        f"{key:10s}  length {length:6.2f} mm    area {area:6.2f} mm2    R = {r:5.2f} K/W"
    )
out += [
    f"1-D sum {total:.2f} K/W. Excludes package, spreading, contacts, corner, panel and convection.",
    "No credit for parallel heat flow through anchors or PCB. This sum cannot predict Tj.",
    "",
    "One axial column. Illustration using the same spacer tolerance for the optics gap.",
]
tof = cfg["tof"]
gap = tof["window_y"][0] - tof["package_y"][1]
tol = 0.127
for n in (2, 3):
    out.append(
        f"{n} gaps at +/-{tol} mm each   ToF gap interval {gap - n * tol:+.3f} to {gap + n * tol:+.3f} mm"
    )
# In a fixture the gauge measures signed clearance to a nominal shim without
# bringing the cover into contact with the package. Larger shim reduces gap.
for error in (-3 * tol, 0, 3 * tol):
    measured = gap - error
    nominal = tof["shim"]
    step = 0.025
    fitted = round((nominal + measured - tof["target_gap"]) / step) * step
    result = measured + nominal - fitted
    assert 0.4 <= fitted <= 1.6 and 0 < result < 0.4
    out.append(
        f"Fixture estimate {measured:+.3f}   trial shim {fitted:.3f}   nominal corrected gap {result:.3f} mm"
    )
out.append(
    "0.025 mm trial increments. Bond, fixture accuracy, seat retention, drift and tilt excluded."
)
out += [
    "Exclude laminate thickness, flatness, sensor height, cover, mounting, preload and temperature.",
    "Use independent optical registration and measure the actual gap.",
    "",
    "Cable and flex centreline geometry. No insertions, end reinforcements or slack included.",
]
for ref, spec in cfg["loops"].items():
    a, b = spec["start"], spec["end"]
    r = spec["radius"]
    ends = [abs(pt[0] - spec["lane"]) - r for pt in (a, b)]
    free = sum(ends) + math.pi * r + abs(a[1] - b[1]) - 2 * r
    assert (
        abs(free - math.dist(a, b)) > 0
        and abs(
            free - math.fsum(math.dist(p, q) for p, q in itertools.pairwise(loop(spec)))
        )
        < 0.01
    )
    out.append(
        f"{ref}   R {r:.2f} mm    straight exits {ends[0]:.2f} and {ends[1]:.2f} mm    developed {free:.2f} mm"
    )
with (ROOT.parent / "schematic" / "interfaces.csv").open() as f:
    rows = list(csv.DictReader(f))
ports = {
    k: {r["pad_id"]: r["proposed_net"] for r in rows if r["reference"] == k}
    for k in ("J9", "J10")
}
assert ports["J9"] == {
    **{f"A{i}": "MAIN_5V" for i in (1, 2, 3)},
    **{f"B{i}": "GND" for i in (1, 2, 3)},
}
assert (
    len(ports["J10"]) == 24
    and ports["J10"]["1"] == "STOP_REQ"
    and sum(v == "NC" for v in ports["J10"].values()) == 14
)
out += [
    "",
    "J9 3 feeds + 3 returns. J10 10 assigned + 14 open. No PS1 electrical assignment on Main.",
]
print("\n".join(out))
