#!/usr/bin/env python3
"""Conservative axis-aligned envelopes, measured in mm in a shared top projection.
Run beside placement.csv. No CAD library required. Does not check routed copper.
"""
import csv
from placement_geometry import land_boxes
from itertools import combinations, product
from math import hypot
from pathlib import Path

with Path(__file__).with_name('placement.csv').open() as f:
    rows = list(csv.DictReader(f))
W, H = 76., 62.
holes = list(product([3.6, W-3.6], [3.6, H-3.6]))
faces = {'T': {}, 'B': {}}
refs = set()
for row in rows:
    ref = row['ref']
    assert ref not in refs, ref
    refs.add(ref)
    x, y, w, h = (float(row[k+'_mm']) for k in ('x','y','width','depth'))
    assert w > 0 and h > 0
    r = x-w/2, y-h/2, x+w/2, y+h/2
    faces[row['face']][ref] = r
    # USB-C front shells intentionally extend 2.1 mm beyond the rear or left edge.
    assert r[0] >= (-2.10001 if ref=='J1' else 0) and r[2] <= W, ref
    assert r[1] >= (-2.10001 if ref=='J2' else 0) and r[3] <= H, ref

def gap(a, b):
    return hypot(max(0, a[0]-b[2], b[0]-a[2]), max(0, a[1]-b[3], b[1]-a[3]))

print('TnK A0   |   76 x 62 x 1.60 mm   |   proposed envelopes in mm')
print(len(refs), 'boxes including', sum(row['type']=='stake' for row in rows), 'underside USB stake clearances')
for side,boxes in faces.items():
    closest = min((gap(a,b),i,j) for (i,a),(j,b) in combinations(boxes.items(),2))
    near = min((gap(a,(x,y,x,y)),i,x,y) for i,a in boxes.items() for x,y in holes)
    print(f'{side}   {len(boxes)} boxes   smallest gap {closest[0]:.3f} ({closest[1]}, {closest[2]})'
          f'   nearest mounting center {near[0]:.3f} ({near[1]})')
    assert closest[0] >= .1-1e-7 and near[0] >= 3.1-1e-7
# Recheck projected contacts and anchors that can extend beyond package bodies.
for r in rows:
    ref, side = r['ref'], r['face']
    candidates = []
    for dx,dy,w,h in land_boxes(ref):
        x,y = float(r['x_mm'])+dx, float(r['y_mm'])+dy
        rect = (x-w/2, y-h/2, x+w/2, y+h/2)
        assert min(gap(rect, (u,v,u,v)) for u,v in holes) >= 3.1
        candidates.extend((gap(rect,b), key) for key,b in faces[side].items() if key != ref)
    if candidates:
        distance, other = min(candidates)
        print(f'{ref} projected lands   nearest other envelope {other}   gap {distance:.3f}')
        assert distance >= .1-1e-7, (ref, other)
# Only the portion of each straight, full-body-width exit from housing to board edge.
top=faces['T']
for key in ['J4', 'J5', 'J3']:
    l,t,r,b = top[key]
    lane = (l,b,r,H) if key=='J5' else (l,0,r,t)
    margin,i = min((gap(lane,rect),i) for i,rect in top.items() if i != key)
    mount = min(gap(lane,(x,y,x,y)) for x,y in holes)
    assert margin >= .1-1e-7 and mount >= 3.1-1e-7, key
    print(f'{key}  clear to edge   gap to {i} {margin:.3f}   nearest mounting center {mount:.3f}')
print('PASS for the modeled subset. No full pad, via field, mate, bend, standoff, enclosure,')
print('tolerance, thermal, electrical, isolation or manufacturing clearance certification.')
