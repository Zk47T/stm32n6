"""Nominal Rev 1 trial geometry. Coordinates in millimetres, no production nets.
Local coordinates precede the CSV rotation. Back parts include their mirror.
"""
from csv import DictReader, writer
from pathlib import Path

# Viewed from the top, in +X order. This is a custom fixture, not ARM 10-pin.
FIXTURE = {
    'J7': (('VTref', 'GND', 'GND', 'BOOT0', 'GND'),
           ('SWDIO', 'SWCLK', 'NC', 'BOOT1', 'NRST')),
    'J8': (('GND', 'UART_TX_target', 'UART_RX_target', 'NC'),),
}
# Finished slots per the connector drawing. The annular ring is a proposal
# for the soldered hold-down option, subject to connector and fab review.
SLOTS = ((-2.5, 0, 1.0, 1.9), (2.5, 0, 1.0, 1.9))
SLOT_RING = .15


def fixture_points(ref):
    pitch, diameter = (1.27, .95) if ref == 'J7' else (1.64, 1.2)
    rows = FIXTURE[ref]
    for i, column in enumerate(zip(*rows)):
        for j, signal in enumerate(column):
            yield (str(i*len(rows) + j + 1), (i-(len(rows[0])-1)/2)*pitch,
                   (j-(len(rows)-1)/2)*pitch, diameter, signal)


def extra_pads(row):
    ref, kind = row['ref'], row['type']
    if ref in FIXTURE:
        for num, x, y, dia, _ in fixture_points(ref):
            yield num, x, y, dia, dia, 'circle'
    elif kind == 'tp':
        dia = float(row['width_mm'])
        yield '1', 0, 0, dia, dia, 'circle'
    elif ref == 'J9':
        # Harwin G125-MS1XX05L1P sheet 4. Neutral pad IDs until both mates
        # and cable drawings are reconciled. These are not connector pin numbers.
        for letter, y in (('A', 1.85), ('B', -1.85)):
            for i in range(3):
                yield letter+str(i+1), (1-i)*1.25, y, .7, 2.5, 'rect'
    elif ref == 'J10':
        # JST GH SM12B-GHS-TB, horizontal. B side mirrored, then 180 degrees.
        for i in range(12):
            yield str(i+1), (5.5-i)*1.25, -1.85, .6, 1.7, 'rect'
        for x in (-8.725, 8.725):
            yield 'MP', x, 1.35, 1, 2.7, 'rect'
    elif kind == 'tact':
        for i, y in enumerate((-.8, .8), 1):
            for x in (-2.05, 2.05):
                yield str(i), x, y, .9, 1, 'rect'
    elif row.get('assembly') == 'DNP' and kind.startswith(('r0', 'c0')):
        length, width = sorted((float(row['width_mm']), float(row['depth_mm'])), reverse=True)
        pad = .35 if kind.endswith('0201') else .50
        for i, sign in enumerate((-1, 1), 1):
            yield str(i), sign*(length-pad)/2, 0, pad, width, 'rect'
    elif ref == 'D3':
        for i, x in enumerate((-.62, .62), 1):
            yield str(i), x, 0, .56, 1, 'rect'


if __name__ == '__main__':
    # Emit the proposed contact list for the fixture review.
    import sys
    out = writer(sys.stdout, lineterminator='\n')
    out.writerow(['ref', 'pad', 'proposed_signal', 'x_mm', 'y_mm', 'diameter_mm'])
    with Path(__file__).with_name('placement.csv').open() as f:
        for row in DictReader(f):
            ref = row['ref']
            if ref in FIXTURE:
                assert row['face'] == 'T' and float(row['rotation_hint_deg']) == 0
                for num, dx, dy, dia, signal in fixture_points(ref):
                    out.writerow([ref, num, signal, round(float(row['x_mm'])+dx, 4),
                                  round(float(row['y_mm'])+dy, 4), dia])
