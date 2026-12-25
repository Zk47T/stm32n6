# U1 · STM32N657X0H3Q reference audit

[Ball map](mcu.csv) covers 264 unique balls. Pin names come from ST DS14791 Rev 12, table 18, VFBGA264 column. GPIO names omit reset aliases. Domain names follow table 18 notes 2–11. A power pin names itself in the domain column. USB identifies a subsystem with multiple supplies. NC denotes a mandatory floating ball. `$NONE$` in a reference net column only describes that board.

For both supplied C-02 manufacturing archives, the ODB++ component records for U27 (MB1939) and U21 (MB1940) were joined by NET index to the EDA data. Six NPTH records per package were excluded, and the lowercase package label u17 was normalized to U17. All 528 net assignments matched the prior PCB comparison. This checks the reference boards. A matching net label does not prove a particular jumper is populated. Assembly comparisons below use the matching N6570 and N657X0Q BOMs.

## Circuit decisions

| Balls | Evidence and action |
|---|---|
| B4, C4 | DS14791 table 18 note 5 requires both to float. DK TP24/TP23 and Nucleo TP17 on the misleadingly named OTG1_VBUS are test lands. Keep both balls isolated, including from VBUS sense. |
| A1, F6, E1, F1 | PDR_ON must connect to VDDA18AON. With no backup cell, VBAT goes to VDD. V08CAP gets 4.7 µF to ground and no external loads. |
| G1, K1–K6, F2, H1–H6 | For the external core converter, connect VDDA18PMU, VDDSMPS, VSSAPMU and VSSSMPS to VSS per AN5967 Rev 7 tables 5–6. Do not reproduce the kits’ selectable power links. |
| G2 and J1–J6 | In the preferred external-converter arrangement, connect VFBSMPS to the common VLXSMPS node. Keep that entire node isolated from supplies, loads and ground. |
| E2, L2 | PWR_ON is an MCU output controlling secondary supplies. PF4 selects core voltage on DK. Nucleo uses PB12 for that function and PF4 for MDIO. Do not mix their initialization. |
| R4, R5, P5 | VDDCSI shares core power. VDDA18CSI uses 1.8 V. CSI_REXT has its own 200 Ω 1% resistor to VSS (DK R33, Nucleo R145). OTG1_TXRTUNE C6 uses a separate 200 Ω 1% resistor (DK R32, Nucleo R147). |
| L13, L14, M14, M15, N13, P13 | DK uses 1.8 V on VDDIO2 and VDDIO3 for PSRAM and NOR. Nucleo ties VDDIO2 to VDDIO and omits x16 PSRAM. PN12 card detect and PO5 SD select belong to the memory domains. G5/PQ7 belongs to VDD_VSW. Verify levels during partial power. |
| A7, B7, D1, C1 | DK X2 HSE 48 MHz, CL 7 pF, C155/C153 8.2 pF each. X3 LSE 32.768 kHz, CL 6 pF, C175/C174 3.3 pF each. Both links per oscillator are 0 Ω. Recalculate loads for the new layout. |
| G3, G4, P8 | NRST has 10 nF to ground on both kits (C198/C80). Preserve low-voltage reset isolation for NOR. BOOT0 and default BOOT1 (PA6) use 10 kΩ to selectors on both kits. Under default configuration, BOOT0/BOOT1 = 0/0 selects NOR on XSPIM_P2, 1/0 requests serial boot, and x/1 requests development mode if the lifecycle permits. Verify cold boot with fixture and switches absent. |
| T10 | PG10 is a ROM BOOTFAIL and trace output. Keep it clear of safety controls. |

## Safety link proposal

ST DS14791 table 20 supports AF5 for all four SPI5 signals. This choice reuses removed DK header functions. Confirm Main as controller, logic levels, isolation, firmware alternate functions and fault behavior with Safety.

| Signal at Main | Ball / pin | DK test location | C-02 assembly |
|---|---|---|---|
| SPI5_NSS | R14 / PA3 | CN12.3 | SB11 open |
| SPI5_MOSI | T11 / PG2 | CN12.4 | SB13 open |
| SPI5_MISO | C2 / PH8 | CN12.5 | SB15 open |
| SPI5_SCK | A12 / PE15 | CN12.6 | SB18 open. SB25 fits an LED driver branch. Omit the branch on Main. |
| STOP_REQ to Safety IRQ | D12 / PD6 GPIO | CN11.8 | ARD_D7, dedicated point on the header |

These are DK header positions. The custom Safety connector needs its own mating drawing. The interface must preserve an independent stop request and fault detection during reset, loss of power, disconnect and loss of communication. Safety owns OSSD and EDM.

Sources include the supplied MB1939-N6570-C02 and MB1940-N657X0Q-C02 schematics, manufacturing packages and BOMs, DS14791 Rev 12 tables 18–20, AN5967 Rev 7 pp. 7 and 13–15, UM3300 §§7.5–7.7, UM3417 §§7.4–7.7 and UM3234 Rev 6 §§3.4–3.7.
