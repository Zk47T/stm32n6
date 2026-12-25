# TnK Rev 1 · Transverse camera stack

**Build direction for the mechanical prototype. Industrial release is blocked.** Three 70 × 46 × 1.6 mm system boards lie across the tube. The optical carrier sits on the same four columns. The slide-out frame carries everything to the rear for service. [Industrial review and tests](industrial.md) · [Known limits](limits.txt) · [Design gallery](../../img/)

[![Bench subassembly viewed from above with its lens up](../../img/bench.png)](../../img/stack.png)

[3-page dimensioned drawing](TNK-Rev1-transverse.pdf) · [STEP assembly](TNK-Rev1-transverse.step) · [Blender source](transverse.blend) · [Schematic](../schematic/TNK-Rev1.pdf) · [Proposed contacts](../schematic/interfaces.csv)

| From lens to rear | Study Y, mm | What to open |
|---|---:|---|
| IMX335 carrier, indicators and ToF seat | 97–98.6 | [Mechanical reservation](assembly.svg). The supplier module still needs its own mounting, pinout and optical drawings. |
| Main, green | 83.4–85 | [Six-layer KiCad placement](TNK-Rev1-transverse.kicad_pcb) · [Coordinates](board.csv) · [Checks](board-checks.txt) |
| Safety, blue | 69.8–71.4 | [KiCad envelope](TNK-Rev1-safety-envelope.kicad_pcb). Safety owns TMS570, OSSD, EDM and field inputs. |
| Power, amber | 56.2–57.8 | [KiCad envelope](TNK-Rev1-power-envelope.kicad_pcb). Power takes 24 V and supplies two branches. |
| Tapped support bars and ports | 51.2–56.2 and 0–4 | [Cartridge and panel](../../img/frame.png) · [Station coordinates](layout.json) |

View the assembly from the lens end. X increases to the viewer’s right, Z upward and Y from rear panel to lens. In KiCad, x = X − 15 and y = 53 − Z. All three F.Cu faces point toward the lens. The right-handed **STEP** uses (X, −Y, Z). Hide the group **Fixed** or translate **Cartridge** by +100 mm along STEP Y. In Blender scenes 01–04 use the same cartridge. The bench, exploded and detail scenes selectively hide parts or rotate the assembly.

The supplied slide 1 fixes the proposed body at 100 × 60 × 120 mm. The 2 mm wall, 96 × 56 mm bore, component envelopes, standoff heights and 3-port rear panel are provisional. The three boards follow slide 2's functional split. The separate optical and Ethernet adapters are module interfaces. The drawing reserves three M12 axes for OUT, Ethernet and 24 V + IN pending resolution of slide 1's two-port illustration. Keep the internal USB and production test pads inaccessible during normal use.

## Fasten and connect

[![The sensor carrier at left, Main, Safety and Power with three spacer sets separated](../../img/exploded.png)](assembly.svg)

- Four **M2 × 45** trial screws enter from the optics side on a 62 × 38 mm grid. Hole centres in each system PCB are (4,4), (66,4), (66,42) and (4,42). Each Ø2.4 NPTH has a 3.4 mm radius hardware keepout. Twelve loose spacers have 4.5 mm outside diameter and 2.4 mm bore. The three system boards span 28.8 mm. Including the optics, the nominal grip is 42.4 mm, leaving 2.6 mm in the tapped bars before lead-in and thickness variation. Check effective engagement and preload before selecting fasteners.
- Two [Hirose FX23L-20P-0.5SV12 headers](https://www.hirose.com/en/product/p/CL0573-2201-4-00) mate with two [FX23L-20S-0.5SV sockets](https://www.hirose.com/en/product/p/CL0573-2301-9-00). The [design guide, pp. 9, 36–39](https://www.hirose.com/en/product/p/CL0573-2301-9-00/documents?path=%2Fapi%2Fv1%2Fproducts%2FCL0573-2301-9-00%2Fdocuments%2Fitems%2Ff1a9e065-a34c-4646-838c-1607e9a5ada1%2Fcontent%3Flang%3DEN#page=39) gives 12 ± 0.127 mm spacers for this combination. The receptacle has ±0.6 mm in-plane float. That allowance cannot correct axial spacing. Keep the moving parts free of coating. Support the boards close to the connectors and measure local bow.
- Use an assembly fixture to support the bars and boards. Mate Power to Safety and then Main, keeping the boards parallel with access to the connectors. Verify full insertion before tightening. Never force connectors together with the screws. Attach the serviceable side leads and camera wiring while the latches are visible. Locate the optical carrier and thread the four screws by hand. Tighten progressively in a cross pattern under a validated torque process. Define vibration retention, cable restraints and insulated hardware clearances with Mechanical.
- The screw stack gives a **nominal** fit. The STEP splits the ToF pedestal into a 15.7 mm support and a 1 mm nominal selective shim. Set the spacer stack first, then size the optical shim independently from the measured cover datum. The ToF sensor must never carry the compression load. [Tolerance and cooling detail](cooling.svg).

| Path | Physical design | Verification required |
|---|---|---|
| Main J10 → Safety SJ10 | Main rear header, Safety front socket. Centre (15.5, 31.25) from PCB upper left. 13 × 23 mm reserved. | STOP_REQ and SPI5 with interleaved returns. 11–20 and four power positions open. Confirm pin 1, hole pattern, mating views, return scheme and isolation. |
| Power PP1 → Safety PS1 | Power front header, Safety rear socket. Centre (47,14). 23 × 13 mm reserved. | Dedicated Safety branch. Voltage, contacts, protection, current, independent fault response and isolation remain with Power and Safety. No 24 V or OSSD load on J10. |
| Power P9 → Main J9 | Keyed six-way right-angle harness around the right side of Safety at X94. Both centres (63,27). Three regulated 5 V feeds and three returns. | This bypass avoids routing Main power through Safety. J9 and J5 overlap in projection. Use compatible surface lands. The 1.65 mm straight exits are particularly tight. Validate crimp, bend, latch, current, retention and assembly order. |
| Main J4 → Ethernet | The illustrated left path bypasses both peers. [Shorter pre-isolation alternative](TNK-Rev1-short-MDI.step) for electrical trials. | Select a single isolation stage. Compare the [two paths](industrial.md#ethernet) before committing to either. |
| Main J5 + J6 → optics | Right-hand, 22-position CSI-2 and sensor flex, separate four-wire LED link. | Confirm the adapter and module before power-up. Validate bend, lane impedance, latch access, contact side and LED isolation from both viewing apertures. |
| Rear field harnesses | Wiring volume reserved behind Power. | Power and Safety teams still need to route the field leads, including the independent Safety return and I/O path. Confirm shielding and separation from the Ethernet bay. |

The [mating drawing](interfaces.svg) shows the original long J4 trial. The [reverse faces](../../img/mates.png) show the two staggered connector positions on Safety and Main. Connector solids and artwork indicate space reservations. Contact geometry, divider clearances, terminations, electrical compatibility and supplier tolerances require manufacturer drawings and physical samples.

## Slide-out service

[![Internal USB service with Ethernet left attached](../../img/service.png)](../../img/withdrawn.png)

1. Isolate the machine, remove power and unplug all field leads. Release and support the rear plate. Withdraw the complete frame 100 mm. Do not pull on a cable or release the stack screws.
2. Use the upper edge for microSD and internal J2. The modeled 14 × 7 mm overmold has 13.87 mm to the lip. J2 senses VBUS only. For standalone bench work disconnect the Power lead before using a protected 5 V supply at J9. The optics obstruct the front fixture. Use J7/J8 before fitting the optics or remove the optics under controlled service conditions.
3. De-energize and remove the USB lead before reinsertion. Inspect restraints and seals, verify panel bonds, repeat optical registration and recalibration, and run the applicable service tests. Confirm sealing and safeguards before return to use.

## Verification and scope

[Reopened STEP checks](step-checks.txt) · [Blender travel check](travel.txt) · [Industrial screening calculations](limits.txt) · [Electrical audit](../schematic/review.txt)

Main contains 73 references including four holes. The 179 assigned bus pads on 89 nets have 90 unrouted connections. Most support circuits and connector lands are absent. The peer layouts include mounting and interface reservations only. The Main schematic is the electrical reference. Avoid automatic schematic updates into these placement studies. No file is ready for fabrication.

Run these from the repository root. Use KiCad 10 with Python bindings, Poppler, PyGObject, librsvg, Cairo and Lato. The STEP scripts use CadQuery 2.6.1. The Blender scripts use 4.3 with Cycles.

```sh
python3 design/transverse/board.py --check
python3 design/transverse/draw.py
python3 design/transverse/screen.py | diff - design/transverse/limits.txt
uv run --python 3.11 --with cadquery==2.6.1 design/transverse/step_assembly.py --check
uv run --python 3.11 --with cadquery==2.6.1 design/transverse/ethernet_trial.py --check
blender --background --factory-startup --python-exit-code 1 --python design/transverse/travel.py
python3 design/schematic/review.py
```

Omitting `--check` regenerates the corresponding study. Rebuild the visuals with `TNK_SAMPLES=22 blender --background --factory-startup --python-exit-code 1 --python design/transverse/model.py`. `TNK_OUT` redirects renders and model to a temporary directory. Select an individual view with `VIEW=bench`. The [source notices](../NOTICES.md) apply.
