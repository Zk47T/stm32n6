# DK memory and Ethernet circuit cross-check

This is the **reference circuit**, with original ST designators. Rev 1 uses U1 for the MCU, U2 for PSRAM, U3 for NOR and U4 for the PHY. The DK uses U27, U26, U25 and U44 respectively. Check the current schematic and PCB separately before assembly.

[Pin ledger](peripherals.csv) covers all 89 physical terminals of the three DK peripherals. The source is [STM32N6570-DK](https://www.st.com/en/evaluation-tools/stm32n6570-dk.html) MB1939-N6570-C02 sheets 3, 6, 7 and 13, the C-02 assembly BOM, and the MB1939C ODB++ manufacturing archive. The ledger joins each component TOP record to its EDA NET index on both board faces. Signal names follow the schematic, with # for active-low controls. ODB++ names preserve separate nets on either side of series parts. Other pads list complete local net membership except for shared ground and unconnected pads. An ODB++ pad can exist on a component omitted from the BOM. Use the population notes below.

[NUCLEO-N657X0-Q](https://www.st.com/en/evaluation-tools/nucleo-n657x0-q.html) MB1940-N657X0Q-C02 sheets 3, 5 and 7 and assembly BOM have the same X0 MCU as U21, a 64 MiB MX25UM51245GXDI00 as U31, and a LAN8742A-CZ-TR 10/100 RMII PHY as U24. No matching x16 PSRAM is fitted. The DK is the functional reference for both wide buses and Gigabit Ethernet.

## 1.8 V external memories

Both BGA packages have 24 balls, with A1 absent and C3 present. Keep the switched 1.8 V supply and its MCU I/O banks distinct from the always-on supply. The DK connects each memory to VDDA1V8 through its own fitted zero-ohm link. All memory series resistors below are fitted 0 Ω 0402 on the DK. A change to 0201 in the compact placement requires its own assembly and signal checks.

| Device | MCU port and signal order | DK series components in order | Device balls in order |
|---|---|---|---|
| U26 APS256XXN-OBR-BG, 32 MiB | PP0–PP7, IO0–7 | R56 R55 R47 R45 R57 R44 R54 R53 | D3 D2 C4 D4 D5 E3 E2 E1 |
| U26 | PP8–PP15, IO8–15 | R59 R64 R63 R50 R49 R60 R48 R46 | C2 B1 A2 A4 A5 B4 B5 C5 |
| U26 | PO0 CE#, PO4 CLK, PO2 DQS0, PO3 DQS1 | R61 R62 R58 R51 | A3 B2 C3 B3 |
| U25 MX66UW1G45GXDI00, 128 MiB | PN2–PN5 then PN8–PN11, IO0–7 | R52 R42 R70 R67 R65 R39 R37 R40 | D3 D2 C4 D4 D5 E3 E2 E1 |
| U25 | PN1 CS#, PN6 CLK, PN0 DQS | R66 + R141 on CS#, R71, R72 | C2 B2 C3 |

- **PSRAM** uses XSPIM P1 and VDDIO2. SB35 feeds VDD_HEXASPI_M. Pull CE# up with R138, 10 kΩ. Fit 4.7 µF plus 100 nF at each D1/C1 and E4/E5 supply pair. DK C141 and C143 are 4.7 µF. C142 and C144 are 100 nF.
- **NOR** uses physical XSPIM P2 and VDDIO3. Keep the physical path unchanged during boot and application remapping. SB36 feeds VDD_OCTOSPI_M. Pull the point between R66 and R141 up with R142, 10 kΩ. Pull RESET# A4 and ECS# A5 up separately through R140 and R139, both 10 kΩ. TP6 monitors ECS#. D4 BAT60JFILM has its anode at A4 and its cathode at MCU NRST. Avoid directly tying the 1.8 V reset to MCU NRST. Confirm diode polarity against the selected symbol and land numbering. B1/B5 are DNU. A2/A3/C5 are NC, with only an isolated test land TP7 on DK C5. Place 4.7 µF plus 100 nF at each B4/B3, D1/C1 and E4/E5 pair. C84, C88 and C91 are 4.7 µF. C87, C89 and C90 are 100 nF.
- **Length review** on DK sheets 6–7 counts propagation through the BGA. At the rated data rate, check the memory and MCU timing budgets with actual stack and package data. The DK notes specify 45–55 Ω single-ended. Keep PSRAM data and DQS within 1.27 mm per byte, CLK within 2.54 mm of either byte, and CE# within 17.78 mm of CLK. NOR data, DQS and CLK are within 1.27 mm, with CS# within 19.05 mm of CLK. [The measured DK routes](../../route-study/README.md) are copper lengths and omit package delay.

## U44 RTL8211F-CG, RGMII at 3.3 V

On the DK all twelve RGMII lines have **22 Ω** series resistors. The schematic calls for TX series parts next to the MCU. Keep RX source series parts near the PHY and account for the strap branches. The following pull directions are the fitted DK configuration, sampled around reset. The receiving MCU must leave the strap pins in a compatible high-impedance state.

| PHY pin / function | MCU pin | Series | Fitted 4.7 kΩ strap on MCU side | Alternative left open |
|---|---|---|---|---|
| 20 TXCLK, 19 TXCTL | PF0, PF11 | R160, R161 | — | — |
| 18–15 TXD0–3 | PF12, PF13, PG3, PG4 | R162, R166, R169, R172 | — | — |
| 25 RXD0 / RXDLY | PF14 | R182 | R174 up | R15 |
| 24 RXD1 / TXDLY | PF15 | R183 | R178 up | R16 |
| 23 RXD2 / PLLOFF | PF8 | R184 | R17 down | — |
| 22 RXD3 / PHYAD0 | PF9 | R185 | R175 up | R18 |
| 27 RXCLK / PHYAD1 | PF7 | R180 | R13 down | R176 |
| 26 RXCTL / PHYAD2 | PF10 | R181 | R14 down | R177 |

- **Address and delay.** Sheet 13 records address 001 and 2 ns delay on each clock. Verify address and both delay settings by readback on the actual variant. Check firmware and PCB clock skew together so delay is applied once. Use the DK BOM ordering code only after confirming thermal grade and supply. Recheck any industrial suffix independently.
- **Management.** Pins 13 MDC, 14 MDIO and 31 INT go to PD1, PD12 and PD3 respectively. Each has a 1.5 kΩ pull-up to 3V3_DVDD_GMII (R204, R200 and R186). R208 from pin 39 RSET to ground is 2.49 kΩ, 1%. PHYRSTB pin 12 has R207, 10 kΩ to VDD_ETH. D7 BAT60JFILM has its anode at PHYRSTB and cathode at MCU NRST.
- **Clock.** Pin 36 through R198 and pin 37 through R205, both 0 Ω, reach X4 pins 1 and 3 respectively. The 25 MHz crystal uses C188 and C191, 6.8 pF each to ground. X4 pins 2 and 4 are grounded. Confirm actual load and startup. Pin 35 CLKOUT goes through R196, 22 Ω to PF2. The optional 22 Ω R203 path from pin 37 to PF5 is unpopulated.
- **LED straps.** Pin 32 uses R191 up, 33 uses R195 down, and 34 uses R194 down, all 4.7 kΩ. The jack LEDs and separate LD7 use 510 Ω series parts R219, R218 and R190. Removing the jack or indicators changes loading. Keep the required biases and verify latched configuration at the temperature and voltage limits.

### Supply and placement

VDD3V3 feeds VDD_ETH via fitted SB3. Keep the PHY converter local to the PHY. The two 3.3 V filters are BLM18EG101TN1, 100 Ω at 100 MHz, 2 A. LE1 is LQH32PN4R7NN0L, 4.7 µH, 1 A. Keep the switch path and first return compact. Sheet 13 marks each section from REG_OUT to LE1 and from LE1 to the output capacitors under 5 mm. Pin 41 is the grounded exposed pad.

| Destination | Feed | Local capacitors to ground |
|---|---|---|
| 3V3_AVDD_GMII, pins 11 and 40 | VDD_ETH through L1 | C1 22 µF and C5, C6, C8 100 nF each |
| 3V3_DVDD_GMII, pins 28 and 29 | VDD_ETH through L2 | C9 and C19 22 µF each plus C10, C11, C13, C17 and C18 100 nF each |
| 1V05_GMII | Pin 30 REG_OUT through LE1 | C181 22 µF and C180 100 nF |
| 1V05_AVDD_GMII, pins 3, 8 and 38 | 1V05_GMII through R6, 0 Ω | C2 22 µF plus C3, C4, C7 100 nF each |
| 1V05_DVDD_GMII, pin 21 | 1V05_GMII through R9, 0 Ω | C14 22 µF and C12 100 nF |

### External port boundary

The DK integrates isolation magnetics in CN16, Yuan Dean 48F-01GYDXNL. Its PHY-side connections and pair order are below. These numbers **apply only to DK CN16**. Obtain the mating drawing for the selected X-coded M12 and its magnetics before releasing a connector or harness pin map.

| Pair | U44 P / N | DK nets | CN16 P / N |
|---|---|---|---|
| 0 | 1 / 2 | RJ45_D1_P / N | 1 / 2 |
| 1 | 4 / 5 | RJ45_D2_P / N | 3 / 4 |
| 2 | 6 / 7 | RJ45_D3_P / N | 7 / 8 |
| 3 | 9 / 10 | RJ45_D4_P / N | 9 / 10 |

CN16 pins 5 and 6 are tied together with C193, 100 nF to ground. Pins 15 and 16 connect to DK ground. Determine the center-tap, shield, chassis, ESD and isolation implementation from the selected magnetics and enclosure. Never carry the RGMII bus through the Power Board. For J4 upstream of the magnetics, preserve all four balanced MDI pairs on a short 100 Ω differential path and qualify the entire connector/flex channel. For an isolated cable harness, place the matched transformer bank on Main and take its cable side to the passive bulkhead. Fit only one isolation stage. Test the link and surge behavior with converters active and the actual panel installed.
