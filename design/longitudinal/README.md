# TnK Rev 1 · Three boards in a sliding cartridge

> **Archived packaging study.** Use the [current transverse stack](../transverse/README.md) for board positions, connectors, service and fit. The comparison below tests a simple rotation of the old boards. The current design changes the board order and the cable paths.

[Assembly and service drawings · A3 PDF](TNK-Rev1-cartridge.pdf) · [Five Blender views](cassette.blend) · [KiCad Main study](TNK-Rev1-longitudinal.kicad_pcb) · [Placement CSV](board.csv) · [Interface assignments](../schematic/interfaces.csv) · [Checks](checks.txt)

[![The rear plate and three cards partly withdrawn from the continuous sleeve](illustrations/tube.png)](illustrations/tube.png)

**All three boards run parallel to the 120 mm optical axis and slide together.** The rear plate carries the three M12 positions. The internal carriage supports Safety, Main, Power and the front optics. The short Ethernet and camera flexes travel with their endpoints. The front frame, cover and indicator light pipes stay with the sleeve. The current model is a trial for mechanical coordination. The contacts, housing internals and peer boards still need approval.

[All five renders](illustrations/) · [Lengthwise and crosswise comparison](illustrations/orientation.svg) · [EU/EEA assessment](approval.md)

## What came from the brief

- **Mainboard-Team.pptx, slide 1.** The exploded view labels the front frame (*Khung trước*), tubular body (*Thân dạng ống*) and rear plate (*Tấm sau*). The dimensions are **100 wide × 60 high × 120 deep**. The three labels describe the housing. The picture suggests longitudinal packaging and leaves the board planes and access method open. Its rear view shows two M12s and mentions RS485.
- **Slide 2, V1.2.** The diagram defines Main, Safety and Power and their electrical links. It calls for three rear functions including a separate daisy-chain output. We reserved three positions pending agreement on connector count, coding, RS485 ownership, shield, terminations and field wiring. No Ethernet switch or PoE is assumed.
- **Slides 3–5.** Preserve the DK electrical design and firmware mapping, minimize Main-to-Safety delay, and check manufacturing, module compatibility and service. The supplied IMX335 module needs a real mechanical drawing. Slide 6 lists handover items.
- **Team direction.** Keep the three boards parallel to the lens axis and slide them together. The upright orientation, centre Main, 70 × 46 outlines, rail design, end plates and 80 mm service position are proposals. The [previous horizontal layout](../stack/README.md) assumed a removable top. Its USB clearances apply only to that model.

## Mechanical coordination

[![Open assembly, viewed from the lens end](illustrations/cassette.png)](plan.svg)

All coordinates use millimetres. X runs across the housing, Y runs from rear to lens and Z runs upward from the floor. See the [top view and panel coordinates](plan.svg) and [geometry input](layout.json). The sleeve runs from Y 4 to 116 with 2 mm trial walls and 3.5 mm inner corner chamfers. Rear connector noses and external plugs extend beyond the 120 mm body. Confirm the installed envelope separately.

| Part | X | Y | Z | Function |
|---|---:|---:|---:|---|
| Safety | 15–16.6 | 24–94 | 7–53 | TMS570, OSSD pairs, EDM, field inputs |
| Main | 48.4–50 | 24–94 | 7–53 | STM32N657, memories, PHY, local rails and service |
| Power | 83.4–85 | 24–94 | 7–53 | 24 V input and two independent supply branches |
| Ethernet carrier | 37.5–62.5 | 17–18.6 | 29–55 | Passive adapter at the central M12 |
| Optics carrier | 21–79 | 97–98.6 | 10–50 | Sensor and indicator envelope, lens centred at X 50, Z 30 |

The last two rows are interface modules. Their implementation and part count remain open. The rear I/O OUT, Ethernet and 24 V + I/O IN axes are X 17, 50 and 83 at Z 42. Ø24 allowances have 9 mm between neighbours. Check nuts, wrench access, boots, mating cables, grounding and seals before machining.

| Connection | Proposed arrangement | Check before freezing the outline |
|---|---|---|
| Main ↔ Safety | The Safety-facing side of Main carries J10. Its rear-facing 12-way harness carries STOP_REQ to a dedicated interrupt and SPI5 supervision. Both boards face the 31.8 mm bay. The loop sits below the Ethernet module. | Trial R9 turns leave 2.25 mm to the rear plate and 1.20 mm below the Ethernet carrier. Verify latch reach, electrical isolation, logic levels, cable support and worst-case interrupt latency. Safety controls the outputs. |
| Power → Main | The opposite face carries J9. Use the keyed six-contact cable with three regulated 5 V and three return contacts. A 33.4 mm gap leaves 17.3 mm between the two assumed 8.05 mm mated profiles. | The two R6.35 bends leave 2.3 mm straight at each exit. Verify the cable manufacturer's minimum straight length, bend radius, loss and retention. No rigid board-to-board mate is assumed. |
| Power → Safety | Independent branch from Power. Field I/O goes to Safety. | Reserve a path below the rear loop around Y 13–17, Z 4–8. No field loom or complete branch is modeled. Confirm voltage, current, separation, EMC, the return scheme and termination geometry with the peer teams. |
| Main ↔ rear Ethernet | PHY and RGMII remain on Main. J4 carries four controlled differential MDI pairs to the rear isolation stage and X-coded M12. The path bypasses Power. | **6.30 mm** from J4 mouth to carrier. The 1.48 mm trial socket leaves just **4.82 mm** exposed. Review actual connector mating direction, cable stiffeners, assembly order, impedance, isolation and EMC. |
| Main ↔ front optics | J5 carries CSI-2 and sensor interfaces. J6 mates out of the board plane for indicator wiring. | **4.07 mm** from J5 mouth to optics PCB, only **2.59 mm** after the trial socket. Check both ZIF latches and insertion length. The trial LED route also needs a bend and pull test. |

The two short flex distances are geometric spans. They cannot be used as purchase lengths. Prototype with the actual connectors before routing. If the flexes cannot be assembled, recess the Main connectors or move the carrier interfaces and repeat the mechanical and signal checks.

## Upper-edge service

[![J2 service tool after withdrawal with the Ethernet adapter retained](illustrations/usb.png)](service.svg)

1. Isolate the machine, power down and disconnect all external field cables. Support the assembly, release the rear retention and pull the complete cartridge straight back. Never pull on a flex or harness.
2. At **80 mm withdrawal**, a 14 × 7 × 18 mm trial USB overmold clears the sleeve lip by 30 mm. The J3 socket edge clears by 9.6 mm. Fit J2 from above with Ethernet and Safety still attached. Check actual cable strain relief and card handling. J2 is internal and its VBUS is sense-only. Use J9 for controlled bench power.
3. Remove the service lead and power before reinsertion. Verify the rail stop, lens seating, optical alignment and seal compression. Retest sealing and protective functions before returning to service. No top opening is needed.

The [saved-model check](travel.txt) tests straight translation through the nominal bore, including its chamfers, and checks the fixed front optics and service tool. The tightest sleeve margin is **1.00 mm** under a cross-member. The indicator to light-pipe gap is **0.615 mm** and the optical cover to lens gap is **0.860 mm**. These small gaps need a tolerance budget including shock, rail play, thermal expansion, seal compression and focus adjustment. The lens cone, ToF window, IMU orientation, mounting hardware, withdrawal force and heat transfer to the case are still open. This is a clearance study, with no safety or IP rating established.

## Main placement

[![Component side of the upright Main with the two peer cards hidden](illustrations/main.png)](TNK-Rev1-longitudinal.kicad_pcb)

In KiCad, left is rear and right is lens. Board x = Y − 24 and board y = 53 − Z. F.Cu faces Safety. B.Cu faces Power. Toggle F.Fab, B.Fab, Dwgs.User and Cmts.User for component bodies, clearances and notes. The 2.10 mm J2 overhang leaves 2.90 mm to the closed sleeve. Leave the entire upper service edge accessible after withdrawal.

The old 76 × 62 Main cannot stand upright through the trial 56 mm high bore. The proposed outline reduces area from 4,712 to 3,220 mm², a **31.7% reduction**. This [native six-layer placement](TNK-Rev1-longitudinal.kicad_pcb) preserves unscaled footprints and the relative MCU and memory locations from the [earlier bus study](../schematic/placement/README.md). It includes 69 references, with trial or envelope-only connectors. The [board checks](board-checks.txt) compare 89 selected nets and 179 assigned pads against the earlier experiment. There are 90 unrouted connections. The 14-sheet schematic is the electrical reference.

**No fabrication release.** Most of the power, protection, clocks, supervision and other support circuits still require placement. J3–J5 lack real lands. Reconcile all footprints, pin IDs and mounting details, check the thermal path from the central board and complete BGA escape, PDN, impedance and routing studies. Retain the [schematic review issues](../schematic/README.md), including U8 stability and the onboard ST-LINK deviation.

## Reproduce

Run at repository root with Python 3, KiCad 10 and its Python bindings. Drawing export uses PyGObject, librsvg, Cairo and Lato. Run the Blender scripts with Blender 4.3 or Python with bpy 4.3 and NumPy. The saved scenes show the exposed cartridge, partial extraction, closed camera, service position and Main component side. Generators overwrite their own derived files, so keep manual experiments separate.

```sh
python3 design/longitudinal/check.py
python3 design/longitudinal/draw.py
python3 design/longitudinal/board.py --check
blender --background --factory-startup --python-exit-code 1 --python design/longitudinal/travel.py
```

Omit `--check` to regenerate the KiCad study, CSV and report from the bus placement and [layout.json](layout.json). To rebuild the renders and model, run `TNK_SAMPLES=22 blender --background --factory-startup --python-exit-code 1 --python design/longitudinal/model.py` before the travel check. Default output places the five PNG views in [img](illustrations/) and the Blender file here. Set `TNK_OUT` to redirect both to a scratch directory. The [source notices](../NOTICES.md) cover the reference assets and fonts.
