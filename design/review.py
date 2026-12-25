#!/usr/bin/env python3
"""Build the Rev 1 placement review beside this script.

Requires Python 3, ReportLab, Pillow and Lato Regular, Bold and Heavy.
Set LATO_DIR if the TTF files are outside the Linux system font directory.
The two orthographic PNGs span 83.5 mm and are centered on the PCB.
"""
import csv
import os
from io import BytesIO
from pathlib import Path

from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
FONTS = Path(os.getenv('LATO_DIR', '/usr/share/fonts/truetype/lato'))
for weight in ('Regular', 'Bold', 'Heavy'):
    pdfmetrics.registerFont(TTFont(weight, str(FONTS / f'Lato-{weight}.ttf')))

W, H = 1152, 804
INK, MUTED, RULE = '#102B38', '#465E6C', '#DCE6EB'
TEAL, MINT, AQUA = '#006860', '#E3F3EF', '#72E5CB'
RUST, PEACH, AMBER = '#91410E', '#FCF0E4', '#FFBF74'
WHITE, PALE = '#FFFFFF', '#F0F4F6'


def text(x, y, string, size=15, weight='Regular', color=INK, align=0, max_width=W):
    width = pdfmetrics.stringWidth(string, weight, size)
    x -= width * align
    if x < 0 or x + width > W or width > max_width:
        raise ValueError(f'Label outside bounds: {string}')
    pdf.setFillColor(HexColor(color))
    pdf.setFont(weight, size)
    pdf.drawString(x, H-y, string)


def paragraph(x, y, width, string, size=15, step=20, lines=3):
    wrapped = simpleSplit(string, 'Regular', size, width)
    if len(wrapped) > lines:
        raise ValueError(f'Paragraph needs {len(wrapped)} lines: {string}')
    for i, row in enumerate(wrapped):
        text(x, y+i*step, row, size, 'Regular', MUTED, max_width=width)


def rect(x, y, w, h, fill, radius=0):
    pdf.setFillColor(HexColor(fill))
    pdf.roundRect(x, H-y-h, w, h, radius, fill=1, stroke=0)


def rule(x, y, u, v, color=RULE, weight=1):
    pdf.setStrokeColor(HexColor(color))
    pdf.setLineWidth(weight)
    pdf.line(x, H-y, u, H-v)


def head(page, category, title, subtitle):
    bookmark = f'page-{page}'
    pdf.bookmarkPage(bookmark)
    pdf.addOutlineEntry(' '.join(title.split()), bookmark)
    text(36, 37, 'TnK     /     STM32N657    •    MAIN BOARD', 12, 'Heavy', TEAL)
    text(387, 37, f'REV 1     /     {category}', 12, 'Heavy', TEAL)
    text(1116, 37, f'PLACEMENT REVIEW      /      0{page}   OF   05', 12, 'Bold', MUTED, 1)
    rule(36, 51, 1116, 51)
    text(36, 96, title, 36, 'Heavy')
    text(36, 124, subtitle, 16, 'Regular', MUTED)


def end(caption):
    rule(36, 755, 1116, 755)
    text(36, 779, caption, 12, 'Bold', MUTED, max_width=804)
    text(1116, 779, 'PLACEMENT ONLY     /     DO NOT FABRICATE', 12, 'Heavy', RUST, 1)
    pdf.showPage()


def badge(x, y, number, dark_border=False):
    pdf.setFillColor(HexColor(AMBER if number == 1 else AQUA))
    pdf.setStrokeColor(HexColor(INK if dark_border else WHITE))
    pdf.setLineWidth(1.5)
    pdf.circle(x, H-y, 11.5, fill=1, stroke=1)
    text(x, y+4.25, str(number), 12.5, 'Heavy', INK, .5)


def image(name, x, y, width, orthographic=False):
    path = HERE / f'{name}.png'
    # Embed full-resolution photographs efficiently, without modifying the PNGs.
    stream = BytesIO()
    with Image.open(path) as im:
        h = width * im.height / im.width
        im.convert('RGB').save(stream, 'JPEG', quality=94, subsampling=0, optimize=True)
    stream.seek(0)
    if orthographic and abs(h/width - .83) > .001:
        raise ValueError('Recheck the orthographic scale and crop of ' + name)
    pdf.drawImage(ImageReader(stream), x, H-y-h, width=width, height=h)
    return h


def annotate(view, entries):
    # Offsets place each badge just beside its reference in the displayed view.
    x, y, width = 36, 150, 676
    height = image(view, x, y, width, orthographic=True)
    scale = width / 83.5
    for i, (ref, dx, dy, title, body) in enumerate(entries):
        part = parts[ref]
        u, v = float(part['x_mm']), float(part['y_mm'])
        px = x + width/2 + scale*((38-u if view == 'bottom' else u-38) + dx)
        py = y + height/2 + scale*(v-31 + dy)
        badge(px, py, i+1, True)
        start = 173 + 93*i
        badge(747, start-5, i+1)
        text(770, start, title, 17, 'Heavy', max_width=345)
        paragraph(770, start+22, 345, body, 14.4, 18.3)
        if i < len(entries)-1:
            rule(740, start+65, 1116, start+65)
    text(36, 733, 'REAR PANEL ABOVE      /      OPTICS BELOW', 11.6, 'Heavy', TEAL)
    text(712, 733, '76 × 62 mm     •     1.60 mm PCB     •     4 × Ø2.7 mm', 12, 'Bold', MUTED, 1)


def top():
    head(1, 'ASSEMBLY', 'Top face   /   One internal USB-C port',
         'Rev 1 keeps native USB for recovery. A factory fixture replaces the onboard debugger and the three pushbuttons.')
    annotate('top', [
        ('J2', 0, 0, 'J2 + J3   /   Internal service',
         'Fit USB1 HS for data and recovery only. Keep USB power off the Main rail. Allow room for the plug and microSD ejection inside the housing.'),
        ('J4', 0, 6.6, 'J4 + U4   /   Gigabit Ethernet',
         'The PHY stays on Main. Route four 100 Ω MDI pairs over a short flex to one set of magnetics at the M12 port, bypassing the Power Board.'),
        ('U1', 8.9, -3.6, 'U1–U3   /   Compute and memory',
         'The STM32N657 sits beside x16 PSRAM and x8 NOR. Keep space for the BGA escape, length tuning and local supply returns.'),
        ('J1', .45, 0, 'J1 + U5   /   Probe omitted',
         'Leave the second USB-C, ST-LINK and probe support parts unpopulated. Keep the housing sealed with no external USB opening.'),
        ('J7', -8.2, -1.1, 'J7 + J8   /   Factory contacts',
         'H5 and H6 key the pogo fixture for SWD, reset, boot straps and UART. Use VTref for sensing. Power Main through J9.'),
        ('J5', 10.25, -1, 'J5 + J6   /   Optical assembly',
         'Route the 22-contact camera ribbon toward the lens. Keep the LED harness separate. Confirm the sensor pinout and ribbon orientation.'),
    ])
    end('Markers identify component groups. The projected geometry comes from placement.csv and the Rev 1 assembly model.')


def bottom():
    head(2, 'ASSEMBLY', 'Bottom face   /   Power and Safety connections',
         'The board is flipped left to right. J9 appears on the left in this view. The rear edge stays at the top.')
    annotate('bottom', [
        ('J9', 6.4, -1.9, 'J9   /   Regulated 5 V input',
         'The six-contact Harwin candidate takes a locking harness. Check both latch slots, wire exit and strain relief before fixing board spacing.'),
        ('J10', -11.35, 0.4, 'J10   /   Side-entry Safety link',
         'The JST GH candidate sends the harness toward the rear. Keep SPI and STOP_REQ separate from J9. Safety has its own supply branch.'),
        ('U7', 6.7, 4.4, 'U7–U11   /   Local supplies',
         'Check input protection and sequencing under load. Bring up VDD and VDDA18AON first. PWR_ON controls the local secondary rails.'),
        ('CC1', 9.3, .4, 'CC1–CC10   /   Under the MCU',
         'Reserve the inner BGA area for ten 0201 core capacitors. Check the fanout, ground vias and plane connections on the routed board.'),
        ('U6', 6.7, 1.9, 'U6 + L1   /   Core converter',
         'Keep the switching loop compact. Check the fine-pitch footprint and measure the core rail at the load during AI and memory activity.'),
        ('TP4', -2.8, -1, 'TP1–TP6   /   Rail checks',
         'Allow fixture access to the supply test points and ground. Check for backfeed with Main off and the service or Safety interfaces powered.'),
    ])
    end('Coordinates use the common top view. The 3D study excludes mating cables, the Power PCB, standoffs and the enclosure.')


def arrow(x, y, finish, color):
    rule(x, y, finish, y, color, 2)
    for dy in (-5, 5):
        rule(finish-8, y+dy, finish, y, color, 2)


def path(y, labels, color, fill):
    for i, (title, detail) in enumerate(labels):
        x = 36 + 276*i
        rect(x, y, 246, 65, fill, 6)
        text(x+123, y+26, title, 16, 'Heavy', color, .5, 233)
        text(x+123, y+47, detail, 13.5, 'Bold', INK, .5, 233)
        if i < len(labels)-1:
            arrow(x+251, y+32, x+271, color)


def power():
    head(3, 'INTERFACE', 'Two supply options share the same J9 input',
         'Connect one source at a time with power off. J9 carries regulated 5 V and its return. USB-C never supplies Main.')
    text(36, 166, 'Installed product', 20, 'Heavy', TEAL)
    path(181, [('24 V input', 'Enclosure power entry'), ('Power Board', '5 V branch for Main'),
               ('Locking harness', 'Length set by the enclosure'), ('J9 on Main', 'Protection and local rails')], TEAL, MINT)
    text(36, 283, 'Standalone factory test', 20, 'Heavy', RUST)
    path(298, [('Bench supply', '5 V with current limiting'), ('Single-ended lead', 'Power Board disconnected'),
               ('J9 on Main', 'Same input protection'), ('Local rails', 'Measure at the loads')], RUST, PEACH)
    rule(36, 394, 1116, 394)
    text(36, 435, 'Candidate connector set', 21, 'Heavy')
    for i, (name, code) in enumerate([
            ('Main header', 'G125-MS10605L1P'), ('Harness example', 'G125-FC10605L0-0150F'),
            ('Bench lead', 'G125-FC10605L0-0150L'), ('Future stack mate', 'G125-FS10605L0R')]):
        y = 475 + i*36
        text(36, y, name, 15, 'Bold', MUTED)
        text(227, y, code, 15, 'Heavy', TEAL)
        pdf.linkURL('https://www.harwin.com/products/'+code, (226, H-y-4, 445, H-y+15), relative=0, thickness=0)
        rule(36, y+12, 492, y+12)
    paragraph(36, 625, 450, 'The proposed split uses three feeds and three returns. Confirm both mating views and the 5 V tolerance at J9 after connector, wire and protection losses.', 15.5, 21)
    paragraph(36, 702, 450, 'Measure inrush, hot contact rise and peak load with the camera, AI, Ethernet, storage and LEDs active.', 15.5, 21)
    rule(534, 419, 534, 729)
    text(576, 435, 'Board spacing depends on both harnesses', 21, 'Heavy')
    # Compare housing heights at a common physical scale. A direct mate
    # replaces the J9 cable. The J10 cable now leaves through the rear edge.
    scale, start = 32, 772
    for i, (name, value, label, color) in enumerate([
            ('J9 cable housing', 8.05, '8.05 max', TEAL),
            ('J9 direct stack', 7.31, '7.31', INK),
            ('J9 bare model', float(parts['J9']['height_mm']), f"{float(parts['J9']['height_mm']):g}", MUTED),
            ('J10 side entry', float(parts['J10']['height_mm']), f"{float(parts['J10']['height_mm']):g}", RUST)]):
        y = 470 + 35*i
        text(576, y+10, name, 15, 'Bold', MUTED)
        rect(start, y-3, value*scale, 14, color, 2)
        text(start+value*scale+9, y+9, label, 14, 'Bold', color)
    text(576, 616, 'Dimensions in mm before wire bend. Direct stack is an alternative to the J9 cable.', 13, 'Bold', MUTED)
    paragraph(576, 652, 535, 'The J10 side exit avoids a vertical wire bend near Power. Check its path below the microSD slot. The J9 cable still needs bend space above 8.05 mm. Offset Power or provide a cutout where needed.', 15.5, 21)
    text(576, 733, 'Model the plugs, bends and latch access before releasing the enclosure.', 14.5, 'Heavy', RUST)
    end('Sources    /    Harwin Gecko mating profiles and component drawings     •     JST GH catalog, SM12B-GHS-TB side entry')


def fixture():
    head(4, 'FACTORY FIXTURE', 'Pogo contact map   /   Top view',
         'Use the two unequal guide holes to orient the clamp. These proposed contact numbers are specific to this fixture.')
    with (HERE / 'fixture.csv').open(newline='', encoding='utf-8') as f:
        points = list(csv.DictReader(f))
    legend = {(p['ref'], int(p['pad'])): p['proposed_signal'] for p in points}
    if len(points) != 14 or len(legend) != 14:
        raise ValueError('Review the J7 and J8 fixture map')

    def screen(x, y):
        return 36 + (x-4.3)*44, 150 + (y-49.65)*44

    def spot(x, y, radius, fill, edge):
        pdf.setFillColor(HexColor(fill))
        pdf.setStrokeColor(HexColor(edge))
        pdf.setLineWidth(1.7)
        pdf.circle(x, H-y, radius, fill=1, stroke=1)

    rect(36, 150, 660, 543.4, INK, 8)
    text(58, 179, 'REAR   ↑', 12.4, 'Heavy', AQUA)
    text(674, 179, 'PATTERN ONLY    /    ENLARGED', 12.4, 'Heavy', AQUA, 1)
    for key in ('H5', 'H6'):
        hole = parts[key]
        x, y = screen(float(hole['x_mm']), float(hole['y_mm']))
        diameter = float(hole['width_mm'])
        spot(x, y, diameter*22, WHITE, AQUA)
        text(x, y+5.4, key, 16, 'Heavy', INK, .5)
        text(x, y+diameter*22+21, f'Ø{diameter:g} mm', 14, 'Bold', WHITE, .5)
    for row in points:
        x, y = screen(float(row['x_mm']), float(row['y_mm']))
        spot(x, y, float(row['diameter_mm'])*22, AMBER if row['pad'] == '1' else AQUA, WHITE)
        text(x, y+5.6, row['pad'], 17, 'Heavy', INK, .5)
    for key, pitch, y in [('J7', '1.27', 50.98), ('J8', '1.64', 57.14)]:
        diameter = next(r['diameter_mm'] for r in points if r['ref'] == key)
        x, py = screen(float(parts[key]['x_mm']), y)
        text(x, py, f'{key}     /     {pitch} mm pitch     •     Ø{diameter} mm', 15, 'Heavy', WHITE, .5)
    rule(65, 424, 667, 424, '#43606F')
    text(58, 669, 'OPTICS   ↓', 12.4, 'Heavy', AQUA)
    text(36, 725, 'H5 and H6 are unplated guides. Allow for drill tolerance, pin travel and PCB support.', 14.5, 'Bold', MUTED)
    for ref, title, count, base in [('J7', 'SWD, reset and boot straps', 10, 179),
                                    ('J8', 'Target UART', 4, 443)]:
        text(730, base, f'{ref}   /   {title}', 19, 'Heavy')
        for i in range(count):
            number = i + 1
            signal = legend[ref, number]
            signal = {'UART_TX_target': 'TX from Main', 'UART_RX_target': 'RX into Main',
                      'NC': 'Leave open', 'VTref': 'VTref sense'}.get(signal, signal)
            x = 744 + (i%2)*198
            y = base + 39 + (i//2)*41
            badge(x, y-5, number)
            text(x+22, y, signal, 15, 'Bold', INK, max_width=153)
            if i % 2:
                rule(730, y+15, 1116, y+15)
    text(730, 592, 'Use a custom fixture', 18, 'Heavy', RUST)
    paragraph(730, 620, 382, 'A standard Cortex cable may drive the boot straps. Sense VTref without sourcing power. Check ground contact, UART levels and default pulls before driving any signal.', 15, 20.5, 5)
    end('Data    /    fixture.csv and placement.csv     •     Coordinates are measured from the upper-left corner in the top view.')


def qualification():
    head(5, 'QUALIFICATION', 'What to prove before removing the last USB-C',
         'The STM32N657 boots from external storage. Factory programming and recovery after locking need separate tests.')
    image('angle', 36, 151, 554)
    text(36, 634, 'Rev 1 assembly selection', 21, 'Heavy')
    for i, (label, detail) in enumerate([
            ('FIT', 'J2 native USB-C, J9 power and J10 Safety'),
            ('PADS', 'J7 and J8 for a keyed fixture, no standing header'),
            ('DNP', 'J1, onboard probe group, D3 and SW1–SW3')]):
        y = 666+31*i
        text(36, y, label, 13, 'Heavy', RUST if i == 2 else TEAL)
        text(109, y, detail, 15, 'Bold', INK)
    for i, (title, detail) in enumerate([
            ('Program a blank board through the fixture',
             'Use an external ST-LINK and a loader matched to this NOR and XSPI mapping. With J2 disconnected, erase, program and verify flash. Remove the fixture and cold-boot from J9 alone.'),
            ('Check partial power and reset behavior',
             'With Main off, check for rail lift through USB, SWD, UART or Safety. Reverse the test with Main powered. Verify default boot straps and reset with the probe and buttons absent.'),
            ('Qualify the production security policy',
             'On dedicated samples, test signed boot and restricted debug after cold reset. Confirm the approved service procedure and disable unrestricted UART consoles before shipment.'),
            ('Demonstrate recovery without J2',
             'Test interrupted updates and corrupted NOR in the intended locked state. Keep J2 until the agreed recovery or replacement procedure is proven and USB removal is approved.'),
    ]):
        y = 174+135*i
        badge(625, y-5, i+1)
        text(651, y, title, 17.6, 'Heavy', max_width=465)
        paragraph(651, y+26, 460, detail, 15.3, 20.7, 4)
        if i != 3:
            rule(614, y+107, 1116, y+107)
    rect(614, 697, 502, 42, PEACH, 5)
    text(865, 723, 'This placement has no routed nets or programmed security settings.', 14.1, 'Heavy', RUST, .5)
    end('ST references    /    AN5967 §13.3     •     UM3451 pp. 9, 17–20     •     UM3234 §§3.6–3.7     •     UM3300 §7.9')


if __name__ == '__main__':
    with (HERE / 'placement.csv').open(newline='', encoding='utf-8') as f:
        parts = {r['ref']: r for r in csv.DictReader(f)}
    for ref, expected in {'J1': 'DNP', 'U5': 'DNP', 'J2': 'FIT', 'J9': 'FIT', 'J10': 'FIT',
                          'J7': 'PAD', 'J8': 'PAD', 'H5': 'GUIDE', 'H6': 'GUIDE',
                          'SW1': 'DNP', 'SW2': 'DNP', 'SW3': 'DNP', 'D3': 'DNP'}.items():
        if parts[ref]['assembly'] != expected:
            raise ValueError('Recheck the assembly notes for ' + ref)
    if parts['J10']['type'] != 'side12' or parts['J9']['type'] != 'gecko6':
        raise ValueError('Recheck connector selection and heights')
    output = HERE / 'TNK-Rev1-review.pdf'
    pdf = Canvas(str(output), pagesize=(W, H), invariant=1, pageCompression=1)
    pdf.setTitle('TnK STM32N657 | Rev 1 main board placement and interfaces')
    pdf.setAuthor('TnK engineering study')
    pdf.setSubject('Assembly, harnesses, factory contacts and recovery qualification')
    for page in (top, bottom, power, fixture, qualification):
        page()
    pdf.save()
