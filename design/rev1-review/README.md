# Rev 1 product review · Power and service access

[Three-board cartridge](../transverse/README.md) · [Rev 1 circuit](../schematic/README.md) · [J4–J10 assignments](../schematic/interfaces.csv)

The three boards sit across the tube. Two staggered 12 mm FX23L pairs link Main to Safety for signaling and Power to Safety for its separate supply. P9 feeds J9 around the right edge of Safety. Both use provisional keyed, right-angle SMT bodies. [J2 service](../transverse/README.md#slide-out-service) requires an isolated machine, disconnected field cables and 100 mm of supported withdrawal. Confirm real housings, flex bends, component heights and seal travel.

## Decisions for Power, Mechanical and Firmware

Supply Main through J9 only. Use a short locking harness to bypass Safety. Put no USB opening in the enclosure. Use an external probe and a keyed pogo fixture in manufacturing. Retain an internal native USB recovery option on the first build.

The [transverse placement](../transverse/README.md) covers selected components. Complete the schematic-to-PCB mapping, routing and physical validation. The original placement details below describe the earlier 76 × 62 mm board. The team brief V1.2, slide 2, asks for both onboard STLINK-V3EC with USB-C and native HS USB-C, plus SWD, UART and boot access. Get agreement on the assembly variants before deleting either function. Keep a fully populated validation variant available if those requirements stand. Verify procurement of a legitimate programmed ST-LINK implementation before relying on U5.

## What gets fitted

| Function | Product-intent Rev 1 | Repeat production after qualification |
|---|---|---|
| J9 · Main input | Regulated 5 V and its return. The Power Board or a current-limited bench lead plugs into the same connector, one at a time. | Power Board supplies Main whenever the product runs. Check cold boot with no service cable. |
| J1 → U5 · onboard probe | Prefer an external ST-LINK through J7. Reserve J1 and the probe circuit for qualification units if required. | Leave J1, U5, X4, probe supply, buffers and probe-only passives unpopulated as a group. Remove their footprints on a later layout after approval. |
| J2 → STM32N6 USB1 HS | Fit inside the housing for first-article programming, device tests and recovery. No host power output. | Omit the connector if USB is no longer required and programming and locked recovery have passed without it. |
| J7 / J8 · service | Internal plated SMD contact pads, keyed clamping fixture, no installed header. Provide access to reset and both boot straps without pressing buttons. | Keep the pads. Apply the approved signed-boot and restricted-debug policy, disable unsecured consoles and check it after a cold reset. |

The [DK manual, §§7.4 and 7.9](https://www.st.com/resource/en/user_manual/um3300-discovery-kit-with-stm32n657x0-mcu-stmicroelectronics.pdf) distinguishes CN6 (probe) from CN18 (target). Its selectable board supply is a kit feature. A probe USB cable terminates at the probe MCU. It cannot run the target ROM USB loader. If only one receptacle is fitted, J2 preserves that unique capability.

### Electrical separation and factory access

- Route J9 through the selected input protection and controlled inrush path. Generate local rails on Main. Bring VDD and VDDA18AON up first, sequence the secondary rails using the MCU's PWR_ON output, then verify discharge order on a sudden 24 V loss. PWR_ON stays local. Add a separate early warning or power-good contact only if the teams agree its timing, levels and off-state behavior. No clock link is needed for this power feed.
- Keep both USB VBUS paths off MAIN_5V. On validation units, allow J1 VBUS to feed the probe domain only. Select buffers with specified powered-off isolation on SWD, reset and VCP. Ensure the external probe can take ownership. Keep the reset and boot defaults valid with the probe parts absent. Check supplies, interface pins and protection devices for backfeed in both directions.
- Configure J2 as a self-powered device if approved. Provide independent CC1 and CC2 sink terminations, appropriate VBUS detection, low-capacitance ESD protection and one 90 Ω differential data path. Avoid a tee to a second connector or distant pads. Disconnect USB before selecting a ROM UART recovery path. See [ST AN4879](https://www.st.com/resource/en/application_note/an4879-introduction-to-usb-hardware-and-pcb-guidelines-using-stm32-mcus-stmicroelectronics.pdf) and [UM3234, §§3.6–3.7 and table 30](https://www.st.com/resource/en/user_manual/um3234-how-to-proceed-with-boot-rom-on-stm32n6-mcus-stmicroelectronics.pdf#page=17).
- J7 and J8 occupy the upper right of Main in the lens view. Probe before fitting the optics. Bring **SWDIO, SWCLK, NRST, VTref, GND, BOOT0, BOOT1 and UART TX/RX** to the fixture. Use VTref to sense target I/O voltage only. Verify clamp support, probe travel, contact finish, boot pulls and strap sampling. Isolate inactive drivers if sharing PE5/PE6 with probe VCP. Use the [provisional pin schedule](../schematic/interfaces.csv) and [current coordinates](../transverse/board.csv). The original guide holes and [fixture drawing](../TNK-Rev1-review.pdf#page=4) belong to the older PCB.

### Criteria for removing J2 and locking debug

1. [ST AN5967 §13.3, p. 30](https://www.st.com/resource/en/application_note/an5967-getting-started-with-hardware-development-for-stm32n6-mcus-stmicroelectronics.pdf#page=30) calls for a USB device interface for its on-board flash programming workflow. [ST UM3451, step 5, p. 9](https://www.st.com/resource/en/user_manual/um3451-stm32n6xx-security-guidance-for-sesip-level-3-certification-stmicroelectronics.pdf#page=9) also shows SWD AP1 programming DK NOR with the DK external loader **before locking**. Prove erase, write, verify and standalone cold boot from blank NOR on this exact Main board with J2 disconnected. Check the loader against the actual NOR, rail configuration, XSPI mapping and reset.
2. On dedicated qualification devices, demonstrate signed boot, interrupted update recovery, corrupt NOR handling and authorized service in the intended production lifecycle. A ROM UART download into SRAM alone does not establish NOR recovery. Agree a repair or replacement policy if recovery is intentionally closed.
3. In the [ST lifecycle example, pp. 17–20](https://www.st.com/resource/en/user_manual/um3451-stm32n6xx-security-guidance-for-sesip-level-3-certification-stmicroelectronics.pdf#page=19), Closed_Locked_Provd restricts ordinary debug after cold reset. Verify the trusted boot policy, field update authorization, UART behavior and whether authorized debug reopening is allowed. Physical concealment alone provides no access control. Defer irreversible OTP decisions until recovery and servicing have been demonstrated.

## J9 cable requirements

Use three MAIN_5V contacts and three MAIN_RETURN contacts as a **candidate** with balanced copper and wire paths. Pair each feed with a nearby return. Agree both mating views, pin 1 and harness continuity before ordering. No hot mating assumed. Keep J4 dedicated to Ethernet and J10 to Safety SPI and STOP_REQ. Power supplies Safety on a separate branch. Confirm common return or isolation with Safety before wiring the fixture.

## Historical connector trials

The following alternatives document previous outlines. The vertical Harwin and cabled JST GH options have been superseded. Use the [current interface drawing](../transverse/interfaces.svg) for Rev 1. The right-angle J9 part remains open.

| Use case | Candidate parts | Assembly detail |
|---|---|---|
| Main, all variants | [Harwin G125-MS10605L1P](https://www.harwin.com/products/G125-MS10605L1P) | 2 × 3 latched vertical SMT male with two through-board hold-downs for 1.6 mm PCB. Rev 1 replaces the earlier GH reservation with this trial footprint. |
| Standalone test | [G125-FC10605L0-0150L](https://www.harwin.com/products/G125-FC10605L0-0150L) | Single-ended 26 AWG female lead to a protected bench supply. Disconnect Power first. |
| Rev 1 installed harness | Same male on Power and [a female-to-female assembly](https://www.harwin.com/products/G125-FC10605L0-0150F) | The linked 150 mm lead illustrates mating. Select actual length for the bend and strain relief. Protect and de-energize the source end during assembly. |
| Direct stack option | [G125-FS10605L0R](https://www.harwin.com/products/G125-FS10605L0R) on Power | Retains the Main connector. Requires a nominal 7.31 mm face gap, independent standoffs, tolerance analysis, latch access and a clear J10 exit. |

### Longitudinal cartridge

On the [70 × 46 mm study](../longitudinal/board.csv), J9 sits at (10, 36) on the Power side and J10 at (3.5, 34.2) on the Safety side. J10 opens toward the rear plate. The J9 slot lands clear the J10 courtyard by 2.20 mm. Both the J9 retaining features and the J10 latch need a physical fit test. Verify pin 1 and the harness drawing after the J10 side change.

### Original 76 × 62 mm placement for comparison

[Rev 1 placement checks](../placement-check.txt) use a common top projection. At J9 (64, 8.7) mm, the 7.70 × 6.20 mm body and land envelope clears C240 by **0.680 mm**. The 10 × 8 mm access rectangle is offset 0.5 mm toward the rear and clears C240 by 0.280 mm. Check the actual plug, latch movement, pull relief and tool access.

The [Harwin drawing and product notes](https://www.harwin.com/products/G125-MS10605L1P) allow the through-board barbs to be soldered. This study uses isolated solderable hold-downs MP1 and MP2. At x = 61.5 and 66.5 mm, y = 8.7 mm, the two **finished 1.00 × 1.90 mm plated slots** have proposed 1.30 × 2.20 mm outer lands. That gives a nominal 0.15 mm annular ring and 0.262 mm minimum clearance to the nearest J9 signal land. The top-side copper clears R148 by 2.025 mm. Confirm the finished slot tolerance, plating allowance, annular ring, retention, solder process and approximately 0.6 mm of top protrusion with Harwin and the fabricator. A nonplated version of the same slots failed the default 0.50 mm KiCad copper-to-edge check at 0.412 mm. Re-evaluate the footprint if plating is rejected.

The [Harwin mating profiles](https://content.harwin.com/asset/5d20620f-f6cb-40db-94f8-96acb8c7e178/PC-GECKOWLMATE-Catalog-page-Gecko-with-Latches-Mating-Profiles.pdf) show **8.05 mm maximum to the cable housing before wire bend**. Model both plugs. Offset the boards, provide a cutout or adjust spacing so a cable can exit without pinching. A 7.31 mm nominal face gap applies only to the proposed direct board pair. The Rev 1 assembly uses the harness. The proposed assembly uses provisional Power and enclosure envelopes. Obtain the actual models for final checks.

**Original rear exit.** The [JST GH SM12B-GHS-TB](https://www.jst-mfg.com/product/pdf/eng/eGH.pdf#page=3) side-entry candidate at (43.75, 3.5) mm replaces the vertical Safety header. Its 4.25 mm bare height and rear-facing exit keep the wires out of the vertical gap. The straight path to the board edge clears J2-S3 by 2.001 mm. Verify the mating housing, retention, strain relief and clearance below the microSD card and around the M12 hardware. TP8–TP13 sit at y = 11.6 mm.

## Current and voltage drop

FFC and FPC can carry DC when rated for it. A custom flex can dedicate wider copper to power. The [FH41 signal connector considered for J4](https://www.hirose.com/en/product/p/CL0580-2222-2-99) lists 0.5 A per contact. Its rating alone cannot qualify a complete ribbon at high ambient. Check both terminations, flex copper cross section, parallel current sharing, thermal rise, round-trip drop, retention and vibration. Keep the Main supply separate from the four Ethernet pairs.

Run [the calculator](check_interface.py) with `python3 design/rev1-review/check_interface.py`. Add `--feeds 2` to model one open feed. For a **hypothetical 2 A total**, three equal paths each way, the contact-only drop is `I × 2 × number of mating interfaces × contact resistance / 3`.

| Path | Per-contact resistance after test | Contact drop |
|---|---:|---:|
| Gecko direct, one interface | 25 mΩ | 33 mV |
| Gecko harness, two interfaces | 25 mΩ | 67 mV |
| GH harness, two interfaces | 50 mΩ | 133 mV |

[Harwin C125, §2.2](https://content.harwin.com/m/f734851a3c663a17/original/C125-C125XX-Component-Specification-Gecko-G125-Series-1-25mm-pitch-High-Reliability.pdf) lists 2 A per signal contact with all loaded at 25 °C. [JST GH](https://www.jst-mfg.com/product/pdf/eng/eGH.pdf) lists 1 A with 26 AWG. These figures do not establish the permissible product current. Include wire, crimps, protective devices, copper, ripple, unequal sharing and temperature. With one feed open at 2 A, each remaining feed averages 1 A. Check connector availability and cost against the measured requirement before selection.

**Release checks for both teams**

- Agree minimum and maximum voltage at J9 under load, source tolerance, allowed ripple, current limit, ramp, bulk capacitance, peak duration, restart and fault response. For scale, charging a DK-like 274.1 µF from 0 to 5 V in 1 ms takes 1.37 A alone. Recalculate with the final Main BOM.
- Scope Power output and J9 simultaneously during cold start, combined camera, AI, GbE, SD and LED load, hot operation in the sealed enclosure and loss of 24 V. Check contact heating and transient drop. Verify Safety behavior during Main shutdown and faults.
- Test Main off with each USB, probe, UART and Safety interface powered individually and together. Check for rail lift, I/O injection and unintended boot. Repeat with Main on and each peer off. Confirm autonomous reset and boot with no fixture attached.
- Sign off the two PCB outlines, mating datums, mounting heights, worst-case component heights, wire exits, clearances, cable pull relief and assembly sequence before freezing J9 or J10.
