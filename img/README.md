# TnK Rev 1 · Camera design images

[Mechanical drawings](../design/longitudinal/TNK-Rev1-cartridge.pdf) · [Editable Blender assembly](../design/longitudinal/cassette.blend) · [Main placement](../design/longitudinal/TNK-Rev1-longitudinal.kicad_pcb) · [Schematic](../design/schematic/TNK-Rev1.pdf) · [EU/EEA design review](../design/longitudinal/approval.md)

The three cards move together along the lens axis. All views are engineering concepts. Power and Safety reserve space for the other teams. Main shows a partial placement. The three rear ports follow slide 2 of the V1.2 brief, pending agreement on the panel.

| Assembled camera | Rear plate pulled out 80 mm |
|:---:|:---:|
| [![Closed camera with the front optical window and indicators](closed.png)](closed.png) | [![Three upright cards moving together](tube.png)](tube.png) |
| **Cartridge viewed from the lens** | **Internal USB service** |
| [![Optics, Safety, Main and Power on one frame](cassette.png)](cassette.png) | [![J2 accessible after rear withdrawal](usb.png)](usb.png) |

## Main with the two side boards hidden

[![Rear Ethernet and Safety links at left, USB and microSD above, camera at right](main.png)](main.png)

## Orientation comparison

[![Two plans at the same scale. A direct turn would put the Safety harness through the wall and obstruct both flex routes.](orientation.svg)](orientation.svg)

[Review assumptions and fit results](../design/longitudinal/approval.md) · [Plan](../design/longitudinal/plan.svg) · [Service drawing](../design/longitudinal/service.svg)

The five PNGs come from [model.py](../design/longitudinal/model.py). [compare_view.py](../design/longitudinal/compare_view.py) draws the comparison from the proposed enclosure and board geometry.
