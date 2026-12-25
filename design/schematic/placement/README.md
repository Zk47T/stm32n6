# Rev 1 · Series resistor order

[Projected paths](ordering.svg) · [44 signal assignments and coordinates](ordering.csv) · [Summary CSV](summary.csv) · [Reproduce the comparison](audit.py)

## Open the electrical placement experiment

[KiCad 10 bus study](TNK-Rev1-buses.kicad_pcb) · [46 resistor positions](TNK-Rev1-buses.csv) · [Readback checks](checks.txt)

Open the PCB directly and enable the ratsnest. This copy carries **89 signal nets on 179 pads** for 44 memory and Ethernet paths. The 90 unconnected items are intentional airwires. The trial has no tracks, planes or paste. KiCad found zero geometric DRC violations under the default placement rules. The remainder of the circuit, including power, the far end of the R410 bias, RX strap branches and external ports, is outside this experiment. Do not update from the schematic or fabricate this file. The original Main placement is unchanged.

The final trial puts R406 at (52.15, 38.46) and R410 at (52.15, 37.73) mm. It keeps R131 and R406 in series with the pull-up between them. R157–R162 occupy a new 0.9 mm pitch row facing PHY pins 27–22. R163 sits by CLKOUT. This removes the two long receive paths through positions west of the PHY. TX component pin 1 faces the MCU. The additional 0201 and 0402 lands have provisional dimensions. Confirm them with assembly engineering.

| Straight segments within each group | Baseline crossings | Reordered in existing slots | Final trial | Final summed length |
|---|---:|---:|---:|---:|
| PSRAM | 146 | 30 | 30 | 298.060 mm |
| NOR | 70 | 5 | 5 | 165.440 mm |
| RGMII and CLKOUT | 66 | 22 | 21 | 351.059 mm |

The final column includes the R406 series waypoint. No bias stub or inter-group crossing is counted. A lower count makes this a useful escape experiment. Clock delay, fanout, reference continuity and actual track geometry are still open.

## First pass using only existing positions

The diagram below records the intermediate permutation. It keeps the original positions available for each package type. The native trial above includes the later RX row and two additional parts.

| Interface | Signals | Crossings, current → candidate | Total projection, mm | Longest path, mm |
|---|---:|---:|---:|---:|
| U1 ↔ U2 PSRAM | 20 | 146 → 30 | 308.59 → 298.06 | 21.29 → 18.43 |
| U1 ↔ U3 NOR | 11 | 70 → 5 | 170.02 → 165.44 | 18.25 → 17.47 |
| U1 ↔ U4 RGMII + CLKOUT | 12 + 1 | 66 → 22 | 400.02 → 392.05 | 38.51 → 36.67 |

![Projected links before and after permuting the resistor slots](ordering.svg)

## What to move

Read `candidate_slot_of` as the existing location to use for the series resistor named in that row. For example, move R101 to the current R102 centre and apply the whole permutation together. Keep signal names, memory lane assignments, resistances and physical ball numbers unchanged. All coordinates are in mm relative to Main’s rear-left PCB datum in the common top view.

- PSRAM uses the 20 existing R101–R120 positions. NOR uses R121–R131.
- The six MAC-driven RGMII paths use R132–R137. Six PHY-driven receive paths and the 125 MHz clock use R157–R163. These seven existing 0402 envelopes are labelled generic support in the placement CSV. Confirm the electrical parts and real land patterns. Review the two positions west of U4 in particular. A straight segment can cross the PHY body or pads.
- **Baseline NOR chip select is incomplete.** The XML connects U1.R17 through R131, CS_BIAS, R406 and then U3.C2. R410 biases the midpoint. The baseline has no R406 site. The two projections in the first-pass diagram use only R131 as a waypoint. The native trial adds the second part and repeats this check.

## How to repeat the check

Use Python with KiCad 10 `pcbnew`, NumPy and SciPy. Export the complete hierarchical schematic as KiCad XML, then run from the project root.

```sh
kicad-cli sch export netlist --format kicadxml -o /tmp/tnk-rev1.xml design/schematic/TNK-Rev1.kicad_sch
python3 design/schematic/placement/audit.py /tmp/tnk-rev1.xml
python3 design/schematic/placement/preview.py /tmp/tnk-rev1.xml "$(mktemp -d)/study.kicad_pcb"
```

The first command produces a fresh netlist. The audit replaces the first-pass CSVs and SVG. The preview writes a new trial board and a sibling CSV, loads the board again, checks net membership and positions, and runs DRC.

The audit reads the XML nodes on both sides of the resistors and looks up actual pad centres on a temporary copy of [the placement PCB](../../TNK-Rev1.kicad_pcb). It uses [placement.csv](../../placement.csv) only for component registration and resistor centres. A bus path has two straight segments. Count strict interior segment intersections between different paths within each bus at 1 µm coordinate precision. Touching, collinear overlap, other buses and obstructions are excluded. Multiple intersections between two paths count separately. Path length is the sum of both Euclidean segments. The search begins from the existing and minimum-total-length assignments. Within each bank it tries pair swaps, preferring fewer crossings, then shorter total length, with no increase over the original aggregate length. This is a local search. Individual paths can become longer.

These figures are a placement screen. They do not establish six-layer escape, timing, skew, impedance or DRC compliance. Check the actual U1 BGA fanout, memory ball escape and PHY pad access on the approved stackup. Reserve solid reference planes, verify resistor proximity to the applicable driver, add real resistor pads, bias branches and vias, then measure routed flight times by byte, DQS and TX/RX clock group. Some projected crossings can use different layers, and some straight paths are physically blocked.
