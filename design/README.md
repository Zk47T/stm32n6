# TnK Rev 1 · STM32N657 Main Board

[Requirements](requirements.md) · [14-sheet schematic](schematic/TNK-Rev1.pdf) · [KiCad source and audit](schematic/README.md) · [Contact schedule](schematic/interfaces.csv) · [Assembly and rear panel](transverse/README.md) · [Design gallery](../img/)

[![Lens-up transverse stack held by four corner screws](../img/bench.png)](transverse/README.md)

**Current mechanical design.** Three 70 × 46 mm cards sit across the tube. Four M2 screws clamp the optical carrier, Main, Safety and Power against the rear supports. Floating board-to-board pairs span the two 12 mm gaps between system boards. A separate keyed harness feeds Main from Power. Withdraw the complete frame 100 mm for [internal service](../img/service.png). The slide deck sets the external dimensions and functions. Board sizes, interfaces and assembly details remain provisional.

[Main placement](transverse/TNK-Rev1-transverse.kicad_pcb) · [Safety envelope](transverse/TNK-Rev1-safety-envelope.kicad_pcb) · [Power envelope](transverse/TNK-Rev1-power-envelope.kicad_pcb) · [A3 drawings](transverse/TNK-Rev1-transverse.pdf) · [Assembly STEP](transverse/TNK-Rev1-transverse.step) · [Short MDI trial STEP](transverse/TNK-Rev1-short-MDI.step)

**Industrial release is blocked.** The [component and production camera review](transverse/industrial.md) identifies two temperature conflicts, the limits of NPU-based detection and the evidence required for EU/EEA use. Track [qualification](transverse/qualification.csv) by build. The [Main study](transverse/board-checks.txt) contains 73 references and 90 unrouted connections. Use the schematic as the circuit reference. No PCB here has complete schematic parity or a manufacturing release.

The [lengthwise design](longitudinal/README.md), [original horizontal stack](stack/README.md) and [bus placement trial](schematic/placement/README.md) remain for comparison.

> The remaining sections document the original 76 × 62 mm study and its design tradeoffs. Use the [transverse interface drawing](transverse/interfaces.svg) and [Ethernet comparison](transverse/ethernet.svg) for current dimensions and connections.

## Baseline Main placement

[KiCad 10](TNK-Rev1.kicad_pcb) · [Five-page review](TNK-Rev1-review.pdf) · [Interactive inspection](views.html) · [Top](top.png) · [Bottom](bottom.png) · [Perspective](angle.png) · [Blender assembly](TNK-Rev1.blend) · [Placement CSV](placement.csv)

**The product assembly uses one internal USB-C and a dedicated 5 V harness.** Main takes power through J9. The Power Board supplies it in the camera. For independent tests, disconnect Power and attach a current-limited bench lead to J9. J2 is a self-powered USB1 HS device interface for service, with VBUS sensing only. Neither USB port feeds the main rail. See schematic sheets 01, 12 and 13 for implementation. This baseline six-layer placement has no pad nets or routed copper.

## Changes from [A0](https://github.com/Zk47T/stm32n6/tree/4921233e9d813221f08f31940d7865a806c85ce1/design)

- **Debug and recovery.** Leave J1, the U5 probe group, D3 and SW1–SW3 unpopulated. Retain their positions for qualification. J2 stays fitted until the team proves NOR programming and authorized recovery with USB disconnected. Confirm the onboard probe change against the V1.2 requirements before sign-off. The [power and service review](rev1-review/README.md) covers programming paths, secure boot and the tests needed before locking debug.
- **Factory contacts.** J7 carries SWD, NRST, VTref, ground and both boot straps. J8 provides target UART access. The [14-contact proposal](fixture.csv) is specific to the keyed pogo fixture. Avoid connecting a standard ARM cable to this pattern. H5 and H6 are unplated guide holes of Ø1.6 and Ø1.4 mm. The stepped fixture outline clears the H3 mounting reserve by 0.300 mm and D1 by 0.150 mm nominally. Check tolerances, pad finish, pin travel and board support before building a jig.
- **Power and Safety.** J9 now has a six-contact Harwin trial footprint with solderable hold-downs. J10 moves under the microSD area and uses a rear-facing side-entry header. TP8–TP13 move inward to y = 11.6 mm. J4 stays on the independent Gigabit Ethernet path.

## Edit the placement

Open [TNK-Rev1.kicad_pcb](TNK-Rev1.kicad_pcb) in KiCad 10. Toggle **F.Fab / B.Fab** for outlines, **F.CrtYd / B.CrtYd** for envelopes and **F.Cu / B.Cu** for trial lands. **Dwgs.User** marks access to the fixture and J9 and the straight exits of J4, J5 and J10. **Cmts.User** identifies the assembly. These outlines are planning aids. KiCad does not enforce them as routing keepouts.

The [placement CSV](placement.csv) is the source for the generator. The PCB has 454 editable footprints including H1–H4, the four mounting holes generated outside the CSV. The KiCad grid and auxiliary origins are at (110, 74) mm on the sheet. The KiCad rotation sign is opposite to the CSV. A manual edit in KiCad does not update the CSV, Blender scene, images or PDF. Save edits separately before regenerating.

| CSV status | Count | Meaning |
|---|---:|---|
| FIT | 354 | Planned components or space reservations, including J2, J9 and J10 |
| DNP | 78 | KiCad do-not-populate flag set, including 67 provisional passives |
| PAD | 16 | Two fixture groups and 14 individual test points |
| GUIDE | 2 | H5 and H6 fixture registration |
| PROJECTION | 8 | USB shield exits on the opposite face, four per possible receptacle, already represented by J1 or J2 |

The provisional probe support group comprises C161–C190, C302–C316, R177–R190 and R246–R253. These were generic support banks near U5 on A0. Confirm each function in the schematic before removing any part from a production BOM. Never rely on an unfitted probe or button to establish reset or boot defaults.

The 826 pad records include drills and trial lands. U1–U5, CC1–CC10, selected service and harness components and the fixture have trial pads. Other objects reserve space only. USB IDs L1–L24 and J9 IDs A1–B3 are local geometry labels. Both memory packages omit A1 and retain C3. The study excludes all objects from BOM and position exports and defines no paste apertures. Replace trial footprints, assign all nets and reconcile the schematic before routing. [Source acknowledgments](NOTICES.md)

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

[Coordinates](placement.csv) are in millimetres in a common **top projection**. Origin at the upper-left board corner before rounding, +X right, +Y toward optics. Width and depth include the rotation. The angle is a visual hint, unsuitable for assembly machines. The bottom picture uses x′ = 76 − x with the same y. Outline 76 × 62 × 1.6 mm, corner radius 2.5 mm. Proposed Ø2.7 holes at x = 3.6 and 72.4, y = 3.6 and 58.4. The envelope check reserves a 3.1 mm radius around each mounting center. J6 reaches 4.2 mm on top and bare J9 reaches 6.8 mm on the bottom. The latter projects about 0.6 mm through the PCB on the latch side. Reserve more height for installed plugs, wire exits, latch tools and thermal interfaces.

| Interface | Face | Center x, y in mm | Mechanical action |
|---|---|---|---|
| J4 · Ethernet | Top | 13, 4 | Exit toward rear M12, y decreasing. The upper flex spans 10.30 mm to the adapter above the lower PCBs. Confirm flex bend and connector access. |
| J2 · native USB / J3 · SD | Top | 28, 3.15 / 45.1, 7.55 | Rear service access. USB shell extends 2.1 mm. Check actual card ejection and interference with M12 assembly. |
| J1 · probe USB | Top | 3.15, 37.55 | DNP. A fitted qualification unit needs 2.1 mm of left shell overhang and service plug clearance. |
| J7 / J8 · pogo fixture | Top | 11.8, 52.6 / 11.8, 58.4 | H5 at 6.3, 51.5 and H6 at 16.35, 59.9. Support the opposite face. |
| J5 · camera / J6 · LED | Top | 30.6, 58.05 / 46.4, 57.8 | Camera exits toward optics, y increasing. Confirm 22-pin mating orientation, sensor board supply and MCLK. LED header reserves a separate harness. |
| J9 · power | Bottom | 64, 8.7 | Harwin G125-MS10605L1P. Reserve 8.05 mm maximum to the mated housing plus wire bend, latch access and tolerances. Allow a cutout or offset in Power if needed. |
| J10 · Safety | Bottom | 43.75, 3.5 | JST GH SM12B-GHS-TB candidate, 12 contacts. Check mating below J3, latch and card removal. Agree SPI, STOP_REQ and isolation. |

The Power Board takes 24 V and supplies Main with 5 V. A separate branch supplies Safety. Freeze the rear M12 axes and connector mounting side, shared XYZ datum, standoffs, stack heights, maximum Power components, switch-node and harness exclusion zones, cable lengths and assembly sequence together. Slides 1 and 2 disagree about rear port count. Reserve room for three pending confirmation. J4 here is local to TnK Rev 1. It has no electrical relationship to NE301 J4.

[Placement checks](placement-check.txt) found minimum same-side body gaps of 0.145 mm on top and 0.160 mm on the bottom. The modeled J10 exit clears the nearest USB stake by 2.001 mm. The J9 access window clears C240 by 0.280 mm. These nominal 2D checks exclude mated harnesses, tolerances, the enclosure and the other boards.

The Blender assembly groups 448 modeled positions by reference. The DK STEP supplied USB, microSD and CSI geometry. KiCad libraries supplied JST GH and QFN models. J9 and many other parts are simplified. Exposed lands and lettering illustrate the intended assembly. Only the KiCad file defines the trial pad geometry. The BGA via pattern in Blender illustrates the separate breakout exercise below.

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

Run from the project root. The placement and generator scripts use Python 3. The native readback requires KiCad 10 Python bindings. The generator refuses to overwrite an existing file.

```sh
D=design
python3 "$D/check_placement.py"
python3 "$D/check_pcb.py"
kicad-cli pcb drc --severity-all --exit-code-violations -o /tmp/tnk-rev1-drc.txt "$D/TNK-Rev1.kicad_pcb"
tmpdir=$(mktemp -d)
python3 "$D/contacts.py" > "$tmpdir/fixture.csv"
cmp "$tmpdir/fixture.csv" "$D/fixture.csv"
python3 "$D/make_placement.py" "$tmpdir/check.kicad_pcb"
cmp "$tmpdir/check.kicad_pcb" "$D/TNK-Rev1.kicad_pcb"
```

To rebuild the PDF from the supplied images and CSVs, run `python3 design/review.py` with ReportLab, Pillow and Lato installed. Set `LATO_DIR` if needed. The independent [layer study](route-study/README.md) uses the ST manufacturing archive. The breakout can be regenerated with [escape_study.py](escape/escape_study.py) and [plot_escape.py](escape/plot_escape.py).
