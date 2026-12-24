# TnK A0 · Mainboard placement and Gigabit Ethernet

[KiCad placement](TNK-A0.kicad_pcb) · [Compare both faces and transformer options](views.html) · [Annotated review, 4 pages](TNK-A0-review.pdf) · [Top](top.png) · [Bottom](bottom.png) · [Perspective](angle.png) · [Blender scene](TNK-A0.blend) · [Earlier transformer option](magnetics-on-main.png)

**Start the Main layout on six layers. Keep Gigabit Ethernet independent of the 24 V Power Board.** This is a component placement proposal for the V1.2 brief, with the DK memory interfaces, two USB ports and separate connections for Power and Safety. The model reserves a short Ethernet flex at J4. The final choice depends on the port location, PHY guidance and measurements. No complete schematic, routed Main PCB, connector release or enclosure fit is implied.

## Edit the placement

Open [TNK-A0.kicad_pcb](TNK-A0.kicad_pcb) directly in KiCad 10. Toggle **F.Fab / B.Fab** for body outlines and projected contacts, **F.CrtYd / B.CrtYd** for envelope limits, and **F.Cu / B.Cu** for trial lands. All 448 components or groups can be selected and moved independently. Four mounting holes are separate footprints. The PCB origin for the CSV is at sheet coordinates (110, 74) mm. The grid and auxiliary origins are set there. KiCad rotation uses the opposite sign from the CSV.

The board has six copper layers with four named inner layers. U1–U5 and CC1–CC10 have unconnected trial lands, with no paste definition. The other objects reserve space. Both memory packages omit A1 and retain C3. The earlier body-only check missed microSD anchor and regulator clearances. The current placement shifts C132–C135, C217–C219 and R235–R237 and rechecks projected lands in [placement_geometry.py](placement_geometry.py). Changing the board manually does not update the CSV, Blender model or images. The optional generator creates a new file from the saved CSV and refuses to overwrite an existing PCB.

All parts are excluded from BOM and placement exports. Replace the study footprints with the final library parts and reconcile with a schematic before routing. KiCad DRC on this board cannot establish electrical connectivity or validate the eventual stack-up. [Source acknowledgments](NOTICES.md)

## What the big 1000BASE-T part does

The earlier black block marked **T1** represents four Ethernet isolation transformers in one package. [Pulse HX5004NL](https://productfinder.pulseeng.com/doc_type/WEB301/doc_num/HC500/doc_part/HC500.pdf) provided a size reference. It reserved 16.51 × 17.53 mm including leads and 5.72 mm of height. This was an illustration, with no selection of transformer ratio, center taps or choke network for production. The small **U4** next to it is the active physical-layer transceiver (PHY). The STM32 contains the Ethernet controller (MAC). 1000BASE-T means 1 Gbit/s copper Ethernet over four pairs. A two-pair 100BASE-TX port would not meet the target.

The [DK schematic, sheet 13](https://www.st.com/en/evaluation-tools/stm32n6570-dk.html) uses a Realtek RTL8211F-CG and a 48F-01GYDXNL RJ45 with integrated magnetics. The DK hides the transformer inside the jack. Removing that jack also removes its isolation and LED circuitry. Check PHY strap loading, PHY address, clock delays, reset and LED behavior in the replacement. Evaluate the industrial FI version in the [Realtek family](https://www.realtek.com/Product/Index?cate_id=194&id=3975&menu_id=291) for the sealed −20…+80 °C application. Confirm pin, strap and temperature limits for the actual ordering code.

### Ethernet paths that bypass Power

| Option | Arrangement from Main to rear panel | When to choose it |
|---|---|---|
| **A · Flex model** | STM32 → RGMII → PHY → J4 → short controlled-impedance flex → small port PCB with integrated-magnetics M12 X-coded receptacle | When the adapter can sit immediately behind J4 and testing confirms the complete PHY-to-magnetics channel. A passive M12 with discrete magnetics on the adapter is another packaging choice. A separate port PCB needs mechanical and cost approval. |
| **B · Harness** | STM32 → RGMII → PHY → T1 on Main → four twisted pairs in a shielded cable → passive eight-contact M12 X-coded bulkhead | Prefer this for first electrical bring-up when panel spacing, converter noise or cable length is uncertain. Keep the unisolated path local. Provide strain relief and a proper cable termination. The [older rendering](magnetics-on-main.png) shows the area cost, with a different probe position. |
| **C · Direct mount if geometry allows** | PHY → short Main PCB traces → M12 with integrated magnetics mounted directly on Main | Eliminates the internal channel and adapter. Check the rear-panel datum, mounting loads, sealing and clearances before adopting. |

Use **one** compatible transformer bank. A generic passive M12 cannot replace it. Keep the RGMII bus, management, reset and reference clock on Main. A 24 V trace, 5 V supply, Safety signals or Power Board pass-through has no place in the proposed Ethernet flex. No PoE power circuit is assumed. The flex option carries **unisolated, PHY-side MDI** signals until they reach the port. The harness option carries **isolated, cable-side pairs** after T1. Do not join their grounds or connect a shield to logic return by default.

### J4 design and validation

- [Hirose FH41-15S-0.5SH(99)](https://www.hirose.com/en/product/p/CL0580-2222-2-99) supplies the 11.5 × 6.2 × 2.5 mm envelope. The illustrative 15-contact, 0.5 mm, bottom-contact ZIF has space for eight signal conductors and seven other positions. Assign reference or guard contacts together with the flex vendor, after selecting the exact construction and matching connectors. Confirm shield termination, center-tap requirements, contact side and pin-1 reversal. A pitch match with a camera ribbon gives no assurance of impedance or compatibility.
- [HARTING 21033812824](https://www.harting.com/en-GB/p/M12-MAGNETICS-X-CODED-STRAIGHT-POE-1GB-21033812824) is a real 1 Gbit/s X-coded, eight-contact PCB adapter with integrated magnetics. Its SMT terminals require a PCB. Its stated −40…+85 °C component limits and IP65/IP67 **when mated** do not qualify the finished camera. Check the cutout, orientation, mounting load, gasket, unmated cap and thermal rise. Verify magnetics ratio, PHY-side bias and decoupling, common-mode choke, cable termination, ESD protection and isolation clearances against the exact schematics.
- **Distance matters.** J4 and U4 have aligned centers at x = 13 mm, with a 12.15 mm center separation and a 6.15 mm nominal envelope gap. These are mechanical dimensions. The [DK MDI traces](route-study/results/paths.csv) measure 11.56–12.35 mm from PHY to jack without vias. Measure the complete new path, including both launches, both connectors, flex and port PCB. [TI SNLA387, p. 2](https://www.ti.com/lit/an/snla387/snla387.pdf#page=2) uses 100 Ω differential ±10% and under 50.8 mm for its PCB MDI traces. Treat that as an early screening reference. It does not specify a permissible Realtek flex length. For example, if PCB traces and launches take 18 mm, a 25 mm flex gives 43 mm physical length. A 50 mm flex gives 68 mm. Neither calculation certifies the channel.
- Request the vendor's impedance and crosstalk data for **four simultaneous pairs**. Keep pairs adjacent and balanced with continuous references, few transitions and no test stubs. Keep the channel clear of switch nodes and the 24 V harness. Follow transformer metal keepouts, ESD and chassis guidance at the port. Keep the isolation boundary intact through mounting screws, connectors, shields and test equipment.
- Validate a coupon at the shortest and longest real lengths and bends. Measure differential TDR, return loss, insertion loss, mode conversion and pair-to-pair crosstalk. Exercise 1000BASE-T in both directions with known-good link partners, representative external cable, maximum AI/SD/LED load, Power converters switching, hot/cold cycles and final grounding. Log speed, renegotiations, PHY errors, frame check errors and packet loss. Include ESD, emissions, immunity, vibration, cable retention and seal tests. A link LED alone is insufficient.

## Placement and mechanical coordination

The proposed board lies along **width × depth** in the 100 × 60 × 120 mm *external* envelope. The 62 mm dimension runs along the 120 mm axis. The 60 mm height has to hold the PCB stack and harnesses. With only 76 mm and 62 mm consumed by the PCB, the gross allowances are 24 mm across width and 58 mm along depth **before** walls, optics, seals, standoffs, service plugs and panel hardware. Placing the board across the 60 mm face would fail. Put the rear edge close to the Ethernet port if using A.

[Coordinates](placement.csv) are in millimetres in a common **top projection**. Origin at the upper-left board corner before rounding, +X right, +Y toward optics. Width and depth include the rotation. The angle is a visual hint, unsuitable for assembly machines. The bottom picture uses x′ = 76 − x with the same y. Outline 76 × 62 × 1.6 mm, corner radius 2.5 mm. Proposed Ø2.7 holes at x = 3.6 and 72.4, y = 3.6 and 58.4. The envelope check reserves a 3.1 mm radius around each mounting center. Bare header bodies reach about 4.2 mm on each side. Reserve more height for installed plugs, wire exits, latch tools and thermal interfaces.

| Interface | Face | Center x, y in mm | Mechanical action |
|---|---|---|---|
| J4 · Ethernet | Top | 13, 4 | Exit toward rear M12, y decreasing. Reserve the path in the Power PCB outline or beside it, with no electrical interposer. Confirm flex bend and connector access. |
| J2 · native USB / J3 · SD | Top | 28, 3.15 / 45.1, 7.55 | Rear service access. USB shell extends 2.1 mm. Check actual card ejection and interference with M12 assembly. |
| J1 · probe USB | Top | 3.15, 37.55 | Left exit, 2.1 mm shell overhang. Treat both USB ports as internal service points pending a sealed access design. |
| J5 · camera / J6 · LED | Top | 30.6, 58.05 / 46.4, 57.8 | Camera exits toward optics, y increasing. Confirm 22-pin mating orientation, sensor board supply and MCLK. LED header reserves a separate harness. |
| J9 · power | Bottom | 64, 8.7 | Keyed six-way body for space planning. Agree 5 V and return allocation, hot current rating, drop, inrush, ripple, sequence and backfeed protection. |
| J10 · Safety | Bottom | 39.6, 10.2 | Keyed twelve-way body for space planning. Agree SPI, dedicated STOP_REQ, ground or isolation, timeout and power-loss behavior. |

The Power Board takes 24 V and supplies Main with 5 V. A separate branch supplies Safety. Freeze the rear M12 axes and connector mounting side, shared XYZ datum, standoffs, stack heights, maximum Power components, switch-node and harness exclusion zones, cable lengths and assembly sequence together. Slides 1 and 2 disagree about rear port count. Reserve room for three pending confirmation. J4 here is local to TnK A0. It has no electrical relationship to NE301 J4.

[Placement check](placement-check.txt) covers 448 representative bodies or pad groups and eight USB stake exits. No same-side box overlaps were found. Closest nominal gaps are 0.145 mm top and 0.160 mm bottom. These checks omit tolerances, detailed courtyards, cables, contact access, connector mates and the enclosure. The Blender scene groups each placement by reference. The DK STEP provided USB, microSD and CSI geometry. KiCad library models represent JST GH, QFN and buttons. Other parts use simplified geometry. Text and lands are illustrative. The parts list includes estimates and reservations. The port PCB, Power and Safety assemblies, cables and external connectors are outside the model.

## Four, six or eight layers

| Option | Evidence and decision |
|---|---|
| **4** | [ST AN5967 §§12.1–12.3](https://www.st.com/resource/en/application_note/an5967-getting-started-with-hardware-development-for-stm32n6-mcus-stmicroelectronics.pdf#page=27) sets a four-layer minimum with dedicated ground and power. [MB1940 C-02](https://www.st.com/en/evaluation-tools/nucleo-n657x0-q.html) demonstrates the X0 on four with no fitted x16 PSRAM and only 10/100 RMII. A two-signal-layer trial must preserve all TnK functions, avoid plane splits under high-speed traces and meet timing and power criteria. Compare total manufacturing and rework cost after routing. |
| **6** | [MB1939 C-02](https://www.st.com/en/evaluation-tools/stm32n6570-dk.html) demonstrates X0, x16 PSRAM, x8 flash, CSI-2 and RGMII. Start with L1 signals / L2 solid GND / L3 signals / L4 rails / L5 solid GND / L6 signals. Specify close coupling of L3 to L2 and ask the fabricator to solve impedances and tolerances. U1 moves from the DK bottom to the proposed top. Preserve local pin orientation, then re-route. |
| **8** | Keep as a fallback if the full layout cannot meet return continuity, timing, rail drop, isolation or manufacturing limits. [ST AN5967 §14.1](https://www.st.com/resource/en/application_note/an5967-getting-started-with-hardware-development-for-stm32n6-mcus-stmicroelectronics.pdf#page=38) discusses this option for dense boards. Obtain actual quotations for the same outline, drill, finish and assembly before comparing prices. |

### What Ohm Lab actually disclosed

An [early designer comment](https://www.reddit.com/r/diyelectronics/comments/1q4qopr/comment/nxugwqv/) describes six layers, 4 mil tracks and spacing and mostly 0201 passives. The later [Rev E datasheet, table 3](https://github.com/ohmlab-ltd/Neuro-N6-Hardware/blob/78bd6fba16cfe3d8e4c0e8b39e9e0ce22a7fee8f/datasheets/neuro-n6/Neuro-N6-Datasheet-Rev-E.pdf) explicitly specifies **eight copper layers, 1.6 mm and 52.07 × 22.86 mm for hardware Rev C**. Use that for the current board. The [reviewed public release](https://github.com/ohmlab-ltd/Neuro-N6-Hardware/tree/78bd6fba16cfe3d8e4c0e8b39e9e0ce22a7fee8f) did not supply the layer artwork, drill map or production stack. The exact layer order, use of microvias and reason for the difference remain unknown. The module uses the smaller I0 package and a shared x8 memory bus. It lacks RGMII. That makes the DK the stronger six-layer reference.

### Two checks performed here

1. [ODB++ route study](route-study/README.md) rechecked 67 DK paths. L3 carries 85.6% of selected NOR and 88.5% of RGMII planar length. L1 carries 93.7% of PSRAM. Moving the original L3 geometry unchanged onto L1 or L6 creates 37 or 31 proper crossings respectively. The trials are separate. Five paths, including flash clock and strobe, conflict in both. This rules out simply deleting L3 while keeping those traces in place. Other four-layer routes may exist.
2. [X0 breakout drawing](escape/escape.svg) and [computed gaps](escape/report.txt) model a 0.8 mm grid, Ø0.40 lands, 0.1016 mm stubs and Ø0.45/0.20 through vias. All 200 interior balls have distinct candidate via sites, with 64 perimeter lands left open. Ten 0201 core capacitor positions fit on the back with paired ground vias. The 0.35 mm nominal via gap accommodates one 4 mil trace with two 4 mil clearances (0.3048 mm), while two traces with three clearances need 0.508 mm. Dielectric, antipads, plating, registration and coating change the available margin. A nominal 1.6/0.2 = 8 drill aspect ratio needs fabricator confirmation. This is a local stress test, including candidate sites that may be unused. No vias are prescribed for NC balls.

Before selecting a stack, complete the netlist and actual escape, including the separate 0.4 mm pitch core converter, memory lanes, RGMII, MDI, CSI-2, USB and SD. Check rail planes, local bypass and return vias, assembly rules, differential impedance, electrical delay and skew, power integrity and thermal rise in the sealed case. Validate boot, RAM stress, Ethernet and imaging simultaneously at temperature. Review the current ST external SMPS guidance before selecting the regulator links.

### Reproduce the checks

Run from the project root using Python 3. The optional [route comparison](route-study/README.md) needs the separate ST manufacturing ZIP. Neither script modifies vendor sources.

```sh
D=design
python3 "$D/check_placement.py"
python3 "$D/escape/escape_study.py" "$D/escape/balls.csv" "$D/escape"
python3 "$D/escape/plot_escape.py" "$D/escape/geometry.json" > "$D/escape/escape.svg"
python3 "$D/make_placement.py" /tmp/TNK-A0-check.kicad_pcb
# Optional with the ST manufacturing ZIP
python3 "$D/route-study/check_layers.py"
```
