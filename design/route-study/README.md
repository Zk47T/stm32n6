# MB1939 C-02 · Can we remove the internal routing layer?

Run from the STM32N6 project root with Python 3. The Python code uses only the standard library. To repeat the measurements, download the MB1939 C-02 manufacturing ZIP from [ST](https://www.st.com/en/evaluation-tools/stm32n6570-dk.html#cad-resources) and save it in the location below. The repository includes the computed results.

```sh
python3 design/route-study/check_layers.py --out /tmp/tnk-route-study
```

The script reads `reference/CAD-design-files/mb1939-manufacturing.zip` directly, including the nested ODB++ archive, using only the net selections for MB1939 in [selection.csv](selection.csv). It checks all 67 selected paths against the CSV for every layer, total XY length, and via count. The original inputs remain unchanged. Use `--root` to override the current working directory. With no `--out`, files go into the adjacent `results` directory.

| Output | What it contains |
|---|---|
| [buses.csv](results/buses.csv) | Layer use for each bus, summed across selected paths |
| [paths.csv](results/paths.csv) | Net groups, planar distances and through-via counts per path |
| [summary.csv](results/summary.csv) | Separate trials projecting L3 to each outer layer, grouped by bus pair |
| [impact.csv](results/impact.csv) | Number of strict crossings for each of 23 L3 paths in each trial |
| [crossings.csv](results/crossings.csv) | Each strict crossing, layer-local ODB++ feature IDs and coordinates |

**Results.** The selected 11 NOR paths use 224.476 mm on L3, or 85.6% of their planar length. The 12 RGMII paths use 575.519 mm on L3, or 88.5%. In the same cluster PSRAM uses 470.763 mm on L1. All six CSI conductors run entirely on L6. Sums include branches where indicated and omit package, pad, via barrel, filter and resistor path lengths. They are neither electrical delays nor proposed routing targets.

**Two independent trials.** Keep all XY coordinates fixed. First project all selected L3 segments onto L1 and compare them with existing L1 traces. Repeat separately for L6. Count proper interior intersections of straight centerlines from distinct logical routes. The two totals are alternatives. Do not add them. No inner-plane geometry changes are simulated.

| Trial | Strict crossings | Distinct ordered path pairs | Distinct L3 paths affected |
|---|---:|---:|---:|
| L3 to L1 | 37 | 23 | 9 |
| L3 to L6 | 31 | 26 | 14 |

Five paths have crossings in both trials, including NOR CLK, DQS, IO3, IO4 and RGMII RXD2. Simply moving the whole L3 portion of each such path to one outer layer would conflict with the existing geometry on either choice. Even the NOR CLK and DQS pair needs replanning. A new placement, different routing, or additional vias could change the result.

**Limits.** Endpoints, collinear overlaps, trace widths, clearances, pads, vias, planes and nets outside the selected 67 paths are excluded. For example, the projected ETH_TXD3 L3 feature 602 and ETH_TXD2 bottom feature 1218 share a 0.06178 mm collinear segment and are excluded from the strict count. Orientation tests use exact integer nanoinch coordinates to avoid floating-point misclassification. A crossing in the projection is not an error on the original six-layer board. A zero count never certifies clearance. Neither trial establishes a minimum layer count for another board.

[ST AN5967 Rev 7](https://www.st.com/resource/en/application_note/an5967-getting-started-with-hardware-development-for-stm32n6-mcus-stmicroelectronics.pdf#page=27) §§12.1 and 12.3 specify dedicated ground and power layers and a minimum of four layers. Its §14.1 stack-ups are examples. The actual MB1939C stack uses L2 and L5 ground, L3 for signals and some power copper, and L4 for power distribution. Review the selected manufacturer's stack-up, reference continuity and impedance independently.
