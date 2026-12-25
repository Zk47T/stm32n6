#!/usr/bin/env python3
"""Screen Rev 1 envelopes, contacts and access in the common top projection (mm)."""
import csv
from collections import Counter
from itertools import combinations
from math import hypot
from pathlib import Path

from contacts import FIXTURE, SLOTS, SLOT_RING, extra_pads, fixture_points
from placement_geometry import land_boxes

HERE = Path(__file__).resolve().parent
W, H = 76., 62.
MOUNTS = [(3.6, 3.6), (W-3.6, 3.6), (3.6, H-3.6), (W-3.6, H-3.6)]
EPS = 1e-7


def read_csv(name):
    with (HERE / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def box(x, y, w, h):
    return x-w/2, y-h/2, x+w/2, y+h/2


def gap(a, b):
    return hypot(max(0, a[0]-b[2], b[0]-a[2]), max(0, a[1]-b[3], b[1]-a[3]))


def contains(a, b):
    return (a[0] <= b[0]+EPS and a[1] <= b[1]+EPS
            and a[2] >= b[2]-EPS and a[3] >= b[3]-EPS)


def check_slot_copper(row):
    # Each plated oval is a vertical line segment swept by the outer radius.
    pads = [box(x, y, w, h) for _, x, y, w, h, _ in extra_pads(row)]
    assert len(pads) == 6 and len(SLOTS) == 2
    clearance = min(gap(box(x, y, 0, h-w), pad) - w/2 - SLOT_RING
                    for x, y, w, h in SLOTS for pad in pads)
    assert clearance >= .2-EPS, clearance
    print(f'J9 hold-down copper   nearest SMD land gap {clearance:.3f}')


def check_fixture(parts, faces):
    proposed = {}
    for ref in FIXTURE:
        row = parts[ref]
        assert row['face'] == 'T' and float(row['rotation_hint_deg']) == 0
        for num, dx, dy, dia, signal in fixture_points(ref):
            x, y = float(row['x_mm'])+dx, float(row['y_mm'])+dy
            assert contains(faces['T'][ref], box(x, y, dia, dia)), (ref, num)
            proposed[ref, num] = signal, round(x, 4), round(y, 4), dia
    fixture = read_csv('fixture.csv')
    recorded = {(r['ref'], r['pad']): (r['proposed_signal'], float(r['x_mm']),
                float(r['y_mm']), float(r['diameter_mm'])) for r in fixture}
    assert len(fixture) == 14 and proposed == recorded, 'Review fixture.csv and contacts.py'
    spacing = min(hypot(x-u, y-v) - (d+e)/2 for (_, x, y, d), (_, u, v, e)
                  in combinations(recorded.values(), 2))
    assert spacing >= .3-EPS
    print(f'J7 + J8   {len(fixture)} fixture contacts match   minimum pad gap {spacing:.3f}')


def main():
    rows = read_csv('placement.csv')
    parts = {r['ref']: r for r in rows}
    assert len(rows) == len(parts), 'Duplicate reference'
    counts = Counter(r['assembly'] for r in rows)
    assert counts == dict(FIT=354, DNP=78, PAD=16, GUIDE=2, PROJECTION=8), counts
    for state, refs in {
        'FIT': 'J2 J3 J4 J5 J6 J9 J10 F2 D1 D2 U1 U2 U3 U4',
        'DNP': 'J1 U5 X4 U15 U16 U17 F1 D3 SW1 SW2 SW3',
        'PAD': 'J7 J8 TP8 TP9 TP10 TP11 TP12 TP13',
        'GUIDE': 'H5 H6',
    }.items():
        for ref in refs.split():
            assert parts[ref]['assembly'] == state, ref

    faces = {'T': {}, 'B': {}}
    lands = {'T': [], 'B': []}
    board = (0, 0, W, H)
    for row in rows:
        ref, side = row['ref'], row['face']
        x, y, w, h = (float(row[k+'_mm']) for k in ('x', 'y', 'width', 'depth'))
        assert w > 0 and h > 0
        rect = box(x, y, w, h)
        # The optional J1 shell and fitted J2 shell each overhang by 2.1 mm.
        assert contains((-2.1 if ref == 'J1' else 0, -2.1 if ref == 'J2' else 0, W, H), rect), ref
        faces[side][ref] = rect
        if row['type'] == 'guide':
            faces['B'][ref] = rect  # The full drill passes through both faces.
        for dx, dy, width, depth in land_boxes(ref):
            lands[side].append((ref, box(x+dx, y+dy, width, depth)))
        if ref == 'J9':
            assert row['face'] == 'B' and float(row['rotation_hint_deg']) == 0
            for dx, dy, sw, sh in SLOTS:
                pad = box(x+dx, y+dy, sw+2*SLOT_RING, sh+2*SLOT_RING)
                assert contains(rect, pad)
                lands['T'].append((ref, pad))  # Includes top annular copper.

    print('TnK Rev 1   |   76 x 62 x 1.60 mm   |   envelope dimensions in mm')
    print('   '.join(f'{k} {v}' for k, v in sorted(counts.items())))
    for side, boxes in faces.items():
        closest = min((gap(a, b), i, j) for (i, a), (j, b) in combinations(boxes.items(), 2))
        near = min((gap(a, (x, y, x, y)), i) for i, a in boxes.items() for x, y in MOUNTS)
        print(f'{side}   minimum body gap {closest[0]:.3f} ({closest[1]}, {closest[2]})'
              f'   nearest mounting center {near[0]:.3f} ({near[1]})')
        assert closest[0] >= .1-EPS and near[0] >= 3.1-EPS, (closest, near)
        for ref in sorted({key for key, _ in lands[side]}):
            related = [a for key, a in lands[side] if key == ref]
            assert all(contains(board, a) for a in related), ref
            assert min(gap(a, (x, y, x, y)) for a in related for x, y in MOUNTS) >= 3.1-EPS
            distance, other = min((gap(a, b), key) for a in related
                                  for key, b in [*boxes.items(), *lands[side]] if key != ref)
            print(f'{side} {ref} projected lands   nearest {other}   gap {distance:.3f}')
            assert distance >= .1-EPS, (ref, other)
        for ref in ('H5', 'H6'):
            x, y, dia = (float(parts[ref][k]) for k in ('x_mm', 'y_mm', 'width_mm'))
            distance, other = min((gap((x, y, x, y), b)-dia/2, key) for key, b
                                  in [*boxes.items(), *lands[side]] if key != ref)
            assert distance >= .24-EPS, (side, ref, other)
            print(f'{side} {ref} guide hole   nearest {other}   gap {distance:.3f}')

    def access(label, side, windows, allowed):
        regions = [*faces[side].items(), *lands[side]]
        assert all(contains(board, a) for a in windows)
        if label in ('Fixture', 'J9 access'):
            assert all(any(contains(a, faces[side][key]) for a in windows) for key in allowed)
        margin, other = min((gap(a, b), key) for a in windows for key, b in regions
                            if key not in allowed)
        mount = min(gap(a, (x, y, x, y)) for a in windows for x, y in MOUNTS)
        assert margin >= .1-EPS and mount >= 3.1-EPS, (label, other, margin, mount)
        print(f'{label}   nearest {other}   gap {margin:.3f}   mounting reserve margin {mount-3.1:.3f}')

    # Check the straight exits only as far as the edge of Main.
    for ref in ('J3', 'J4', 'J5', 'J10'):
        side = parts[ref]['face']
        l, t, r, b = faces[side][ref]
        lane = (l, b, r, H) if ref == 'J5' else (l, 0, r, t)
        access(ref+' to edge', side, [lane], {ref})
    assert parts['J10']['type'] == 'side12' and int(parts['J10']['rotation_hint_deg']) == 180
    assert all(parts[f'TP{i}']['face'] == 'B' and float(parts[f'TP{i}']['y_mm']) == 11.6
               for i in range(8, 14))
    distance, other = min((gap(faces['B']['J9'], b), k) for k, b in faces['B'].items() if k != 'J9')
    print(f'J9 body and lands   nearest {other}   gap {distance:.3f}')
    check_slot_copper(parts['J9'])
    access('J9 access', 'B', [box(64, 8.2, 10, 8)], {'J9'})
    access('Fixture', 'T', [(5.25, 49.7, 17.15, 54.8), (7., 54.8, 17.15, 61.1)],
           {'J7', 'J8', 'H5', 'H6'})
    check_fixture(parts, faces)
    print('PASS for nominal 2D placement only. Mated heights, bends, cable access outside')
    print('Main, tolerances, full lands, routing, electrical intent and fabrication remain open.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O so validation assertions are enabled.')
    main()
