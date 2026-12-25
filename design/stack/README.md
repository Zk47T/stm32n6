# Superseded horizontal assembly · Rev 1

> **Historical study only.** The current [three-board cartridge](../longitudinal/README.md) slides out along the lens axis. The lid access, board planes, harness dimensions and clearances below apply only to the archived layout. Use the [new service drawing](../longitudinal/service.svg) for the tubular enclosure.

[Editable KiCad assembly](TNK-Rev1-stack.kicad_pcb) · [KiCad preview](kicad-review.png) · [Two-page A3 drawing](TNK-Rev1-stack.pdf) · [Main and rear panel](assembly.svg) · [Lower boards and cable sections](harnesses.svg) · [USB service detail](usb-service.svg) · [3D service views](service.png) · [Nominal checks](checks.txt) · [Requirements](../requirements.md)

**The proposed demo has three independently supported boards.** Main sits on short posts above two side-by-side boards. Power supplies Main through a locking cable at J9 and feeds Safety separately. Main communicates directly with Safety via J10. Ethernet leaves J4 toward the rear panel without entering Power or Safety.

The locally supplied Mainboard-Team deck, slides 1–2, sets the external envelope and the functional division. The housing, lower PCB dimensions, support geometry, port locations and cable paths here are engineering proposals. The vertical Ethernet adapter and optics carrier each require separate approval. The diagram reserves space for them. There is no detailed Power or Safety layout in this package.

## Open in KiCad 10

Open [TNK-Rev1-stack.kicad_pcb](TNK-Rev1-stack.kicad_pcb) directly in PCB Editor and fit the page. The four 1:1 views occupy a landscape A3 page. View A shows Main with the lower boards projected. View B shows the lower boards with Main projected. View C shows the side, and D looks through the panel from inside. Grid and auxiliary origins are at the upper left of view A, absolute (24, 59). The second plan repeats the same geometry 130 mm to the right. Subtract that shift when comparing X coordinates between plans.

The Appearance panel exposes nine named user layers. Toggle **Main**, **Safety** and **Power** independently to compare the outline and connector positions. **Clearance** contains the J9 latch window, J10 exit, fixture relief, support projections and the J2 insertion corridor. **Port carriers**, **Signal paths**, **Housing**, **Dimensions** and **Review notes** complete the sheet. Select grouped connector boxes to move an envelope and its label together. The circles show proposed mounting and keep-clear diameters. There are no drilled holes, footprints, copper, Edge.Cuts or schematic links in this coordination file. Use [the separate Main placement](../TNK-Rev1.kicad_pcb) for component work.

## Mechanical datums

All values are in mm. Start at the outside rear-left floor corner, looking down from the lid. X increases right, Y increases from rear connectors toward the lens, Z increases toward the lid. The panel view looks from inside toward the rear. The side view projects features across X. Use the plan to tell which parts sit beside each other. The [Blender scene](system.blend) uses world coordinates (X, −Y, Z). See the [assembly render](system.png) and [interfaces](interfaces.png).

| Proposed envelope | X | Y | Z | Support or function |
|---|---:|---:|---:|---|
| Case, external | 0–100 | 0–120 | 0–60 | 2 mm wall assumption, excludes mating plugs. Confirm protrusions against the customer envelope. |
| Main | 8–84 | 28–90 | 39.4–41 | 76 × 62, 7 mm posts above ledges. Local Main XY adds (8, 28) in the assembly. |
| Safety | 6–63 | 25–91 | 9–10.6 | 57 × 66, 7 mm supports from inner floor |
| Power | 66–94 | 25–91 | 5–6.6 | 28 × 66, 3 mm supports. Limit trial underside features to 1.5 mm, leaving 1.5 mm to floor. |
| Ethernet adapter | 3–28 | 17–18.6 | 24–53 | Rear vertical PCB, M12 axis (X, Z) = (15.5, 39). Flex lands at X = 21. |
| Optics carrier | 21–79 | 96–97.6 | 10–50 | Front vertical PCB, lens axis (50, 30). Lens barrel, window and viewing cones still need a mechanical model. |

The four Main supports align with X = 11.6 or 80.4 and Y = 31.6 or 86.4. Use ledges at Z = 31–32.4 instead of running full-height posts through the two lower PCBs. The rear-right ledge leaves only 0.4 mm beside the J9 access reservation and 0.5 mm of ledge past a Ø5 post. Resolve real latch travel, tolerance and screw strength before tooling. Keep the 3 mm lower-board gap clear pending electrical spacing review. Lower-board mounting holes and maximum component heights remain open.

**Rear panel.** Reserve Ø24 around the three proposed connector axes. Supply + field IN at (81, 17) and I/O OUT at (81, 43) leave just 2 mm between reservations. This follows the detailed slide 2. Slide 1 shows two ports and mentions RS485. Confirm quantity, coding, field circuits, chain current and pinout before cutting the panel. Check gland, nut, wrench, gasket and backshell sweeps with mated parts. Do not assume 24 V pass-through or a second Ethernet port.

## Interconnect review

| Path | Geometry and decision | Evidence needed before ordering |
|---|---|---|
| J9 · Main ↔ Power | Use a keyed 3 + 3 contact locking harness for regulated 5 V and returns. Both boards face the gap. At X = 72 the ends are 30 mm apart along Y. The 32.8 mm face gap less two 8.05 mm mated profiles leaves 16.7 mm. This allows 2 mm straight at each wire exit and two R6.35 bends. | Trial [Harwin header](https://www.harwin.com/products/G125-MS10605L1P) and [mating profiles](https://content.harwin.com/asset/5d20620f-f6cb-40db-94f8-96acb8c7e178/PC-GECKOWLMATE-Catalog-page-Gecko-with-Latches-Mating-Profiles.pdf). Quote custom leads. Check crimp spacing, derating, loss, wire bend, strain relief, hold-downs and access to both latches. No rigid mezzanine in this configuration. |
| J10 · Main ↔ Safety | Rear-facing side entry under J3 at X = 51.75. A trial 18 × 2.5 bundle turns down at R9 and back into Safety. Rear wall margin 5.75 mm. Lower header has 2.025 mm to Safety’s right edge. | Check the full [JST GH 12-way](https://www.jst-mfg.com/product/pdf/eng/eGH.pdf#page=3) mated body, minimum wire exit, latch access and SD service path. Confirm signal returns, isolation and powered-off behavior before connection. |
| J4 · Main ↔ Ethernet | Keep RGMII and PHY on Main. Send four 100 Ω differential MDI pairs over a short controlled flex to a shielded X-coded M12 with integrated magnetics on the upright adapter. The face span is only 10.30 mm. | A candidate [HARTING 21033812824](https://www.harting.com/pt-PT/p/M12-MAGNETICS-X-CODED-STRAIGHT-POE-1GB-21033812824) is a board-mounted part. Confirm actual depth, support at the panel, shield/chassis, one isolation stage, center taps, ESD and flex mating direction. Measure impedance, link errors and EMC. If this fails, move magnetics to Main and use four twisted pairs to a passive M12. |
| J5 / J6 · Main ↔ optics | CSI-2 face span 7.07 mm. Keep LED wiring clear of the lens, ToF and camera flex. | Check camera model, adapter, vertical socket engagement, contact side, insertion, LED glare, viewing angles and window seal. Move the carrier or change orientation if the connectors consume the available span. |

The two traced paths measure **41.25 mm for J9 outside its mated housings** and **53.42 mm for J10 between header faces**, including the space occupied by its plugs. Do not use these as wire cut lengths. A 1 mm OD individual wire would see about 6.35 or 9 wire diameters at the trial bend radii. A tied bundle behaves differently. Obtain wire and harness manufacturer approval for bend radius, lead exit and restraint. The two short flex spans exclude insertion and stiffeners. Other lines show endpoint relationships only.

**OSSD remains on Safety.** Route field wiring directly to Safety for the output stages, EDM and inputs. J10 carries a separate STOP_REQ path and bidirectional SPI supervision. Agree the notification timing endpoints and independent failure response with Safety and Firmware. Power supplies the two branches. The spacing and separate cables establish no isolation rating.

## J2 service with Ethernet installed

[Insertion study](usb-service.svg) · [3D views](service.png) · [Clearance results](checks.txt)

The carrier is now 25 mm wide, with its M12 axis 5.5 mm farther left. The socket on the carrier stays aligned with J4 at X = 21. This keeps the 10.30 mm span straight. The new edge at X = 28 leaves 1.15 mm past the trial 11.7 mm socket. Verify solder fillets, panel support, the M12 footprint on the opposite side, center taps and isolation spacing. There is 1 mm between carrier and left wall, and 1.5 mm between the M12 reservation and that wall. Check the panel nut and wrench sweep.

**Use a slim upward-exit USB-C service lead.** With power off and lid removed, lower the plug with its axis at X = 36, Z = 42.57 mm at mating height. Start 8 mm behind the J2 face at Y = 25.9 mm, then slide forward along +Y. Leave the Ethernet carrier and J10 installed. Disconnect the lead before closing or sealing the case. No USB wall cutout is assumed.

| Reserved geometry | Nominal margin |
|---|---:|
| 11.5 mm wide × 6 mm high × 14 mm deep body to Ethernet PCB | 2.250 mm along X |
| Body to J4 socket and flex | 3.400 mm and 3.500 mm along X |
| Body to J10 plug and bundle | **0.775 mm** and 1.000 mm along X |
| Retracted body to rear wall | 1.900 mm along Y |
| Ø5 upward lead to rear wall during insertion | 4.400 mm along Y |

The original 14 mm plug now clears Ethernet by 1 mm but enters the conservative J10 width reservation by 0.475 mm. Exclude it from this trial. J10 uses the 18.45 mm header width as a proxy for its mated housing. The 3D nose illustrates engagement to the modeled stop. Obtain actual plug, socket, latch, strain relief and enclosure drawings, check worst-case offsets and dry-fit the tool before releasing the assembly. The open lid must allow both insertion and withdrawal without loading either harness.

## Demo sequence

1. With power disconnected, dry-fit the lower boards, supports, rear ports, strain relief and all field harnesses. Keep the two Power branches separate. Check that the cable path clears the lid, ledges and exposed conductors.
2. Use J7/J8 on the open Main assembly. Insert the SD card before closing the rear and fitting the J10 loop. Use the open-lid J2 procedure above for service. For independent bring-up disconnect Power and use a current-limited 5 V lead at J9. USB does not power Main.
3. Remove test power. Pre-mate inaccessible plugs, lower Main onto the ledges and check latch engagement without pulling on the crimps. Verify J4/J5 insertion and extraction with the actual sockets and the removable rear/optics assemblies. Confirm closed-case SD access or agree internal-only service.
4. Before freezing placement, request both lower PCB models and the housing, panel and optics STEP files. Recheck tolerances, cable rub, shock retention, hot surfaces, grounding, isolation, thermal path and sealing. IP67, passive cooling across −20 to +80 °C and safety behavior remain test targets.

## Reference and reproducibility

The [DK drawing, UM3300 §7.2](https://www.st.com/resource/en/user_manual/um3300-discovery-kit-with-stm32n657x0-mcu-stmicroelectronics.pdf#page=11) gives 110 × 150 mm. The [Nucleo drawing, UM3417 §7.2](https://www.st.com/resource/en/user_manual/um3417-stm32n6-nucleo144-board-mb1940-stmicroelectronics.pdf#page=12) gives 70 × 133.35 mm. Neither fits flat in the trial 96 × 116 mm internal plan. The [reference comparison](../schematic/data/peripherals.md) identifies the DK’s RGMII PHY, integrated-magnetics RJ45 and external PSRAM, and the Nucleo’s RMII PHY. The DK provides the electrical precedent for the gigabit path. Both development boards use different mechanics from this packaging proposal.

Run `python3 design/stack/stack.py --pdf` from the project root. SVG and checks use the standard library. For the PDF install PyGObject, librsvg and pycairo. The script reads [stack.json](stack.json) and [Main placement](../placement.csv), checks selected anchors and nominal clearances, and regenerates the plan, harness and service SVGs plus the two-page PDF. Review all annotations after moving an interface. The measurements cover selected envelopes only. Component solids, tolerance stacks, cable qualification, live electrical tests and routed PCB verification are separate work.

Rebuild the native sheet with `python3 design/stack/stack_kicad.py --check --preview`. The [generator](stack_kicad.py) overwrites the generated coordination file and review image. Save manual explorations separately. Generation uses the same mechanical inputs as the A3 PDF. The optional checks use KiCad 10’s Python bindings to reload temporary copies, compare 17 Main PCB anchors and verify 24 drawn centres. The preview uses `kicad-cli pcb export svg`, librsvg and Cairo. Add `--svg /tmp/tnk-stack.svg` to keep the KiCad vector plot. The independent reload checked 485 user-layer items, with zero electrical objects or fabrication graphics. Electrical DRC and schematic parity belong to the actual board project.

### Replay the USB fit check

[The saved Blender project](system.blend) has nine scenes. Scenes 06 and 07 show the withdrawn and seated tool. Use 08 for the close-up and 09 for the complete service assembly. The shell in these scenes has an illustrative 6.2 mm engagement, corresponding to the modeled stop at Y = 32.10. Use the selected manufacturer's mating dimensions for final checks.

Run `blender --background --factory-startup --python-exit-code 1 --python design/stack/check_service.py` from the repository root, or run [check_service.py](check_service.py) with a Python environment containing Blender's `bpy` module. The recorded check used bpy 4.3.0. The script opens the packed model in a headless session, compares its saved input with stack.json and checks the lid-off drop-in and forward sweep. At 81 positions spaced 0.1 mm apart, the nominal tip meets only J2's internal stop at full insertion. This test checks the modeled solids. It cannot verify real retention, tolerances, operator access or cable strain relief.
