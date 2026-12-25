#!/usr/bin/env python3
"""Read the saved Rev 1 PCB back through KiCad 10's pcbnew Python bindings."""
from collections import Counter
from math import cos, radians, sin

import pcbnew as pcb

from check_placement import HERE, MOUNTS, W, H, box, read_csv
from contacts import SLOTS, SLOT_RING, extra_pads
from placement_geometry import land_boxes


def mm(vector):
    return vector.x / 1e6, vector.y / 1e6


def position(vector):
    x, y = mm(vector)
    return round(x-110, 6), round(y-74, 6)


def drawing(item):
    return position(item.GetStart()) + position(item.GetEnd())


def check_drill(pad, size, plated=False):
    assert mm(pad.GetDrillSize()) == size
    assert pad.GetAttribute() == (pcb.PAD_ATTRIB_PTH if plated else pcb.PAD_ATTRIB_NPTH)
    assert pad.GetDrillShape() == (pcb.PAD_DRILL_SHAPE_OBLONG if plated else pcb.PAD_DRILL_SHAPE_CIRCLE)
    assert pad.GetShape() == (pcb.PAD_SHAPE_OVAL if plated else pcb.PAD_SHAPE_CIRCLE)


def check_contacts(row, fp, x, y):
    ref = row['ref']
    pads = list(fp.Pads())
    angle = int(row['rotation_hint_deg'])
    c, s = round(cos(radians(angle))), round(sin(radians(angle)))
    expected = []
    for num, u, v, w, h, shape in extra_pads(row):
        expected.append((num, round(x+c*u-s*v, 6), round(y+s*u+c*v, 6),
                         w, h, pcb.PAD_SHAPE_CIRCLE if shape == 'circle' else pcb.PAD_SHAPE_RECT))
    if row['type'] == 'usb':
        for i, (u, v, w, h) in enumerate(land_boxes(ref), 1):
            if s:
                w, h = h, w
            expected.append((f'L{i}', round(x+u, 6), round(y+v, 6), w, h, pcb.PAD_SHAPE_RECT))
    if expected:
        actual = [(p.GetNumber(), *position(p.GetPosition()), *mm(p.GetSize()), p.GetShape())
                  for p in pads if not p.GetDrillSize().x]
        assert Counter(actual) == Counter(expected), ref
    if ref == 'J9':
        through = {p.GetNumber(): p for p in pads if p.GetDrillSize().x}
        assert len(pads) == 8 and len(through) == 2
        for i, (dx, dy, w, h) in enumerate(SLOTS, 1):
            p = through[f'MP{i}']
            check_drill(p, (w, h), plated=True)
            assert position(p.GetPosition()) == (x+dx, y+dy)
            assert mm(p.GetSize()) == (round(w+2*SLOT_RING, 6), round(h+2*SLOT_RING, 6))
            assert p.IsOnLayer(pcb.F_Cu) and p.IsOnLayer(pcb.B_Cu)
    else:
        assert not any(p.GetDrillSize().x for p in pads), ref
    face = pcb.B_Cu if fp.IsFlipped() else pcb.F_Cu
    for pad in pads:
        assert pad.GetNetCode() == 0 and pad.IsOnLayer(face), ref
        assert not pad.IsOnLayer(pcb.F_Paste) and not pad.IsOnLayer(pcb.B_Paste), ref
        assert (pad.GetOrientationDegrees()+angle) % 180 == 0, ref
        if not pad.GetDrillSize().x:
            assert pad.GetAttribute() == pcb.PAD_ATTRIB_SMD, ref
            assert not pad.IsOnLayer(pcb.F_Cu if fp.IsFlipped() else pcb.B_Cu), ref


def main():
    board = pcb.LoadBoard(str(HERE / 'TNK-Rev1.kicad_pcb'))
    settings = board.GetDesignSettings()
    assert settings.GetBoardThickness() == 1600000 and board.GetCopperLayerCount() == 6
    assert mm(settings.GetAuxOrigin()) == (110., 74.)
    edges = [item for item in board.GetDrawings() if item.GetLayer() == pcb.Edge_Cuts]
    vertices = {position(pt) for edge in edges for pt in (edge.GetStart(), edge.GetEnd())}
    assert len(edges) == 8 and vertices == {(2.5, 0), (W-2.5, 0), (W, 2.5), (W, H-2.5),
                                            (W-2.5, H), (2.5, H), (0, H-2.5), (0, 2.5)}
    assert not len(board.GetTracks()) and not board.GetAreaCount()
    parts = {r['ref']: r for r in read_csv('placement.csv') if r['type'] != 'stake'}
    footprints = {f.GetReference(): f for f in board.GetFootprints()}
    assert len(footprints) == len(board.GetFootprints()) == 454
    assert set(footprints) == set(parts) | {'H1', 'H2', 'H3', 'H4'}
    for i, (x, y) in enumerate(MOUNTS, 1):
        parts[f'H{i}'] = dict(assembly='MOUNT', face='T', type='hole', role='Mounting hole',
                              ref=f'H{i}', x_mm=x, y_mm=y, width_mm=2.7, depth_mm=2.7, rotation_hint_deg=0)
    excluded = pcb.FP_EXCLUDE_FROM_POS_FILES | pcb.FP_EXCLUDE_FROM_BOM
    for ref, r in parts.items():
        fp = footprints[ref]
        x, y, w, h = (float(r[k+'_mm']) for k in ('x', 'y', 'width', 'depth'))
        assert position(fp.GetPosition()) == (x, y), ref
        assert fp.IsFlipped() == (r['face'] == 'B'), ref
        assert (fp.GetOrientationDegrees()+float(r['rotation_hint_deg'])) % 360 == 0, ref
        assert fp.GetFieldText('Rev1 Assembly') == r['assembly'] and fp.GetValue() == r['role'], ref
        assert fp.IsDNP() == (r['assembly'] == 'DNP'), ref
        assert fp.GetAttributes() & excluded == excluded, ref
        if r['type'] in ('hole', 'guide'):
            pad, = fp.Pads()
            check_drill(pad, (w, h))
            assert position(pad.GetPosition()) == (x, y), ref
        else:
            layer = pcb.B_CrtYd if fp.IsFlipped() else pcb.F_CrtYd
            rect, = [drawing(g) for g in fp.GraphicalItems() if g.GetLayer() == layer]
            assert rect == tuple(round(v, 6) for v in box(x, y, w, h)), ref
            check_contacts(r, fp, x, y)
    sizes = {'U1': 264, 'U2': 24, 'U3': 24, 'U4': 41, 'U5': 201}
    sizes.update({f'CC{i}': 2 for i in range(1, 11)})
    for ref, count in sizes.items():
        numbers = [p.GetNumber() for p in footprints[ref].Pads()]
        assert len(numbers) == len(set(numbers)) == count, ref
        if ref in ('U2', 'U3'):
            assert 'A1' not in numbers and 'C3' in numbers
    for ref, window in {'J9': (59, 4.2, 69, 12.2), 'J10': (34.525, 0, 52.975, .8)}.items():
        actual, = [drawing(g) for g in footprints[ref].GraphicalItems() if g.GetLayer() == pcb.Dwgs_User]
        assert actual == window, ref
    outline = [(5.25, 49.7), (17.15, 49.7), (17.15, 61.1), (7, 61.1), (7, 54.8), (5.25, 54.8)]
    lines = [drawing(g) for g in footprints['J7'].GraphicalItems() if g.GetLayer() == pcb.Dwgs_User]
    assert sorted(lines) == sorted(a+b for a, b in zip(outline, outline[1:]+outline[:1]))
    print(f'KiCad readback passes for {len(footprints)} footprints, {len(board.GetPads())} pads and six copper layers.')
    print('CSV positions, sides, angles, assembly flags, trial contacts, J9 slots and access outlines match.')
    print('Unrouted placement only. All pads are unassigned. Run KiCad DRC separately.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O so validation assertions are enabled.')
    main()
